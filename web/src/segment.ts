import {distance,fmt,type Stop} from './data';

export const samePin=(a:Stop,b:Stop)=>a.lat===b.lat&&a.lon===b.lon;

// Test the unrounded distance first. 0.20 m is not a shared pin, and
// 999.86 m must not turn into a kilometre just because we use whole metres.
export function segmentLabel(km:number,short=false){
  if(km===0)return '0 米';
  if(km<.001)return short?'<1 米':'不足 1 米';
  if(km<.9995)return fmt(km*1000)+' 米';
  if(km<1)return short?'<1 km':'不足 1 公里';
  const digits=km<10?2:short&&km>=100?0:1;
  return fmt(km,digits)+(short?' km':' 公里');
}

export function segment(a:Stop,b:Stop){
  const shared=samePin(a,b);
  const km=distance(a,b);
  // Different coordinates can still describe the same point at a pole.
  const label=shared?'同一坐标 · 0 米':km===0?'不足 1 米':segmentLabel(km);
  const text=shared?'0 米':km===0?'<1 米':segmentLabel(km,true);
  return {shared,km,label,text};
}
