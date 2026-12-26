import {useState,useMemo,useRef,useLayoutEffect,useEffect} from 'react';
import {ArrowUpRight,Check,ChevronRight,MapPinned,RotateCcw,Mountain,Layers2} from 'lucide-react';
import {type Data,type Route,type Stop,type Edition,names,editionNames,doubts,fmt,REPO,countryName} from './data';
import {routeFor} from './additions';
import {relief,projectRelief} from './relief';
import {cases,study,bypass,lens,loadMap,texturePaths,type Study} from './geography';
import './questions.css';

type Pack=Awaited<ReturnType<typeof loadMap>>;
type Pin=[number,number];
const places:Record<string,string>={
  'k-e7877f575a86f':'阿坝州','k-60f34d0bb4cd9':'拉萨','m-fd78e208e8b9e':'拉萨',
  'k-f824f3b3d8422':'越池','k-67ba20a75c5fd':'河内','k-8ae554e379a9d':'亚喀巴','k-a6c25007a7b5b':'沙姆沙伊赫',
  'k-820a54fd2b9d9':'景洪','k-9b62bd70b0d8c':'塔布克','m-de35e01f3744f':'沙姆沙伊赫',
  'k-8e1b0398dc840':'罗因','k-417a616dd63f0':'汶干','k-1c99e2bb58610':'塔布克',
  'm-7270c226ff0fc':'西宁','k-d1b8af8650126':'西宁'
};
const label=(p:Stop)=>doubts.get(p.id)?.city||(places[p.id]??(p.nearby?.[0]||p.city||p.region||p.country));
const editions:Edition[]=['record','control','plus','film'];
const signpost=['上一站','待核点','下一站'];
const stamp:Record<string,string>={'玉树':'YUSHU','达哈布':'DAHAB','山罗':'SƠN LA','青海':'QINGHAI'};
const km=(d:number)=>d<1?fmt(d*1000)+' 米':fmt(d,2)+' 公里';

export function useAngle(value:number){
  const [show,set]=useState(0);
  const last=useRef(0);
  useEffect(()=>{
    const then=performance.now(),start=last.current;
    if(window.matchMedia('(prefers-reduced-motion: reduce)').matches){
      last.current=value;set(value);return;
    }
    let raf=0;
    function tilt(now:number){
      const t=Math.max(0,Math.min(1,(now-then)/720));
      last.current=start+(value-start)*t*t*(3-2*t);
      set(last.current);
      if(t<1)raf=requestAnimationFrame(tilt);
    }
    raf=requestAnimationFrame(tilt);
    return ()=>cancelAnimationFrame(raf);
  },[value]);
  return show;
}

function Landscape({area,skip,pack,open}:{area:Study;skip:boolean;pack:Pack;open:()=>void}){
  const {photo,grid}=pack;
  const {spots,via,direct}=useMemo(()=>texturePaths(grid,area),[grid,area]);
  const wrap=useRef<HTMLDivElement>(null),canvas=useRef<HTMLCanvasElement>(null);
  const [size,setSize]=useState({width:600,height:420});
  const [depth,toggle]=useState(true);
  const [gpu,setGPU]=useState<ReturnType<typeof relief>>(null);
  useLayoutEffect(()=>{
    const el=wrap.current!;
    const measure=()=>setSize({width:Math.max(1,el.clientWidth),height:Math.max(1,el.clientHeight)});
    const r=new ResizeObserver(measure);
    r.observe(el);measure();
    const sheet=canvas.current!;
    const onLoss=(e:Event)=>{e.preventDefault();setGPU(null)};
    sheet.addEventListener('webglcontextlost',onLoss);
    const context=relief(sheet,photo,grid);
    setGPU(context);
    return ()=>{sheet.removeEventListener('webglcontextlost',onLoss);context?.dispose();r.disconnect()};
  },[photo,grid]);
  const angle=useAngle(depth&&gpu?46:0);
  const {width,height}=size;
  const v=lens(grid,spots,width,height,gpu?angle:0);
  const point=(q:Pin)=>projectRelief(grid,v,...q);
  const pins=spots.map(point);
  const path=(line:Pin[])=>'M'+line.map(q=>point(q).map(a=>a.toFixed(1)).join(',')).join('L');
  const lines=[path(via),path(direct)];
  const base=point([0,0]);
  useLayoutEffect(()=>{
    if(!gpu)return;
    const cv=canvas.current!,dpr=Math.min(devicePixelRatio||1,2.5);
    const w=Math.round(width*dpr),h=Math.round(height*dpr);
    if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h}
    gpu.draw(v);
  },[width,height,area,gpu,angle]);
  return <div ref={wrap} className="land-view">
    {!gpu&&<img aria-hidden="true" src={photo.src} alt="" style={{left:base[0],top:base[1],width:width/v.span}}/>}
    <canvas aria-hidden="true" ref={canvas} style={{opacity:gpu?1:0}}/>
    <div className="land-shade"/>
    <svg className="land-routes" viewBox={`0 0 ${width} ${height}`} role="img"
      aria-label={`${area.stops.map(label).join('、')}。当前${skip?'跳过':'经过'}中间一站。`}>
      {[skip?0:1,skip?1:0].map((idx,j)=><g key={idx} className={j?'land-bright':'land-other'} stroke={idx?'#fffdf8':'#fbcd49'} fill="none" strokeLinejoin="round" strokeLinecap="round">
        <path d={lines[idx]} stroke="#191715" strokeOpacity={.59} strokeWidth={j?6:4}/>
        <path d={lines[idx]} strokeWidth={j?3:2} strokeDasharray={j?'':'3 6'}/>
        {j===1&&<path className="land-flow" d={lines[idx]} stroke="#fff" strokeWidth="2.5" pathLength={70} strokeDasharray="2 68"/>}
      </g>)}
      {pins.map(([x,y],i)=><g key={i} transform={`translate(${x},${y})`}>
        {i===1&&<circle r="21" fill="#36211688" stroke="#ffc833" strokeDasharray="1 4" strokeWidth={2}/>}
        <circle r={i===1?12:10} fill={i===1?'#ffcb7f':'#fafafa'} stroke="#1f1d1b" strokeWidth={2}/>
        <text x={0} y={4.3} textAnchor="middle" fill="#24211f" fontWeight="700" fontSize="13">{['A','?','B'][i]}</text>
      </g>)}
    </svg>
    <span className="land-mark">{stamp[area.clue.city]} <span>/ {area.stops[1].lat.toFixed(2)}° N</span></span>
    <div className="land-tilt">{gpu&&<button aria-pressed={depth} onClick={()=>toggle(x=>!x)}>
      {depth?<Layers2/>:<Mountain/>}{depth?'俯视':'立体'}</button>}</div>
    <button className="land-focus" style={{left:pins[1][0],top:pins[1][1]}}
      aria-label={`在地球上查看${area.clue.city}记录`} onClick={open}/>
    <div className="land-key"><span className={!skip?'on':''}>经过 {km(area.first+area.last)}</span>
      <span className={skip?'on':''}>直连 {km(area.direct)}</span>
    </div>
  </div>;
}

function MapStudy({area,skip,open}:{area:Study;skip:boolean;open:()=>void}){
  const [photo,set]=useState<Pack|null>(null),[failed,error]=useState(false);
  const place=area.clue.key;
  useEffect(()=>{
    let valid=true;
    loadMap(place).then(p=>{if(valid)set(p)},()=>{if(valid)error(true)});
    return ()=>{valid=false};
  },[place]);
  if(!photo)return <div className="land-view land-load">
    {failed?'地形资料未载入，仍可核对站序和里程。':'正在展开地形…'}</div>;
  return <Landscape area={area} skip={skip} pack={photo} open={open}/>;
}

type Props={data:Data;which:Route;version:Edition;initial:string;apply:(r:Route,v:Edition,i:number)=>void};
export function Questions({data,which,version,initial,apply}:Props){
  const [brand,choose]=useState<Route>(which),[v,select]=useState(version);
  const [focus,show]=useState(initial),[gone,omit]=useState<string[]>([]);
  const seq=useMemo(()=>routeFor(data,brand,v),[data,brand,v]);
  const batch=useMemo(()=>study(seq),[seq]);
  const {index,clue}=batch.find(r=>r.clue.id===focus)||batch[0];
  const result=useMemo(()=>bypass(seq,gone),[seq,gone]);
  // In the combined route the two Chinese markers may be consecutive. Use the surviving neighbours.
  const area=useMemo(()=>{
    const rest=seq.filter(s=>!gone.includes(s.id)||s.id===clue.id);
    return study(rest).find(s=>s.clue.id===clue.id)!;
  },[clue.id,gone,seq]);
  const skip=gone.includes(clue.id);
  const swap=(key:string)=>omit(g=>g.includes(key)?g.filter(id=>id!==key):[...g,key]);
  const total=data.editions.stats[v].routes[brand].distance_km;
  function change(b:Route){
    if(brand===b)return;
    choose(b);omit([]);
    if(b!=='both'&&!clue.id.startsWith(b[0]))show(cases.find(q=>q.id.startsWith(b[0]))!.id);
  }
  const open=()=>apply(brand,v,index);
  return <section className="land-page">
    <div className="land-controls">
      <div className="land-radios" role="group" aria-label="选择要核查的路线">{(['both','kfc','mcd'] as Route[]).map(key=>
        <button key={key} data-brand={key} aria-pressed={brand===key} onClick={()=>change(key)}>{names[key]}</button>)}</div>
      <select value={v} aria-label="核查的站序" onChange={e=>select(e.target.value as Edition)}>
        {editions.map(x=><option key={x} value={x}>{editionNames[x]}</option>)}
      </select>
    </div>
    <div className="land-picks" role="group" aria-label="选择待核地点">
      {batch.map(({clue:q},i)=>
        <button key={q.id} aria-pressed={clue===q} onClick={()=>show(q.id)}>
          <small>{gone.includes(q.id)?'已跳过':'0'+(i+1)}</small>{q.city}
        </button>)}
    </div>
    <div className="land-main">
      <div>
        <MapStudy key={clue.key} area={area} skip={skip} open={open}/>
        <div className="land-neighbors">
          {area.stops.map((p,i)=><button key={p.id} onClick={()=>apply(brand,v,seq.indexOf(p))}>
            <small>{['A','?','B'][i]} · {signpost[i]}</small>
            <b>{label(p)}</b>
          </button>)}
        </div>
      </div>
      <div className="land-card">
        <div className="land-id">{countryName(clue.cc)}　/　{names[area.stops[1].brand]}　/　#{fmt(index+1)}</div>
        <h3>{clue.tag}</h3>
        <p>{clue.info}</p>
        <div className="land-links">
          <a target="_blank" rel="noreferrer" href={clue.url}>{clue.url.includes('openstreetmap')?'原始标注':clue.osm?'开店报道':'澳门名单'}<ArrowUpRight/></a>
          {clue.osm&&!clue.url.includes('openstreetmap')&&<a target="_blank" rel="noreferrer" href={'https://www.openstreetmap.org/node/'+clue.osm+'/history'}>原始标注<ArrowUpRight/></a>}
          <button onClick={open}><MapPinned/>到站查看</button>
        </div>
        <div className="land-choice">
          <div>{skip?'恢复本站会多走':'略过本站可少走'}</div>
          <strong>{km(area.saved)}</strong>
          <button onClick={()=>swap(clue.id)} aria-pressed={skip}>
            {skip?<Check/>:<ChevronRight/>}{skip?'已略过 · 点此恢复':'试着跳过'+clue.city}
          </button>
        </div>
      </div>
    </div>
    <div className="land-result">
      <div aria-live="polite">
        <span>{fmt(result.n)} 站 · 共 {fmt(result.km,2)} 公里</span>
        <b>{result.n===seq.length?'尚未跳过任何站':'跳过 '+(seq.length-result.n)+' 站，共少走 '+km(total-result.km)}</b>
      </div>
      {result.n!==seq.length?<button onClick={()=>omit([])}><RotateCcw/>重置</button>:
        <button onClick={()=>omit(batch.map(b=>b.clue.id))}>全部略过<ChevronRight/></button>}
    </div>
    <p className="fine">试算只改动所选站点，保留其余站序。跳过相邻两站时会重新连接前后两端。这里使用各版原始起点，不改变地球上的行程。
      <a href={REPO+'/tree/main/sources/questions'} target="_blank" rel="noreferrer">核对记录</a> ·
      地形起伏经过放大，连线按球面距离绘制。<a href={REPO+'/tree/main/studio/questions'} target="_blank" rel="noreferrer">Mapzen 地形数据</a>
    </p>
  </section>;
}
