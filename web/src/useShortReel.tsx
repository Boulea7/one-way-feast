import {type ReactNode,useEffect,useLayoutEffect,useRef,useState} from 'react';
import {Subtitles} from 'lucide-react';
import {ActiveCaption,useCaptions} from './Captions';
import {useMovieSound} from './useMovieSound';
import {ShortControls,ShortScreen} from './ShortControls';
import {moonLinkTime} from './moon';

export type ReelMark={t:number;lang:string;autoplay:boolean};
type Track={lang:string;label:string;text:string};
type Options={
  view:string;file:string;title:string;seconds:number;captions:Track[];
};

// Use the same player for stories with two or three languages. The footage
// remains unloaded when opening an evidence diagram directly.
export function useShortReel({view,file,title,seconds,captions}:Options,mark:ReelMark,film=true,chart?:ReactNode){
  const player=useRef<HTMLVideoElement>(null);
  const [started,start]=useState(film);
  const [failed,fail]=useState(false);
  const [tracks,setTracks]=useState<string[]>([]);
  const {language,choose}=useCaptions(player,mark,tracks);
  useMovieSound(player);
  useEffect(()=>{
    if(!film||!/^https?:$/.test(location.protocol))return;
    const video=player.current!;
    function writeLink(){
      const u=new URL(location.href);
      if(u.searchParams.get('view')!==view)return;
      if(language)u.searchParams.set('lang',language);else u.searchParams.delete('lang');
      // The Satara diagram shares the clip's panel. Never put a playback
      // position on its link when the last pause event arrives.
      if(view==='satara'&&u.searchParams.get('clip')!=='1')return;
      const t=video.ended?0:video.readyState?video.currentTime:mark.t;
      if(t>0&&t<seconds)u.searchParams.set('t',moonLinkTime(t));else u.searchParams.delete('t');
      if(u.href!==location.href)history.replaceState(null,'',u);
    }
    writeLink();
    video.addEventListener('pause',writeLink);
    video.addEventListener('seeked',writeLink);
    video.addEventListener('ended',writeLink);
    return ()=>{
      video.removeEventListener('pause',writeLink);
      video.removeEventListener('seeked',writeLink);
      video.removeEventListener('ended',writeLink);
    };
  },[film,language,view,seconds,mark]);
  useEffect(()=>{
    if(!started)return;
    // Blob URLs also work in the atlas opened directly from disk.
    const urls=captions.map(({text})=>URL.createObjectURL(new Blob([text],{type:'text/vtt;charset=utf-8'})));
    setTracks(urls);
    return ()=>urls.forEach(url=>URL.revokeObjectURL(url));
  },[started,captions]);
  useLayoutEffect(()=>{
    const el=player.current!;
    if(film&&mark.autoplay){
      mark.autoplay=false;
      // The shelf offers a replay in the final three frames. Keep exact
      // tail-frame links intact until a deliberate play from the shelf.
      if(mark.t>=seconds-.125)mark.t=0;
      if(el.error)el.load();
      void el.play().catch(()=>{/* Keep the play button available. */});
    }
    return ()=>{
      if(film&&el.readyState&&!el.ended)mark.t=el.currentTime;
      el.pause();
    };
  },[film,mark,seconds]);
  function show(autoplay:boolean){
    if(autoplay){start(true);fail(false)}
    mark.autoplay=autoplay;
  }
  const url='./'+file;
  const reel=<div className="satara-projector">
    <div className="satara-reel" hidden={!film}>
      <video ref={player} aria-label={title} playsInline
        poster={started?url+'.jpg':undefined} src={started?url+'.mp4':undefined} preload={started?'metadata':'none'}
        onLoadedMetadata={e=>{
          if(mark.t>0&&mark.t<seconds)e.currentTarget.currentTime=mark.t;
          choose(mark.lang);
        }}
        onEnded={()=>{mark.t=0}}
        onTimeUpdate={e=>{mark.t=e.currentTarget.ended?0:e.currentTarget.currentTime}}
        onError={()=>fail(true)} onPlay={()=>fail(false)}>
        {tracks.map((src,i)=><track key={src} kind="captions" src={src} srcLang={captions[i].lang} label={captions[i].label}/>)}
      </video>
      {film&&!failed&&<ShortScreen player={player}/>}
      {failed&&<div className="satara-error">未能读取短片
        <button onClick={()=>{const v=player.current!;v.load();void v.play().catch(()=>{})}}>重试</button>
        <a href={url+'.mp4'} download>下载</a></div>}
    </div>
    {film&&!!tracks.length&&!!language&&!failed&&<ActiveCaption movie={player} language={language}/>}
    {film&&!failed&&<ShortControls player={player} seconds={seconds}/>}
    {!film&&chart}
  </div>;
  const subtitles=film&&!failed&&<label className="satara-subtitles">
    <Subtitles/><select aria-label="字幕语言" value={language} onChange={e=>choose(e.currentTarget.value)}>
      <option value="">字幕关</option>
      {captions.map(({lang,label})=><option key={lang} value={lang}>{lang==='zh'?'中文':label}</option>)}
    </select>
  </label>;
  return {show,reel,subtitles};
}
