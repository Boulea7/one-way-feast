import {useEffect, useRef, useState} from 'react';
import {ArrowDownToLine, ArrowUpRight, ChevronRight, MapPin, Subtitles} from 'lucide-react';
import {REPO, type Route} from './data';
import mandarin from '../../docs/film.vtt';
import english from '../../docs/film.en.vtt';

const feature:[number,string][]=[
  [0,'开场'], [14,'三条支路'], [24,'数据筛选'], [44,'冰岛八站'],
  [54,'路线对比'], [66,'跨越太平洋'], [74,'每天三家']
];
const trailer:[number,string][]=[
  [0,'开场'], [4,'三条支路'], [7,'地球上的店'], [10,'只吃肯德基'],
  [14,'只吃麦当劳'], [18,'两家一起吃'], [22,'跨越太平洋'], [26,'每天三家']
];
const topics={
  plates:'看三张路线地图', research:'试试三条支路', coverage:'查各市场收录数', game:'挑战冰岛八站',
  kfc:'看肯德基路线', mcd:'看麦当劳路线', both:'看合并路线', pacific:'定位最长跨洋段'
};
export type Topic=keyof typeof topics;
const routeTopics: Route[]=['kfc','mcd','both'];

function topic(vertical:boolean,t:number):Topic{
  const start=vertical?10:54;
  if(t>=start&&t<start+12)return routeTopics[Math.floor((t-start)/4)];
  if(vertical){
    if(t<4)return 'plates';
    if(t<7)return 'research';
    if(t<10)return 'coverage';
    return t<26?'pacific':'both';
  }
  if(t<7)return 'plates';
  if(t<10.2)return 'coverage';
  if(t<24)return 'research';
  if(t<32)return 'coverage';
  if(t<44)return 'both';
  if(t<54)return 'game';
  return t<74?'pacific':'both';
}

export const time=(n:number)=>Math.floor(n/60)+':'+String(Math.floor(n%60)).padStart(2,'0');
const release=REPO+'/releases/latest/download/';

export type MovieMark={t:number;lang:string};
export default function Film({vertical,explore,mark}:{vertical:boolean;explore:(to:Topic)=>void;mark:MovieMark}){
  const marks=vertical?trailer:feature;
  const src=vertical?'./vertical.mp4':'./film.mp4';
  const movie=useRef<HTMLVideoElement>(null);
  const [initial]=useState(mark.t);
  const [initialLang]=useState(mark.lang);
  const [section,select]=useState(()=>marks.filter(([s])=>s<=initial).length-1);
  const [target,showTopic]=useState<Topic>(()=>topic(vertical,initial));
  const [locked,lock]=useState<Topic|null>(null);
  const destination=locked??target;
  const [error,problem]=useState(false);
  const [tracks,setTracks]=useState<string[]>([]);
  const [language,setLanguage]=useState(mark.lang);
  useEffect(()=>{
    if(vertical)return;
    // Local blob URLs let the atlas load the captions from a file:// ZIP extract.
    const urls=[mandarin,english].map((text,i)=>{
      const cues=text.replace(/(--> [\d:.]+)/g,'$1 line:'+(i===0?85:79)+'%');
      return URL.createObjectURL(new Blob([cues],{type:'text/vtt;charset=utf-8'}));
    });
    setTracks(urls);
    return ()=>urls.forEach(url=>URL.revokeObjectURL(url));
  },[vertical]);
  useEffect(()=>{
    if(!tracks.length)return;
    const list=movie.current!.textTracks;
    const sync=()=>{
      if(list.length===2&&movie.current?.isConnected){
        const active=Array.from(list).filter(track=>track.mode==='showing');
        // Browser language preferences can race the initial subtitle selection.
        if(active.length>1){choose(mark.lang);return}
        mark.lang=active[0]?.language||'';
        setLanguage(mark.lang);
      }
    };
    choose(initialLang);
    list.addEventListener('change',sync);
    return ()=>list.removeEventListener('change',sync);
  },[tracks,mark,initialLang]);
  function choose(value:string){
    if(!movie.current)return;
    for(const track of Array.from(movie.current.textTracks)){
      track.mode=track.language===value?'showing':'disabled';
    }
    mark.lang=value;setLanguage(value);
  }
  function go(t:number){
    const el=movie.current;
    if(!el||error)return;
    el.currentTime=t;
    void el.play().catch(()=>{ /* Browser playback controls remain available. */ });
  }
  return <>
    <video ref={movie} src={src} aria-label={vertical?'单程食旅，36 秒竖屏预告':'单程食旅，84 秒短片'} controls autoPlay playsInline
      preload="metadata" poster={vertical?'./vertical.jpg':'./cover.jpg'} onError={()=>problem(true)}
      onLoadedMetadata={e=>{
        if(initial>0)e.currentTarget.currentTime=initial;
        if(!vertical)choose(initialLang);
      }}
      onEnded={()=>{mark.t=0}}
      onTimeUpdate={e=>{
        const t=e.currentTarget.currentTime;
        mark.t=e.currentTarget.ended?0:t;
        select(marks.filter(([s])=>s<=t).length-1);
        showTopic(topic(vertical,t));
      }}>
      {tracks[0]&&<track kind="subtitles" src={tracks[0]} srcLang="zh" label="简体中文" default={initialLang==='zh'}/>}
      {tracks[1]&&<track kind="subtitles" src={tracks[1]} srcLang="en" label="English" default={initialLang==='en'}/>}
    </video>
    <div className="film-info">
      {vertical&&<div className="vertical-title"><div className="kicker"><i/> ONE WAY FEAST</div><h3>一条路，吃遍全球？</h3></div>}
      {error?<p>当前浏览器无法加载影片，可下载后观看。</p>:<>
        <div className="chapters" role="group" aria-label="影片章节">
          {marks.map(([s,name],i)=><button key={name} aria-pressed={i===section} onClick={()=>go(s)}>
            <em>{time(s)}</em>{name}</button>)}
        </div>
        <div className="film-tools">
          <button onPointerEnter={e=>{if(e.pointerType==='mouse')lock(target)}}
            onPointerLeave={e=>{if(!e.currentTarget.matches(':focus-visible'))lock(null)}}
            onFocus={e=>{if(e.currentTarget.matches(':focus-visible'))lock(target)}}
            onBlur={()=>lock(null)}
            onClick={()=>{
              const el=movie.current!;
              mark.t=el.ended?0:el.currentTime;
              el.pause();
              explore(destination);
            }}><MapPin/>{topics[destination]}<ChevronRight/></button>
          {!vertical&&<label><Subtitles/><select value={language} onChange={e=>choose(e.currentTarget.value)} aria-label="字幕语言">
            <option value="zh">简体中文</option><option value="en">English</option><option value="">关闭字幕</option>
          </select></label>}
        </div>
      </>}
      {vertical?<><div className="actions">
        <a className="action" href={src} download="One-Way-Feast-Vertical.mp4"><ArrowDownToLine/>下载竖屏预告</a>
        <a className="soft" href={release+'feast-soundtrack.zip'}>原声与分轨<ArrowDownToLine/></a>
      </div>
      <p className="fine">三个餐点转台共用一把里程尺，一圈是 70 万公里。竖版由原创配乐《子午线》和拟音串联，无旁白。</p></>:<>
      <div className="actions">
        <a className="action" href={src} download="One-Way-Feast.mp4"><ArrowDownToLine/>下载短片</a>
        <a className="soft" href={release+'one-way-feast-4k.mp4'}>4K 中文字幕<ArrowDownToLine/></a>
        <a className="soft" href={release+'one-way-feast-4k-clean.mp4'}>4K 双音轨<ArrowDownToLine/></a>
        <a className="soft" target="_blank" rel="noreferrer" href={REPO+'/releases/latest'}>Blender 场景与原声<ArrowUpRight/></a>
      </div>
      <p className="fine">全片 84 秒 · 原创三维动画、配乐与拟音 · 合成普通话旁白。双音轨版可切换纯配乐与拟音。字幕下载　<a href="./film.vtt" download>简体中文</a>　<a href="./film.en.vtt" download>English</a></p>
      </>}
    </div>
  </>;
}
