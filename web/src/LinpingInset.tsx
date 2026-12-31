import {fmt} from './data';
import trial from '../../sources/field/dec_linping/result.json';
import plates from '../../sources/field/dec_linping/map/plates.json';

type Position={x:number;y:number};
type Place={lat:number;lon:number};
type Mode=keyof typeof trial.routes & ('both'|'mcd');

export function linpingProjection(mode:keyof typeof plates){
  const {center:[x,y],widthKm}=plates[mode];
  const scale=480/widthKm, dy=Math.PI/180*trial.radius_km*scale, dx=dy*Math.cos(y*Math.PI/180);
  const project=(p:Place)=>({x:240+(p.lon-x)*dx,y:132-(p.lat-y)*dy});
  return {project,scale};
}

function Land({plate}:{plate:keyof typeof plates}){
  return <g className="inset-land">
    {Object.entries(plates[plate].layers).map(([role,d])=>
      <path className={'inset-'+role} key={role} d={d}/>)}
  </g>;
}

function Station({pos,end=false,point}:{pos:Position;end?:boolean;point:{brand:string;seq:number}}){
  const left=end&&point.brand==='kfc';
  return <g transform={'translate('+pos.x+' '+pos.y+')'}>
    {point.brand==='kfc'?<rect className="inset-k" x="-7" y="-7" width="14" height="14" rx="2"/>:
      <circle className="inset-m" r="7"/>}
    <text textAnchor={left?'end':'start'} x={left?-19:19} y="6">第 {fmt(point.seq)} 站</text>
  </g>;
}

function Candidate({pos,insert}:{pos:Position;insert:boolean}){
  return <g transform={'translate('+pos.x+' '+pos.y+')'}>
    <circle className="inset-ring" r="15"/>
    <circle className={insert?'inset-m':'inset-pending'} r="8"/>
    <rect x="23" y="-15" width="115" height="31" rx="6" fill="var(--ink)"/>
    <text className="inset-label" x="80.5" y="6" textAnchor="middle">临平 · 待核</text>
  </g>;
}

function Arcs({a,b,c,insert,both}:{a:Position;b:Position;c:Position;insert:boolean;both:boolean}){
  const original='M'+a.x+','+a.y+' L'+b.x+','+b.y;
  const approach='M'+a.x+','+a.y+' L'+c.x+','+c.y;
  const guide=approach+' L'+b.x+','+b.y;
  return <g fill="none" strokeLinejoin="round" strokeLinecap="round">
    <path d={original} className="inset-casing"/>
    <path d={original} className={insert?'inset-original':both?'inset-to-k':'inset-to-m'}/>
    {insert&&<>
      <path d={guide} className="inset-casing"/>
      <path d={both?approach:guide} className="inset-draw inset-to-m" pathLength="1"/>
      {both&&<path d={'M'+c.x+','+c.y+' L'+b.x+','+b.y} className="inset-to-k inset-next"/>}
    </>}
  </g>;
}

function Detail({insert}:{insert:boolean}){
  const {project}=linpingProjection('detail');
  const {before,after}=trial.routes.mcd;
  const a=project(before),b=project(after),c=project(trial.candidate);
  return <g>
    <rect x="11" y="10" width="198" height="198" rx="8" fill="var(--sheet)" stroke="var(--ink)" strokeWidth="2"/>
    <svg x="14" y="13" width="192" height="192" viewBox="144 36 192 192" overflow="hidden">
      <rect x="144" y="36" width="192" height="192" fill="var(--land)"/>
      <Land plate="detail"/>
      <Arcs a={a} b={b} c={c} both={false} insert={insert}/>
      <Station pos={a} point={before}/>
      <Candidate pos={c} insert={insert}/>
      <text x="206" y="145">局部 ×10</text>
    </svg>
  </g>;
}

// Keep a single north-up frame for each route. On the regional map, the
// insertion would be eleven SVG units from the first stop at actual scale.
export function LinpingInset({mode,insert}:{mode:Mode;insert:boolean}){
  const {before,after}=trial.routes[mode];
  const {project,scale}=linpingProjection(mode);
  const a=project(before),b=project(after),c=project(trial.candidate);
  const both=mode==='both', length=both?1:20;
  const mid={x:(a.x+c.x)/2,y:(a.y+c.y)/2};
  return <svg className="detour-map" viewBox="0 0 480 264" role="img" aria-label={
    '第 '+fmt(before.seq)+' 站'+(insert?'经过临平待核点':'直接')+'到原第 '+fmt(after.seq)+' 站。北向上，按原序号标注。'+
    (both?'':'左侧放大临平附近两点。')}>
    <Land plate={mode}/>
    <Arcs key={mode+String(insert)} a={a} b={b} c={c} both={both} insert={insert}/>
    <Station pos={b} point={after} end/>
    {both?<><Station pos={a} point={before}/><Candidate pos={c} insert={insert}/></>:<>
      <circle className="inset-m" cx={a.x} cy={a.y} r="4"/>
      <circle className={insert?'inset-m':'inset-pending'} cx={c.x} cy={c.y} r="4"/>
      <circle cx={mid.x} cy={mid.y} r="17" className="inset-focus"/>
      <path d={'M208 180 L'+(mid.x-15)+' '+(mid.y-8)} className="inset-focus" strokeDasharray="5 4"/>
      <Detail insert={insert}/>
    </>}
    <g className="inset-key" transform="translate(453 29)">
      <text textAnchor="middle">N</text><path d="M0 5L7 24L0 20L-7 24Z"/>
    </g>
    <g className="inset-key" transform="translate(18 244)">
      <text y="-8">{length} km</text>
      <path d={'M0 -5 V0 H'+length*scale+' v-5'} fill="none" stroke="currentColor" strokeWidth="2"/>
    </g>
  </svg>;
}
