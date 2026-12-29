import {routeFor} from './additions';
import {distance,type Data} from './data';
import map from '../../sources/field/dec_satara/highway.json';

export const sataraIds=map.ids;

// Tangent plane at the midpoint. Rotate the viewing axes until the two
// references align, then draw both OSM carriageways on exactly the same axes.
export function sataraPlan(data:Data){
  const seq=routeFor(data,'both','fieldcheck');
  const stops=map.ids.map(id=>{
    const index=seq.findIndex(s=>s.id===id);
    if(index<0)throw Error('Missing Satara reference');
    return {index,stop:seq[index]};
  });
  const [{stop:a},{stop:b}]=stops;
  const next=seq[stops[1].index+1];
  const toMetres=Math.PI*6371008.8/180;
  const lat=(a.lat+b.lat)/2,lon=(a.lon+b.lon)/2;
  const k=Math.cos(lat*Math.PI/180);
  const az=Math.atan2(b.lat-a.lat,(b.lon-a.lon)*k);
  const c=Math.cos(az),s=Math.sin(az);
  const project=(x:number,y:number)=>{
    const dx=(x-lon)*k*toMetres,dy=(y-lat)*toMetres;
    return [c*dx+s*dy,s*dx-c*dy] as const;
  };
  const roads=Object.entries(map.roads).map(([way,coords])=>{
    const [[x,y],[X,Y]]=coords.map(([lon,lat])=>project(lon,lat));
    const slope=(Y-y)/(X-x), intercept=y-slope*x;
    return {way,slope,intercept,heading:X>x?1:-1};
  });
  const branch=data.editions.fieldcheck.changes.find(p=>p.id===b.id);
  return {
    stops, next, roads, offset:distance(a,b)*1000,
    afterKm:next?distance(b,next):0, north:az*180/Math.PI,
    refs:[branch?.url||'',...(branch?.second_url||'').split('|')].filter(Boolean),
    mapPoints:stops.map(({stop:p})=>project(p.lon,p.lat))
  };
}

// The printed titles are Chinese. Explicit caption selections travel with the clip.
export function sataraBookmark(q:URLSearchParams){
  const active=q.get('view')==='satara'&&q.get('clip')==='1';
  const t=Number(q.get('t')),value=active?q.get('lang'):null;
  return {t:active&&t>0&&t<20?t:0,lang:value==='en'||value==='zh'?value:'',autoplay:false};
}

export function sataraCaptionParams(q:URLSearchParams,lang:string){
  if(lang==='zh'||lang==='en')q.set('lang',lang);else q.delete('lang');
}
