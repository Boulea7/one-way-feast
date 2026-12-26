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
  play:(mode:Movie)=>void;
  tour:(cut:Route)=>void;
};

const films:[Movie,string,string,number][]=[
  ['film','吃遍全球，要走多远？','正片',84],
  ['rail','两处换线','换线篇',88],
  ['brazil','一座商场，两个答案','巴西篇',44],
  ['vertical','三条路线，一把尺','竖屏预告',36]
];

function Reel({name,title,label,seconds,position,select}:{
    name:string; title:string;label:string; seconds:number; position:number;select:()=>void;
  }){
  const started=position>=1&&position<seconds-.125;
  return <button className="reel" data-film={name} onClick={select}
    aria-label={title+(/[？。！？]$/.test(title)?' ':'，')+label+'，'+(started?'从 '+time(position)+' 继续播放':'播放')}>
    <span className="reel-crop">
      <img alt="" width={800} height={450} src={'./screen/'+name+'.webp'}/>
      <span className="reel-play"><Play fill="currentColor" aria-hidden/></span>
      <em>{time(seconds)}</em>
      {started&&<span className="reel-line" style={{width:(position/seconds*100)+'%'}}/>}
    </span>
    <strong>{title}</strong>
    <small>{label}{started&&<span className="reel-return">从 {time(position)} 继续</span>}</small>
  </button>
}

export function VideoLibrary({marks,tours,play,tour,memory}:Props){
  const t=marks.ice.t;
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
    if(!v.hasAttribute('src'))v.src='./screen/aurora.mp4';
    void v.play().catch(()=>{ /* A still cover is also available. */ });
  }
  return <>
    <button className="screen-lead" data-film="ice" aria-label={t>=1?'只差三十九米，从 '+time(t)+' 继续播放':'只差三十九米，播放 104 秒冰岛篇'} onClick={()=>{remember('ice');play('ice')}}
      onPointerEnter={e=>{if(e.pointerType==='mouse')depart()}}
      onPointerLeave={()=>preview.current?.pause()}
      onFocus={e=>{if(e.currentTarget.matches(':focus-visible'))depart()}}
      onBlur={()=>preview.current?.pause()}>
      <video ref={preview} muted playsInline aria-hidden tabIndex={-1} preload="none" poster="./screen/ice.webp"/>
      <span className="lead-copy">
        <span className="screen-flag"><i/> 最新短片　/　01:44</span>
        <strong>只差<em>三十九米</em></strong>
        <span className="lead-locale">冰岛 · 八家肯德基</span>
        <span className="screen-pitch">八家肯德基，一座环岛。<br/>同一段路，能只走一次吗？</span>
        <span className="screen-start"><Play fill="currentColor"/>{t>=1?'继续看 · '+time(t):'播放冰岛篇'}</span>
      </span>
    </button>
    <div className="film-shelf">
      <div className="shelf-name"><h3>短片</h3><small>STORIES</small>
        <button className="quick-flights" onClick={flightsSection}>三条全球路线<ArrowDown/></button>
      </div>
      <div className="reel-row shorts">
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
