import {useEffect, useLayoutEffect, useRef, useState, type RefObject} from 'react';
import {ArrowDownToLine, ArrowUpRight, ChevronRight, MapPin, Route as RouteIcon, Subtitles} from 'lucide-react';
import {REPO, type Route} from './data';
import {useMovieSound} from './useMovieSound';
import {Buffering, useBuffering} from './Buffering';
import {MoonStop} from './MoonStop';
import {moonCaptionParams,moonMarks,moonTopic} from './moon';
import moonMandarin from '../../docs/moon.vtt';
import moonEnglish from '../../docs/moon.en.vtt';
import mandarin from '../../docs/film.vtt';
import english from '../../docs/film.en.vtt';
import brazilMandarin from '../../docs/brazil.vtt';
import brazilEnglish from '../../docs/brazil.en.vtt';
import iceMandarin from '../../docs/ice.vtt';
import iceEnglish from '../../docs/ice.en.vtt';
import railMandarin from '../../docs/rail.vtt';
import railEnglish from '../../docs/rail.en.vtt';

const feature:[number,string][]=[
  [0,'开场'], [14,'三条支路'], [24,'数据筛选'], [44,'冰岛八站'],
  [54,'路线对比'], [66,'跨越太平洋'], [74,'每天三家']
];
const trailer:[number,string][]=[
  [0,'开场'], [4,'三条支路'], [7,'地球上的店'], [10,'只吃肯德基'],
  [14,'只吃麦当劳'], [18,'两家一起吃'], [22,'跨越太平洋'], [26,'每天三家']
];
const topics={
  poland:'定位波兰的同坐标门店',
  roads:'放大冰岛路网，换条路试试',
  plates:'看三张路线地图', research:'试试三条支路', coverage:'查各市场收录数', game:'挑战冰岛八站',
  kfc:'看肯德基路线', mcd:'看麦当劳路线', both:'看合并路线', pacific:'定位最长跨洋段',
  interlocking:'试着扳动两处开关', editions:'对比重排前后里程',iquitos:'看伊基托斯的门店',
  updates:'查看首批补站', rio:'试试坐标西移 60 米',
  rioKfc:'看肯德基线的商场站', rioBoth:'看合并线的商场站'
};
export type Topic=keyof typeof topics;
export type Movie='moon'|'film'|'vertical'|'brazil'|'rail'|'ice';
const ice:[number,string][]=[
  [0,'极光公路'],[8,'只走一次'],[12,'八个音'],[20,'沿着路开'],[28,'四颗路钉'],[36,'下一桶炸鸡'],
  [42,'又是这个弯'],[48,'换起点'],[59,'两处路口'],[64,'只改末段'],[76,'再靠近点'],[80,'三个出口'],
  [87,'第三家呢'],[92,'天亮以后']
];
const rail:[number,string,Topic][]=[
  [0,'夜发','interlocking'], [8,'两地相距','interlocking'], [16,'八块磁片','interlocking'],
  [24,'左开关','interlocking'], [32,'右开关','interlocking'], [40,'一起换','interlocking'],
  [48,'九段线','interlocking'], [54,'总里程','editions'], [64,'伊基托斯','iquitos'],
  [70,'亚马孙河','iquitos'], [80,'晨行','research']
];
const brazil:[number,string,Topic][]=[
  [0,'小票','rio'], [6,'巴西补站','updates'], [11,'肯德基的绕行','rioKfc'],
  [18,'一座商场','rioBoth'], [30,'两条路线','rio'], [38,'位置偏差','rio']
];
const cuts={
  moon:{marks:moonMarks,title:'从零米到月亮',label:'180 秒正片',poster:'./moon.jpg',subtitles:[moonMandarin,moonEnglish]},
  ice:{marks:ice,title:'只差三十九米',label:'104 秒冰岛篇',poster:'./ice.jpg',subtitles:[iceMandarin,iceEnglish]},
  rail:{marks:rail,title:'两处换线',label:'88 秒换线篇',poster:'./rail.jpg',subtitles:[railMandarin,railEnglish]},
  film:{marks:feature,title:'吃遍全球，要走多远？',label:'84 秒原版',poster:'./cover.jpg',subtitles:[mandarin,english]},
  vertical:{marks:trailer,title:'三条路线，一把尺',label:'36 秒竖屏预告',poster:'./vertical.jpg',subtitles:[]},
  brazil:{marks:brazil,title:'一座商场，两个答案',label:'44 秒巴西篇',poster:'./brazil.jpg',subtitles:[brazilMandarin,brazilEnglish]}
};
const routeTopics: Route[]=['kfc','mcd','both'];

function topic(cut:Movie,t:number):Topic{
  if(cut==='moon')return moonTopic(t);
  if(cut==='ice')return 'roads';
  if(cut==='rail')return rail.filter(([s])=>s<=t).at(-1)![2];
  if(cut==='brazil')return brazil.filter(([s])=>s<=t).at(-1)![2];
  const vertical=cut==='vertical';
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
const moonRelease=REPO+'/releases/download/v1.5.0/';
const iceRelease=REPO+'/releases/download/v1.3.0/';
const railRelease=REPO+'/releases/download/v1.2.0/';
const brazilRelease=REPO+'/releases/download/v1.1.0/';

// The paused mobile player moves two native lines over the film's counters.
// Mirror the active track under the picture. Keep the native track in charge of
// timing, accessibility, picture-in-picture and full-screen playback.
function MoonCaption({movie,language}:{movie:RefObject<HTMLVideoElement|null>;language:string}){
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
  return <div className="moon-caption" lang={language} aria-hidden="true">{caption}</div>
}

export type MovieMark={t:number;lang:string};
export default function Film({cut,explore,mark}:{cut:Movie;explore:(to:Topic,index?:number)=>void;mark:MovieMark}){
  const {marks,title,label,poster,subtitles}=cuts[cut];
  const vertical=cut==='vertical',moon=cut==='moon';
  const src='./'+cut+'.mp4';
  const local=location.protocol==='file:'||['127.0.0.1','localhost','[::1]'].includes(location.hostname);
  const remote=local?{target:'_blank',rel:'noopener'}:{};
  const movie=useRef<HTMLVideoElement>(null);
  useMovieSound(movie);
  const pending=useBuffering(movie);
  const [initial]=useState(mark.t);
  const requested=useRef(initial);
  const [initialLang]=useState(mark.lang);
  const [section,select]=useState(()=>marks.filter(([s])=>s<=initial).length-1);
  const [target,showTopic]=useState<Topic>(()=>topic(cut,initial));
  const [locked,lock]=useState<Topic|null>(null);
  const destination=locked??target;
  const [error,problem]=useState(false);
  const [tracks,setTracks]=useState<string[]>([]);
  const [language,setLanguage]=useState(mark.lang);
  useEffect(()=>{
    if(!subtitles.length)return;
    // Local blob URLs let the atlas load the captions from a file:// ZIP extract.
    const urls=subtitles.map((text,i)=>{
      const level=(cut==='rail'||cut==='ice')?(i===0?86:80):cut==='brazil'?(i===0?86:84):(i===0?85:79);
      const cues=text.replace(/(--> [\d:.]+)/g,'$1 line:'+level+'%');
      return URL.createObjectURL(new Blob([cues],{type:'text/vtt;charset=utf-8'}));
    });
    setTracks(urls);
    return ()=>urls.forEach(url=>URL.revokeObjectURL(url));
  },[subtitles]);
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
    choose(mark.lang);
    list.addEventListener('change',sync);
    return ()=>list.removeEventListener('change',sync);
  },[tracks,mark]);
  // Deep links point to a chapter; ordinary playback never churns the URL.
  useEffect(()=>{
    if(!moon||!/^https?:$/.test(location.protocol))return;
    const u=new URL(location.href);
    if(u.searchParams.get('view')!=='moon')return;
    moonCaptionParams(u.searchParams,language);
    if(u.href!==location.href)history.replaceState(null,'',u);
  },[moon,language]);
  function choose(value:string){
    if(!movie.current)return;
    for(const track of Array.from(movie.current.textTracks)){
      track.mode=track.language===value?'showing':'disabled';
    }
    mark.lang=value;setLanguage(value);
  }
  const info=useRef<HTMLDivElement>(null);
  // Only scroll an independently scrolling chapter rail, and only upon
  // opening or changing layout. Let people browse while the film plays.
  useLayoutEffect(()=>{
    if(!moon)return;
    const rail=info.current!;
    let width=-1;
    const observer=new ResizeObserver(([entry])=>{
      if(width===entry.contentRect.width)return;
      width=entry.contentRect.width;
      if(!width||rail.scrollHeight<=rail.clientHeight)return;
      const current=rail.querySelector('button[aria-pressed="true"]');
      if(!current)return;
      const box=rail.getBoundingClientRect(),item=current.getBoundingClientRect();
      if(item.top<box.top||item.bottom>box.bottom)
        rail.scrollTop+=(item.top+item.bottom-box.top-box.bottom)/2;
    });
    observer.observe(rail);
    return ()=>observer.disconnect();
  },[moon]);
  function syncPosition(el:HTMLVideoElement){
    const t=el.currentTime;
    mark.t=el.ended?0:t;
    select(marks.filter(([s])=>s<=t).length-1);
    showTopic(topic(cut,t));
  }
  function go(t:number){
    const el=movie.current;
    if(!el||error)return;
    if(moon&&/^https?:$/.test(location.protocol)){
      const u=new URL(location.href);
      if(t)u.searchParams.set('t',String(t));else u.searchParams.delete('t');
      history.replaceState(null,'',u);
    }
    // A portrait viewer may have scrolled past the entire player. The
    // separate landscape chapter rail has its own scroll position.
    const inside=el.closest<HTMLElement>('.inside');
    if(inside&&inside.scrollTop>0){
      inside.scrollTop=0;
      el.focus({preventScroll:true});
    }
    requested.current=t;
    el.currentTime=t;
    // Make the chapter action available even while its media range is buffering.
    syncPosition(el);
    void el.play().catch(()=>{ /* Browser playback controls remain available. */ });
  }
  return <>
    <div className="movie-screen">
    <video ref={movie} src={src} aria-label={title+'，'+label} controls autoPlay playsInline
      preload="metadata" poster={poster} onError={()=>problem(true)}
      onLoadedMetadata={e=>{
        if(requested.current>0)e.currentTarget.currentTime=requested.current;
        requested.current=0;
        if(!vertical)choose(mark.lang);
      }}
      onEnded={()=>{mark.t=0}}
      onSeeking={e=>syncPosition(e.currentTarget)}
      onTimeUpdate={e=>syncPosition(e.currentTarget)}>
      {tracks[0]&&<track kind="subtitles" src={tracks[0]} srcLang="zh" label="简体中文" default={initialLang==='zh'}/>}
      {tracks[1]&&<track kind="subtitles" src={tracks[1]} srcLang="en" label="English" default={initialLang==='en'}/>}
    </video>
    {moon&&!!tracks.length&&!!language&&!error&&<MoonCaption movie={movie} language={language}/>}
    <Buffering pending={pending}/>
    </div>
    <div className="film-info" ref={info}>
      <div className="film-tools">
        <h3>{title}{moon&&<small>复核版 · 66,415 站</small>}</h3>
        {!error&&<>
          {!vertical&&<label><Subtitles/><select value={language} onChange={e=>choose(e.currentTarget.value)} aria-label="字幕语言">
            <option value="zh">简体中文</option><option value="en">English</option><option value="">关闭字幕</option>
          </select></label>}
          {moon&&
            <MoonStop movie={movie} pending={pending!==null} locate={(route,index,t)=>{
              mark.t=t+.001;
              explore(route,index);
            }}/>}
          <button className="scene-link" onPointerEnter={e=>{if(e.pointerType==='mouse')lock(target)}}
            onPointerLeave={e=>{if(!e.currentTarget.matches(':focus-visible'))lock(null)}}
            onFocus={e=>{if(e.currentTarget.matches(':focus-visible'))lock(target)}}
            onBlur={()=>lock(null)}
            onClick={()=>{
              const el=movie.current!;
              mark.t=el.ended?0:el.currentTime;
              el.pause();
              explore(destination);
            }}>{moon&&routeTopics.some(k=>k===destination)?<RouteIcon/>:<MapPin/>}{topics[destination]}<ChevronRight/></button>
        </>}
      </div>
      {error?<p>当前浏览器无法加载影片，可下载后观看。</p>:
        <div className="chapters" role="group" aria-label="影片章节">
          {moon&&<div className="chapter-order"><strong>影片章节</strong>
            <em>{String(section+1).padStart(2,'0')} / {marks.length}</em></div>}
          {marks.map(([s,name],i)=><button key={name}
            aria-label={Math.floor(s/60)+' 分 '+s%60+' 秒，'+name} aria-pressed={i===section} onClick={()=>go(s)}>
            <em>{time(s)}</em>{name}{moon&&i>=5&&i<=7&&<i className={'ticket-mark mark-'+routeTopics[i-5]} aria-hidden/>}</button>)}
        </div>}
      {moon?<div className="moon-files">
        <div className="actions">
          <a className="action" {...remote} href={moonRelease+'one-way-feast-moon-4k-zh.mp4'}><ArrowDownToLine/>4K 中文字幕</a>
          <a className="soft" {...remote} href={moonRelease+'one-way-feast-moon-4k.mp4'}>4K 双音轨<ArrowDownToLine/></a>
          <a className="soft" href={src} download="one-way-feast-moon-web.mp4">1080p<ArrowDownToLine/></a>
          <a className="soft" {...remote} href={moonRelease+'feast-moon.zip'}>Blender 工程与原声<ArrowDownToLine/></a>
        </div>
        <p className="fine">原创配乐《月亮邮差》 · 合成普通话旁白　<a href="./moon.vtt" download="one-way-feast-moon-web.zh.vtt">中文字幕</a>　<a href="./moon.en.vtt" download="one-way-feast-moon-web.en.vtt">English subtitles</a>　{local?<span>下载 4K 和工程需联网</span>:<a href={REPO+'/releases/download/v1.7.1/feast-offline.zip'}>离线地图与十部影片</a>}</p>
        <p className="fine">本片沿用拍摄时的站序。首页的补漏版已重排路线。球面短弧只估算距离，行车请另查道路。</p>
      </div>:vertical?<><div className="actions">
        <a className="action" href={src} download="One-Way-Feast-Vertical.mp4"><ArrowDownToLine/>下载竖屏预告</a>
        <a className="soft" href={release+'feast-soundtrack.zip'}>原声与分轨<ArrowDownToLine/></a>
      </div>
      <p className="fine">三个餐点转台共用一把里程尺，一圈是 70 万公里。竖版由原创配乐《子午线》和拟音串联，无旁白。</p></>:cut==='ice'?<>
      <div className="actions">
        <a className="action" href={src} download="One-Way-Feast-Ice.mp4"><ArrowDownToLine/>下载冰岛篇</a>
        <a className="soft" href={iceRelease+'one-way-feast-ice-4k-zh.mp4'}>4K 中文字幕<ArrowDownToLine/></a>
        <a className="soft" href={iceRelease+'one-way-feast-ice-4k.mp4'}>4K 双音轨<ArrowDownToLine/></a>
        <a className="soft" href={iceRelease+'feast-ice.zip'}>Blender 工程与原声<ArrowDownToLine/></a>
      </div>
      <p className="fine">原创配乐《晨星下的八个音》 · 合成普通话旁白。极光公路为创作场景。街道实验限冰岛西南八店、采样路网及指定接入点。字幕下载　<a href="./ice.vtt" download>简体中文</a>　<a href="./ice.en.vtt" download>English</a></p>
      </>:cut==='rail'?<>
      <div className="actions">
        <a className="action" href={src} download="One-Way-Feast-Rail.mp4"><ArrowDownToLine/>下载换线篇</a>
        <a className="soft" href={railRelease+'one-way-feast-rail-4k-zh.mp4'}>4K 中文字幕<ArrowDownToLine/></a>
        <a className="soft" href={railRelease+'one-way-feast-rail-4k.mp4'}>4K 双音轨<ArrowDownToLine/></a>
        <a className="soft" href={railRelease+'feast-rail.zip'}>Blender 工程与原声<ArrowDownToLine/></a>
      </div>
      <p className="fine">原创配乐《灯阵》 · 合成普通话旁白。调度台展示补站版的 24,159 个肯德基点，里程表比较同一批点重新排序前后，秘鲁案例取自扩展版。字幕下载　<a href="./rail.vtt" download>简体中文</a>　<a href="./rail.en.vtt" download>English</a></p>
      </>:cut==='brazil'?<>
      <div className="actions">
        <a className="action" href={src} download="One-Way-Feast-Brazil.mp4"><ArrowDownToLine/>下载巴西篇</a>
        <a className="soft" href={brazilRelease+'one-way-feast-brazil-4k.mp4'}>4K 巴西篇<ArrowDownToLine/></a>
        <a className="soft" href={brazilRelease+'feast-brazil.zip'}>Blender 工程与原声<ArrowDownToLine/></a>
      </div>
      <p className="fine">合成普通话旁白。保留原站序，按坐标计算球面增程。商场内部为示意，实际步行距离未知。字幕下载　<a href="./brazil.vtt" download>简体中文</a>　<a href="./brazil.en.vtt" download>English</a></p>
      </>:<>
      <div className="actions">
        <a className="action" href={src} download="One-Way-Feast.mp4"><ArrowDownToLine/>下载短片</a>
        <a className="soft" href={release+'one-way-feast-4k.mp4'}>4K 中文字幕<ArrowDownToLine/></a>
        <a className="soft" href={release+'one-way-feast-4k-clean.mp4'}>4K 双音轨<ArrowDownToLine/></a>
        <a className="soft" target="_blank" rel="noreferrer" href={REPO+'/releases/latest'}>Blender 场景与原声<ArrowUpRight/></a>
      </div>
      <p className="fine">原创三维动画、配乐与拟音 · 合成普通话旁白。双音轨版可切换纯配乐与拟音。字幕下载　<a href="./film.vtt" download>简体中文</a>　<a href="./film.en.vtt" download>English</a></p>
      </>}
    </div>
  </>;
}
