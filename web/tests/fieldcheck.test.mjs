// The normal release tests compare every published stop. These fixtures cover
// rank shifts and unreported markets even when a batch contains additions only.
import assert from 'node:assert/strict';
import {gzipSync} from 'node:zlib';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';

const {outputFiles:[js]}=await build({
  stdin:{contents:'export * from "./data";export * from "./additions";',
         resolveDir:fileURLToPath(new URL('../src/',import.meta.url))},
  loader:{'.txt':'text'},platform:'browser',format:'esm',bundle:true,write:false
});
const {unpack,marketsFor}=await import('data:text/javascript;base64,'+Buffer.from(js.contents).toString('base64'));

test('rank deltas survive deletions, reversals and a replacement at the end of the pool',()=>{
  const revised={both:[4,0,3,2,1],kfc:[4,0],mcd:[1,2,3]};
  // Old slots 0, 2 and 4 become 0, 1 and 2. Append two new rows in slots 3 and 4.
  const encoded={both:[3,-2,-1,8,1],kfc:[1,-1,5],mcd:[7,-6]};
  const blob={nodes:[],cities:[],editions:{plans:{revised,fieldcheck:encoded},fieldcheck:{retiredSlots:[1,3]}}};
  const previous=globalThis.window;
  try{
    globalThis.window={FEAST:gzipSync(JSON.stringify(blob)).toString('base64')};
    const {plans}=unpack().editions;
    assert.deepEqual(plans.revised,revised);
    assert.deepEqual(plans.fieldcheck,{both:[1,0,2,3,4],kfc:[0,2,3],mcd:[4,1]});
  }finally{
    if(previous===undefined)delete globalThis.window;
    else globalThis.window=previous;
  }
});

test('market counts include new regions without inventing a benchmark or double-counting groups',()=>{
  const data={markets:[['ES','mcd',12,14,'2025-12-31',2]],editions:{stats:{fieldcheck:{routes:{
    mcd:{additional_points:{ES:1}},kfc:{additional_points:{AD:1}}
  }}}}};
  assert.deepEqual(marketsFor(data,'fieldcheck'),[
    ['ES','mcd',13,14,'2025-12-31',2],['AD','kfc',1,null,null,null]
  ]);
});
