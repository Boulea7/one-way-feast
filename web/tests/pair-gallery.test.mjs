import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import {createElement} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';

const {outputFiles:[js]}=await build({
  stdin:{contents:'export * from "./pair-gallery";export {default as PairGallery} from "./PairGallery";',
    resolveDir:fileURLToPath(new URL('../src/',import.meta.url))},
  loader:{'.txt':'text','.svg':'dataurl','.css':'empty'},platform:'node',packages:'external',
  format:'cjs',jsx:'automatic',bundle:true,write:false
});
const mod={exports:{}};
new Function('module','require',js.text)(mod,createRequire(import.meta.url));
const {PairGallery,pairs,pairIndex,findPairs,filmPair,sceneForStop,visitNumbers}=mod.exports;
const stops=pairs.flatMap(p=>p.stops);

test('a frame link without a pinned pair follows the two scenes',()=>{
  for(const t of [0,4,11+23/24,23,31.95])assert.equal(filmPair(t),'秦皇岛');
  for(const t of [12,18,22+23/24])assert.equal(pairIndex(filmPair(t)),pairIndex('TH261'));
});

test('only photographed stops seek to their own scenes, other pairs start at the overview',()=>{
  assert.equal(sceneForStop('not-a-stop'),undefined);
  const times=stops.map(s=>sceneForStop(s.id).t);
  assert.deepEqual(times.filter(t=>t!==23).sort((a,b)=>a-b),[4,6,12,17.5]);
  assert.equal(times.filter(t=>t===23).length,94);
  for(const {id} of stops)assert.equal(sceneForStop(id).title,pairs[pairIndex(id)].title);
});

test('Shared coordinates · 49 pairs backed by 98 separate records and source links',()=>{
  assert.equal(pairs.length,49);
  assert.equal(new Set(pairs.map(p=>p.lat+','+p.lon)).size,49);
  assert.equal(new Set(stops.map(p=>p.id)).size,98);
  assert.equal(new Set(stops.map(p=>p.url)).size,98);
  assert.deepEqual(pairs.filter(p=>p.stops[0].brand===p.stops[1].brand).map(p=>p.city),['曼谷']);
  const files=new Map();
  for(const [i,pair] of pairs.entries()){
    assert.equal(pair.stops.length,2);
    assert.equal(pairIndex(pair.title),i);
    assert.equal(pairIndex(String(i+1)),i);
    for(const {file,line,key,url,id} of pair.stops){
      assert.equal(pairIndex(id),i);
      if(!files.has(file))files.set(file,readFileSync(new URL('../../'+file,import.meta.url),'utf8').split(/\r?\n/));
      const row=files.get(file)[line-1];
      assert.ok(row?.includes(key),file+' '+line+' '+key);
      assert.match(url,/^https:\/\//);
      if(url.startsWith('https://github.com/'))assert.ok(url==='https://github.com/Boulea7/one-way-feast/blob/v1.9.0/'+file+'#L'+line,url);
      else assert.ok(row.includes(url),url);
    }
  }
});

test('Shared coordinates · city, venue, full-width units and multiple results',()=>{
  assert.equal(findPairs('桂林').length,2);
  assert.equal(findPairs('桂林 高新')[0].venue,'高新万达广场');
  assert.equal(findPairs('秦皇岛 １０３３')[0].city,'秦皇岛');
  assert.equal(findPairs('WROCLAVIA')[0].city,'弗罗茨瓦夫');
  assert.equal(findPairs('没有这座城').length,0);
  assert.equal(findPairs('  ').length,49);
  assert.equal(pairIndex('missing'),0);
});

test('Shared coordinates · the route may reverse, insert a stop, or omit a shop',()=>{
  const [a,b]=pairs[pairIndex('曼谷')].stops;
  assert.equal(a.brand,'mcd');
  assert.equal(b.brand,'mcd');
  assert.equal(visitNumbers(null).size,0);
  assert.deepEqual([...visitNumbers([b,{id:'other',brand:'mcd'},a])],[[b.id,1],[a.id,3]]);
  assert.deepEqual([...visitNumbers([a,{...b,brand:'kfc'}])],[[a.id,1]]);
  assert.equal(visitNumbers(stops).size,98);
});

test('Shared coordinates · both original links and live route numbers are rendered independently',()=>{
  const show=(initialPair,route)=>renderToStaticMarkup(createElement(PairGallery,{initialPair,route,onVisit:()=>{}}));
  const [a,b]=pairs[pairIndex('曼谷')].stops;
  const html=show(b.id,[b,a]);
  assert.match(html,/首层 · Siam Paragon.*第 2 站.*五楼 · Paragon Cineplex.*第 1 站/);
  assert.ok(html.includes(a.url)&&html.includes(b.url));
  assert.match(html,/步行距离未测/);
  const waiting=show('秦皇岛',null);
  assert.match(waiting,/1025、1026铺.*1033铺/);
  assert.equal(waiting.match(/>暂无站序</g)?.length,2);
});

test('Shared coordinates · deep links distinguish shop codes from tour numbers and ID fragments',()=>{
  for(const key of ['曼谷','TH231','ＴＨ２６１','mcd-TH261','Siam Paragon','Paragon Cineplex']){
    assert.equal(pairIndex(key),2,key);
    assert.deepEqual(findPairs(key).map(p=>p.city),['曼谷'],key);
  }
  assert.deepEqual(findPairs('桂林高新万达').map(p=>p.venue),['高新万达广场']);
  assert.deepEqual(findPairs('秦皇岛 1025、1026').map(p=>p.city),['秦皇岛']);
  assert.equal(pairIndex('70271'),0);
  assert.equal(findPairs('70271')[0].venue,'Wroclavia 购物中心');
  assert.equal(findPairs('McDonald’s').length,49);
  assert.equal(findPairs('kfc').length,48);
  assert.equal(findPairs('265c0e1b').length,0);
  for(const stop of stops)assert.equal(findPairs(stop.id).length,1);
  const html=renderToStaticMarkup(createElement(PairGallery,{
    initialPair:'th261',route:[...stops].reverse(),onVisit:()=>{}
  }));
  assert.match(html,/id="pair-gallery"/);
  assert.match(html,/共 49 组，第 3 组/);
  assert.match(html,/<small>TH231<\/small>.*首层 · Siam Paragon.*第 94 站.*<small>TH261<\/small>.*五楼 · Paragon Cineplex.*第 93 站/);
});
