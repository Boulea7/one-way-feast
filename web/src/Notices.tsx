import {useLayoutEffect,useMemo,useRef} from 'react';
import {Toggle} from '@base-ui/react/toggle';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {Input} from '@base-ui/react/input';
import {ArrowLeft,ArrowUpRight,FileText,Search,X,NotebookPen} from 'lucide-react';
import {type Data,fmt,REPO} from './data';
import {cityIndex,cityMatches,cityModes,cityNotes,cityRemoved,cityCorrections,type CityMode} from './city';
import audit from '../../sources/cn/disclosures.json';
import coverage from '../../sources/field/dec_city/fieldcheck-summary.json';
import {NoticeLookup} from './NoticeLookup';
import './notices.css';

type Props={
  byName:boolean;toggleName:(b:boolean)=>void;branchText:string;setBranchText:(q:string)=>void;
  data:Data;query:string;setQuery:(s:string)=>void;mode:CityMode;setMode:(m:CityMode)=>void;
  back:()=>void;locate:(id:string)=>void;showNote:(id:string)=>void;
};
export function Notices({data,back,byName,toggleName,branchText,setBranchText,locate,query,setQuery,mode,setMode,showNote}:Props){
  const index=useMemo(()=>cityIndex(data.notices),[data]);
  const {selected,limit,noticeCount,mapCount}=cityMatches(index,mode,query);
  const notes=useMemo(()=>new Map(data.editions.fieldcheck.changes.map(p=>[p.id,p])),[data]);
  const list=useRef<HTMLDivElement>(null);
  useLayoutEffect(()=>{if(list.current)list.current.scrollTop=0},[query,mode]);
  return <div className="notice-page">
    <div className="notice-head">
      <div><strong>{fmt(audit.rows)}</strong><span>官网公示行</span></div>
      <div><strong>{fmt(byName?audit.names:index.assigned)}</strong><span>{byName?'不同名称':'区内点位'}</span></div>
      <div><strong>{fmt(byName?Object.keys(data.noticeLookup.stops).length:index.empty.length)}</strong><span>{byName?'已关联地图':'零站地区'}</span></div>
    </div>
    {byName?<p>用完整店名核对<a href={audit.source} target="_blank" rel="noreferrer">官网公示</a>。查询只在本机进行，能确认对应门店时会显示地图入口。</p>:<p>在<a href={audit.source} target="_blank" rel="noreferrer">官网公示</a>的 {fmt(audit.cities)} 个地区里，{fmt(index.empty.length)} 个地区仍找不到麦当劳地图点，涉及 {fmt(index.emptyRows)} 行公示。公示行和地图编号都可能重记，<strong>地图差不等于漏店数</strong>。</p>}
    <div className="notice-tabs">
      <ToggleGroup aria-label="公示查询方式" value={[byName?'name':'district']}
        onValueChange={v=>{if(v.length)toggleName(v[0]==='name')}}>
        <Toggle value="district">按地区对照</Toggle>
        <Toggle value="name">查完整店名</Toggle>
      </ToggleGroup>
    </div>
    {byName?<NoticeLookup data={data} term={branchText} change={setBranchText} showNote={showNote} locate={locate}/>:<>
    <ToggleGroup className="ev-scope notice-filters" aria-label="按地区收录情况筛选" value={[mode]}
      onValueChange={v=>{if(v.length)setMode(v[0] as CityMode)}}>
      {Object.entries(cityModes).map(([key,label])=><Toggle value={key} key={key}>{label}</Toggle>)}
    </ToggleGroup>
    <label className="searchbox"><Search/><Input aria-label="搜索公示地区" value={query} placeholder="输入地区，如上海、三明、绵阳" onValueChange={setQuery} type="search"/>
      {query&&<button onClick={()=>setQuery('')} aria-label="清除地名"><X/></button>}</label>
    <div className="notice-menu" role="status"><span>{selected.length} 个地区</span><span>公示 {fmt(noticeCount)} 行 · 地图 {fmt(mapCount)} 站</span></div>
    <div className="notice-columns" aria-hidden="true">
      <span>地区</span><span className="notice-key">公示与地图</span>
      <span className="notice-mc">公示</span><span className="notice-dot">地图</span><span>地图差</span>
    </div>
    <div className="notice-index" ref={list}>
      {selected.map(({city,n,pages,ambiguous,url,count,before,diff})=>
        <div className="notice-row" key={city}>
        <a href={url} target="_blank" rel="noreferrer" title={city+' · '+fmt(pages)+' 页，'+fmt(ambiguous)+' 行有多个链接编号'}
          aria-label={city+'，公示 '+n+' 行，地图 '+count+' 站，地图减公示 '+diff+'，查看官网公示'}>
          <div>{city}<small>{before!==count?'地图 '+fmt(before)+' → '+fmt(count)+' 站':fmt(pages)+' 页公示'}</small></div>
          <div className="notice-track" aria-hidden="true">
            <i style={{width:n/limit*100+'%'}}/><i hidden={count===0} style={{width:count/limit*100+'%'}}/>
          </div>
          <b>{fmt(n)}</b><b className={!count?'is-zero':''}>{fmt(count)}</b>
          <span>{diff>0?'+':''}{fmt(diff)}</span><ArrowUpRight/>
        </a>
        {(mode==='added'||!!cityRemoved.get(city)?.length||!!cityCorrections.get(city)?.incoming.length||
          !!cityCorrections.get(city)?.outgoing.length)&&<div className="notice-stops">
          {(['incoming','outgoing'] as const).map(direction=>cityCorrections.get(city)?.[direction].map(id=>
            <button key={id} onClick={()=>showNote(id)}>
              <NotebookPen/>{direction==='incoming'?'更正后移入':'更正后移出'} · {notes.get(id)?.name.replace(/^麦当劳\s*·\s*/,'')}
            </button>))}
          {mode==='added'&&cityNotes.get(city)?.map(id=>{
            const stop=notes.get(id);
            return stop&&<button key={id} aria-label={city+' · 查看'+stop.name+'的查漏手记'} onClick={()=>showNote(id)}>
              <NotebookPen/>{stop.name.replace(/^麦当劳\s*·\s*/,'')}
            </button>
          })}
          {cityRemoved.get(city)?.map(id=><button key={id}
            aria-label={city+' · 查看移出站点 '+id+' 的查漏手记'} onClick={()=>showNote(id)}>
            <NotebookPen/>移出旧站 · {id.slice(-5)}
          </button>)}
        </div>}
        </div>)}
      {!selected.length&&<p>没有符合筛选的地区。<button onClick={()=>{setMode('all');setQuery('')}}>清除筛选</button></p>}
    </div>
    </>}
    <p className="fine">{byName?'页码和行号对应本次快照，官网顺序可能变动。店名匹配不能确认营业状态。':('点地区查看原文。'+(mode==='added'?'点店名查看核查依据。':'')+'地图差为地图点数减公示行数。')}公示取自 {audit.dates_utc[0]} 的 {fmt(audit.pages)} 页，{fmt(audit.names)} 个不同名称，{fmt(audit.ambiguous)} 行有多个证照链接编号。{!byName&&<>地图按补漏版点位与 Overture 陆地边界统计，{coverage.mcd.total-index.assigned} 个内地编号未归入这些地区。</>}</p>
    <div className="actions"><button className="soft" onClick={back}><ArrowLeft/>内地对照</button>
      {!byName&&<button className="soft" onClick={()=>showNote('add-9504e7df7e9b1')}><NotebookPen/>三明怎样补站</button>}
      <a className="soft" href={REPO+'/tree/main/sources/'+(byName?'cn':'field/dec_city')} target="_blank" rel="noreferrer"><FileText/>方法与原表</a>
    </div>
  </div>;
}
