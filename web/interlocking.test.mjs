// Run: node web/interlocking.test.mjs
// To refresh web/src/interlocking.json from the reviewed example, run at the repository root:
// python3 -B solver/path/two_regions.py | python3 -c 'import json,sys;print(json.dumps(json.load(sys.stdin),ensure_ascii=False,separators=(",",":")))' > web/src/interlocking.json
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';

const file=name=>new URL(name,import.meta.url);
const {outputFiles:[js]}=await build({
  entryPoints:[fileURLToPath(file('./src/rail-points.ts'))],
  platform:'browser',bundle:true,format:'esm',write:false
});
const api=await import('data:text/javascript;base64,'+Buffer.from(js.contents).toString('base64'));
const {bySeq,changes,states,stations,zones,entry,exit,total,separation,saved,tracks,diagram}=api;
const route=readFileSync(file('../data/updates/kfc.csv'),'utf8').trimEnd().split(/\r?\n/).map(s=>s.split(','));
const close=(a,b,eps=1e-6)=>assert.ok(Math.abs(a-b)<=eps,a+' ≠ '+b);

function distance(a,b){
  const p=bySeq.get(a),q=bySeq.get(b),k=Math.PI/180;
  const h=Math.sin((q.lat-p.lat)*k/2)**2+Math.cos(p.lat*k)*Math.cos(q.lat*k)*Math.sin((q.lon-p.lon)*k/2)**2;
  return 12742.0176*Math.asin(Math.sqrt(h));
}
const edge=([a,b])=>Math.min(a,b)+'-'+Math.max(a,b);

test('all 17 terminals use the supplement order and both local diagrams preserve the exchanged edges',()=>{
  assert.equal(total,24159);
  assert.equal(route.length,total+1);
  assert.equal(stations.length,17);
  assert.equal(bySeq.size,17);
  for(const {seq,id} of stations){
    assert.equal(route[seq][0],String(seq));
    assert.equal(route[seq][1],id);
  }
  const points=zones.map(({id})=>{
    const {remove,add,old_km,new_km}=changes[id];
    const {coords,original,replacement}=diagram(id);
    assert.deepEqual(remove.flat().sort(),add.flat().sort());
    assert.equal(remove.length,id==='OK'?4:5);
    for(const [edges,km,path] of [[remove,old_km,original],[add,new_km,replacement]]){
      close(edges.reduce((sum,[a,b])=>sum+distance(a,b),0),km);
      const xy=new Map(coords.map(({seq,x,y})=>[seq,x.toFixed(2)+' '+y.toFixed(2)]));
      assert.ok(coords.every(p=>p.x>5&&p.x<315&&p.y>5&&p.y<163));
      assert.ok(!path.includes('undefined'));
      assert.equal(path,edges.map(([a,b])=>'M'+xy.get(a)+'L'+xy.get(b)).join(' '));
    }
    return coords.map(p=>p.seq);
  });
  assert.deepEqual(new Set(points.flat()),new Set(bySeq.keys()));
  close(Math.min(...points[0].flatMap(a=>points[1].map(b=>distance(a,b)))),separation);
  close(distance(1963,1377),separation);
  close(Number(route[total][3]),states[0].edge_sum_km);
  close(saved,17.057135);
});

test('the keycaps reconnect the nine cuts exactly in all four switch combinations',()=>{
  assert.deepEqual(states.map(s=>s.mask),[0,1,2,3]);
  assert.deepEqual(states.map(s=>s.open_stops),[24159,23948,23445,24159]);
  assert.deepEqual(states.map(s=>s.detached_cycles),[[],[211],[714],[]]);
  for(const state of states){
    const expected=[],actual=[];
    let cost=Number(route[total][3]);
    for(const {id,bit} of zones){
      const {add,remove,old_km,new_km}=changes[id];
      expected.push(...(state.mask&bit?add:remove));
      if(state.mask&bit)cost+=new_km-old_km;
    }
    close(state.edge_sum_km,cost,2e-6);
    const {cars}=tracks(state,775);
    const occupied=new Set();
    for(const detached of [false,true]){
      const row=cars.filter(c=>c.detached===detached);
      if(!row.length)continue;
      let sum=0,prior=detached?row.at(-1).end:entry;
      for(const item of row){
        actual.push([prior,item.start]);
        assert.equal(item.reversed,item.end<item.start);
        const sign=item.reversed?-1:1;
        for(let i=0;i<item.count;i++){
          const seq=item.start+sign*i;
          assert.ok(seq>entry&&seq<exit&&!occupied.has(seq));
          occupied.add(seq);
        }
        sum+=item.count;
        prior=item.end;
      }
      if(!detached){
        actual.push([prior,exit]);
        sum+=entry+total-exit+1;
      }
      assert.equal(sum,detached?state.detached_cycles[0]:state.open_stops);
    }
    assert.deepEqual(actual.map(edge).sort(),expected.map(edge).sort());
    assert.equal(occupied.size,exit-entry-1);
    assert.equal(state.valid,state.open_stops===total);
  }
});

test('phone, tablet and desktop preserve travel direction and do not stack keycaps',()=>{
  for(const width of [260,276,290,315,332,360,410,512,579,580,600,690,776]){
    for(const state of states){
      const {cars,carWidth,wide,main,loop}=tracks(state,width);
      assert.equal(cars.length,8);
      assert.ok(!main.includes('NaN'));
      if(!state.valid)assert.ok(loop.endsWith('Z')&&!loop.includes('NaN'));
      for(const c of cars){
        assert.ok(c.x>carWidth/2&&c.x<width-carWidth/2);
        for(const d of cars)if(d!==c&&c.y===d.y)assert.ok(Math.abs(c.x-d.x)>carWidth+5);
      }
      const words=state.paths.map((_,i)=>cars.filter(c=>c.detached===Boolean(i))
        .sort((a,b)=>a.y-b.y||(!wide&&state.valid&&a.y!==cars[0].y?b.x-a.x:a.x-b.x))
        .map(c=>c.reversed?c.name.toLowerCase():c.name).join(''));
      assert.deepEqual(words,state.paths);
    }
  }
});
