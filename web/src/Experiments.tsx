import {useMemo,useState} from 'react';
import {marketsFor} from './additions';
import {editionNames,type Edition} from './data';
import {Changes} from './SwitchBudget';
import pinPositions from './iceland.json';
import {ArrowUpRight, ChevronRight, Download, FileText, RotateCcw, Undo2} from 'lucide-react';
import { REPO,sources,countryName, distance, fmt, names, normalize, type Data, type Route } from './data';

export function Puzzle({data,roads}:{data:Data;roads:()=>void}) {
  const [given,setGiven]=useState<string[]>([]),[reveal,setReveal]=useState(false);
  const nodes=useMemo(()=>data.ice.nodes.map(id=>data.nodes.find(s=>s.id===id)!),[data]);
  const coords=nodes.map(s=>(pinPositions as Record<string,number[]>)[s.id]);
  // Keep the leader tips on the projected locations, with room for fingers on the labels.
  const labels=[[90,70],[66,39],[29,59],[61,15],[50,65],[10,51],[28,36],[39,13]];
  const route=reveal?data.ice.order:given;
  const length=(order:string[])=>order.reduce((sum,id,i)=>i===0?0:sum+distance(nodes[data.ice.nodes.indexOf(id)],nodes[data.ice.nodes.indexOf(order[i-1])]),0);
  const finished=given.length===8;
  const line=(ids:string[])=>ids.map(id=>coords[data.ice.nodes.indexOf(id)].join(',')).join(' ');
  return <div className="puzzle">
    <p>把冰岛的 8 家肯德基连成一条线。任选第一站，每个点只能选一次，结束后无需返回。点击字母选站，细白线指向门店位置。</p>
    <div className="challenge">
      <span className="kicker">冰岛西南 &nbsp; / &nbsp; 64° N</span>
      <strong>{fmt(length(route),2)} <small>km</small></strong>
      <div className="ice-map">
        <svg viewBox="0 0 100 100" preserveAspectRatio="none">
          {nodes.map((s,i)=><line key={s.id} className="pin-leader" x1={coords[i][0]} y1={coords[i][1]} x2={labels[i][0]} y2={labels[i][1]}/>)}
          {reveal&&finished&&<polyline points={line(given)} className="muted-line"/>}
          <polyline className="ice-line" points={line(route)}/>
        </svg>
        {nodes.map((s,i)=><i className={'ice-tip'+(route.includes(s.id)?' visited':'')} key={s.id} style={{left:coords[i][0]+'%',top:coords[i][1]+'%'}}/>)}
        {nodes.map((s,i)=>{
          const n=route.indexOf(s.id);
          return <button className={'ice-dot '+(n>=0?'picked':'')} key={s.id} title={s.address||s.city}
            aria-label={'选择 '+(s.address||s.city)} disabled={reveal||n>=0}
            style={{left:labels[i][0]+'%',top:labels[i][1]+'%'}}
            onClick={()=>setGiven(g=>[...g,s.id])}>{n<0?String.fromCharCode(65+i):n+1}</button>
        })}
      </div>
      <div className="ice-counter">{reveal?'最短顺序':finished?'已连完':'已选 '+given.length+' / 8'}</div>
    </div>
    <div className="actions">
      <button className="soft" onClick={()=>{setReveal(false);setGiven([])}}><RotateCcw/>重来</button>
      <button className="soft" disabled={reveal||!given.length} onClick={()=>setGiven(given.slice(0,-1))}><Undo2/>上一步</button>
      <button className="action" onClick={()=>setReveal(!reveal)}>{reveal?'回到我的路线':'看最短路线'}<ChevronRight/></button>
    </div>
    {finished&&<p className="result">{Math.abs(length(given)-data.ice.distance_km)<1e-7?'你找到了最短路线！':
    '你的路线长 '+fmt(length(given),2)+' 公里，比最短路线多走 '+fmt(length(given)-data.ice.distance_km,2)+' 公里。'}</p>}
    {reveal&&<p>逐一比较全部 {fmt(data.ice.permutations)} 种顺序，最短 <strong>{fmt(data.ice.distance_km,2)} 公里</strong>。正走、反走都可以。所有排列的距离中位数为 {fmt(data.ice.median_km,2)} 公里。</p>}
    <button className="show-updates" onClick={roads}>上路试试 · 连路口都不重复要开多远？<ChevronRight/></button>
    <div className="puzzle-stops">{(reveal?data.ice.order:data.ice.nodes).map((id,i)=>{
      const p=nodes[data.ice.nodes.indexOf(id)];
      return <span key={id}><b>{reveal?i+1:String.fromCharCode(65+i)}</b>{p.address||p.city}</span>
    })}</div>
    <p className="fine">用开放地图中的 8 个点计算。<a href="https://www.kfc.is/locator" target="_blank" rel="noreferrer">冰岛品牌目录</a>可核对分店。部分门牌号在来源间有差异，最短性仅针对所列坐标和球面距离。<a href={REPO+'/blob/main/report/iceland.md'} target="_blank" rel="noreferrer">为什么先去稍远的那家？↗</a></p>
    <p className="fine attribution">© OpenStreetMap contributors · 地形 <a href="https://www.natt.is/en/resources/open-data" target="_blank" rel="noreferrer">Náttúrufræðistofnun</a> · <a href="./NOTICE.txt" target="_blank" rel="noreferrer">ODbL / CC BY 4.0</a></p>
  </div>
}

function Bridge(){
  const [ends,choose]=useState([0,2]);
  return <div className="bridge">
    <h3>三处尽头，只有两个端点</h3>
    <p>要只走全年通行的公共道路，夏威夷与美国本土之间就已经断开。即使只看加拿大，下图三个地区也各有一条绕不开的陆路通道。同一段桥面双向算重复。</p>
    <div className="fork">
      <svg viewBox="0 0 420 140" preserveAspectRatio="none" aria-hidden="true">
        {[70,210,350].map((x,i)=><path d={'M 210 118 L '+x+' 56 L '+x+' 16'} key={x}
          className={ends.includes(i)?'single':'twice'}/>)}
        <circle cx="210" cy="118" r="7"/>
      </svg>
      <div>{['爱德华王子岛','布雷顿角岛','黄刀镇'].map((x,i)=><button key={x} onClick={()=>{
        if(!ends.includes(i))choose([ends[1],i]);else choose([...ends].reverse());
      }} className={ends.includes(i)?'':'twice'}>{x}<strong>{ends[0]===i?'起点':ends[1]===i?'终点':'必须折返'}</strong></button>)}</div>
      <small>加拿大其余路网</small>
    </div>
    <p>点任一地区更换端点。第三处总得进一次、出一次，至少有一段会重走。若能搭飞机、乘渡轮或步行换乘，就要另建交通网络验证。<a href={REPO+'/blob/main/report/roads.md'} target="_blank" rel="noreferrer">查看门店与桥梁证据 ↗</a></p>
  </div>
}

export function Research({data,b,custom,version,compare,roads}:{roads:()=>void;data:Data;b:Route;custom:boolean;version:Edition;compare:()=>void}){
  const {routes,saving_km,optimal_saving_pct:bounds}=data.editions.stats[version];
  const r=routes[b];
  return <>
    <p className="lead">只走公路，全球无解。允许跨海连线，可以为这批点排出一条每店只停一次的行程。</p>
    <button className="show-updates" onClick={compare}>{editionNames[version]} · 切换站序与数据范围<ChevronRight/></button>
    <div className="compare">
      <div><span>品牌</span><span>收录点</span><span>距离下界</span><span>候选路线</span><span>差距上限</span></div>
      {(['mcd','kfc','both'] as Route[]).map(k=>{
        const v=routes[k];
        return <div className={k===b?'highlight':''} key={k}><span>{names[k]}</span><span>{fmt(v.stops)}</span><span>{fmt(Math.floor(v.lower_km))}</span><span>{fmt(Math.ceil(v.distance_km))}</span><span>{fmt(v.gap_ceiling_pct,2)}%</span></div>
      })}
    </div>
    <p className="fine">单位为公里。下界向下、候选路程向上取整。差距上限按未取整数据计算。{custom?'此表对比的是预计算路线，不包含你临时设置的起点。':''}</p>
    <h3>最短还能短多少？</h3>
    <p>球面半径取 6,371.0088 公里。把相邻两店沿最短大圆弧连接，起终点自由选择，末站不回首站。多次搜索和局部换序给出了可行路线。另一套程序放宽访问条件，给出了任何同口径路线都不可能短于的下界。</p>
    <p>以{names[b]}为例，即使有更好的路线，也至多比当前预计算路线少 <strong>{fmt(Math.ceil(r.distance_km-r.lower_km))} 公里</strong>。这不代表还能节省这么多。全球最短尚未证明。</p>
    <p>逐段核验了 {fmt(r.stops)} 个编号，{fmt(r.stops-1)} 对相邻门店没有重复。同坐标有 {fmt(r.co_located)} 段。对非零短弧的数值检查检出 {r.geometry.overlap_pairs} 对重叠、{r.geometry.crossing_pairs} 对内部交叉。每店一次以数据编号计，开放地图仍可能有漏店、旧址、同店多记或邻店合并。航班、开放时间、准入和实际路况不在模型内。</p>
    <h3>两家一起吃，能少走多少？</h3>
    <p>对比三条预设路线，联合线比两条单品牌路线加起来少 {fmt(saving_km)} 公里，共换品牌 {fmt(routes.both.brand_changes)} 次。如果三条都按理论最短路来算，节省比例在 <strong>{bounds[0]}% 至 {bounds[1]}%</strong> 之间。两趟之间的转场按零公里计算。</p>
    <Changes data={data}/>
    <Bridge/>
    <button className="show-updates" onClick={roads}>放大冰岛路网 · 为什么只多开 39 米？<ChevronRight/></button>
    <h3>为什么选择这种近似？</h3>
    <p>它保留了顺序、距离和端点，能公平比较三个访问目标。按每天到访三站、全年无休估算，单是{names[b]}的这份清单就要约 {fmt(r.stops/3/365.2425,1)} 年，尚未另计旅途时间。期间门店会开、关或搬迁。</p>
    <p className="fine">指定起点后，浏览器比较沿原路线两个方向出发、反转一段再接回剩余路线的方案。它会覆盖所有编号，未承诺固定起点最优。仓库支持指定起点重新搜索。</p>
    <div className="actions"><a className="soft" href={REPO+'/tree/main/solver/path'} target="_blank" rel="noreferrer">求解方法<ArrowUpRight/></a>
      <a className="soft" href={REPO+'/tree/main/solver/bound'} target="_blank" rel="noreferrer">下界证明<ArrowUpRight/></a></div>
  </>;
}

export function Coverage({data,updates,notices,directory,version,compare,questions}:{questions:()=>void;data:Data;version:Edition;compare:()=>void;directory:()=>void;updates:()=>void;notices:()=>void}){
  const [query,setQ]=useState(''),[filter,setFilter]=useState<Route>('both');
  const markets=marketsFor(data,version);
  const rows=markets.filter(([cc,b])=>(b===filter||filter==='both')&&normalize(countryName(cc)+' '+cc).includes(normalize(query.trim())))
    .sort((a,b)=>Math.abs(b[2]-b[3])-Math.abs(a[2]-a[3]));
  const choice=data.selection;
  return <>
    <p className="lead">四个来源合计 {fmt(Object.values(choice.input).reduce((a,b)=>a+b,0))} 条候选记录，进入影片版路线的有 {fmt(data.nodes.length)} 个门店点。</p>
    <button className="show-updates" onClick={compare}>{editionNames[version]}共 {fmt(data.editions.stats[version].routes.both.stops)} 个点 · 对比四份站序<ChevronRight/></button>
    <button className="show-updates" onClick={updates}>查看首批补站，或输入坐标试加一站<ChevronRight/></button>
    <button className="show-updates" onClick={questions}>查看四处存疑点 · 在立体地形图上试算<ChevronRight/></button>
    <button className="show-updates" onClick={directory}>查看内地肯德基 {fmt(data.directory.places.length)} 个目录编号<ChevronRight/></button>
    <button className="show-updates" onClick={notices}>查中国内地 {data.notices.length} 个地区的麦当劳公示<ChevronRight/></button>
    <p>截至 2026 年 9 月 30 日，<a href="https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm" target="_blank" rel="noreferrer">麦当劳</a>与<a href="https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm" target="_blank" rel="noreferrer">百胜集团</a>合计披露 {fmt(data.official.both)} 家。地图与报表日期不同，重记和漏记也会相互抵消。两数之比不能当作逐店覆盖率。</p>
    <div className="source-grid">{Object.entries(choice.input).map(([k,n])=>
      <a href={REPO+'/tree/main/sources/'+k} key={k} target="_blank" rel="noreferrer"><span>{sources[k]}<ArrowUpRight/></span><b>{fmt(n)}</b></a>)}</div>
    <p>同品牌近邻用坐标、店号和地址比对。{fmt(choice.flags.single)} 个影片版收录点只出现在一份数据中。不同来源可能共享上游。还有 {fmt(choice.review_clusters)} 组存疑点与 {fmt(data.unlocated)} 条缺少坐标的记录，单独保存供复核。</p>
    <h3>分市场核对</h3>
    <p className="fine">按{editionNames[version]}与披露数相差的绝对值排序。麦当劳按 2025 年末，肯德基按 2026 年 9 月末。部分地区按财报合并。正值表示地图点更多，负值表示点更少。</p>
    <div className="market-filter"><input placeholder="国家、地区或代码" aria-label="筛选市场" value={query} onChange={e=>setQ(e.target.value)}/>
      <select value={filter} aria-label="筛选品牌" onChange={e=>setFilter(e.target.value as Route)}><option value="both">两个品牌</option><option value="mcd">麦当劳</option><option value="kfc">肯德基</option></select></div>
    <p className="fine">点击市场名下的链接核对门店。部分市场只有当地品牌或运营方资料，查询页也可能需要本地网络或应用。<a href={REPO+'/tree/main/sources/locators'} target="_blank" rel="noreferrer">核对入口说明 ↗</a></p>
    <div className="market-table"><table><thead><tr><th>报告市场</th><th>品牌</th><th>地图点</th><th>披露数</th><th>相差</th></tr></thead><tbody>
      {rows.map(([cc,b,n,ref])=>{
        const link=data.links[b+'/'+cc];
        return <tr key={cc+b}><td>{countryName(cc)}
          {link&&<a className="directory-link" title={link[2]} target="_blank" rel="noreferrer" href={link[1]}>{link[0]==='brand'?'品牌资料':b==='mcd'&&cc==='MO'?'持牌查询':'查门店'} ↗</a>}</td><td>{names[b]}</td><td>{fmt(n)}</td><td>{fmt(ref)}</td><td>{n-ref>0?'+':''}{fmt(n-ref)}</td></tr>})}
    </tbody></table>{!rows.length&&<p>没有匹配项。</p>}</div>
    <p className="fine">收录信息以开放许可和可定位为前提。两品牌 2026 年三季度共披露中国内地 22,702 家，{editionNames[version]}收录 {fmt(markets.filter(r=>r[0]==='CN').reduce((v,r)=>v+r[2],0))} 个点。另有一份独立的<a target="_blank" rel="noreferrer" href={REPO+'/tree/main/sources/regional'}>中国内地目录</a>，坐标只到两位小数，未用于计算。<a target="_blank" rel="noreferrer" href={REPO+'/blob/main/sources/cn/README.md'}>核查记录 ↗</a> · <a href={REPO+'/blob/main/report/coverage.md'} target="_blank" rel="noreferrer">误差分析 ↗</a></p>
    <div className="actions"><a className="action" target="_blank" rel="noreferrer" href={REPO+'/tree/main/data'}><FileText/>数据与来源</a>
    <a className="soft" target="_blank" rel="noreferrer" href={REPO+'/releases'}><Download/>下载成品</a></div>
    <p className="fine">数据库按 ODbL 1.0 共享。© OpenStreetMap contributors · Overture Maps Foundation · Foursquare · All The Places。地形来自 Natural Earth。<a href="./NOTICE.txt" target="_blank" rel="noreferrer">许可与署名 ↗</a></p>
  </>;
}
