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
const {closestStops,readDirectory,findPlaces,position,routeFor,unpack}=await import(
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
