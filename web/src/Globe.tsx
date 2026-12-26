import {useLayoutEffect, useRef, useState, type PointerEvent} from 'react';
import { Crosshair, Minus, Plus, Route as PathIcon, RotateCcw, LocateFixed } from 'lucide-react';
import {type Stop,position,locationName,radians} from './data';
import {initPlanet,project,pick, type Planet,type View} from './planet';

import {baseRadius,nearbyTags,zoomAt,scaleBar,arcPoints,legFrame,placeLabel} from './viewport';

export type Orbit={focus:(index:number,zoom?:number)=>void; reset:()=>void};
type Props={seq:Stop[]; start:string; at:number; dark:boolean; orbit:React.RefObject<Orbit|null>; onSelect:(at:number)=>void; onDrag:()=>void;active:boolean; leg?:readonly string[]};
// Include the Hawaiian departure point and East Asia in a single hemisphere.
const defaultCam={lon:132,lat:25,zoom:1};
const clamp=(x:number,min:number,max:number)=>Math.max(min,Math.min(max,x));
const cities:[string,number,number][]=[
  ['东京',35.68,139.7],['新加坡',1.32,103.84],['悉尼',-33.88,151.21],['迪拜',25.2,55.26],
  ['北京',39.9,116.4],['伦敦',51.51,-.13],['开普敦',-33.91,18.43],['巴黎',48.86,2.3],
  ['洛杉矶',34.06,-118.22],['墨西哥城',19.43,-99.14],['纽约',40.72,-74],['圣保罗',-23.55,-46.6],
  ['檀香山',21.3,-157.85],['温哥华',49.28,-123.11],['雷克雅未克',64.13,-21.89],['奥克兰',-36.85,174.75],
  ['孟买',19.07,72.88],['开罗',30.04,31.23],['布宜诺斯艾利斯',-34.6,-58.39],
];
export function Globe({seq,start,at,dark,orbit,onSelect,onDrag,active,leg}:Props) {
  const canvas=useRef<HTMLCanvasElement>(null),host=useRef<HTMLDivElement>(null);
  const engine=useRef<Planet|null>(null), frame=useRef(0);
  const cam=useRef({...defaultCam}),goal=useRef({...defaultCam});
  const locations=useRef<HTMLDivElement>(null),focus=useRef<HTMLButtonElement>(null);
  const contacts=useRef(new Map<number,[number,number]>());
  const tap=useRef<[number,number]|null>(null);
  const ruler=useRef<HTMLSpanElement>(null);
  const [nearby,setNearby]=useState<{name:string;index:number}[]>([]);
  const lastLabels=useRef('');
  const [hint,setHint]=useState('');
  const [lines,setLines]=useState(true);
  const props=useRef({seq,at,dark,lines,active,onDrag,leg});props.current={seq,at,dark,lines,active,onDrag,leg};
  const arc=useRef<HTMLDivElement>(null);
  const points=useRef<number[][]>([]);
  const viewport=useRef<View>({...defaultCam,size:500,dim:dark,lines:true,step:-1});
  const update=useRef<()=>void>(()=>{});
  const hoverId=useRef(-1);
  const motion=useRef(matchMedia('(prefers-reduced-motion: reduce)').matches);
  const [labels,setLabels]=useState<{name:string;index:number}[]>([]);
  useLayoutEffect(()=>{
    const el=canvas.current!, wrap=host.current!, v=viewport.current;
    let disposed=false;
    function request(){
      if(!disposed && !frame.current) frame.current=requestAnimationFrame(draw);
    }
    function draw(){
      frame.current=0;
      const a=cam.current,b=goal.current;
      let dist=(b.lon-a.lon)%360;
      if(dist>180) dist-=360;
      if(dist< -180)dist+=360;
      const skip=motion.current || (Math.abs(dist)+Math.abs(b.lat-a.lat))*a.zoom<.035 && Math.abs(b.zoom-a.zoom)<.003;
      if(skip)cam.current={...b};
      else{
        a.lon+=dist*.18;
        a.lat+=(b.lat-a.lat)*.18;
        a.zoom=Math.exp(Math.log(a.zoom)+Math.log(b.zoom/a.zoom)*.2);
      }
      const {dark,seq,at,active,lines,leg}=props.current;
      const size=wrap.clientWidth;
      if(size<=0)return;
      Object.assign(v,cam.current,{size,dim:dark,lines,fast:!skip||contacts.current.size>0,step:active&&!leg?at:-1});
      wrap.style.setProperty('--inset',(50-50*baseRadius*v.zoom).toFixed(3)+'%');
      engine.current?.paint(v);
      if(arc.current&&leg&&points.current.length){
        const line=points.current.map(q=>project(v,q));
        const path=line.map(([x,y],i)=>(i?'L':'M')+x.toFixed(2)+' '+y.toFixed(2)).join(' ');
        arc.current.querySelectorAll('path').forEach(p=>p.setAttribute('d',path));
        arc.current.querySelectorAll('button').forEach((button,i)=>{
          const [x,y]=i?line[line.length-1]:line[0];
          button.style.transform='translate('+x+'px,'+y+'px) translate(-50%,-50%)';
          button.classList.toggle('above',y<size*.5);
        });
        arc.current.classList.toggle('ready',line.every(p=>p[2]>.49));
      }
      const node=focus.current;
      if(node && seq[at]){
        const [x,y,z]=project(v,seq[at].xyz);
        node.style.display=active&&!leg&&z>.005&&x>=4&&x<size-4&&y>=4&&y<size-4?'flex':'none';
        node.style.transform='translate('+x+'px,'+y+'px) translate(-50%,-50%)';
      }
      if(ruler.current){
        ruler.current.hidden=!!leg||v.zoom<=1.55;
        if(v.zoom>1.55){
          const bar=scaleBar(v.zoom,v.size);
          ruler.current.textContent=bar.text;
          ruler.current.style.setProperty('--ruler',bar.width+'px');
        }
      }
      if(skip && !contacts.current.size){
        const signature=v.zoom<=2.4?'':[v.lon,v.lat,v.zoom,v.size].join('/');
        if(lastLabels.current!==signature){
          lastLabels.current=signature;
          setNearby(signature?nearbyTags(v,size,seq):[]);
        }
      }
      const r=size/2;
      const occupied:[number,number,number,number][]=[[size-23,r-116,size,r+122]];
      if(active)occupied.push([r-25,r-25,r+25,r+25]);
      if(locations.current&&!leg){
        const children=[...locations.current.children] as HTMLButtonElement[];
        for(const btn of children){
          const s=seq[+btn.dataset.i!];
          if(!s)continue;
          const [x,y,z]=project(v,s.xyz);
          const local=btn.dataset.local==='true';
          if(btn.dataset.start){
            const show=!active&&v.zoom<1.35&&z>.15&&y>54&&y<size-32
              &&placeLabel(x,y,size,Math.min(148,size*.36),occupied,true)!==null;
            btn.style.display=show?'flex':'none';
            if(show){
              btn.classList.toggle('east',x<size/2);
              btn.style.transform='translate('+x+'px,'+y+'px) translate(-50%,-50%)';
            }
            continue;
          }
          const eligible=(local?v.zoom>2.4&&skip:(!active||v.zoom<1.3)&&v.zoom<=2.4)
            &&z>.40&&x>15&&x<size-15&&y>40&&y<size-52&&occupied.length<(size<550?4:5);
          const width=(local?124:Math.ceil((btn.textContent?.length||0)*13.5)+21)+Math.min(48,.039*size+11);
          const isRight=eligible?placeLabel(x,y,size,width,occupied):null;
          btn.style.display=isRight===null?'none':'flex';
          if(isRight===null)continue;
          btn.classList.toggle('left',!isRight);
          btn.style.transform='translate('+x+'px,'+y+'px) '+(isRight?'':'translateX(-100%)');
        }
      }
      if(!skip)request();
    }
    update.current=request;
    engine.current=initPlanet(el,props.current.seq,request);
    const observer=new ResizeObserver(request);observer.observe(wrap);
    function wheel(ev:WheelEvent) {
      ev.preventDefault();
      const rect=el.getBoundingClientRect();
      props.current.onDrag();
      zoom(Math.exp(-clamp(ev.deltaY,-110,110)*(ev.ctrlKey?.015:.0045)),{x:ev.clientX-rect.left,y:ev.clientY-rect.top});
    }
    el.addEventListener('wheel',wheel,{passive:false});
    request();
    return ()=>{
      disposed=true;cancelAnimationFrame(frame.current);frame.current=0;
      observer.disconnect();el.removeEventListener('wheel',wheel);
      engine.current?.destroy();
    };
  },[]);
  const previous=useRef(seq);
  useLayoutEffect(()=>{
    if(previous.current!==seq){
      engine.current?.setRoute(seq);
      goal.current={...defaultCam};previous.current=seq;
      setHint('');setNearby([]);lastLabels.current='';
    }
    // Only add a city tag when a restaurant in the current selection lies within ~25 km.
    const tags:{name:string;index:number}[]=[];
    for(const [name,lat,lon] of cities){
      const [x,y,z]=position(lat,lon);
      let best=(25/6371)**2,index=-1;
      for(let i=0;i<seq.length;i++){
        const q=seq[i].xyz;
        const dist=(q[0]-x)**2+(q[1]-y)**2+(q[2]-z)**2;
        if(dist<best){best=dist;index=i}
      }
      if(index!==-1)tags.push({name,index});
    }
    setLabels(tags);
    update.current();
  },[seq]);
  function center(i:number,value?:number){
    const s=props.current.seq[i];
    if(!s)return;
    goal.current={lat:s.lat,lon:s.lon,zoom:value===-1?Math.max(2.4,goal.current.zoom):value??Math.max(goal.current.zoom,1.07)};
    update.current();
  }
  function reset(){
    goal.current={...defaultCam};update.current();
  }
  orbit.current={focus:center,reset};
  useLayoutEffect(()=>{
    if(leg){
      points.current=arcPoints(seq[at-1],seq[at]);
      goal.current=legFrame(seq[at-1],seq[at]);
      setHint('');hoverId.current=-1;
    }
    update.current();
  },[seq,leg,at]);
  useLayoutEffect(()=>{update.current()},[dark,lines,active,at,labels,nearby]);
  function zoom(factor:number,anchor?:{x:number;y:number},target=anchor){
    const g=goal.current;
    goal.current=zoomAt(g,g.zoom*factor,viewport.current.size,anchor,target);
    setHint('');hoverId.current=-1;
    update.current();
  }
  function down(ev:PointerEvent<HTMLCanvasElement>){
    if(ev.button!==0)return;
    ev.currentTarget.setPointerCapture(ev.pointerId);
    goal.current={...cam.current};
    contacts.current.set(ev.pointerId,[ev.clientX,ev.clientY]);
    if(contacts.current.size>1)onDrag();
    tap.current=contacts.current.size===1?[ev.clientX,ev.clientY]:null;
  }
  function move(ev:PointerEvent<HTMLCanvasElement>){
    const pointers=contacts.current,old=pointers.get(ev.pointerId);
    if(!old) {
      if(ev.pointerType==='mouse' && !frame.current){
        const rect=ev.currentTarget.getBoundingClientRect();
        const i=pick(viewport.current,seq,ev.clientX-rect.x,ev.clientY-rect.y,8);
        if(i!==hoverId.current){
          hoverId.current=i;
          setHint(i<0?'':locationName(seq[i])+'  ·  #'+(i+1).toLocaleString('en-US'));
        }
      }
      return;
    }
    const x=ev.clientX,y=ev.clientY;
    if(tap.current && Math.hypot(x-tap.current[0],y-tap.current[1])>4){
      tap.current=null;setHint('');onDrag();
    }
    if(pointers.size===2){
      const other=[...pointers.entries()].find(([id])=>id!==ev.pointerId)![1];
      const d=Math.hypot(other[0]-old[0],other[1]-old[1]);
      if(d>4){
        const rect=ev.currentTarget.getBoundingClientRect();
        const mid=(a:number,b:number)=>({x:(other[0]+a)/2-rect.x,y:(other[1]+b)/2-rect.y});
        zoom(Math.hypot(other[0]-x,other[1]-y)/d,mid(old[0],old[1]),mid(x,y));
        cam.current={...goal.current};
      }
    }else if(!tap.current){
      const a=goal.current;
      const rate=141/(viewport.current.size*a.zoom);
      a.lon-=(x-old[0])*rate/Math.max(.17,Math.cos(a.lat*radians));
      a.lat=clamp(a.lat+(y-old[1])*rate,-89,89);
      cam.current={...a}; update.current();
    }
    pointers.set(ev.pointerId,[x,y]);
  }
  function up(ev:PointerEvent<HTMLCanvasElement>){
    if(!contacts.current.delete(ev.pointerId))return;
    if(tap.current&&ev.type==='pointerup'){
      const r=ev.currentTarget.getBoundingClientRect();
      const i=pick(viewport.current,seq,ev.clientX-r.left,ev.clientY-r.top);
      if(i>=0)onSelect(i);
    }
    tap.current=null;update.current();
  }
  return <section className="world" aria-label="门店分布与访问顺序">
    <div className="sphere" ref={host}>
      <canvas ref={canvas} className={hint?'hits':''} aria-label="三维地球，拖动旋转，滚轮或双指缩放，点击门店查看详情"
        onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onPointerLeave={()=>{setHint('');hoverId.current=-1}} />
      <div className="cities" ref={locations} hidden={!!leg}>
        <button className="departure" data-start="true" data-i="0" data-place={seq[0].brand}
          onClick={()=>onSelect(0)} aria-label={'查看起点，'+start}>
          <i/><span>起点 · {start}</span>
        </button>
        {labels.map(({name,index})=><button key={name} data-i={index} onClick={()=>onSelect(index)}
          aria-label={'前往'+name+'附近门店'} className="city-tag"><i/><b/><span>{name}</span></button>)}
        {nearby.map(({name,index})=><button key={'area'+index} data-local="true" data-i={index} onClick={()=>onSelect(index)}
          aria-label={'查看'+name+'附近门店'} className="city-tag"><i/><b/><span>{name}</span></button>)}
      </div>
      {leg&&<div className="leg-arc" data-arrival={seq[at].brand} ref={arc} key={seq[at].id}>
        <svg aria-hidden="true" style={{visibility:lines?'visible':'hidden'}}><path/><path pathLength="1"/><path pathLength="1"/></svg>
        {leg.map((name,i)=><button key={name} onClick={()=>onSelect(at-1+i)} aria-label={name+'，第 '+(at+i)+' 站'}>
          <span><em>#{(at+i).toLocaleString('en-US')}</em>{name}</span>
        </button>)}
      </div>}
      <span className="ruler" ref={ruler} hidden title="视图中心比例尺"/>
      <button className="current-marker" ref={focus} aria-label="查看当前站" onClick={()=>onSelect(at)}><i/></button>
    </div>
    <div className="map-tools">
      <button aria-label="放大" title="放大" onClick={()=>{onDrag();zoom(2.2)}}><Plus/></button>
      <button aria-label="缩小" title="缩小" onClick={()=>{onDrag();zoom(1/2.2)}}><Minus/></button>
      <button aria-label="定位当前站" title="定位当前站" onClick={()=>onSelect(at)}><LocateFixed/></button>
      <button aria-label={lines?'隐藏路线':'显示路线'} title={lines?'只看门店':'显示路线'} aria-pressed={lines}
        className={lines?'lit':''} onClick={()=>setLines(!lines)}><PathIcon/></button>
      <button aria-label="重置视角" title="重置视角" onClick={()=>{reset();onDrag()}}><RotateCcw/></button>
    </div>
    <div className="map-caption">{hint||<><Crosshair size={14}/> 拖动旋转 · {matchMedia('(pointer: coarse), (max-width: 600px)').matches?'双指':'滚轮'}缩放 · 点选门店</>}</div>
  </section>;
}
