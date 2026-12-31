import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';

const {outputFiles:[js]}=await build({
  stdin:{contents:'export * from "./data";export * from "./additions";export * from "./china-directory";',
    resolveDir:fileURLToPath(new URL('../src/',import.meta.url))},
  loader:{'.txt':'text'},platform:'browser',format:'esm',bundle:true,write:false
});
const {closestStops,readDirectory,findPlaces,position,routeFor,unpack,evidencePlot,distance}=await import(
  'data:text/javascript;base64,'+Buffer.from(js.contents).toString('base64'));

function bruteForce(cell,stops){
  const radians=Math.PI/180,lat=cell.lat/100,lon=cell.lon/100;
  let km=Infinity,seq=0;
  for(const [i,site] of stops.entries()){
    const h=Math.sin((site.lat-lat)*radians/2)**2+
      Math.cos(lat*radians)*Math.cos(site.lat*radians)*Math.sin((site.lon-lon)*radians/2)**2;
    const d=12742.0176*Math.asin(Math.sqrt(Math.min(h,1)));
    if(d<km){km=d;seq=i+1}
  }
  return {km,seq};
}

test('directory nearest search handles the date line, polar convergence and equal points',()=>{
  const points=[[0,-179.99],[0,176.4],[89.99,180],[88,0],[0,-179.99],[-10,40]];
  const route=points.map(([lat,lon])=>({lat,lon,xyz:position(lat,lon)}));
  const cells=[[0,17999],[8998,0],[-1000,4000]].map(([lat,lon],cell)=>({cell,lat,lon}));
  const found=closestStops(cells,route);
  assert.deepEqual([...found.values()].map(v=>v.seq),[1,3,6]);
  for(const c of cells)assert.ok(Math.abs(found.get(c.cell).km-bruteForce(c,route).km)<1e-7);
  assert.equal(found.get(2).km,0);
});

test('strict distance cutoffs intersect category, search and region without splitting a cell',()=>{
  const region='陕西',city='安康';
  const row=(id,lon,cat='restaurant_name')=>[id,region,city,city,id,cat,'restaurant',3200,lon];
  const rows={places:[row('a',10800),row('b',10810),row('c',10820),row('d',10820,'excluded')],
    comparisons:[[region,4,'']]};
  const index=readDirectory(rows,[{xyz:position(32,108)}]);
  // Boundary values are exact distances, not formatted strings.
  [...index.matches.values()].forEach((r,i)=>{r.km=[5,20,20.001][i]});
  const lookup=(km,category='all')=>findPlaces(index,region,city,category,km);
  assert.deepEqual([0,5,20].map(k=>lookup(k).records),[4,3,2]);
  assert.deepEqual(lookup(5).groups.map(g=>g.lon),[10820,10810]);
  assert.equal(lookup(20,'restaurant_name').records,1);
  assert.equal(lookup(20,'restaurant_name').counts.excluded,1);
  assert.equal(findPlaces(index,'北京',city,'all',5).records,0);
  assert.equal(findPlaces(index,'','b','all',20).records,0);
  assert.equal(index.all.length,4);
});

test('published directory filters use the full global KFC order, even near borders',()=>{
  const file=readFileSync(new URL('../../docs/tour.js',import.meta.url),'utf8');
  const previous=globalThis.window;
  let data;
  try{
    globalThis.window={FEAST:JSON.parse(file.match(/window\.FEAST=("[A-Za-z0-9+/=]+");/)[1])};
    data=unpack();
  }finally{
    if(previous===undefined)delete globalThis.window;
    else globalThis.window=previous;
  }
  const route=routeFor(data,'kfc','fieldcheck'), index=readDirectory(data.directory,route);
  assert.equal(index.matches.size,index.cells.size);
  checkCitations(index,route);
  const cells=[...index.cells.values()];
  const border=cells.filter(g=>index.matches.get(g.cell).stop.cc!=='CN');
  // FEAST_DIRECTORY_ALL=1 node --test web/tests/directory-gap.test.mjs
  const sample=process.env.FEAST_DIRECTORY_ALL==='1'?cells:
    cells.filter((_,i)=>i%233===0).concat(border);
  for(const g of sample){
    const {seq,km}=bruteForce(g,route),found=index.matches.get(g.cell);
    assert.equal(found.seq,seq);
    assert.ok(Math.abs(found.km-km)<1e-7);
    assert.equal(found.stop,route[seq-1]);
  }
  for(const gap of [0,5,20]){
    const result=findPlaces(index,'','','all',gap);
    const expected=cells.filter(g=>!gap||index.matches.get(g.cell).km>gap);
    assert.equal(result.groups.length,expected.length);
    assert.equal(result.records,expected.reduce((n,g)=>n+g.items.length,0));
    assert.equal(result.records,result.counts.all);
    if(gap)result.groups.forEach((g,i)=>{
      if(i)assert.ok(index.matches.get(g.cell).km<=index.matches.get(result.groups[i-1].cell).km);
    });
  }
});

function checkCitations(index,route){
  const [headers,...lines]=readFileSync(new URL('../../sources/regional/citations.csv',import.meta.url),'utf8').trim().split(/\r?\n/);
  const names=headers.split(',');
  const record=lines.map(line=>Object.fromEntries(line.split(',').map((v,i)=>[names[i],v])));
  assert.equal(index.evidence.size,600);
  assert.equal(index.references.size,600);
  assert.equal(index.exceptions.length,55);
  assert.equal(index.exceptions[0].id,'GZ3159');
  assert.equal(record.length,index.evidence.size);
  const byCode=new Map(index.all.map(p=>[p.id,p]));
  for(const row of record){
    const origin=byCode.get(row.code),link=index.evidence.get(row.code),nearest=index.matches.get(origin.cell);
    assert.equal(link.stop.id,row.station_id);
    assert.equal(link.seq,Number(row.kfc_seq));
    assert.equal(link.stop,route[link.seq-1]);
    assert.equal(index.references.get(link.stop.id),row.code);
    assert.equal(nearest.stop.id,row.nearest_id);
    assert.equal(nearest.seq,Number(row.nearest_kfc_seq));
    assert.equal(index.exceptions.includes(origin),row.different==='1');
    assert.ok(Math.abs(link.km*1000-Number(row.cited_m))<=.000501);
    assert.ok(Math.abs(nearest.km*1000-Number(row.nearest_m))<=.000501);
    assert.ok(Math.abs(distance(nearest.stop,link.stop)*1000-Number(row.between_m))<=.000501);
    const {badges,scale,bar,pixels}=evidencePlot(origin,link,nearest);
    assert.ok(Math.abs(bar*scale-pixels)<1e-7&&pixels<=70);
    assert.equal(badges.length,2+Number(row.different));
    const separation=(p,q)=>Math.hypot(p.x-q.x,p.y-q.y);
    for(const [i,b] of badges.entries()){
      assert.ok(b.label.x>=42&&b.label.x<=353&&b.label.y>=19&&b.label.y<=224);
      for(const other of badges){
        if(b!==other)assert.ok(separation(other.label,b.label)>=49);
        assert.ok(separation(other.point,b.label)>29);
      }
      const expect=[0,link.km,nearest.km][i]*1000;
      assert.ok(Math.abs(separation(b.point,badges[0].point)/scale-expect)<1e-6);
    }
  }
}
