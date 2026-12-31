import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import {createElement} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';

const {outputFiles:[js]}=await build({
  entryPoints:[fileURLToPath(new URL('../src/LinpingInset.tsx',import.meta.url))],
  platform:'node',packages:'external',format:'cjs',jsx:'automatic',bundle:true,write:false
});
const mod={exports:{}};
new Function('module','require',js.text)(mod,createRequire(import.meta.url));
const {linpingProjection,LinpingInset}=mod.exports;
const read=path=>readFileSync(new URL('../../'+path,import.meta.url),'utf8');
const {routes,candidate}=JSON.parse(read('sources/field/dec_linping/result.json'));
const plates=JSON.parse(read('sources/field/dec_linping/map/plates.json'));

test('Linping maps follow the actual insertion neighbours in both itineraries',()=>{
  for(const mode of ['mcd','both']){
    const {before,after,positions}=routes[mode];
    const path=read('data/fieldcheck/'+mode+'.csv').trimEnd().split('\n');
    assert.equal(positions,path.length);
    assert.equal(after.seq,before.seq+1);
    for(const {seq,id} of [before,after])assert.equal(path[seq].split(',')[1],id);
    const {project}=linpingProjection(mode);
    for(const p of [before,after,candidate]){
      const {x,y}=project(p);
      assert.ok(x>20&&x<460&&y>20&&y<244,'All three points must remain in view');
    }
    for(const insert of [false,true]){
      const html=renderToStaticMarkup(createElement(LinpingInset,{mode,insert}));
      for(const {seq} of [before,after])assert.ok(html.includes('第 '+seq.toLocaleString('en-US')+' 站'));
      assert.ok(html.includes(insert?'经过临平待核点':'直接'));
      assert.equal(html.includes('局部 ×10'),mode==='mcd');
    }
  }
});

test('Linping close-up shares its source and separates the two nearby markers',()=>{
  assert.equal(plates.detail.sha256,plates.mcd.sha256);
  const {project,scale}=linpingProjection('detail');
  assert.ok(Math.abs(scale-10*linpingProjection('mcd').scale)<1e-9);
  const a=project(routes.mcd.before),b=project(candidate);
  assert.ok(a.y-b.y>70);
  for(const {x,y} of [a,b])assert.ok(x>160&&x<190&&y>52&&y<212);
  const local=linpingProjection('both').project;
  const {before,after}=routes.both;
  assert.ok(local(candidate).y-local(after).y>45);
  assert.ok(local(before).y-local(candidate).y>45);
});
