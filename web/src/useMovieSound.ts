import {useLayoutEffect,type RefObject} from 'react';

// One listening preference for this page only. Silent shelf previews never
// opt in. Read back on unmount too, in case a queued volumechange hasn't fired.
let sound:{muted:boolean;volume:number}|undefined;
export function useMovieSound(movie:RefObject<HTMLVideoElement|null>){
  useLayoutEffect(()=>{
    const player=movie.current!;
    if(sound){
      player.muted=sound.muted;
      if(player.volume!==sound.volume)player.volume=sound.volume;
    }
    const remember=()=>{sound={muted:player.muted,volume:player.volume}};
    player.addEventListener('volumechange',remember);
    return ()=>{
      player.removeEventListener('volumechange',remember);
      remember();
    };
  },[movie]);
}
