import {type RefObject,useLayoutEffect,useState} from 'react';
import {ChevronRight, MapPin} from 'lucide-react';
import {fmt,type Route} from './data';
import {followFrames,fps,frameAt} from './flight';
import {moonFrames,moonStation} from './moon';

// Only this small control needs the frame clock. Keep the rest of the atlas
// and the chapter list out of the 24 Hz update path.
export function MoonStop({movie,locate,pending}:{
  movie:RefObject<HTMLVideoElement|null>;locate:(route:Route,index:number,t:number)=>void;pending:boolean
}){
  const [frame,show]=useState(()=>frameAt(movie.current?.currentTime||0,moonFrames));
  useLayoutEffect(()=>{
    // The chapter clock may lag by a quarter second. Track the presented
    // frame across the two boundaries, and stay idle outside the flights.
    return followFrames(movie.current!,moonFrames,n=>show(moonStation(n)?n:-1));
  },[movie]);
  const station=moonStation(frame);
  if(!station)return null;
  return <button disabled={pending} className="moon-stop" onClick={()=>{
    const el=movie.current;
    // "seeking" is queued asynchronously after a chapter jump.
    if(!el||el.seeking||pending)return;
    el.pause();
    locate(station.route,station.index,frame/fps);
  }}>
    <MapPin/><span>定位第 {fmt(station.index+1)} 站</span><ChevronRight/>
  </button>
}
