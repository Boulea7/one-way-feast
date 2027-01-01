import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Dialog } from '@base-ui/react/dialog';
import {
  Blocks, FileArchive, Ticket, MapPin, ArrowLeft, ArrowRight, ArrowUpRight, BookOpen, ChevronRight, CircleHelp,
  CirclePlay, Clapperboard, Database, NotebookPen, LayoutGrid, Globe2, Map as Chart, Moon, Pause, Play, Puzzle as PuzzleIcon,
  RotateCcw, Search, SkipBack, SkipForward, Sun, X, ChevronDown
} from 'lucide-react';
import {type Data,type Route,type Stop,names,fmt,unpack,totals,REPO,downloadRoute,locationName,cityLabel} from './data';
import {RouteCard} from './RouteCard';
import {RoutePicker,RouteSymbol} from './RoutePicker';
import {HintButton} from './HintButton';
import {NavMenu} from './NavMenu';
import {StoreSearch,StoreInfo,type SearchMemory} from './StopFinder';
import mark from '../public/icon.svg';
import burger from './burger.svg';
import bucket from './bucket.svg';
import {Globe,type Orbit} from './Globe';
import Film, {type Movie,type Topic,time} from './Film';
import {moonBookmark,moonCaptionParams,moonLinkTime} from './moon';
import RouteFilm from './RouteFilm';
import {ScreenSize} from './ScreenSize';
import {fps, initialCut, newMark} from './flight';
import {VideoLibrary} from './VideoLibrary';
import {cityScope} from './city';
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

import {Interlocking} from './Interlocking';
import {Review} from './ReviewPanel';
import {Boracay, islandCase} from './Boracay';
import {Satara} from './Satara';
import {Mexico,mexicoBookmark} from './Mexico';
import {Zero,ZeroLink,zeroBookmark} from './Zero';
import {sceneForStop} from './pair-gallery';
import {sataraIds,sataraBookmark,sataraCaptionParams} from './satara-plan';
import {Editions} from './Editions';
import {type Edition, editionNames} from './data';
import {routeFor} from './additions';
import type {Region} from './quarter';
import {alternatives,firstChapter,firstQuestion,initialRadius,initialRegion,linkedEdition,missingLocation,type Chapter,type QuestionLink} from './bookmarks';
import './style.css';
import './orbit.css';
import './stop-finder.css';
import './paper.css';
import './journey.css';
import {TripTrack} from './TripTrack';
import {customRoute} from './customRoute';
import './trip-track.css';
import './cinema.css';
import {Corners} from './Corners';
import {findSurvey,surveyFor} from './streets';

const panels={corners:'离得近，就是同一家？',zero:'零米，要走多久？',mexico:'两家，还是一家？',satara:'45 米外的下一站',boracay:'一座岛，漏了三家店',postcard:'我的环球路线票',absent:'未在当前路线找到这家店',moon:'从零米到月亮',review:'复核手记',fieldnotes:'查漏手记',roads:'冰岛八站 · 一条路',ice:'单程食旅',questions:'这站，要不要去？',watch:'放映厅',rail:'单程食旅',interlocking:'两处换线',editions:'六个版本，差在哪儿？',directory:'内地肯德基 · 区域目录',plates:'路线地图集',research:'能不能一次走完？',changes:'换多少次品牌？',updates:'多一家店，要绕多远？',coverage:'数据收录与缺口',game:'冰岛八站挑战',film:'单程食旅',vertical:'单程食旅',flight:'单程食旅',brazil:'单程食旅',search:'找一家门店',stop:'门店详情',rio:'一座商场，两个答案',notices:'麦当劳 · 中国内地公示'};
type Panel=keyof typeof panels;
const isMovie=(p:Panel|null):p is Movie=>p==='moon'||p==='film'||p==='vertical'||p==='brazil'||p==='rail'||p==='ice';
const isFilm=(p:Panel|null)=>isMovie(p)||p==='flight';
const crossings={
  both:{ocean:'太平洋',places:['夏威夷','塔希提岛'],title:'从夏威夷到塔希提岛'},
  kfc:{ocean:'太平洋',places:['夏威夷','加利福尼亚'],title:'从夏威夷到加利福尼亚'},
  mcd:{ocean:'大西洋',places:['巴西','南非'],title:'从巴西到南非'}
} as const;
const programme:[Movie|'flight',string,string][]=[
  ['moon','正片',' · 180 秒'],['film','原版',' · 84 秒'],['ice','冰岛','篇 · 104 秒'],
  ['rail','换线','篇 · 88 秒'],['brazil','巴西','篇 · 44 秒'],['vertical','竖屏',' · 36 秒'],
  ['flight','长镜头','']
];
const entry=new URLSearchParams(location.search);
const firstPanel=()=>{
  const v=entry.get('view');
  return v && v!=='absent' && Object.hasOwn(panels,v) ? v as Panel : null;
};
const item=(s:Stop)=>s.address||s.name||s.id;
const friendly=(s:Stop)=>cityLabel(s)||s.region||s.country;
const region=(s:Stop)=>s.cc==='US'&&['HI','Hawaii'].includes(s.region)?'夏威夷':
  s.cc==='NZ'?'新西兰':s.cc==='MU'?'毛里求斯':s.cc==='PF'?'法属波利尼西亚':friendly(s);
function stopLabel(s:Stop,fast:boolean,place?:string){
  const area=place||(s.cc==='US'&&['HI','Hawaii'].includes(s.region)?'夏威夷':'');
  if(fast)return area||s.country;
  if(!area)return locationName(s);
  return [area,cityLabel(s)!==area?cityLabel(s):null].filter(Boolean).join(' · ');
}
function Git(){
  return <svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><path d="M12 .7a11.5 11.5 0 0 0-3.64 22.4c.58.1.78-.25.78-.55v-2.16c-3.2.7-3.87-1.35-3.87-1.35-.52-1.33-1.28-1.68-1.28-1.68-1.04-.72.08-.7.08-.7 1.15.08 1.76 1.19 1.76 1.19 1.03 1.76 2.7 1.25 3.36.95.1-.74.4-1.25.73-1.54-2.56-.29-5.25-1.28-5.25-5.69 0-1.26.45-2.29 1.18-3.1-.12-.29-.51-1.46.11-3.04 0 0 .96-.31 3.16 1.18a11.12 11.12 0 0 1 5.76 0c2.2-1.49 3.16-1.18 3.16-1.18.63 1.58.23 2.75.12 3.04.74.81 1.18 1.84 1.18 3.1 0 4.42-2.7 5.39-5.26 5.67.41.36.78 1.06.78 2.15v3.16c0 .3.2.66.79.55A11.5 11.5 0 0 0 12 .7Z"/></svg>;
}

// The route arrays are stable. Reuse their running totals on the next
// brand switch and validate a preset once, even for a custom starting point.
const checkedLengths=new WeakMap<Stop[],Float64Array>();
function presetTotals(base:Stop[],length:number){
  const previous=checkedLengths.get(base);
  if(previous)return previous;
  const distances=totals(base);
  if(Math.abs(length-distances.at(-1)!)>.0001)throw Error('Route length mismatch');
  checkedLengths.set(base,distances);
  return distances;
}

function App({data}:{data:Data}){
  const [which,setWhich]=useState<Route>(()=>{
    const b=entry.get('route');
    return b==='kfc'||b==='mcd'?b:'both';
  });
  const [version,setVersion]=useState(()=>linkedEdition(data,entry));
  const extended=version!=='film';
  const stats=data.editions.stats[version].routes[which];
  const base=useMemo(()=>routeFor(data,which,version),[which,data,version]);
  const [unavailable]=useState(()=>missingLocation(entry,base));
  const [offset,setOffset]=useState(()=>{
    const from=entry.get('from');
    return from?Math.max(0,base.findIndex(s=>s.id===from)):0;
  });
  const seq=useMemo(()=>offset?customRoute(base,offset):base,[base,offset]);
  const [leg,setLeg]=useState(()=>!offset&&entry.get('view')==='leg');
  const [at,setAt]=useState(()=>{
    if(leg)return stats.top_legs[0].seq-1;
    const stop=entry.get('stop');
    return stop?Math.max(0,seq.findIndex(s=>s.id===stop)):0;
  });
  const [tab,setTab]=useState<Panel|null>(()=>unavailable?'absent':firstPanel());
  const [chapter,setChapter]=useState<Chapter|undefined>(()=>firstChapter(entry));
  const [study,setStudy]=useState<QuestionLink|undefined>(()=>firstQuestion(entry));
  const shelf=useRef({top:0,selection:''});
  const search=useRef<SearchMemory>({origin:at,term:'',scroll:0,selected:null});
  const [fromDirectory,setFromDirectory]=useState(false);
  const [fromPair,setFromPair]=useState(false);
  const [viaSearch,setViaSearch]=useState(false);
  const [byName,toggleName]=useState(()=>entry.get('view')==='notices'&&entry.get('scope')==='lookup');
  const [branchText,setBranchText]=useState('');
  const [cityQuery,searchCity]=useState(()=>entry.get('view')==='notices'?entry.get('city')||'':'');
  const [cityBack,goBackToCity]=useState(false);
  const [cityMode,setCityMode]=useState(()=>cityScope(entry.get('scope')));
  const [coverageRegion,setCoverageRegion]=useState<Region>(()=>initialRegion(entry));
  const [radius,setRadius]=useState(()=>initialRadius(entry));
  const [radiusId,setRadiusId]=useState(()=>firstChapter(entry)==='radius'&&data.editions.fieldcheck.comparisons.some(([id])=>id===entry.get('case'))?entry.get('case')||'':'');
  const [returnChapter,returnTo]=useState<Chapter>();
  const [fromCq,setFromCq]=useState(false);
  const [directoryId,setDirectoryId]=useState(()=>{
    const id=entry.get('view')==='directory'?entry.get('case'):null;
    return id&&data.directory.places.some(row=>row[0]===id)?id:'';
  });
  const [addressId,setAddressId]=useState(()=>firstChapter(entry)==='addresses'?entry.get('case')||'':'');
  const [islandId,setIslandId]=useState(()=>islandCase(entry.get('view')==='boracay'?entry.get('case'):null));
  const [islandFilm,setIslandFilm]=useState(()=>entry.get('view')==='boracay'&&entry.get('clip')==='1');
  const islandMark=useRef({t:0,autoplay:false});
  const [sataraFilm,setSataraFilm]=useState(()=>entry.get('view')==='satara'&&entry.get('clip')==='1');
  const sataraMark=useRef(sataraBookmark(entry));
  const zeroMark=useRef(zeroBookmark(entry));
  const lastPair=useRef(entry.get('view')==='zero'?entry.get('pair')||'':'');
  const [initialPair,setInitialPair]=useState(lastPair.current);
  const mxMark=useRef(mexicoBookmark(entry));
  const fieldScroll=useRef<HTMLDivElement>(null);
  const fromNotes=useRef<{scroll:number;returning:boolean}|null>(null);
  const beneath=tab==='mexico'&&!!fromNotes.current;
  const heading=useRef<HTMLHeadingElement>(null);
  const previousTab=useRef(tab);
  useLayoutEffect(()=>{
    const previous=previousTab.current;
    previousTab.current=tab;
    if(tab!=='stop'){setFromPair(false);setFromDirectory(false)}
    if(tab==='zero'&&previous==='stop')heading.current?.focus({preventScroll:true});
    if(previous==='mexico'&&tab==='fieldnotes'){
      const saved=fromNotes.current;
      fromNotes.current=null;
      const panel=fieldScroll.current;
      if(saved?.returning&&panel){
        panel.scrollTop=saved.scroll;
        panel.querySelector<HTMLButtonElement>('.rv-mexico .island-link')?.focus({preventScroll:true});
      }else{
        if(panel)panel.scrollTop=0;
        heading.current?.focus({preventScroll:true});
      }
    }
    if(((tab==='boracay'||tab==='satara'||tab==='mexico'||tab==='zero')&&(previous==='watch'||previous==='fieldnotes'))||
        ((previous==='boracay'||previous==='satara')&&tab==='fieldnotes')){
      heading.current?.focus({preventScroll:true});
    }
  },[tab]);
  const [corner,showCorner]=useState(()=>findSurvey(entry.get('view')==='corners'?entry.get('case'):null));
  const [caseId,setCaseId]=useState(()=>['fieldnotes','review'].includes(entry.get('view')||'')?entry.get('case')||'':'');
  const [rule,roadRule]=useState<Rule>(()=>modes.find(k=>k===entry.get('rule'))||'strict');
  const movies=useRef({moon:moonBookmark(entry),ice:{t:0,lang:'zh'},film:{t:0,lang:'zh'},vertical:{t:0,lang:''},brazil:{t:0,lang:'zh'},rail:{t:0,lang:'zh'}});
  const [cut,setCut]=useState<Route>(()=>initialCut(entry,which));
  const flightMarks=useRef({kfc:newMark(),mcd:newMark(),both:newMark()});
  const [resume,setResume]=useState<Movie|'flight'|null>(null);
  const resumeLabel=resume?'继续看 · '+time(resume==='flight'?flightMarks.current[cut].frame/fps:movies.current[resume].t):'';
  const [active,setActive]=useState(!!offset || tab==='stop' || at!==0);
  const [dark,setDark]=useState(()=>document.documentElement.dataset.theme==='dark');
  const [playing,setPlaying]=useState(false);
  const [speed,setSpeed]=useState(60);
  const orbit=useRef<Orbit|null>(null);
  const distances=presetTotals(base,stats.distance_km);
  const acc=useMemo(()=>seq===base?distances:totals(seq),[distances,base,seq]);
  const n=seq.length,total=acc[n-1],first=seq[0],last=seq[n-1];
  const current=seq[at];
  const playLabel=playing?'暂停环游':!at?'开始环游':at===n-1?'再走一遍':'继续环游';
  const custom=!!offset;
  const departure=custom?friendly(first):region(first);
  const startRef=useRef(active&&!leg);
  // Keep shareable links stable even while playing thousands of stops.
  const stopId=tab==='stop'?current.id:'';
  useEffect(()=>{
    if(tab==='absent'||!/^https?:$/.test(location.protocol))return;
    const url=new URL(location.href);
    const leavingMovie=['moon','satara','mexico','zero'].includes(url.searchParams.get('view')||'');
    const q=tab==='questions'?study:undefined;
    const values={
      metres:tab==='coverage'&&chapter==='radius'&&radius!==500?String(radius):'',
      topic:tab==='research'||tab==='coverage'?chapter||'':'',
      studyRoute:q?.brand||'',studyEdition:q?.edition||'',skip:q?.omitted.join(',')||'',
      city:tab==='notices'&&!byName?cityQuery:'',
      scope:tab==='notices'?(byName?'lookup':cityMode==='all'?'':cityMode)
        :tab==='coverage'&&(!chapter||chapter==='overview')&&coverageRegion!=='global'?coverageRegion:'',
      route:which==='both'?'':which,from:custom?first.id:'',view:tab??(leg?'leg':''),stop:stopId,cut:tab==='flight'?cut:'',edition:version,
      pair:tab==='zero'?lastPair.current:'',
      clip:(tab==='boracay'&&islandFilm)||(tab==='satara'&&sataraFilm)?'1':'',
      case:tab==='corners'?corner.key:tab==='boracay'?islandId:tab==='directory'?directoryId:tab==='coverage'&&chapter==='radius'?radiusId:tab==='coverage'&&chapter==='addresses'?addressId:
        tab==='review'||tab==='fieldnotes'?caseId:q?.id||'',
      rule:tab==='roads'?rule:''};
    for(const [key,value] of Object.entries(values)){
      if(value)url.searchParams.set(key,value);else url.searchParams.delete(key);
    }
    if(tab==='mexico'||tab==='zero'){
      const {t,lang}=tab==='zero'?zeroMark.current:mxMark.current;
      if(t>0&&t<(tab==='zero'?32:24))url.searchParams.set('t',moonLinkTime(t));else url.searchParams.delete('t');
      if(lang)url.searchParams.set('lang',lang);else url.searchParams.delete('lang');
    }else if(tab==='satara'&&sataraFilm){
      const {t,lang}=sataraMark.current;
      if(t>0&&t<20)url.searchParams.set('t',moonLinkTime(t));else url.searchParams.delete('t');
      sataraCaptionParams(url.searchParams,lang);
    }else if(tab==='moon'){
      const {t,lang}=movies.current.moon;
      if(t>0)url.searchParams.set('t',moonLinkTime(t));else url.searchParams.delete('t');
      moonCaptionParams(url.searchParams,lang);
    }else if(leavingMovie){
      url.searchParams.delete('t');url.searchParams.delete('lang');
    }
    if(url.href!==location.href)history.replaceState(null,'',url);
  },[which,custom,first.id,tab,stopId,leg,cut,version,rule,caseId,corner,islandId,islandFilm,sataraFilm,addressId,directoryId,cityQuery,cityMode,byName,chapter,study,radius,radiusId,coverageRegion]);
  const gap=custom?Math.ceil((total/stats.lower_km-1)*1e4)/100:stats.gap_ceiling_pct;
  useLayoutEffect(()=>{
    document.documentElement.dataset.theme=dark?'dark':'light';
    document.documentElement.dataset.route=which;
    const base=getComputedStyle(document.documentElement).getPropertyValue('--base').trim();
    document.querySelector('meta[name=theme-color]')?.setAttribute('content',base);
  },[dark,which]);
  function showZero(){
    if(tab!=='watch')shelf.current={top:0,selection:'zero'};
    zeroMark.current.autoplay=true;
    setInitialPair(lastPair.current);
    setResume(null);
    setPlaying(false);
    setTab('zero');
  }
  function revisitPair(){
    zeroMark.current.autoplay=false;
    setInitialPair(lastPair.current);
    setTab('zero');
  }
  const pairScene=tab==='stop'&&!fromPair&&version==='fieldcheck'?sceneForStop(current.id):undefined;
  function openPairScene(){
    if(!pairScene)return;
    setPlaying(false);
    setResume(null);
    shelf.current={top:0,selection:'zero'};
    zeroMark.current.t=pairScene.t;
    lastPair.current=pairScene.id;
    revisitPair();
  }
  function sharePair(id:string){
    lastPair.current=id;
    if(!/^https?:$/.test(location.protocol))return;
    const url=new URL(location.href);
    if(url.searchParams.get('view')!=='zero'||url.searchParams.get('pair')===id)return;
    url.searchParams.set('pair',id);
    history.replaceState(null,'',url);
  }
  function showMexico(){
    fromNotes.current=tab==='fieldnotes'?{scroll:fieldScroll.current?.scrollTop||0,returning:true}:null;
    if(tab!=='watch')shelf.current={top:0,selection:'mx'};
    mxMark.current.autoplay=true;
    setResume(null);
    setPlaying(false);
    setTab('mexico');
  }
  function reviewMexico(id:string){
    setCaseId(id);
    if(fromNotes.current){
      fromNotes.current.returning=false;
      setTab('fieldnotes');
    }else panel('fieldnotes');
  }
  function panel(name:Panel,target?:Chapter){
    setFromCq(tab==='directory'&&name==='coverage'&&target==='sources');
    returnTo(name==='fieldnotes'&&tab==='coverage'&&(chapter==='addresses'||chapter==='radius'||chapter==='mainland')?chapter:undefined);
    setChapter(target);
    goBackToCity(name==='fieldnotes'&&tab==='notices');
    if(name==='questions')setStudy(undefined);
    if(name==='boracay'||name==='satara'){
      // A Play invitation opens the movie. An evidence link opens the map.
      const play=tab==='watch'||tab===null;
      const isSatara=name==='satara';
      const bookmark=isSatara?sataraMark:islandMark;
      bookmark.current.autoplay=play;
      if(isSatara)setSataraFilm(play);else setIslandFilm(play);
      if(play)setResume(null);
    }
    if(name==='watch'&&!isFilm(tab)&&tab!=='boracay'&&tab!=='satara'&&tab!=='mexico'&&tab!=='zero')shelf.current={top:0,selection:''};
    setViaSearch(false);
    if(name==='search')search.current={term:'',origin:at,scroll:0,selected:null};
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
  function explore(t:Topic,index?:number){
    if(t==='roads'&&tab==='ice'){
      const t0=movies.current.ice.t;
      roadRule(t0<12?'strict':t0<20?'sphere':t0<48?'baseline':t0<64?'strict':t0<76?'detour':t0<92?'near':'strict');
    }
    if(isMovie(tab)&&(tab==='moon'||tab==='ice'||tab==='rail'||tab==='brazil'||movies.current[tab].t>0))setResume(tab);
    if(t==='poland'){
      const i=routeFor(data,'both','revised').findIndex(s=>s.id==='k-cbf7063415c64');
      chooseVersion('both','revised',i>=0?i:undefined);
    }else if(t==='pacific'){
      crossing('both','film');
    }else if(t==='iquitos'){
      const i=routeFor(data,'kfc','record').findIndex(s=>s.id==='add-5be4f7b9443a0');
      if(i>=0)chooseVersion('kfc','record',i);
      else panel('editions');
    }else if(t==='rioKfc'||t==='rioBoth'){
      locateMall(t==='rioKfc'?'kfc':'both');
    }else if(t==='kfc'||t==='mcd'||t==='both'){
      chooseVersion(t,tab==='moon'?'revised':'film',index);
    }else if(t==='research')panel(t,'roads');
    else if(t==='coverage')panel(t,'markets');
    else panel(t);
  }
  function seek(i:number,detail=false,z?:number){
    setLeg(false);setPlaying(false);i=Math.max(0,Math.min(n-1,i));
    setActive(true);setAt(i);orbit.current?.focus(i,z);
    if(detail){
      goBackToCity(false);
      setViaSearch(tab==='search' || (tab==='stop' && viaSearch));
      setTab('stop');
    }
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
    setViaSearch(false);goBackToCity(false);setVersion(v);switchTo(b);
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
    setViaSearch(false);setLeg(false);setOffset(k);setAt(0);setActive(true);setPlaying(false);setTab(null);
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
      if(tab||e.defaultPrevented||e.metaKey||e.ctrlKey||e.altKey||e.isComposing)return;
      if(e.target instanceof Element && e.target.closest(
        'input,select,textarea,[contenteditable=true],[data-slot=toggle-group],[role=menu],[aria-expanded=true],[data-slot=station-jump]'
      ))return;
      if(e.key==='/'){e.preventDefault();panel('search')}
      else if(e.key==='ArrowRight'){e.preventDefault();seek(at+1)}
      else if(e.key==='ArrowLeft'){e.preventDefault();seek(at-1)}
      else if(e.key===' '&&!(e.target instanceof HTMLButtonElement)){e.preventDefault();play()}
    };
    document.addEventListener('keydown',key);
    return ()=>document.removeEventListener('keydown',key);
  });
  const themeAction={
    label:dark?'浅色主题':'深色主题', icon:dark?<Sun/>:<Moon/>, click:()=>{
      try{localStorage.setItem('feast-theme-v2',dark?'light':'dark')}catch{}
      setDark(!dark);
    }
  };
  const pages=[
    {label:'街区对照',name:'街区对照',icon:<Blocks/>,click:()=>panel('corners')},
    {label:'查漏手记',name:'查漏手记',icon:<NotebookPen/>,click:()=>panel('fieldnotes')},
    {label:'路线地图集',name:'地图集',icon:<Chart/>,click:()=>panel('plates')},
    {label:'查看研究方法',name:'研究',icon:<BookOpen/>,click:()=>panel('research')},
    {label:'查看收录数据',name:'数据',icon:<Database/>,click:()=>panel('coverage')}
  ];
  const circles=fmt(total/(2*Math.PI*6371.0088),1);
  return <main className="atlas">
    <header className="mast">
      <button className="wordmark" aria-label="单程食旅，返回总览"
        onClick={()=>{setResume(null);chooseVersion('both','fieldcheck')}}>
        <img src={mark} alt=""/>
        <span>单程食旅<small>ONE WAY FEAST</small></span>
      </button>
      <nav className="atlas-nav" aria-label="探索单程食旅">
        <button aria-label="搜索门店" aria-keyshortcuts="/" className="finder" onClick={()=>panel('search')}>
          <Search/><span>搜索门店</span><kbd>/</kbd>
        </button>
        <button onClick={()=>panel(resume||'moon')} aria-label={resumeLabel||'看正片，三分钟'}
          title={resumeLabel||'《从零米到月亮》 · 03:00'}
          className={resume?'resume-link':'cinema-link'}><Clapperboard/><span>{resumeLabel||'看正片'}</span>{!resume&&<small>03:00</small>}</button>
        <button className="full-link library-link" aria-label="放映厅，十三部影片"
          onClick={()=>panel('watch')}><LayoutGrid/>放映厅</button>
        {pages.map(({label,name,icon,click})=>
          <button key={name} className="full-link" aria-label={label} onClick={click}>{icon}{name}</button>)}
        <button className="theme-link" aria-label={themeAction.label} title={themeAction.label} onClick={themeAction.click}>
          {themeAction.icon}</button>
        <a href={REPO} className="repo-link" target="_blank" rel="noreferrer" aria-label="GitHub 项目" title="GitHub"><Git/></a>
        <NavMenu className="mobile-menu" label="更多功能" items={[
          {label:'我的环球路线票',icon:<Ticket/>,click:()=>panel('postcard')},
          {label:'放映厅 · 十三部影片',icon:<LayoutGrid/>,click:()=>panel('watch')},
          ...pages.map(p=>({...p,label:p.name==='研究'?'研究方法':p.name==='数据'?'数据与来源':p.label})),
          {label:'零米，要走多久？ · 秦皇岛与曼谷',icon:<Play/>,click:showZero},
          {label:'两家，还是一家？ · 墨西哥',icon:<Play/>,click:showMexico},
          {label:'45 米外的下一站 · 3D 短片',icon:<Play/>,click:()=>panel('satara')},
          {label:which==='both'?'长滩岛三站 · 3D 短片':'长滩岛 · 双品牌短片',icon:<Play/>,click:()=>panel('boracay')},
          {label:'冰岛八站挑战',icon:<PuzzleIcon/>,click:()=>panel('game')},
          themeAction,{label:'GitHub 项目',icon:<Git/>,href:REPO}
        ]}/>
      </nav>
    </header>
    <div className="main-stage">
      <section className="itinerary" aria-label="行程总览">
        <div className="folio">
          {leg?<button className="go-overview" aria-label="回到全程" onClick={()=>switchTo(which)}><ArrowLeft/><span><b>回到</b>全程</span></button>:
            <button className="version-link" onClick={()=>panel('editions')} title="切换门店版本">
              <span>全球门店</span><i/>{editionNames[version]}<ChevronDown/>
            </button>}
        </div>
        <h1>{leg?'跨越':'吃遍全球，'}<br/><span>{leg?crossings[which].ocean:'要走多远？'}</span></h1>
        <p className="route-intro">{leg?crossings[which].title+'，全程最长的一段。':'沿球面连线，每站只去一次，不回起点。'}</p>
        <RoutePicker which={which} onChoose={leg?crossing:switchTo} food
          label={leg?'比较各条路线的最长一段':'选择品牌'}
          kilometres={custom?undefined:brand=>{
            const route=data.editions.stats[version].routes[brand];
            return leg?route.top_legs[0].km:route.distance_km;
          }}/>
        <div className="answer" aria-live="polite" aria-atomic="true">
          <div className="mileage" key={which+(leg?'leg':version)}>
            {leg&&<span className="leg-kind">最长一段</span>}
            <strong>{fmt(leg?stats.top_legs[0].km:total)}</strong><span>公里</span>
            {!leg&&<span className="circuits"><Globe2/>绕地球约 {circles} 圈</span>}
          </div>
          <div className="coverage-line">
            {leg?
              <button className="detail-line" onClick={()=>seek(at,true,2.4)}>
                第 {fmt(at)} 站<ArrowRight/>第 {fmt(at+1)} 站<ChevronRight/>
              </button>:
              <>
                <button className="count-link" onClick={()=>panel('coverage')}
                  title="查看收录范围和缺口" aria-label={'已收录 '+fmt(n)+' 站，查看收录范围和缺口'}>
                  <span className="count-prefix">已收录</span>{fmt(n)} 站
                </button><i/><span>{fmt(stats.areas)} 个<span className="full-region">国家和</span>地区</span>
                <button className="edition-on-map" aria-label="切换门店版本" onClick={()=>panel('editions')}>
                  {editionNames[version]}<ChevronDown/>
                </button>
                <HintButton className="method-link" onClick={()=>panel('research')}
                  hint={custom?'自选起点 · 快速重排，未保证最短':'按球面距离计算，最多比最短路线多 '+fmt(gap,2)+'%'}
                  aria-label={custom?'距离怎么算？自选起点，按球面距离快速重排':'距离怎么算？球面距离，与最短路线的差距上限 '+fmt(gap,2)+'%'}>
                  <CircleHelp/><span>{custom?'自选起点':<><b className="wide-gap">最优差距</b><b className="short-gap">距最短</b> ≤{fmt(gap,2)}%</>}</span>
                </HintButton>
              </>}
          </div>
        </div>
        <div className="terminals" aria-label={leg?'最长段的两端':'全程起点与终点'} role="group">
          {leg?<><button onClick={()=>seek(at-1,true,2.4)}>{crossings[which].places[0]}</button><ArrowRight/>
            <button onClick={()=>seek(at,true,2.4)}>{crossings[which].places[1]}</button>
            {resume&&<button className="detour" onClick={()=>panel(resume)}><CirclePlay/>{resumeLabel}</button>}</>:
            <>
            <button title={item(first)} aria-label={'查看起点门店，'+locationName(first)} onClick={()=>seek(0,true,2)}>
              <small>起<b>点</b></small><span>{departure}</span>
            </button>
            <ArrowRight/>
            <button title={item(last)} aria-label={'查看终点门店，'+locationName(last)} onClick={()=>seek(n-1,true,2)}>
              <small>终<b>点</b></small><span>{custom?friendly(last):region(last)}</span>
            </button>
            {custom?<button className="detour" onClick={()=>switchTo(which)}><RotateCcw/>还原</button>:
              <button className="detour" onClick={()=>crossing(which)}>看最长一段<ChevronRight/></button>}
            </>}
        </div>
      </section>
      <Globe seq={seq} start={departure} at={at} dark={dark} orbit={orbit} leg={leg?crossings[which].places:undefined}
        onLocate={()=>seek(at,false,2.4)} onSelect={i=>seek(i,true,-1)}
        onDrag={()=>{setLeg(false);setPlaying(false);setActive(false)}} active={active}/>
      {!leg&&!custom&&!active&&version==='fieldcheck'&&<ZeroLink open={showZero}/>}
      <div className="map-key" role="group" aria-label="路线按下一站的品牌标记">
        {which!=='kfc'&&<span><i/>麦当劳<span className="shape-note">，圆点实线</span></span>}
        {which!=='mcd'&&<span className="key-kfc"><i/>肯德基<span className="shape-note">，方点虚线</span></span>}
      </div>
    </div>
    <section className="deck" aria-label="路线播放器">
      <div className="transport">
        <button aria-label="上一站" title="上一站" onClick={()=>seek(at-1)} disabled={at===0}><SkipBack/></button>
        <button className="play" aria-label={!playing&&at===n-1?'重播，'+playLabel:playLabel} aria-keyshortcuts="Space" onClick={play}>
          {playing?<Pause/>:<Play/>}<b>{playing?'暂停':at===n-1?'重播':'环游'}</b>
          <span>{playLabel}</span>
        </button>
        <button aria-label="下一站" title="下一站" onClick={()=>seek(at+1)} disabled={at===n-1}><SkipForward/></button>
      </div>
      <button className="ticket" onClick={()=>seek(at,true,2.4)} title={locationName(current)}
        aria-label={'查看第 '+fmt(at+1)+' 站详情，'+names[current.brand]+'，'+locationName(current)}>
        <img className="ticket-meal" src={current.brand==='kfc'?bucket:burger} width="26" height="26" alt=""/>
        <span>
          <em><RouteSymbol brand={current.brand}/>{names[current.brand]}{at===0||at===n-1?<><i/>{at===0?'起点':'终点'}</>:
            <span className="ticket-number"><i/>第 {fmt(at+1)} 站</span>}</em>
          <strong>{stopLabel(current,playing&&speed>=60,leg?crossings[which].places[1]:undefined)}</strong>
        </span><ChevronRight/>
      </button>
      <TripTrack acc={acc} seq={seq} at={at} seek={i=>seek(i)} onOpen={()=>setPlaying(false)}/>
      <div className="deck-actions">
        <NavMenu className="rate" label="播放速度" button={<span>{speed} 站/秒</span>}
          items={[1,10,60,300,1000].map(x=>({label:x+' 站/秒',icon:null,selected:x===speed,click:()=>setSpeed(x)}))}/>
        <NavMenu className="save-zip" label="路线票与导出" button={<><Ticket/><span>路线票与导出</span></>}
          items={[
            {label:'保存环球路线票',icon:<Ticket/>,click:()=>panel('postcard')},
            {label:'当前行程 · CSV 压缩包',icon:<FileArchive/>,click:()=>downloadRoute(seq,acc,which,version)},
            {label:'补漏版三线 · KML / GPX / CSV',icon:<MapPin/>,href:REPO+'/releases/download/v1.9.2/feast-routes.zip'}
          ]}/>
      </div>
    </section>
    <footer className="colophon">
      <span>球面估算 · <span className="route-limit">门店有缺漏</span><span className="route-once">每站一次</span><span className="wide-note"> · 仅供研究</span></span>
      <button onClick={()=>panel('game')}>冰岛八站挑战<ArrowUpRight/></button>
      <span><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap<span className="wide-note"> contributors</span></a>
        <span aria-hidden="true"> · </span><a href="./NOTICE.txt" target="_blank" rel="noreferrer">ODbL 与来源</a></span>
    </footer>
    <Dialog.Root open={!!tab} onOpenChange={v=>{if(!v)setTab(beneath?'fieldnotes':null)}}>
      <Dialog.Portal><Dialog.Backdrop className="veil"/><Dialog.Popup className={'sheet '+(tab==='zero'?'satara zero':tab==='mexico'?'satara mexico':isFilm(tab)&&tab!=='film'?'film '+tab:tab??'')} aria-describedby={undefined}>
        <div className="sheet-title">
        {tab==='stop'&&fromDirectory&&!viaSearch&&<button className="finder-back" aria-label="返回肯德基编号对照" onClick={()=>panel('directory')}><ArrowLeft/><span>编号对照</span></button>}
        {tab==='stop'&&fromPair&&<button className="finder-back" aria-label="返回同坐标门店" onClick={revisitPair}><ArrowLeft/><span>同坐标门店</span></button>}
        {tab==='stop'&&cityBack&&!viaSearch&&<button className="finder-back" aria-label="返回公示查询" onClick={()=>panel('notices')}><ArrowLeft/><span>公示查询</span></button>}
        {tab==='stop'&&viaSearch&&<button className="finder-back" aria-label="返回搜索结果" onClick={()=>setTab('search')}><ArrowLeft/><span>搜索结果</span></button>}
        <Dialog.Title ref={heading} tabIndex={-1} className={isFilm(tab)?'movie-project':undefined}>{tab&&panels[tab]}</Dialog.Title>
        {tab==='watch'&&<span className="shelf-count">ONE WAY FEAST　/　13</span>}
        {resume&&<button className="resume-link" onClick={()=>panel(resume)}><CirclePlay/>{resumeLabel}</button>}
        {(isFilm(tab)||tab==='mexico'||tab==='zero'||(tab==='boracay'&&islandFilm)||(tab==='satara'&&sataraFilm))&&<button className="library-button" aria-label="回到放映厅" onClick={()=>panel('watch')}><LayoutGrid/><span>放映厅</span></button>}
        {isFilm(tab)&&<>
          <div className="cut-select" role="group" aria-label="影片版本">
            {programme.map(([key,label,detail])=>
              <button key={key} aria-label={key==='flight'?'路线长镜头':label+detail}
                aria-pressed={tab===key} onClick={()=>panel(key)}>{label}<span>{detail}</span></button>)}
          </div>
          <label className="cut-mobile">
            <select aria-label="切换影片" value={tab!} onChange={e=>panel(e.target.value as Movie|'flight')}>
              {programme.map(([key,label,detail])=><option key={key} value={key}>
                {key==='flight'?'路线长镜头':label+detail}
              </option>)}
            </select><ChevronDown aria-hidden/>
          </label>
        </>}
        {tab==='moon'&&<ScreenSize/>}
        <Dialog.Close className="sheet-close" aria-label={beneath?"关闭短片，返回查漏手记":"关闭"}><X/></Dialog.Close></div>
        {(tab==='fieldnotes'||tab==='review'||beneath)&&<div className="inside" ref={fieldScroll} key="notes" hidden={beneath}>
          <Review field={tab!=='review'} onMexico={tab!=='review'?showMexico:undefined} satara={()=>panel('satara')} island={()=>{setIslandId(islandCase(caseId));panel('boracay')}}
            swap={()=>{setCaseId('');panel(tab==='fieldnotes'?'review':'fieldnotes')}} data={data} chosen={caseId} select={setCaseId} returnText={cityBack?'返回公示查询':returnChapter==='radius'?'返回距离实验':returnChapter==='addresses'?'返回同址核查':returnChapter==='mainland'?'返回内地核查':undefined}
            back={()=>returnChapter?panel('coverage',returnChapter):panel(cityBack?'notices':'editions')} apply={chooseVersion}/>
        </div>}
        {tab!=='review'&&tab!=='fieldnotes'&&<div className="inside" key={tab??'closed'}>
          {tab==='corners'&&<Corners survey={corner} night={dark} select={k=>showCorner(findSurvey(k))}
            visit={id=>{
              const i=routeFor(data,'both','fieldcheck').findIndex(s=>s.id===id);
              if(i>=0)chooseVersion('both','fieldcheck',i);
            }}/>}
          {tab==='zero'&&<Zero data={data} mark={zeroMark.current} initialPair={initialPair}
            onPairChange={sharePair} go={i=>{setFromPair(true);chooseVersion('both','fieldcheck',i)}}/>}
          {tab==='mexico'&&<Mexico data={data} mark={mxMark.current} review={reviewMexico}
            go={i=>chooseVersion('both','fieldcheck',i)}/>}
          {tab==='postcard'&&<RouteCard seq={seq} route={which} version={version} total={total} areas={stats.areas}
            custom={custom} download={()=>downloadRoute(seq,acc,which,version)}/>}
          {tab==='absent'&&unavailable&&<section className="missing-link">
            <div role="alert" data-slot="alert">
              <CircleHelp aria-hidden="true"/><strong data-slot="alert-title">{editionNames[version]} · {names[which]}</strong>
              <p data-slot="alert-description">链接中的{unavailable.key==='from'?'起点':'门店'} <bdi>{unavailable.id}</bdi> 没有收录在这条路线里。可按城市或地址查找，或回到路线总览。</p>
            </div>
            {alternatives(data,unavailable.id).map(({edition,i,point,successor})=>
              <button key={edition} className="soft" onClick={()=>chooseVersion('both',edition,i)}>
                {successor?'查看保留点':'查看原编号'} · {editionNames[edition]} · {locationName(point)}<ChevronRight/>
              </button>)}
            <button className="action" onClick={()=>panel('search')}><Search/>搜索门店</button>
          </section>}
          {tab==='satara'&&<Satara data={data} mark={sataraMark.current} film={sataraFilm}
            showFilm={setSataraFilm} go={i=>chooseVersion('both','fieldcheck',i)}
            review={id=>{setCaseId(id);panel('fieldnotes')}}/>}
          {tab==='boracay'&&<Boracay data={data} current={islandId} choose={setIslandId}
            film={islandFilm} showFilm={setIslandFilm} mark={islandMark.current}
            review={id=>{setCaseId(id);panel('fieldnotes')}} go={i=>chooseVersion('both','fieldcheck',i)}/>}
          {tab==='plates'&&<Plates data={data} which={which}/>}
          {tab==='research'&&<Research chapter={chapter} chooseChapter={setChapter} roads={()=>panel('roads')} data={data} b={which} custom={custom} version={version} compare={()=>panel('editions')}/>}
          {tab==='questions'&&<Questions data={data} which={which} version={version} initial={current.id} link={study} onChange={setStudy} apply={chooseVersion}/>}
          {tab==='changes'&&<Changes data={data}/>}
          {tab==='interlocking'&&<Interlocking go={i=>edition('kfc',true,i)} watch={resume==='rail'?undefined:()=>panel('rail')}/>}
          {tab==='editions'&&<Editions fieldNotes={()=>panel('fieldnotes')} review={()=>panel('review')} data={data} which={which} version={version} apply={chooseVersion} interlocking={()=>panel('interlocking')}
            updates={()=>panel('updates')} research={()=>panel('research')}/>}
          {tab==='coverage'&&<Coverage returnCq={fromCq} chapter={chapter} chooseChapter={c=>{setFromCq(false);setChapter(c)}}
            scope={coverageRegion} chooseScope={setCoverageRegion}
            metres={radius} setMetres={setRadius} selectedId={radiusId} selectId={setRadiusId} selectedAddress={addressId} pickAddress={setAddressId}
            showAddressStop={i=>chooseVersion('both','fieldcheck',i)}
            showMerge={id=>{setCaseId(id);panel('fieldnotes')}} fieldNotes={()=>panel('fieldnotes')} review={()=>panel('review')} data={data} version={version} questions={()=>panel('questions')} compare={()=>panel('editions')} directory={(id='')=>{setDirectoryId(id);panel('directory');setFromCq(id==='CHQ352')}} updates={()=>panel('updates')} notices={()=>panel('notices')}/>}
          {tab==='directory'&&<ChinaDirectory data={data} rows={data.directory} selection={directoryId} change={setDirectoryId}
            visit={i=>{setFromDirectory(true);chooseVersion('kfc','fieldcheck',i)}}
            backToReport={fromCq?()=>panel('coverage','sources'):undefined} back={()=>panel('coverage','mainland')}/>}
          {tab==='notices'&&<Notices data={data} byName={byName} toggleName={toggleName} branchText={branchText} setBranchText={setBranchText}
            query={cityQuery} setQuery={searchCity} mode={cityMode} setMode={setCityMode}
            showNote={id=>{setCaseId(id);panel('fieldnotes')}} back={()=>panel('coverage','mainland')}
            locate={id=>{
              const b=which==='kfc'?'mcd':which;
              const i=routeFor(data,b,'fieldcheck').findIndex(s=>s.id===id);
              if(i<0)return;
              chooseVersion(b,'fieldcheck',i);goBackToCity(true);
            }}/>}
          {tab==='updates'&&<Updates data={data} which={which} extended={extended} change={edition} rio={()=>panel('rio')}/>}
          {tab==='rio'&&<Rio data={data} go={locateMall} all={()=>panel('updates')} watch={resume==='brazil'?undefined:()=>panel('brazil')}/>}
          {tab==='game'&&<Puzzle data={data} roads={()=>panel('roads')}/>}
          {tab==='roads'&&<Roads rule={rule} change={roadRule} watch={resume==='ice'?undefined:()=>panel('ice')} puzzle={()=>panel('game')}/>}
          {tab==='search'&&<StoreSearch memory={search.current} seq={seq} at={at} choose={i=>seek(i,true,2.4)} start={start}/>}
          {tab==='stop'&&<StoreInfo showVenue={version==='fieldcheck'}
            corner={version==='fieldcheck'&&surveyFor(current.id)?()=>{showCorner(surveyFor(current.id)!);panel('corners')}:undefined}
            pair={pairScene&&{title:pairScene.title,open:openPairScene}}
            measure={version==='fieldcheck'&&sataraIds.includes(current.id)?()=>panel('satara'):undefined}
            address={version==='fieldcheck'?data.editions.fieldcheck.addresses.find(r=>r[2].includes(current.id)):undefined}
            showAddress={()=>{setAddressId(current.id);panel('coverage','addresses')}}
            showCase={()=>{setCaseId(current.id);panel(current.flags.startsWith('fieldcheck|')?'fieldnotes':'review')}} changes={current.flags.startsWith('fieldcheck|')?data.editions.fieldcheck.changes:data.editions.changes} review={()=>panel('questions')} extra={data.editions.extra} links={data.links} seq={seq} at={at} acc={acc} setStart={()=>start(at)} go={i=>seek(i,true,2.4)}/>}
          {tab==='watch'&&<VideoLibrary memory={shelf.current} marks={movies.current} tours={flightMarks.current}
            zeroTime={zeroMark.current.t} zero={showZero}
            mexicoTime={mxMark.current.t} mexico={showMexico}
            sataraTime={sataraMark.current.t} satara={()=>panel('satara')}
            islandTime={islandMark.current.t} island={()=>panel('boracay')} play={panel} tour={r=>{setCut(r);panel('flight')}}/>}
          {isMovie(tab)&&<Film cut={tab} mark={movies.current[tab]} explore={explore}/>}
          {tab==='flight'&&<RouteFilm cut={cut} choose={setCut} custom={custom||extended} mark={flightMarks.current[cut]} locate={locateFlight}/>}
        </div>}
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
