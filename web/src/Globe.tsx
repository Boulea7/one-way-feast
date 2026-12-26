import {HintButton} from './HintButton';
import {useLayoutEffect, useRef, useState, type PointerEvent} from 'react';
import { Crosshair, Minus, Plus, Route as PathIcon, RotateCcw, LocateFixed } from 'lucide-react';
import {type Stop,position,locationName,radians} from './data';
import {initPlanet,project,pick, type Planet,type View} from './planet';

import {advanceCamera,baseRadius,nearbyTags,zoomAt,scaleBar,arcPoints,legFrame,legLabelLayout,placeLabel} from './viewport';

export type Orbit={focus:(index:number,zoom?:number)=>void; reset:()=>void};
type Props={seq:Stop[]; start:string; at:number; dark:boolean; orbit:React.RefObject<Orbit|null>; onSelect:(at:number)=>void; onLocate:()=>void; onDrag:()=>void;active:boolean; leg?:readonly string[]};
// Include the Hawaiian departure point and East Asia in a single hemisphere.
const home={lon:130,lat:18,zoom:1};
const clamp=(x:number,min:number,max:number)=>Math.max(min,Math.min(max,x));
const cities:[string,number,number][]=[
  ['东京',35.68,139.7],['新加坡',1.32,103.84],['悉尼',-33.88,151.21],['迪拜',25.2,55.26],
  ['北京',39.9,116.4],['伦敦',51.51,-.13],['开普敦',-33.91,18.43],['巴黎',48.86,2.3],
  ['洛杉矶',34.06,-118.22],['墨西哥城',19.43,-99.14],['纽约',40.72,-74],['圣保罗',-23.55,-46.6],
  ['檀香山',21.3,-157.85],['温哥华',49.28,-123.11],['雷克雅未克',64.13,-21.89],['奥克兰',-36.85,174.75],
  ['孟买',19.07,72.88],['开罗',30.04,31.23],['布宜诺斯艾利斯',-34.6,-58.39],
];
export function Globe({seq,start,at,dark:dim,orbit,onSelect,onLocate,onDrag,active,leg}:Props) {
  const canvas=useRef<HTMLCanvasElement>(null),host=useRef<HTMLDivElement>(null);
  const [renderer,setRenderer]=useState<'webgl2'|'2d'>(()=>
    new URLSearchParams(location.search).get('render')==='2d'?'2d':'webgl2');
  const engine=useRef<Planet|null>(null), frame=useRef(0);
  const cam=useRef({...home}),goal=useRef({...home});
  const locations=useRef<HTMLDivElement>(null),focus=useRef<HTMLButtonElement>(null);
  const contacts=useRef(new Map<number,[number,number]>());
  const tap=useRef<{x:number;y:number;button:boolean}|null>(null);
  const dragged=useRef(false);
  const ruler=useRef<HTMLSpanElement>(null);
  const [nearby,setNearby]=useState<{name:string;index:number}[]>([]);
  const lastLabels=useRef('');
  const [hint,setHint]=useState('');
  const [lines,setLines]=useState(true);
  const props=useRef({seq,at,dim,lines,active,onDrag,leg});props.current={seq,at,dim,lines,active,onDrag,leg};
  const arc=useRef<HTMLDivElement>(null);
  const points=useRef<number[][]>([]);
  const viewport=useRef<View>({...home,size:500,dim,lines:true,step:-1});
  const update=useRef<()=>void>(()=>{});
  const hoverId=useRef(-1);
  const hover=useRef({frame:0,x:0,y:0});
  const [labels,setLabels]=useState<{name:string;index:number}[]>([]);
  function clearHover(){
    if(hover.current.frame)cancelAnimationFrame(hover.current.frame);
    hover.current.frame=0;
    if(hoverId.current!==-1){hoverId.current=-1;setHint('')}
  }
  useLayoutEffect(()=>{
    const el=canvas.current!, wrap=host.current!, v=viewport.current;
    const motion=matchMedia('(prefers-reduced-motion: reduce)');
    let disposed=false,last=0,adaptive=false;
    function request(){
      if(!disposed && !frame.current){
        if(!last)last=performance.now();
        frame.current=requestAnimationFrame(draw);
      }
    }
    function draw(now:number){
      frame.current=0;
      const dt=Math.max(0,now-last);
      const {camera,settled:skip}=advanceCamera(cam.current,goal.current,dt,motion.matches);
      cam.current=camera;
      const fast=!skip||contacts.current.size>0;
      // Hold a lower render resolution through a slow drag, then restore detail.
      adaptive=fast&&(adaptive||dt>42);
      last=fast?now:0;
      const {dim,seq,at,active,lines,leg}=props.current;
      const size=wrap.clientWidth;
      if(size<=0)return;
      Object.assign(v,cam.current,{size,dim,lines,highlightLeg:leg?at:undefined,fast,adaptive,step:active&&!leg?at:-1});
      const inset=Math.max(-22,50-100*baseRadius*v.zoom);
      wrap.style.setProperty('--inset',inset.toFixed(3)+'%');
      wrap.classList.toggle('close-view',!leg&&v.zoom>1.065);
      engine.current?.paint(v);
      if(arc.current&&leg&&points.current.length){
        const line=points.current.map(q=>project(v,q));
        const path=line.map(([x,y],i)=>(i?'L':'M')+x.toFixed(2)+' '+y.toFixed(2)).join(' ');
        arc.current.querySelectorAll('path').forEach(p=>p.setAttribute('d',path));
        arc.current.querySelectorAll('button').forEach((button,i)=>{
          const [x,y]=i?line[line.length-1]:line[0];
          button.style.transform='translate('+x+'px,'+y+'px) translate(-50%,-50%)';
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
      const occupied:[number,number,number,number][]=[[size-(size<310?12:23),r-116,size,r+122]];
      if(active)occupied.push([r-25,r-25,r+25,r+25]);
      if(locations.current&&!leg){
        const children=[...locations.current.children] as HTMLButtonElement[];
        let flag:{x:number;y:number;below:boolean}|undefined;
        for(const btn of children){
          const s=seq[+btn.dataset.i!];
          if(!s)continue;
          const [x,y,z]=project(v,s.xyz);
          const local=btn.dataset.local==='true';
          if(btn.dataset.start){
            const flagWidth=Math.min(160,size*.36,clamp(size*.019,11,15)*((btn.textContent?.length??0)+.5));
            const below=size<310&&y<r;
            const show=!active&&v.zoom<1.35&&z>.15&&y>32&&y<size-32
              &&placeLabel(x,y,size,flagWidth,occupied,true,below)!==null;
            btn.style.display=show?'flex':'none';
            if(show){
              // Let a nearby leader pass underneath the flag, clear of its stem.
              flag={x,y,below};
              occupied[occupied.length-1][below?1:3]=below?y+15:y-15;
              occupied.push([x-7,y-(below?8:15),x+7,y+(below?15:8)]);
              btn.classList.toggle('below',below);
              btn.classList.toggle('east',x<size/2);
              btn.style.transform='translate('+x+'px,'+y+'px) translate(-50%,-50%)';
            }
            continue;
          }
          const eligible=(local?v.zoom>2.4&&skip:(!active||v.zoom<1.3)&&v.zoom<=2.4)
            &&z>.40&&x>15&&x<size-15&&y>40&&y<size-52&&occupied.length<(size<310?3:size<550?4:5)+Number(!!flag);
          const width=(local?124:Math.ceil((btn.textContent?.length||0)*13.5)+21)+Math.min(48,.039*size+11);
          const underFlag=flag&&!flag.below&&size<550&&x>size*.55&&x+width<flag.x-16&&Math.abs(y-flag.y)<12;
          const isRight=eligible?placeLabel(x,y+(underFlag?18:0),size,width,occupied):null;
          btn.style.display=isRight===null?'none':'flex';
          if(isRight===null)continue;
          btn.classList.toggle('left',!isRight);
          btn.classList.toggle('lower',!!underFlag);
          btn.style.transform='translate('+x+'px,'+y+'px) '+(isRight?'':'translateX(-100%)');
        }
      }
      if(!skip)request();
    }
    // Remount only the canvas. The camera, pointer capture on the sphere,
    // current route and any in-flight navigation stay with this component.
    const fallback=()=>setRenderer('2d');
    const planet=initPlanet(el,props.current.seq,request,renderer);
    if(!planet){fallback();return}
    engine.current=planet;
    update.current=request;
    if(renderer==='webgl2')el.addEventListener('webglcontextlost',fallback);
    const observer=new ResizeObserver(request);observer.observe(wrap);
    function wheel(ev:WheelEvent) {
      ev.preventDefault();
      const rect=wrap.getBoundingClientRect();
      props.current.onDrag();
      zoom(Math.exp(-clamp(ev.deltaY,-110,110)*(ev.ctrlKey?.015:.0045)),{x:ev.clientX-rect.left,y:ev.clientY-rect.top});
    }
    wrap.addEventListener('wheel',wheel,{passive:false});
    request();
    return ()=>{
      disposed=true;cancelAnimationFrame(frame.current);frame.current=0;
      cancelAnimationFrame(hover.current.frame);hover.current.frame=0;
      observer.disconnect();wrap.removeEventListener('wheel',wheel);
      el.removeEventListener('webglcontextlost',fallback);
      planet.destroy();engine.current=null;
    };
  },[renderer]);
  const previous=useRef(seq);
  useLayoutEffect(()=>{
    if(previous.current!==seq){
      engine.current?.setRoute(seq);
      goal.current={...home};previous.current=seq;
      clearHover();setNearby([]);lastLabels.current='';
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
    clearHover();
    goal.current={lat:s.lat,lon:s.lon,zoom:value===-1?Math.max(2.4,goal.current.zoom):value??Math.max(goal.current.zoom,1.07)};
    update.current();
  }
  function reset(){
    clearHover();goal.current={...home};update.current();
  }
  orbit.current={focus:center,reset};
  useLayoutEffect(()=>{
    let observer:ResizeObserver|undefined;
    if(leg){
      points.current=arcPoints(seq[at-1],seq[at]);
      const destination=legFrame(seq[at-1],seq[at]);
      goal.current=destination;
      clearHover();
      // Measure only on resize or font changes. Anchor offsets to the final
      // camera so the labels do not switch sides during the flight.
      const wrap=host.current!, tags=[...arc.current!.querySelectorAll('span')];
      observer=new ResizeObserver(()=>{
        const size=wrap.clientWidth;
        const view={...viewport.current,...destination,size};
        const ends=tags.map((tag,i)=>{
          const [x,y]=project(view,seq[at-1+i].xyz);
          return {x,y,width:tag.offsetWidth,height:tag.offsetHeight};
        });
        legLabelLayout(size,ends,baseRadius*size*destination.zoom).forEach(({left,top},i)=>{
          tags[i].style.transform='translate('+(left-ends[i].x)+'px,'+(top-ends[i].y)+'px)';
        });
      });
      observer.observe(wrap);
      for(const tag of tags)observer.observe(tag);
    }
    update.current();
    return ()=>observer?.disconnect();
  },[seq,leg,at]);
  useLayoutEffect(()=>{update.current()},[dim,lines,active,at,labels,nearby]);
  function zoom(factor:number,anchor?:{x:number;y:number},target=anchor){
    const g=goal.current;
    goal.current=zoomAt(g,g.zoom*factor,viewport.current.size,anchor,target);
    clearHover();
    update.current();
  }
  function beginDrag(wrap:HTMLDivElement){
    tap.current=null;dragged.current=true;
    // Capture before onDrag removes a leg button or hides the selected pin.
    for(const id of contacts.current.keys())wrap.setPointerCapture(id);
    goal.current={...cam.current};
    onDrag();
  }
  function down(ev:PointerEvent<HTMLDivElement>){
    if(ev.button!==0)return;
    clearHover();
    const button=(ev.target as Element).closest('button');
    contacts.current.set(ev.pointerId,[ev.clientX,ev.clientY]);
    if(contacts.current.size>1){beginDrag(ev.currentTarget);return}
    // Preserve native activation for buttons, including keyboard and AT clicks.
    (button??ev.currentTarget).setPointerCapture(ev.pointerId);
    dragged.current=false;
    tap.current={x:ev.clientX,y:ev.clientY,button:!!button};
  }
  function move(ev:PointerEvent<HTMLDivElement>){
    const pointers=contacts.current,old=pointers.get(ev.pointerId);
    if(!old) {
      if(ev.pointerType!=='mouse'||pointers.size||frame.current)return;
      if(ev.target!==canvas.current){clearHover();return}
      // A high-polling mouse can deliver several moves per displayed frame.
      const cursor=hover.current;
      cursor.x=ev.clientX;cursor.y=ev.clientY;
      if(!cursor.frame)cursor.frame=requestAnimationFrame(()=>{
        cursor.frame=0;
        if(frame.current||!host.current)return;
        const rect=host.current.getBoundingClientRect();
        const i=pick(viewport.current,seq,cursor.x-rect.x,cursor.y-rect.y,8);
        if(i!==hoverId.current){
          hoverId.current=i;
          setHint(i<0?'':locationName(seq[i])+'  ·  #'+(i+1).toLocaleString('en-US'));
        }
      });
      return;
    }
    const x=ev.clientX,y=ev.clientY;
    if(tap.current){
      if(Math.hypot(x-tap.current.x,y-tap.current.y)<=4)return;
      beginDrag(ev.currentTarget);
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
    }else if(pointers.size===1){
      const a=goal.current;
      const rate=141/(viewport.current.size*a.zoom);
      a.lon-=(x-old[0])*rate/Math.max(.17,Math.cos(a.lat*radians));
      a.lat=clamp(a.lat+(y-old[1])*rate,-89,89);
      cam.current={...a}; update.current();
    }
    pointers.set(ev.pointerId,[x,y]);
  }
  function up(ev:PointerEvent<HTMLDivElement>){
    if(!contacts.current.delete(ev.pointerId))return;
    if(tap.current&&!tap.current.button&&ev.type==='pointerup'){
      const r=ev.currentTarget.getBoundingClientRect();
      const i=pick(viewport.current,seq,ev.clientX-r.left,ev.clientY-r.top);
      if(i>=0)onSelect(i);
    }
    tap.current=null;update.current();
  }
  return <section className="world" aria-label="门店分布与访问顺序">
    <div className="sphere" data-earth={dim?'night':'day'} ref={host}
      onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}
      onPointerLeave={clearHover}
      onClickCapture={ev=>{if(dragged.current&&ev.detail>0){ev.preventDefault();ev.stopPropagation()}}}>
      <canvas key={renderer} ref={canvas} data-renderer={renderer} className={hint?'hits':''}
        aria-label={(renderer==='2d'?'地球，2D 渲染':'三维地球')+'，拖动旋转，滚轮或双指缩放，点击门店查看详情'}/>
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
        {leg.map((name,i)=><button key={name} data-place={seq[at-1+i].brand} onClick={()=>onSelect(at-1+i)} aria-label={name+'，第 '+(at+i)+' 站'}>
          <span><em>#{(at+i).toLocaleString('en-US')}</em>{name}</span>
        </button>)}
      </div>}
      <span className="ruler" ref={ruler} hidden title="视图中心比例尺"/>
      <button className="current-marker" ref={focus} data-place={seq[at]?.brand} aria-label="查看当前站" onClick={()=>onSelect(at)}><i/></button>
    </div>
    <div className="map-tools" role="group" aria-label="地图操作">
      <HintButton side="left" aria-label="放大" hint="放大" onClick={()=>{onDrag();zoom(2.2)}}><Plus/></HintButton>
      <HintButton side="left" aria-label="缩小" hint="缩小" onClick={()=>{onDrag();zoom(1/2.2)}}><Minus/></HintButton>
      <HintButton side="left" aria-label="定位当前站" hint="定位当前站" onClick={onLocate}><LocateFixed/></HintButton>
      <HintButton side="left" aria-label={lines?'隐藏路线':'显示路线'} hint={lines?'只看门店':'显示路线'} aria-pressed={lines}
        className={lines?'lit':''} onClick={()=>setLines(!lines)}><PathIcon/></HintButton>
      <HintButton side="left" aria-label="重置视角" hint="重置视角" onClick={()=>{reset();onDrag()}}><RotateCcw/></HintButton>
    </div>
    <div className="map-caption">{hint||<>
      {renderer==='2d'?<span role="status" aria-label="2D 渲染">2D</span>:<Crosshair size={14}/>}
      <span>拖动旋转 · <span className="pinch">双指</span><span className="wheel">滚轮</span>缩放 · 点选门店</span>
    </>}</div>
  </section>;
}
