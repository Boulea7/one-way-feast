import {useLayoutEffect, useMemo, useRef, useState, type MouseEvent} from 'react';
import {ArrowLeft, ArrowUpRight, ChevronDown, ChevronLeft, ChevronRight, Search, X} from 'lucide-react';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {Toggle} from '@base-ui/react/toggle';
import {fmt, locationName, REPO, type Data} from './data';
import {routeFor} from './additions';
import {
  categories, coordinates, degree, drawDirectory, findPlaces, locality, nearby, nearestDot,
  readDirectory, reasons, type Directory, type DirectoryRows, type Dot, type Filter,
  type Gap, type Group, type Match, type Place, type Result,
} from './china-directory';
import permits from '../../sources/field/dec_cq/lookup.json';
import PinComparison from './PinComparison';
import './china-directory.css';

const register=new Map(Object.entries(permits));

type Open=(group:Group)=>void;
const pageSize=5;
const source='https://bizlocationdb.com/locations/kfc';
const licensing='https://creativecommons.org/licenses/by/4.0/';
const prices='https://drivethruindex.com/brands/kfc-cn';
const filters=Object.keys(categories) as Filter[];

const ranges=[0,5,20] as const;
function gapLabel(km:number,spoken=false){
  if(km<.1)return spoken?'不到 0.1':'<0.1';
  // Never show a rounded 5.0 or 20.0 in the strictly greater filter.
  for(const edge of [5,20])if(km>edge&&km<edge+.05)return (spoken?'超过 ':'>')+edge;
  return (spoken?'约 ':'')+fmt(km,1);
}

// Same required single-choice pattern as RoutePicker (coss/ui, MIT).
function DistanceFilter({gap,choose}:{gap:Gap;choose:(value:Gap)=>void}){
  return <div className="cnk-gap">
    <div><b>格点到最近肯德基</b>
      <small>编号不等于门店数，格点只供粗略比较。</small>
    </div>
    <ToggleGroup className="cnk-range" aria-label="筛选与最近肯德基的距离"
      orientation="horizontal" value={[String(gap)]}
      onValueChange={values=>{
        const next=ranges.find(g=>String(g)===values[0]);
        if(next!==undefined&&next!==gap)choose(next);
      }}>
      {ranges.map(g=><Toggle key={g} value={String(g)}>{g?'超过 '+g+' 公里':'不限距离'}</Toggle>)}
    </ToggleGroup>
  </div>;
}

function Chart({result,open}:{result:Result;open:Open}){
  const ref=useRef<HTMLCanvasElement>(null);
  const dots=useRef<Dot[]>([]);
  const [hovered,highlight]=useState<Dot>();
  useLayoutEffect(()=>{
    const canvas=ref.current!;
    function render(){
      dots.current=drawDirectory(canvas,result.groups);
      highlight(undefined);
    }
    render();
    const observer=new ResizeObserver(render);
    observer.observe(canvas);
    return ()=>observer.disconnect();
  },[result]);
  function closest(e:MouseEvent<HTMLCanvasElement>){
    const rect=e.currentTarget.getBoundingClientRect();
    return nearestDot(dots.current,(e.clientX-rect.left)*e.currentTarget.clientWidth/rect.width,
      (e.clientY-rect.top)*e.currentTarget.clientHeight/rect.height);
  }
  const group=result.groups[0];
  return <div className="cnk-film">
    <div className="cnk-metrics" role="status">
      <div><strong>{fmt(result.records)}</strong> 个编号</div>
      <div><strong>{fmt(result.groups.length)}</strong> 个格点</div>
      <span>0.01°</span>
    </div>
    <div className="cnk-plate">
      <canvas ref={ref} role="img"
        aria-label={'编号分布图，坐标按目录原值绘制。可用结果列表查看所有匹配格点。'}
        onMouseMove={e=>highlight(closest(e))} onMouseLeave={()=>highlight(undefined)}
        onClick={e=>{const d=closest(e);if(d)open(d.group)}}/>
      {!group&&<div className="cnk-blank">没有匹配的坐标</div>}
      {hovered&&<div className="cnk-lens" style={{left:hovered.x,top:hovered.y}}>
        <span style={{transform:'translate('+(hovered.x<95?'0':hovered.x>(ref.current?.clientWidth??0)-95?'-100%':'-50%')+
          ','+(hovered.y<51?'16px':'calc(-100% - 16px)')+')'}}>
          {hovered.group.items[0].alias} · {hovered.group.items.length} 个编号
        </span>
      </div>}
    </div>
    <div className="cnk-key"><span>单个编号</span><span>多个编号</span><span>点选坐标查看</span></div>
  </div>;
}

function Cluster({index,group,open}:{index:Directory;group:Group;open:Open}){
  const patches=nearby(index,group);
  const label=[...new Set(group.items.map(p=>p.alias))].join('、');
  return <div className="cnk-film cnk-local">
    <div className="cnk-metrics">
      <div><strong>{label}</strong></div><span>{coordinates(group)}</span>
    </div>
    <div className="cnk-board" role="group" aria-label="所选坐标周围的全部目录编号，向上为北，向右为东">
      {patches.map((g,i)=><div key={i}>
        {i<5&&<span>{degree(group.lon-2+i)}</span>}
        {i%5===0&&<small>{degree(group.lat+2-i/5)}</small>}
        {g?<button key={g.cell} onClick={()=>open(g)}
          aria-label={coordinates(g)+' · '+g.items.length+' 个编号'} aria-pressed={g.cell===group.cell}>
          {g.items.length}
        </button>:<i/>}
      </div>)}
    </div>
    <div className="cnk-cell-key">每格 0.01°　·　数字为该格全部编号数</div>
  </div>;
}


function Matches({filter,result,page,turn,choose,open,reset}:{
  filter:Filter;result:Result;page:number;turn:(n:number)=>void;
  choose:(f:Filter)=>void;open:Open;reset:()=>void;
}){
  const total=Math.ceil(result.groups.length/pageSize);
  const start=(page-1)*pageSize;
  const groups=result.groups.slice(start,start+pageSize);
  return <div className="cnk-list">
    <div className="cnk-filters" role="group" aria-label="按名称线索筛选">
      {filters.map(f=><button key={f} aria-pressed={filter===f} onClick={()=>choose(f)}>
        {categories[f]}<b>{fmt(result.counts[f])}</b>
      </button>)}
    </div>
    {groups.length?<><div className="cnk-list-label"><span>{result.gap?'按距离从远到近':'按格合并 · 点开查编号'}</span><span>距离 / 公里</span><span>编号数</span></div>
      <div className="cnk-lines">
        {groups.map(group=>{
          const p=group.items[0];
          const km=result.matches.get(group.cell)!.km;
          return <button key={group.cell} data-cnk-cell={group.cell} onClick={()=>open(group)}
            aria-label={locality(p)+' '+p.name+' '+p.id+'，距补漏版最近肯德基'+gapLabel(km,true)+' 公里，'+group.items.length+' 个匹配编号，查看同格编号'}>
            <span><b>{p.name}</b><small>{locality(p)}　{p.id}</small></span>
            <span className="cnk-km">{gapLabel(km)}</span><strong>{group.items.length}</strong><ChevronRight/>
          </button>;
        })}
      </div>
      <div className="cnk-pager">
        <span aria-live="polite">第 {fmt(start+1)}–{fmt(start+groups.length)} 格</span>
        <button onClick={()=>turn(page-1)} aria-label="上一页" disabled={page<=1}><ChevronLeft/></button>
        <label><input type="number" aria-label="跳到目录页" inputMode="numeric" enterKeyHint="go"
          title="输入页码，按回车键跳转" key={page} min="1" max={total}
          defaultValue={page} onFocus={e=>e.currentTarget.select()}
          onKeyDown={e=>{
            if(e.key==='Enter'){
              e.preventDefault();const n=e.currentTarget.valueAsNumber;
              if(Number.isInteger(n)&&n>=1&&n<=total)turn(n);
              else e.currentTarget.value=String(page);
            }
          }} onBlur={e=>{e.currentTarget.value=String(page)}}/> / {fmt(total)}</label>
        <button onClick={()=>turn(page+1)} aria-label="下一页" disabled={page>=total}><ChevronRight/></button>
      </div>
    </>:<div className="cnk-empty">
      <b>{result.counts.all?'当前类别没有匹配项':result.matchedRows?'没有超过 '+result.gap+' 公里的格点':'未找到这个名称或编号'}</b>
      <span>{result.gap&&result.matchedRows?'选择「不限距离」或扩大搜索范围':'试试城市名、编号或店名片段'}</span>
      <button onClick={reset}>重置筛选</button>
    </div>}
  </div>;
}

function Permit({id}:{id:string}){
  const filing=register.get(id);
  if(!filing)return null;
  return <div className="cnk-permit">
    <a href={filing.url} target="_blank" rel="noreferrer">
      重庆市监公示 · {filing.day} · 序号 {filing.row}<ArrowUpRight/>
    </a>
    <div>{filing.basis==='exact_name'?'餐厅同名，入口待核':'同址线索 · '+filing.branch} · {filing.permit}</div>
    {filing.warning==='inverted_dates'&&<strong>原表有效期早于发证日，日期待核。</strong>}
  </div>;
}

function Cards({group,focus,match,index,compare}:{group:Group;focus:Place;match:Match;index:Directory;compare:(id:string)=>void}){
  const {stop,seq,km}=match;
  const site=[locationName(stop),stop.address||stop.name].join(' · ');
  const sorted=[focus,...group.items.filter(p=>p.id!==focus.id)];
  return <div className="cnk-list">
    <div className="cnk-nearest" role="status">
      <b>格点距最近肯德基{gapLabel(km,true)} 公里</b>
      <span>补漏版 · 肯德基第 {fmt(seq)} 站 · {stop.id}</span>
      <span dir="auto">{site}</span>
      <a href={'./index.html?edition=fieldcheck&route=kfc&view=stop&stop='+stop.id}
        target="_blank" rel="noreferrer">查看附近已收录站<ArrowUpRight/></a>
    </div>
    <div className="cnk-title">此格全部 <strong>{group.items.length}</strong> 个编号</div>
    <div className="cnk-cards" tabIndex={0} aria-label="同一坐标下的全部编号" key={group.cell}>
      {sorted.map(p=><div key={p.id} className={'cnk-type-'+p.category}>
        <div><b>{p.name}</b><small>{locality(p)}　{p.id}</small></div>
        <span>{categories[p.category]}<small>{reasons[p.reason]}</small></span>
        <Permit id={p.id}/>
        {index.evidence.has(p.id)&&<button className="cp-mark" onClick={()=>compare(p.id)}>
          {p.id} · 查看编号引用站<ChevronRight/>
        </button>}
      </div>)}
    </div>
    <div className="cnk-remark">目录坐标只到 0.01°。距离近不代表同店，同格也可能有多家餐厅。此处列出该格全部类别。</div>
  </div>;
}

function Credits({scope,index,back}:{scope:string;index:Directory;back:()=>void}){
  const local=index.regions.get(scope);
  const menu=local?.menu??index.menu;
  const total=local?.total??index.all.length;
  return <div className="cnk-credits">
    <div className="cnk-compare">
      <span>{scope||'内地'} · 独立统计，不随筛选变化</span>
      <a href={source} target="_blank" rel="noreferrer">
        8 月目录 <b>{fmt(total)}</b> 个编号<ArrowUpRight/>
      </a>
      <a href={local?.url??prices} target="_blank" rel="noreferrer">
        12 月价格页 <b>{fmt(menu)}</b> 家<ArrowUpRight/>
      </a>
    </div>
    <p className="fine">目录含咖啡、取餐点等。坐标仅两位小数，坐标系未知，未用于路线。距离按格点到补漏版全球肯德基的最短球面弧估算。
      <a href={REPO+'/tree/main/sources/regional'} target="_blank" rel="noreferrer">逐条表和分类规则</a>
    </p>
    <div className="cnk-source">
      <span><a href={source} target="_blank" rel="noreferrer">© 2026 BizLocationDB</a> · <a href={licensing} target="_blank" rel="noreferrer">CC BY 4.0</a> · 08.13，已分类、译名及脱敏
        <br/><a href={local?.url??prices} target="_blank" rel="noreferrer">Drive Thru Index</a> · 2026.12.06，口径不同，差额不能当作新增店数</span>
      <button onClick={back}><ArrowLeft/>内地对照</button>
    </div>
  </div>;
}


export function ChinaDirectory({rows,data,back,selection,change,backToReport,visit}:{
  backToReport?:()=>void;visit:(i:number)=>void;
  rows:DirectoryRows;data:Data;back:()=>void;selection:string;change:(id:string)=>void;
}){
  const index=useMemo(()=>readDirectory(rows,routeFor(data,'kfc','fieldcheck')),[rows,data]);
  const [grid,viewGrid]=useState(false);
  const [gap,setGap]=useState<Gap>(0);
  const [query,setQuery]=useState(selection);
  const [region,setRegion]=useState('');
  const [filter,setFilter]=useState<Filter>('all');
  const [page,turn]=useState(1);
  const focus=selection?index.all.find(p=>p.id===selection):undefined;
  const root=useRef<HTMLDivElement>(null);
  const result=useMemo(()=>findPlaces(index,region,query,filter,gap),[index,region,query,filter,gap]);
  const group=focus?index.cells.get(focus.cell):undefined;
  const previous=useRef(!!group);
  const bookmark=useRef({top:0,cell:focus?.cell??0});
  useLayoutEffect(()=>{
    if(previous.current===!!group)return;
    previous.current=!!group;
    const dialog=root.current?.closest('.inside');
    if(dialog)dialog.scrollTop=group?0:bookmark.current.top;
    // Return to the triggering row without opening a phone keyboard.
    const target=group?'.cnk-return':'[data-cnk-cell="'+bookmark.current.cell+'"]';
    (root.current?.querySelector<HTMLElement>(target)??root.current)?.focus({preventScroll:true});
  },[group]);
  function choose(f:Filter){setFilter(f);turn(1)}
  function open(g:Group){
    if(!group)viewGrid(false);
    if(!group)bookmark.current={top:root.current?.closest('.inside')?.scrollTop??0,cell:g.cell};
    change(g.items[0].id);
  }
  const hasCitation=focus&&index.evidence.has(focus.id);
  function seeProof(code:string){
    viewGrid(false);
    if(!group)bookmark.current={top:root.current?.closest('.inside')?.scrollTop??0,cell:0};
    change(code);
    const dialog=root.current?.closest('.inside');
    if(dialog)dialog.scrollTop=0;
  }
  function reset(){setQuery('');setRegion('');setGap(0);choose('all')}
  return <div className="cnk" ref={root} tabIndex={-1}>
    {focus&&group?<div className="cnk-detail">
      <button className="cnk-return" onClick={backToReport??(()=>change(''))}><ArrowLeft/>{backToReport?'返回重庆复核':'返回查询'}</button>
      {hasCitation?<div className="cp-mode" role="group" aria-label="对照方式">
        <button aria-pressed={!grid} onClick={()=>viewGrid(false)}>编号与距离</button>
        <button aria-pressed={grid} onClick={()=>viewGrid(true)}>同格编号</button>
      </div>:<span>{focus.region} · {focus.city}</span>}
    </div>:<div className="cnk-tools">
      <label className="cnk-region">
        <select value={region} onChange={e=>{setRegion(e.currentTarget.value);turn(1)}} aria-label="筛选省级地区">
          <option value="">全部地区</option>
          {[...index.regions].map(([name])=><option key={name} value={name}>{name}</option>)}
        </select><ChevronDown/>
      </label>
      <label className="searchbox"><Search/>
        <input type="search" aria-label="搜索目录店名、城市或编号" placeholder="店名、城市或编号" value={query}
          onChange={e=>{setQuery(e.currentTarget.value);turn(1)}}/>
      </label>
      {(query||region||gap>0||filter!=='all')&&<button className="cnk-reset" title="重置筛选" aria-label="重置筛选" onClick={reset}><X/></button>}
    </div>}
    {!group&&<DistanceFilter gap={gap} choose={value=>{setGap(value);turn(1)}}/>}
    {focus&&hasCitation&&!grid?<PinComparison focus={focus} index={index} select={change} visit={visit}/>:
    <div className="cnk-main">
      {focus&&group?<>
        <Cluster group={group} index={index} open={open}/>
        <Cards group={group} focus={focus} index={index} compare={seeProof} match={index.matches.get(group.cell)!}/>
      </>:<>
        <Chart result={result} open={open}/>
        <Matches filter={filter} result={result} page={page} turn={turn} choose={choose} open={open} reset={reset}/>
      </>}
    </div>}
    {!group&&index.exceptions.length>0&&<button className="cp-teaser" onClick={()=>seeProof(index.exceptions[0].id)}>
      <strong>最近的就是同一家吗？</strong>
      <span>{fmt(index.evidence.size)} 条编号引用中，{fmt(index.exceptions.length)} 条指向更远的站</span>
      <ChevronRight/>
    </button>}
    <Credits scope={focus?.region??region} index={index} back={back}/>
  </div>;
}
