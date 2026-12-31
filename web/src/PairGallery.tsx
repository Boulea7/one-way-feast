import {useMemo,useRef,useState} from 'react';
import {Button} from '@base-ui/react/button';
import {Input} from '@base-ui/react/input';
import {ArrowUpRight,Check,ChevronLeft,ChevronRight,ListFilter,MapPin,Search,X} from 'lucide-react';
import {fmt,names} from './data';
import {addedCount,filmCount,findPairs,marketCounts,pairIndex,visitNumbers,type PairRoute} from './pair-gallery';
import burger from './burger.svg';
import bucket from './bucket.svg';
import {PairModel} from './VenueModel';
import './pair-gallery.css';

type Props={route:PairRoute|null;onVisit:(stopId:string)=>void;initialPair?:string;
  onFilter?:(count:number,added:boolean,searching:boolean)=>void;
  onPairChange?:(firstStopId:string|null)=>void};

export default function PairGallery(props:Props){
  // Opening another deep link in the same sheet resets the previous filter.
  return <Gallery key={props.initialPair} {...props}/>;
}

function Gallery({route,onVisit,initialPair,onPairChange,onFilter}:Props){
  const visits=useMemo(()=>visitNumbers(route),[route]);
  const markets=useMemo(()=>marketCounts(route,visits),[route,visits]);
  const [onlyAdded,setOnlyAdded]=useState(false);
  const [index,select]=useState(()=>pairIndex(initialPair));
  const [query,search]=useState('');
  const [draft,edit]=useState('');
  const input=useRef<HTMLInputElement>(null);
  const composing=useRef(false);
  const result=useRef<HTMLDivElement>(null);
  const matches=useMemo(()=>findPairs(query,visits,onlyAdded),[query,visits,onlyAdded]);
  const pair=matches[index];
  function filter(text:string,added=onlyAdded){
    const filtered=findPairs(text,visits,added);
    const first=filtered[0];
    onFilter?.(filtered.length,added,!!text.trim());
    setOnlyAdded(added);
    if(first!==pair)onPairChange?.(first?.stops[0].id??null);
    search(text);
    select(0);
  }
  function clear(){
    edit('');
    filter('');
    input.current?.focus({preventScroll:true});
  }
  function page(delta:number){
    if(matches.length<2)return;
    const next=(index+delta+matches.length)%matches.length;
    select(next);
    onPairChange?.(matches[next].stops[0].id);
  }
  return <section id="pair-gallery" tabIndex={-1} className="pair-gallery" aria-label="共享坐标的门店">
    {addedCount>0&&<div className="pair-edition">
      <span>{onlyAdded||query.trim()?'全部 '+(filmCount+addedCount)+' 组 · 片中 '+filmCount+' 组':<>片中 {filmCount} 组 · v1.9.0</>}</span>
      <Button aria-pressed={onlyAdded} onClick={()=>filter(query,!onlyAdded)}>
        {onlyAdded?<Check aria-hidden/>:<ListFilter aria-hidden/>}只看新增 {addedCount} 组
      </Button>
    </div>}
    <div className="pair-tools">
      <div className="pair-search">
        <Search aria-hidden/>
        <Input ref={input} autoComplete="off" spellCheck={false} aria-label="搜索城市、商场或铺号" aria-description="输入井号加联合路线站号，查找对应门店组" placeholder="城市、店号、#站号" value={draft}
          enterKeyHint="search" onCompositionStart={()=>{composing.current=true}}
          onCompositionEnd={e=>{composing.current=false;filter(e.currentTarget.value)}}
          onChange={e=>{edit(e.target.value);if(!composing.current)filter(e.target.value)}}
          onKeyDown={e=>{
            if(e.nativeEvent.isComposing||e.nativeEvent.keyCode===229||composing.current)return;
            if(e.key==='Escape'&&draft){e.preventDefault();e.stopPropagation();clear()}
            if(e.key==='Enter'){
              e.preventDefault();
              result.current?.focus({preventScroll:true});
              result.current?.scrollIntoView({block:'nearest'});
            }
          }}/>
        {draft&&<Button aria-label="清空搜索" onClick={clear}><X/></Button>}
      </div>
      <div className="pair-nav" role="group" aria-label="切换门店组" onKeyDown={e=>{
        if(e.altKey||e.metaKey||e.ctrlKey||e.shiftKey)return;
        if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();page(e.key==='ArrowLeft'?-1:1)}
      }}>
        <Button aria-label="上一组" disabled={matches.length<2} onClick={()=>page(-1)}><ChevronLeft/></Button>
        <span>{pair?index+1:0} / {matches.length}</span>
        <Button aria-label="下一组" disabled={matches.length<2} onClick={()=>page(1)}><ChevronRight/></Button>
      </div>
    </div>
    <div ref={result} tabIndex={-1} className="pair-result" aria-live="polite" aria-atomic="true">
      {pair&&<span className="pair-count">共 {matches.length} 组，第 {index+1} 组。</span>}
      {pair?<div className="pair-location"><h3>{pair.title}</h3><span>{pair.added&&<b>新增</b>}联合路线站号</span></div>:<span className="pair-empty">{onlyAdded?'新增组里没有匹配项，关闭「只看新增」可查全部门店。':'没有找到匹配的门店，试试城市名或铺号。'}</span>}
    </div>
    {pair&&<>
      <div className="pair-ticket">
        {pair.stops.map(stop=>{
          const n=visits.get(stop.id),brand=names[stop.brand];
          const label=[brand,stop.code,stop.address].filter(Boolean).join(' ');
          return <div key={stop.id} className="pair-stub" data-brand={stop.brand}>
            <strong><img alt="" src={stop.brand==='mcd'?burger:bucket}/>{brand}
              {stop.code&&<small>{stop.code}</small>}
            </strong>
            <Button disabled={!n} onClick={()=>onVisit(stop.id)}
              aria-label={n?'在联合路线查看'+label+'，第 '+fmt(n)+' 站':label+' 暂无站序'}>
              {n?<>第 {fmt(n)} 站<ChevronRight/></>:'暂无站序'}
            </Button>
            <div className="pair-address">{stop.address}</div>
            <a href={stop.url} target="_blank" rel="noreferrer" title={stop.label}
              aria-label={label+'，查看'+stop.label}>{stop.label}<ArrowUpRight/></a>
          </div>;
        })}
      </div>
      <PairModel key={pair.stops[0].id} id={pair.stops[0].id} mixed={pair.stops[0].brand!==pair.stops[1].brand}/>
      <p className="pair-story">{pair.story}<span>{pair.caution}</span></p>
      <div className="pair-note"><MapPin aria-hidden/>两店共用地图坐标，步行距离未测。</div>
    </>}
    {markets.length>0&&<div className="pair-markets">
      <span>全部</span>{markets.map(({cc,label,count})=><span key={cc}>{label} {count} 组</span>)}
    </div>}
  </section>;
}
