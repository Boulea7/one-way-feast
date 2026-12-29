import {useEffect,useLayoutEffect,useState,type RefObject} from 'react';

// The paused mobile player moves two native lines over the film's counters.
// Mirror the active track under the picture. Keep the native track in charge of
// timing, accessibility, picture-in-picture and full-screen playback.
export function ActiveCaption({movie,language}:{movie:RefObject<HTMLVideoElement|null>;language:string}){
  const [caption,setCaption]=useState('');
  useLayoutEffect(()=>{
    const list=movie.current!.textTracks;
    const tracks=Array.from(list);
    function sync(){
      const active=tracks.find(t=>t.mode==='showing'&&t.language===language);
      setCaption(Array.from(active?.activeCues??[],cue=>(cue as VTTCue).text).join(' '));
    }
    for(const track of tracks)track.addEventListener('cuechange',sync);
    list.addEventListener('change',sync);
    sync();
    return ()=>{
      for(const track of tracks)track.removeEventListener('cuechange',sync);
      list.removeEventListener('change',sync);
    };
  },[movie,language]);
  return <div className="movie-caption" lang={language} aria-hidden="true">{caption}</div>
}

export function useCaptions(movie:RefObject<HTMLVideoElement|null>,mark:{lang:string},tracks:string[]){
  const [language,setLanguage]=useState(mark.lang);
  function choose(value:string){
    if(!movie.current)return;
    for(const track of Array.from(movie.current.textTracks)){
      track.mode=track.language===value?'showing':'disabled';
    }
    mark.lang=value;setLanguage(value);
  }
  useEffect(()=>{
    if(!tracks.length)return;
    const list=movie.current!.textTracks;
    const sync=()=>{
      if(list.length===tracks.length&&movie.current?.isConnected){
        const active=Array.from(list).filter(track=>track.mode==='showing');
        // Browser language preferences can race the initial subtitle selection.
        if(active.length>1){choose(mark.lang);return}
        mark.lang=active[0]?.language||'';
        setLanguage(mark.lang);
      }
    };
    choose(mark.lang);
    list.addEventListener('change',sync);
    return ()=>list.removeEventListener('change',sync);
  },[tracks,mark]);
  return {language,choose};
}
