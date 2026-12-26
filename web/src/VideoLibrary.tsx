import {useRef} from 'react';
import {Play} from 'lucide-react';
import {type Movie,type MovieMark,time} from './Film';
import {cuts,flights,fps,type FlightMark} from './flight';
import {type Route} from './data';
import './library.css';

type Props={
  marks:Record<Movie,MovieMark>;
  tours:Record<Route,FlightMark>;
  play:(mode:Movie)=>void;
  tour:(cut:Route)=>void;
};

const films:[Movie,string,string,number][]=[
  ['film','吃遍全球，要走多远？','正片',84],
  ['brazil','一座商场，两个答案','巴西篇',44],
  ['vertical','三条路线，一把尺','竖屏预告',36]
];

function Reel({name,title,label,seconds,position,select}:{
    name:string; title:string;label:string; seconds:number; position:number;select:()=>void;
  }){
  const started=position>=1&&position<seconds-.125;
  return <button className="reel" onClick={select}
    aria-label={title+'，'+label+'，'+(started?'从 '+time(position)+' 继续播放':'播放')}>
    <span className="reel-crop">
      <img alt="" width={800} height={450} src={'./screen/'+name+'.webp'}/>
      <span className="reel-play"><Play fill="currentColor" aria-hidden/></span>
      <em>{started?'继续 '+time(position):time(seconds)}</em>
      {started&&<span className="reel-line" style={{width:(position/seconds*100)+'%'}}/>}
    </span>
    <strong>{title}</strong>
    <small>{label}</small>
  </button>
}

export function VideoLibrary({marks,tours,play,tour}:Props){
  const t=marks.rail.t;
  const preview=useRef<HTMLVideoElement>(null);
  function depart(){
    const v=preview.current;
    if(!v||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
    if(!v.hasAttribute('src'))v.src='./screen/depart.mp4';
    void v.play().catch(()=>{ /* A still cover is also available. */ });
  }
  return <>
    <button className="screen-lead" aria-label={t>=1?'两处换线，从 '+time(t)+' 继续播放':'两处换线，播放 88 秒换线篇'} onClick={()=>play('rail')}
      onPointerEnter={e=>{if(e.pointerType==='mouse')depart()}}
      onPointerLeave={()=>preview.current?.pause()}
      onFocus={e=>{if(e.currentTarget.matches(':focus-visible'))depart()}}
      onBlur={()=>preview.current?.pause()}>
      <video ref={preview} muted playsInline aria-hidden tabIndex={-1} preload="none" poster="./screen/rail.webp"/>
      <span className="lead-copy">
        <span className="screen-flag"><i/> 最新短片　/　01:28</span>
        <strong>两处换线</strong>
        <span className="screen-pitch">相隔 930 公里的两处道岔，<br/>为什么要一起扳？</span>
        <span className="screen-start"><Play fill="currentColor"/>{t>=1?'继续看 · '+time(t):'播放换线篇'}</span>
      </span>
    </button>
    <div className="film-shelf">
      <div className="shelf-name"><h3>短片</h3><small>STORIES</small></div>
      <div className="reel-row">
        {films.map(([k,title,label,len])=><Reel key={k} name={k} title={title} label={label}
          seconds={len} position={marks[k].t} select={()=>play(k)}/>)}
      </div>
      <div className="shelf-name"><h3>路线长镜头</h3><small>FLIGHTS</small></div>
      <div className="reel-row">
        {cuts.map((k,i)=><Reel key={k} name={k} title={flights[k].name}
          label={'0'+(i+1)+'　配乐《'+flights[k].score+'》'}
          seconds={flights[k].visits.length/fps} position={tours[k].frame/fps} select={()=>tour(k)}/>)}
      </div>
      <p className="shelf-note">影片沿用拍摄时的站序。章节下方可定位门店、动手调度或打开对照表，再从原处续播。</p>
    </div>
  </>;
}
