import {useLayoutEffect,useRef,useState} from 'react';
import {Collapsible} from '@base-ui/react/collapsible';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {Toggle} from '@base-ui/react/toggle';
import {ArrowRight, ArrowUpRight, ChevronDown} from 'lucide-react';
import {fmt, REPO} from './data';
import {RouteSymbol} from './RoutePicker';
import trial from '../../sources/field/dec_linping/result.json';
import plates from '../../sources/field/dec_linping/map/plates.json';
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
  {id:'cq',title:'重庆两区 · 22 条许可记录，10 个餐厅线索',
    text:'南岸和渝中两区的 76 篇公示中，2 条属于总部或连锁管理，7 条是咖啡，2 条是轻食。解放碑协信餐厅两次公示用了同一证号。余下 10 个餐厅线索中，南坪上海城和民权路已有同址记录。其余 8 处仍缺定位或同店证据。',
    source:'八月许可公示',url:'https://scjgj.cq.gov.cn/zz/yzq/zwgk/fdzdgknr_146781/xzxk_146787/xzspjg/202608/t20260810_15913148.html'},
  {id:'leads',title:'内地麦当劳 · 15 处只查到地块',
    text:'核对 20 组旧址，2 组已经收录，3 组区县冲突。剩下 15 组还不能确定具体楼栋。比如昆明和谐广场有三栋商业楼，旧名单没有说明在哪一栋。',
    source:'和谐广场地块',url:'https://www.openstreetmap.org/way/301483749'},
  {id:'india_followup',title:'印度麦当劳 · 18 个标记离已收录站较远',
    text:'印度西南区州页上，239 个标记中有 18 个距最近的已收录麦当劳超过 500 米。Vapi、R T Nagar、Ulhasnagar 三处与旧址吻合，但对应的原始点更新于 2020 年，还需核实近期店号和营业情况。',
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
    <h3>哪些线索没加进路线？</h3>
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
