import {type Data,type Correction,type Edition,type Market,type Brand,type Route,type Stop, sources,countryName, names, normalize, nearbyTerms, position, distance, radians} from './data';
import update from '../../data/updates/plan.json';
import south from '../../sources/field/dec_labels/south.json';

export {update};

function stop(q:typeof update.extra[number]|Correction):Stop{
  const {id,city,address,name,country:cc,source,source_id:ref}=q;
  const country=countryName(cc), brand=q.brand as Brand,lat=Number(q.lat),lon=Number(q.lon);
  const search=normalize([cc,country,name,address,city,ref,id,names[brand],
    ...('action' in q?['复核',q.flags.includes('fieldcheck')?'查漏':'',q.review_id,q.reason,q.basis,sources[q.source],q.action==='add'?'新增':'更正',
      {poi:'餐厅',building:'建筑 楼宇',block:'街区'}[q.precision]]:['补站'])].join(' '));
  return {id,lat,lon,cc,city,address,name,source,ref,brand,country,search,
    nearby:null,region:'',flags:'flags' in q?q.flags:'added|check',xyz:position(lat,lon)};
}
export const additions=new Map(update.extra.map(q=>[q.id,stop(q)]));

export function ordered(data:Data,which:Route,extended:boolean) {
  const seq=data.orders[which].map(i=>data.nodes[i]);
  if(extended){
    const version=update.routes[which];
    for(const {seq:index,id} of version.insertions)seq.splice(index-1,0,additions.get(id)!);
    if(seq.length!==version.count)throw Error('Mismatched update data');
  }
  return seq;
}
// The atlas and all its panels share one immutable register per edition.
// A different unpacked Data object must never reuse the preceding snapshot.
type Preset={points?:Stop[];orders:Partial<Record<Route,Stop[]>>};
const presets=new WeakMap<Data,Partial<Record<Edition,Preset>>>();
export function routeFor(data:Data, which:Route, edition:Edition){
  let library=presets.get(data);
  if(!library)presets.set(data,library={});
  const entry:Preset=library[edition]??={orders:{}};
  const existing=entry.orders[which];
  if(existing)return existing;
  if(edition==='film'||edition==='plus')
    return entry.orders[which]=ordered(data,which,edition==='plus');
  const points=entry.points??=register(data,edition);
  const seq=data.editions.plans[edition][which].map(i=>points[i]);
  const count=which==='both'?points.length:points.reduce((n,p)=>n+Number(p.brand===which),0);
  if(seq.length!==count)throw Error('Incomplete route');
  entry.orders[which]=seq;
  return seq;
}

function register(data:Data,edition:Edition){
  const extra=edition!=='control'?data.editions.extra.map(r=>{
    const p=stop(r);
    const building=r.precision==='building';
    p.flags='expanded|check'+(building?'|building':'');
    p.search+=normalize(' '+[r.review_id,r.basis,r.directory,building?'楼宇 建筑':'','扩展'].join(' '));
    return p;
  }):[];
  let all=data.nodes.concat(Array.from(additions.values()),extra);
  if(edition==='revised'||edition==='fieldcheck'){
    const batches=edition==='revised'?[data.editions]:[data.editions,data.editions.fieldcheck];
    for(const batch of batches){
      const removed=new Set(batch.removed.map(r=>r.id));
      const previous=new Map<string,Stop>();
      const kept=all.filter(p=>{
        if(!removed.has(p.id))return true;
        previous.set(p.id,p);
        return false;
      });
      // Match tools/fieldcheck.py. The correction retains the original shop
      // number and location metadata, while the ledger retains the evidence ID.
      const corrected=batch.changes.map(row=>{
        const p=stop(row),was=previous.get(p.id);
        if(batch===data.editions.fieldcheck&&row.action==='edit'&&was?.cc===p.cc){
          p.region=was.region;
          if(was.source.split('|').includes(row.source)){
            p.ref=was.ref||row.source_id;
            p.source=was.source;
            if(was.flags.split('|').includes('inferred')&&!p.flags.split('|').includes('inferred'))p.flags+='|inferred';
          }
          p.search+=normalize(' '+p.region+' '+p.ref);
        }
        return p;
      });
      all=kept.concat(corrected);
    }
  }
  if(edition==='fieldcheck'){
    // Labels are specific to this release. Keep film and comparison stops immutable.
    const {areas,areaLabels,branchLabels}=data.editions.fieldcheck;
    const station=new Map(south.pins.map(r=>[r.id,r.key]));
    const membership=new Map(areaLabels.map(([id,...indices])=>[id,indices]));
    const branches=new Map(branchLabels.map(([id,name,node,version])=>[id,{name,node,version}]));
    all=all.map(p=>{
      const keys=membership.get(p.id);
      if(!keys)return p;
      const branch=branches.get(p.id);
      const labels=keys.map(i=>areas[i]);
      const [province,city,county]=labels.map(q=>q?.[0]);
      const area=city||(province?.endsWith('市')?province:county);
      const district=county!==area?county:undefined;
      const usable=labels.filter(Boolean);
      const divisions=[...new Set(usable.map(q=>q[0]))];
      let search=p.search;
      // Only the fallback suffix is disposable, never an address or store name.
      if(area&&p.nearby){
        const suffix=nearbyTerms(p.nearby);
        if(search.endsWith(suffix))search=search.slice(0,-suffix.length);
      }
      // An exact Yanji match precedes longer names such as Yanjiao.
      const aliases=usable.flatMap(([zh,en])=>[
        normalize(zh),zh.length>2?normalize(zh.replace(/[市区县镇乡]$/,'')):'',
        normalize(en),normalize(en).replace(/ (district|township|subdistrict|county|city|province|town)$/,'')
      ]).filter(Boolean);
      const terms=[divisions.join(''),...aliases];
      const key=station.get(p.id);
      if(key){
        const labels=['广州南站','广州火车南站','Guangzhou South','广州南站 '+key,'广州南站'+key,
          key,'图号 '+key,'广州南站 图号 '+key,'Guangzhou South '+key];
        if(branch)labels.push(branch.name+' '+key,branch.name+' 图号 '+key);
        aliases.push(...labels.map(v=>normalize(v)));
        terms.push(...labels,'南站 站房 图号 '+key);
      }
      if(branch){
        terms.push(branch.name);
        for(const label of [area,district])if(label){
          terms.push(label+branch.name,label.replace(/[市区县]$/,'')+branch.name);
        }
      }
      search+=normalize(' '+terms.join(' '));
      return {...p,area,district,divisions,aliases,branch,search};
    });
  }
  return all;
}

type UnreportedMarket=[string,Brand,number,null,null,null];
export function marketsFor(data:Data,v:Edition){
  const {routes}=data.editions.stats[v];
  const result:(Market|UnreportedMarket)[]=data.markets.map(([cc,b,n,target,date,single])=>
    [cc,b,n+(routes[b].additional_points[cc]??0),target,date,single]);
  // additional_points already uses the company reporting groups. A new
  // market with no disclosure cannot be compared against a zero baseline.
  const known=new Set(data.markets.map(([cc,b])=>b+'/'+cc));
  for(const b of ['mcd','kfc'] as const){
    for(const [cc,n] of Object.entries(routes[b].additional_points)){
      if(n>0&&!known.has(b+'/'+cc))result.push([cc,b,n,null,null,null]);
    }
  }
  return result;
}

export function firstEdition(q:URLSearchParams):Edition{
  const requested=q.get('edition');
  if(requested==='fieldcheck'||requested==='revised'||requested==='film'||requested==='control'||requested==='record'||requested==='plus')return requested;
  // Preserve all historical station links, including custom starting points and chapter links.
  if(q.has('from')||q.has('cut')||['flight','film','vertical','brazil','leg','plates','game'].includes(q.get('view')||''))return 'film';
  if(q.has('stop'))return q.get('stop')?.startsWith('add-')?'record':'film';
  const view=q.get('view')||'';
  if(['questions','rail','interlocking'].includes(view))return 'record';
  return ['moon','review'].includes(view)?'revised':'fieldcheck';
}

export function manualStop(brand:Brand,latitude:string,longitude:string):Stop|null{
  const [lat,lon]=[latitude,longitude].map(s=>/^[-+]?(?:\d+\.?\d*|\.\d+)$/.test(s.trim())?Number(s):NaN);
  if(!(Math.abs(lat)<=90 && Math.abs(lon)<=180))return null;
  return {id:'trial-'+brand,city:'',address:'',cc:'',name:'试算坐标',brand,lat,lon,source:'local',
    search:'',nearby:null,country:'自填坐标',xyz:position(lat,lon),flags:'hypothetical',region:'',ref:''};
}

export function single(seq:Stop[],q:Stop){
  if(!seq.length)throw Error('Route is empty');
  let prev=distance(q,seq[0]), extra=prev, index=0;
  let near=seq[0].brand===q.brand?prev:Infinity, nearest=0;
  for(let i=1;i<seq.length;i++){
    const d=distance(q,seq[i]);
    if(seq[i].brand===q.brand&&d<near){near=d;nearest=i}
    const cost=prev+d-distance(seq[i-1],seq[i]);
    if(cost<extra){extra=cost;index=i}
    prev=d;
  }
  if(prev<extra){extra=prev;index=seq.length}
  return {index,extra:Math.max(0,extra),near,nearest};
}

// Local azimuthal equidistant projection. Bearing is clockwise from true north.
export function offsets(center:Stop,p:Stop){
  const phi=center.lat*radians,theta=p.lat*radians,delta=(p.lon-center.lon)*radians;
  const angle=Math.atan2(Math.cos(theta)*Math.sin(delta),
    Math.cos(phi)*Math.sin(theta)-Math.sin(phi)*Math.cos(theta)*Math.cos(delta));
  const d=distance(center,p);
  return {x:d*Math.sin(angle),y:-d*Math.cos(angle)};
}
