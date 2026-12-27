import {useLayoutEffect, useMemo, useRef, useState} from 'react';
import {ArrowDownToLine, ChevronDown, ChevronLeft, ChevronRight, MapPin} from 'lucide-react';
import {fmt, REPO, type Route} from './data';
import {time} from './Film';
import {useMovieSound} from './useMovieSound';
import {Buffering, useBuffering} from './Buffering';
import {atFrame, cuts, flights, followFrames, fps, type FlightMark} from './flight';

const release=REPO+'/releases/latest/download/';
const number=new Intl.NumberFormat('en-US');
type PlayerProps={cut:Route;mark:FlightMark;locate:(index:number)=>void};

function Player({cut,mark,locate}:PlayerProps){
  const {name,visits,markers}=flights[cut];
  const movie=useRef<HTMLVideoElement>(null);
  useMovieSound(movie);
  const pending=useBuffering(movie);
  const [initial]=useState(()=>({...mark}));
  const [frame,setFrame]=useState(initial.frame);
  const [error,setError]=useState(false);
  const {chapter,marker,index}=atFrame(cut,frame);
  const options=useMemo(()=>markers.map((m,i)=>
    <option key={m.id} value={i}>{time(m.time)}　{m.name} · #{number.format(m.index+1)}</option>),[markers]);

  useLayoutEffect(()=>{
    const el=movie.current!;
    const cancel=followFrames(el,visits.length,setFrame);
    return ()=>{
      cancel();
      mark.playing=el.ended||!el.paused;
      el.pause();
    };
  },[mark,visits]);
  // Keep the last station on screen at the end, but resume from the beginning.
  useLayoutEffect(()=>{mark.frame=movie.current?.ended?0:frame},[frame,mark]);

  function jump(i:number){
    const el=movie.current!;
    // Seek just inside the first frame, avoiding timebase rounding to the preceding one.
    el.currentTime=markers[i].time+.001;
    void el.play().catch(()=>{ /* Playback can still be started with native controls. */ });
  }
  return <>
    <div className="movie-screen">
    <video ref={movie} src={'./flights/'+cut+'.mp4'} poster={'./flights/'+cut+'.jpg'}
      controls autoPlay={initial.playing} playsInline preload="metadata"
      aria-label={name+'，84 秒路线长镜头'} onError={()=>setError(true)}
      onEnded={()=>{mark.frame=0}}
      onLoadedMetadata={e=>{
        if(initial.frame>0)e.currentTarget.currentTime=initial.frame/fps+.001;
      }}/>
    <Buffering pending={pending}/>
    </div>
    {error?<p>当前浏览器无法加载影片，可下载后观看。</p>:
      <div className="flight-track">
        <button className="flight-stop" disabled={pending!==null} onClick={()=>locate(index)} title="在地球上查看刚经过的门店">
          <MapPin/>当前站 <strong>#{number.format(index+1)}</strong><ChevronRight/>
        </button>
        <button className="flight-stop" disabled={pending!==null} onClick={()=>locate(marker.index)} title={'在地球上查看'+marker.name+'的地标门店'}>
          <MapPin/>地标站 <strong>#{number.format(marker.index+1)}</strong><ChevronRight/>
        </button>
        <div className="landmarks">
          <button aria-label="上一个地标" disabled={chapter===0} onClick={()=>jump(chapter-1)}><ChevronLeft/></button>
          <label>
            <em>{chapter+1} / {markers.length}</em>
            <strong>{marker.name}</strong><ChevronDown/>
            <select aria-label="跳转到地标" value={chapter} onPointerDown={()=>movie.current?.pause()}
              onChange={e=>jump(Number(e.currentTarget.value))}>
              {options}
            </select>
          </label>
          <button aria-label="下一个地标" disabled={chapter===markers.length-1} onClick={()=>jump(chapter+1)}><ChevronRight/></button>
        </div>
      </div>}
  </>;
}

type Props=PlayerProps & {choose:(cut:Route)=>void;custom:boolean};
export default function RouteFilm({cut,choose,custom,mark,locate}:Props){
  const {score,visits}=flights[cut];
  return <>
    <div className="flight-head">
      <div className="flight-cuts" role="group" aria-label="选择长镜头路线">
        {cuts.map((b,i)=><button key={b} className={b} aria-pressed={b===cut} onClick={()=>choose(b)}>
          <em aria-hidden="true">0{i+1}</em>{flights[b].name}
        </button>)}
      </div>
      <span>84 秒 · 配乐《{score}》</span>
    </div>
    <Player key={cut} cut={cut} mark={mark} locate={locate}/>
    <div className="flight-foot">
      <p className="fine">影片版 · {fmt(visits.at(-1)!)} 站。当前站跟随画面，地标站对应标注的地名。
        {custom&&<><br/>查看门店时，地球会切回影片版站序。</>}
      </p>
      <div className="actions">
        <a className="action" href={'./flights/'+cut+'.mp4'} download={'one-way-feast-'+cut+'.mp4'}><ArrowDownToLine/>1080p</a>
        <a className="soft" href={release+'one-way-feast-'+cut+'-4k.mp4'}><ArrowDownToLine/>4K</a>
        <a className="soft" href={release+'feast-soundtrack.zip'}><ArrowDownToLine/>原声与分轨</a>
      </div>
    </div>
  </>;
}
