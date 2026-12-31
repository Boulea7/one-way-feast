import {useLayoutEffect,useRef} from 'react';
import {ArrowDown,Play} from 'lucide-react';
import {type Movie,type MovieMark,time} from './Film';
import {cuts,flights,fps,type FlightMark} from './flight';
import {type Route} from './data';
import './library.css';

type Props={
  memory:{top:number;selection:string};
  marks:Record<Movie,MovieMark>;
  tours:Record<Route,FlightMark>;
  island:()=>void;
  islandTime:number;
  zero:()=>void;
  zeroTime:number;
  mexico:()=>void;
  mexicoTime:number;
  satara:()=>void;
  sataraTime:number;
  play:(mode:Movie)=>void;
  tour:(cut:Route)=>void;
};

const films:[Movie,string,string,number][]=[
  ['film','吃遍全球，要走多远？','原版',84],
  ['ice','只差三十九米','冰岛篇',104],
  ['rail','两处换线','换线篇',88],
  ['brazil','一座商场，两个答案','巴西篇',44],
  ['vertical','三条路线，一把尺','竖屏预告',36]
];

function Reel({name,title,label,seconds,position,select}:{
    name:string; title:string;label:string; seconds:number; position:number;select:()=>void;
  }){
  const hover=useRef<HTMLVideoElement>(null);
  const preview=name==='ice'?'aurora':name==='satara'||name==='mx'||name==='zero'?name+'-loop':null;
  function playPreview(){
    const v=hover.current;
    if(!v||!preview||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
    if(!v.hasAttribute('src'))v.src='./screen/'+preview+'.mp4';
    void v.play().catch(()=>{});
  }
  const started=position>=1&&position<seconds-.125;
  return <button className="reel" data-film={name} onClick={select}
    onPointerEnter={e=>{if(e.pointerType==='mouse')playPreview()}}
    onPointerLeave={()=>hover.current?.pause()}
    onFocus={e=>{if(e.currentTarget.matches(':focus-visible'))playPreview()}}
    onBlur={()=>hover.current?.pause()}
    aria-label={title+(/[？。！？]$/.test(title)?' ':'，')+label+'，'+(started?'从 '+time(position)+' 继续播放':'播放')}>
    <span className="reel-crop">
      {preview?<video ref={hover} muted playsInline aria-hidden tabIndex={-1} preload="none" poster={'./screen/'+name+'.webp'}/>:
        <img alt="" width={800} height={450} src={'./screen/'+name+'.webp'}/>}
      <span className="reel-play"><Play fill="currentColor" aria-hidden/></span>
      <em>{time(seconds)}</em>
      {started&&<span className="reel-line" style={{width:(position/seconds*100)+'%'}}/>}
    </span>
    <strong>{name==='film'?<>吃遍全球<span className="full-question">，要走多远？</span></>:title}</strong>
    <small>{label}{started&&<span className="reel-return">从 {time(position)} 继续</span>}</small>
  </button>
}

export function VideoLibrary({marks,tours,play,tour,memory,island,islandTime,zero,zeroTime,mexico,mexicoTime,satara,sataraTime}:Props){
  const t=marks.moon.t;
  const preview=useRef<HTMLVideoElement>(null);
  const chapter=useRef<HTMLDivElement>(null);
  useLayoutEffect(()=>{
    const list=chapter.current?.closest<HTMLElement>('.inside');
    if(!list||!memory.selection)return;
    const tile=list.querySelector<HTMLButtonElement>('[data-film="'+memory.selection+'"]');
    list.scrollTop=memory.top;
    if(tile){
      tile.focus({preventScroll:true});
      const p=tile.getBoundingClientRect(),v=list.getBoundingClientRect();
      if(p.top<v.top||p.bottom>v.bottom)tile.scrollIntoView({block:'nearest',behavior:'instant'});
    }
  },[memory]);
  function remember(selection:string){
    memory.top=chapter.current?.closest('.inside')?.scrollTop??0;
    memory.selection=selection;
  }
  function flightsSection(){
    const title=chapter.current!;
    title.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});
    title.focus({preventScroll:true});
  }
  function depart(){
    const v=preview.current;
    if(!v||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
    if(!v.hasAttribute('src'))v.src='./screen/moon-loop.mp4';
    void v.play().catch(()=>{ /* A still cover is also available. */ });
  }
  return <>
    <button className="screen-lead" data-film="moon" aria-label={t>=1?'从零米到月亮，从 '+time(t)+' 继续播放':'从零米到月亮，播放 180 秒正片'} onClick={()=>{remember('moon');play('moon')}}
      onPointerEnter={e=>{if(e.pointerType==='mouse')depart()}}
      onPointerLeave={()=>preview.current?.pause()}
      onFocus={e=>{if(e.currentTarget.matches(':focus-visible'))depart()}}
      onBlur={()=>preview.current?.pause()}>
      <video ref={preview} muted playsInline aria-hidden tabIndex={-1} preload="none" poster="./screen/moon.webp"/>
      <span className="lead-copy">
        <span className="screen-flag"><i/> 正片 · 复核版　/　03:00</span>
        <strong>从零米<em>到月亮</em></strong>
        <span className="lead-locale">66,415 站 · 三条路线</span>
        <span className="screen-pitch">把肯德基和麦当劳串成一趟，<br/>省下的路够到月亮吗？</span>
        <span className="screen-start"><Play fill="currentColor"/>{t>=1?'继续看 · '+time(t):'播放正片'}</span>
      </span>
    </button>
    <div className="film-shelf">
      <div className="shelf-name"><h3>短片</h3><small>STORIES</small>
        <button className="quick-flights" onClick={flightsSection}>三条全球路线<ArrowDown/></button>
      </div>
      <div className="reel-row shorts">
        <Reel name="zero" title="零米，要走多久？" label="秦皇岛 · 曼谷" seconds={32}
          position={zeroTime} select={()=>{remember('zero');zero()}}/>
        <Reel name="mx" title="两家，还是一家？" label="墨西哥篇" seconds={24}
          position={mexicoTime} select={()=>{remember('mx');mexico()}}/>
        <Reel name="satara" title="45 米外的下一站" label="萨塔拉篇" seconds={20}
          position={sataraTime} select={()=>{remember('satara');satara()}}/>
        <Reel name="boracay" title="一座岛，漏了三家店" label="长滩岛篇" seconds={16}
          position={islandTime} select={()=>{remember('boracay');island()}}/>
        {films.map(([k,title,label,len])=><Reel key={k} name={k} title={title} label={label}
          seconds={len} position={marks[k].t} select={()=>{remember(k);play(k)}}/>)}
      </div>
      <div className="shelf-name" tabIndex={-1} ref={chapter}><h3>路线长镜头</h3><small>FLIGHTS</small></div>
      <div className="reel-row">
        {cuts.map((k,i)=><Reel key={k} name={k} title={flights[k].name}
          label={'0'+(i+1)+'　配乐《'+flights[k].score+'》'}
          seconds={flights[k].visits.length/fps} position={tours[k].frame/fps} select={()=>{remember(k);tour(k)}}/>)}
      </div>
      <p className="shelf-note">影片沿用拍摄时的站序。章节下方可定位门店、动手调度或打开对照表，再从原处续播。</p>
    </div>
  </>;
}
