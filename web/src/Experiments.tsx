import {type ReactNode, useMemo, useState} from 'react';
import {Tabs} from '@base-ui/react/tabs';
import {Collapsible} from '@base-ui/react/collapsible';
import {Input} from '@base-ui/react/input';
import {RoutePicker, RouteSymbol} from './RoutePicker';
import './evidence.css';
import {marketsFor} from './additions';
import {editionNames,type Edition} from './data';
import {Changes} from './SwitchBudget';
import pinPositions from './iceland.json';
import {ArrowUpRight, ChevronDown, ChevronRight, Download, FileText, RotateCcw, Undo2, Route as RouteIcon, Search, ScanSearch, NotebookPen, MapPinPlus, BookOpen, ListChecks, type LucideIcon} from 'lucide-react';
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

// Base UI tabs use the coss underline layout. Each chapter has its own scroll area.
function Chapters({label,sections,openAt}:{label:string;sections:[string,ReactNode][];openAt?:string}){
  const first=Math.max(0,sections.findIndex(([name])=>name===openAt));
  return <Tabs.Root className="ev-book" defaultValue={first}>
    <Tabs.List aria-label={label} activateOnFocus className="ev-index">
      {sections.map(([title],i)=><Tabs.Tab key={title} value={i}>{title}</Tabs.Tab>)}
      <Tabs.Indicator/>
    </Tabs.List>
    {sections.map(([title,page],i)=><Tabs.Panel key={title} className="ev-page" value={i}>{page}</Tabs.Panel>)}
  </Tabs.Root>;
}

type EditionProps={data:Data;version:Edition;compare:()=>void};
function EditionLine({version,compare,children}:{version:Edition;compare:()=>void;children:ReactNode}){
  return <div className="ev-edition">
    <span><b>{editionNames[version]}</b> · {children}</span>
    <button onClick={compare}>对比五个版本<ChevronRight/></button>
  </div>;
}

function Topic({icon:Icon,action,title,children}:{icon:LucideIcon;action:()=>void;title:string;children:ReactNode}){
  return <button className="ev-topic" onClick={action}>
    <Icon aria-hidden="true"/><span><strong>{title}</strong>{children}</span><ChevronRight aria-hidden="true"/>
  </button>;
}

// The graph shows the local interval in kilometres, not an axis starting at zero.
// Bound labels use outward rounding so the displayed interval never gets narrower.
function Distance({data,version,compare,choice,choose,custom}:EditionProps&{
  choice:Route;choose:(r:Route)=>void;custom:boolean;
}){
  const r=data.editions.stats[version].routes[choice];
  const lower=r.lower_km,upper='route_ceiling_km' in r?Number(r.route_ceiling_km):r.distance_km;
  const min=(Math.floor(lower/1000)-1)*1000,max=(Math.ceil(upper/1000)+1)*1000;
  const scale=(distance:number)=>100*distance/(max-min)+'%';
  return <>
    <EditionLine version={version} compare={compare}>{fmt(r.stops)} 站</EditionLine>
    <RoutePicker which={choice} onChoose={choose} label="比较预设路线"/>
    {custom&&<p className="ev-alert">你已自选起点。这里比较预设路线，不包含你在地图上重排的行程。</p>}
    <section aria-live="polite" aria-atomic="true">
      <h3 className="ev-metric">这条预设路线最多比最短路线长 <strong>{fmt(r.gap_ceiling_pct,2)}%</strong></h3>
      <p>沿球面连接这 {fmt(r.stops)} 站，每站只去一次，终点不用回到起点。即使找到最短走法，最多还能省 <strong>{fmt(Math.ceil(upper-lower))} 公里</strong>。目前还没证明哪条路线最短。</p>
      <figure className="ev-interval">
        <figcaption>最短距离的可能范围 <span>局部放大 · 公里</span></figcaption>
        <div className="ev-pair">
          <span>下界<b>{fmt(Math.floor(lower*100)/100,2)}</b></span>
          <span>可行上界<b>{fmt(Math.ceil(upper*100)/100,2)}</b></span>
        </div>
        <div className="ev-rule" aria-hidden="true">
          <i style={{left:scale(lower-min),right:scale(max-upper)}}/>
        </div>
        <div className="ev-scale"><span>{fmt(min)}</span><span>{fmt(max)}</span></div>
      </figure>
    </section>
    <div className="ev-definitions">
      <p><b>下界</b>按同样的规则走完这些站，任何路线都至少要走这么远。</p>
      <p><b>上界</b>预设路线已经能走完这些站，最短距离不会超过它。图中下界向下取值，上界向上取值，均保留两位小数。</p>
    </div>
    <Collapsible.Root className="ev-more">
      <Collapsible.Trigger>怎么算距离、怎么验证？<ChevronDown/></Collapsible.Trigger>
      <Collapsible.Panel>
        <p>取地球半径 6,371.0088 公里，把相邻两店沿最短大圆弧相连。起终点自由选，末站不回首站。多次搜索并局部调整站序，得到可行路线。差距上限按取整前的上界除以下界再减一，百分比向上取整到两位小数。</p>
        <p>逐一核验了 {fmt(r.stops)} 个站点编号，{fmt(r.stops-1)} 对相邻编号没有重复。{r.co_located>0?<>其中 {fmt(r.co_located)} 段的起止坐标相同，距离为零。</>:'每段的起止坐标都不同。'}对非零短弧做数值检查，检出 {fmt(r.geometry.overlap_pairs)} 对重叠、{fmt(r.geometry.crossing_pairs)} 对内部交叉。</p>
        <p>指定起点后，浏览器从原路线的两个方向试走，反转一段再接回余下站点。这样能覆盖所有编号，不能保证固定起点下的最短距离。仓库支持指定起点重新搜索。</p>
        <p>球面模型保留顺序、距离和端点，方便比较三条路线。每天到访三站、全年无休，走完「{names[choice]}」也要约 {fmt(r.stops/3/365.2425,1)} 年，另计旅途时间。模型未考虑航班、路况、营业时间和准入要求。门店会开业、停业或搬迁，地图也可能漏记、重复、保留旧址或合并邻店。</p>
      </Collapsible.Panel>
    </Collapsible.Root>
    <div className="ev-links">
      <a href={REPO+'/tree/main/solver/'+(version==='revised'?'refine_path':'path')} target="_blank" rel="noreferrer">求解方法<ArrowUpRight/></a>
      <a href={REPO+'/tree/main/solver/'+(version==='revised'?'refine_bound':'bound')} target="_blank" rel="noreferrer">下界证明<ArrowUpRight/></a>
    </div>
  </>;
}

function Savings({data,version,compare,custom}:EditionProps&{custom:boolean}){
  const {routes:{mcd,kfc,both},saving_km,saving_pct,optimal_saving_pct:bounds}=data.editions.stats[version];
  const separate=mcd.distance_km+kfc.distance_km;
  return <>
    <EditionLine version={version} compare={compare}>预设路线</EditionLine>
    {custom&&<p className="ev-alert">比较的是三个预设站序，不包含你的自选起点。</p>}
    <h3 className="ev-metric">两家一起吃，约少走 <strong>{fmt(saving_km)} <small>公里</small></strong></h3>
    <p>分别走完两条单品牌路线，两趟之间的转场按零公里计算。和这两趟的总里程相比，合并路线省约 <strong>{fmt(saving_pct,2)}%</strong>，沿途共换品牌 {fmt(both.brand_changes)} 次。</p>
    <figure className="ev-savings">
      <figcaption>分两趟走 <strong>{fmt(separate,2)} 公里</strong></figcaption>
      <div className="ev-band" aria-hidden="true">
        <i style={{width:100*mcd.distance_km/separate+'%'}}/><i/>
      </div>
      <div className="ev-split">
        <span><RouteSymbol brand="mcd"/>麦当劳 <b>{fmt(mcd.distance_km,2)}</b></span>
        <span><RouteSymbol brand="kfc"/>肯德基 <b>{fmt(kfc.distance_km,2)}</b></span>
      </div>
      <figcaption>合成一趟 <strong>{fmt(both.distance_km,2)} 公里</strong></figcaption>
      <div className="ev-band ev-joint" aria-hidden="true"><i style={{width:100*both.distance_km/separate+'%'}}/></div>
    </figure>
    <h3>如果三条路线都走到最短呢？</h3>
    <p>用各自的距离上界和下界计算，与两趟最短距离之和相比，合并路线至少节省 <strong>{bounds[0]}%</strong>，最多节省 <strong>{bounds[1]}%</strong>。具体比例还不能确定。</p>
  </>;
}

export function Research({data,b,custom,version,compare,roads,showRoads}:EditionProps&{showRoads?:boolean;roads:()=>void;b:Route;custom:boolean}){
  const [choice,choose]=useState(b);
  const shared={data,version,compare,custom};
  return <Chapters label="研究主题" openAt={showRoads?'公路限制':undefined} sections={[
    ['球面距离',<Distance {...shared} choice={choice} choose={choose}/>],
    ['合并路线',<Savings {...shared}/>],
    ['换牌实验',<Changes data={data}/>],
    ['公路限制',<>
      <Bridge/>
      <Topic icon={RouteIcon} action={roads} title="放大冰岛路网">同样的 {fmt(data.ice.nodes.length)} 站，连路口都不重复要多开多远？</Topic>
    </>]
  ]}/>;
}

type CoverageProps=EditionProps&{
  updates:()=>void;notices:()=>void;directory:()=>void;questions:()=>void;review:()=>void;
};
const signed=(value:number)=>(value>0?'+':'')+fmt(value);
const compared=(n:number,ref:number)=>n===ref?'与披露数相同':'比披露数'+(n<ref?'少 ':'多 ')+fmt(Math.abs(n-ref));

function CoverageSummary({data,version,compare}:EditionProps){
  const routes=data.editions.stats[version].routes;
  const count=routes.both.stops;
  const max=Math.max(data.official.mcd,data.official.kfc,routes.mcd.stops,routes.kfc.stops);
  return <>
    <EditionLine version={version} compare={compare}>{routes.both.areas} 个国家和地区</EditionLine>
    <h3 className="ev-metric">地图共收录 <strong>{fmt(count)} <small>条门店记录</small></strong></h3>
    <p>截至 2026 年 9 月 30 日，<a href="https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm" target="_blank" rel="noreferrer">麦当劳</a>和<a href="https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm" target="_blank" rel="noreferrer">肯德基</a>合计披露 {fmt(data.official.both)} 家门店。地图记录数<strong>{compared(count,data.official.both)}</strong>。</p>
    <figure className="ev-coverage">
      {(['mcd','kfc'] as const).map(brand=>{
        const n=routes[brand].stops,ref=data.official[brand];
        return <div key={brand}>
          <div className="ev-caption"><RouteSymbol brand={brand}/><b>{names[brand]}</b><span>{compared(n,ref)}</span></div>
          <div className="ev-count">
            <span>记录数</span><div><i className={'ev-'+brand} style={{width:100*n/max+'%'}}/></div><b>{fmt(n)}</b>
          </div>
          <div className="ev-count">
            <span>披露数</span><div><i style={{width:100*ref/max+'%'}}/></div><b>{fmt(ref)}</b>
          </div>
        </div>;
      })}
    </figure>
    <p><strong>仅凭总数差，无法确定漏了多少家。</strong>地图和财报日期不同，重复记录和漏记也会相互抵消。用记录数除以披露数，算不出逐店覆盖率。</p>
    <div className="actions">
      <a className="action" target="_blank" rel="noreferrer" href={REPO+'/tree/main/data'}><FileText/>数据与来源</a>
      <a className="soft" target="_blank" rel="noreferrer" href={REPO+'/releases'}><Download/>下载成品</a>
    </div>
    <p className="fine">数据库按 ODbL 1.0 共享。© OpenStreetMap contributors · Overture Maps Foundation · Foursquare · All The Places。地形来自 Natural Earth。<a href="./NOTICE.txt" target="_blank" rel="noreferrer">许可与署名 ↗</a></p>
  </>;
}

function SourceReview({data,version,review,updates,questions}:CoverageProps){
  const choice=data.selection;
  const inputs=Object.entries(choice.input).sort((a,b)=>b[1]-a[1]);
  const total=inputs.reduce((sum,[,n])=>sum+n,0);
  return <>
    {version==='revised'&&<>
      <h3>复核版核对了哪些记录？</h3>
      <p>从扩展版的 {fmt(data.editions.stats.record.routes.both.stops)} 站出发，补入遗漏的点位，校正坐标和地址，移出重复或存疑的记录。部分位置只能确定到楼宇或街区。</p>
      <Topic icon={NotebookPen} title="复核手记" action={review}>对照新旧坐标与资料</Topic>
    </>}
    <h3 className="ev-metric">影片版的 {fmt(inputs.length)} 个来源 <strong>{fmt(total)} <small>条候选记录</small></strong></h3>
    <div className="ev-sources">
      {inputs.map(([k,n])=><a href={REPO+'/tree/main/sources/'+k} key={k} target="_blank" rel="noreferrer">
        <span>{sources[k]}</span><div><i style={{width:100*n/inputs[0][1]+'%'}}/></div><b>{fmt(n)}</b><ArrowUpRight/>
      </a>)}
    </div>
    <p>按坐标、店号和地址比对同品牌的邻近记录，影片版最终收录 {fmt(data.nodes.length)} 个点。其中 {fmt(choice.flags.single)} 个只见于一份数据。不同来源也可能共用上游记录。</p>
    <p className="fine">另存 {fmt(choice.review_clusters)} 组存疑点和 {fmt(data.unlocated)} 条缺坐标记录供复核。后续版本另有增补与修订。</p>
    {version!=='revised'&&<Topic icon={NotebookPen} title="复核手记" action={review}>对照新旧坐标与资料</Topic>}
    <Topic icon={MapPinPlus} title="首批补站" action={updates}>输入坐标，试加一站</Topic>
    <Topic icon={ScanSearch} title="旧版存疑点" action={questions}>在立体地形图上试算绕行距离</Topic>
  </>;
}

function MarketTable({data,version,compare}:EditionProps){
  const [query,setQ]=useState(''),[filter,setFilter]=useState<Route>('both');
  const term=normalize(query.trim());
  const rows=marketsFor(data,version).filter(([cc,b])=>(b===filter||filter==='both')&&normalize(countryName(cc)+' '+cc).includes(term))
    .sort((a,b)=>Math.abs(b[2]-b[3])-Math.abs(a[2]-a[3]));
  return <div className="ev-markets">
    <EditionLine version={version} compare={compare}><span role="status">{fmt(rows.length)} 项</span></EditionLine>
    <p className="fine">按两家品牌各自的完整市场表比较，部分地区合并披露。相差为地图点数减披露数，按绝对值降序排列。</p>
    <div className="ev-filters">
      <label><Search aria-hidden="true"/><Input type="search" placeholder="国家、地区或代码" aria-label="筛选市场" value={query} onValueChange={setQ}/></label>
      <select value={filter} aria-label="筛选品牌" onChange={e=>setFilter(e.target.value as Route)}>
        <option value="both">两个品牌</option><option value="mcd">麦当劳</option><option value="kfc">肯德基</option>
      </select>
    </div>
    <div className="market-table" key={filter+term} tabIndex={0} role="region" aria-label="各市场披露数和地图点数对照">
      <table aria-label="分市场核对"><thead><tr>
        <th>报告市场</th><th>品牌</th><th>地图点</th><th>披露数</th><th>相差</th>
      </tr></thead><tbody>
        {rows.map(([cc,b,n,ref,date])=>{
          const link=data.links[b+'/'+cc];
          const title=link&&(link[0]==='brand'?'品牌资料':b==='mcd'&&cc==='MO'?'持牌查询':'查门店');
          return <tr key={cc+b}>
            <td>{countryName(cc)}
              {link&&<a className="directory-link" title={link[2]} aria-label={countryName(cc)+names[b]+title} target="_blank" rel="noreferrer" href={link[1]}>{title} ↗</a>}
            </td>
            <td>{names[b]}</td><td>{fmt(n)}</td><td>{fmt(ref)}<time dateTime={date} title={date}>{date.slice(0,7).replace('-','.')}</time></td><td>{signed(n-ref)}</td>
          </tr>;
        })}
      </tbody></table>
      {!rows.length&&<p>没有匹配项。试试其他地区或品牌。</p>}
    </div>
    {rows.some(([cc,b])=>cc==='CN'&&b==='mcd')&&<p className="fine ev-current">内地麦当劳在 2026 年 9 月末已披露 {fmt(data.mainlandByBrand.mcd)} 家。打开「中国内地」可按同一季度对照两家品牌。</p>}
    <p className="fine">点市场名下的链接核对门店。部分市场只提供品牌或运营方资料，查询页可能需要当地网络或应用。<a href={REPO+'/tree/main/sources/locators'} target="_blank" rel="noreferrer">核对入口说明 ↗</a></p>
  </div>;
}

function Mainland({data,version,compare,directory,notices}:CoverageProps){
  const rows=marketsFor(data,version).filter(r=>r[0]==='CN');
  const count=rows.reduce((v,r)=>v+r[2],0);
  // September 2026 total for both brands. The market table's McDonald's column is from December 2025.
  const disclosed=data.mainlandOfficial;
  const rest=data.editions.stats[version].routes.both.stops-count;
  const restRef=data.official.both-disclosed;
  return <>
    <EditionLine version={version} compare={compare}>中国内地</EditionLine>
    <h3 className="ev-metric">内地收录 <strong>{fmt(count)} <small>个地图点</small></strong></h3>
    <p>2026 年 9 月末，<a target="_blank" rel="noreferrer" href="https://www.sec.gov/Archives/edgar/data/63908/000006390826000080/exhibit992-9302026.htm">麦当劳</a>与<a target="_blank" rel="noreferrer" href="https://ir.yumchina.com/news-releases/news-release-details/yum-china-reports-third-quarter-2026-results">肯德基</a>在内地合计披露 {fmt(disclosed)} 家门店。这里用同一季度的数字对比两家品牌。</p>
    <table className="ev-region" aria-label="中国内地与内地以外数量对比">
      <thead><tr><th>范围</th><th>地图点</th><th>披露数</th><th>相差</th></tr></thead>
      <tbody>
        {rows.map(([,b,n])=><tr key={b} className="ev-local">
          <td><span><RouteSymbol brand={b}/>{names[b]}</span></td><td>{fmt(n)}</td>
          <td>{fmt(data.mainlandByBrand[b])}</td><td>{signed(n-data.mainlandByBrand[b])}</td>
        </tr>)}
        <tr className="ev-subtotal"><td>内地合计</td><td>{fmt(count)}</td><td>{fmt(disclosed)}</td><td>{signed(count-disclosed)}</td></tr>
        <tr><td>内地以外</td><td>{fmt(rest)}</td><td>{fmt(restRef)}</td><td>{signed(rest-restRef)}</td></tr>
      </tbody>
    </table>
    {count<disclosed&&rest>restRef&&<p>内地的地图点少于披露数，其他地区合计却更多。两地的差额在全球总数里抵消了一部分。</p>}
    <Topic icon={BookOpen} action={directory} title="中国内地肯德基目录">{fmt(data.directory.places.length)} 个目录编号</Topic>
    <Topic icon={ListChecks} action={notices} title="中国内地麦当劳公示">{fmt(data.notices.length)} 个地区</Topic>
    <p className="fine">路线只采用许可开放、可以定位的记录。独立的<a target="_blank" rel="noreferrer" href={REPO+'/tree/main/sources/regional'}>中国内地目录</a>坐标只到两位小数，未用于计算。公示条数也不能直接当作门店数。</p>
    <div className="ev-links">
      <a target="_blank" rel="noreferrer" href={REPO+'/blob/main/sources/cn/README.md'}>核查记录<ArrowUpRight/></a>
      <a target="_blank" rel="noreferrer" href={REPO+'/blob/main/report/coverage.md'}>误差分析<ArrowUpRight/></a>
    </div>
  </>;
}

export function Coverage(props:CoverageProps&{showMarkets?:boolean}){
  return <Chapters label="收录数据" openAt={props.showMarkets?'分市场':undefined} sections={[
    ['收录概览',<CoverageSummary {...props}/>],
    ['分市场',<MarketTable {...props}/>],
    ['中国内地',<Mainland {...props}/>],
    ['来源复核',<SourceReview {...props}/>]
  ]}/>;
}
