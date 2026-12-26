import {useMemo, useState} from 'react';
import {ArrowUpRight, ArrowRight, ChevronRight, GitFork, Search, X} from 'lucide-react';
import {type Data,type Edition,type Route,editionNames,names,fmt,REPO,normalize,countryName} from './data';
import {routeFor} from './additions';
import './editions.css';

type Props={
  data:Data;which:Route;version:Edition;apply:(b:Route,v:Edition,i?:number)=>void;
  updates:()=>void;research:()=>void;interlocking:()=>void;
};
const routes:Route[]=['both','mcd','kfc'];
const versions:Edition[]=['record','control','plus','film'];
const labels={film:'正片与长镜头',plus:'保留影片版顺序',control:'补站后自由换序',record:'再核实一批点位'};
const step=6;

export function Editions({data,which,version,apply,updates,research,interlocking}:Props){
  const [focus,setFocus]=useState(which);
  const [filter,setFilter]=useState('');
  const [page,setPage]=useState(0);
  const {stats,extra}=data.editions;
  const main=stats.record.routes[focus];
  const kept=stats.plus.routes[focus];
  const free=stats.control.routes[focus];
  const base=stats.film.routes[focus];
  const rows=useMemo(()=>{
    const indexes=new Map(routeFor(data,focus,'record').map((p,i)=>[p.id,i]));
    return extra.filter(s=>indexes.has(s.id)).map(s=>({
      ...s,index:indexes.get(s.id)!,
      label:[countryName(s.country),s.city].filter(Boolean).join(' · '),
      matches:normalize([countryName(s.country),s.country,s.city,s.name,s.address,s.id,s.review_id,s.basis,
        s.precision==='building'?'楼宇 建筑':''].join(' ')),
    })).sort((a,b)=>a.index-b.index);
  },[focus,data,extra]);
  const terms=normalize(filter.trim()).split(/\s+/);
  const list=rows.filter(r=>terms.every(t=>r.matches.includes(t)));
  const buildings=rows.filter(r=>r.precision==='building').length;
  const find=(s:string)=>{setPage(0);setFilter(s)};
  const pages=Math.max(1,Math.ceil(list.length/step));
  return <div className="ed-page">
    <div className="ed-options" role="group" aria-label="选择对比品牌">
      {routes.map(k=><button key={k} data-brand={k} aria-pressed={focus===k} onClick={()=>{setFocus(k);find('')}}>{names[k]}</button>)}
    </div>
    <div className="ed-score">
      <div><span>同样的 {fmt(kept.stops)} 站，换个顺序</span>
        <b>少走 {fmt(free.saved_km!,2)} <small>公里</small></b>
      </div>
      <svg viewBox="0 0 158 82" fill="none" aria-hidden="true">
        <path d="M6 20H39C76 20 80 62 117 62H152M6 62H39C76 62 80 20 117 20H152" stroke="currentColor" strokeWidth="2" strokeDasharray="4 4" opacity=".62"/>
        <path d="M6 20H152M6 62H152" stroke="var(--accent)" strokeWidth="3"/>
        {[6,39,117,152].flatMap(x=>[20,62].map(y=><circle key={x+'-'+y} cx={x} cy={y} r="4.5" stroke="var(--accent)" strokeWidth="2" fill="var(--sheet)"/>))}
      </svg>
    </div>
    <p>把补站版的 {fmt(free.changed_links!)} 段连接换掉，保留全部门店编号，就找到了更短的走法。点任一行，在地球上走一遍。</p>
    <div className="ed-grid">
      <div><span>版本</span><span>站数</span><span>公里</span><span>差距上限</span><i/></div>
      {versions.map(v=>{
        const r=stats[v].routes[focus], active=v===version&&focus===which;
        return <button key={v} aria-current={active?'true':undefined} aria-label={'查看'+names[focus]+editionNames[v]}
          onClick={()=>apply(focus,v)}>
          <span><b>{editionNames[v]}{active&&<i/>}</b><small>{labels[v]}</small></span>
          <span>{fmt(r.stops)}</span><span>{fmt(r.distance_km)}</span>
          <span>{fmt(r.gap_ceiling_pct,2)}%</span><ChevronRight/>
        </button>
      })}
    </div>
    <p className="fine">只有「同点重排」和「补站版」使用完全相同的点。里程按球面短弧取近似值，差距上限按对应点集的最佳已核下界计算。切换版本会回到预设起点。</p>
    <div className="ed-links">
      <button onClick={interlocking}><GitFork/>动手试两处换线<ArrowRight/></button>
      <button onClick={updates}>首批补站 · 试加一站<ArrowRight/></button>
      <button onClick={research}>研究方法<ArrowRight/></button>
    </div>
    <h3>扩展版多收了哪些点？</h3>
    <p>在影片版的 {fmt(base.stops)} 站上，首批补入 {fmt(kept.stops-base.stops)} 站，本批又增加 {fmt(main.stops-kept.stops)} 个参考点{buildings>0&&<>，其中 {buildings} 个取自建筑范围</>}。查询下方新点可查看位置、证据和相邻站。</p>
    <label className="searchbox"><Search/><input placeholder="城市、地址、建筑、资料来源" aria-label="查询扩展版新点"
      value={filter} onChange={e=>find(e.target.value)}/>{filter&&<button aria-label="清空新点查询" onClick={()=>find('')}><X/></button>}</label>
    <div className="ed-turn">
      <span role="status">{fmt(list.length)} 项 · 第 {page+1} / {pages} 页</span>
      <button disabled={!page} onClick={()=>setPage(page-1)}>上一页</button>
      <button disabled={page+1>=pages} onClick={()=>setPage(page+1)}>下一页</button>
    </div>
    {list.slice(step*page,step*page+step).map(s=><button key={s.id} className="ed-extra" onClick={()=>apply(focus,'record',s.index)}>
      <span>#{fmt(s.index+1)}</span>
      <span><small>{s.label} · {names[s.brand as 'kfc'|'mcd']}{s.precision==='building'?' · 建筑参考点':''}</small>
        <strong>{s.address||s.name}</strong></span><ChevronRight/>
    </button>)}
    <div className="actions"><a className="soft" target="_blank" rel="noreferrer" href={REPO+'/tree/main/data/records'}>数据与来源<ArrowUpRight/></a></div>
  </div>
}
