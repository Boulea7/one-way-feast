import {useLayoutEffect,useRef,useState} from 'react';
import {Collapsible} from '@base-ui/react/collapsible';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {Toggle} from '@base-ui/react/toggle';
import {ArrowRight, ArrowUpRight, ChevronDown} from 'lucide-react';
import {fmt, REPO} from './data';
import {RouteSymbol} from './RoutePicker';
import trial from '../../sources/field/dec_linping/result.json';
import plates from '../../sources/field/dec_linping/map/plates.json';
import philippines from '../../sources/field/dec_ph/summary.json';
import assignment from '../../sources/field/dec_assignment/assignment.json';
import './field-evidence.css';

type Mode='both'|'mcd';
type Point={lat:number;lon:number};
const field=REPO+'/tree/main/sources/field/dec_';

// The linework and these points share the same local plane. Distances use spherical arcs.
function Inset({mode,insert}:{mode:Mode;insert:boolean}){
  const {before,after}=trial.routes[mode];
  const {center:[x,y],widthKm,layers}=plates[mode];
  const scale=480/widthKm, dy=Math.PI/180*trial.radius_km*scale, dx=dy*Math.cos(y*Math.PI/180);
  const project=(p:Point)=>({x:240+(p.lon-x)*dx,y:132-(p.lat-y)*dy});
  const a=project(before),b=project(after),c=project(trial.candidate);
  const both=mode==='both', length=both?1:20;
  const original='M'+a.x+','+a.y+' L'+b.x+','+b.y;
  const approach='M'+a.x+','+a.y+' L'+c.x+','+c.y;
  const guide=approach+' L'+b.x+','+b.y;
  function node(pos:typeof a,station:typeof before,first:boolean){
    const right=!both&&first;
    const sx=right?14:0,sy=right?6:both&&!first?30:-19;
    return <g transform={'translate('+pos.x+' '+pos.y+')'}>
      {station.brand==='kfc'?<rect className="inset-k" x="-7" y="-7" width="14" height="14" rx="2"/>:
        <circle className="inset-m" r="7"/>}
      <text textAnchor={right?'start':'middle'} x={sx} y={sy}>第 {fmt(station.seq)} 站</text>
    </g>;
  }
  return <svg className="detour-map" viewBox="0 0 480 264" role="img" aria-label={
    '第 '+fmt(before.seq)+' 站'+(insert?'经过临平待核点':'直接')+'到原第 '+fmt(after.seq)+' 站。北向上，按原序号标注。'}>
    <g className="inset-land">
      {Object.entries(layers).map(([role,d])=><path className={'inset-'+role} key={role} d={d}/>)}
    </g>
    <g key={mode+String(insert)} fill="none" strokeLinejoin="round" strokeLinecap="round">
      <path d={original} className="inset-casing"/>
      <path d={original} className={insert?'inset-original':both?'inset-to-k':'inset-to-m'}/>
      {insert&&<>
        <path d={guide} className="inset-casing"/>
        <path d={both?approach:guide} className="inset-draw inset-to-m" pathLength="1"/>
        {both&&<path d={'M'+c.x+','+c.y+' L'+b.x+','+b.y} className="inset-to-k inset-next"/>}
      </>}
    </g>
    {node(a,before,true)}{node(b,after,false)}
    <g transform={'translate('+c.x+' '+c.y+')'}>
      <circle className="inset-ring" r="15"/>
      <circle className={insert?'inset-m':'inset-pending'} r="8"/>
      <g transform={both?"translate(9 30)":"translate(-92 0)"}>
        <rect x="-60" y="-14" width="120" height="29" rx="6" fill="var(--ink)"/>
        <text className="inset-label" y="6" textAnchor="middle">临平 · 待核</text>
      </g>
    </g>
    <g className="inset-key" transform="translate(453 29)">
      <text textAnchor="middle">N</text><path d="M0 5L7 24L0 20L-7 24Z"/>
    </g>
    <g className="inset-key" transform="translate(18 244)">
      <text y="-8">{length} km</text>
      <path stroke="var(--ink)" fill="none" d={'M0 -4V0h'+length*scale+'v-4'}/>
    </g>
  </svg>;
}

function Detour(){
  const [mode,choose]=useState<Mode>('both'),[insert,set]=useState(true);
  const route=trial.routes[mode];
  return <section className="detour">
    <h3>临平多一站，要多走多远？</h3>
    <p>临平银泰的麦当劳位置待核。保持原站序，试遍 {fmt(route.positions)} 种插法，找出绕行最少的一种。</p>
    <ToggleGroup<Mode> className="ev-scope" aria-label="选择临平实验路线" value={[mode]}
      onValueChange={values=>{if(values[0]){choose(values[0]);set(true)}}}>
      <Toggle value="both"><RouteSymbol brand="both"/>两家一起</Toggle>
      <Toggle value="mcd"><RouteSymbol brand="mcd"/>只吃麦当劳</Toggle>
    </ToggleGroup>
    <div className="detour-plate">
      <Inset mode={mode} insert={insert}/>
      <div className="detour-read" role="status">
        <div>
          <span>{insert?<>原段 {fmt(route.old_km,2)} <ArrowRight aria-hidden/>{fmt(route.in_km+route.out_km,2)}</>:<>原段 {fmt(route.old_km,2)}</>} 公里</span>
          <strong>{insert?'+'+fmt(route.delta_km,2):'0.00'} <small>公里</small></strong>
        </div>
        <button onClick={()=>set(!insert)}>{insert?'查看原段':'试加一站'}</button>
      </div>
    </div>
    <div className="detour-credit"><span>{insert?'灰线为原段':'显示原段'} · 原站号</span> <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a></div>
    <p>{mode==='both'?'两家肯德基之间正好可以插入这一站。':'单走麦当劳，最近的已收录站也在 '+fmt(trial.nearest_mcd.km,2)+' 公里外。'}只吃肯德基时，行程不变。</p>
    <p className="fine">历史资料给出三个不同门牌，尚未确认当前店址。模拟不改变正式路线。<a href={field+'linping'} target="_blank" rel="noreferrer">查看证据和算法 ↗</a></p>
  </section>;
}

const reports=[
  {id:'ph',title:'菲律宾 · 为什么地图比季报多出 '+philippines.difference+' 家肯德基？',
    text:'9 月末季报列出 '+philippines.disclosed+' 家，12 月品牌目录能定位 '+philippines.listed+' 家，地图上有 '+philippines.route+' 个编号。目录坐标都能在地图上找到，部分记录同源。余下 '+philippines.residual+' 个旧编号里，有 '+philippines.thresholds.find(r=>r.radius_m===250)!.residual+' 个距离目录标记不超过 250 米。同一商场可能有多家店，不能把差额当成重复数。',
    source:'肯德基菲律宾',url:'https://www.kfc.com.ph/stores'},
  {id:'venues',title:'中国内地 · 22 家新收录门店，21 家标到建筑',
    text:'交叉核对店号、品牌公示、活动名单、商场和道路后，补入 17 家肯德基与 5 家麦当劳。杭州星耀中心只能标到地块。天津滨江一店已公告关店，按路口位置推定并撤下一个旧点，270 号二店和 127 号四店仍保留。',
    source:'天津关店公告',url:'https://www.mcdonalds.com.cn/news/20251124-TianJin-CUBE-Restaurant'},
  {id:'bank',title:'上海和广州 · 旧活动名单能核对多少店址？',
    text:'两场银行活动列了 953 条肯德基记录。按城市、分店名和可用的店号交叉核对，有 421 个区域编号符合条件。其中 353 个能提取短门牌。两场活动都由同一家银行发布，旧址仍须另查营业证据。',
    source:'浦发银行活动表',url:'https://ccc.spdb.com.cn/miniSite/2248/358d22a/list.shtml'},
  {id:'cq',title:'重庆两区 · 22 条许可记录，10 个餐厅线索',
    text:'南岸和渝中两区的 76 篇公示中，2 条属于总部或连锁管理，7 条是咖啡，2 条是轻食。解放碑协信餐厅两次公示用了同一证号。余下 10 个餐厅线索中，南坪上海城和民权路已有同址记录。其余 8 处仍缺定位或同店证据。',
    source:'八月许可公示',url:'https://scjgj.cq.gov.cn/zz/yzq/zwgk/fdzdgknr_146781/xzxk_146787/xzspjg/202608/t20260810_15913148.html'},
  {id:'leads',title:'内地麦当劳 · 15 处只查到地块',
    text:'核对 20 组旧址，2 组已经收录，3 组区县冲突。剩下 15 组还不能确定具体楼栋。比如昆明和谐广场有三栋商业楼，旧名单没有说明在哪一栋。',
    source:'和谐广场地块',url:'https://www.openstreetmap.org/way/301483749'},
  {id:'india_followup',title:'印度麦当劳 · v1.7.1 筛出 18 个较远标记',
    text:'印度西南区州页的 239 个标记中，有 18 个距 v1.7.1 最近的麦当劳超过 500 米。此后又通过网站地图补入 13 家。Vapi、R T Nagar、Ulhasnagar 三处与旧址吻合，但对应的原始点更新于 2020 年，还需核实近期店号和营业情况。',
    source:'历史活动名单',url:'https://mcdonaldsindia.com/tac.html'},
];

export function FieldEvidence({directory,returnCq}:{directory:(id:string)=>void;returnCq:boolean}){
  const back=useRef<HTMLButtonElement>(null);
  useLayoutEffect(()=>{
    if(!returnCq)return;
    const handle=requestAnimationFrame(()=>{
      back.current?.scrollIntoView({block:'start'});
      back.current?.focus({preventScroll:true});
    });
    return ()=>cancelAnimationFrame(handle);
  },[returnCq]);
  return <>
    <Detour/>
    <h3>这些线索，查到哪一步了？</h3>
    {reports.map(r=><Collapsible.Root className="ev-more field-report" key={r.id} defaultOpen={r.id==='cq'&&returnCq}>
      <Collapsible.Trigger ref={r.id==='cq'?back:undefined}>{r.title}<ChevronDown/></Collapsible.Trigger>
      <Collapsible.Panel>
        <p>{r.text}</p>
        {r.id==='cq'&&<button className="permit-open" onClick={()=>directory('CHQ352')}>在目录里核对开埠遗址公园餐厅<ArrowRight/></button>}
        <div className="ev-links">
          <a href={field+r.id} target="_blank" rel="noreferrer">逐条复核<ArrowUpRight/></a>
          <a href={r.url} target="_blank" rel="noreferrer">{r.source}<ArrowUpRight/></a>
        </div>
      </Collapsible.Panel>
    </Collapsible.Root>)}
  </>;
}

export function OneToOne(){
  const {rows,radii}=assignment;
  const [km,select]=useState(5);
  const {isolated,competing,paired,mainland_only}=radii.find(r=>r.km===km)!;
  const parts=[
    {label:'最多可配对',count:paired},
    {label:'有候选，至少剩余',count:competing},
    {label:'范围内无地图点',count:isolated},
  ];
  return <section className="pair-study">
    <h3>附近有肯德基，能算收录了吗？</h3>
    <p>多条线索可能指向同一家店。选一个查找半径，看看每家店只认领一条线索时，还能配上多少对。</p>
    <ToggleGroup className="ev-scope" aria-label="允许的配对距离" value={[String(km)]}
      onValueChange={values=>{if(values[0])select(Number(values[0]))}}>
      {radii.map(({km:r})=><Toggle key={r} value={String(r)} aria-label={r+' 公里以内'}>{r} <span>km</span></Toggle>)}
    </ToggleGroup>
    <figure aria-live="polite" aria-atomic="true">
      <figcaption>内地肯德基线索 <strong>共 {fmt(rows)} 条</strong></figcaption>
      <div className="pair-near">
        <b>{fmt(rows-isolated)} 条</b>在 {km} 公里内有候选店
      </div>
      <div className="pair-brace" aria-hidden="true" style={{width:100*(rows-isolated)/rows+'%'}}/>
      <div className="pair-track" aria-hidden="true">
        {parts.map(({label,count})=><i key={label} style={{width:100*count/rows+'%'}}/>)}
      </div>
      <dl>{parts.map(({label,count})=><div key={label}><dt>{label}</dt><dd>{fmt(count)}</dd></div>)}</dl>
    </figure>
    <p>在全球已收录的肯德基中，最多配成 <b>{fmt(paired)} 对</b>。即使达到这个上限，仍有 {fmt(competing)} 条线索附近有店，但候选店都已配给其他线索。{mainland_only<paired?'只允许匹配内地门店时，上限是 '+fmt(mainland_only)+' 对。':''}</p>
    <p className="fine">配对方案可能有多种。目录坐标只到两位小数，距离近也可能是两家店。未配上的线索可能重复或已经过期，不能直接算成漏店。<a href={field+'assignment'} target="_blank" rel="noreferrer">验算配对上限 ↗</a></p>
  </section>;
}
