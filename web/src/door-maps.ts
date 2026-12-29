import mexico from '../../sources/field/dec_mexico/map/atlas.json';
import sheets from '../../sources/field/dec_recheck/map/districts.json';

export type XY=number[];
export type District={
  stop:XY; old:XY[]; bar:number; width:number; outline:string; adjacent:string;
  layers:Partial<Record<'park'|'water'|'river'|'alley'|'street'|'main'|'block',string>>;
};
type MapSheet={case:string;distance:number[];compare:District;detail:District};
export const doors=new Map<string,MapSheet>(Object.entries(sheets.maps));
export const doorIds=Array.from(doors.keys());
export type MexicoSheet={
  case:string;labels:string[];distance:number;branch:string;compare:District;detail:District;
  match?:{
    keep:string;marker:string;denue:string;street:string;house:string;
    keep_brand_m:number;drop_brand_m:number;keep_denue_m:number;drop_denue_m:number;
  };
};
export const mexicoSheets=new Map<string,MexicoSheet>(Object.entries(mexico.maps));
export const mexicoIds=Array.from(mexicoSheets.keys());

// Survey labels sit outside the segment. Keep the centre visible at both scales.
export function surveyTag([x,y]:XY,other:XY,w:number){
  const top=Math.min(184,Math.max(25,y+(y<other[1]?-36:36)));
  const left=top<59?38:7;
  return [Math.min(345-w/2,Math.max(left+w/2,x)),top];
}

// Label the pin in open space. Keep labels off the compass, scale and the other pin.
export function pinTag([x,y]:XY,peer:XY,w:number){
  const dx=x-peer[0],dy=y-peer[1];
  const spread=Math.abs(dx)<116&&Math.abs(dy)<108;
  const pos=x+(spread?Math.sign(dx)*38:0);
  const top=y<77?y+45:y>143?y-45:y+(dy>0?45:-45);
  const left=top<56?39:6;
  return [Math.min(346-w/2,Math.max(left+w/2,pos)),top];
}
