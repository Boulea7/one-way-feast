import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';

const {outputFiles:[js]}=await build({
  stdin:{contents:'export * from "./mexico-stops";export * from "./data";export * from "./review";export * from "./door-maps";export * from "./additions";',
    resolveDir:fileURLToPath(new URL('../src/',import.meta.url))},
  loader:{'.txt':'text'},platform:'browser',format:'esm',bundle:true,write:false
});
const {meridaVisit,mexicoFilm,unpack,routeFor,reviewCases,mexicoNotes,mexicoSheets,sourceLinks,normalize}=await import(
  'data:text/javascript;base64,'+Buffer.from(js.contents).toString('base64'));

const read=file=>readFileSync(new URL('../../'+file,import.meta.url),'utf8');
const source=file=>read('sources/field/dec_mexico/'+file);
function published(){
  const previous=globalThis.window;
  try{
    globalThis.window={FEAST:JSON.parse(read('docs/tour.js').match(/window\.FEAST=("[A-Za-z0-9+/=]+");/)[1])};
    const data=unpack(),{active,list}=reviewCases(data,true);
    const inMexico=seq=>new Map(seq.filter(p=>p.cc==='MX').map(p=>[p.id,p]));
    return {live:inMexico(active),order:active,notes:list.filter(mexicoNotes),
      brands:Object.fromEntries(['kfc','mcd'].map(b=>[b,inMexico(routeFor(data,b,'fieldcheck'))]))};
  }finally{
    if(previous===undefined)delete globalThis.window;else globalThis.window=previous;
  }
}
const {live,order,notes,brands}=published();
const byId=new Map(notes.map(q=>[q.entry.id,q]));
// Both coordinate tables have unquoted, comma-free identifiers and numeric fields.
const signals=new Map(),markers=new Map();
for(const row of source('signals.csv').trim().split(/\r?\n/).slice(1)){
  const [id,brand,,lat,lon]=row.split(',');
  signals.set(id,{brand,lat:+lat,lon:+lon});
}
for(const row of source('../dec_stores/markers.csv').trim().split(/\r?\n/)){
  const [key,market,,lat,lon,,slug]=row.split(',');
  if(market==='MX')markers.set(key,{slug,lat:+lat,lon:+lon});
}
const geo=new Map(JSON.parse(source('places.geojson')).features.map(f=>[f.id,f.geometry]));
const rad=Math.PI/180,R=6371008.8,xy=([lon,lat])=>({lat,lon});
function metres(a,b){
  const h=Math.sin((a.lat-b.lat)*rad/2)**2+Math.cos(a.lat*rad)*Math.cos(b.lat*rad)*Math.sin((a.lon-b.lon)*rad/2)**2;
  return 2*R*Math.asin(Math.sqrt(h));
}
function close(actual,expected,tolerance,id){
  assert.ok(Math.abs(actual-expected)<=tolerance,id+': '+actual+' vs '+expected+' ± '+tolerance);
}
// Triangulate relative to a local origin to preserve sub-metre precision.
function centroid([[x,y],...ring]){
  let area=0,sx=0,sy=0;
  for(let i=1;i<ring.length;i++){
    const [a,b]=ring[i-1],[c,d]=ring[i],w=(a-x)*(d-y)-(b-y)*(c-x);
    area+=w;sx+=(a+c-2*x)*w;sy+=(b+d-2*y)*w;
  }
  return xy([x+sx/(3*area),y+sy/(3*area)]);
}
function landmark(id,p){
  const {coordinates:c,type}=geo.get(id);
  if(type==='Polygon')return centroid(c[0]);
  assert.equal(type,'LineString');
  // Closest point on the source way in its native lon/lat coordinate system.
  return c.slice(1).map(([x,y],i)=>{
    const [a,b]=c[i],u=x-a,v=y-b,t=Math.max(0,Math.min(1,((p.lon-a)*u+(p.lat-b)*v)/(u*u+v*v)));
    return xy([a+u*t,b+v*t]);
  }).sort((a,b)=>Math.hypot(a.lon-p.lon,a.lat-p.lat)-Math.hypot(b.lon-p.lon,b.lat-p.lat))[0];
}

test('Mexico · published stop precision follows the selected source, including the mall parcel and landmark node',()=>{
  for(const {point,entry} of notes.filter(q=>q.entry.action!=='omit')){
    const {id,source_id:ref}=entry,sheet=mexicoSheets.get(id);
    assert.equal(entry.review_id,'mx-denue-'+sheet.case);
    assert.equal(signals.get(sheet.case).brand,point.brand,id);
    assert.equal(brands[point.brand].get(id),point,id);
    const feature=entry.source==='osm'?geo.get(ref[0]+ref.split('/')[1]):null;
    const ring=feature?.type==='Polygon'&&feature.coordinates[0];
    const center=ring?centroid(ring):feature?xy(feature.coordinates):signals.get(ref);
    close(metres(center,point),0,.009,id); // route coordinates rounded to seven decimal places
    assert.equal(entry.radius_m,ring?String(Math.ceil(Math.max(...ring.map(v=>metres(center,xy(v)))))):'',id);
    const precision=ring&&sheet.case!=='8696234'?'building':'block';
    assert.equal(entry.precision,precision,id);
    assert.ok(point.flags.split('|').includes(precision),id);
    assert.equal(Boolean(sheet.detail.outline),Boolean(ring),id);
    if(feature)assert.ok(sourceLinks(entry).some(l=>l.href==='https://www.openstreetmap.org/'+ref),id);
    else assert.equal(ref,sheet.case,id);
  }
});

test('Mexico · each alias points to a stop closer to BOTH the brand pin and the independent DENUE observation',()=>{
  for(const {entry,before,after,paired} of notes.filter(q=>q.entry.same_as)){
    const {id}=entry,{match}=mexicoSheets.get(id),marker=markers.get(match.marker);
    assert.ok(paired&&!live.has(id)&&!brands.kfc.has(id),id);
    assert.equal(after.point,brands.kfc.get(match.keep),id);
    assert.ok(sourceLinks(entry).some(l=>l.href==='https://kfc.com.mx/stores/'+marker.slug),id);
    for(const [kind,ref] of [['brand',marker],['denue',signals.get(match.denue)]]){
      const keep=metres(after.point,ref),drop=metres(before.point,ref);
      assert.ok(keep<drop,id);
      close(match['keep_'+kind+'_m'],keep,.006,id);
      close(match['drop_'+kind+'_m'],drop,.006,id);
    }
  }
});

const coast=JSON.parse(source('map/coast.json'));
test('Mexico · displaced 7027 has no successor, and the coast and mall maps measure different pairs',()=>{
  const [id,a,b]=coast.ids,{before,after,paired,entry}=byId.get(id);
  const old=before.point,kap=live.get(a),other=live.get(b);
  assert.deepEqual([old.ref,kap.ref,other.ref],['7027','KAP','027']);
  assert.ok(!after&&!paired&&!brands.mcd.has(id)&&!live.has(id));
  close(coast.km,metres(old,kap)/1000,.006,id);
  close(coast.mall,metres(kap,other),.006,id);
  assert.equal(coast.mall,mexicoSheets.get(id).distance);
  const [[x,y],[u,v]]=coast.pins;
  assert.ok(x<u&&y<v);
  close(Math.hypot(x-u,y-v)*200/coast.bar,coast.km,1,id);
  const links=new Map(sourceLinks(entry,true).map(l=>[l.title,l.href]));
  assert.match(links.get('KAP 店页'),/\/aca-la-gran-plaza-kap$/);
  assert.match(links.get('027 店页'),/\/mcdonalds-acapulco-papagayo-027$/);
  assert.match(links.get('品牌餐厅名单'),/^https:\/\/cupones\.mcdonalds\.com\.mx\//);
  assert.match(links.get('地址冲突'),/\/dec_mexico\/conflicts\.csv$/);
});

// Each comparison has a specific subject. A nearby shop, a landmark, an old pin
// and a second survey record are not interchangeable, even at the same address.
function endpoints({point:p,before,entry},key){
  if(entry.same_as||entry.action==='move')return [p,before.point];
  if(entry.id===coast.ids[0])return coast.ids.slice(1).map(id=>live.get(id));
  const ways={8833818:'w183910706',9307697:'w915927361',9687565:'w868854301',11729584:'w765781371'};
  if(ways[key])return [p,landmark(ways[key],p)];
  switch(key){
    case '9469356':return [p,live.get('k-9e349e20ce418')]; // Mérida, Calle 65 and Calle 67
    case '12297210':return [p,live.get('k-661440d949eca')];
    case '12296890':return [signals.get(key),signals.get('11786131')]; // Veracruz, one shop
    case '6864167':return [p,signals.get('6864035')]; // Toluca 700 vs corrected 705
    case '9438205':return [p,markers.get('MX400')];
    case '':return [p,signals.get('6303724')]; // closed Colima shop
    default:return [p,signals.get(key)];
  }
}
test('Mexico · actual source coordinates agree with map pin roles, north and metric scales',()=>{
  for(const q of notes){
    const id=q.entry.id,sheet=mexicoSheets.get(id),[a,b]=endpoints(q,sheet.case);
    close(sheet.distance,metres(a,b),.006,id);
    const {stop:[x,y],old:[[u,v]],bar,width}=sheet.compare;
    const scale=width/bar;
    // Atlas coordinates and scale bars are each rounded to 0.01 SVG units.
    const tolerance=.011+.005*sheet.distance/bar;
    close(x-u,(a.lon-b.lon)*rad*R*Math.cos((a.lat+b.lat)*rad/2)*scale,tolerance,id+' east');
    close(v-y,(a.lat-b.lat)*rad*R*scale,tolerance,id+' north');
    assert.deepEqual(sheet.detail.old,[],id);
  }
});

test('Mexico · the v1.8.1 camera survey records one consecutive leg and a separate DENUE comparison',()=>{
  const {merida,veracruz}=JSON.parse(read('studio/mx/survey.json'));
  assert.equal(mexicoFilm.edition,'v1.8.1');
  assert.ok(read('studio/mx/build.py').includes("s['edition']='v1.8.1'"));
  assert.deepEqual(mexicoFilm.merida,[{id:'k-9e349e20ce418',branch:'1129'},{id:'add-a2fa8a247793f',branch:'1397'}]);
  assert.deepEqual(merida.points.map(p=>[p.id,p.visit]),[['k-9e349e20ce418',61300],['add-a2fa8a247793f',61301]]);
  assert.deepEqual(veracruz.points.map(p=>[p.id,p.visit]),[['11786131',null],['12296890',60702]]);
  for(const [shot,m] of [[merida,316.341949],[veracruz,99.038103]]){
    close(shot.metres,m,.000001,'survey');
    close(metres(...shot.points),m,.000001,'coordinates');
  }
  for(const p of merida.points)close(metres(p,live.get(p.id)),0,.01,p.id);
  for(const p of veracruz.points)close(metres(p,signals.get(p.id)),0,.01,p.id);
});

test('Mexico · live route retains the two filmed shops and only one Veracruz stop',()=>{
  const a='k-9e349e20ce418',b='add-a2fa8a247793f',c='add-9a83db287d504';
  const merida=mexicoSheets.get(b),veracruz=mexicoSheets.get(c);
  assert.equal(merida.case,'9469356');
  assert.equal(merida.branch,'1397');
  assert.equal(veracruz.branch,'1439');
  for(const id of [a,b,c])assert.equal(live.get(id).brand,'kfc',id);
  assert.match(live.get(a).address,/Calle 67/);
  assert.match(live.get(b).address,/Calle 65/);
  assert.equal(live.get(c).ref,'12296890');
  const i=order.indexOf(live.get(a)),j=order.indexOf(live.get(b));
  assert.ok(i>=0&&j>=0&&order.includes(live.get(c)));
  const visit=meridaVisit(order);
  assert.equal(visit.index,Math.min(i,j));
  assert.ok(visit.order.startsWith(i<j?'1129':'1397')&&visit.order.endsWith(i<j?'1397':'1129'));
  if(Math.abs(i-j)===2&&order[visit.index+1].brand==='mcd')assert.match(visit.order,/→ 麦当劳 →/);
  close(merida.distance,316.34,.005,'Mérida');
  close(veracruz.distance,99.04,.005,'Veracruz');
  close(metres(live.get(a),live.get(b)),merida.distance,.01,'1129 → 1397');
  close(metres(signals.get(veracruz.case),signals.get('11786131')),veracruz.distance,.01,'DENUE');
  assert.equal([...live.values()].filter(p=>p.brand==='kfc'&&metres(p,live.get(c))<150).length,1);
});

test('Mexico · the live jump targets the earlier shop in either direction, with or without intermediate stops',()=>{
  const a=live.get('k-9e349e20ce418'),b=live.get('add-a2fa8a247793f');
  const m={id:'m-834a71e75f542',brand:'mcd'},other={id:'another',brand:'kfc'};
  for(const [route,index,order] of [
    [[a,b],0,'1129 → 1397'],[[other,b,a],1,'1397 → 1129'],
    [[other,a,m,b],1,'1129 → 麦当劳 → 1397'],[[b,m,a],0,'1397 → 麦当劳 → 1129'],
    [[a,other,b],0,'1129 → 肯德基 → 1397'],[[b,m,other,a],0,'1397 → 途经 2 站 → 1129']
  ])assert.deepEqual(meridaVisit(route),{index,order});
  for(const incomplete of [[],[a],[b],[{...a,brand:'mcd'},b]])assert.equal(meridaVisit(incomplete),null);
});

test('Mexico · Toluca 700 stays separate from 705 after the correction and a distant address twin remains',()=>{
  const moved=byId.get('k-cb45644c169f3'),added=byId.get('add-6f18bfbdbafae');
  const former=moved.before.point,corrected=moved.after.point,building=added.after.point;
  assert.equal(former.id,corrected.id);
  assert.equal(moved.paired,false);
  assert.equal(added.before,undefined);
  assert.notEqual(building.id,corrected.id);
  assert.ok(metres(former,building)<20);
  assert.ok(metres(corrected,building)>440);
  assert.ok(metres(corrected,live.get('k-17dc62d4997d9'))>59000);
  close(moved.meters,metres(former,corrected),.001,corrected.id);
});

test('Mexico · the search index distinguishes aliases, both original numbers, and independent additions',()=>{
  function hits(text){
    const terms=normalize(text).split(/\s+/);
    return notes.filter(q=>terms.every(t=>q.search.includes(t))).map(q=>q.entry.id).sort();
  }
  assert.deepEqual(hits('MX126 801 归并'),['k-1b8d3083567a1']);
  assert.deepEqual(hits('Merida 1397 新增'),['add-a2fa8a247793f']);
  assert.deepEqual(hits('Toluca 校位 1123'),['k-cb45644c169f3']);
  assert.deepEqual(hits('Toluca 新增 1100'),['add-6f18bfbdbafae']);
  const aliases=hits('MX378 重号 6395337');
  assert.deepEqual(aliases,['k-0ea14d5828352','k-b3c2c4b38e434']);
  assert.deepEqual(hits('k-0751da4a1acca 合并'),aliases);
  assert.deepEqual(hits('k-0751da4a1acca '+aliases[0]),[aliases[0]]);
  assert.deepEqual(hits('7027 移出'),[coast.ids[0]]);
  assert.deepEqual(hits('7027 重号'),[]);
  assert.deepEqual(hits('7027 归并'),[]);
});

test('Mexico · three caption tracks follow the 24 fps cuts and stamp the correct cities at 21 and 22 seconds',()=>{
  // Zero-based frames with exclusive ends. The two stamp impacts are Blender frames 505 and 529.
  const cuts=[[3,70],[72,142],[144,203],[204,287],[288,382],[384,478],[504,528],[528,576]];
  const ms=frame=>Math.round(frame*1000/24);
  for(const [file,merida,veracruz,two,one] of [
    ['mx.vtt','梅里达','韦拉克鲁斯',/两家/,/暂.*一家/],
    ['mx.en.vtt','Mérida','Veracruz',/\btwo\b/i,/\bone\b.*\bnow\b/i],
    ['mx.es.vtt','Mérida','Veracruz',/\bdos\b/i,/\buna\b.*\bahora\b/i]
  ]){
    const [header,...blocks]=read('docs/'+file).trim().split(/\r?\n\r?\n/);
    assert.equal(header,'WEBVTT',file);
    assert.equal(blocks.length,cuts.length,file);
    const cues=blocks.map((block,i)=>{
      const [time,...lines]=block.split(/\r?\n/);
      const match=/^00:00:(\d\d\.\d{3}) --> 00:00:(\d\d\.\d{3}) line:\d+%$/.exec(time);
      const label=file+' cue '+(i+1);
      assert.ok(match&&lines.join('').trim(),label);
      assert.deepEqual(match.slice(1).map(t=>Math.round(Number(t)*1000)),cuts[i].map(ms),label);
      return lines.join(' ');
    });
    const numbers=i=>cues[i].match(/A?\d+/g)??[];
    assert.deepEqual(numbers(1),['65','1397'],file);
    assert.deepEqual(numbers(2),['67','1129'],file);
    assert.deepEqual(numbers(3),file==='mx.es.vtt'?['67','65','316']:['316','67','65'],file);
    assert.deepEqual(numbers(4),['99'],file);
    assert.deepEqual(numbers(5),['A15','A16','1439'],file);
    for(const i of [1,6])assert.ok(cues[i].includes(merida)&&!cues[i].includes(veracruz),file);
    for(const i of [4,7])assert.ok(cues[i].includes(veracruz)&&!cues[i].includes(merida),file);
    for(const i of [6,7])assert.match(cues[i],/^\[(盖章声|Stamp|Sello)\]/,file);
    assert.match(cues[6],two,file);
    assert.match(cues[7],one,file);
  }
});
