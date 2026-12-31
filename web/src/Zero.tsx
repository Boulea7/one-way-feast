import {useEffect,useRef,useState,type RefObject} from 'react';
import {ArrowUpRight,ChevronRight,Play} from 'lucide-react';
import {REPO,type Data} from './data';
import {routeFor} from './additions';
import PairGallery from './PairGallery';
import {pairs,pairIndex,filmPair,type PairRoute} from './pair-gallery';
import {useShortReel,type ReelMark} from './useShortReel';
import chinese from '../../docs/zero.vtt';
import english from '../../docs/zero.en.vtt';
import thai from '../../docs/zero.th.vtt';
import './zero.css';

const short={
  view:'zero',file:'zero',seconds:32,title:'零米，要走多久？秦皇岛和曼谷的 32 秒微缩短片',
  captions:[{lang:'zh',label:'简体中文',text:chinese},{lang:'en',label:'English',text:english},
    {lang:'th',label:'ไทย',text:thai}]
};
const release=REPO+'/releases/download/v1.9.0/one-way-feast-zero-';
const scenes=[
  {city:'秦皇岛',t:4,label:'00:04'},
  {city:'曼谷',t:12,label:'00:12'}
];

export function zeroBookmark(q:URLSearchParams):ReelMark{
  const active=q.get('view')===short.view;
  const t=Number(q.get('t')),lang=active?q.get('lang'):'';
  return {t:active&&t>0&&t<short.seconds?t:0,lang:lang&&short.captions.some(c=>c.lang===lang)?lang:'',autoplay:false};
}

export function ZeroLink({open}:{open:()=>void}){
  return <button className="island-link zero-link" onClick={open} aria-label="播放 3D 短片，零米，要走多久？32 秒">
    <span><img src="./screen/zero.webp" alt="" width={90} height={51}/></span>
    <b>零米，要走多久？<small><Play fill="currentColor" aria-hidden/>秦皇岛 · 曼谷　00:32</small></b>
    <ChevronRight aria-hidden/>
  </button>;
}

type Props={data:Data;mark:ReelMark;go:(index:number)=>void;initialPair:string;onPairChange:(id:string)=>void};

export function Zero({data,mark,go,initialPair,onPairChange}:Props){
  const {reel,subtitles}=useShortReel(short,mark);
  const body=useRef<HTMLElement>(null);
  return <article ref={body} className="satara-body zero-body">
    <div className="satara-scroll">
      {reel}
      <Evidence key={initialPair} body={body} route={routeFor(data,'both','fieldcheck')}
        mark={mark} initialPair={initialPair} onPairChange={onPairChange} go={go}/>
    </div>
    <footer className="satara-actions">
      {subtitles}
      <a href={release+'studio.zip'} aria-label="下载 Blender 工程">Blender 工程<ArrowUpRight aria-hidden/></a>
      <a href={release+'4k.mp4'}>下载 4K<ArrowUpRight aria-hidden/></a>
    </footer>
  </article>;
}

function Evidence({route,body,mark,go,initialPair,onPairChange}:Omit<Props,'data'>&{
  route:PairRoute;body:RefObject<HTMLElement|null>;
}){
  const initial=initialPair||filmPair(mark.t);
  const [scope,display]=useState({count:pairs.length,label:'组同坐标门店'});
  function onFilter(count:number,added:boolean,searching:boolean){
    display({count,label:searching?'组匹配结果':added?'组新增门店':'组同坐标门店'});
  }
  const [start,reset]=useState(()=>({key:initial,turn:0}));
  const [selected,setSelected]=useState(()=>pairIndex(initial));
  // A supplied deep link or hands-on research always takes precedence
  // over the film. Never change a group while its form has focus.
  const follow=useRef(!initialPair);
  const cue=useRef(filmPair(mark.t));
  useEffect(()=>{
    const video=body.current?.querySelector('video');
    if(!video)return;
    function update(){
      if(!follow.current||!video?.readyState||video.ended)return;
      const city=filmPair(video.currentTime);
      if(city===cue.current)return;
      cue.current=city;
      reset(old=>({key:city,turn:old.turn+1}));
      setSelected(pairIndex(city));
    }
    video.addEventListener('timeupdate',update);
    video.addEventListener('seeked',update);
    return ()=>{
      video.removeEventListener('timeupdate',update);
      video.removeEventListener('seeked',update);
    };
  },[body]);
  function selectPair(id:string|null){
    follow.current=false;
    // A search miss clears the scene highlight, but it is not a new deep link.
    if(id===null){setSelected(-1);return}
    setSelected(pairIndex(id));
    onPairChange(id);
  }
  function locate(city:string,t:number){
    const pair=pairs[pairIndex(city)];
    // Preserve playback state and keyboard focus. Also handle taps before
    // metadata arrives, when useShortReel is still waiting to seek.
    const video=body.current?.querySelector('video');
    if(video&&!video.error){
      mark.t=t;
      if(video.readyState)video.currentTime=t;
    }
    const scroll=body.current?.querySelector('.satara-scroll');
    if(scroll&&scroll.scrollTop>0)scroll.scrollTop=0;
    onFilter(pairs.length,false,false);
    reset(old=>({key:pair.title,turn:old.turn+1}));
    selectPair(pair.stops[0].id);
  }
  function visit(id:string){
    const index=route.findIndex(stop=>stop.id===id);
    if(index>=0){
      const pair=pairs[pairIndex(id)];
      onPairChange(pair.stops[0].id);
      go(index);
    }
  }
  return <div className="zero-notes">
    <div className="zero-heading">
      <h3><b>{scope.count}</b> {scope.label}</h3>
      <div role="group" aria-label="片中两地">
        {scenes.map(({city,t,label})=>
          <button key={city} aria-controls="pair-gallery" aria-current={selected===pairIndex(city)?true:undefined} onClick={()=>locate(city,t)}
            aria-label={'定位短片第 '+t+' 秒并查看'+city+'门店'}>
            {city}<time dateTime={'PT'+t+'S'}>{label}</time>
          </button>)}
      </div>
    </div>
    <div onFocusCapture={()=>{follow.current=false}} onPointerDownCapture={()=>{follow.current=false}}>
      <PairGallery onFilter={onFilter} key={start.turn} route={route} initialPair={start.key} onVisit={visit} onPairChange={selectPair}/>
    </div>
  </div>;
}
