import {useId} from 'react';
import {ArrowUpRight,ChevronLeft,ChevronRight,MapPin} from 'lucide-react';
import {distance,fmt,REPO} from './data';
import {evidencePlot,locality,type Directory,type Match,type Place} from './china-directory';
import './pin-comparison.css';

function metres(km:number){
  return fmt(1000*km)+' 米';
}

function Plot({focus,a,b}:{focus:Place;a:Match;b:Match}){
  const key=useId();
  const {badges,bar,pixels}=evidencePlot(focus,a,b);
  const [o,ref,near]=badges;
  const x=o.point.x,y=o.point.y;
  const angle=(p:typeof o.point)=>Math.atan2(p.y-y,p.x-x);
  const aligned=near&&Math.cos(angle(near.point)-angle(ref.point))>Math.cos(.12);
  const label='以目录格点为原点，正北向上。引用编号的 A 站距格点约 '+metres(a.km)+
    (near?'，最近的 B 站距格点约 '+metres(b.km):'，也是最近的一站');
  const pair=near&&[ref.point,near.point].map(p=>p.x+','+p.y).join(' ');
  return <svg role="img" aria-label={label} viewBox="0 0 396 252" className="cp-diagram">
    <defs>
      <pattern id={key+'-lines'} width={pixels/2} height={pixels/2} patternUnits="userSpaceOnUse" x={x} y={y}>
        <path fill="none" stroke="#fff" strokeOpacity=".19" strokeWidth=".9" d={'M0 '+pixels/2+'V0H'+pixels/2}/>
        <circle r="1.9" fill="#ffebd4" opacity=".57"/>
      </pattern>
      <linearGradient id={key+'-red'} x1=".15" y1="0" x2=".58" y2="1">
        <stop stopColor="#ff8c79"/><stop offset="1" stopColor="#e4002b"/>
      </linearGradient>
    </defs>
    <rect width="396" height="252" fill={'url(#'+key+'-lines)'}/>
    {Array.from({length:Math.ceil(420/pixels)},(_,i)=><circle key={i} cx={x} cy={y} r={(i+1)*pixels}
      fill="none" stroke="#f7dfbd" strokeOpacity={i%2?.18:.1}/>)}
    <path d={'M0 '+y+'h396M'+x+' 0v252'} stroke="#ffe5be" strokeOpacity=".32" strokeDasharray="4 5"/>
    {pair&&<polygon points={x+','+y+' '+pair} fill={'url(#'+key+'-red)'} fillOpacity=".21" stroke="#f7ba9b" strokeWidth="1.25" strokeDasharray="2 4"/>}
    {badges.slice(1).reverse().map(({point,key})=><g key={key}>
      <path d={'M'+x+' '+y+'L'+point.x+' '+point.y} stroke="#150d0a" strokeWidth="5" fill="none"/>
      <path className="cp-draw" d={'M'+x+' '+y+'L'+point.x+' '+point.y} pathLength="1"
        stroke={key==='A'?'#ff5262':'#ffedc9'} strokeWidth={key==='A'?3:2} fill="none"/>
    </g>)}
    {aligned&&<path d={'M'+x+' '+y+'L'+near.point.x+' '+near.point.y}
      stroke="#ffedc9" strokeWidth="2.4" strokeDasharray="5 6" strokeLinecap="round" fill="none"/>}
    <g fill="#f8ecdd" fontSize="12.5" fontWeight="680" textAnchor="middle">
      <text x="19" y="22">N</text><path d="M19 27l6.5 20-6.5-5-6.5 5z"/>
      <path d={'M16 230v6h'+pixels+'v-6'} fill="none" stroke="#fff2de" strokeWidth="1.9"/>
      <text x={40+pixels} y="240">{bar} m</text>
    </g>
    {badges.map(({label,point,key},i)=><g key={key}>
      <path d={'M'+point.x+' '+point.y+'L'+label.x+' '+label.y} stroke="#fff0df" strokeWidth="1"/>
      {i===0?<g transform={'translate('+x+' '+y+')'}>
        <circle r="9.5" stroke="#ffd56f" strokeWidth="1.5" fill="#1d1916"/>
        <circle r="4" fill="#ffbc0d"/>
        <path d="M0-13v5M0 13v-5M-13 0h5M13 0h-5" stroke="#ffbc0d" strokeWidth="2"/>
      </g>:<circle cx={point.x} cy={point.y} r="5.5" stroke="#231e19" strokeWidth="2" fill={i===1?'#ff5262':'#ffedc9'}/>}
      <g transform={'translate('+label.x+' '+label.y+')'}>
        <rect x={i===0?-21:-13} y="-13" width={i===0?42:26} height="26" rx={i===0?6:13}
          fill={i===1?'#d90028':i===0?'#ffbc0d':'#fff4dd'} stroke={i===1?'#ffb8b8':'#211a0f'} strokeWidth="1"/>
        <text textAnchor="middle" fontSize={i===0?13:16} fontWeight="780" y="5" fill={i===1?'white':'#181511'}>{key}</text>
      </g>
    </g>)}
  </svg>;
}

function Entry({sample,tag,caption,code,visit}:{sample:Match;tag:'A'|'B';caption:string;code?:string;visit:(i:number)=>void}){
  const {stop,seq,km}=sample;
  const title=stop.name.replace(/^肯德基 · /,'');
  const detail=stop.address&&stop.address!==title?stop.address:
    [...new Set([stop.region,stop.city].filter(v=>v&&v!==title))].join(' · ');
  const flag=stop.flags.split('|').includes('check');
  const label=caption+'，肯德基第 '+fmt(seq)+' 站，'+title+(detail?'，'+detail:'');
  return <button type="button" className="cp-entry" data-point={tag} onClick={()=>visit(seq-1)} aria-label={'查看'+label}>
    <span className="cp-point">{tag}</span>
    <span>
      <span className="cp-kind">{caption}{code&&<b>{code}</b>} {flag&&<em>待核</em>}</span>
      <strong dir="auto">{title}</strong>
      {detail&&<span className="cp-address" dir="auto">{detail}</span>}
      <span className="cp-link">肯德基第 {fmt(seq)} 站<ChevronRight/></span>
    </span>
    <span className="cp-dist">距格点约<b>{metres(km)}</b></span>
  </button>;
}

type Props={focus:Place;index:Directory;select:(id:string)=>void;visit:(i:number)=>void};
export default function PinComparison({focus,index,select,visit}:Props){
  const linked=index.evidence.get(focus.id)!;
  const near=index.matches.get(focus.cell)!;
  const offset=index.exceptions.indexOf(focus);
  const n=index.exceptions.length;
  const shared=offset<0;
  const heading=shared?'店号与距离指向同一站':'店号与距离指向不同站';
  function show(i:number){select(index.exceptions[(i+n)%n].id)}
  return <div className="cp-main">
    <figure className="cp-chart">
      <figcaption><strong>{focus.id}</strong> <span>{locality(focus)} · {focus.name}</span></figcaption>
      <Plot key={focus.id} focus={focus} a={linked} b={near}/>
      <div className="cp-legend">
        <span><i/>目录格点</span>
        <span><i aria-hidden="true">A</i>编号引用站</span>
        {!shared&&<span><i aria-hidden="true">B</i>最近站</span>}
      </div>
    </figure>
    <section className="cp-readout">
      <div className="cp-browse">
        {shared?<button onClick={()=>show(0)}>查看 {n} 个不同站案例<ChevronRight/></button>:<>
          <span>店号与最近站对照</span>
          <div role="group" aria-label="比较不同站的案例">
            <button aria-label="上一个不同站案例" onClick={()=>show(offset-1)}><ChevronLeft/></button>
            <span>{offset+1} / {n}</span>
            <button aria-label="下一个不同站案例" onClick={()=>show(offset+1)}><ChevronRight/></button>
          </div>
        </>}
      </div>
      <div aria-live="polite" aria-atomic="true">
        <h3>{heading}</h3>
        <p className="cp-caveat">格点经纬度只保留两位小数，最近站未必对应店号。</p>
        <Entry sample={linked} code={focus.id} visit={visit} caption="引用该编号" tag="A"/>
        {!shared&&<Entry sample={near} code={index.references.get(near.stop.id)} visit={visit} caption="离格点最近" tag="B"/>}
        <p className="cp-explain">{shared?'编号和距离两种查法都指向 A 站。':
          <>A、B 两站相距约 <b>{metres(distance(linked.stop,near.stop))}</b>。{focus.id==='GZ3159'?'两处都写 101 铺，路名、楼名和编号各不相同。':null}</>}
          {!shared&&linked.km-near.km<.01?'两站到格点的距离只差约 '+metres(linked.km-near.km)+'，实际远近待核。':null}
          距离按地图参考点计算，不能据此确认同店。</p>
      </div>
      <a className="cp-ledger" target="_blank" rel="noreferrer" href={REPO+'/blob/main/sources/regional/citations.csv'}>
        <MapPin/>核对路线依据栏的 {index.evidence.size} 个店号<ArrowUpRight/>
      </a>
    </section>
  </div>;
}
