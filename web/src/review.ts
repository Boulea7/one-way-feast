import {type Correction,type Data,type EditKind,type Removal,type Stop,normalize,locationName,names,distance,REPO} from './data';
import {offsets,routeFor} from './additions';

export const actionLabel:Record<EditKind,string>={move:'校位',add:'新增',edit:'修订',omit:'移出'};
export const showcase=['m-5d4eec72fb126','k-51c060dd6c3d0','k-93755ded99efa','add-9dabea6cb7ab7'];

// Evidence URLs and review files are independent lists, not paired by index.
export function reviewLinks(value:string,label:string,kind:'url'|'review_file'){
  const links=value.split('|').map(s=>s.trim()).filter(Boolean);
  return links.map((link,i)=>{
    const href=kind==='review_file'?REPO+'/blob/main/'+link:link;
    if(!href.startsWith('https://'))throw Error('Invalid review link');
    return {href,title:links.length===1?label:label+' '+(i+1)};
  });
}

export function evidenceLinks(entry:Correction|Removal,label='查看依据'){
  return [...reviewLinks(entry.url,label,'url'),...reviewLinks(entry.second_url||'','补充资料','url')];
}

type Rank={point:Stop;i:number};
export type ReviewCase={
  entry:Correction|Removal;
  point:Stop;
  before?:Rank;after?:Rank;
  paired:boolean;
  meters:number;
  search:string;
};

export function reviewCases(data:Data){
  const register=routeFor(data,'both','record'), active=routeFor(data,'both','revised');
  const ranks=(seq:Stop[])=>new Map(seq.map((point,i)=>[point.id,{point,i}]));
  const old=ranks(register),live=ranks(active);
  const entries=[...data.editions.changes,...data.editions.removed.filter(q=>q.action==='omit')];
  const list=entries.map(entry=>{
    const before=old.get(entry.id);
    const peer='same_as' in entry&&entry.same_as;
    const after=live.get(peer||entry.id);
    if((!!before===(entry.action==='add'))|| (!!after!==(entry.action!=='omit'||!!peer)))throw Error('Unpaired field note');
    const point=(after||before)!.point;
    const meters=before&&after?1000*distance(before.point,after.point):0;
    const search=normalize([before?.point.search,after?.point.search,locationName(point),names[point.brand],
      entry.id,entry.reason,entry.review_file,actionLabel[entry.action],'basis' in entry?entry.basis:''].join(' '));
    return {point,before,after,entry,paired:!!peer,meters,search};
  });
  const rank=(r:ReviewCase)=>{const i=showcase.indexOf(r.entry.id);return i<0?100:i};
  list.sort((a,b)=>rank(a)-rank(b)||a.point.cc.localeCompare(b.point.cc)||a.entry.id.localeCompare(b.entry.id));
  return {active,list};
}

// Local azimuthal equidistant view. Use the older point as the origin so
// both bearing and distance to the corrected point remain exact here.
export function neighborhood(active:Stop[],item:ReviewCase){
  const origin=(item.before||item.after)!.point;
  const vector=offsets(origin,item.point);
  const span=Math.hypot(vector.x,vector.y);
  const target=span>0?span*1.6:1.8;
  const radius=Math.max(.15,target);
  const scale=96/radius;
  const x=scale*vector.x,y=scale*vector.y;
  const A={x:165-x/2,y:123-y/2},B={x:165+x/2,y:123+y/2};
  const pins=[];
  const cells=new Set<string>();
  for(const site of active){
    if(site.id===item.point.id||Math.abs(site.lat-origin.lat)*110>radius*3)continue;
    if(distance(site,origin)>radius*3)continue;
    const p=offsets(origin,site);
    const px=A.x+p.x*scale,py=A.y+p.y*scale;
    const tile=site.brand+'/'+Math.floor(px/6)+'/'+Math.floor(py/6);
    if(px>6&&px<324&&py>8&&py<238&&!cells.has(tile)){
      cells.add(tile);
      pins.push({x:px,y:py,brand:site.brand,id:site.id});
    }
  }
  const limit=52/scale;
  const unit=10**Math.floor(Math.log10(limit));
  const km=([5,2,1].find(k=>k*unit<=limit)||1)*unit;
  return {A,B,pins,bar:km*scale,km,bearing:span>0?(360+Math.atan2(x,-y)*180/Math.PI)%360:null};
}
