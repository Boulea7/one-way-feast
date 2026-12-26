import {useMemo,useState} from 'react';
import {ArrowRight, ArrowUpRight, Check, ChevronRight, Download, MapPin, MapPinPlus, RotateCcw} from 'lucide-react';
import {type Data, type Stop,type Route,type Brand,REPO,names,fmt,distance,totals,downloadRoute} from './data';
import {update,additions,ordered,single,offsets,manualStop} from './additions';
import {routeOrder} from './RoutePicker';
import './updates.css';

const plus=(b:Route)=>Number(update.routes[b].upper_added_km);
const present=(km:number)=>km<.1?fmt(km*1000,1)+' 米':fmt(km,2)+' 公里';
const title=(s:Stop)=>s.cc==='GB'?'Fraserburgh':s.cc==='JP'?'大阪 · 天満駅前店':s.name;
type Change=(brand:Route,extended:boolean,at?:number)=>void;

const maxAdded=Math.max(...routeOrder.map(plus));

function Review({b,show,extended,change,rio}:{b:Route;show:(b:Route)=>void;extended:boolean;change:Change;rio:()=>void}){
  const plan=update.routes[b];
  return <>
    <div className="update-intro" aria-live="polite" aria-atomic="true">
      <span>{names[b]} · 在影片版中加进 {plan.insertions.length} 站</span>
      <div>多走 <strong>{fmt(plus(b),3)}</strong> 公里</div>
      <p>{b!=='mcd'&&'巴西 23 家、韩国 10 家肯德基'}{b==='both'&&'，'}{b!=='kfc'&&'苏格兰和大阪各 1 家麦当劳'}。保留原来的站序，找出绕路最少的插入位置。</p>
    </div>
    <div role="group" aria-label="切换补站路线" className="update-options">
      {routeOrder.map(k=><button key={k} aria-pressed={k===b} onClick={()=>show(k)}>
        <span>{names[k]}{k===b&&<Check/>}</span>
        <strong>+{fmt(plus(k),3)} <small>公里</small></strong>
        <i aria-hidden="true"><i className={k} style={{width:plus(k)/maxAdded*100+'%'}}/></i>
      </button>)}
    </div>
    <div className="update-main">
      <div><b>{fmt(plan.count)} 站</b><span>{fmt(plan.distance_km,2)} 公里</span></div>
      <button onClick={()=>change(b,true)} className="action">看补站版<ArrowRight/></button>
    </div>
    <button className="rio-entry" onClick={rio}><span>两家一起走，为什么加进巴西的 23 家肯德基只多走 <b>1.92 公里</b>？</span><ChevronRight/></button>
    <p className="fine">点开任一站查看证据。{b!=='mcd'&&'巴西点比对了商场范围和目录，韩国点有商铺登记与同址招聘。'}{b!=='kfc'&&'苏格兰有品牌目录，大阪采用街区代表点。'}营业与准入仍需确认。</p>
    <div className="update-list">
      {plan.insertions.map(({seq,id})=>{
        const s=additions.get(id)!;
        return <button key={id} onClick={()=>change(b,true,seq-1)}>
          <span>#{fmt(seq)}</span><i className={s.brand}/><div><strong>{title(s)}</strong><small>{s.address}</small></div><ChevronRight/>
        </button>;
      })}
    </div>
    <p className="fine">在保留旧站顺序的前提下，已验证这 {plan.insertions.length} 站的插法唯一最短。<b>允许重排所有门店时仍可能更短。</b> 原片、印刷图和研究图表继续采用 12 月 19 日版。<a target="_blank" rel="noreferrer" href={REPO+'/tree/main/data/updates'}>证据与计算 ↗</a></p>
    <div className="actions">
      <button className="soft" onClick={()=>change(b,false)}><RotateCcw/>{extended?'还原影片版':'查看影片版'}</button>
      <a className="soft" href={REPO+'/blob/main/data/updates/'+b+'.csv'} target="_blank" rel="noreferrer">逐站表<ArrowUpRight/></a>
    </div>
  </>;
}

function Sketch({seq,index,q}:{seq:Stop[];index:number;q:Stop}){
  const a=seq[index-1],b=seq[index],legs=[a,b].filter(Boolean);
  const raw=legs.map(s=>offsets(q,s));
  const r=Math.max(...raw.map(p=>Math.hypot(p.x,p.y)),.025);
  const xy=raw.map(p=>({x:132+95*p.x/r,y:112+95*p.y/r}));
  const old=a&&b?distance(a,b):0;
  const numbers=[a&&distance(a,q),b&&distance(q,b)];
  const ink=q.brand==='mcd'?'#ffbc0d':'#ff344c';
  return <div className="insert-sketch">
    <svg viewBox="0 0 264 224" role="img" aria-label="以新站为圆心的等距投影，正北向上。虚线是原路线，实线是新路线。">
      {[24,48,72,96].map(ring=><circle key={ring} cx="132" cy="112" r={ring} fill="none" stroke="#dcd9d62b"/>)}
      <path d="M132 16V208M36 112H228" stroke="#dcd9d638" strokeDasharray="2 3"/>
      <path d="M236 38L241 23L246 38L241 35Z" fill="#bbb6b1"/>
      <text x={241} y={18} textAnchor="middle">N</text>
      {xy.length===2&&<line x1={xy[0].x} x2={xy[1].x} y1={xy[0].y} y2={xy[1].y} stroke="#b8b3ae" strokeWidth="1.5" strokeDasharray="4 4"/>}
      {xy.map(({x,y},i)=><g key={i}>
        <path d={'M132 112L'+x+' '+y} fill="none" stroke={ink} strokeWidth="2.5" strokeLinecap="round" pathLength="1"/>
        <circle cx={x} cy={y} r="5" fill="#f9f6e9" stroke="#23211f" strokeWidth="1.75"/>
        <text x={x+(i||!a?10:-10)} y={y+4} textAnchor={i||!a?'start':'end'}>{i||!a?'B':'A'}</text>
      </g>)}
      <circle cx="132" cy="112" r="15" fill={ink} fillOpacity=".2"/>
      <circle cx="132" cy="112" r="6.5" fill={ink} stroke="#fff5ee" strokeWidth="2"/>
    </svg>
    <div className="sketch-info">
      <span>加在第 {fmt(index+1)} 站</span>
      {a&&<div>A → 新站<b>{present(numbers[0])}</b></div>}
      {b&&<div>新站 → B<b>{present(numbers[1])}</b></div>}
      {a&&b&&<div>原 A → B<b>{present(old)}</b></div>}
      <small>外圈 {present(r)} · 北向上</small>
    </div>
  </div>;
}
function Trial({data}:{data:Data}){
  const scotland=update.extra[0];
  const [lat,setLat]=useState(scotland.lat),[lon,setLon]=useState(scotland.lon);
  const [brand,setBrand]=useState<Brand>('mcd'),[joint,setJoint]=useState(true);
  const q=useMemo(()=>manualStop(brand,lat,lon),[brand,lat,lon]);
  const mode=joint?'both':brand;
  const seq=useMemo(()=>ordered(data,mode,false),[data,mode]);
  const step=useMemo(()=>q?single(seq,q):null,[seq,q]);
  function download(){
    if(!q||!step)return;
    const next=seq.slice();
    next.splice(step.index,0,q);
    downloadRoute(next,totals(next),mode);
  }
  return <>
    <p>把一个位置加进影片版。固定其他站的顺序，比较两端和中间每个空位，选出增加里程最少的一个。</p>
    <div className="sample-choices">
      <span>试一试</span>
      {['GB','JP','KR','BR'].map(cc=>{
        const example=update.extra.find(x=>x.country===cc)!;
        return <button key={cc} aria-pressed={lat===example.lat&&lon===example.lon&&brand===example.brand} onClick={()=>{setLat(example.lat);setLon(example.lon);setBrand(example.brand as Brand)}}>{cc==='KR'?'龟尾':cc==='JP'?'大阪':cc==='BR'?'伊瓜苏':'弗雷泽堡'}</button>;
      })}
    </div>
    <div className="trial-coords">
      <label>品牌<select value={brand} onChange={e=>setBrand(e.target.value as Brand)}><option value="mcd">麦当劳</option><option value="kfc">肯德基</option></select></label>
      <label>纬度<input aria-label="纬度" autoComplete="off" inputMode="text" maxLength={23} value={lat} onChange={e=>setLat(e.target.value)}/></label>
      <label>经度<input aria-label="经度" autoComplete="off" inputMode="text" maxLength={23} value={lon} onChange={e=>setLon(e.target.value)}/></label>
    </div>
    <div className="update-switch" role="group" aria-label="试算范围">
      <button aria-pressed={joint} onClick={()=>setJoint(true)}>两家一起</button>
      <button aria-pressed={!joint} onClick={()=>setJoint(false)}>只吃{names[brand]}</button>
    </div>
    {q&&step?<div className="trial-result">
      <div className="trial-cost" aria-live="polite"><span>全程多走</span><b>+{present(step.extra)}</b></div>
      <Sketch seq={seq} index={step.index} q={q}/>
      <p className="fine">最近的{names[brand]}是原第 {fmt(step.nearest+1)} 站，相距 {present(step.near)}。{step.near<.12&&<strong>同品牌点很近，请先确认是否重复。</strong>}</p>
      <div className="actions"><button className="action" onClick={download}><Download/>导出试算路线</button></div>
    </div>:<p role="status">请输入十进制度数。纬度在 −90 到 90 之间，经度在 −180 到 180 之间。</p>}
    <p className="fine">输入 WGS84 坐标。圆心是新增位置，虚线连接原来相邻的站点。坐标只在本页内计算，导出的 CSV 包含此坐标。试算不核查营业、重叠和重名。</p>
  </>;
}

export function Updates({data,which,extended,change,rio}:{data:Data;which:Route;extended:boolean;change:Change;rio:()=>void}){
  const [trial,setTrial]=useState(false);
  const [route,choose]=useState(which);
  const [started,start]=useState(false);
  return <div className="update-page">
    <div className="update-switch" role="group" aria-label="补站方式">
      <button aria-pressed={!trial} onClick={()=>setTrial(false)}><MapPin/>新收录 {update.extra.length} 站</button>
      <button aria-pressed={trial} onClick={()=>{start(true);setTrial(true)}}><MapPinPlus/>试加一站</button>
    </div>
    {!trial&&<Review b={route} show={choose} extended={extended} change={change} rio={rio}/>}
    {started&&<div hidden={!trial}><Trial data={data}/></div>}
  </div>;
}
