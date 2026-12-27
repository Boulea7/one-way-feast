import {deflateSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {build} from 'esbuild';
import {openingPage} from './opening.mjs';
import {copyFile,readFile,writeFile,mkdir} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
await mkdir('../docs',{recursive:true});
const ice=await readFile('src/iceland.webp');
const iceKey=createHash('sha256').update(ice).digest('hex').slice(0,12);
const result=await build({
  // A CSS background in the optional puzzle should never block the first paint.
  plugins:[{name:'local-puzzle',setup(b){
    b.onResolve({filter:/iceland\.webp$/},()=>({path:'./terrain/iceland.webp?v='+iceKey,external:true}));
  }}],
  entryPoints:['src/atlas.tsx'],outfile:'../docs/atlas.js',bundle:true,format:'iife',target:'es2022',
  platform:'browser',minify:true,legalComments:'eof',jsx:'automatic',metafile:true,
  loader:{'.vtt':'text','.txt':'text','.svg':'dataurl','.webp':'dataurl','.woff2':'dataurl'},define:{'process.env.NODE_ENV':'"production"'}
});
await copyFile('public/icon.svg','../docs/icon.svg');
// Lazy, single-file relief sheets also work on file:// without a CORS exception.
const grids=JSON.parse(await readFile('src/land/grids.json','utf8'));
await mkdir('../docs/terrain',{recursive:true});
await writeFile('../docs/terrain/iceland.webp',ice);
for(const key of ['yushu','sonla','dahab']){
  const bitmap=await readFile('src/land/'+key+'.webp');
  const payload={...grids[key],url:'data:image/webp;base64,'+bitmap.toString('base64')};
  await writeFile('../docs/terrain/'+key+'.js','(window.FEAST_LAND ||= {})["'+key+'"]='+JSON.stringify(payload)+';\n');
}
const roadData=await readFile('src/land/roads.json');
const roads={
  data:deflateSync(roadData,{level:9}).toString('base64'),
  bells:deflateSync(await readFile('src/land/bells.pcm'),{level:9}).toString('base64'),
  url:'data:image/webp;base64,'+(await readFile('src/land/roads.webp')).toString('base64')
};
await writeFile('../docs/terrain/roads.js','window.FEAST_ROADS='+JSON.stringify(roads)+';\n');
const summary=JSON.parse(await readFile('../data/fieldcheck/summary.json','utf8'));
let html=openingPage(await readFile('index.html','utf8'),summary);
for(const file of ['atlas.js','tour.js','atlas.css','icon.svg']){
  const hash=createHash('sha256').update(await readFile('../docs/'+file)).digest('hex').slice(0,12);
  html=html.replaceAll('./'+file+'"','./'+file+'?v='+hash+'"');
}
await writeFile('../docs/index.html',html);
await writeFile('../docs/.nojekyll','');
await copyFile('../NOTICE.txt','../docs/NOTICE.txt');
const deps=new Set(Object.keys(result.metafile.inputs).filter(x=>x.startsWith('node_modules/')).map(x=>{
  const a=x.split('/');return a[1][0]==='@'?a.slice(1,3).join('/'):a[1];
}));
let text='--- coss/ui (adapted components, see web/DESIGN.md) ---\n'+await readFile('licenses/coss.txt','utf8');
text+='\n--- Noto Serif SC and Noto Sans SC (subsets) ---\n'+await readFile('src/type/OFL.txt','utf8');
for(const dep of [...deps].sort()){
  const dir='node_modules/'+dep+'/';
  const pkg=JSON.parse(await readFile(dir+'package.json','utf8'));
  let license='';
  for(const name of ['LICENSE','LICENSE.md','LICENSE.txt','license','LICENSE-MIT','LICENSE-MIT.txt']){
    try{license=await readFile(dir+name,'utf8');break}catch{}
  }
  if(!license&&dep==='qrcode-generator'&&pkg.license==='MIT'){
    license=await readFile('licenses/qrcode-generator.txt','utf8');
  }
  if(!license)throw new Error('Review third-party license: '+dep);
  text+='\n--- '+dep+' '+pkg.version+' ---\n'+license+'\n';
}
await writeFile('../docs/web-licenses.txt',text.replace(/[ \t]+(?=\r?$)/gm,'').trimEnd()+'\n');
console.log('Wrote offline atlas and notices for '+deps.size+' bundled dependencies.');
