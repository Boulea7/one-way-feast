import type {Route} from './data';
import flights from './flights.json';

export {flights};
export const cuts:Route[]=['kfc','mcd','both'];
export type FlightMark={frame:number;playing:boolean};
export const newMark=():FlightMark=>({frame:0,playing:true});
export const fps=24;

export function initialCut(query:URLSearchParams,route:Route){
  const cut=query.get('cut');
  return query.get('view')==='flight' && (cut==='kfc'||cut==='mcd'||cut==='both') ? cut : route;
}

// mediaTime is a frame timestamp. currentTime is a continuous clock between frames.
export function frameAt(seconds:number,length:number,presented=false){
  const index=presented?Math.round(seconds*fps):Math.floor(seconds*fps+.0001);
  return Math.min(length-1,Math.max(0,index));
}

// A station label is fully visible eight frames into its fade in finish.py.
// Blender numbers frames from 1, the player's mediaTime starts at 0.
export const islandFrames=16*fps;
export const islandStopAt=(frame:number)=>frame>=239?2:frame>=191?1:0;

export function atFrame(cut:Route,frame:number){
  const {markers,visits}=flights[cut];
  let chapter=0;
  while(chapter+1<markers.length && Math.round(markers[chapter+1].time*fps)<=frame)chapter++;
  // The shot nearest the landmark may span several stops on either side of it.
  return {chapter,marker:markers[chapter],index:visits[frame]-1};
}

export function followFrames(video:HTMLVideoElement,length:number,show:(frame:number)=>void){
  let ticket=0;
  const presented=typeof video.requestVideoFrameCallback==='function';
  const sync=()=>show(frameAt(video.currentTime,length));
  const next:VideoFrameRequestCallback=(_,meta)=>{
    if(!video.seeking)show(frameAt(meta.mediaTime,length,true));
    ticket=video.requestVideoFrameCallback(next);
  };
  const tick=()=>{
    if(!video.seeking)sync();
    if(!video.paused)ticket=requestAnimationFrame(tick);
  };
  function start(){
    cancelAnimationFrame(ticket);
    tick();
  }
  if(presented)ticket=video.requestVideoFrameCallback(next);
  else{
    video.addEventListener('playing',start);
    if(!video.paused)start();
  }
  video.addEventListener('seeked',sync);
  video.addEventListener('ended',sync);
  return ()=>{
    if(presented)video.cancelVideoFrameCallback(ticket);
    else{
      video.removeEventListener('playing',start);
      cancelAnimationFrame(ticket);
    }
    video.removeEventListener('seeked',sync);
    video.removeEventListener('ended',sync);
  };
}
