import {useLayoutEffect,useRef,useState} from 'react';
import {Collapsible} from '@base-ui/react/collapsible';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {Toggle} from '@base-ui/react/toggle';
import {ArrowRight, ArrowUpRight, ChevronDown} from 'lucide-react';
import {fmt, REPO} from './data';
import {RouteSymbol} from './RoutePicker';
import trial from '../../sources/field/dec_linping/result.json';
import {LinpingInset} from './LinpingInset';
import philippines from '../../sources/field/dec_ph/summary.json';
import assignment from '../../sources/field/dec_assignment/assignment.json';
import './field-evidence.css';

type Mode='both'|'mcd';
const field=REPO+'/tree/main/sources/field/dec_';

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
      <LinpingInset mode={mode} insert={insert}/>
      <div className="detour-read" role="status">
        <div>
          <span>{insert?<>原段 {fmt(route.old_km,2)} <ArrowRight aria-hidden/>{fmt(route.in_km+route.out_km,2)}</>:<>原段 {fmt(route.old_km,2)}</>} 公里</span>
          <strong>{insert?'+'+fmt(route.delta_km*1000,1):'0.0'} <small>米</small></strong>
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
  {id:'leads',title:'内地麦当劳 · 15 处补入地块参考点',
    text:'旧名单里有 20 组候选，2 组此前已在路线中，3 组区县冲突。其余 15 组在本版补入，位置只精确到商场地块。比如昆明和谐广场有三栋商业楼，名单没有写明在哪一栋。',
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
