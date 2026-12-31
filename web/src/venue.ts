import data from '../../sources/field/dec_models/outlines.json';

type XY=[number,number];
type RecordRow=[string,string[],number,XY[]];

export type Model={
  ref:string;
  ids:string[];
  points:XY[];
  gap:number;
  east:number;
  north:number;
};

function span(ns:number[]){
  const lo=Math.min(...ns),hi=Math.max(...ns);
  return {size:hi-lo,centre:(lo+hi)/2};
}

export const models=new Map<string,Model>();
for(const [ref,ids,gap,points] of data as RecordRow[]){
  const east=span(points.map(p=>p[0])).size/100, north=span(points.map(p=>p[1])).size/100;
  const model={ref,ids,gap:gap/100,east,north,points};
  for(const id of ids)models.set(id,model);
}

// Orthographic camera looking at the local EN plane. Keep the map origin at
// the registered pin, even when the page gives a point off the building.
function n(x:number){return String(Math.round(x*100)/100)}
function xy([x,y]:XY){return n(x)+' '+n(y)}
export function projectVenue(model:Model,tilt:number){
  const angle=-.52*tilt;
  const cos=Math.cos(angle),sin=Math.sin(angle),pitch=Math.cos(1.01*tilt);
  const turn=([x,y]:XY):XY=>[cos*x+sin*y, (sin*x-cos*y)*pitch];
  const rotated=model.points.map(turn);
  const west=span([0,...rotated.map(p=>p[0])]);
  const up=span([0,...rotated.map(p=>p[1])]);
  const scale=Math.min(249/west.size,(146-20*tilt)/up.size);
  const thick=tilt*21;
  // Reserve room above an extreme north pin for the enamel head.
  const pin:XY=[160-west.centre*scale,Math.max(39*tilt,101-up.centre*scale-.45*thick)];
  function plot([east,north]:number[]):XY{
    const [x,y]=turn([east,north]);
    return [pin[0]+x*scale,pin[1]+y*scale];
  }
  const points=model.points.map(plot);
  const top='M'+points.map(xy).join('L')+'Z';
  const walls=points.map((a,i)=>{
    const b=points[(i+1)%points.length],dx=b[0]-a[0],dy=b[1]-a[1];
    const start=xy(a)+'L'+xy(b);
    const light=dx/Math.max(.0001,Math.hypot(dx,dy));
    return {depth:b[1]+a[1],dx,light,side:(depth:number)=>'M'+start+'v'+n(depth)+'L'+xy([a[0],a[1]+depth])+'Z'};
  }).filter(w=>w.dx>.00001).sort((a,b)=>a.depth-b.depth);
  // North units are foreshortened in the tilted view. Only show a scalar bar
  // for the north-up view. A real-world height is deliberately not implied.
  const bar=[200,100,50,25,20,10,5,2,1].find(m=>m*100*scale<=68)??1;
  const orient=Math.atan2(sin,cos*pitch)*180/Math.PI;
  const grid=100*scale*bar;
  return {pin,plot,points,top,walls,thick,bar,grid,orient,pitch,rot:angle*180/Math.PI};
}
