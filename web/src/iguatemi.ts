import {distance, type Data,type Stop} from './data';
import {additions,ordered,update} from './additions';
import geometry from '../../data/updates/iguatemi.json';

export const iguatemi=geometry;
const q=additions.get(geometry.added_id)!;
export const included=(s:Stop)=>s.cc==='BR'||!additions.has(s.id);

export type MallRoute='kfc'|'both';
export function mallIndex(route:MallRoute){
  return update.routes[route].insertions.find(r=>r.id===geometry.added_id)!.seq-1;
}

export function moveWest(metres:number){
  if(!Number.isFinite(metres)||metres<0||metres>60)throw Error('Outside tested footprint');
  const lon=q.lon+(Number(geometry.simulated_lat_lon[1])-q.lon)*metres/60;
  return {...q,lon};
}

export function mallStudy(data:Data){
  // The other 22 Brazilian additions keep their order. Only this point is reinserted.
  const base=ordered(data,'both',true).filter(s=>included(s)&&s.id!==q.id);
  const offset=Number(geometry.recorded.group_upper_km)-geometry.recorded.added_m/1000;
  const cost=(point:Stop,i:number)=>{
    const a=base[i-1],b=base[i];
    return (a?distance(a,point):0)+(b?distance(point,b):0)-(a&&b?distance(a,b):0);
  };
  // Moving by d changes each gap cost by at most 2d (two incident edges).
  // A gap trailing the best by >4d cannot win anywhere on this slider.
  const indices=Array.from({length:base.length+1},(_,i)=>i);
  const costs=indices.map(i=>cost(q,i));
  const best=costs.reduce((a,b)=>Math.min(a,b));
  const shortlist=indices.filter(i=>costs[i]<=best+.240001);
  if(Math.abs(best-geometry.recorded.added_m/1000)>1e-6)throw Error('Rebuild mall detours');
  return (metres:number)=>{
    const point=moveWest(metres);
    const index=shortlist.reduce((i,j)=>cost(point,j)<cost(point,i)?j:i);
    const km=cost(point,index);
    return {km,total:offset+km,left:base[index-1],right:base[index],index};
  };
}
