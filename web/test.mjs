// Run from any directory after npm ci in web/. No files are generated.
import assert from 'node:assert/strict';
import {resolveObjectURL} from 'node:buffer';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import {unzipSync} from 'fflate';

const read = path => readFileSync(new URL(path, import.meta.url), 'utf8');
const {outputFiles} = await build({
  stdin: {
    contents: 'export * from "./data"; export * from "./viewport"; export * from "./flight"; export * from "./changes"; export * from "./additions"; export * from "./iguatemi";',
    resolveDir: fileURLToPath(new URL('./src/', import.meta.url))
  },
  loader: {'.txt': 'text'}, platform: 'browser', format: 'esm', bundle: true, write: false
});
const api = await import('data:text/javascript;base64,'+Buffer.from(outputFiles[0].contents).toString('base64'));
const {unpack, totals, distance, fromIndex, zoomAt, scaleBar, baseRadius, nearbyTags, position, downloadRoute} = api;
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

  test(route+' visits every eligible ID once, in the published order', () => {
    const seq = data.orders[route].map(i=>data.nodes[i]);
    const expected = data.nodes.filter(s=>route==='both'||s.brand===route);
    const rows = read('../data/routes/'+route+'.csv').trim().split(/\r?\n/).slice(1);
    const acc = totals(seq);
    assert.equal(seq.length, rows.length);
    assert.equal(seq.length, expected.length);
    assert.equal(new Set(seq).size, seq.length);
    seq.forEach((s,i)=>{
      const [step,id,leg,total] = rows[i].split(',');
      assert.ok(route==='both'||s.brand===route);
      assert.equal(+step,i+1);
      assert.equal(s.id,id);
      close(acc[i],+total);
      close(acc[i]-(i?acc[i-1]:0),+leg);
    });
    close(acc.at(-1), summary.routes[route].distance_km);
  });

  test(route+' custom start preserves all stops and the original order remains available', () => {
    const original = data.orders[route].map(i=>data.nodes[i]);
    const seq = original.slice();
    for (const i of [0, Math.floor(seq.length/2), seq.length-1]) {
      const result = fromIndex(seq,i);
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
    close(totals(fromIndex(seq,i)).at(-1),Math.min(...lengths));
  }
});

test('ZIP download preserves custom order, attribution, UTF-8 and CSV quoting', async () => {
  const seq = fromIndex(data.ice.order.map(id=>byId.get(id)),3);
  seq[0] = {...seq[0], city:'城,市', name:'"店"', address:'  =1+1'};
  let file;
  globalThis.window = {setTimeout: callback=>callback()};
  globalThis.document = {createElement: () => ({
    click(){file={name:this.download,blob:resolveObjectURL(this.href)};}
  })};
  try {
    downloadRoute(seq,totals(seq),'kfc');
  } finally {
    delete globalThis.window;
    delete globalThis.document;
  }
  assert.equal(file.name,'one-way-feast-kfc-'+seq[0].id+'.zip');
  assert.equal(file.blob.type,'application/zip');
  const files = unzipSync(new Uint8Array(await file.blob.arrayBuffer()));
  const text = name => Buffer.from(files[name]).toString('utf8');
  assert.equal(text('NOTICE.txt'),read('../NOTICE.txt'));
  assert.ok(text('README.txt').includes(seq[0].id));
  const [header,...rows] = text('itinerary.csv').trimEnd().split('\r\n');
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
    const csv=read('../data/updates/'+b+'.csv').trim().split('\n').slice(1);
    assert.deepEqual(csv.map(row=>row.split(',')[1]),seq.map(s=>s.id));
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
