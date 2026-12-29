import {useMemo} from 'react';
import {ArrowUpRight, ChevronLeft, ChevronRight, ChevronDown, MapPin} from 'lucide-react';
import {distance,fmt,names,REPO,type Data,type Stop} from './data';
import {addressBook,addressHint,addressPlot} from './addresses';
import {RouteSymbol} from './RoutePicker';
import './address-review.css';

const metric=(m:number)=>m>=1000?fmt(m/1000,2)+' 公里':fmt(m,2)+' 米';
const scale=(km:number)=>km>=1?fmt(km)+' km':fmt(km*1000,km<.001?1:0)+' m';
const coords=(p:Stop)=>p.lat.toFixed(5)+'°, '+p.lon.toFixed(5)+'°';
export type AddressView={
  selectedAddress:string;pickAddress:(id:string)=>void;
  showAddressStop:(index:number)=>void;showMerge:(id:string)=>void;
};
export function AddressReview({data,selectedAddress,pickAddress,showAddressStop,showMerge}:AddressView&{data:Data}){
  const list=useMemo(()=>addressBook(data),[data]);
  const idx=Math.max(0,list.findIndex(g=>g.members.some(m=>m.point.id===selectedAddress)));
  const entry=list[idx],{members,merged,min,max}=entry;
  const retiredCount=list.flatMap(g=>g.members).filter(m=>m.index<0).length;
  const corrected=members.filter(m=>m.current);
  const point=members[0].point;
  const {pins,labels,crowded,bar,km}=addressPlot(entry);
  const pick=(delta:number)=>pickAddress(list[(idx+delta+list.length)%list.length].key);
  const label=(corrected.length?'筛查时':'')+(members.length===2?'相距 '+metric(min):'最近 '+metric(min)+' · 最远 '+metric(max));
  const kept=members.findIndex(m=>m.point.id===merged?.same_as);
  const verdict=merged?(kept<0?'两条记录均并入组外同一站':'合并为一站，保留第 '+(kept+1)+' 点'):'保留 '+members.length+' 个编号';
  return <section className="ad-review">
    <h3>同一门牌，算几家店？</h3>
    <p>2026 年 12 月 27 日按品牌和门牌筛出 {list.length} 组记录，其中 {list.filter(q=>q.min<=300).length} 组至少有两个点相距不超过 300 米。复查后，{list.filter(g=>g.merged).length} 组共归并了 {retiredCount} 个旧编号。</p>
    <div className="ad-short" role="group" aria-label="门牌核查示例">
      {list.slice(0,4).map((g,i)=><button key={g.key} aria-pressed={i===idx} onClick={()=>pickAddress(g.key)}>
        {g.example?.place}
      </button>)}
    </div>
    <div className="rv-nav">
      <button aria-label="上一组门牌" onClick={()=>pick(-1)}><ChevronLeft/></button>
      <div className="rv-control">
        <select aria-label="选择同址记录" value={entry.key} onChange={e=>pickAddress(e.target.value)}>
          {list.map((g,i)=>{
            const p=g.members[0].point;
            const status=g.merged?'已归并':g.members.some(m=>m.current)?'已校位':'';
            return <option key={g.key} value={g.key}>{i+1}/{list.length} · {g.example?.place||p.country} · {status&&status+' · '}{p.address} · {names[p.brand]}</option>;
          })}
        </select>
        <ChevronDown aria-hidden="true"/>
      </div>
      <button aria-label="下一组门牌" onClick={()=>pick(1)}><ChevronRight/></button>
    </div>
    <div className="ad-compare" aria-live="polite" aria-atomic="true">
      <div className="ad-chart">
        <svg viewBox="0 0 360 154" role="img" aria-label={'按筛查时坐标绘制，北朝上，'+label}>
          <defs><pattern id="ad-grid" width="22" height="22" x="4" y="1" patternUnits="userSpaceOnUse">
            <path d="M.5 22V.5H22" fill="none" stroke="#fff" opacity=".13"/>
          </pattern></defs>
          <rect width="360" height="154" fill="url(#ad-grid)"/>
          <g fill="#fff" fontSize="13">
            <text x="15" y="24">N</text><path d="M19 28l-5 15 5-4 5 4z"/>
            <path d={'M16 131v6h'+bar+'v-6'} fill="none" stroke="#fff" strokeWidth="1.6"/>
            <text x={23+bar} y="141">{scale(km)}</text>
          </g>
          {pins.length===2&&<path d={'M'+pins[0].x+' '+pins[0].y+' L'+pins[1].x+' '+pins[1].y}
            fill="none" stroke="#fff" strokeWidth={1.75} strokeDasharray="4 4"/>}
          {crowded&&pins.map(({x,y},i)=><g key={i}>
            <line x1={x} y1={y} x2={labels[i].x} y2={labels[i].y} stroke="white" strokeOpacity=".76" strokeWidth="1.25"/>
            <circle cx={x} cy={y} r="3.2" fill={members[i].index<0?'#424446':point.brand==='mcd'?'#ffbc0d':'#e4002b'} stroke="#fff" strokeWidth="1.1"/>
          </g>)}
          {labels.map(({x,y},i)=>{
            const retired=members[i].index===-1,kfc=point.brand==='kfc';
            const color=retired?'#424446':kfc?'#e4002b':'#ffbc0d';
            return <g key={members[i].point.id} transform={'translate('+x+' '+y+')'}>
              <title>{members[i].point.name+' · '+members[i].point.id}</title>
              {kfc?<rect x="-11" y="-11" width="22" height="22" rx="3" fill={color} stroke="#fff" strokeWidth="1.5"/>:
                <circle r="11" fill={color} stroke="#fff" strokeWidth="1.5"/>}
              <text y="4.5" textAnchor="middle" fontWeight="700" fontSize="13" fill={retired||kfc?'white':'#151515'}>{i+1}</text>
            </g>;
          })}
        </svg>
        <strong>{label}</strong>
      </div>
      <div className="ad-explain">
        <span><RouteSymbol brand={point.brand}/>{names[point.brand]} · {point.country}</span>
        <h4 dir="auto">{point.address}</h4>
        <b>{verdict}</b>
        <p>{addressHint([min,max,members.map(m=>m.point.id)])}</p>
        {corrected.map(({point:s,current})=>current&&<button key={s.id} className="ad-correction" onClick={()=>showMerge(s.id)}>
          {s.city} 坐标校正约 {fmt(distance(s,current)*1000)} 米 · 看依据 <ChevronRight aria-hidden="true"/>
        </button>)}
      </div>
    </div>
    <div className="ad-list">
      {members.map(({point:s,index,current},i)=><button className={current?'ad-moved':undefined} key={s.id} onClick={()=>index<0?showMerge(s.id):showAddressStop(index)}>
        <span className={'ad-pin '+(s.brand)+(index<0?' ad-retired':'')}>{i+1}</span>
        <span><b dir="auto">{s.name==='KFC'&&s.city?s.city:s.name||s.city||s.address}</b>
          {!current&&<small>{coords(s)} <span>{s.id}</span></small>}
        </span>
        {current&&<span className="ad-coords">
          <small>图上坐标　{coords(s)}</small>
          <small>当前坐标　{coords(current)} <span>{s.id}</span></small>
        </span>}
        <span>{index<0?'看归并依据':(current?'新位置 ':'')+'#'+fmt(index+1)}
          {index<0?<ChevronRight aria-hidden="true"/>:<MapPin aria-hidden="true"/>}
        </span>
      </button>)}
    </div>
    <p className="fine">图中距离按筛查时的坐标计算，灰色表示已归并的旧编号。点击站号可查看补漏版「两家一起」的当前位置。我们在每个国家或地区内统一地址字符、大小写和标点，再按品牌和门牌分组，未按城市拆分。{crowded?'小点为位置，数字沿引线排开。':pins.length===2?'图中虚线标出两点间距。':'图中标出各编号的相对位置。'}
      <a href={REPO+'/tree/main/sources/field/dec_address'} target="_blank" rel="noreferrer">查看全部证据 <ArrowUpRight/></a>
    </p>
  </section>;
}
