import {useLayoutEffect, useRef, useState} from 'react';
import {Maximize2,Minimize2} from 'lucide-react';

// Enlarge the existing dialog, including its caption rail. No fullscreen
// permission, remount, second video or change of playback position is needed.
export function ScreenSize(){
  const [wide,expand]=useState(false);
  const trigger=useRef<HTMLButtonElement>(null);
  useLayoutEffect(()=>{
    if(!wide)return;
    const button=trigger.current!;
    const dialog=button.closest<HTMLElement>('.sheet')!;
    dialog.dataset.cinema='wide';
    function escape(e:KeyboardEvent){
      if(e.key!=='Escape'||e.defaultPrevented||e.isComposing||document.fullscreenElement)return;
      // The first Escape restores the chapter view, the next closes Base UI.
      e.preventDefault();
      e.stopPropagation();
      expand(false);
      button.focus({preventScroll:true});
    }
    window.addEventListener('keydown',escape,true);
    return ()=>{
      window.removeEventListener('keydown',escape,true);
      delete dialog.dataset.cinema;
    };
  },[wide]);
  const label=wide?'退出放大':'放大观看';
  return <button type="button" className="screen-size" ref={trigger} aria-expanded={wide}
    aria-label={label} title={label} onClick={()=>expand(!wide)}>
    {wide?<Minimize2/>:<Maximize2/>}<span>{label}</span>
  </button>;
}
