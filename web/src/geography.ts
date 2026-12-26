import {unzlibSync} from 'fflate';
import clues from '../../sources/questions/points.json';
import {distance,radians,type Stop} from './data';
import {arcPoints} from './viewport';
import {type Field,projectRelief,type ReliefView} from './relief';

export const locations=['yushu','sonla','dahab'] as const;
export type Place=typeof locations[number];
export const cases=clues.map((q,i)=>({...q,key:locations[i]||locations[0]}));
export type Study=ReturnType<typeof study>[number];
export function study(seq:Stop[]){
  const ids=new Set(seq.map(p=>p.id));
  return cases.filter(q=>ids.has(q.id)).map(clue=>{
    const index=seq.findIndex(p=>p.id===clue.id);
    if(index<1 || index>=seq.length-1)throw Error('Study needs two neighbouring stops');
    const [a,b,c]=seq.slice(index-1,index+2);
    const first=distance(a,b),last=distance(b,c),direct=distance(a,c);
    return {clue,index,stops:[a,b,c],first,last,direct,saved:first+last-direct};
  });
}

export function bypass(seq:Stop[],ids:readonly string[]){
  // Reconnect *all* retained stops. This also works for consecutive omissions.
  const omitted=new Set(ids);
  let previous:Stop|undefined,km=0,n=0;
  for(const p of seq){
    if(omitted.has(p.id))continue;
    if(previous)km+=distance(previous,p);
    previous=p;
    n++;
  }
  return {km,n};
}

type Geo={z:number;x0:number;y0:number};
type Wire=Omit<Field,'mesh'>&Geo&{mesh:string;url:string};
export type Relief=Field&Geo;
type Pack={grid:Relief;photo:HTMLImageElement};
declare global {interface Window {FEAST_LAND?:Partial<Record<Place,Wire>>}}
const tiles=new Map<Place,Promise<Pack>>();
export function loadMap(key:Place){
  if(!tiles.has(key)){
    const request=async()=>{
      if(!window.FEAST_LAND?.[key]){
        await new Promise<void>((ok,no)=>{
          const s=document.createElement('script');
          s.src='./terrain/'+key+'.js?v=120';
          s.onload=()=>{s.remove();ok()};
          s.onerror=()=>{s.remove();no(Error('Missing terrain sheet'))};
          document.head.appendChild(s);
        });
      }
      const {mesh,url,...data}=window.FEAST_LAND![key]!;
      const bytes=unzlibSync(Uint8Array.from(atob(mesh),c=>c.charCodeAt(0)));
      if(bytes.length!==data.cols*data.rows)throw Error('Bad terrain dimensions');
      const photo=new Image();
      photo.src=url;
      await photo.decode();
      return {photo,grid:{...data,mesh:bytes}};
    };
    tiles.set(key,request().catch(e=>{tiles.delete(key);throw e}));
  }
  return tiles.get(key)!;
}

type XY=[number,number];
export function uv(grid:Relief,lat:number,lon:number):XY {
  const n=2**grid.z;
  return [((lon+180)/360*n-grid.x0)/grid.w,
    ((1-Math.asinh(Math.tan(lat*radians))/Math.PI)*.5*n-grid.y0)/grid.h];
}
export function texturePaths(grid:Relief,{stops:[a,b,c]}:Study){
  const path=(from:Stop,to:Stop)=>arcPoints(from,to,160).map(([x,y,z])=>
    uv(grid,Math.atan2(y,Math.hypot(x,z))/radians,Math.atan2(x,z)/radians));
  return {via:[...path(a,b),...path(b,c).slice(1)],direct:path(a,c),spots:[a,b,c].map(p=>uv(grid,p.lat,p.lon))};
}
export function lens(f:Relief,points:XY[],width:number,height:number,angle:number){
  const u=points.map(a=>a[0]),v=points.map(a=>a[1]),ratio=f.h/f.w;
  const cx=(Math.max(...u)+Math.min(...u))/2,cy=(Math.max(...v)+Math.min(...v))/2;
  const dy=(Math.max(...v)-Math.min(...v))*ratio;
  const span=Math.max(.22,(Math.max(...u)-Math.min(...u))*1.42,
    (dy*Math.cos(angle*radians)+.023*Math.sin(angle*radians))*width/height*1.61);
  let view:ReliefView={cx,cy,span,width,height,angle};
  for(let i=0;i<2;i++){
    let scale=1;
    for(const uv of points){
      const [x,y]=projectRelief(f,view,...uv);
      scale=Math.max(scale,Math.abs(x/width-.5)/.372,Math.abs(y/height-.5)/.327);
    }
    view.span*=scale;
  }
  return view;
}
