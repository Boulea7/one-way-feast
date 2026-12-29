import {useLayoutEffect,useRef,useState,type CSSProperties,type RefObject} from 'react';
import {Maximize,Minimize,Pause,Play,RotateCcw,Volume1,Volume2,VolumeX} from 'lucide-react';
import {Buffering,useBuffering} from './Buffering';

type Player=RefObject<HTMLVideoElement|null>;
function stamp(t:number){
  return Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
}

function playback(v:HTMLVideoElement){
  if(!v.paused&&!v.ended){v.pause();return}
  if(v.ended)v.currentTime=0;
  void v.play().catch(()=>{ /* The playback button remains available on interruption. */ });
}

// All inline controls sit below the picture, even while paused on the final reading.
// The same control rail is used in immersive and windowed views.
export function ShortScreen({player}:{player:Player}){
  const pending=useBuffering(player);
  const [poster,show]=useState(true);
  useLayoutEffect(()=>{
    const v=player.current!;
    const update=()=>show(v.paused&&!v.ended&&v.currentTime<.01);
    const events=['play','pause','seeking','loadedmetadata','emptied','ended'];
    events.forEach(type=>v.addEventListener(type,update));
    update();
    return ()=>events.forEach(type=>v.removeEventListener(type,update));
  },[player]);
  return <>
    <button type="button" className="short-screen" tabIndex={-1} aria-hidden="true"
      onClick={()=>playback(player.current!)}>
      {poster&&pending===null&&<span><Play fill="currentColor"/></span>}
    </button>
    <Buffering pending={pending}/>
  </>
}

export function ShortControls({player,seconds}:{player:Player;seconds:number}){
  const [running,playing]=useState(false);
  const [end,ended]=useState(false);
  const [elapsed,progress]=useState(0);
  const [volume,level]=useState(1);
  const [wide,expand]=useState(false);
  const screen=useRef<HTMLButtonElement>(null);
  useLayoutEffect(()=>{
    const v=player.current!;
    const sync=()=>{
      playing(!v.paused&&!v.ended);
      ended(v.ended);
      progress(v.ended?seconds:Math.min(seconds,v.currentTime));
      level(v.muted?0:v.volume);
    };
    const events=['play','pause','timeupdate','loadedmetadata','ended','seeking','seeked','volumechange'];
    events.forEach(type=>v.addEventListener(type,sync));
    sync();
    return ()=>events.forEach(type=>v.removeEventListener(type,sync));
  },[player,seconds]);
  useLayoutEffect(()=>{
    if(!wide)return;
    const trigger=screen.current!;
    const sheet=trigger.closest<HTMLElement>('.sheet')!;
    const scroll=trigger.closest<HTMLElement>('.satara-scroll')!;
    const top=scroll.scrollTop;
    sheet.dataset.cinema='wide';
    scroll.scrollTop=0;
    const change=()=>{
      if(document.fullscreenElement!==sheet)expand(false);
    };
    const escape=(e:KeyboardEvent)=>{
      if(e.key!=='Escape'||e.defaultPrevented||e.isComposing)return;
      e.preventDefault();
      e.stopPropagation();
      expand(false);
    };
    window.addEventListener('keydown',escape,true);
    document.addEventListener('fullscreenchange',change);
    return ()=>{
      window.removeEventListener('keydown',escape,true);
      document.removeEventListener('fullscreenchange',change);
      if(document.fullscreenElement===sheet)void document.exitFullscreen().catch(()=>{});
      delete sheet.dataset.cinema;
      scroll.scrollTop=top;
      trigger.focus({preventScroll:true});
    };
  },[wide]);
  const seek=(t:number)=>{
    const v=player.current!;
    v.currentTime=Math.max(0,Math.min(seconds,t));
    progress(v.currentTime);
  };
  const toggleSound=()=>{
    const v=player.current!;
    if(v.volume===0){v.muted=false;v.volume=1}
    else v.muted=!v.muted;
  };
  const full=()=>{
    const sheet=screen.current!.closest<HTMLElement>('.sheet')!;
    // Keep a window-filling theatre in embedded browsers that deny Fullscreen.
    if(!wide&&document.fullscreenEnabled&&typeof sheet.requestFullscreen==='function'){
      void sheet.requestFullscreen().catch(()=>{});
    }
    expand(!wide);
  };
  const mode=wide?'退出全屏':'全屏播放';
  const label=end?'重播':running?'暂停':'播放';
  const audio=volume?'静音':'取消静音';
  const Speaker=volume?(volume<.5?Volume1:Volume2):VolumeX;
  const width=(n:number)=>({'--progress':n*100+'%'} as CSSProperties);
  return <div className="short-controls" role="group" aria-label="短片播放控制" onKeyDown={e=>{
    if(e.metaKey||e.ctrlKey||e.altKey||e.nativeEvent.isComposing)return;
    if(e.key==='k')playback(player.current!);
    else if(e.key==='m')toggleSound();
    else if(e.key==='f')full();
    else if(e.target instanceof HTMLInputElement)return;
    else if(e.key==='ArrowLeft'||e.key==='ArrowRight')seek(player.current!.currentTime+(e.key==='ArrowLeft'?-1:1));
    else return;
    e.preventDefault();
  }}>
    <button type="button" aria-label={label} title={label} onClick={()=>playback(player.current!)}>
      {end?<RotateCcw/>:running?<Pause fill="currentColor"/>:<Play fill="currentColor"/>}
    </button>
    <span className="short-clock">{stamp(elapsed)}<span> / {stamp(seconds)}</span></span>
    <input className="short-seek" type="range" aria-label="视频时间进度条" min={0} max={seconds} step={.05}
      value={elapsed} style={width(elapsed/seconds)} aria-valuetext={stamp(elapsed)+'，共 '+seconds+' 秒'}
      onChange={e=>seek(e.currentTarget.valueAsNumber)}/>
    <button type="button" aria-label={audio} title={audio} onClick={toggleSound}><Speaker/></button>
    <input className="short-level" type="range" aria-label="短片音量" min={0} max={1} step={.05}
      value={volume} style={width(volume)} aria-valuetext={Math.round(volume*100)+'%'}
      onChange={e=>{
        const v=player.current!;
        v.volume=e.currentTarget.valueAsNumber;
        v.muted=v.volume===0;
      }}/>
    <button type="button" ref={screen} aria-label={mode} aria-expanded={wide} title={mode} onClick={full}>
      {wide?<Minimize/>:<Maximize/>}
    </button>
  </div>
}
