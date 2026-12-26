// Reconstruct the lazy sheet in memory, including its eight glass notes.
import assert from 'node:assert/strict';
import {deflateSync} from 'node:zlib';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {readFileSync} from 'node:fs';
import {build} from 'esbuild';
const {outputFiles:[js]}=await build({
  entryPoints:[fileURLToPath(new URL('./src/roadSurvey.ts',import.meta.url))],
  platform:'browser',format:'esm',bundle:true,write:false
});
const {unpackRoads,modes,stations,passage,between,whichPin,detailView,Chimes}=await import(
  'data:text/javascript;base64,'+Buffer.from(js.contents).toString('base64'));
const read=path=>readFileSync(new URL(path,import.meta.url));
const compressed=file=>deflateSync(read('./src/land/'+file)).toString('base64');
const original=JSON.parse(read('../data/iceland-roads/routes.json'));
const sample=JSON.parse(read('../data/iceland.json'));
const land=unpackRoads({data:compressed('roads.json'),bells:compressed('bells.pcm')});
const {stops,cases,focus,grid,chimes}=land;

test('ÍslandsDEM sheet and eight IDs agree with the archived study',()=>{
  assert.deepEqual([grid.cols,grid.rows,grid.w,grid.h],[521,291,104000,58000]);
  assert.ok(grid.hmax>600&&grid.hmax<2000);
  assert.deepEqual(Object.values(stops).map(p=>p.id),sample.nodes);
  assert.deepEqual([...cases.sphere.order].map(k=>stops[k].id),sample.order);
  assert.equal(cases.sphere.mm,Math.round(sample.distance_km*1e6));
  assert.equal(land.time,original.roads_utc);
  assert.ok(land.attribution.includes('OpenStreetMap'));
});
for(const rule of modes){
  const trip=cases[rule];
  test(rule+' reaches each access point, preserving all segments and distinct labels',()=>{
    const key=whichPin(rule);
    assert.equal(trip.legs.length,7);
    assert.equal([...trip.order].sort().join(''),'ABCDEFGH');
    const ref=original.routes[rule];
    if(ref){
      assert.equal(trip.mm,ref.mm);
      assert.equal(trip.order,ref.order);
      assert.equal(trip.overlap,ref.repeat_mm);
      assert.equal(trip.vertices,ref.unique_nodes);
      assert.equal(trip.edges,ref.edges);
    }
    for(const [i,leg] of trip.legs.entries()){
      assert.equal(leg.pair,trip.order.slice(i,i+2));
      assert.deepEqual(leg.xy[0],stops[trip.order[i]][key]);
      assert.deepEqual(leg.xy.at(-1),stops[trip.order[i+1]][key]);
      if(ref){
        assert.equal(leg.mm,ref.legs[i].mm);
        assert.equal(leg.xy.length,ref.legs[i].xy.length);
      }
      assert.ok(leg.xy.every(([x,y])=>0<x&&x<grid.w&&0<y&&y<grid.h));
      assert.deepEqual(between(leg.xy,0),leg.xy[0]);
      assert.deepEqual(between(leg.xy,1),leg.xy.at(-1));
    }
    assert.equal(passage(trip.beats,-.1),0);
    assert.equal(passage(trip.beats,34),7);
    for(let k=0;k<8;k++){
      const t=trip.beats[k];
      assert.equal(passage(trip.beats,t),k);
      if(k>0){
        const t0=trip.beats[k-1];
        assert.ok(t>t0);
        assert.equal(passage(trip.beats,(t+t0)/2),k-.5);
      }
    }
    for(const [w,h] of [[302,218],[361,233],[510,306],[717,418]]){
      for(const angle of [0,21,39]){
        const {markers,paths}=stations(land,rule,w,h,angle);
        for(const [i,a] of markers.entries()){
          assert.ok(a.x>0&&a.y>0&&a.x<w&&a.y<h);
          assert.ok(a.lx>16&&a.ly>16&&a.lx<w-16&&a.ly<h-16);
          for(const b of markers.slice(i+1))assert.ok(Math.hypot(a.lx-b.lx,a.ly-b.ly)>40);
          assert.deepEqual([a.x,a.y],i<7?paths[i][0]:paths[6].at(-1));
        }
      }
    }
  });
}

test('The four studs, two junctions and three single exits are backed by exact geometry',()=>{
  const loop=detailView(land,'baseline','loop');
  assert.deepEqual(loop.legs.map(l=>l.pair),['BD','DA']);
  assert.equal(focus.studs.length,4);
  for(const l of loop.legs){
    const at=l.xy.findIndex(v=>v[0]===focus.studs[0][0]&&v[1]===focus.studs[0][1]);
    assert.deepEqual(l.xy.slice(at,at+4),focus.studs);
  }
  assert.equal(cases.baseline.overlap,17676);
  assert.equal(cases.strict.mm-cases.baseline.mm,39158);
  assert.equal(cases.detour.mm-cases.baseline.mm,106035);
  assert.equal(cases.strict.overlap,0);
  assert.equal(cases.detour.repeats.length,0);
  assert.deepEqual(cases.detour.legs.slice(0,6),cases.baseline.legs.slice(0,6));
  assert.equal(cases.strict.repeats.length,2);
  for(const [spot,pairs] of [['j1',['GH','HE']],['j2',['HE','EC']]]){
    const site=detailView(land,'strict',spot);
    assert.deepEqual(site.legs.map(l=>l.pair),pairs);
  }
  for(const spot of 'BDG'){
    const site=detailView(land,'near',spot);
    assert.equal(site.port.length,2);
    assert.equal(site.legs.length,2);
    assert.ok(site.context.length>0);
    assert.equal(stops[spot].nearMM,original.stops[spot].near_mm);
    assert.equal(stops[spot].streetMM,original.stops[spot].street_mm);
    assert.ok(stops[spot].nearMM<stops[spot].streetMM);
  }
});

test('The audible pitches agree with the labels, in the glass register',()=>{
  assert.equal(chimes.length,8*36000);
  for(const [k,n] of Object.values(stops).entries()){
    const f=440*2**(([76,78,88,79,90,83,81,86][k]-69)/12);
    assert.equal(n.pitch,['E5','F#5','E6','G5','F#6','B5','A5','D6'][k]);
    const power=freq=>{
      let s=0,c=0;
      for(let i=0;i<18000;i++){
        const a=2*Math.PI*freq*i/24000,x=chimes[k*36000+i];
        s+=x*Math.sin(a);c+=x*Math.cos(a);
      }
      return Math.hypot(s,c);
    };
    assert.ok(power(f)>15*power(f*.5));
    assert.ok(power(f)>5*power(f*1.03));
  }
});

test('A late AudioContext.resume cannot start stale music after changing modes',async()=>{
  let unlock;
  let submitted=0;
  const ready=new Promise(r=>{unlock=r});
  const player=new Chimes(chimes);
  player.context={state:'suspended',resume:()=>ready,createBuffer:()=>{submitted++}};
  const pending=player.play('ABC',[0,.5,1]);
  player.stop();
  unlock();
  assert.equal(await pending,null);
  assert.equal(submitted,0);
});
