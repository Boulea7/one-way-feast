import {useId, useMemo, useRef, useState, useLayoutEffect} from 'react';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {Toggle} from '@base-ui/react/toggle';
import {ArrowRight, ArrowUpRight, ChevronDown, ChevronLeft, ChevronRight, Play} from 'lucide-react';
import {useMovieSound} from './useMovieSound';
import {distance, fmt, names, REPO, type Data} from './data';
import {routeFor} from './additions';
import {followFrames, fps, islandFrames, islandStopAt} from './flight';
import {RouteSymbol} from './RoutePicker';
import plate from '../../sources/field/dec_stores/map/boracay.json';
import './boracay.css';

const {layers,island,points}=plate;
const sites=[
  {short:'主路店',address:'Boracay Main Road',text:'主路店的店号是 535。白沙滩旁还有一家麦当劳，两店相距约 347 米。'},
  {short:'海滨店',address:'Beachfront, Station 2',text:'这家店也在巴拉巴格，店号却是 1031。当地餐饮指南分别列出了主路和海滨两家麦当劳。'},
  {short:'半岛酒店',address:'Boracay Peninsula Hotel',text:'这家肯德基在半岛酒店一层。旧海岸线把它和岛上的两家麦当劳都划到了海里。'}
];

export const islandCase=(key:string|null)=>points.find(site=>site.id===key)?.id||points[0].id;

function Shore(){
  const {size:[w,h],outline,frame:[x,y,a,b]}=island;
  return <svg className="bay-inset" viewBox={'0 0 '+w+' '+h} aria-hidden="true">
    <path d={outline}/>
    <rect x={x} y={y} width={a} height={b} fill="#e4002b4d" stroke="#d91024" strokeWidth="4"/>
  </svg>;
}

export function IslandLink({open,single=false}:{open:()=>void;single?:boolean}){
  return <button className="island-link" onClick={open} aria-label={(single?'长滩岛 · 双品牌':'长滩岛三站')+'，播放 16 秒 3D 短片，可切换地图'} title="两家麦当劳和一家肯德基，共 447 米">
    <span><img alt="" width="60" height="40" src="./screen/boracay.webp"/></span><b>{single?'长滩岛 · 双品牌':'长滩岛三站'}<small><Play aria-hidden fill="currentColor"/>3D 短片 · 00:16</small></b><ChevronRight/>
  </button>;
}

function BaseMap({selected}:{selected:number}){
  return <svg className="bay-plate" viewBox="0 0 1024 592" aria-hidden="true">
    <path className="bay-ripples" d={layers.waves}/>
    <path className="bay-land" d={layers.land}/>
    <path className="bay-parks" d={layers.green}/>
    <path className="bay-beach" d={layers.sand}/>
    <path className="bay-houses" d={layers.buildings}/>
    <path className="bay-pools" d={layers.water}/>
    <g fill="none" strokeLinecap="round" strokeLinejoin="round">
      <path className="bay-walk" d={layers.path}/>
      {[true,false].map(casing=><g key={Number(casing)} className={casing?'bay-stroke':'bay-roads'}>
        <path d={layers.road} strokeWidth={casing?8:5}/>
        <path d={layers.main} strokeWidth={casing?16:12}/>
      </g>)}
      {points.slice(1).map(({x,y},i)=><g key={i} className={'bay-trace leg-'+i} opacity={selected===i||selected===i+1?1:.54}>
        <path d={'M'+points[i].x+' '+points[i].y+'L'+x+' '+y} stroke="#222" strokeWidth="10"/>
        <path d={'M'+points[i].x+' '+points[i].y+'L'+x+' '+y}
          stroke={i?'var(--kfc)':'var(--mcd)'} strokeWidth="5" strokeDasharray={i?'9 9':undefined}/>
      </g>)}
    </g>
  </svg>;
}

type Props={
  mark:{t:number;autoplay:boolean};film:boolean;showFilm:(value:boolean)=>void;
  data:Data;current:string;choose:(id:string)=>void;go:(i:number)=>void;review:(id:string)=>void};
export function Boracay({data,current,choose,go,review,mark,film,showFilm}:Props){
  // Derive the numbers and distances from the actual preset, including on a
  // visit from a different edition, single-brand journey or custom departure.
  const visits=useMemo(()=>{
    const seq=routeFor(data,'both','fieldcheck');
    return points.map((pt,i)=>{
      const index=seq.findIndex(s=>s.id===pt.id);
      if(index<0)throw Error('Missing island visit');
      return {...pt,...sites[i],index,stop:seq[index]};
    });
  },[data]);
  const [expanded,expand]=useState(false);
  const details=useId();
  const player=useRef<HTMLVideoElement>(null);
  const [started,start]=useState(film);
  const [failed,fail]=useState(false);
  const screen=film?'film':'chart';
  useMovieSound(player);
  const play=(el:HTMLVideoElement)=>{
    if(el.error)el.load();
    if(el.ended)el.currentTime=0;
    void el.play().catch(()=>{/* Native controls remain available. */});
  };
  // Only React assigns src. Calling play() before that commit would cancel
  // the first play request when the visitor switches from the map.
  useLayoutEffect(()=>{
    const el=player.current!;
    if(film&&mark.autoplay){
      mark.autoplay=false;
      play(el);
    }
    return ()=>{el.pause()};
  },[mark,film]);
  const scroll=useRef<HTMLDivElement>(null);
  const order=visits;
  const selected=order.findIndex(p=>p.id===current);
  const site=order[selected];
  const metres=order.slice(1).map((p,i)=>distance(p.stop,order[i].stop)*1000);
  const toggle=(mode:'chart'|'film')=>{
    if(mode==='film'){
      fail(false);
      if(film)return play(player.current!); // Retry the visible player.
      start(true);
      mark.autoplay=true;
    }
    showFilm(mode==='film');
  };
  const pick=(id:string)=>{if(film)toggle('chart');choose(id)};
  const next=(delta:number)=>pick(order[(selected+delta+order.length)%order.length].id);
  useLayoutEffect(()=>{
    if(!film)return;
    let last=-1;
    return followFrames(player.current!,islandFrames,frame=>{
      mark.t=frame>=islandFrames-3?0:frame/fps;
      const idx=islandStopAt(frame);
      if(idx!==last)choose(visits[idx].id);
      last=idx;
    });
  },[film,visits,choose,mark]);
  return <article className="bay">
    <div className="bay-body" ref={scroll}>
      <div className="bay-intro"><div><b>菲律宾 · 长滩岛</b><small lang="en">BORACAY</small></div>
        <ToggleGroup<'chart'|'film'> className="ev-scope bay-switch" aria-label="查看长滩岛三站" value={[screen]}
          onValueChange={values=>{if(values[0])toggle(values[0])}}>
          <Toggle value="chart">地图</Toggle>
          <Toggle value="film" title="播放 16 秒微缩动画"><Play aria-hidden/>3D 短片</Toggle>
        </ToggleGroup>
      </div>
      <figure className="bay-chart bay-film" hidden={!film} aria-label="447 米，长滩岛三站。16 秒 Blender 微缩动画">
        <video ref={player} controls playsInline preload="none" poster={started?'./boracay.jpg':undefined}
          src={started?'./boracay.mp4':undefined}
          onLoadedMetadata={e=>{if(mark.t>0)e.currentTarget.currentTime=mark.t}}
          onError={()=>fail(true)}
          aria-label="长滩岛三站。主路店至海滨店约 347 米，再到半岛酒店约 100 米。原创音乐，无对白。"/>
        {failed&&<div role="alert">短片暂时无法播放。
          <button onClick={()=>toggle('film')}>重试</button>
          <a href="./boracay.mp4" download>下载短片</a></div>}
      </figure>
      <figure className="bay-chart" hidden={film} aria-label="长滩岛白沙滩附近，北向上。点选门店查看依据">
        <div className="bay-scene">
          <BaseMap selected={visits.indexOf(site)}/>
          {visits.map(({x,y,id,index,short,stop})=><button key={id}
            className={'bay-pin bay-'+stop.brand} aria-label={'第 '+fmt(index+1)+' 站，'+names[stop.brand]+short}
            style={{left:x/10.24+'%',top:y/5.92+'%'}}
            onClick={()=>pick(id)} aria-pressed={site.id===id}>
            <i>{index-order[0].index+1}</i><b>{short}</b>
          </button>)}
          <span className="bay-sand-label" lang="en">WHITE BEACH</span>
          <span className="bay-scale" aria-hidden="true">100 米</span>
        </div>
        <Shore/>
        <svg className="bay-north" viewBox="0 0 20 44" fill="currentColor" aria-label="北向上">
          <path d="M6 11V2l8 9V2" stroke="currentColor" strokeWidth="2" fill="none"/>
          <path d="M10 16 1 42 10 36 19 42Z"/><path d="M10 17 10 36 19 42Z" fill="#fff9"/>
        </svg>
        <a className="bay-credit" href="https://www.openstreetmap.org/copyright" rel="noreferrer" target="_blank">© OpenStreetMap contributors</a>
      </figure>
      <div className="bay-legs" role="group" aria-label="补漏版双品牌路线，岛内三站的球面距离">
        <b>{fmt(metres[0]+metres[1])} 米</b>
        <span><span>两段</span>球面连线<br/>非步行距离</span>
        <div>{order.map(({id,short},i)=><div key={id}>
          {i!==0&&<small>{fmt(metres[i-1])} 米</small>}
          <button data-kind={order[i].stop.brand} className={site.id===id?'on':''} onClick={()=>pick(id)}
            aria-pressed={site.id===id} aria-label={'岛上第 '+(i+1)+' 站，'+short}>{i+1}</button>
        </div>)}</div>
      </div>
      <section className="bay-story" data-expanded={expanded}>
        <div className="bay-tools">
          <button onClick={()=>next(-1)} aria-label="上一家"><ChevronLeft/></button>
          <button onClick={()=>next(1)} aria-label="下一家"><ChevronRight/></button>
        </div>
        <div aria-live="polite" aria-atomic="true">
          <span><RouteSymbol brand={site.stop.brand}/>{names[site.stop.brand]} · 双品牌第 {fmt(site.index+1)} 站</span>
          <h3>{site.short}<small lang="en">{site.address}</small></h3>
        </div>
        <button className="bay-disclose" aria-expanded={expanded} aria-controls={details} onClick={()=>{
          expand(!expanded);
          requestAnimationFrame(()=>{
            const el=scroll.current;
            if(el)el.scrollTop=expanded?0:el.scrollHeight;
          });
        }}>{expanded?'收起':'门店资料与来源'}<ChevronDown/></button>
        <div className="bay-more" id={details}>
          <small lang="en">{site.address}</small>
          <p>{site.text}</p>
          {film&&<div className="bay-caption"><span>建筑高度示意</span><a href={REPO+'/releases/download/v1.7.0/one-way-feast-boracay-4k.mp4'} target="_blank" rel="noreferrer">下载 4K<ArrowUpRight/></a><a href={REPO+'/releases/download/v1.7.0/feast-boracay.zip'} target="_blank" rel="noreferrer">Blender 工程<ArrowUpRight/></a></div>}
          <div className="bay-refs">
            <span>核对依据</span>
            {[[site.url,'品牌目录'],[site.source,site.source.includes('openstreetmap')?'地图记录':'当地指南'],
              [REPO+'/tree/main/sources/field/dec_stores/map','底图数据']].map(([url,label])=>
              <a href={url} key={url} rel="noreferrer" target="_blank">{label}<ArrowUpRight/></a>)}
          </div>
        </div>
      </section>
    </div>
    <div className="bay-actions">
      <button onClick={()=>go(site.index)}>查看双品牌路线<ArrowRight/></button>
      <button onClick={()=>review(site.id)}>查漏手记<ArrowRight/></button>
    </div>
  </article>;
}
