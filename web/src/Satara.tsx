import {useEffect,useId,useLayoutEffect,useMemo,useRef,useState} from 'react';
import {Toggle} from '@base-ui/react/toggle';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {ArrowRight,ArrowUpRight,ChevronDown,ChevronRight,Play,Ruler,Subtitles} from 'lucide-react';
import {fmt,names,REPO,type Data} from './data';
import {RouteSymbol} from './RoutePicker';
import {sataraPlan,sataraCaptionParams} from './satara-plan';
import {ActiveCaption,useCaptions} from './Captions';
import {useMovieSound} from './useMovieSound';
import {ShortControls,ShortScreen} from './ShortControls';
import chinese from '../../docs/satara.vtt';
import english from '../../docs/satara.en.vtt';
import './satara.css';

export function SataraLink({open,chart=false}:{open:()=>void;chart?:boolean}){
  return <button className="island-link satara-link" onClick={open}
    aria-label={chart?'萨塔拉的两家店，查看测距图':'播放 20 秒 3D 短片，45 米外的下一站'}>
    <span><img src="./screen/satara.webp" alt="" width={60} height={40}/></span>
    <b>{chart?'萨塔拉两站':'萨塔拉 · 45 米'}<small>{chart?<><Ruler/>球面测距</>:<><Play fill="currentColor"/>3D 短片 · 00:20</>}</small></b>
    <ChevronRight/>
  </button>
}

type Plan=ReturnType<typeof sataraPlan>;
function Map({plan}:{plan:Plan}){
  const step=5.86,cx=340,cy=164;
  const grid=useId();
  const X=(x:number)=>cx+x*step,Y=(y:number)=>cy+y*step;
  const [x1,x2]=plan.mapPoints.map(([x])=>X(x));
  const ticks=Array.from({length:Math.floor(plan.offset/5)},(_,i)=>i+1);
  return <figure className="satara-map">
    <svg role="img" viewBox="0 0 720 405" aria-label="肯德基和麦当劳位于 48 号公路同一侧。正北指向画面右方偏下约 13 度。">
      <defs>
        <pattern id={grid} width={step*5} height={step*5} patternUnits="userSpaceOnUse">
          <path stroke="#e3d9ca" strokeWidth="1.35" fill="none" d={'M0 0 H'+(step*5)+' M0 0 V'+(step*5)}/>
        </pattern>
      </defs>
      <rect width="720" height="405" fill={'url(#'+grid+')'}/>
      {plan.roads.map(({way,slope,intercept,heading})=>{
        const d='M-20 '+Y(intercept+slope*(-20-cx)/step)+'L740 '+Y(intercept+slope*(740-cx)/step);
        return <g key={way}>
          <path d={d} fill="none" stroke="#c0b8a9" strokeWidth="46"/>
          <path d={d} fill="none" stroke="#fffdf9" strokeWidth="40"/>
          <path d={d} fill="none" stroke="#a59d92" strokeWidth="2.5" strokeDasharray="15 13"/>
          {[519,676].map(x=><path key={x} transform={'translate('+x+' '+Y(intercept+slope*(x-cx)/step)+') rotate('+
            (Math.atan(slope)*180/Math.PI+(heading===1?0:180))+')'} d="M-9 -9 L4 0 L-9 9" fill="none" stroke="#806f57" strokeWidth="4"/>)}
        </g>;
      })}
      <g transform="translate(599 294) rotate(-30)" textAnchor="middle">
        <rect x="-45" y="-22" width="90" height="44" rx="10" fill="#ffbc0d" stroke="#151515" strokeWidth="3"/>
        <text y="8" fontSize="23" fontWeight="850">NH 48</text>
      </g>
      <g transform={'translate(643 67) rotate('+plan.north+')'}>
        <path d="M0 -30 L14 17 L0 10 L-14 17 Z" fill="#202121"/>
        <path d="M0 -21 L10 12 L0 7Z" fill="#fff"/>
      </g>
      <text x="680" y="81" fontSize="23" fontWeight="800">N</text>
      <g className="satara-tape">
        <path d={'M'+x1+' '+cy+'H'+x2} stroke="#201b19" strokeWidth="7"/>
        <path d={'M'+x1+' '+cy+'H'+x2} stroke="#ffbc0d" strokeWidth="4"/>
      </g>
      <g className="satara-number" transform={'translate('+cx+' '+cy+')'} textAnchor="middle" fill="#171817">
        <text fontSize="48" fontWeight="850" y="-32">{fmt(plan.offset,2)} 米</text>
        <text fontSize="23" fontWeight="600" y="50">球面距离</text>
      </g>
      <g className="satara-ticks">{ticks.map(i=><path key={i} d={'M'+(x1+i*step*5)+' '+(cy-9)+'v18'} stroke="#1b1916" strokeWidth="3"/>)}</g>
      {plan.stops.map(({stop:p},i)=>{
        const x=i?x2:x1;
        return <g key={p.id} transform={'translate('+x+' '+cy+')'}>
          <g stroke="#141414" strokeWidth="4">
            {i?<circle r="23" fill="#ffbc0d"/>:<rect x="-22" y="-22" width="44" height="44" rx="5" fill="#e4002b"/>}
          </g>
          <circle r="6" fill={i?'#151515':'white'}/>
          <text x={i?39:-39} y="10" textAnchor={i?'start':'end'} fontSize="32" fontWeight="800">{names[p.brand]}</text>
          <text x={i?39:-39} y="42" textAnchor={i?'start':'end'} fontSize="22" fontWeight="550">{i?'Khed':'Wade'}</text>
        </g>
      })}
      <g transform="translate(45 315)">
        <path stroke="#211f18" strokeWidth="4" fill="none" d={'M0 -10V0h'+(10*step)+'v-10'}/>
        <text x={10*step+12} fontSize="22" fontWeight="700">10 米</text>
      </g>
    </svg>
    <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a>
  </figure>;
}

type Props={
  data:Data;mark:{t:number;lang:string;autoplay:boolean};film:boolean;showFilm:(ok:boolean)=>void;
  go:(i:number)=>void;review:(id:string)=>void;
};
const asset=REPO+'/releases/download/v1.8.0/one-way-feast-satara-4k.mp4';

export function Satara({data,mark,film,showFilm,go,review}:Props){
  const plan=useMemo(()=>sataraPlan(data),[data]);
  const player=useRef<HTMLVideoElement>(null);
  const [started,start]=useState(film);
  const [failed,fail]=useState(false);
  const [extra,expand]=useState(false);
  const scroll=useRef<HTMLDivElement>(null);
  const details=useId();
  const links=[
    ['肯德基门店页','restaurants.kfc.co.in'],
    ['麦当劳门店页','mcdelivery.co.in'],
    ['运营商 Westlife','linkedin.com'],
    ['麦当劳地址 · Swiggy','swiggy.com'],
    ['公路旧编号','openstreetmap.org/way/211854787']
  ].map(([label,host])=>({label,url:plan.refs.find(s=>s.includes(host))}));
  useMovieSound(player);
  const [tracks,setTracks]=useState<string[]>([]);
  const {language,choose}=useCaptions(player,mark,tracks);
  useEffect(()=>{
    if(!film||!/^https?:$/.test(location.protocol))return;
    const u=new URL(location.href);
    if(u.searchParams.get('view')!=='satara'||u.searchParams.get('clip')!=='1')return;
    sataraCaptionParams(u.searchParams,language);
    if(u.href!==location.href)history.replaceState(null,'',u);
  },[film,language]);
  useEffect(()=>{
    if(!started)return;
    // Blob URLs also work in the offline atlas opened from the file system.
    const urls=[chinese,english].map(text=>URL.createObjectURL(new Blob([text],{type:'text/vtt;charset=utf-8'})));
    setTracks(urls);
    return ()=>urls.forEach(url=>URL.revokeObjectURL(url));
  },[started]);
  useLayoutEffect(()=>{
    const el=player.current!;
    if(film&&mark.autoplay){
      mark.autoplay=false;
      if(el.error)el.load();
      void el.play().catch(()=>{/* The play button remains available. */});
    }
    return ()=>el.pause();
  },[film,mark]);
  const toggle=(next:'film'|'map')=>{
    if(next==='film'){
      start(true);
      fail(false);
      mark.autoplay=true;
    }else mark.autoplay=false;
    showFilm(next==='film');
  };
  const originalTop=useRef(0);
  return <article className="satara-body">
    <div className="satara-scroll" ref={scroll}>
      <div className="bay-intro"><div><b>印度 · 萨塔拉</b><small lang="en">SATARA</small></div>
        <ToggleGroup<'map'|'film'> className="ev-scope bay-switch" aria-label="查看萨塔拉两站" value={[film?'film':'map']}
          onValueChange={v=>{if(v[0])toggle(v[0])}}>
          <Toggle value="film"><Play/>短片</Toggle>
          <Toggle value="map"><Ruler/>测距图</Toggle>
        </ToggleGroup>
      </div>
      <div className="satara-projector">
        <div className="satara-reel" hidden={!film}>
          <video ref={player} aria-label="45 米外的下一站，20 秒 Blender 微缩短片" playsInline
            poster={started?'./satara.jpg':undefined} src={started?'./satara.mp4':undefined} preload={started?'metadata':'none'}
            onLoadedMetadata={e=>{
              if(mark.t>0&&mark.t<20)e.currentTarget.currentTime=mark.t;
              choose(mark.lang);
            }}
            onEnded={()=>{mark.t=0}}
            onTimeUpdate={e=>{mark.t=e.currentTarget.ended?0:e.currentTarget.currentTime}}
            onError={()=>fail(true)} onPlay={()=>fail(false)}>
            {tracks[0]&&<track kind="captions" src={tracks[0]} srcLang="zh" label="简体中文"/>}
            {tracks[1]&&<track kind="captions" src={tracks[1]} srcLang="en" label="English"/>}
          </video>
          {film&&!failed&&<ShortScreen player={player}/>}
          {failed&&<div className="satara-error">未能读取短片
            <button onClick={()=>{const v=player.current!;v.load();void v.play().catch(()=>{})}}>重试</button>
            <a href="./satara.mp4" download>下载</a></div>}
        </div>
        {film&&!!tracks.length&&!!language&&!failed&&<ActiveCaption movie={player} language={language}/>}
        {film&&!failed&&<ShortControls player={player} seconds={20}/>}
        {!film&&<Map plan={plan}/>}
      </div>
      <div className="satara-legs" aria-label="两家一起 · 连续两站">
        {plan.stops.map(({index,stop:p})=><button key={p.id} onClick={()=>go(index)}
          aria-label={'去联合路线第 '+fmt(index+1)+' 站，'+names[p.brand]}>
          <RouteSymbol brand={p.brand}/>
          <span><b>{names[p.brand]}</b><small>第 {fmt(index+1)} 站</small></span>
          <ChevronRight aria-hidden/>
        </button>)}
        <div><b>联合路线</b><ArrowRight aria-hidden/></div>
      </div>
      <section className="satara-note">
        <h3>同一个地号，两家店</h3>
        <p>门店地址都写着 313/4。肯德基写的是 Wade，麦当劳写的是 Khed。图中标的是两家店的参考点，实际入口和步行距离仍待核实。</p>
        <button className="satara-more" aria-expanded={extra} aria-controls={details} onClick={event=>{
          const el=scroll.current;
          const button=event.currentTarget;
          if(el&&!extra)originalTop.current=el.scrollTop;
          expand(!extra);
          if(el)requestAnimationFrame(()=>{
            const y=button.getBoundingClientRect().top-el.getBoundingClientRect().top;
            const target=extra?originalTop.current:el.scrollTop+Math.max(0,y-el.clientHeight*.42);
            el.scrollTo({top:target,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
          });
        }}>核对门牌和距离<ChevronDown/></button>
        <div id={details} hidden={!extra}>
          <p>肯德基列出 02 号铺。这段公路从 NH4 改为 NH48。图上两个方向的道路按地图中心线绘制，路宽和短片中的建筑为示意。</p>
          {plan.next?.id==='m-1044bc6267c28'&&<p>再下一站是 Bhor 的麦当劳，球面距离 {fmt(plan.afterKm,2)} 公里。</p>}
          <div className="satara-coords">
            {plan.stops.map(({stop:p})=><div key={p.id}><RouteSymbol brand={p.brand}/><b>{names[p.brand]}</b>
              <span>{p.lat.toFixed(6)}° N</span><span>{p.lon.toFixed(6)}° E</span></div>)}
          </div>
          <div className="satara-cites">
            {links.filter(l=>l.url).map(l=><a key={l.label} href={l.url} target="_blank" rel="noreferrer">{l.label}<ArrowUpRight/></a>)}
          </div>
        </div>
      </section>
    </div>
    <footer className="satara-actions">
      <button onClick={()=>review(plan.stops[1].stop.id)}>查漏手记<ChevronRight/></button>
      {film&&!failed&&<label className="satara-subtitles">
        <Subtitles/><select aria-label="字幕语言" value={language} onChange={e=>choose(e.currentTarget.value)}>
          <option value="">字幕关</option><option value="zh">中文</option><option value="en">English</option>
        </select>
      </label>}
      <a href={asset}>下载 4K 短片<ArrowUpRight/></a>
    </footer>
  </article>;
}
