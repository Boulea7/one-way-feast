// Run with node --test web/relief.test.mjs
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {inflateSync} from 'node:zlib';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
const {outputFiles:[js]}=await build({
  entryPoints:[fileURLToPath(new URL('./src/relief.ts',import.meta.url))],
  platform:'browser',format:'esm',bundle:true,write:false
});
const {projectRelief,relief}=await import('data:text/javascript;base64,'+Buffer.from(js.contents).toString('base64'));

const grids=JSON.parse(readFileSync(new URL('./src/land/grids.json',import.meta.url),'utf8'));
const view={cx:.413,cy:.512,span:.55,angle:0,width:810,height:600};
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,`${a} ≠ ${b}`);
for(const [name,f] of Object.entries(grids)){
  f.mesh=inflateSync(Buffer.from(f.mesh,'base64'));
  test(name+' grid and plan view agree with texture dimensions',()=>{
    assert.equal(f.mesh.length,f.rows*f.cols);
    const {width,height,span,cx,cy}=view;
    for(const [u,v] of [[0,0],[1,1],[.536,.321]]){
      const [x,y]=projectRelief(f,view,u,v);
      close(x,width/2+(u-cx)*width/span);
      close(y,height/2+(v-cy)*width/span*f.h/f.w);
    }
  });
  test(name+' pivot stays at screen center for every inclination',()=>{
    for(const angle of [0,15,30,45,55]){
      const [x,y]=projectRelief(f,{...view,angle},view.cx,view.cy);
      close(x,view.width/2);
      close(y,view.height/2);
    }
  });
}

test('triangles share a level diagonal and interpolate the summit on the southeast face',()=>{
  const f={cols:2,rows:2,w:1,h:1,hmax:1000,mesh:Uint8Array.of(0,0,0,255)};
  const v={...view,cx:.5,cy:.5,angle:45};
  const [x,y]=projectRelief(f,v,.75,.5);
  const depth=.25*.05*Math.SQRT1_2;
  const scale=v.width/(v.span-.42*Math.SQRT1_2*depth);
  close(x,v.width/2+.25*scale);
  close(y,v.height/2-depth*scale);
  close(projectRelief(f,v,.25,.5)[1],v.height/2);
});

test('unavailable context selects the planar fallback',()=>{
  assert.equal(relief({getContext:()=>null},null,null),null);
});
