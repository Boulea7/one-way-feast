import {useMemo} from 'react';
import {ArrowRight,ChevronLeft,ChevronRight,RotateCcw,X} from 'lucide-react';
import {type Data,countryName,fmt,names,REPO} from './data';
import {RouteSymbol} from './RoutePicker';
import {nearbyCases,shopLabel,within} from './nearby';
import './nearby.css';

export type NearbyView={
  selectedId:string; selectId:(id:string)=>void;
  metres:number; setMetres:(m:number)=>void;
};
type Props=NearbyView&{data:Data;showMerge:(id:string)=>void};
const metric=(km:number)=>km<1?fmt(km*1000,2)+' 米':fmt(km,2)+' 公里';

export function NearbyStudy({data,selectedId,selectId,metres,setMetres,showMerge}:Props){
  const list=useMemo(()=>nearbyCases(data),[data]);
  const idx=Math.max(0,list.findIndex(c=>c.entry.id===selectedId));
  const {entry,other,km}=list[idx];
  const loss=list.filter(row=>within(row.km,metres)).length;
  const move=(n:number)=>selectId(list[(idx+n+list.length)%list.length].entry.id);
  return <section className="nb-study">
    <h3>离得近，就是同一家吗？</h3>
    <p>把距旧店 <b>{fmt(metres)} 米</b> 内的同品牌记录都当作重复，看看会错过哪些店。</p>
    <div className="nb-sheet">
      <div className="nb-counter">
        <output aria-live="polite" aria-atomic="true">
          <strong>{loss}</strong><span>家会被漏掉<small>这批新增共 {list.length} 家</small></span>
        </output>
        <button disabled={metres===500&&idx===0} onClick={()=>{setMetres(500);selectId(list[0].entry.id)}}>
          <RotateCcw/>重置
        </button>
      </div>
      <div className="nb-range">
        <input type="range" min="0" max="1000" step="10" value={metres}
          aria-label="自动合并距离" aria-valuetext={metres+' 米'}
          onChange={e=>setMetres(e.currentTarget.valueAsNumber)}/>
        <div aria-hidden="true"><span>0 米</span><span>500 米</span><span>1,000 米</span></div>
      </div>
    </div>
    <div className="nb-grid" role="group" aria-label="按到最近同品牌旧店的距离从小到大排列">
      {list.map(({entry:r,km:gap},i)=>{
        const missed=within(gap,metres);
        const label='第 '+(i+1)+' 项，'+countryName(r.country)+' · '+names[r.brand]+' · '+shopLabel(r)+'，'+metric(gap)+'，'+(missed?'会漏掉':'会保留');
        return <button key={r.id} aria-pressed={i===idx} aria-label={label} title={label} onClick={()=>selectId(r.id)}>
          <span className={'nb-mark '+r.brand} aria-hidden="true">{i+1}{missed&&<X/>}</span>
        </button>;
      })}
    </div>
    <div className="nb-key">
      <span><RouteSymbol brand="mcd"/>麦当劳</span><span><RouteSymbol brand="kfc"/>肯德基</span>
      <span><X/>会漏掉</span><span>由近到远</span>
    </div>
    <div className="nb-case" aria-live="polite" aria-atomic="true">
      <div className="nb-nav">
        <button aria-label="上一个距离案例" onClick={()=>move(-1)}><ChevronLeft/></button>
        <strong>{idx+1} / {list.length}　{countryName(entry.country)} · {names[entry.brand]}</strong>
        <button aria-label="下一个距离案例" onClick={()=>move(1)}><ChevronRight/></button>
      </div>
      <div className="nb-pair">
        <div><small>新增</small><b dir="auto">{shopLabel(entry)}</b></div>
        <span className={within(km,metres)?'nb-lost':''}>{metric(km)}<i/>{within(km,metres)?'会漏掉':'会保留'}</span>
        <div><small>最近的同品牌旧店</small><b dir="auto">{shopLabel(other)}</b></div>
      </div>
      <p>{entry.reason}</p>
      <button className="nb-detail" onClick={()=>showMerge(entry.id)}>查看位置与核查依据<ArrowRight/></button>
    </div>
    <p className="fine">按参考坐标与复核版比较，试算不改变路线。<a href={REPO+'/tree/main/sources/field/dec_locator'} target="_blank" rel="noreferrer">查看全部 65 条判断 ↗</a></p>
  </section>;
}
