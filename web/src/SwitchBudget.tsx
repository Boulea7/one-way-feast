import {useMemo,useState} from 'react';
import {fmt,REPO,type Data} from './data';
import {switches as proof,floorCm,envelope} from './changes';
import './changes.css';

const CM=100000;
const {minimum_switches:lo,maximum_switches:hi,route_upper_cm:limit,route_switches:actual,count_upper:total}=proof;
const keyPlaces:[string,number][]=[['只换一次',1],['换一万次',10000],['已发布路线',actual],['尽量交替',total]];

function Ruler({count,set}:{count:number;set:(n:number)=>void}){
  const where=(k:number)=>100*(k-1)/(total-1)+'%';
  return <div className="change-ruler">
    <div className="change-scale" aria-hidden>
      <i style={{left:where(lo),right:where(total+1-hi)}}/>
      <b style={{left:where(actual)}}/>
    </div>
    <input type="range" min={1} max={total} value={count} onChange={e=>set(e.currentTarget.valueAsNumber)}
      aria-label="指定换品牌次数" aria-valuetext={fmt(count)+' 次'}/>
    <div className="change-ends" aria-hidden><span>1 次</span><span>{fmt(total)} 次</span></div>
  </div>
}

function Profile({count,set}:{count:number;set:(n:number)=>void}){
  const points=useMemo(envelope,[]);
  const heights=points.map(p=>p[1]);
  const min=Math.floor(Math.min(...heights)/(10000*CM))*10000*CM;
  // Keep the one-switch case on the same scale as the rest of the chart.
  const crest=Math.max(...points.filter(p=>p[0]>1).map(p=>p[1]));
  const max=Math.max(limit+25000*CM,Math.ceil(Math.max(crest,proof.one_switch_lower_cm)/(10000*CM))*10000*CM);
  const x=(k:number)=>600*(k-1)/(total-1);
  const y=(n:number)=>8+124*(1-(Math.min(n,max)-min)/(max-min));
  const path=points.slice(1).map(([i,cm])=>x(i)+','+y(cm)).join(' ');
  const floor=floorCm(count);
  const place=(clientX:number,el:HTMLDivElement)=>{
    const r=el.getBoundingClientRect();
    set(1+Math.round(Math.max(0,Math.min(1,(clientX-r.left)/r.width))*(total-1)));
  };
  return <div className="change-visual">
    <div className="change-caption">
      <span>里程下界</span>
      <span className="ref-line">当前约 {fmt(Math.round(limit/CM))} 公里</span>
    </div>
    <div className="change-chart" aria-hidden onPointerDown={e=>{
      if(e.button!==0)return;
      e.currentTarget.setPointerCapture(e.pointerId);
      place(e.clientX,e.currentTarget);
    }} onPointerMove={e=>{
      if(e.currentTarget.hasPointerCapture(e.pointerId))place(e.clientX,e.currentTarget);
    }}>
      <svg viewBox="0 0 600 140" preserveAspectRatio="none">
        <defs>
          <linearGradient id="switchShade" x1="0" y1="0" x2="0" y2="1">
            <stop stopColor="currentColor" stopOpacity=".25"/>
            <stop offset="1" stopColor="currentColor" stopOpacity=".02"/>
          </linearGradient>
        </defs>
        {Array.from({length:7},(_,i)=><path key={i} d={'M'+(i*100)+' 0v140'} stroke="var(--hair)" />)}
        <path d={'M0 140 L'+path+' L600 140Z'} fill="url(#switchShade)"/>
        <polyline points={path} stroke="currentColor" fill="none" strokeWidth="2.3" vectorEffect="non-scaling-stroke" />
        <path d={'M0 '+y(limit)+'h600'} stroke="var(--body)" strokeDasharray="5 4" vectorEffect="non-scaling-stroke"/>
        <path d={'M'+x(count)+' 0v140'} stroke="var(--ink)" opacity=".7" vectorEffect="non-scaling-stroke"/>
      </svg>
      <span className="change-dot" style={{left:x(count)/6+'%',top:y(floor)/1.4+'%'}}/>
      {[max,Math.round((min+max)/2e9)*1e9,min].map(h=>
        <span key={h} className="change-axis" style={{top:y(h)/1.4+'%'}}>{fmt(h/1e9)} 万</span>)}
    </div>
    <Ruler count={count} set={set}/>
    <div className="change-legend"><span>里程已超出</span><span>尚不能排除</span><span>实际换牌次数</span></div>
  </div>;
}

export function Changes({data}:{data:Data}) {
  const [count,choose]=useState(actual);
  const {mcd,kfc,both}=data.summary.routes;
  const saved=mcd.distance_km+kfc.distance_km-both.distance_km;
  const cm=floorCm(count);
  const over=cm-limit;
  const tip=over>0 ? (over<CM?'下界已超过当前路线。':'至少比当前路线多走 '+fmt(Math.floor(over/CM))+' 公里。')
    : count===actual?'这份行程实际换了 '+fmt(actual)+' 次。下界与实际长度之间仍有余量。':'这个下界还不能排除该次数，也没有证明一定能做到。';
  return <section className="changes">
    <h3>影片版实验 · 先吃完一家，再换另一家？</h3>
    <p>把影片中的两条单品牌路线各走一次，即使两趟之间免费转场，也比合在一起多走约 <strong>{fmt(saved)} 公里</strong>。拖动滑块，看看换品牌的次数怎样限制路线长度。</p>
    <div className="change-card">
      <div className="change-numbers">
        <div>换品牌 <strong>{fmt(count)}<small>次</small></strong></div>
        <div>至少走 <strong>{fmt(Math.floor(cm/CM))}<small>公里</small></strong></div>
      </div>
      <Profile count={count} set={choose}/>
      <div className="change-buttons">{keyPlaces.map(([label,n])=>
        <button key={n} aria-pressed={count===n} onClick={()=>choose(n)}>{label}</button>)}</div>
      <p className="change-note" role="status" data-excess={over>0}>{tip}</p>
    </div>
    <p>前后两站品牌不同算一次。要在已发布的距离内吃完，至少得换 <strong>{fmt(lo)} 次</strong>{hi<total&&<>，至多 <strong>{fmt(hi)} 次</strong></>}。这也适用于任何更短的方案。</p>
    <p className="fine">仅比较两家一起吃的预设样本。曲线从换两次开始，表示每种次数对应的保守下界。只换一次时还可以把两条单品牌的下界相加。<a href={REPO+'/tree/main/solver/switch'} target="_blank" rel="noreferrer">复算换牌次数 ↗</a></p>
  </section>
}
