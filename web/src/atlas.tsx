import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Dialog } from '@base-ui/react/dialog';
import { ArrowDownToLine, ArrowRight, ArrowUpRight, BookOpen, ChevronRight, CircleHelp, CirclePlay, Database, Map as Chart, Flag, Globe2, Moon, Pause, Play, RotateCcw, Search, SkipBack, SkipForward, Sun, X } from 'lucide-react';
import { type Data, type Route, type Stop, sources, names, fmt, unpack, totals, fromIndex, REPO, downloadRoute, locationName, normalize } from './data';
import {Globe,type Orbit} from './Globe';
import Film, {type Movie,type Topic,time} from './Film';
import RouteFilm from './RouteFilm';
import {fps, initialCut, newMark} from './flight';
import {VideoLibrary} from './VideoLibrary';
import {LayoutGrid} from 'lucide-react';
import {Plates} from './Plates';
import { Puzzle, Research, Coverage } from './Experiments';
import {Rio} from './Rio';
import {mallIndex,type MallRoute} from './iguatemi';
import {ChinaDirectory} from './ChinaDirectory';
import {Notices} from './Notices';
import {Changes} from './SwitchBudget';
import {Updates} from './Updates';
import {Roads} from './Roads';
import {modes,type Rule} from './roadSurvey';
import {Questions} from './Questions';
import {doubts} from './data';
import {Interlocking} from './Interlocking';
import {Editions} from './Editions';
import {type Edition, editionNames} from './data';
import {firstEdition,routeFor,update} from './additions';
import burger from './burger.webp';
import bucket from './bucket.webp';
import './style.css';

const panels={roads:'冰岛八站 · 一条路',ice:'单程食旅',questions:'这站，要不要去？',watch:'放映厅',rail:'单程食旅',interlocking:'两处换线',editions:'四份站序，差在哪儿？',directory:'内地肯德基 · 区域目录',plates:'路线地图集',research:'能不能一次走完？',changes:'换多少次品牌？',updates:'多一家店，要绕多远？',coverage:'数据收录与缺口',game:'冰岛八站挑战',film:'单程食旅',vertical:'单程食旅',flight:'单程食旅',brazil:'单程食旅',search:'找一家门店',stop:'门店详情',rio:'一座商场，两个答案',notices:'麦当劳 · 中国内地公示'};
type Panel=keyof typeof panels;
const isMovie=(p:Panel|null):p is Movie=>p==='film'||p==='vertical'||p==='brazil'||p==='rail'||p==='ice';
const isFilm=(p:Panel|null)=>isMovie(p)||p==='flight';
const types:Route[]=['both','mcd','kfc'];
const crossings={
  both:{ocean:'太平洋',places:['夏威夷','塔希提岛'],title:'从夏威夷到塔希提岛'},
  kfc:{ocean:'太平洋',places:['夏威夷','加利福尼亚'],title:'从夏威夷到加利福尼亚'},
  mcd:{ocean:'大西洋',places:['巴西','南非'],title:'从巴西到南非'}
} as const;
const entry=new URLSearchParams(location.search);
const firstPanel=()=>{
  const v=entry.get('view');
  return v && Object.hasOwn(panels,v) ? v as Panel : null;
};
const item=(s:Stop)=>s.address||s.name||s.id;
const friendly=(s:Stop)=>s.city||s.region||s.country;
const region=(s:Stop)=>s.cc==='US'&&['HI','Hawaii'].includes(s.region)?'夏威夷':
  s.cc==='NZ'?'新西兰':s.cc==='MU'?'毛里求斯':s.cc==='PF'?'法属波利尼西亚':friendly(s);
const km=(d:number)=>d<1?fmt(d*1000)+' 米':fmt(d,d<10?2:1)+' 公里';

function Mark(){
  return <svg viewBox="0 0 62 62" fill="none" aria-hidden="true" stroke="currentColor" strokeWidth="3.4" strokeLinecap="round">
    <circle cx="31" cy="31" r="23"/><path d="M23 16v9q0 5 6 5t6-5v-9m-6 0v27m-8-1c5 5 17 2 22-5"/>
    <path d="M8 39c-8 2-6 12 11 9 16-2 45-20 39-28l-5-1"/></svg>
}
function Git(){
  return <svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><path d="M12 .7a11.5 11.5 0 0 0-3.64 22.4c.58.1.78-.25.78-.55v-2.16c-3.2.7-3.87-1.35-3.87-1.35-.52-1.33-1.28-1.68-1.28-1.68-1.04-.72.08-.7.08-.7 1.15.08 1.76 1.19 1.76 1.19 1.03 1.76 2.7 1.25 3.36.95.1-.74.4-1.25.73-1.54-2.56-.29-5.25-1.28-5.25-5.69 0-1.26.45-2.29 1.18-3.1-.12-.29-.51-1.46.11-3.04 0 0 .96-.31 3.16 1.18a11.12 11.12 0 0 1 5.76 0c2.2-1.49 3.16-1.18 3.16-1.18.63 1.58.23 2.75.12 3.04.74.81 1.18 1.84 1.18 3.1 0 4.42-2.7 5.39-5.26 5.67.41.36.78 1.06.78 2.15v3.16c0 .3.2.66.79.55A11.5 11.5 0 0 0 12 .7Z"/></svg>;
}

function Scope({which,onChoose}:{which:Route;onChoose:(key:Route)=>void}){
  return <div className="scope" role="group" aria-label="选择品牌">
    {types.map(k=><button data-brand={k} className={k+' '+(k===which?'chosen':'')} key={k} aria-pressed={k===which} onClick={()=>onChoose(k)}>
      {k==='both'?<Globe2/>:<img src={k==='mcd'?burger:bucket} alt=""/>}
      {names[k]}
    </button>)}
  </div>
}

type SearchProps={seq:Stop[];at:number;choose:(i:number)=>void;start:(i:number)=>void};
function StoreSearch({seq,at,choose,start}:SearchProps){
  const [term,setTerm]=useState('');
  const matches=useMemo(()=>{
    const q=normalize(term).trim();
    if(!q)return [...new Set([at,0,seq.length-1,...Array.from({length:8},(_,i)=>Math.min(at+i+1,seq.length-1))])];
    if(/^#\d+$/.test(q)){const x=Number(q.slice(1));return x<=seq.length&&x>0?[x-1]:[]}
    const parts=q.split(/\s+/),items=[];
    for(let i=0;i<seq.length;i++){
      if(parts.every(p=>seq[i].search.includes(p)))items.push(i);
      if(items.length>=80)break;
    }
    return items;
  },[term,seq,at]);
  return <>
    <label className="searchbox"><Search/><input placeholder="城市、地址、门店 ID 或 #站序" aria-label="搜索城市或门店"
      value={term} autoFocus onChange={e=>setTerm(e.target.value)} onKeyDown={e=>{
        if(e.key==='Enter'&&!e.nativeEvent.isComposing&&matches.length)choose(matches[0]);
      }}/>{term&&<button aria-label="清空搜索" onClick={()=>setTerm('')}><X/></button>}</label>
    <p className="fine">{!term?'当前站、起终点和途经点':matches.length>=80?'显示前 80 项，请输入更多关键词缩小范围':'找到 '+matches.length+' 项'} · 当前路线含 25 公里内参考地名</p>
    <div className="result-list">
      {matches.map(i=>{
        const s=seq[i];
        return <div key={s.id}>
          <button className="result-row" onClick={()=>choose(i)}>
            <img src={s.brand==='mcd'?burger:bucket} alt=""/><div><span><em>#{fmt(i+1)}</em> {names[s.brand]} · {locationName(s)}</span>
              <strong>{item(s)}</strong></div></button>
          <button className="origin" onClick={()=>start(i)} title={'从 '+item(s)+' 出发'}>从这出发<ArrowRight/></button>
        </div>;
      })}
      {!matches.length&&<p>试试所在国家、当地文字的地址或门店编号。部分门店没有城市名。</p>}
    </div>
  </>;
}

function StoreInfo({seq,acc,at,setStart,go,links,extra,review}:{review:()=>void;extra:Data['editions']['extra'];links:Data['links'];seq:Stop[];acc:Float64Array;at:number;setStart:()=>void;go:(i:number)=>void}) {
  const s=seq[at];
  const link=links[s.brand+'/'+s.cc];
  const clue=doubts.get(s.id);
  const added=extra.find(q=>q.id===s.id);
  const fresh=added||update.extra.find(q=>q.id===s.id);
  const cautions:Record<string,string>={
    'k-c8efa75dbfb72':'旧地址写着 Premium Plaza，坐标落在 El Tesoro 商场内。两处相距约 3.7 公里，请以现场核对为准。',
    'k-ac1d7fca82ca3':'与 k-5d3dc7e4f9805 同属 Santafé 商场，铺号相似，暂不能排除重复。',
    'k-5d3dc7e4f9805':'与 k-ac1d7fca82ca3 同属 Santafé 商场，铺号相似，暂不能排除重复。'
  };
  const flags:Record<string,string>={question:'标注存疑',expanded:'扩展版增补',building:'建筑参考点',added:'首批补站',single:'单一来源',near:'附近有同品牌门店',displaced:'来源间有位置偏差',coast:'海岸附近',inferred:'按坐标补全地区',check:'建议核实营业状态',restricted:'准入受限',corrected:'有来源记录经位置校正'};
  const prev=seq[at-1],next=seq[at+1];
  return <div className="store-detail">
    <div className="detail-id"><img src={s.brand==='mcd'?burger:bucket} alt=""/><div><span className="kicker">{names[s.brand]} &nbsp; / &nbsp; #{fmt(at+1)}</span>
    <h3>{locationName(s)}</h3></div></div>
    <p><strong>{item(s)}</strong>{s.name&&s.name!==item(s)&&<><br/>{s.name}</>}</p>
    {clue&&<div className="land-warning"><strong>记录存疑 · {clue.tag}</strong><p>{clue.info}</p>
      <button onClick={review}>跳过这站，看看里程差多少<ChevronRight/></button></div>}
    <dl><dt>到达时累计</dt><dd>{km(acc[at])}</dd>
      <dt>纬度，经度</dt><dd>{s.lat.toFixed(6)}, {s.lon.toFixed(6)}</dd>
      {s.nearby&&<><dt>参考地名</dt><dd>距 {s.nearby[0]} 的地图标记约 {fmt(s.nearby[2],1)} 公里</dd></>}
      <dt>门店 ID</dt><dd>{s.id}</dd>
      {s.ref&&<><dt>来源编号</dt><dd>{s.ref}</dd></>}
      <dt>数据来源</dt><dd>{s.source.split('|').map(k=>sources[k]||k).join(' · ')}</dd>
      {s.flags&&<><dt>核对提示</dt><dd>{s.flags.split('|').map(k=>flags[k]).join(' · ')}</dd></>}
    </dl>
    {cautions[s.id]&&<p>{cautions[s.id]}</p>}
    {added?.precision==='building'&&<p>只定位到建筑范围。标记取楼宇中心，距最远的外轮廓点约 {fmt(+added.radius_m)} 米，柜台和入口位置待核。</p>}
    {fresh&&<p className="fine">{fresh.evidence.replace(/。$/,'')}。<a href={fresh.url} target="_blank" rel="noreferrer">{fresh.basis} ↗</a></p>}
    <div className="neighbors">{[prev,next].map((n,k)=>n?<button key={n.id} onClick={()=>go(at+(k?1:-1))}>
      <span>{k?'下一站':'上一站'} · {km(k?acc[at+1]-acc[at]:acc[at]-acc[at-1])}</span><strong>{names[n.brand]} · {friendly(n)}</strong><small>{item(n)}</small></button>:<span key={k}>{k?'已到终点':'这是起点'}</span>)}</div>
    <div className="actions">
      <button className="action" onClick={setStart} disabled={at===0}><Flag/>从这家出发</button>
      <a className="soft" href={'https://www.openstreetmap.org/?mlat='+s.lat+'&mlon='+s.lon+'#map=18/'+s.lat+'/'+s.lon} target="_blank" rel="noreferrer">周边地图<ArrowUpRight/></a>
    </div>
    {link&&<p className="fine"><a target="_blank" rel="noreferrer" href={link[1]}>{link[0]==='brand'?'查看当地品牌资料':'查询当地门店'} ↗</a>　{link[2]}</p>}
    <p className="fine">更改起点会在本地重排所有站点。点位为历史快照，出发前还需确认营业状态及可进入性。</p>
  </div>;
}

function Terrain({acc,at,seek}:{acc:Float64Array;at:number;seek:(i:number)=>void}){
  const bars=useMemo(()=>{
    const steps=192,values=new Float32Array(steps);
    for(let i=1;i<acc.length;i++){
      const n=Math.floor(i*steps/acc.length);
      values[n]=Math.max(values[n],Math.log(1+acc[i]-acc[i-1]));
    }
    const high=Math.max(...values,1);
    return Array.from(values,x=>Math.min(100,8+92*(x/high)**2));
  },[acc]);
  return <div className="terrain">
    <div className="ticks" aria-hidden="true">{bars.map((h,i)=><i key={i} style={{height:h+'%'}} className={i/bars.length<=at/(acc.length-1)?'done':''}/>)}</div>
    <input type="range" min="1" max={acc.length} value={at+1} aria-label="选择路线站点" aria-valuetext={'第 '+(at+1)+' 站'} onChange={e=>seek(e.currentTarget.valueAsNumber-1)} />
    <div className="hair" style={{left:100*at/(acc.length-1)+'%'}}/>
  </div>
}

function App({data}:{data:Data}){
  const [which,setWhich]=useState<Route>(()=>{
    const b=entry.get('route');
    return b==='kfc'||b==='mcd'?b:'both';
  });
  const [version,setVersion]=useState(()=>firstEdition(entry));
  const extended=version!=='film';
  const stats=data.editions.stats[version].routes[which];
  const base=useMemo(()=>routeFor(data,which,version),[which,data,version]);
  const [offset,setOffset]=useState(()=>{
    const from=entry.get('from');
    return from?Math.max(0,base.findIndex(s=>s.id===from)):0;
  });
  const seq=useMemo(()=>offset?fromIndex(base,offset):base,[base,offset]);
  const [leg,setLeg]=useState(()=>!offset&&entry.get('view')==='leg');
  const [at,setAt]=useState(()=>{
    if(leg)return stats.top_legs[0].seq-1;
    const stop=entry.get('stop');
    return stop?Math.max(0,seq.findIndex(s=>s.id===stop)):0;
  });
  const [tab,setTab]=useState<Panel|null>(firstPanel);
  const [rule,roadRule]=useState<Rule>(()=>modes.find(k=>k===entry.get('rule'))||'strict');
  const movies=useRef({ice:{t:0,lang:'zh'},film:{t:0,lang:'zh'},vertical:{t:0,lang:''},brazil:{t:0,lang:'zh'},rail:{t:0,lang:'zh'}});
  const [cut,setCut]=useState<Route>(()=>initialCut(entry,which));
  const flightMarks=useRef({kfc:newMark(),mcd:newMark(),both:newMark()});
  const [resume,setResume]=useState<Movie|'flight'|null>(null);
  const resumeLabel=resume?'继续看 · '+time(resume==='flight'?flightMarks.current[cut].frame/fps:movies.current[resume].t):'';
  const [active,setActive]=useState(!!offset || tab==='stop' || at!==0);
  const [dark,setDark]=useState(()=>{try{return localStorage.getItem('feast-theme-v2')==='dark'}catch{return false}});
  const [playing,setPlaying]=useState(false);
  const [speed,setSpeed]=useState(60);
  const orbit=useRef<Orbit|null>(null);
  const acc=useMemo(()=>totals(seq),[seq]);
  const n=seq.length,total=acc[n-1],first=seq[0],last=seq[n-1];
  const current=seq[at];
  const custom=!!offset;
  const startRef=useRef(active&&!leg);
  // Keep shareable links stable even while playing thousands of stops.
  const stopId=tab==='stop'?current.id:'';
  useEffect(()=>{
    if(!/^https?:$/.test(location.protocol))return;
    const url=new URL(location.href);
    const values={route:which==='both'?'':which,from:custom?first.id:'',view:tab??(leg?'leg':''),stop:stopId,cut:tab==='flight'?cut:'',edition:version,rule:tab==='roads'?rule:''};
    for(const [key,value] of Object.entries(values)){
      if(value)url.searchParams.set(key,value);else url.searchParams.delete(key);
    }
    if(url.href!==location.href)history.replaceState(null,'',url);
  },[which,custom,first.id,tab,stopId,leg,cut,version,rule]);
  const gap=custom?Math.ceil((total/stats.lower_km-1)*1e4)/100:stats.gap_ceiling_pct;
  useLayoutEffect(()=>{
    document.documentElement.dataset.theme=dark?'dark':'light';
    document.querySelector('meta[name=theme-color]')?.setAttribute('content',dark?'#191818':'#fffdf8');
    try{localStorage.setItem('feast-theme-v2',dark?'dark':'light')}catch{}
  },[dark]);
  useLayoutEffect(()=>{document.documentElement.dataset.route=which},[which]);
  useEffect(()=>{
    const len=stats.distance_km;
    if(Math.abs(len-totals(base).at(-1)!)>.0001)throw Error('Route length mismatch');
  },[base,stats]);
  function panel(name:Panel){
    if(isFilm(name)){
      if(!isFilm(tab)&&name!=='flight')setCut(which);
      setResume(null);
    }
    setPlaying(false);setTab(name);
  }
  function locateFlight(index:number){
    setResume('flight');
    // Frame and landmark indices both refer to the published order, never a custom start.
    if(which===cut&&!custom&&!extended){seek(index,true,2.4);return}
    startRef.current=true;
    setVersion('film');
    setPlaying(false);setLeg(false);setWhich(cut);setOffset(0);
    setAt(index);setActive(true);setTab('stop');
  }
  function crossing(b:Route,v:Edition=version){
    setVersion(v);
    startRef.current=false;
    setPlaying(false);setWhich(b);setOffset(0);setTab(null);
    setAt(data.editions.stats[v].routes[b].top_legs[0].seq-1);setActive(true);setLeg(true);
  }
  function explore(t:Topic){
    if(t==='roads'&&tab==='ice'){
      const t0=movies.current.ice.t;
      roadRule(t0<12?'strict':t0<20?'sphere':t0<48?'baseline':t0<64?'strict':t0<76?'detour':t0<92?'near':'strict');
    }
    if(isMovie(tab)&&(tab==='ice'||tab==='rail'||tab==='brazil'||movies.current[tab].t>0))setResume(tab);
    if(t==='pacific'){
      crossing('both','film');
    }else if(t==='iquitos'){
      const i=routeFor(data,'kfc','record').findIndex(s=>s.id==='add-5be4f7b9443a0');
      if(i>=0)chooseVersion('kfc','record',i);
      else panel('editions');
    }else if(t==='rioKfc'||t==='rioBoth'){
      locateMall(t==='rioKfc'?'kfc':'both');
    }else if(t==='kfc'||t==='mcd'||t==='both'){
      setVersion('film');switchTo(t);setTab(null);
    }else panel(t);
  }
  function seek(i:number,detail=false,z?:number){
    setLeg(false);setPlaying(false);i=Math.max(0,Math.min(n-1,i));
    setActive(true);setAt(i);orbit.current?.focus(i,z);
    if(detail)setTab('stop');
  }
  function switchTo(b:Route){
    setLeg(false);setWhich(b);setOffset(0);setAt(0);setActive(false);setPlaying(false);
    startRef.current=false;orbit.current?.reset();
  }
  function edition(b:Route,on:boolean,i?:number){
    chooseVersion(b,on?'plus':'film',i);
  }
  function chooseVersion(b:Route,v:Edition,i?:number){
    const same=which===b && version===v && !custom;
    // A detour from a film through the mall study or supplement keeps its bookmark.
    setVersion(v);switchTo(b);
    if(i==null){setTab(null);return}
    if(same)seek(i,true,2.4);
    else{startRef.current=true;setAt(i);setActive(true);setTab('stop')}
  }
  function locateMall(route:MallRoute){
    edition(route,true,mallIndex(route));
  }
  function start(i:number){
    const k=base.indexOf(seq[i]);
    startRef.current=true;
    setLeg(false);setOffset(k);setAt(0);setActive(true);setPlaying(false);setTab(null);
    if(k===offset){startRef.current=false;orbit.current?.focus(0,1.2)}
  }
  useLayoutEffect(()=>{
    if(startRef.current){
      orbit.current?.focus(at,tab==='stop'?2.4:1.3);startRef.current=false;
    }
  },[seq]);
  function play(){
    setLeg(false);
    if(playing){setPlaying(false);return}
    const i=at===n-1?0:at;
    setActive(true);setAt(i);setPlaying(true);orbit.current?.focus(i,1.12);
  }
  const atRef=useRef(at);atRef.current=at;
  useEffect(()=>{
    if(!playing)return;
    const index=atRef.current, base=performance.now()+(index===0?620:0);
    const id=setInterval(()=>{
      const next=Math.min(n-1,index+Math.floor(Math.max(0,performance.now()-base)*speed/1000));
      if(next!==atRef.current){setAt(next);orbit.current?.focus(next)}
      if(next>=n-1)setPlaying(false);
    },80);
    return ()=>clearInterval(id);
  },[playing,n,speed]);
  useEffect(()=>{
    const key=(e:KeyboardEvent)=>{
      if(tab||e.metaKey||e.ctrlKey||e.altKey||e.target instanceof HTMLInputElement||e.target instanceof HTMLSelectElement)return;
      if(e.key==='/'){e.preventDefault();panel('search')}
      else if(e.key==='ArrowRight'){e.preventDefault();seek(at+1)}
      else if(e.key==='ArrowLeft'){e.preventDefault();seek(at-1)}
      else if(e.key===' '&&!(e.target instanceof HTMLButtonElement)){e.preventDefault();play()}
    };
    document.addEventListener('keydown',key);
    return ()=>document.removeEventListener('keydown',key);
  });
  return <main className="atlas">
    <div className="stars" aria-hidden="true"/>
    <header>
      <button className="brand" aria-label="单程食旅，返回总览" onClick={()=>{setResume(null);chooseVersion('both','record')}}><Mark/>
        <span>单程食旅<small>ONE WAY FEAST</small></span>
      </button>
      <nav>
        <button aria-label="搜索门店" className="find" onClick={()=>panel('search')}><Search/><span>搜索门店</span><kbd>/</kbd></button>
        <button onClick={()=>panel(resume||'watch')} aria-label={resumeLabel||'观看短片'}
          className={resume?'resume-link':'watch-link'}><CirclePlay/><span>{resumeLabel||'看短片'}</span></button>
        <button onClick={()=>panel('plates')} aria-label="路线地图集"><Chart/><span>地图集</span></button>
        <button onClick={()=>panel('game')} className="game-link">八站挑战</button>
        <button onClick={()=>panel('research')} aria-label="查看研究方法"><BookOpen/><span>研究</span></button>
        <button onClick={()=>panel('coverage')} aria-label="查看收录数据"><Database/><span>数据</span></button>
        <span className="divider"/>
        <button aria-label={dark?'浅色主题':'深色主题'} title={dark?'浅色主题':'深色主题'} onClick={()=>setDark(!dark)}>{dark?<Sun/>:<Moon/>}</button>
        <a href={REPO} target="_blank" rel="noreferrer" aria-label="GitHub 项目" title="GitHub"><Git/></a>
      </nav>
    </header>
    <div className="main-stage">
      <section className="story">
        {leg?<>
          <div className="kicker"><i/> 最长一段 <span>/</span> {fmt(at)} — {fmt(at+1)}</div>
          <h1>跨越<br/><span>{crossings[which].ocean}</span></h1>
          <p className="tagline">{crossings[which].title}，球面最短弧。</p>
          <Scope which={which} onChoose={crossing}/>
          <div className="measure">
            <div className="headline-number">{fmt(stats.top_legs[0].km)}<span>公里</span></div>
            <div className="sub">第 {fmt(at)} 站 → 第 {fmt(at+1)} 站</div>
            <button className="bound-link" onClick={()=>seek(at,true,2.4)}>查看第 {fmt(at+1)} 站<ChevronRight/></button>
          </div>
          <div className="ends crossing-ends">
            <button className="restore" onClick={()=>switchTo(which)}><RotateCcw/>回到全程</button>
            {resume&&<button className="restore resume-link" onClick={()=>panel(resume)}><CirclePlay/>{resumeLabel}</button>}
          </div>
        </>:<>
        <div className="kicker"><i/> 全球门店地图 <span>/</span> 2026.12 <button className="new-stops" onClick={()=>panel('editions')}>{editionNames[version]} · 切换<ChevronRight/></button></div>
        <h1>吃遍全球，<br/><span>要走多远？</span></h1>
        <p className="tagline">从一家店出发，每店只去一次，不回起点。</p>
        <Scope which={which} onChoose={switchTo}/>
        <div className="measure">
          <div className="headline-number">{fmt(total)}<span>公里</span><em>约绕地球 {fmt(total/(2*Math.PI*6371.0088),1)} 圈</em></div>
          <div className="sub"><button onClick={()=>panel('editions')}>{fmt(n)} 个点 · {fmt(stats.areas)} 个国家和地区 <ChevronRight/></button></div>
          <button className="bound-link" onClick={()=>panel('research')}>
            <span>{custom?'自选起点':editionNames[version]+' · 球面距离'} · 差距上限 {fmt(gap,2)}%</span><CircleHelp/>
          </button>
        </div>
        <div className="ends">
          <button onClick={()=>seek(0,true,2)} title={item(first)}><i/>{custom?friendly(first):region(first)}</button>
          <ArrowRight/>
          <button onClick={()=>seek(n-1,true,2)} title={item(last)}><i/>{custom?friendly(last):region(last)}</button>
          {custom?<button className="restore" onClick={()=>switchTo(which)}><RotateCcw/>还原</button>:
            <button className="restore longest" onClick={()=>crossing(which)}>最长一段<ChevronRight/></button>}
        </div>
        </>}
      </section>
      <Globe seq={seq} start={region(first)} at={at} dark={dark} orbit={orbit} leg={leg?crossings[which].places:undefined}
        onSelect={i=>seek(i,true,-1)} onDrag={()=>{setLeg(false);setPlaying(false);setActive(false)}} active={active}/>
      <div className="legend" role="group" aria-label="路线按下一站的品牌标记">
        {which!=='kfc'&&<span><i/> 麦当劳<span className="shape-note">，圆点实线</span></span>}{which!=='mcd'&&<span className="kfc"><i/> 肯德基<span className="shape-note">，方点虚线</span></span>}
      </div>
    </div>
    <section className="player" aria-label="路线播放器">
      <div className="transport">
        <button aria-label="上一站" onClick={()=>seek(at-1)} disabled={at===0}><SkipBack/></button>
        <button className="play" aria-label={playing?'暂停路线':'播放路线'} onClick={play}>{playing?<Pause/>:<Play/>}</button>
        <button aria-label="下一站" onClick={()=>seek(at+1)} disabled={at===n-1}><SkipForward/></button>
      </div>
      <button className="station" onClick={()=>seek(at,true,2.4)} title="查看当前站">
        <img src={current.brand==='mcd'?burger:bucket} alt=""/>
        <span><em>{at===0?'起点':at===n-1?'终点':'第 '+fmt(at+1)+' 站'} · {names[current.brand]}</em><strong>{leg?[crossings[which].places[1],current.city].filter(Boolean).join(' · '):locationName(current)}</strong></span><ChevronRight/>
      </button>
      <div className="track">
        <div><span><strong>{fmt(at+1)}</strong> / {fmt(n)} 站</span>
          <span>累计 {fmt(acc[at],acc[at]>0&&acc[at]<10?2:0)} km</span></div>
        <Terrain acc={acc} at={at} seek={i=>seek(i)}/>
      </div>
      <div className="utility">
        <select aria-label="播放速度" value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{[1,10,60,300,1000].map(x=><option key={x} value={x}>{x} 站/秒</option>)}</select>
        <button className="download" aria-label="导出当前路线 CSV 压缩包" title="下载逐站 CSV 与来源许可（ZIP）" onClick={()=>downloadRoute(seq,acc,which,version)}><ArrowDownToLine/><span>导出</span></button>
      </div>
    </section>
    <footer><span>门店快照有缺漏 · 球面连线仅供研究</span><button onClick={()=>panel('game')}>冰岛八站挑战<ArrowUpRight/></button>
      <span><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a> · <a href="./NOTICE.txt" target="_blank" rel="noreferrer">ODbL &amp; 来源</a></span>
    </footer>
    <Dialog.Root open={!!tab} onOpenChange={v=>{if(!v)setTab(null)}}>
      <Dialog.Portal><Dialog.Backdrop className="veil"/><Dialog.Popup className={'sheet '+(isFilm(tab)&&tab!=='film'?'film '+tab:tab??'')} aria-describedby={undefined}>
        <div className="sheet-title"><Dialog.Title className={isFilm(tab)?'movie-project':undefined}>{tab&&panels[tab]}</Dialog.Title>
        {tab==='watch'&&<span className="shelf-count">ONE WAY FEAST　/　08</span>}
        {resume&&<button className="resume-link" onClick={()=>panel(resume)}><CirclePlay/>{resumeLabel}</button>}
        {isFilm(tab)&&<button className="library-button" aria-label="回到放映厅" onClick={()=>panel('watch')}><LayoutGrid/><span>放映厅</span></button>}
        {isFilm(tab)&&<div className="cut-select" role="group" aria-label="影片版本">
          <button aria-label="正片 · 84 秒" aria-pressed={tab==='film'} onClick={()=>panel('film')}>正片<span> · 84 秒</span></button>
          <button aria-label="冰岛篇 · 104 秒" aria-pressed={tab==='ice'} onClick={()=>panel('ice')}>冰岛<span>篇 · 104 秒</span></button>
          <button aria-label="换线篇 · 88 秒" aria-pressed={tab==='rail'} onClick={()=>panel('rail')}>换线<span>篇 · 88 秒</span></button>
          <button aria-label="竖屏 · 36 秒" aria-pressed={tab==='vertical'} onClick={()=>panel('vertical')}>竖屏<span> · 36 秒</span></button>
          <button aria-label="路线长镜头" aria-pressed={tab==='flight'} onClick={()=>panel('flight')}><span>路线</span>长镜头</button>
          <button aria-label="巴西篇 · 44 秒" aria-pressed={tab==='brazil'} onClick={()=>panel('brazil')}>巴西<span>篇 · 44 秒</span></button>
        </div>}
        <Dialog.Close aria-label="关闭"><X/></Dialog.Close></div>
        <div className="inside" key={tab??'closed'}>
          {tab==='plates'&&<Plates which={which}/>}
          {tab==='research'&&<Research roads={()=>panel('roads')} data={data} b={which} custom={custom} version={version} compare={()=>panel('editions')}/>}
          {tab==='questions'&&<Questions data={data} which={which} version={version} initial={current.id} apply={chooseVersion}/>}
          {tab==='changes'&&<Changes data={data}/>}
          {tab==='interlocking'&&<Interlocking go={i=>edition('kfc',true,i)} watch={resume==='rail'?undefined:()=>panel('rail')}/>}
          {tab==='editions'&&<Editions data={data} which={which} version={version} apply={chooseVersion} interlocking={()=>panel('interlocking')}
            updates={()=>panel('updates')} research={()=>panel('research')}/>}
          {tab==='coverage'&&<Coverage data={data} version={version} questions={()=>panel('questions')} compare={()=>panel('editions')} directory={()=>panel('directory')} updates={()=>panel('updates')} notices={()=>panel('notices')}/>}
          {tab==='directory'&&<ChinaDirectory rows={data.directory} back={()=>panel('coverage')}/>}
          {tab==='notices'&&<Notices data={data} back={()=>panel('coverage')}/>}
          {tab==='updates'&&<Updates data={data} which={which} extended={extended} change={edition} rio={()=>panel('rio')}/>}
          {tab==='rio'&&<Rio data={data} go={locateMall} all={()=>panel('updates')} watch={resume==='brazil'?undefined:()=>panel('brazil')}/>}
          {tab==='game'&&<Puzzle data={data} roads={()=>panel('roads')}/>}
          {tab==='roads'&&<Roads rule={rule} change={roadRule} watch={resume==='ice'?undefined:()=>panel('ice')} puzzle={()=>panel('game')}/>}
          {tab==='search'&&<StoreSearch seq={seq} at={at} choose={i=>seek(i,true,2.4)} start={start}/>}
          {tab==='stop'&&<StoreInfo review={()=>panel('questions')} extra={data.editions.extra} links={data.links} seq={seq} at={at} acc={acc} setStart={()=>start(at)} go={i=>seek(i,true,2.4)}/>}
          {tab==='watch'&&<VideoLibrary marks={movies.current} tours={flightMarks.current}
            play={panel} tour={r=>{setCut(r);panel('flight')}}/>}
          {isMovie(tab)&&<Film cut={tab} mark={movies.current[tab]} explore={explore}/>}
          {tab==='flight'&&<RouteFilm cut={cut} choose={setCut} custom={custom||extended} mark={flightMarks.current[cut]} locate={locateFlight}/>}
        </div>
      </Dialog.Popup></Dialog.Portal>
    </Dialog.Root>
  </main>;
}

const root=createRoot(document.getElementById('root')!);
try{
  const data=unpack();
  root.render(<App data={data}/>);
}catch(error){
  console.error(error);
  root.render(<div className="loading"><p>地图数据未载入。请将 tour.js、atlas.js 和 index.html 保存在同一目录。</p><a href={REPO}>查看源数据</a></div>);
}
