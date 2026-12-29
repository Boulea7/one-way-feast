import sheets from '../../sources/field/dec_recheck/map/districts.json';

export type XY=number[];
export type District={
  stop:XY; old:XY[]; bar:number; width:number; outline:string; adjacent:string;
  layers:Partial<Record<'park'|'water'|'river'|'alley'|'street'|'main'|'block',string>>;
};
type MapSheet={case:string;distance:number[];compare:District;detail:District};
export const doors=new Map<string,MapSheet>(Object.entries(sheets.maps));
export const doorIds=Array.from(doors.keys());

// Label the pin in open space. Keep labels off the compass, scale and the other pin.
export function pinTag([x,y]:XY,peer:XY,w:number){
  const dx=x-peer[0],dy=y-peer[1];
  const spread=Math.abs(dx)<116&&Math.abs(dy)<108;
  const pos=x+(spread?Math.sign(dx)*38:0);
  const top=y<77?y+45:y>143?y-45:y+(dy>0?45:-45);
  const left=top<56?39:6;
  return [Math.min(346-w/2,Math.max(left+w/2,pos)),top];
}
