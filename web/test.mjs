// Run from any directory after npm ci in web/. No files are generated.
import './interlocking.test.mjs';
import './relief.test.mjs';
import './roads.test.mjs';
import './tests/fieldcheck.test.mjs';
import './tests/mexico.test.mjs';
import {registerLinkTests} from './tests/links.mjs';
import {registerEditionAudits} from './tests/edition-audit.mjs';
import './tests/directory-gap.test.mjs';
import './tests/pair-gallery.test.mjs';
import './tests/linping.test.mjs';
import './tests/station-ribbon.test.mjs';
import {inflateSync} from 'node:zlib';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {resolveObjectURL} from 'node:buffer';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import {unzipSync} from 'fflate';

const read = path => readFileSync(new URL(path, import.meta.url), 'utf8');
const {outputFiles} = await build({
  stdin: {
    contents: 'export * from "./data"; export * from "./satara-plan"; export * from "./bookmarks"; export * from "./postcard"; export * from "./mauritius"; export * from "./door-maps"; export * from "./customRoute"; export * from "./review"; export * from "./addresses"; export * from "./nearby"; export * from "./landmarks"; export * from "./quarter"; export * from "./city"; export * from "./notice-search"; export * from "./storeSearch"; export * from "./viewport"; export * from "./histogram"; export {project as projectGlobe,initPlanet,pick,flattenFactor,buildData} from "./planet"; export * from "./geography"; export * from "./relief"; export * from "./flight"; export * from "./moon"; export * from "./changes"; export * from "./additions"; export * from "./iguatemi"; export * from "./china-directory";',
    resolveDir: fileURLToPath(new URL('./src/', import.meta.url))
  },
  loader: {'.txt': 'text','.webp':'dataurl','.svg':'dataurl'}, platform: 'browser', format: 'esm', bundle: true, write: false
});
const api = await import('data:text/javascript;base64,'+Buffer.from(outputFiles[0].contents).toString('base64'));
const {unpack, totals, distance, customRoute, cutRoute, zoomAt, scaleBar, baseRadius, nearbyTags, position, downloadRoute} = api;
const close = (a,b,eps=1e-6) => assert.ok(Math.abs(a-b)<eps, `${a} ≠ ${b}`);

// Feed the actual packaged payload to the browser decoder without executing the data file.
const payload = read('../docs/tour.js').match(/window\.FEAST=("[A-Za-z0-9+/=]+");/);
assert.ok(payload, 'Missing atlas payload');
globalThis.window = {FEAST: JSON.parse(payload[1])};
const data = unpack();
delete globalThis.window;
const summary = JSON.parse(read('../data/summary.json'));
const byId = new Map(data.nodes.map(s=>[s.id,s]));

test('brand changes and every allowed count agree with the complete-graph certificate', () => {
  const s=api.switches;
  assert.equal(s.stores_sha256,summary.stores_sha256);
  const brands=data.orders.both.map(i=>data.nodes[i].brand);
  assert.equal(s.n,brands.length);
  assert.equal(s.count_upper,2*Math.min(data.orders.kfc.length,data.orders.mcd.length));
  assert.equal(s.route_switches,brands.slice(1).filter((b,i)=>b!==brands[i]).length);
  assert.ok(s.route_upper_cm>=Math.ceil(summary.routes.both.distance_km*1e5));
  assert.ok(api.floorCm(1)>=Math.round((summary.routes.kfc.lower_km+summary.routes.mcd.lower_km)*1e5));
  assert.ok(api.floorCm(s.route_switches)<=s.route_upper_cm);
  assert.throws(()=>api.floorCm(0));
  assert.throws(()=>api.floorCm(s.count_upper+1));
  const line=api.envelope();
  let edge=0;
  for(let i=1;i<=s.count_upper;i++){
    if(i>line[edge+1][0])edge++;
    const [[x,y],[u,v]]=line.slice(edge,edge+2);
    const f=api.floorCm(i);
    assert.ok(Number.isSafeInteger(f));
    assert.equal((u-x)*(f-y),(i-x)*(v-y)||0);
    assert.equal(f<=s.route_upper_cm,s.minimum_switches<=i&&i<=s.maximum_switches);
  }
});

test('offline payload matches the verified snapshot and market index', () => {
  assert.deepEqual(data.summary, summary);
  assert.equal(byId.size, data.nodes.length);
  const markets = new Set(data.markets.map(([cc,b])=>b+'/'+cc));
  assert.equal(markets.size, data.markets.length);
  assert.equal(data.markets.reduce((sum,row)=>sum+row[2],0), data.nodes.length);
  for(const [key,[kind,url]] of Object.entries(data.links)){
    assert.ok(markets.has(key),key);
    assert.ok(['locator','brand'].includes(kind));
    assert.match(new URL(url).protocol,/^https?:$/);
  }
  for(const b of ['mcd','kfc']) assert.ok(data.links[b+'/CN']);
});

for(const route of ['kfc','mcd','both']){
  test(route+' film timestamps and fixed landmarks address the published route', () => {
    const {visits,markers}=api.flights[route];
    const seq=data.orders[route].map(i=>data.nodes[i]);
    assert.equal(visits.length,84*24);
    assert.equal(visits[0],1);
    assert.equal(visits.at(-1),seq.length);
    assert.equal(markers[0].time,0);
    assert.equal(markers[0].index,0);
    assert.equal(markers.at(-1).index,seq.length-1);
    let distinct=false;
    for(const [i,m] of markers.entries()){
      const n=Math.round(m.time*24);
      const {chapter,marker,index}=api.atFrame(route,n);
      assert.equal(chapter,i);
      assert.equal(marker.id,seq[m.index].id);
      if(i)assert.equal(api.atFrame(route,n-1).chapter,i-1);
      if(index!==m.index)distinct=true;
    }
    assert.ok(distinct,'landmark lookup must be independent of the live visit count');
    for(const [i,visit] of visits.entries()){
      assert.ok(Number.isInteger(visit)&&visit>=(visits[i-1]??1));
      assert.equal(api.atFrame(route,i).index,visit-1);
      assert.equal(api.frameAt(+(i/24).toFixed(6),visits.length,true),i);
      assert.equal(api.frameAt(i/24+.001,visits.length),i);
    }
    assert.equal(api.frameAt(84,visits.length),visits.length-1);
  });

  test(route+' custom start preserves all stops and the original order remains available', () => {
    const original = data.orders[route].map(i=>data.nodes[i]);
    const seq = original.slice();
    for (const i of [0, Math.floor(seq.length/2), seq.length-1]) {
      const result = customRoute(seq,i);
      assert.equal(result[0], original[i]);
      assert.equal(result.length, seq.length);
      assert.deepEqual(new Set(result), new Set(original));
      assert.ok(seq.every((p,i)=>p===original[i]));
      if(i===seq.length-1) assert.deepEqual(result, original.slice().reverse());
    }
  });
}

test('a film link overrides the cut only, with the map route as fallback',()=>{
  for(const [query,expected] of [
    ['view=flight&cut=mcd&from=custom','mcd'],['view=flight&cut=both','both'],
    ['view=flight','kfc'],['view=flight&cut=invalid','kfc'],['view=film&cut=mcd','kfc']
  ])assert.equal(api.initialCut(new URLSearchParams(query),'kfc'),expected);
});

test('the presented video frame wins over playback time and the callback detaches',()=>{
  const video=new EventTarget(),seen=[];
  let callback,token=0;
  video.requestVideoFrameCallback=f=>{callback=f;return ++token};
  video.cancelVideoFrameCallback=id=>{assert.equal(id,token);callback=null};
  const detach=api.followFrames(video,2016,n=>seen.push(n));
  video.currentTime=30;
  callback(0,{mediaTime:29.875});
  video.seeking=true;
  callback(0,{mediaTime:29.916667});
  video.currentTime=54.001;
  video.seeking=false;
  video.dispatchEvent(new Event('seeked'));
  detach();
  assert.equal(callback,null);
  video.dispatchEvent(new Event('ended'));
  assert.deepEqual(seen,[717,1296]);
});

test('older browsers update on paused seeks, playback and the final frame',()=>{
  const video=new EventTarget(),seen=[];
  let tick;
  globalThis.requestAnimationFrame=f=>{tick=f;return 1};
  globalThis.cancelAnimationFrame=()=>{tick=null};
  try{
    video.paused=true;
    const detach=api.followFrames(video,2016,n=>seen.push(n));
    video.currentTime=10.035;
    video.dispatchEvent(new Event('seeked'));
    video.paused=false;
    video.dispatchEvent(new Event('playing'));
    video.currentTime=10.05;
    tick();
    video.currentTime=84;
    video.dispatchEvent(new Event('ended'));
    detach();
    assert.equal(tick,null);
    assert.deepEqual(seen,[240,240,241,2015]);
  }finally{
    delete globalThis.requestAnimationFrame;
    delete globalThis.cancelAnimationFrame;
  }
});

test('Iceland challenge matches the map and exact solution, including reverse order', () => {
  const {ice} = data;
  const labels = JSON.parse(read('src/iceland.json'));
  assert.deepEqual(Object.keys(labels).sort(),ice.nodes.slice().sort());
  assert.deepEqual(ice.order.slice().sort(),ice.nodes.slice().sort());
  const seq = ice.order.map(id=>byId.get(id));
  assert.ok(seq.every(s=>s.cc==='IS'&&s.brand==='kfc'));
  close(totals(seq).at(-1),ice.distance_km);
  close(totals(seq.reverse()).at(-1),ice.distance_km);
});

test('custom start chooses the shortest of the available two-cut rearrangements', () => {
  // Small enough to build and measure every candidate instead of computing edge deltas.
  const seq = data.ice.order.map(id=>byId.get(id));
  for(let i=1;i<seq.length-1;i++){
    const lengths=[];
    for(const path of [seq, seq.slice().reverse()]){
      const start=path.indexOf(seq[i]);
      for(let end=start+1;end<=path.length;end++){
        const candidate=[...path.slice(start,end), ...path.slice(0,start).reverse(), ...path.slice(end)];
        lengths.push(totals(candidate).at(-1));
      }
    }
    close(totals(cutRoute(seq,i)).at(-1),Math.min(...lengths));
    assert.ok(totals(customRoute(seq,i)).at(-1)<=Math.min(...lengths)+1e-6);
  }
});

async function captureZip(seq,brand,edition) {
  let file;
  globalThis.window = {setTimeout: callback=>callback()};
  globalThis.document = {createElement: () => ({
    click(){file={name:this.download,blob:resolveObjectURL(this.href)};}
  })};
  try {
    downloadRoute(seq,totals(seq),brand,edition);
  } finally {
    delete globalThis.window;
    delete globalThis.document;
  }
  assert.equal(file.blob.type,'application/zip');
  const files = unzipSync(new Uint8Array(await file.blob.arrayBuffer()));
  const text = name => Buffer.from(files[name]).toString('utf8');
  assert.equal(text('NOTICE.txt'),read('../NOTICE.txt'));
  const guide=text('README.txt');
  assert.ok(guide.includes(seq[0].id)&&guide.includes(seq.at(-1).id));
  assert.ok(guide.includes('OpenStreetMap')&&guide.includes('NOTICE.txt'));
  return {name:file.name,guide,csv:text('itinerary.csv')};
}

test('ZIP download preserves custom order, attribution, UTF-8 and CSV quoting', async () => {
  const seq = customRoute(data.ice.order.map(id=>byId.get(id)),3);
  seq[0] = {...seq[0], city:'城,市', name:'"店"', address:'  =1+1'};
  const {name,csv}=await captureZip(seq,'kfc');
  assert.equal(name,'one-way-feast-kfc-'+seq[0].id+'.zip');
  const [header,...rows] = csv.trimEnd().split('\r\n');
  assert.ok(header.startsWith('\uFEFFseq,id,'));
  assert.equal(rows.length,seq.length);
  assert.ok(rows[0].includes('"城,市","\'  =1+1","""店"""'));
  rows.forEach((row,i)=>assert.ok(row.startsWith(`"${i+1}","${seq[i].id}",`)));
  assert.ok(rows.at(-1).includes('"'+totals(seq).at(-1).toFixed(6)+'"'));
});

test('short arc crosses ±180°, nearby labels ignore the hidden hemisphere', () => {
  const point = (lon,city)=>({lon,lat:0,city,xyz:position(0,lon)});
  const a=point(179,'A'), b=point(-179,'A'), hidden=point(0,'Z');
  close(distance(a,b),summary.radius_km*Math.PI/90);
  close(distance(a,a),0);
  close(distance(hidden,point(180,'B')),Math.PI*summary.radius_km);
  assert.deepEqual(nearbyTags({lon:179.8,lat:0,zoom:2},800,[hidden,b,a]),[{name:'A',index:2}]);
});

test('wheel and pinch keep a geographic landmark under the cursor across ±180°', () => {
  const size=900, old={lon:179,lat:35,zoom:1};
  const rad=Math.PI/180;
  function project({lon,lat,zoom}) {
    const phi=44*rad, delta=(-167-lon)*rad, r=baseRadius*size*zoom;
    return {
      x:size/2+r*Math.cos(phi)*Math.sin(delta),
      y:size/2-r*(Math.sin(phi)*Math.cos(lat*rad)-Math.cos(phi)*Math.cos(delta)*Math.sin(lat*rad))
    };
  }
  const anchor=project(old);
  for(const target of [anchor,{x:416,y:458}]){
    const next=zoomAt(old,3,size,anchor,target);
    const screen=project(next);
    close(screen.x,target.x);
    close(screen.y,target.y);
  }
  assert.deepEqual(zoomAt(old,4,size,{x:0,y:0}),{...old,zoom:4});
  assert.equal(zoomAt(old,0,size).zoom,.82);
  assert.equal(zoomAt(old,9999,size).zoom,1800);
});

test('scale bar length agrees with the printed ground distance', () => {
  for(const size of [360,1440]) for(const zoom of [.82,10,1800]){
    const {text,width}=scaleBar(zoom,size);
    const [amount,unit]=text.split(' ');
    assert.match(unit,/^(km|m)$/);
    assert.ok(width>0 && width<=Math.min(108,.23*size));
    close(2*summary.radius_km*Math.asin(width/(2*size*baseRadius*zoom)),unit==='m'?amount/1000:+amount);
  }
});

test('longest leg camera and arc keep the endpoints and bisect the route',()=>{
  for(const b of ['both','mcd','kfc']){
    const leg=data.summary.routes[b].top_legs[0];
    const a=data.nodes[data.orders[b][leg.seq-2]],c=data.nodes[data.orders[b][leg.seq-1]];
    assert.equal(a.id,leg.origin);assert.equal(c.id,leg.destination);
    const cam=api.legFrame(a,c), center=position(cam.lat,cam.lon);
    const samples=api.arcPoints(a,c);
    for(const [i,n] of samples.entries()){
      assert.ok(Math.hypot(...n)>=.999999&&Math.hypot(...n)<=1.078001);
      for(let j=0;j<3;j++){
        if(i===0)close(n[j],a.xyz[j]);
        if(i===24)close(n[j]/Math.hypot(...n),(a.xyz[j]+c.xyz[j])/Math.hypot(...a.xyz.map((v,k)=>v+c.xyz[k])));
        if(i===48)close(n[j],c.xyz[j]);
      }
    }
    const depths=[a,c].map(s=>s.xyz.reduce((v,x,i)=>v+x*center[i],0));
    close(depths[0],depths[1]);
    assert.ok(depths[0]>.7&&cam.zoom*baseRadius<.48);
  }
});

test('plus edition is exactly the published extension and preserves the film order', () => {
  const plan=api.update;
  assert.equal(plan.stores_sha256,summary.stores_sha256);
  assert.equal(api.additions.size,plan.extra.length);
  for(const b of ['kfc','mcd','both']){
    const r=plan.routes[b],seq=api.ordered(data,b,true);
    const base=api.ordered(data,b,false);
    assert.equal(seq.length,r.count);
    assert.equal(seq.length,base.length+r.insertions.length);
    assert.deepEqual(seq.filter(s=>!api.additions.has(s.id)),base);
    assert.equal(new Set(seq.map(s=>s.id)).size,seq.length);
    for(const {id,seq:i} of r.insertions){
      assert.equal(seq[i-1].id,id);
      assert.equal(seq[i-1].flags,'added|check');
      assert.ok(seq[i-1].search.includes('补站'));
      assert.ok(b==='both'||seq[i-1].brand===b);
      assert.ok(api.sources[seq[i-1].source]);
    }
    const x=totals(seq).at(-1);
    close(x,r.distance_km,1.1e-6);
    close(x-totals(base).at(-1),Number(r.lower_added_km),5e-7);
    assert.ok(r.unique_optimum_certified&&Number(r.second_lower_added_km)>Number(r.upper_added_km));
    assert.equal(r.geometry.overlap_pairs+r.geometry.crossing_pairs,0);
  }
});

test('a single insertion tests both ends, coincident points and every internal slot', () => {
  const q=(a,b,c='mcd')=>api.manualStop(c,''+a,''+b);
  for(const [a,b] of [['','1'],['00',''],['1e1','2'],['90.1','0'],['0','-181'],['','0x20'],['-','+']]){
    assert.equal(q(a,b),null);
  }
  const seq=[q(0,0),q(0,1),q(0,2)];
  for(const [lng,index] of [[-2,0],[.5,1],[1.5,2],[3,3]]){
    assert.equal(api.single(seq,q(0,lng)).index,index);
  }
  assert.equal(api.single(seq,q(0,1)).near,0);
  const mixed=[q(2,180),q(2,-180),q(6,1,'kfc')];
  const pick=api.single(mixed,q(2,180,'kfc'));
  assert.equal(pick.nearest,2);
  for(let i=1;i<=47;i++){
    const source=data.orders.both.slice(930*i,930*i+2+i%9).map(j=>data.nodes[j]);
    const t=i%2===0?q(40+i,-i):source[1];
    const scores=Array.from({length:source.length+1},(_,gap)=>
      totals([...source.slice(0,gap),t,...source.slice(gap)]).at(-1)-totals(source).at(-1));
    const {index,extra}=api.single(source,t);
    close(extra,Math.min(...scores),1e-7);
    close(extra,scores[index],1e-7);
    const {x,y}=api.offsets(t,source[0]);
    close(Math.hypot(x,y),distance(t,source[0]));
  }
  assert.ok(api.offsets(q(0,179),q(0,-179)).x>0);
  assert.ok(api.offsets(q(0,0),q(1,0)).y<0);
});

test('Brazil coordinates under a 60 m westward perturbation',()=>{
  const base=api.ordered(data,'both',true).filter(s=>api.included(s)&&s.id!==api.iguatemi.added_id);
  const simulate=api.mallStudy(data);
  assert.equal(base.length,data.nodes.length+22);
  for(const m of [0,1,8,18,30,50,59,60]){
    const result=simulate(m);
    const point=api.moveWest(m);
    const brute=api.single(base,point);
    assert.equal(result.index,brute.index);
    close(result.km,brute.extra,1e-9);
    close(distance(point,api.moveWest(0)),m/1000,1e-7);
    if(m===0||m===60){
      const cert=m?api.iguatemi.simulated:api.iguatemi.recorded;
      close(result.total,Number(cert.group_upper_km));
      assert.deepEqual([result.left.id,result.right.id],[cert.previous,cert.following]);
    }
  }
  assert.throws(()=>simulate(61));
});

test('official notice links and city totals agree with the frozen index',()=>{
  const index=JSON.parse(read('../sources/cn/disclosures.json'));
  assert.equal(data.notices.length,index.cities);
  assert.equal(new Set(data.notices.map(q=>q[0])).size,index.cities);
  for(const [i,name] of ['rows','pages','ambiguous'].entries()){
    assert.equal(data.notices.reduce((n,q)=>n+q[i+1],0),index[name]);
  }
  for(const [i,[city,n,pages,issues,url]] of data.notices.entries()){
    assert.ok((!i||data.notices[i-1][1]>=n)&&n>0&&Math.ceil(n/10)===pages&&issues<=n);
    assert.ok(url.startsWith(index.source+'?'));
    assert.equal(new URL(url).searchParams.get('data[Search][city]'),city);
  }
});

// Reporting markets group some territories, unlike the geographic area count.
// See sources/brand/benchmark.py and tools/resolve.py (market_for).
const marketParent={
  mcd:{CU:'US',GU:'US',MP:'US',AS:'AU',FJ:'AU',NC:'AU',PF:'AU',WS:'AU',
    MC:'FR',AD:'ES',GI:'ES',LI:'CH',IM:'GB',JE:'GB'},
  kfc:{JE:'GB',IM:'GB'}
};
const editions={
  film:['routes',''], plus:['updates','.extra'],
  control:['records/control','.extra'], record:['records','.records'], revised:['revised',null], fieldcheck:['fieldcheck',null]
};
const stats=JSON.parse(read('../data/records/summary.json'));
stats.fieldcheck=JSON.parse(read('../data/fieldcheck/summary.json'));
stats.revised=JSON.parse(read('../data/revised/summary.json'));
const lines=path=>read('../data/'+path+'.csv').trimEnd().split(/\r?\n/).slice(1);

registerEditionAudits({api,data,read,captureZip,close});
registerLinkTests({api,data});

test('explicit editions win over historical links and new visits open the field-checked route',()=>{
  const select=query=>api.firstEdition(new URLSearchParams(query));
  for(const q of ['','edition=invalid','route=kfc','view=fieldnotes'])assert.equal(select(q),'fieldcheck');
  for(const q of ['view=review','view=moon','view=moon&t=95'])assert.equal(select(q),'revised');
  for(const q of ['view=rail','view=questions','view=interlocking','stop=add-5be4f7b9443a0'])assert.equal(select(q),'record');
  for(const q of ['stop='+data.nodes[0].id,'from=custom','view=flight','cut=mcd']){
    assert.equal(select(q),'film');
    assert.equal(select('edition=invalid&'+q),'film');
    for(const edition of Object.keys(editions))assert.equal(select(q+'&edition='+edition),edition);
  }
});

test('Satara bookmarks isolate time and language from other films',()=>{
  const read=q=>api.sataraBookmark(new URLSearchParams(q));
  const clip='view=satara&clip=1';
  const empty={t:0,lang:'',autoplay:false};
  assert.deepEqual(read('view=satara&t=2.5&lang=en'),empty);
  assert.deepEqual(read('view=moon&clip=1&t=3&lang=en'),empty);
  for(const t of ['','0','-3','20','Infinity','undefined']){
    assert.deepEqual(read(clip+'&t='+t+'&lang=ja'),empty);
  }
  for(const lang of ['en','zh','']){
    const q=new URLSearchParams(clip+'&t=17.25');
    api.sataraCaptionParams(q,lang);
    assert.deepEqual(api.sataraBookmark(q),{...empty,lang,t:17.25});
    api.sataraCaptionParams(q,'');
    assert.ok(!q.has('lang'));
  }
});

test('the new three-minute cut preserves bookmarks, chapter order and boundaries',()=>{
  assert.equal(api.moonSeconds,180);
  assert.equal(api.moonFrames,4320);
  for(let frame=0;frame<api.moonFrames;frame++){
    for(const edge of [0,.999]){
      const link=api.moonLinkTime((frame+edge)/api.fps);
      assert.equal(api.frameAt(Number(link),api.moonFrames),frame);
    }
  }
  assert.equal(api.moonLinkTime(179.999999),'179.999');
  assert.deepEqual(api.moonMarks.map(([n])=>n),[0,10,22,34,44,56,70,84,100,108,116,132,142,150,158,174]);
  assert.equal(api.firstEdition(new URLSearchParams('view=moon&t=70')),'revised');
  const bookmark=q=>api.moonBookmark(new URLSearchParams(q));
  for(const t of [0,56,70,84,179.9])assert.deepEqual(bookmark('view=moon&lang=en&t='+t),{lang:'en',t});
  for(const t of [-1,180,'NaN','Infinity','hello'])assert.equal(bookmark('view=moon&t='+t).t,0);
  assert.deepEqual(bookmark('view=film&t=70&lang=en'),{t:0,lang:'zh'});
  const poland=api.routeFor(data,'both','revised');
  assert.equal(poland[30476].id,'k-cbf7063415c64');
  assert.equal(poland[30477].id,'m-ab687618473bc');
  assert.equal(distance(poland[30476],poland[30477]),0);
  assert.equal(api.moonTopic(15.7),'poland');
  assert.equal(api.moonTopic(104),'rio');
  assert.equal(api.moonTopic(144),'game');
  assert.equal(api.moonTopic(158),'coverage');
});
test('movie links preserve all three caption settings through a map visit',()=>{
  const q=new URLSearchParams('view=moon&t=93.29&edition=revised&lang=en');
  for(const [lang,expected] of [['','off'],['en','en'],['zh',null],['','off'],['zh',null]]){
    api.moonCaptionParams(q,lang);
    assert.equal(q.get('lang'),expected);
    assert.deepEqual(api.moonBookmark(q),{lang,t:93.29});
    assert.equal(q.get('edition'),'revised');
  }
  for(const url of ['view=moon&lang=de','view=stop&lang=off','view=moon&lang=']){
    assert.equal(api.moonBookmark(new URLSearchParams(url)).lang,'zh');
  }
});
test('all 1,056 flight frames open an actual stop in the matching reviewed trip',()=>{
  assert.equal(api.moonStation(56*24-1),null);
  assert.equal(api.moonStation(100*24),null);
  for(const [key,first,end] of [['kfc',56,70],['mcd',70,84],['both',84,100]]){
    const route=api.routeFor(data,key,'revised');
    const published=lines('revised/'+key).map(row=>row.split(',',2)[1]);
    let previous=0;
    for(let frame=first*24;frame<end*24;frame++){
      const {route:brand,index}=api.moonStation(frame);
      assert.equal(brand,key);
      assert.equal(route[index].id,published[index]);
      assert.equal(api.moonTopic(frame/24),key);
      assert.ok(index>=previous&&index<route.length);
      if(frame===first*24)assert.equal(index,0);
      if(key!=='both')assert.equal(route[index].brand,key);
      previous=index;
    }
    assert.equal(previous,route.length-1);
  }
});
test('both published caption tracks match the reviewed dialogue',()=>{
  const lines=JSON.parse(read('../studio/feature/subtitles.json'));
  assert.equal(lines.length,43);
  for(const [file,n] of [['moon.vtt',2],['moon.en.vtt',3]]){
    const [head,...entries]=read('../docs/'+file).trim().split('\n\n');
    assert.equal(head,'WEBVTT');
    assert.deepEqual(entries.map(c=>c.split('\n').slice(2).join('\n')),lines.map(row=>row[n]));
  }
});

test('packaged edition statistics and reviewed additions match the published snapshot',()=>{
  assert.deepEqual(data.editions.stats,stats);
  const stores=lines('stores');
  assert.equal(stores.length,byId.size);
  for(const row of stores){
    const [id,brand,lat,lon,cc]=row.split(',',5);
    const p=byId.get(id);
    assert.equal(p.brand,brand,id);
    assert.equal(p.cc,cc,id);
    assert.equal(p.lat,+lat,id);
    assert.equal(p.lon,+lon,id);
  }
  const extra=new Map(data.editions.extra.map(r=>[r.id,r]));
  assert.equal(extra.size,325);
  assert.equal(extra.size,data.editions.extra.length);
  assert.equal(data.editions.extra.filter(r=>r.precision==='building').length,26);
  const reviews=new Map(lines('records/review').map(row=>{
    const [id,directory,,review_id,precision,radius_m]=row.split(',');
    return [id,{directory,review_id,precision,radius_m}];
  }));
  const published=lines('records/extra');
  assert.equal(published.length,extra.size);
  for(const row of published){
    // Only the fixed, unquoted prefix precedes the free-text address fields.
    const [id,brand,lat,lon,country]=row.split(',',5);
    const point=extra.get(id);
    assert.ok(point&&reviews.has(id),id);
    assert.ok(!byId.has(id)&&!api.additions.has(id),id);
    assert.ok(['poi','building'].includes(point.precision));
    assert.deepEqual(point,{...point,id,brand,lat,lon,country,...reviews.get(id)});
    extra.delete(id);
  }
});

for(const [edition,[folder,certificate]] of Object.entries(editions)){
  const checked=edition==='revised'||edition==='fieldcheck';
  for(const brand of ['kfc','mcd','both']){
    test(edition+' '+brand+' matches every published step, certificate and market count',()=>{
      const r=data.editions.stats[edition].routes[brand];
      const proof=checked?JSON.parse(read('../data/'+folder+'/bounds.json'))[brand]:JSON.parse(read('../data/bounds/regions/'+brand+certificate+'.json'));
      const csv=read('../data/'+folder+'/'+brand+'.csv');
      assert.equal(createHash('sha256').update(csv).digest('hex'),r.route_sha256);
      const rows=csv.trimEnd().split(/\r?\n/);
      assert.equal(rows.shift(),'seq,id,leg_km,total_km');
      const seq=api.routeFor(data,brand,edition);
      const points=new Map(byId);
      if(edition!=='film')for(const [id,p] of api.additions)points.set(id,p);
      if(edition==='record'||checked)for(const p of data.editions.extra)points.set(p.id,p);
      const batches=edition==='fieldcheck'?[data.editions,data.editions.fieldcheck]:checked?[data.editions]:[];
      for(const {removed,changes} of batches){
        for(const p of removed)assert.ok(points.delete(p.id),'missing removal '+p.id);
        for(const p of changes){
          assert.ok(!points.has(p.id),'duplicate replacement '+p.id);
          points.set(p.id,p);
        }
      }
      if(brand!=='both')for(const [id,p] of points)if(p.brand!==brand)points.delete(id);
      for(const n of [points.size,proof.n,r.stops,rows.length])assert.equal(seq.length,n);
      assert.equal(r.first,seq[0].id);
      assert.equal(r.last,seq.at(-1).id);
      const acc=totals(seq),areas=new Set(),added={},markets=new Map();
      const market=p=>brand==='both'?p.cc:marketParent[p.brand][p.cc]??p.cc;
      if(checked)for(const p of byId.values())if(brand==='both'||brand===p.brand){
        added[market(p)]=(added[market(p)]??0)-1;
      }
      let changes=0;
      seq.forEach((p,i)=>{
        const [step,id,leg,total]=rows[i].split(',');
        assert.equal(+step,i+1);
        assert.equal(p.id,id);
        const expected=points.get(id);
        assert.ok(expected,'unexpected or repeated ID '+id);
        points.delete(id);
        assert.equal(p.brand,expected.brand,id);
        assert.equal(p.cc,expected.cc??expected.country,id);
        if(expected.precision){
          assert.equal(p.lat,+expected.lat);
          assert.equal(p.lon,+expected.lon);
          assert.equal(p.flags.includes('building'),expected.precision==='building',id);
          assert.ok(p.search.includes(expected.action?'复核':'扩展'),id);
          const evidence=p.source.split('|');
          assert.ok(evidence.includes(expected.source),id);
          for(const key of evidence)assert.ok(Object.hasOwn(api.sources,key),id+' '+key);
        }
        if(i&&p.brand!==seq[i-1].brand)changes++;
        areas.add(p.cc);
        if(checked)added[market(p)]=(added[market(p)]??0)+1;
        else if(!byId.has(id))added[p.cc]=(added[p.cc]??0)+1;
        const key=p.brand+'/'+(marketParent[p.brand][p.cc]??p.cc);
        markets.set(key,(markets.get(key)??0)+1);
        close(acc[i],+total);
        close(acc[i]-(acc[i-1]??0),+leg);
      });
      assert.equal(changes,r.brand_changes);
      assert.equal(areas.size,r.areas);
      for(const k of Object.keys(added))if(!added[k])delete added[k];
      assert.deepEqual(added,r.additional_points);
      close(acc.at(-1),r.distance_km);
      close(acc.at(-1),+r.route_ceiling_km);
      assert.equal(r.lower_km,checked?+proof.lower_km:proof.lower_cm/1e5);
      if(checked){
        assert.equal(proof.route_sha256,r.route_sha256);
        assert.equal(proof.route_ceiling_km,r.route_ceiling_km);
        assert.equal(+proof.gap_ceiling_pct,r.gap_ceiling_pct);
      }
      assert.ok(r.lower_km>0&&r.lower_km<=r.distance_km);
      if(edition==='film')close(r.distance_km,summary.routes[brand].distance_km);
      if(edition==='control')close(stats.plus.routes[brand].distance_km-r.distance_km,r.saved_km);
      if(brand==='both'){
        const table=api.marketsFor(data,edition);
        const known=new Set(data.markets.map(([cc,b])=>b+'/'+cc));
        assert.equal(table.length,new Set([...known,...markets.keys()]).size);
        for(const [i,[cc,b,n,...rest]] of table.entries()){
          const key=b+'/'+cc;
          assert.equal(n,markets.get(key)??0,key);
          markets.delete(key);
          if(i>=data.markets.length){
            assert.ok(!known.has(key)&&n>0,key);
            assert.deepEqual(rest,[null,null,null]);
          }
          else assert.deepEqual([cc,b,...rest],data.markets[i].filter((_,j)=>j!==2));
        }
        assert.equal(markets.size,0);
      }
    });
  }

  test(edition+' ZIP identifies the route and retains source notices',async()=>{
    const route=api.routeFor(data,'both',edition);
    const seq=[route[0],route.at(-1)];
    if(edition!=='film')seq.splice(1,0,route.find(p=>api.additions.has(p.id)));
    if(edition==='record'||checked)seq.splice(2,0,route.find(p=>p.flags.includes('building')));
    if(checked)seq.splice(3,0,route.find(p=>p.flags.includes('revised')));
    if(edition==='fieldcheck')seq.splice(4,0,route.find(p=>p.flags.startsWith('fieldcheck|')));
    const {name,guide,csv}=await captureZip(seq,'both',edition);
    const suffix=edition==='film'?'':'-'+edition;
    assert.equal(name,'one-way-feast-both'+suffix+'-'+seq[0].id+'.zip');
    assert.ok(guide.includes(api.editionNames[edition]));
    if(edition!=='film')assert.ok(guide.includes('/data/updates'));
    if(edition==='control'||edition==='record'||checked)assert.ok(guide.includes('/data/records'));
    if(edition==='record'||checked)assert.ok(guide.includes('building')&&csv.includes('building'));
    if(checked)assert.ok(guide.includes('/data/revised')&&csv.includes('revised|'));
    assert.equal(guide.includes('/data/fieldcheck'),edition==='fieldcheck');
    assert.equal(csv.includes('fieldcheck|'),edition==='fieldcheck');
  });
}

test('the separate China directory preserves hundredth-degree cells and shared locations',()=>{
  const expected=JSON.parse(read('../sources/regional/summary.json')).cn_kfc;
  const {all,cells}=api.readDirectory(data.directory);
  const source=read('../sources/regional/cn-kfc.csv').trimEnd().split(/\r?\n/).slice(1);
  const published=new Map(source.map(row=>[row.split(',',1)[0],row]));
  const routeIds=new Set(api.routeFor(data,'both','record').map(p=>p.id));
  assert.equal(published.size,expected.rows);
  assert.equal(all.length,expected.rows);
  assert.equal(cells.size,expected.coordinate_pairs);
  let shared=0;
  for(const {lat,lon,items} of cells.values()){
    assert.ok(Number.isInteger(lat)&&Number.isInteger(lon));
    assert.ok(lat>0&&lat<=9000&&lon>0&&lon<=18000);
    if(items.length>1)shared+=items.length;
    for(const p of items){
      assert.equal(p.lat,lat);
      assert.equal(p.lon,lon);
      assert.ok(!routeIds.has(p.id),p.id);
      const pair=(lat/100).toFixed(2)+','+(lon/100).toFixed(2);
      assert.ok(published.get(p.id)?.includes(','+p.category+','+p.reason+','+pair+','),p.id);
      published.delete(p.id);
    }
  }
  assert.equal(shared,expected.shared_cell_rows);
});

test('map, store cards, zip files and route sensitivity use the same four disputed IDs',async()=>{
  const pins=JSON.parse(read('../sources/questions/points.json'));
  const charts=JSON.parse(read('src/land/grids.json'));
  for(const f of Object.values(charts))f.mesh=inflateSync(Buffer.from(f.mesh,'base64'));
  assert.deepEqual(data.nodes.filter(p=>p.flags.split('|').includes('question')).map(p=>p.id).sort(),pins.map(p=>p.id).sort());
  for(const version of ['film','plus','control','record']){
    for(const which of ['both','kfc','mcd']){
      const seq=api.routeFor(data,which,version);
      const group=api.study(seq);
      assert.equal(group.length,{both:4,mcd:1,kfc:3}[which]);
      const total=totals(seq).at(-1);
      for(const {clue,index,saved} of group){
        const left=api.bypass(seq,[clue.id]);
        assert.equal(left.n,seq.length-1);
        assert.equal(seq[index].id,clue.id);
        close(total-left.km,saved,.00001);
      }
      const gone=group.map(q=>q.clue.id),sum=api.bypass(seq,gone);
      close(totals(seq.filter(p=>!gone.includes(p.id))).at(-1),sum.km);
      if(version==='record'){
        close(total-sum.km,{both:109.002,kfc:337.214,mcd:148.285}[which],.00051);
        const {guide,csv}=await captureZip(seq,which,version);
        for(const id of gone)assert.ok(guide.includes(id));
        assert.equal(csv.match(/\bquestion\b/g)?.length,group.length);
      }
      for(const entry of group){
        const solo=api.study(seq.filter(p=>p.id===entry.clue.id||!gone.includes(p.id))).find(q=>q.clue.id===entry.clue.id);
        const f=charts[entry.clue.key];
        for(const point of [entry,solo]){
          const {via,direct,spots}=api.texturePaths(f,point);
          for(const [x,y] of [...via,...direct])assert.ok(x>0&&x<1&&y>0&&y<1);
          for(const [w,h] of [[630,409],[281,204]])for(const a of [0,23,46]){
            const v=api.lens(f,spots,w,h,a);
            for(const pair of spots){
              const [x,y]=api.projectRelief(f,v,...pair);
              assert.ok(x>14&&x<w-14&&y>24&&y<h-24);
            }
          }
        }
      }
    }
  }
});

test('corrected locations keep the matching reference, provenance, region and inference flag',()=>{
  const seq=api.routeFor(data,'both','fieldcheck');
  const store=id=>seq.find(p=>p.id===id);
  const ab=store('k-6dfd5c995a58f');
  assert.deepEqual([ab.city,ab.region,ab.ref,ab.source],['Airdrie','AB','1796','atp|overture|fsq']);
  assert.ok(ab.search.includes('1796'));
  const cn=store('m-70b27eb56697f');
  assert.deepEqual([cn.region,cn.ref,cn.source],['Beijing','node/4356817192','osm|overture|fsq']);
  assert.ok(cn.flags.split('|').includes('inferred'));
});

test('cached routes use the correct edition and retain independent custom starts',()=>{
  const joint=api.routeFor(data,'both','fieldcheck');
  const single=api.routeFor(data,'kfc','fieldcheck');
  const previous=api.routeFor(data,'both','revised');
  assert.ok(api.routeFor(data,'both','fieldcheck')===joint);
  assert.ok(joint!==previous&&joint!==single);
  const id=joint[0].id;
  const copy=api.customRoute(joint,7);
  assert.equal(copy[0].id,joint[7].id);
  assert.equal(api.routeFor(data,'both','fieldcheck')[0].id,id);
  const candidate={...data};
  assert.ok(api.routeFor(candidate,'both','fieldcheck')!==joint);
  assert.equal(joint.length,data.editions.stats.fieldcheck.routes.both.stops);
});

test('city labels straddle whole-degree latitude bands, ignore distant stops and retain stable ties',()=>{
  const stop=(lat,lon)=>({lat,lon,xyz:api.position(lat,lon)});
  const stops=[stop(-34.01,151.21),stop(-34.02,151.21),stop(-34.01,151.21),
    stop(35.68,139.7),stop(52,0),stop(1.32,104.09),stop(1.32,103.84)];
  assert.deepEqual(api.cityTags(stops),[
    {name:'东京',index:3},{name:'新加坡',index:6},{name:'悉尼',index:0}
  ]);
  assert.deepEqual(api.cityTags(stops.slice(4,6)),[]);
  assert.deepEqual(api.cityTags([]),[]);
});

test('the planar renderer rescales marks without rebuilding capped terrain',()=>{
  const original=new Map(['document','devicePixelRatio','Image','Path2D'].map(k=>[k,Object.getOwnPropertyDescriptor(globalThis,k)]));
  const radii=[];
  let renders=0;
  try{
    globalThis.devicePixelRatio=1.5;
    globalThis.document={createElement:()=>({})};
    globalThis.Image=class {};
    globalThis.Path2D=class {
      moveTo(){}
      arc(_x,_y,r){radii.push(r)}
    };
    const ctx={
      createImageData:(w,h)=>{renders++;return {data:new Uint8ClampedArray(w*h*4)}},
      putImageData(){},fill(){}
    };
    const globe=api.initPlanet({getContext:()=>ctx},[{xyz:api.position(0,0),brand:'mcd'}],()=>{},'2d');
    const view={lon:0,lat:0,size:720,zoom:1,lines:false,dim:false,step:-1};
    globe.paint(view);
    globe.paint({...view,size:900});
    globe.paint({...view,size:900});
    globe.destroy();
    assert.equal(renders,1);
    assert.equal(radii.length,2);
    close(radii[0]/radii[1],900/720);
  }finally{
    for(const [k,descriptor] of original){
      if(descriptor)Object.defineProperty(globalThis,k,descriptor);
      else delete globalThis[k];
    }
  }
});

test('local place labels preserve search aliases and approximate destinations',()=>{
  for(const [brand,raw,name] of [['mcd','Eleele','ʻEleʻele'],['kfc','Lihue','Līhuʻe']]){
    const seq=api.routeFor(data,brand,'fieldcheck');
    assert.equal(seq[0].city,raw);
    assert.equal(api.station(seq[0]),name);
    assert.equal(api.locationName(seq[0]),'美国 · '+name);
    assert.equal(api.findStops(seq,0,name)[0],0);
    assert.equal(api.findStops(seq,0,raw)[0],0);
  }
  const seq=api.routeFor(data,'mcd','fieldcheck');
  const southern=seq.find(s=>s.id==='m-5f87092bd554b');
  assert.equal(api.station(southern),'Beau Vallon 附近');
  assert.ok(api.findStops(seq,0,'Beau Vallon').some(i=>seq[i]===southern));
  assert.equal(api.station(seq.at(-1)),'Port Louis');
  assert.equal(seq.at(-1).id,'m-19b137e06f6a1');
  const highlands=api.findStops(seq,0,'Highlands 存疑').map(i=>seq[i]);
  assert.deepEqual(highlands.map(s=>s.id),['m-4f7fe58172703']);
  assert.equal(api.locationName(highlands[0]),'毛里求斯 · Highlands 附近');
  const joint=api.routeFor(data,'both','fieldcheck');
  assert.equal(api.station(joint.at(-1)),'Rose Belle');
  assert.equal(joint.at(-1).brand,'mcd');
  assert.equal(api.findStops(joint,0,'Goodlands 存疑').length,2);
});

test('the globe assigns every arc to its destination and preserves the antimeridian and coincident visits',()=>{
  const stop=(lon,brand)=>({lon,lat:0,xyz:api.position(0,lon),brand});
  const route=[stop(179,'mcd'),stop(-179,'kfc'),stop(-179,'mcd'),stop(-172,'mcd')];
  const [points,line]=api.buildData(route);
  assert.equal(points.length,route.length*5);
  assert.equal(line.length%6,0);
  let previous=-1,along=0,leg=0;
  const ends=[];
  for(let i=0;i<line.length;i+=6){
    const [x,y,z,brand,order,distance]=line.subarray(i,i+6);
    assert.ok(order>previous);
    previous=order;
    if(leg!==Math.ceil(order)){leg=Math.ceil(order);along=0}
    assert.equal(brand,Number(route[leg].brand==='kfc'));
    assert.ok(distance>=along);
    along=distance;
    assert.ok(z<-.98);
    if(!Number.isInteger(order))continue;
    assert.ok(Math.abs(1-Math.hypot(x,y,z))<1e-6);
    ends.push(order);
    assert.ok(Math.abs(distance-[0,2,0,7][order]*Math.PI/180)<1e-6);
  }
  assert.deepEqual(ends,[0,1,2,3]);
  assert.equal(api.buildData([stop(0,'kfc')])[1].length,6);
});

test('flight altitude flattens continuously through 2× and the same store wins a projected click',()=>{
  assert.equal(api.flattenFactor(.82),0);
  assert.equal(api.flattenFactor(1800),1);
  assert.ok(api.flattenFactor(2.00001)-api.flattenFactor(1.99999)<.0001);
  let last=-1;
  for(let z=.82;z<4;z+=.033){
    const f=api.flattenFactor(z);
    assert.ok(f>=last&&f<=1);
    last=f;
  }
  const view={lat:0,lon:0,size:630,zoom:1};
  const pair=[{xyz:api.position(0,180)},{xyz:api.position(0,0)}];
  assert.deepEqual(api.projectGlobe(view,pair[1].xyz),[315,315,1]);
  assert.equal(api.pick(view,pair,315,315),1);
  assert.equal(api.pick(view,pair,0,0),-1);
});

test('city labels stay inside the circular clip and yield to an earlier pin',()=>{
  assert.equal(api.placeLabel(330,200,400,104,[]),false);
  assert.equal(api.placeLabel(69,200,400,104,[]),true);
  assert.equal(api.placeLabel(390,36,400,140,[],true),null);
  const small=[];
  assert.equal(api.placeLabel(195,80,226,82,small,true,true),false);
  assert.deepEqual(small,[[113,70,203,121]]);
  for(const size of [300,360,422,576,842,1200]){
    const boxes=[];
    for(let y=0;y<size;y+=19)for(let x=6;x<size;x+=23){
      const placed=api.placeLabel(x,y,size,75,boxes);
      if(placed===null)continue;
      assert.equal(api.placeLabel(x,y,size,75,boxes),null);
      const [l,t,r,b]=boxes.at(-1);
      for(const X of [l,r])for(const Y of [t,b])assert.ok(Math.hypot(X-size/2,Y-size/2)<=size/2-4);
    }
    assert.ok(boxes.length>3);
  }
});

test('every field note joins to the correct versions and uses the documented compass scale',()=>{
  const {list,active}=api.reviewCases(data);
  const {changes,removed}=data.editions;
  assert.equal(list.length,421);
  assert.equal(new Set(list.map(r=>r.entry.id)).size,list.length);
  assert.equal(list[0].entry.id,'m-5d4eec72fb126');
  assert.equal(changes.length,362);
  assert.equal(removed.length,150);
  const ids=lines('revised/extra').map(row=>row.split(',',5));
  assert.deepEqual(ids,changes.map(q=>[q.id,q.brand,q.lat,q.lon,q.country]));
  assert.deepEqual(lines('revised/remove').map(row=>row.split(',',1)[0]),removed.map(r=>r.id));
  const counts={};
  const old=api.routeFor(data,'both','record');
  for(const item of list){
    const {before,after,entry,meters,paired}=item;
    const a=entry.action;
    counts[a]=1+(counts[a]??0);
    assert.ok(entry.url.startsWith('https://')&&entry.reason);
    assert.equal(!!before,a!=='add');
    assert.equal(!!after,a!=='omit'||!!entry.same_as);
    if(before)assert.equal(old[before.i].id,entry.id);
    if(after)assert.equal(active[after.i].id,paired?entry.same_as:entry.id);
    if(a==='move')assert.ok(meters>0);
    if(a==='edit')assert.equal(meters,0);
    if(api.showcase.includes(entry.id)||paired||meters>4000){
      const {A,B,km,bar,bearing,pins}=api.neighborhood(active,item);
      close(Math.hypot(B.x-A.x,B.y-A.y)*km*1000/bar,meters,.0001);
      assert.ok(bar>0&&bar<=52.000001);
      assert.ok(pins.every(p=>p.x>0&&p.y>0&&p.x<330&&p.y<246));
      assert.ok(A.x>=5&&A.y>=5&&B.x<=325&&B.y<=241);
      assert.equal(bearing==null,meters===0);
    }
  }
  assert.deepEqual(counts,stats.revised.revision.actions);
  assert.equal(list.filter(q=>q.paired).length,stats.revised.revision.same_as);
  assert.equal(active.filter(p=>api.doubts.has(p.id)).length,0);
  assert.equal(list.filter(q=>q.search.includes('海富中心')).length>=2,true);
});

test('the joint route visits the two Wroclavia references consecutively with a zero leg',()=>{
  const seq=api.routeFor(data,'both','revised');
  const a=seq.findIndex(p=>p.id==='k-cbf7063415c64');
  const b=seq.findIndex(p=>p.id==='m-ab687618473bc');
  assert.ok(a>=0&&b>=0);
  assert.equal(Math.abs(a-b),1);
  assert.equal(distance(seq[a],seq[b]),0);
  assert.equal(seq[a].cc,'PL');
  assert.equal(seq[b].cc,'PL');
});

test('station lookup covers the final page and accepts the same digits shown in the deck',()=>{
  const route=api.routeFor(data,'both','revised');
  const search=s=>api.findStops(route,0,s);
  assert.deepEqual(search('#66,415'),[route.length-1]);
  assert.deepEqual(search('＃６６，４１５'),[route.length-1]);
  assert.deepEqual(search('#0'),[]);
  assert.deepEqual(search('#66416'),[]);
  assert.deepEqual(search('#1'),[0]);
  const hits=search('北京');
  assert.ok(hits.length>2*api.pageSize);
  assert.equal(hits.length,route.filter(x=>x.search.includes('北京')).length);
  assert.equal(api.pageFor(hits,null),1);
  assert.equal(api.pageFor(hits,-1),1);
  for(let i=0;i<hits.length;i++){
    assert.equal(api.pageFor(hits,hits[i]),Math.floor(i/api.pageSize)+1);
  }
  assert.deepEqual(search(route[hits.at(-1)].id),[hits.at(-1)]);
});

test('exact places precede address matches without reordering stops within a tier',()=>{
  const route=api.routeFor(data,'both','revised');
  const byPlace=api.findStops(route,0,'  New    York ');
  const first=route[byPlace[0]];
  assert.equal(first.cc,'US');
  const filmAddress=byPlace.find(i=>route[i].cc==='HK' && route[i].address.includes('New York'));
  assert.ok(filmAddress!==undefined);
  const ny=byPlace.filter(i=>api.normalize(route[i].city)==='new york');
  assert.ok(ny.length>50);
  assert.ok(byPlace.indexOf(ny.at(-1))<byPlace.indexOf(filmAddress));
  assert.deepEqual(ny,[...ny].sort((a,b)=>a-b));
  const qualified=api.findStops(route,0,'肯德基 New York');
  assert.ok(qualified.length>10);
  assert.ok(qualified.every(i=>route[i].brand==='kfc'));
  assert.equal(route[qualified[0]].cc,'US');
  const last=route.length-1;
  assert.deepEqual(api.findStops(route,last,''),[last,0]);
});

test('brand queries include all translations of a business, not just English business names',()=>{
  const route=api.routeFor(data,'both','revised');
  const result=q=>api.findStops(route,0,q);
  assert.deepEqual(result("McDonald’s 北京"),result('麦当劳北京'));
  assert.deepEqual(result("KFC 纽约"),result('纽约肯德基'));
  for(const brand of ['mcd','kfc']){
    const ids=result(brand);
    assert.ok(ids.length>20000);
    assert.equal(ids.length,route.filter(s=>s.brand===brand).length);
    assert.ok(ids.every(i=>route[i].brand===brand));
  }
});

test('the initial HTML shows the three verified answers before any scripts run',()=>{
  const raw=read('../docs/index.html');
  assert.ok(!raw.includes('{{STOPS}}'));
  assert.ok(raw.includes('补漏版')&&raw.includes('全球最短仍未证明'));
  for(const k of ['kfc','mcd','both']){
    const row=raw.split('data-route="'+k+'"')[1]?.split('</tr>')[0];
    const r=stats.fieldcheck.routes[k];
    assert.ok(row?.includes(api.fmt(r.stops))&&row.includes(api.fmt(r.distance_km)));
  }
  assert.ok(!read('../docs/atlas.css').includes('data:image/webp'));
  assert.match(read('../docs/atlas.css'),/terrain\/iceland\.webp\?v=[0-9a-f]+/);
  assert.deepEqual(readFileSync(new URL('../docs/terrain/iceland.webp',import.meta.url)),readFileSync(new URL('./src/iceland.webp',import.meta.url)));
});

test('camera takes the short turn at a consistent speed across refresh rates and skips motion on request',()=>{
  const {advanceCamera}=api;
  const start={lon:167,lat:34,zoom:.89},goal={lon:-174,lat:-25,zoom:6};
  const at=(frames,ms)=>Array.from({length:frames}).reduce(c=>advanceCamera(c,goal,ms/frames).camera,start);
  for(const count of [1,3,7,12,24,33]){
    const c=at(count,150);
    assert.ok(c.lon>180&&c.lon<=186);
    for(const key of ['lat','lon','zoom'])close(c[key],at(9,150)[key],1e-9);
  }
  assert.deepEqual(advanceCamera(start,goal,2000),{settled:true,camera:goal});
  assert.deepEqual(advanceCamera(start,goal,0,true),{settled:true,camera:goal});
  const reverse=advanceCamera(goal,start,20).camera;
  assert.ok(reverse.lon<goal.lon&&reverse.lat>goal.lat&&reverse.zoom<goal.zoom);
});

test('track keeps the actual longest leg on every viewport and never hides isolated peaks',()=>{
  const {histogram,columnsFor,stopAt}=api;
  assert.deepEqual(histogram([],10),[]);
  assert.deepEqual(histogram([0],97),[0]);
  assert.deepEqual(histogram([0,0,0],0),[0]);
  assert.deepEqual(histogram([0,1,2,50,51,52,53,54],4),[1,48,1,1]);
  assert.deepEqual(histogram([0,1,2,50,51,52,53,54],2),[48,1]);
  for(const width of [0,1,114,123,146,195,320,450,745,1024]){
    const count=columnsFor(width);
    assert.ok(count>=1&&count<=240);
    for(const brand of ['mcd','kfc','both']){
      const stats=data.editions.stats.revised.routes[brand],acc=totals(api.routeFor(data,brand,'revised'));
      const {seq,km}=stats.top_legs[0],peaks=histogram(acc,count);
      close(peaks[Math.floor((seq-1)*count/acc.length)],km,1e-5);
      close(Math.max(...peaks),km,1e-5);
    }
  }
  for(const x of [-5,0,50,100,170])assert.equal(stopAt(x,100,101),Math.max(0,Math.min(100,x)));
  assert.equal(stopAt(35,0,3),0);
  assert.equal(stopAt(200,200,66415),66414);
});
test('longest leg labels stay inside small circular outlines without covering a pin or each other',()=>{
  for(const [a,b] of [[[56,127],[134,151]],[[122,148],[151,104]],[[64,81],[71,138]]]){
    for(const size of [206,210,230,259,310,340,455,645,825]){
      const ends=[a,b].map(([x,y])=>({x:x*size/210,y:y*size/210,width:66,height:42}));
      const boxes=api.legLabelLayout(size,ends);
      assert.equal(boxes.length,2);
      for(const {left,top} of boxes){
        for(const x of [left,left+66])for(const y of [top,top+42])assert.ok(Math.hypot(x-size/2,y-size/2)<=size/2);
        for(const {x,y} of ends)assert.ok(x<=left-12||x>=left+78||y<=top-12||y>=top+54);
      }
      const [p,q]=boxes;
      assert.ok(Math.abs(p.left-q.left)>=70||Math.abs(p.top-q.top)>=46);
    }
  }
});
test('mobile crossing labels clear the actual arc on all three latest presets',()=>{
  for(const brand of ['mcd','kfc','both']){
    const route=api.routeFor(data,brand,'fieldcheck');
    const {seq}=data.editions.stats.fieldcheck.routes[brand].top_legs[0];
    const [a,b]=route.slice(seq-2,seq),cam=api.legFrame(a,b);
    for(const size of [210,241,270,300,320,343,360,390,410,456,545,812]){
      const line=api.arcPoints(a,b).map(p=>{
        const [x,y]=api.projectGlobe({...cam,size},p);
        return {x,y};
      });
      const ends=[line[0],line.at(-1)].map((p,i)=>({
        ...p,width:brand==='mcd'?60:i?(brand==='kfc'?79:67):54,height:42
      }));
      const boxes=api.legLabelLayout(size,ends,baseRadius*cam.zoom*size,line);
      for(const [i,{left,top}] of boxes.entries()){
        for(const {x,y} of line)assert.ok(x<=left-3||x>=left+ends[i].width+3||
          y<=top-3||y>=top+ends[i].height+3,brand+' '+size+' endpoint '+i);
      }
    }
  }
});
test('independent verification links stay clickable, including both source files and supplementary citations',()=>{
  const {list}=api.reviewCases(data);
  assert.equal(list.filter(q=>q.entry.second_url).length,163);
  for(const {entry} of list){
    const refs=api.reviewLinks(entry.review_file,'核对表','review_file');
    const evidence=api.evidenceLinks(entry);
    assert.ok(refs.length&&evidence.length);
    for(const r of refs){assert.ok(read('../'+r.href.split('/blob/main/')[1]).length>0)}
    for(const r of [...evidence,...refs])assert.ok(new URL(r.href).protocol==='https:'&&!r.href.includes('|'));
    if(entry.id==='m-54ddd7cce300b'){
      assert.equal(refs.length,2);
      assert.equal(new URL(entry.second_url).hostname,'www.gov.mo');
    }
    if(entry.url.includes('fgw.beijing.gov.cn'))assert.match(entry.second_url,/6787262985\/history$/);
    if(entry.second_url)assert.ok(evidence.some(e=>e.href===entry.second_url));
  }
});

test('store labels avoid duplicated jurisdictions and keep distinct districts',()=>{
  const hk=api.routeFor(data,'kfc','revised').find(s=>s.id==='k-01a4ec6a15752');
  assert.equal(api.locationName(hk),'中国香港');
  assert.equal(api.locationName({...hk,city:'Hong Kong'}),'中国香港');
  const mo={...hk,cc:'MO',country:api.countryName('MO')};
  assert.equal(api.locationName({...mo,city:'澳門'}),'中国澳门');
  assert.equal(api.locationName({...mo,city:'路氹'}),'中国澳门 · 路氹');
  assert.equal(api.locationName({...hk,city:'鸭脷洲'}),hk.country+' · 鸭脷洲');
  assert.equal(api.locationName({...hk,city:'',region:'',nearby:['沙田']}),hk.country+' · 沙田附近');
});

test('the mainland total uses matching Q3 disclosures, independent of older by-market tables',()=>{
  const rows=read('../sources/brand/mainland.csv').trim().split('\n').slice(1).map(s=>s.split(','));
  assert.deepEqual(rows.map(r=>r.slice(2,5)),[['kfc','14307','2026-09-30'],['mcd','8395','2026-09-30']]);
  assert.equal(data.mainlandOfficial,rows.reduce((n,r)=>n+Number(r[3]),0));
  assert.deepEqual(data.mainlandByBrand,Object.fromEntries(rows.map(r=>[r[2],Number(r[3])])));
  const country=api.marketsFor(data,'revised').filter(row=>row[0]==='CN');
  assert.deepEqual(country.map(([,brand,n,ref,date])=>[brand,n,ref,date,n-data.mainlandByBrand[brand]]).sort(),
    [['kfc',3265,14307,'2026-09-30',-11042],['mcd',2986,7740,'2025-12-31',-5409]]);
  assert.equal(country.reduce((sum,row)=>sum+row[2],0)-data.mainlandOfficial,-16451);
});

test('changing the start does not split the two Wrocław counters',()=>{
  const all=api.routeFor(data,'both','revised'), ids=all.map(s=>s.id);
  const i=ids.indexOf('k-cbf7063415c64');
  assert.ok(i>0&&ids[i+1]==='m-ab687618473bc');
  for(const origin of [i-1,i,i+1,i+2]){
    const path=customRoute(all,origin);
    assert.equal(path[0],all[origin]);
    const a=path.indexOf(all[i]), b=path.indexOf(all[i+1]);
    assert.equal(Math.abs(a-b),1);
    if(origin===i||origin===i+1)assert.ok(a+b===1&&distance(path[0],path[1])===0);
    assert.equal(new Set(path).size,all.length);
    assert.ok(totals(path).at(-1)<=totals(cutRoute(all,origin)).at(-1)+1e-6);
  }
  assert.deepEqual(ids,all.map(s=>s.id));
});
test('custom paths preserve coincident stops, distinct neighbours and direction at the poles and the date line',()=>{
  assert.deepEqual(customRoute([],0),[]);
  const point=(lat,lon)=>({lat,lon,xyz:position(lat,lon)});
  const p=point(65,179.8),q=point(65,179.8),r=point(65,179.8);
  const b=point(64,-179.75),c=point(89.999,0),d=point(-89.999,1),e=point(65,179.8000001);
  for(const seq of [[p],[p,q],[p,b],[p,q,r],[p,q,r,b,c,d,e],[b,c,p,q,r,e,d],[b,c,e,d,p,q,r],[p,e,q,c,r,d,b]]){
    const original=seq.slice();
    assert.throws(()=>customRoute(seq,-1),RangeError);
    assert.throws(()=>customRoute(seq,seq.length),RangeError);
    for(let i=0;i<seq.length;i++){
      const plan=customRoute(seq,i);
      assert.equal(plan[0],seq[i]);
      assert.deepEqual(new Set(plan),new Set(original));
      assert.equal(plan.length,seq.length);
      const indices=[p,q,r].filter(s=>plan.includes(s)).map(s=>plan.indexOf(s));
      assert.equal(Math.max(...indices)-Math.min(...indices),indices.length-1);
      assert.ok(totals(plan).at(-1)<=totals(cutRoute(seq,i)).at(-1)+1e-7);
      assert.deepEqual(customRoute(seq,i),plan);
    }
    assert.deepEqual(seq,original);
  }
});
test('the extra search can shorten the two-cut path and is independent of the longitude seam',()=>{
  const pts=[[0,0],[2,2],[4,0],[2,4],[4,4],[0,4],[1,3],[3,1],[0,1]];
  for(const origin of [0,178]){
    const seq=pts.map(([lat,x])=>{
      const lon=(origin+x+540)%360-180;
      return {lat,lon,xyz:position(lat,lon)};
    });
    const gains=seq.map((s,i)=>totals(cutRoute(seq,i)).at(-1)-totals(customRoute(seq,i)).at(-1));
    assert.ok(gains.every(n=>n>=-1e-6)&&Math.max(...gains)>10,JSON.stringify(gains));
  }
});

test('exact station jumps preserve pasted group separators and select only visits on this trip',()=>{
  const get=raw=>api.readStation(raw,66_415);
  assert.equal(get(' 1 '),0);
  assert.equal(get('３０，４７８'),30477);
  assert.equal(get('66,415'),66414);
  for(const raw of ['', '0', '-8', '0.1', '１０，２３', 'x1', '2e4', '1 500', '99,999', '66,416', ',1', '25,5,30', '3,000,000']){
    assert.equal(get(raw),null,raw);
  }
  for(const key of ['film','revised'])for(const brand of ['kfc','mcd','both']){
    const route=api.routeFor(data,brand,key);
    assert.equal(api.readStation(String(route.length),route.length),route.length-1);
    assert.equal(api.readStation(String(route.length+1),route.length),null);
  }
  const v=api.routeFor(data,'both','revised');
  const pair=[v[get('30,477')],v[get('30,478')]];
  assert.equal(new Set(pair.map(p=>p.brand)).size,2);
  assert.equal(pair[0].lat,pair[1].lat);
  assert.equal(pair[0].lon,pair[1].lon);
  assert.notEqual(pair[0].id,pair[1].id);
});

test('Linping trials match the shipped tour and leave all three routes unchanged',()=>{
  const dir='../sources/field/dec_linping/';
  const trial=JSON.parse(read(dir+'result.json')), maps=JSON.parse(read(dir+'map/plates.json'));
  assert.equal(trial.simulation,true);
  const p=trial.candidate;
  for(const mode of ['both','mcd','kfc']){
    const row=trial.routes[mode],tour=api.routeFor(data,mode,'fieldcheck');
    assert.ok(!tour.some(v=>v.id===p.id));
    if(mode==='kfc'){assert.deepEqual(row,{delta_km:0,unchanged:true});continue}
    assert.equal(tour.length+1,row.positions);
    let gain=Infinity,at=-1;
    for(let i=0;i<=tour.length;i++){
      const a=tour[i-1],b=tour[i];
      const delta=(a?distance(a,p):0)+(b?distance(p,b):0)-(a&&b?distance(a,b):0);
      if(delta<gain){gain=delta;at=i}
    }
    assert.equal(row.insert_seq,at+1);
    close(row.delta_km,gain);
    const {center:[lon,lat],widthKm,layers}=maps[mode];
    assert.ok(layers.trunk.startsWith('M')&&layers.river.startsWith('M'));
    const scale=trial.radius_km*Math.PI/180*480/widthKm;
    for(const point of [row.before,p,row.after]){
      if(point.id!==p.id){
        const stop=tour[point.seq-1];
        assert.equal(stop.id,point.id);assert.equal(stop.brand,point.brand);
        close(stop.lon,point.lon);close(stop.lat,point.lat);
      }
      assert.ok(Math.abs(point.lon-lon)*scale*Math.cos(lat*Math.PI/180)<225);
      assert.ok(Math.abs(point.lat-lat)*scale<117);
    }
  }
});

test('Chongqing permit citations reference unique directory rows and public notices',()=>{
  const citations=JSON.parse(read('../sources/field/dec_cq/lookup.json'));
  assert.equal(Object.keys(citations).length,4);
  for(const [id,source] of Object.entries(citations)){
    const found=data.directory.places.filter(row=>row[0]===id);
    assert.equal(found.length,1);assert.equal(found[0][1],'重庆');
    assert.equal(found[0][5],'restaurant_name');
    if(source.basis==='exact_name')assert.equal(found[0][4],source.branch);
    assert.ok(source.url.startsWith('https://scjgj.cq.gov.cn/zz/'));
    assert.ok(source.row>=1);assert.match(source.permit,/^JY2\d{13}$/);
  }
  assert.equal(citations.CHQ370.warning,'inverted_dates');
});
