import assert from 'node:assert/strict';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import {build} from 'esbuild';
import {createElement} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';

const {outputFiles:[js]}=await build({
  stdin:{resolveDir:fileURLToPath(new URL('../src/',import.meta.url)),contents:
    'export * from "./StationRibbon"; export * from "./segment"; export {legLabel} from "./TripTrack";'},
  loader:{'.txt':'text','.css':'empty','.svg':'dataurl'},platform:'node',packages:'external',
  format:'cjs',jsx:'automatic',bundle:true,write:false
});
const mod={exports:{}};
new Function('module','require',js.text)(mod,createRequire(import.meta.url));
const {StationRibbon,stationWindow,segment,segmentLabel,legLabel}=mod.exports;
const point=(id,brand,lat,lon)=>({id,brand,lat,lon,country:'澳大利亚',city:'Baulkham Hills',address:id});
const a=point('m-159d29344598e','mcd',-33.733334,150.962502);
const b=point('k-0fd0561421a15','kfc',-33.7333333,150.9625);
const c=point('same-pin','mcd',b.lat,b.lon);

test('ribbon preserves the actual first and last stop without wrapping',()=>{
  for(const count of [1,2,3,4,5,6,67197,67458,67666]){
    for(const at of new Set([0,Math.floor(count/2),count-1])){
      const wide=stationWindow(count,at,5),narrow=stationWindow(count,at,3);
      assert.equal(wide.length,Math.min(count,5));
      assert.equal(narrow.length,Math.min(count,3));
      assert.ok(wide[0]>=0&&wide.at(-1)<count);
      assert.ok(wide.every((i,j)=>i===wide[0]+j));
      assert.ok(narrow.every((i,j)=>i===narrow[0]+j&&wide.includes(i)));
      for(const i of [at-1,at,at+1])if(i>=0&&i<count)assert.ok(narrow.includes(i));
    }
  }
});

test('Norwest Marketown is below a metre but never a shared pin',()=>{
  const leg=segment(a,b);
  assert.ok(Math.abs(leg.km-.000200658)<1e-8);
  assert.equal(leg.shared,false);
  assert.equal(leg.text,'<1 米');
  assert.equal(leg.label,'不足 1 米');
  assert.deepEqual(segment(b,a),leg);
  assert.equal(legLabel([a,b,c],0),'路线起点');
  assert.equal(legLabel([a,b,c],1),'本段不足 1 米');
  assert.equal(legLabel([a,b,c],2),'同一坐标 · 0 米');
  assert.equal(segment(b,c).shared,true);
  assert.equal(segment(b,c).text,'0 米');
});

test('distances do not round across a metre or kilometre threshold',()=>{
  assert.equal(segmentLabel(.000999),'不足 1 米');
  assert.equal(segmentLabel(.001),'1 米');
  assert.equal(segmentLabel(.04505),'45 米');
  assert.equal(segmentLabel(.99949),'999 米');
  for(const km of [.9995,.999561801,.999823354,.999862999,.999734155]){
    assert.equal(segmentLabel(km),'不足 1 公里');
    assert.equal(segmentLabel(km,true),'<1 km');
  }
  assert.equal(segmentLabel(1),'1.00 公里');
  assert.equal(segmentLabel(63.51875),'63.5 公里');
});

test('station numbers, accessible labels and symbols follow a reordered itinerary',()=>{
  const render=(seq,at)=>renderToStaticMarkup(createElement(StationRibbon,{seq,at,go:()=>{}}));
  assert.equal(render([a],0),'');
  const view=render([c,b,a],1);
  assert.match(view,/本站，第 2 站，肯德基/);
  assert.match(view,/前往第 3 站，麦当劳/);
  assert.match(view,/距第 2 站 不足 1 米/);
  assert.match(view,/距第 1 站为 0 米，共用坐标/);
  assert.match(view,/间距不按比例/);
  assert.equal(view.match(/aria-current="step"/g)?.length,1);
  assert.equal(view.match(/<button/g)?.length,2);
  assert.equal(view.match(/sr-shared/g)?.length,1);
  assert.equal(view.match(/sr-short/g)?.length,1);
  assert.equal(view.match(/dot-kfc/g)?.length,1);
  assert.equal(view.match(/dot-mcd/g)?.length,2);
});
