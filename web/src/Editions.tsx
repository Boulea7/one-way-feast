import {useMemo, useState} from 'react';
import {ArrowUpRight, ArrowRight, Check, ChevronRight, GitFork, Search, X} from 'lucide-react';
import {type Data,type Edition,type Route,editionNames,names,fmt,REPO,normalize,countryName} from './data';
import {routeFor} from './additions';
import {RoutePicker} from './RoutePicker';
import './editions.css';

type Props={
  data:Data;which:Route;version:Edition;apply:(b:Route,v:Edition,i?:number)=>void;
  fieldNotes:()=>void;review:()=>void;updates:()=>void;research:()=>void;interlocking:()=>void;
};
const versions:Edition[]=['fieldcheck','revised','record','control','plus','film'];
const labels={fieldcheck:'本次新增与校验',film:'84 秒原版与长镜头',plus:'保留影片版顺序',control:'重排补站版',record:'第二批补站',revised:'三分钟正片'};
const step=6;

export function Editions({data,which,version,apply,updates,research,interlocking,review,fieldNotes}:Props){
  const [focus,setFocus]=useState(which);
  const [filter,setFilter]=useState('');
  const [page,setPage]=useState(0);
  const {stats,extra,changes,removed}=data.editions;
  const main=stats.record.routes[focus];
  const revised=stats.revised.routes[focus];
  const field=stats.fieldcheck.routes[focus];
  const delta=field.stops-revised.stops;
  const additions=data.editions.fieldcheck.changes.filter(s=>s.action==='add'&&(focus==='both'||s.brand===focus)).length;
  const withdrawn=additions-delta;
  const amended=data.editions.fieldcheck.changes.filter(s=>s.action!=='add'&&(focus==='both'||s.brand===focus)).length;
  const reviewed=changes.length+removed.filter(r=>r.action==='omit').length;
  const kept=stats.plus.routes[focus];
  const free=stats.control.routes[focus];
  const base=stats.film.routes[focus];
  const {rows,counts}=useMemo(()=>{
    const indexes=new Map(routeFor(data,focus,'record').map((p,i)=>[p.id,i]));
    // The removal sheet also holds the old versions of moved and edited points.
    const counts={add:0,move:0,edit:0,omit:0};
    for(const p of changes)if(focus==='both'||p.brand===focus)counts[p.action]++;
    for(const p of removed)if(p.action==='omit'&&indexes.has(p.id))counts.omit++;
    const rows=extra.filter(s=>indexes.has(s.id)).map(s=>({
      ...s,index:indexes.get(s.id)!,
      label:[countryName(s.country),s.city].filter(Boolean).join(' · '),
      matches:normalize([countryName(s.country),s.country,s.city,s.name,s.address,s.id,s.review_id,s.basis,
        s.precision==='building'?'楼宇 建筑':''].join(' ')),
    })).sort((a,b)=>a.index-b.index);
    return {rows,counts};
  },[focus,data,extra,changes,removed]);
  const terms=normalize(filter.trim()).split(/\s+/);
  const list=rows.filter(r=>terms.every(t=>r.matches.includes(t)));
  const buildings=rows.filter(r=>r.precision==='building').length;
  const find=(s:string)=>{setPage(0);setFilter(s)};
  const pages=Math.max(1,Math.ceil(list.length/step));
  return <div className="ed-page">
    <RoutePicker which={focus} label="选择对比品牌" onChoose={k=>{setFocus(k);find('')}}/>
    <div className="ed-score" aria-live="polite" aria-atomic="true">
      <span>补漏版 · {names[focus]}</span>
      <div><b>{fmt(field.stops)} <small>站</small></b>
        <span>{delta===0?'与复核版站数相同':<>比复核版{delta<0?'少':'多'} {fmt(Math.abs(delta))} 站</>}</span>
      </div>
      <button className="ed-field" onClick={fieldNotes}>
        <span>新增 {fmt(additions)} 站，移出 {fmt(withdrawn)} 条记录{amended>0&&<>，修订 {fmt(amended)} 站</>}</span>
        <strong>查漏手记<ChevronRight/></strong>
      </button>
    </div>
    <div className="ed-grid">
      <div><span>版本</span><span>站数</span><span>公里</span><span>差距上限</span><i/></div>
      {versions.map(v=>{
        const r=stats[v].routes[focus], active=v===version&&focus===which;
        return <button key={v} aria-current={active?'true':undefined} aria-label={`${names[focus]} · ${editionNames[v]}，${labels[v]}，${fmt(r.stops)} 站，${fmt(r.distance_km)} 公里，差距上限 ${fmt(r.gap_ceiling_pct,2)}%`}
          onClick={()=>apply(focus,v)}>
          <span><b>{editionNames[v]}</b><small>{labels[v]}</small></span>
          <span>{fmt(r.stops)}</span><span>{fmt(r.distance_km)}</span>
          <span>{fmt(r.gap_ceiling_pct,2)}%</span>{active?<Check/>:<ChevronRight/>}
        </button>
      })}
    </div>
    <p className="fine">差距上限表示这条路线最多比同一批站点的最短路线长多少。里程按球面短弧计算。点选版本，从预设起点出发。</p>
    <p className="ed-summary">三分钟正片沿用复核版。复核版在扩展版上新增 {fmt(counts.add)} 站，移出 {fmt(counts.omit)} 站，校正 {fmt(counts.move)} 站位置，更新 {fmt(counts.edit)} 站资料。</p>
    <button className="ed-review" onClick={review}>
      <span>复核手记 · 两个品牌共 {fmt(reviewed)} 条</span><span>对照新旧坐标和依据</span><ChevronRight/>
    </button>
    <div className="ed-reorder">
      <div>
        <h3>只改顺序能省多少？</h3>
        <p className="ed-summary">只有「补站版」和「同点重排」的站点完全相同。保留全部 {fmt(kept.stops)} 站，替换 {fmt(free.changed_links!)} 段连接后，<strong>少走 {fmt(free.saved_km!,2)} 公里</strong>。</p>
      </div>
      <svg viewBox="0 0 158 82" fill="none" aria-hidden="true">
        <path d="M6 20H39C76 20 80 62 117 62H152M6 62H39C76 62 80 20 117 20H152" stroke="currentColor" strokeWidth="2" strokeDasharray="4 4" opacity=".62"/>
        <path d="M6 20H152M6 62H152" stroke="var(--accent)" strokeWidth="3"/>
        {[6,39,117,152].flatMap(x=>[20,62].map(y=><circle key={x+'-'+y} cx={x} cy={y} r="4.5" stroke="var(--accent)" strokeWidth="2" fill="var(--sheet)"/>))}
      </svg>
    </div>
    <div className="ed-links">
      <button onClick={interlocking}><GitFork/>动手试两处换线<ArrowRight/></button>
      <button onClick={updates}>首批补站 · 试加一站<ArrowRight/></button>
      <button onClick={research}>研究方法<ArrowRight/></button>
    </div>
    <h3>扩展版多收了哪些点？</h3>
    <p>在影片版的 {fmt(base.stops)} 站上，首批补入 {fmt(kept.stops-base.stops)} 站，扩展版又增加 {fmt(main.stops-kept.stops)} 个参考点{buildings>0&&<>，其中 {buildings} 个取自建筑范围</>}。查询下方新点可查看位置、证据和相邻站。</p>
    <div className="searchbox"><Search/><input inputMode="search" placeholder="城市、地址、建筑、资料来源" aria-label="查询扩展版新点"
      value={filter} onChange={e=>find(e.target.value)}/>{filter&&<button aria-label="清空新点查询" onClick={()=>find('')}><X/></button>}</div>
    <div className="ed-turn">
      <span role="status">{fmt(list.length)} 项 · 第 {page+1} / {pages} 页</span>
      <button disabled={!page} onClick={()=>setPage(page-1)}>上一页</button>
      <button disabled={page+1>=pages} onClick={()=>setPage(page+1)}>下一页</button>
    </div>
    {!list.length&&<div className="ed-empty">没有匹配的参考点。<button onClick={()=>find('')}>清空查询</button></div>}
    {list.slice(step*page,step*page+step).map(s=><button key={s.id} className="ed-extra" onClick={()=>apply(focus,'record',s.index)}>
      <span>#{fmt(s.index+1)}</span>
      <span><small>{s.label} · {names[s.brand as 'kfc'|'mcd']}{s.precision==='building'?' · 建筑参考点':''}</small>
        <strong>{s.address||s.name}</strong></span><ChevronRight/>
    </button>)}
    <div className="actions">
      <a className="soft" target="_blank" rel="noreferrer" href={REPO+'/tree/main/data/fieldcheck'}>补漏版数据<ArrowUpRight/></a>
      <a className="soft" target="_blank" rel="noreferrer" href={REPO+'/tree/main/data/revised'}>复核版数据<ArrowUpRight/></a>
      <a className="soft" target="_blank" rel="noreferrer" href={REPO+'/tree/main/data/records'}>扩展版数据<ArrowUpRight/></a>
    </div>
  </div>
}
