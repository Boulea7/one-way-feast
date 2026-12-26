import {useLayoutEffect, useState, type RefObject} from 'react';

// Read the requested time while waiting for a remote MP4 range. Keep the map tied to
// the last presented frame until the browser says the new frame has decoded.
export function useBuffering(movie:RefObject<HTMLVideoElement|null>){
  const [pending,setPending]=useState<number|null>(null);
  useLayoutEffect(()=>{
    const el=movie.current!;
    const wait=()=>setPending(!el.error && (el.seeking||!el.paused) ? el.currentTime : null);
    const done=()=>{if(!el.seeking)setPending(null)};
    const cancel=()=>setPending(null);
    const listeners:[string,()=>void][]=[['waiting',wait],['seeking',wait],['seeked',done],
      ['playing',done],['canplay',done],['pause',done],['ended',cancel],['error',cancel]];
    for(const [type,fn] of listeners)el.addEventListener(type,fn);
    return ()=>{for(const [type,fn] of listeners)el.removeEventListener(type,fn)};
  },[movie]);
  return pending;
}

export function Buffering({pending}:{pending:number|null}){
  if(pending===null)return null;
  const seconds=Math.floor(pending);
  return <div className="movie-wait" role="status"><i aria-hidden="true"/>
    正在加载 {Math.floor(seconds/60)}:{String(seconds%60).padStart(2,'0')}
  </div>;
}
