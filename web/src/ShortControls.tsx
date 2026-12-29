import {useEffectEvent,useLayoutEffect,useRef,useState,type CSSProperties,type RefObject} from 'react';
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
  const [action,setAction]=useState('播放');
  useLayoutEffect(()=>{
    const v=player.current!;
    const update=()=>{
      show(v.paused&&!v.ended&&v.currentTime<.01);
      setAction(v.ended?'重播':v.paused?'播放':'暂停');
    };
    const events=['play','pause','seeking','loadedmetadata','emptied','ended'];
    events.forEach(type=>v.addEventListener(type,update));
    update();
    return ()=>events.forEach(type=>v.removeEventListener(type,update));
  },[player]);
  return <>
    <button type="button" className="short-screen" tabIndex={-1} aria-label={action+'短片'}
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
  const previous=useRef<HTMLElement|null>(null);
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
    const trigger=screen.current!;
    if(!wide){
      const restore=previous.current;
      previous.current=null;
      if(restore)(restore.isConnected&&restore.getClientRects().length?restore:trigger).focus({preventScroll:true});
      return;
    }
    const sheet=trigger.closest<HTMLElement>('.sheet')!;
    const scroll=trigger.closest<HTMLElement>('.satara-scroll')!;
    const top=scroll.scrollTop;
    sheet.dataset.cinema='wide';
    scroll.scrollTop=0;
    // F can originate on a heading, close button or case that the cinema hides.
    // Keep keyboard events in this dialog even without native fullscreen.
    if(!previous.current?.getClientRects().length||!sheet.contains(document.activeElement)){
      trigger.focus({preventScroll:true});
    }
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
    if(!wide){
      const el=document.activeElement;
      previous.current=el instanceof HTMLElement&&sheet.contains(el)?el:screen.current;
    }
    // Keep a window-filling theatre in embedded browsers that deny Fullscreen.
    if(!wide&&document.fullscreenEnabled&&typeof sheet.requestFullscreen==='function'){
      void sheet.requestFullscreen().catch(()=>{});
    }
    expand(!wide);
  };
  // A click on the picture and a direct link put focus outside the rail.
  // Keep the listeners scoped to the active sheet and leave widgets alone.
  const onKey=useEffectEvent((e:KeyboardEvent)=>{
    if(e.defaultPrevented||e.isComposing||e.metaKey||e.ctrlKey||e.altKey||e.shiftKey)return;
    if(e.target instanceof Element&&e.target.closest(
      'select,textarea,input:not([type=range]),[contenteditable=true],[role=menu]'
    ))return;
    const key=e.key.toLowerCase();
    const arrow=key==='arrowleft'||key==='arrowright';
    if(arrow&&e.target instanceof Element&&e.target.closest(
      'input,[data-slot=toggle-group],[role=group]:not(.short-controls),[role=tablist]'
    ))return;
    if(arrow)seek(player.current!.currentTime+(key==='arrowleft'?-1:1));
    else if(key==='k'){if(!e.repeat)playback(player.current!)}
    else if(key==='m'){if(!e.repeat)toggleSound()}
    else if(key==='f'){if(!e.repeat)full()}
    else return;
    e.preventDefault();
  });
  useLayoutEffect(()=>{
    const sheet=screen.current!.closest<HTMLElement>('.sheet')!;
    function handle(event:KeyboardEvent){onKey(event)}
    sheet.addEventListener('keydown',handle);
    return ()=>sheet.removeEventListener('keydown',handle);
  },[]);
  const mode=wide?'退出全屏':'全屏播放';
  const label=end?'重播':running?'暂停':'播放';
  const audio=volume?'静音':'取消静音';
  const Speaker=volume?(volume<.5?Volume1:Volume2):VolumeX;
  const width=(n:number)=>({'--progress':n*100+'%'} as CSSProperties);
  return <div className="short-controls" role="group" aria-label="短片播放控制">
    <button type="button" aria-label={label} aria-keyshortcuts="K" title={label+' (K)'} onClick={()=>playback(player.current!)}>
      {end?<RotateCcw/>:running?<Pause fill="currentColor"/>:<Play fill="currentColor"/>}
    </button>
    <span className="short-clock">{stamp(elapsed)}<span> / {stamp(seconds)}</span></span>
    <input className="short-seek" type="range" aria-label="视频时间进度条" min={0} max={seconds} step={.05}
      value={elapsed} style={width(elapsed/seconds)} aria-valuetext={stamp(elapsed)+'，共 '+seconds+' 秒'}
      onChange={e=>seek(e.currentTarget.valueAsNumber)}/>
    <button type="button" aria-label={audio} aria-keyshortcuts="M" title={audio+' (M)'} onClick={toggleSound}><Speaker/></button>
    <input className="short-level" type="range" aria-label="短片音量" min={0} max={1} step={.05}
      value={volume} style={width(volume)} aria-valuetext={Math.round(volume*100)+'%'}
      onChange={e=>{
        const v=player.current!;
        v.volume=e.currentTarget.valueAsNumber;
        v.muted=v.volume===0;
      }}/>
    <button type="button" ref={screen} aria-label={mode} aria-keyshortcuts="F" aria-expanded={wide} title={mode+' (F)'} onClick={full}>
      {wide?<Minimize/>:<Maximize/>}
    </button>
  </div>
}
