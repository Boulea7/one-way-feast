import {type ReactNode,useEffect,useId,useRef,useState} from 'react';
import {Box,Map as MapIcon,ArrowUpRight} from 'lucide-react';
import {fmt,type Route} from './data';
import {models,projectVenue,type Model} from './venue';
import './venue.css';

type Overlay={
  pins:(project:ReturnType<typeof projectVenue>['plot'])=>ReactNode;
  keys:ReactNode;
  caption:string;
};
type Props={model:Model;brand:Route;compact?:boolean;overlay?:Overlay};

// Interpolate the camera, not the two silhouettes. Reduced-motion users
// get the final orientation in a single frame.
function useTilt(flat:boolean){
  const [value,show]=useState(flat?0:1);
  const current=useRef(value);
  useEffect(()=>{
    const goal=flat?0:1;
    if(goal===current.current)return;
    if(window.matchMedia('(prefers-reduced-motion: reduce)').matches){
      current.current=goal;
      show(goal);
      return;
    }
    let frame=0;
    const from=current.current, then=performance.now();
    function draw(now:number){
      const t=Math.min(1,Math.max(0,(now-then)/420));
      current.current=from+(goal-from)*t*t*(3-2*t);
      show(current.current);
      if(t<1)frame=requestAnimationFrame(draw);
    }
    frame=requestAnimationFrame(draw);
    return ()=>cancelAnimationFrame(frame);
  },[flat]);
  return value;
}

function VenueDrawing({model,brand,tilt,compact,overlay}:Props&{tilt:number}){
  const key=useId();
  const {pin,plot,top,walls,thick,orient,bar,grid,pitch,rot}=projectVenue(model,tilt);
  const golden=brand!=='kfc',mixed=brand==='both';
  const primary=golden?'#ffbc0d':'#e4002b', other=mixed?'#e4002b':primary;
  const colour=golden?'#8e5503':'#b91422';
  const isFlat=tilt===0;
  const pattern='url(#'+key+'-grid)',paper='url(#'+key+'-paper)';
  const svgTitle=isFlat?'场地轮廓俯视图，正北朝上':'场地轮廓立体图，北偏向左上';
  return <svg role="img" aria-label={svgTitle} viewBox="0 0 320 202" className="venue-drawing">
    <defs>
      <pattern id={key+'-grid'} width={grid/2} height={grid/2} patternUnits="userSpaceOnUse"
        patternTransform={'translate('+pin.join(' ')+') scale(1 '+pitch+') rotate('+rot+')'}>
        <path d={'M'+grid/2+' 0H0V'+grid/2} fill="none" stroke="currentColor" strokeWidth="1" opacity=".16"/>
        <circle cx="0" cy="0" r="1.8" fill="currentColor" opacity=".31"/>
      </pattern>
      <linearGradient id={key+'-paper'} x1="0" x2="1" y1="0" y2="1">
        <stop stopColor="#fff"/><stop offset="1" stopColor={golden?'#fff0bb':'#ffe8e3'}/>
      </linearGradient>
      <filter id={key+'-shadow'} x="-50%" y="-50%" width="200%" height="230%">
        <feGaussianBlur stdDeviation="5"/>
      </filter>
    </defs>
    <rect width="320" height="202" fill={pattern}/>
    <path d={top} transform={'translate(0 '+(thick+5)+')'} fill="#231709" opacity=".29" filter={'url(#'+key+'-shadow)'}/>
    {tilt>0&&<>
      <path d={top} transform={'translate(0 '+thick+')'} fill={other}/>
      {walls.map((wall,j)=><g key={j} strokeLinejoin="round" strokeWidth=".65">
        <path d={wall.side(thick)} fill={other} stroke={other}/>
        {mixed&&<path d={wall.side(thick*.5)} fill={primary} stroke={primary}/>}
        <path d={wall.side(thick)} fill="#321807" opacity={.055+.49*(1-wall.light)}/>
      </g>)}
    </>}
    <path d={top} fill={paper} stroke={colour} strokeWidth={isFlat?2:1.4} strokeLinejoin="round"/>
    <path d={top} fill={pattern} opacity=".67"/>
    {overlay?overlay.pins(plot):<g transform={'translate('+pin.join(' ')+')'}>
      <ellipse rx="20" ry={20*pitch} stroke={colour} strokeWidth="1.4" fill="none" opacity=".46" strokeDasharray="2.5 3"/>
      <ellipse rx="9" ry={9*pitch} stroke="#29221a" strokeWidth="1.6" fill={primary}/>
      <ellipse rx="3.5" ry={3.5*pitch} fill="#231a0d"/>
      {tilt>0&&<g transform={'scale(1 '+tilt+')'}>
        <path d="M0 0V-21" stroke="#231b12" strokeWidth="3"/>
        <circle cy="-25" r="10.8" stroke="#231b12" strokeWidth="2.3" fill={primary}/>
        {mixed&&<path d="M0-34.8a9.8 9.8 0 0 1 0 19.6z" fill={other}/>}
        <circle cx="-3" cy="-29" r="2.8" fill="#fff"/>
      </g>}
    </g>}
    {!compact&&<g fill="currentColor" fontWeight="750" fontSize="13">
      <text x="19" y="19" textAnchor="middle">N</text>
      <path d="M19 23l7 23-7-5-7 5z" transform={'rotate('+orient+' 19 35)'}/>
      {isFlat&&<>
        <path d={'M16 185v6h'+grid+'v-6'} stroke="currentColor" strokeWidth="1.8" fill="none"/>
        <text x={23+grid} y="194">{bar} m</text>
      </>}
    </g>}
  </svg>;
}

export function VenueModel({model,brand,compact=false,overlay}:Props){
  const [flat,flip]=useState(false);
  const tilt=useTilt(flat);
  const two=model.ids.length===2;
  const measure=fmt(model.east)+' × '+fmt(model.north)+' 米';
  const warn=model.gap>0?'坐标在轮廓外约 '+fmt(model.gap,1)+' 米':two?'两家店共用参考点':'标记为路线参考点';
  const map='https://www.openstreetmap.org/'+model.ref;
  return <figure className={'venue-model'+(compact?' venue-mini':'')} data-view={flat?'plan':'model'}>
    {overlay?<div className="venue-layer">
      <VenueDrawing model={model} brand={brand} tilt={tilt} overlay={overlay}/>
      {overlay.keys}
    </div>:<VenueDrawing model={model} brand={brand} compact={compact} tilt={tilt}/>}
    <figcaption>
      <div>
        <span>{flat?'正北向上 · 东西 × 南北':'场地示意 · 高度不按比例'}</span>
        <strong><span className="venue-axes">东西与南北跨度约 </span>{measure}</strong>
        <span className={model.gap?'venue-gap':''}>{overlay?.caption||warn}</span>
      </div>
      <button type="button" onClick={()=>flip(!flat)} aria-label={flat?'切换到场地立体图':'切换到场地俯视图'}>
        {flat?<Box aria-hidden/>:<MapIcon aria-hidden/>}{flat?'立体':'俯视'}
      </button>
      <a href={map} target="_blank" rel="noreferrer" aria-label="在 OpenStreetMap 查看场地轮廓">
        © OpenStreetMap<ArrowUpRight aria-hidden/>
      </a>
    </figcaption>
  </figure>;
}

export function PairModel({id,mixed}:{id:string;mixed:boolean}){
  const model=models.get(id);
  return model?<VenueModel compact model={model} brand={mixed?'both':'mcd'}/>:null;
}
