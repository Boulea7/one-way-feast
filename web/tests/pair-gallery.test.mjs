import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import {createElement} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';

const {outputFiles:[js]}=await build({
  stdin:{contents:'export * from "./venue";export * from "./pair-gallery";export {default as PairGallery} from "./PairGallery";',
    resolveDir:fileURLToPath(new URL('../src/',import.meta.url))},
  loader:{'.txt':'text','.svg':'dataurl','.css':'empty'},platform:'node',packages:'external',
  format:'cjs',jsx:'automatic',bundle:true,write:false
});
const mod={exports:{}};
new Function('module','require',js.text)(mod,createRequire(import.meta.url));
const {PairGallery,pairs,pairIndex,findPairs,filmPair,sceneForStop,visitNumbers,filmCount,addedCount,marketCounts}=mod.exports;
const stops=pairs.flatMap(p=>p.stops);

test('a frame link without a pinned pair follows the two scenes',()=>{
  for(const t of [0,4,11+23/24,23,31.95])assert.equal(filmPair(t),'秦皇岛');
  for(const t of [12,18,22+23/24])assert.equal(pairIndex(filmPair(t)),pairIndex('TH261'));
});

test('only photographed stops seek to their own scenes, other pairs start at the overview',()=>{
  assert.equal(sceneForStop('not-a-stop'),undefined);
  const times=stops.map(s=>sceneForStop(s.id).t);
  assert.deepEqual(times.filter(t=>t!==23).sort((a,b)=>a-b),[4,6,12,17.5]);
  assert.equal(times.filter(t=>t===23).length,stops.length-4);
  for(const {id} of stops)assert.equal(sceneForStop(id).title,pairs[pairIndex(id)].title);
});

test('the original 49 pairs stay first, every pair retains two source records',()=>{
  assert.equal(filmCount,49);
  assert.equal(pairs.length,filmCount+addedCount);
  assert.deepEqual(findPairs('',undefined,true),pairs.slice(filmCount));
  assert.equal(new Set(pairs.map(p=>p.lat+','+p.lon)).size,pairs.length);
  assert.equal(new Set(stops.map(p=>p.id)).size,stops.length);
  // Different stores may cite the same PDF. Require independent links per pair,
  // and a separate source record for each shop even when the document is shared.
  const citations=new Set();
  assert.deepEqual(pairs.slice(0,filmCount).filter(p=>p.stops[0].brand===p.stops[1].brand).map(p=>p.city),['曼谷']);
  const files=new Map();
  for(const [i,pair] of pairs.entries()){
    assert.equal(pair.added,i>=filmCount);
    assert.equal(pair.stops.length,2);
    assert.notEqual(pair.stops[0].url,pair.stops[1].url);
    assert.equal(pairIndex(pair.title),i);
    assert.equal(pairIndex(String(i+1)),i);
    for(const {file,line,key,url,id} of pair.stops){
      assert.equal(pairIndex(id),i);
      if(!files.has(file))files.set(file,readFileSync(new URL('../../'+file,import.meta.url),'utf8').split(/\r?\n/));
      const lines=files.get(file),row=lines[line-1];
      const ref=JSON.stringify([file,line,key,url]);
      assert.ok(!citations.has(ref),ref);
      citations.add(ref);
      assert.ok(row&&key&&row.includes(key),file+' '+line+' '+key);
      if(file.endsWith('.csv')){
        const column=lines[0].replace(/^\uFEFF/,'').replaceAll('"','').split(',').indexOf('id');
        if(column>=0){
          const fields=row.match(/(?:"(?:[^"]|"")*"|[^,]*)(?:,|$)/g);
          assert.equal(fields[column]?.replace(/[",]/g,''),id,file+' '+line+' '+id);
        }
      }
      assert.match(url,/^https:\/\//);
      if(url.startsWith('https://github.com/')){
        const tags=pair.added?['v1.9.0','v1.9.1','v1.9.2']:['v1.9.0'];
        assert.ok(tags.some(tag=>url==='https://github.com/Boulea7/one-way-feast/blob/'+tag+'/'+file+'#L'+line),url);
      }else assert.ok(row.includes(url),url);
    }
  }
});

test('Shared coordinates · city, venue, full-width units and multiple results',()=>{
  assert.equal(findPairs('桂林').filter(p=>!p.added).length,2);
  assert.equal(findPairs('桂林 高新')[0].venue,'高新万达广场');
  assert.equal(findPairs('秦皇岛 １０３３')[0].city,'秦皇岛');
  assert.equal(findPairs('WROCLAVIA')[0].city,'弗罗茨瓦夫');
  assert.equal(findPairs('没有这座城').length,0);
  assert.equal(findPairs('  ').length,pairs.length);
  assert.equal(pairIndex('missing'),0);
});

test('Shared coordinates · the route may reverse, insert a stop, or omit a shop',()=>{
  const [a,b]=pairs[pairIndex('曼谷')].stops;
  assert.equal(a.brand,'mcd');
  assert.equal(b.brand,'mcd');
  assert.equal(visitNumbers(null).size,0);
  assert.deepEqual([...visitNumbers([b,{id:'other',brand:'mcd'},a])],[[b.id,1],[a.id,3]]);
  assert.deepEqual([...visitNumbers([a,{...b,brand:'kfc'}])],[[a.id,1]]);
  assert.equal(visitNumbers(stops).size,stops.length);
});

test('Shared coordinates · both original links and live route numbers are rendered independently',()=>{
  const show=(initialPair,route)=>renderToStaticMarkup(createElement(PairGallery,{initialPair,route,onVisit:()=>{}}));
  const [a,b]=pairs[pairIndex('曼谷')].stops;
  const html=show(b.id,[b,a]);
  assert.match(html,/首层 · Siam Paragon.*第 2 站.*五楼 · Paragon Cineplex.*第 1 站/);
  assert.ok(html.includes(a.url)&&html.includes(b.url));
  assert.match(html,/步行距离未测/);
  if(addedCount){
    const latest=show(pairs.at(-1).stops[0].id,stops);
    assert.ok(latest.includes('片中 49 组 · v1.9.0'));
    assert.ok(latest.includes('只看新增 '+addedCount+' 组'));
    assert.ok(latest.includes('<b>新增</b>'));
    assert.ok(!html.includes('<b>新增</b>'));
  }else assert.ok(!html.includes('只看新增'));
  const waiting=show('秦皇岛',null);
  assert.match(waiting,/1025、1026铺.*1033铺/);
  assert.equal(waiting.match(/>暂无站序</g)?.length,2);
});

test('Shared coordinates · deep links distinguish shop codes from tour numbers and ID fragments',()=>{
  assert.equal(pairIndex('曼谷'),2);
  assert.deepEqual(findPairs('曼谷').filter(p=>!p.added).map(p=>p.city),['曼谷']);
  for(const key of ['TH231','ＴＨ２６１','mcd-TH261','Siam Paragon','Paragon Cineplex']){
    assert.equal(pairIndex(key),2,key);
    assert.deepEqual(findPairs(key).map(p=>p.city),['曼谷'],key);
  }
  assert.deepEqual(findPairs('桂林高新万达').map(p=>p.venue),['高新万达广场']);
  assert.deepEqual(findPairs('秦皇岛 1025、1026').map(p=>p.city),['秦皇岛']);
  assert.equal(pairIndex('70271'),0);
  assert.equal(findPairs('70271')[0].venue,'Wroclavia 购物中心');
  for(const [brand,term] of [['mcd','McDonald’s'],['kfc','kfc']]){
    assert.deepEqual(findPairs(term),pairs.filter(p=>p.stops.some(s=>s.brand===brand)));
  }
  assert.equal(findPairs('265c0e1b').length,0);
  for(const stop of stops)assert.equal(findPairs(stop.id).length,1);
  const html=renderToStaticMarkup(createElement(PairGallery,{
    initialPair:'th261',route:[...stops].reverse(),onVisit:()=>{}
  }));
  assert.match(html,/id="pair-gallery"/);
  assert.ok(html.includes(`共 ${pairs.length} 组，第 3 组`));
  const first=stops.length-4;
  assert.match(html,new RegExp(`<small>TH231</small>.*首层 · Siam Paragon.*第 ${first} 站.*<small>TH261</small>.*五楼 · Paragon Cineplex.*第 ${first-1} 站`));
});

test('each published zero leg connects exactly the two stores in a gallery entry',()=>{
  const route=readFileSync(new URL('../../data/fieldcheck/both.csv',import.meta.url),'utf8').trim().split(/\r?\n/).slice(1);
  const seen=new Set();
  let prior;
  for(const line of route){
    const [seq,id,km]=line.split(',');
    if(prior&&Number(km)===0){
      const pair=pairs[pairIndex(id)];
      assert.deepEqual(new Set(pair.stops.map(s=>s.id)),new Set([id,prior]),seq);
      assert.ok(!seen.has(pair.title));
      seen.add(pair.title);
    }
    prior=id;
  }
  assert.equal(seen.size,pairs.length);
});

test('station search uses the current joint tour and leaves bare unit numbers alone',()=>{
  const [first,second]=pairs[2].stops;
  const visits=visitNumbers([second,...Array(999).fill({id:'other',brand:'mcd'}),first]);
  for(const term of ['#1','#1001','＃１，００１','# 1,001']){
    assert.deepEqual(findPairs(term,visits),[pairs[2]]);
    assert.deepEqual(findPairs(term,visits,true),[]);
  }
  assert.deepEqual(findPairs('#2',visits),[]);
  assert.deepEqual(findPairs('#1'),[]);
  assert.equal(findPairs('1033',visits)[0].city,'秦皇岛');
});

test('country totals count pairs once, require both IDs and follow live order',()=>{
  const route=pairs.flatMap((p,i)=>p.stops.map(s=>({...s,cc:i===2?'TH':i===3?'PL':'CN'}))).reverse();
  const totals=()=>marketCounts(route,visitNumbers(route));
  assert.deepEqual(totals().map(({cc,count})=>[cc,count]),[['CN',pairs.length-2],['TH',1],['PL',1]]);
  route[0].cc='HK';
  assert.deepEqual(totals(),[]);
  route.shift();
  assert.deepEqual(totals(),[]);
  assert.deepEqual(marketCounts(null,new Map()),[]);
});

const {models,projectVenue}=mod.exports;
const buildings=[...new Set(models.values())];
test('all 72 zero-length legs have surveyed, linked host outlines including both brands',()=>{
  assert.equal(models.size,424);
  assert.equal(buildings.length,352);
  assert.equal(buildings.filter(x=>x.ids.length===2).length,72);
  for(const {stops:[a,b]} of pairs){
    const m=models.get(a.id);
    assert.ok(m);
    assert.equal(models.get(b.id),m);
    assert.deepEqual(m.ids,[a.id,b.id].sort());
  }
  assert.deepEqual(buildings.filter(m=>m.gap>0).map(m=>[m.ref,m.gap]),[['way/781138575',4.66]]);
  for(const m of buildings)assert.match(m.ref,/^way\/[1-9]\d*$/);
});

test('north-up diagrams preserve registered offsets in metres under a uniform scale',()=>{
  for(const m of buildings){
    const {points,pin,grid,bar,pitch,thick,orient}=projectVenue(m,0);
    assert.equal(thick,0);assert.ok(orient===0);assert.equal(pitch,1);
    assert.ok(grid>=12&&grid<=68);
    const metres=bar/grid;
    for(const [j,[x,y]] of points.entries()){
      const [east,north]=m.points[j];
      assert.ok(Math.abs((x-pin[0])*metres-east/100)<1e-7);
      assert.ok(Math.abs((pin[1]-y)*metres-north/100)<1e-7);
    }
  }
});

test('all 306 miniatures retain the pin and the visible walls through the full camera motion',()=>{
  for(const m of buildings)for(let i=0;i<=20;i++){
    const t=i/20;
    const {points,pin,top,thick,walls}=projectVenue(m,t);
    assert.ok(walls.length>0);
    assert.ok(!top.includes('NaN'));
    for(const [x,y] of points)assert.ok(x>27&&x<293&&y>12&&y+thick<188,m.ref);
    assert.ok(pin[1]-36.5*t>=0&&pin[1]<=182);
    for(const w of walls)assert.ok(w.dx>0&&w.light>0&&w.light<=1);
  }
});


test('each directory number printed in the new evidence opens the right pair in mixed and full-width text',()=>{
  for(const [index,p] of pairs.entries())if(p.added){
    const branch=p.stops.find(s=>s.brand==='kfc');
    const id=branch.url.match(/\/kfc-([A-Z]{2,3}\d{3,4})$/)[1];
    assert.equal(branch.branch,id);
    const full=[...id].map(c=>String.fromCharCode(c.charCodeAt(0)+0xfee0)).join('');
    for(const text of [id,id.toLowerCase(),full]){
      assert.deepEqual(findPairs(text),[p]);
      assert.deepEqual(findPairs(text,undefined,true),[p]);
      assert.equal(pairIndex(text),index);
    }
  }
});

test('a single-brand stop still shows the colours of the whole shared site',()=>{
  for(const {stops:[a,b]} of pairs){
    const ids=[a.id,b.id];
    const expected=a.brand===b.brand?a.brand:'both';
    for(const shop of [a,b]){
      assert.equal(mod.exports.siteBrand(ids,shop.brand),expected);
      assert.equal(mod.exports.siteBrand([shop.id],shop.brand),shop.brand);
    }
  }
  assert.equal(mod.exports.siteBrand(['unknown'],'mcd'),'mcd');
});
