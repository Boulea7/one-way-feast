import {type Data,type Correction,type Edition,type Market,type Brand,type Route,type Stop, sources,countryName, names, normalize, position, distance, radians} from './data';
import update from '../../data/updates/plan.json';

export {update};

function stop(q:typeof update.extra[number]|Correction):Stop{
  const {id,city,address,name,country:cc,source,source_id:ref}=q;
  const country=countryName(cc), brand=q.brand as Brand,lat=Number(q.lat),lon=Number(q.lon);
  const search=normalize([cc,country,name,address,city,ref,id,names[brand],
    ...('action' in q?['复核',q.review_id,q.reason,q.basis,sources[q.source],q.action==='add'?'新增':'更正',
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
export function routeFor(data:Data, which:Route, edition:Edition){
  if(edition==='film'||edition==='plus')return ordered(data,which,edition==='plus');
  const extra=edition!=='control'?data.editions.extra.map(r=>{
    const p=stop(r);
    const building=r.precision==='building';
    p.flags='expanded|check'+(building?'|building':'');
    p.search+=normalize(' '+[r.review_id,r.basis,r.directory,building?'楼宇 建筑':'','扩展'].join(' '));
    return p;
  }):[];
  let all=data.nodes.concat(Array.from(additions.values()),extra);
  if(edition==='revised'){
    const removed=new Set(data.editions.removed.map(r=>r.id));
    all=all.filter(p=>!removed.has(p.id)).concat(data.editions.changes.map(stop));
  }
  const seq=data.editions.plans[edition][which].map(i=>all[i]);
  if(seq.length!==all.filter(p=>which==='both'||p.brand===which).length)throw Error('Incomplete route');
  return seq;
}

export function marketsFor(data:Data,v:Edition):Market[]{
  const {routes}=data.editions.stats[v];
  return data.markets.map(([cc,b,n,target,date,single])=>[cc,b,n+(routes[b].additional_points[cc]??0),target,date,single]);
}

export function firstEdition(q:URLSearchParams):Edition{
  const requested=q.get('edition');
  if(requested==='revised'||requested==='film'||requested==='control'||requested==='record'||requested==='plus')return requested;
  // Preserve all historical station links, including custom starting points and chapter links.
  if(q.has('from')||q.has('cut')||['flight','film','vertical','brazil','leg','plates','game'].includes(q.get('view')||''))return 'film';
  if(q.has('stop'))return q.get('stop')?.startsWith('add-')?'record':'film';
  return ['questions','rail','interlocking'].includes(q.get('view')||'')?'record':'revised';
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
