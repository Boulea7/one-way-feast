import {useId, useLayoutEffect, useMemo, useRef, useState} from 'react';
import {Input} from '@base-ui/react/input';
import {Button} from '@base-ui/react/button';
import {rankStops,pageFor,pageSize} from './storeSearch';
import {Collapsible} from '@base-ui/react/collapsible';
import {ArrowLeft, ArrowRight, ArrowUpRight, ChevronDown, ChevronRight, FileText, Flag, MapPinned, Film, Ruler, Search, SearchX, TriangleAlert, X} from 'lucide-react';
import {addressHint} from './addresses';
import {type AddressRow, type Data, type Stop, doubts, fmt, cityLabel, locationName, names, normalize, sources, REPO} from './data';
import {VenueModel} from './VenueModel';
import {models} from './venue';
import {pairs,siteBrand} from './pair-gallery';
import {StationRibbon} from './StationRibbon';
import {SouthStation,railKey} from './SouthStation';
import {samePin,segment,segmentLabel} from './segment';
import './station-ribbon.css';
import {update} from './additions';
import {EvidenceLinks} from './EvidenceLinks';
import burger from './burger.svg';
import bucket from './bucket.svg';
import {branchRefs,branchWarnings} from './mauritius';

const generic=(s:Stop)=>!s.name||/^(?:kfc|mcdonald['’]?s|麦当劳|肯德基|mcd)$/i.test(s.name.trim());
const item=(s:Stop)=>s.branch?.name||s.address||(!generic(s)?s.name:s.ref?'来源编号 '+s.ref:
  Math.abs(s.lat).toFixed(4)+'°'+(s.lat<0?'S':'N')+' · '+Math.abs(s.lon).toFixed(4)+'°'+(s.lon<0?'W':'E'));
const nearbyName=(s:Stop)=>s.district||s.area||cityLabel(s)||branchRefs.get(s.id)?.label||s.region;
const pin=(s:Stop)=>s.lat.toFixed(4)+'°, '+s.lon.toFixed(4)+'°';
const stationHeading=(s:Stop,key:string)=>(s.branch?.name||'广州南站')+' · '+key;
const photo=(s:Stop)=>s.brand==='mcd'?burger:bucket;

// An unmarked stop is not a promise of public access. Keep operating status
// separate, including when both flags occur on the same record.
function visitAdvice(s:Stop){
  const tags=s.flags.split('|');
  const staff=s.city==='Employees Only'&&s.address==='Staff Restaurant';
  const access=tags.includes('restricted')?'准入受限':tags.includes('access_unknown')?'进入条件待查':staff?'可能是员工店':'';
  const hours=tags.includes('check')?'营业状态待核':tags.includes('hours_unclear')?'营业状态不明':'';
  const reason=staff?'原始城市栏写着 Employees Only，地址为 Staff Restaurant。请先确认是否接待访客。':
    tags.includes('restricted')?'资料标明有进入限制，请先向场地方确认所需资格。':
    tags.includes('access_unknown')?'现有资料无法确认普通访客能否进入。':'';
  return {reason,notice:[access,hours].filter(Boolean).join(' · ')};
}

export type SearchMemory={term:string;scroll:number;selected:number|null;origin:number};
type SearchProps={seq:Stop[];at:number;choose:(i:number)=>void;start:(i:number)=>void;memory:SearchMemory};

export function StoreSearch({seq,at,choose,start,memory}:SearchProps){
  const [term,setTerm]=useState(memory.term);
  const [query,setQuery]=useState(memory.term);
  const composing=useRef(false);
  const [origin]=useState(memory.selected==null?at:memory.origin);
  const input=useRef<HTMLInputElement>(null);
  const results=useRef<HTMLUListElement>(null);
  const selected=useRef<HTMLButtonElement>(null);
  const {matches,full}=useMemo(()=>rankStops(seq,origin,query),[seq,origin,query]);
  const mixed=full>0&&full<matches.length;
  const [page,setPage]=useState(()=>pageFor(matches,memory.selected));
  const [draft,setDraft]=useState<string|null>(null);
  const pages=Math.ceil(matches.length/pageSize);
  const offset=(page-1)*pageSize;
  const visible=matches.slice(offset,offset+pageSize);
  const focusAfter=useRef<{row:number;action:boolean}|null>(null);

  useLayoutEffect(()=>{
    if(results.current&&selected.current){
      results.current.scrollTop=memory.scroll;
      selected.current.focus({preventScroll:true});
    }else input.current?.focus({preventScroll:true});
  },[memory]);

  function edit(value:string){
    setTerm(value);
    if(composing.current)return;
    memory.term=value;
    memory.selected=null;
    memory.scroll=0;
    setPage(1);
    setDraft(null);
    if(results.current)results.current.scrollTop=0;
    setQuery(value);
  }
  function open(i:number){
    memory.origin=origin;
    memory.selected=i;
    memory.scroll=results.current?.scrollTop??0;
    choose(i);
  }
  function focusRow(row:number,action=false){
    if(row<0){input.current?.focus();return}
    const node=results.current?.children[row];
    node?.querySelector<HTMLButtonElement>(action?'.sf-start':'.sf-result')?.focus();
  }
  function turn(next:number,row?:number,action=false){
    if(next<1||next>pages)return;
    setDraft(null);
    if(row!==undefined){
      if(next===page){focusRow(row,action);return}
      focusAfter.current={row,action};
    }
    if(results.current)results.current.scrollTop=0;
    setPage(next);
  }
  useLayoutEffect(()=>{
    const target=focusAfter.current;
    if(target){
      focusAfter.current=null;
      focusRow(target.row,target.action);
    }
  },[page]);
  function jump(){
    const target=Number(normalize(draft??String(page)).trim());
    setDraft(null);
    if(Number.isInteger(target)&&target>0)turn(Math.min(target,pages),0);
  }

  return <div className="sf-finder">
    <div className="sf-field" role="search">
      <Search aria-hidden="true"/>
      <Input ref={input} type="search" autoComplete="off" enterKeyHint="search" spellCheck={false}
        aria-label="搜索城市或门店" placeholder="城市、地址、门店 ID 或 #站序"
        value={term} onValueChange={edit}
        onCompositionStart={()=>{composing.current=true}}
        onCompositionEnd={e=>{composing.current=false;edit(e.currentTarget.value)}}
        onKeyDown={e=>{
          if(composing.current||e.nativeEvent.isComposing||e.keyCode===229||!visible.length)return;
          if(e.key==='Enter'){e.preventDefault();open(visible[0])}
          if(e.key==='ArrowDown'){e.preventDefault();focusRow(0)}
          if(e.key==='PageDown'||e.key==='PageUp'){
            e.preventDefault();turn(page+(e.key==='PageDown'?1:-1));
          }
        }}/>
      {term&&<button aria-label="清空搜索" onClick={()=>{edit('');input.current?.focus()}}><X/></button>}
    </div>
    <div className="sf-summary">
      <span role="status">{!query.trim()?'当前站、起终点和沿途门店':'找到 '+fmt(matches.length)+' 项'}{pages>1&&' · 第 '+page+' / '+pages+' 页'}</span>
      <span>{mixed?fmt(full)+' 项完整匹配 · '+fmt(matches.length-full)+' 项部分匹配':'含 25 公里内的参考地名'}</span>
    </div>
    <ul className="sf-results" aria-label="当前路线的门店" ref={results}>
      {visible.map((i,row)=>{
        const s=seq[i],chosen=memory.selected===i;
        const key=s.divisions&&railKey.get(s.id);
        const byArea=!key&&s.area&&generic(s)&&!s.ref&&!s.address&&!s.branch;
        const heading=key?stationHeading(s,key):byArea?cityLabel(s):item(s);
        const region=byArea?s.country:s.area?cityLabel(s):locationName(s);
        const hint=key==='M2'?'地址含配送站，可能重复':key||byArea?pin(s):s.branch&&(s.address||pin(s));
        const {notice}=visitAdvice(s);
        const partial=mixed&&offset+row===Math.max(offset,full);
        return <li key={s.id} onKeyDown={e=>{
          if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
          const action=e.target instanceof HTMLElement&&e.target.classList.contains('sf-start');
          if(e.key==='PageDown'||e.key==='PageUp'){
            e.preventDefault();turn(page+(e.key==='PageDown'?1:-1),0,action);
          }else if(e.key==='ArrowUp'||e.key==='ArrowDown'){
            e.preventDefault();
            const next=row+(e.key==='ArrowUp'?-1:1);
            if(next<0&&page>1)turn(page-1,pageSize-1,action);
            else if(next===visible.length)turn(page+1,0,action);
            else focusRow(next,action);
          }
        }}>
          {partial&&<span className="sf-partial">部分匹配</span>}
          <button className="sf-result" data-brand={s.brand} onClick={()=>open(i)} ref={chosen?selected:undefined} aria-current={i===at?'step':undefined}>
            <img src={photo(s)} alt=""/>
            <span>
              <span className="sf-meta"><em>#{fmt(i+1)}</em> {names[s.brand]} · {region}</span>
              <strong dir="auto">{(branchWarnings.has(s.id)||doubts.has(s.id))&&'存疑 · '}{heading}</strong>
              {hint&&<small className="sf-address" dir="auto">{hint}</small>}
              {notice&&<span className="sf-check">
                <span className="sf-alert"><TriangleAlert aria-hidden/>{notice}</span>
                <span className="sf-details">先看详情<ChevronRight aria-hidden/></span>
              </span>}
            </span>
          </button>
          <button className="sf-start" onClick={()=>start(i)} aria-label={'从这出发，第 '+(i+1)+' 站，'+heading+(notice?'，'+notice+'，仅模拟改起点':'')}>
            {notice?<span>从这出发<small>模拟改起点</small></span>:<>从这出发<ArrowRight aria-hidden="true"/></>}
          </button>
        </li>;
      })}
    </ul>
    {pages>1&&<div className="sf-pages" role="group" aria-label="门店搜索分页">
      <Button aria-label="上一页" disabled={page===1} focusableWhenDisabled onClick={()=>turn(page-1)}><ArrowLeft/></Button>
      <label>第<Input aria-label="跳转页码" inputMode="numeric" enterKeyHint="go" value={draft??String(page)}
        onFocus={e=>e.currentTarget.select()} onValueChange={setDraft}
        onKeyDown={e=>{
          if(e.key==='Enter'&&!e.nativeEvent.isComposing&&e.keyCode!==229){e.preventDefault();jump()}
        }}/> / {pages} 页</label>
      <Button onClick={jump}>跳转</Button>
      <Button aria-label="下一页" disabled={page===pages} focusableWhenDisabled onClick={()=>turn(page+1)}><ArrowRight/></Button>
    </div>}
    {!matches.length&&<div className="sf-empty">
      <SearchX aria-hidden="true"/><strong>这条路线里没有匹配的门店</strong>
      <p>试试国家、当地文字的地址或门店编号。部分门店没有城市名。</p>
    </div>}
  </div>;
}

const cautions:Record<string,string>={
    'k-c8efa75dbfb72':'旧地址写着 Premium Plaza，坐标落在 El Tesoro 商场内。两处相距约 3.7 公里，请以现场核对为准。',
    'k-ac1d7fca82ca3':'与 k-5d3dc7e4f9805 同属 Santafé 商场，铺号相似，暂不能排除重复。',
    'k-5d3dc7e4f9805':'与 k-ac1d7fca82ca3 同属 Santafé 商场，铺号相似，暂不能排除重复。'
  };
const flags:Record<string,string>={hours_unclear:'品牌目录未注明当前是否营业',shared_pin:'共用地图坐标，未计楼内距离',fieldcheck:'本轮查漏',revised:'复核版',poi:'餐厅参考点',block:'街区参考点',railway:'铁路场站',access_unknown:'进入条件待查',event:'活动点待查',question:'标注存疑',expanded:'扩展版增补',building:'建筑参考点',added:'首批补站',single:'单一来源',near:'附近有同品牌门店',displaced:'来源间有位置偏差',coast:'海岸附近',inferred:'按坐标补全地区',check:'建议核实营业状态',restricted:'准入受限',corrected:'位置或资料已校正'};

// Only emphasize text already printed by the source. A unit number alone
// cannot establish a floor, and a directory number is not a shop number.
const floorText=/(?:地下|负)?(?:B?\d+|[一二三四五六七八九十首至]+)[层楼]/;
const shopText=/[A-Z0-9–-]+(?:、[A-Z0-9–-]+)*/;
const unitText=new RegExp('('+[
  floorText.source+'(?:'+shopText.source+'号?$)?',
  shopText.source+'(?:号?商铺|铺|单元)',
  /\d+F-\d+/.source
].join('|')+')','g');

function SharedSite({site,seq,at,twin,go}:{
  site:typeof pairs[number];seq:Stop[];at:number;twin:number;go:(i:number)=>void
}){
  return <section className="sf-site" aria-label={site.title+' · 两店地址对照'}>
    <div className="sf-site-title"><strong>同一坐标，两家店</strong><span>0 米 · 未计楼内距离</span></div>
    {site.stops.map(shop=>{
      const current=shop.id===seq[at].id;
      const brand=names[shop.brand];
      return <div className="sf-unit" key={shop.id} data-brand={shop.brand}>
        <b aria-hidden>{shop.brand==='mcd'?'M':'K'}</b>
        <div className="sf-unit-name">
          <strong>{brand}{shop.code&&' · '+shop.code}</strong>
          {current?<span aria-current="step">本站 · #{fmt(at+1)}</span>:
            seq[twin]?.id===shop.id?<button onClick={()=>go(twin)} aria-label={'看第 '+fmt(twin+1)+' 站的'+brand}>
              看第 {fmt(twin+1)} 站<ChevronRight aria-hidden/>
            </button>:<span>不在当前路线</span>}
        </div>
        <div className="sf-unit-address" dir="auto">{shop.address.split(unitText).map((part,i)=>i%2?<mark key={i}>{part}</mark>:part)}</div>
        <a href={shop.url} target="_blank" rel="noreferrer" aria-label={brand+'，查看'+shop.label}>{shop.label}<ArrowUpRight aria-hidden/></a>
      </div>;
    })}
    <p className="fine">{site.caution}</p>
  </section>;
}

type InfoProps={
  showVenue:boolean;
  corner?:()=>void;
  pair?:{title:string;open:()=>void};
  measure?:()=>void;
  address?:AddressRow;showAddress:()=>void;
  seq:Stop[];acc:Float64Array;at:number;links:Data['links'];
  extra:Data['editions']['extra'];changes:Data['editions']['changes'];
  setStart:()=>void;go:(i:number)=>void;review:()=>void;showCase:()=>void;
};

export function StoreInfo({corner,showVenue,measure,pair,address,showAddress,seq,acc,at,setStart,go,links,extra,review,changes,showCase}:InfoProps) {
  const s=seq[at];
  const link=links[s.brand+'/'+s.cc],marker=branchRefs.get(s.id),warning=branchWarnings.get(s.id);
  const clue=doubts.get(s.id);
  const field=s.flags.startsWith('fieldcheck|');
  const twin=useMemo(()=>seq.findIndex(p=>p.id!==s.id&&samePin(p,s)),[seq,s]);
  const site=showVenue?pairs.find(p=>p.stops.some(shop=>shop.id===s.id)):undefined;
  const {notice,reason}=visitAdvice(s);
  const venue=showVenue?models.get(s.id):undefined;
  const colour=venue?siteBrand(venue.ids,s.brand):s.brand;
  const place=locationName(s);
  const name=s.branch?.name||(generic(s)?'':s.name.trim().replace(/^(?:麦当劳|肯德基|McDonald['’]s|KFC)\s*·\s*/i,''));
  const branch=name&&name.length<=48&&name!==place?name:'';
  const stationKey=s.divisions&&railKey.get(s.id);
  const heading=stationKey?stationHeading(s,stationKey):branch||place;
  const addressText=stationKey?s.address||pin(s):branch?s.address||(s.branch?pin(s):''):item(s);
  const repeatedAddress=site?.stops.some(shop=>shop.id===s.id&&shop.address===addressText);
  const subtitle=stationKey||branch?place:!generic(s)&&s.name!==addressText?s.name:'';
  const correction=field||s.flags.startsWith('revised|')?changes.find(q=>q.id===s.id):undefined;
  const flagLabel=(k:string)=>k==='inferred'&&correction&&s.cc==='HK'&&s.brand==='kfc'
    ?'按同批坐标偏移估算位置':flags[k]||k;
  const added=!correction?extra.find(q=>q.id===s.id):undefined;
  const fresh=correction?undefined:added||update.extra.find(q=>q.id===s.id);
  const sourceNames=s.source.split('|').map(k=>sources[k]||k).join(' · ');
  const warnings=s.flags.split('|').filter(k=>['event','displaced'].includes(k)||(k==='shared_pin'&&twin<0&&!site)).map(k=>k==='shared_pin'&&colour==='both'?'两个品牌共用一个地图坐标，当前路线仅列一个品牌':flags[k]);
  const adviceId=useId();
  const title=useRef<HTMLHeadingElement>(null);
  useLayoutEffect(()=>{
    const scroll=title.current?.closest('.inside');
    if(scroll)scroll.scrollTop=0;
    title.current?.focus({preventScroll:true});
  },[s.id]);

  return <article className="sf-stop" key={s.id} data-brand={s.brand}>
    <div className="sf-place">
      <img src={photo(s)} alt=""/>
      <div>
        <div className="sf-meta"><em>{at===0?'起点 ':at===seq.length-1?'终点 ':''}#{fmt(at+1)}</em> {names[s.brand]} · 累计 {segmentLabel(acc[at])}</div>
        <h3 ref={title} tabIndex={-1} dir="auto" aria-describedby={notice?adviceId:undefined} aria-label={['第 '+(at+1)+' 站',names[s.brand],heading,subtitle,
          addressText!==heading&&addressText].filter(Boolean).join('，')}>{heading}</h3>
        {addressText&&addressText!==heading&&!repeatedAddress&&<strong dir="auto">{addressText}</strong>}
        {subtitle&&subtitle!==addressText&&<span dir="auto">{subtitle}</span>}
        {(s.area||s.branch)&&<small className="sf-label-source"><MapPinned aria-hidden="true"/>
          {[s.branch&&'地图分店名',s.area&&'按坐标判断地区'].filter(Boolean).join(' · ')}
        </small>}
      </div>
    </div>
    <div className="sf-verdict" data-caution={notice?'yes':undefined}>
      {notice?<strong className="sf-alert" id={adviceId}><TriangleAlert aria-hidden/>{notice}</strong>:
        <strong>营业和准入未实时核验</strong>}
      {notice&&correction?<p>{correction.reason}</p>:reason&&<p>{reason}</p>}
      {notice&&!reason&&<p>能否进入还需向场地方确认。</p>}
      <div className="sf-origin">
        <b>收录依据</b>
        {correction?<button onClick={showCase}>{correction.basis}<ChevronRight aria-hidden/></button>:
          fresh?<a href={fresh.url} target="_blank" rel="noreferrer">{fresh.basis}<ArrowUpRight aria-hidden/></a>:
          <span>{sourceNames||'历史门店记录'}</span>}
      </div>
    </div>
    <Collapsible.Root className="sf-record">
      <Collapsible.Trigger><FileText aria-hidden="true"/>坐标与数据来源<ChevronDown aria-hidden="true"/></Collapsible.Trigger>
      <Collapsible.Panel>
        <dl>
          <dt>纬度，经度</dt><dd>{s.lat.toFixed(6)}, {s.lon.toFixed(6)}</dd>
          {s.divisions&&<>
            <dt>地区推定</dt><dd>{s.divisions.join(' · ')}<br/><a href={REPO+'/tree/v1.9.2/sources/field/dec_labels'} target="_blank" rel="noreferrer">查看行政区边界依据</a></dd>
            <dt>原始城市</dt><dd>{s.city||'未填写'}</dd>
          </>}
          {s.branch&&<><dt>地图分店名</dt><dd><a href={'https://www.openstreetmap.org/node/'+s.branch.node+'/history/'+s.branch.version} target="_blank" rel="noreferrer">{s.branch.name}</a>（OpenStreetMap）。原记录为{s.name}。</dd></>}
          {!s.area&&!marker&&s.nearby&&<><dt>参考地名</dt><dd>距 {s.nearby[0]} 的地图标记约 {fmt(s.nearby[2],1)} 公里</dd></>}
          <dt>门店 ID</dt><dd>{s.id}</dd>
          {s.ref&&<><dt>{s.ref.startsWith('mu-mcd-')?'项目索引':'来源编号'}</dt><dd>{s.ref}</dd></>}
          <dt>数据来源</dt><dd>{sourceNames}</dd>
          {s.flags&&<><dt>核对提示</dt><dd>{s.flags.split('|').map(flagLabel).join(' · ')}</dd></>}
        </dl>
      </Collapsible.Panel>
    </Collapsible.Root>
    {site&&<SharedSite site={site} seq={seq} at={at} twin={twin} go={go}/>}
    <div className="sf-actions">
      <button className="action" onClick={setStart} disabled={at===0}><Flag aria-hidden="true"/>{at===0?'当前起点':'从这家出发'}</button>
      <a className="soft" href={'https://www.openstreetmap.org/?mlat='+s.lat+'&mlon='+s.lon+'#map=18/'+s.lat+'/'+s.lon} target="_blank" rel="noreferrer"><MapPinned aria-hidden="true"/>周边地图<ArrowUpRight aria-hidden="true"/></a>
    </div>
    <p className="fine sf-hint">{at!==0?'可在本地模拟更改起点，所有站点会重新排序。':'这是模拟路线。'}出发前请核实营业和准入要求。</p>

    <StationRibbon seq={seq} at={at} go={go}/>
    {corner&&<button className="sf-measure" onClick={corner}><MapPinned aria-hidden/>在街区对照中查看<ChevronRight aria-hidden/></button>}
    {stationKey&&<SouthStation seq={seq} at={at} go={go}/>}
    {venue&&<section className="sf-venue" aria-label="本站场地轮廓">
      <VenueModel model={venue} brand={colour} compact/>
    </section>}
    {!site&&twin>=0&&<div className="sf-warning">
      <strong><MapPinned aria-hidden="true"/>同一坐标，两家店</strong>
      <p>{seq[twin].brand===s.brand?'两条同品牌记录共用坐标。':'这里有两个品牌。'}按两站计，未计楼内距离。</p>
      <button onClick={()=>go(twin)}>看第 {fmt(twin+1)} 站的{names[seq[twin].brand]}<ChevronRight aria-hidden="true"/></button>
    </div>}
    {pair&&<button className="sf-measure" onClick={pair.open}>
      <Film aria-hidden/><span>零米，要走多久？<span>{pair.title} · 查看两店依据</span></span>
      <ChevronRight aria-hidden/>
    </button>}
    {clue&&<div className="sf-warning">
      <strong><TriangleAlert aria-hidden="true"/>记录存疑 · {clue.tag}</strong><p>{clue.info}</p>
      <button onClick={review}>跳过这站，看看里程差多少<ChevronRight aria-hidden="true"/></button>
    </div>}
    {address&&<div className="sf-warning">
      <strong><MapPinned aria-hidden="true"/>同址核查 · {address[2].length} 条记录</strong>
      <p>{addressHint(address)}</p>
      <button onClick={showAddress}>对照门牌与坐标<ChevronRight aria-hidden="true"/></button>
    </div>}
    {warning&&<div className="sf-warning">
      <strong><TriangleAlert aria-hidden="true"/>记录存疑 · {s.brand==='kfc'?'分店对应关系':'营业状态'}</strong>
      <p>{warning}</p>
      <a href={REPO+'/tree/main/sources/field/dec_mu'} target="_blank" rel="noreferrer">查看毛里求斯核查记录<ArrowUpRight aria-hidden="true"/></a>
    </div>}
    {!field&&cautions[s.id]&&<p className="sf-warning">{cautions[s.id]}</p>}
    {warnings.length>0&&<p className="sf-warning">{warnings.join(' · ')}</p>}
    {added?.precision==='building'&&<p className="sf-warning">只定位到建筑范围。标记取楼宇中心，距最远的外轮廓点约 {fmt(+added.radius_m)} 米，柜台和入口位置待核。</p>}
    {correction&&correction.precision!=='poi'&&<p className="sf-warning">
      {correction.precision==='block'?'仅定位到街区或设施范围':'仅定位到建筑范围'}{correction.radius_m?'，参考半径约 '+fmt(+correction.radius_m)+' 米':''}，入口位置待查。
    </p>}
    {measure&&<button className="sf-measure" onClick={measure}>
      <Ruler aria-hidden="true"/>
      <span>萨塔拉两站<span>查看测距图和 3D 短片</span></span>
      <ChevronRight aria-hidden="true"/>
    </button>}
    <div className="sf-neighbors" role="group" aria-label="相邻门店">
      {[at-1,at+1].map(i=>{
        const n=seq[i],forward=i>at;
        if(!n)return null;
        const leg=segment(s,n);
        return <button key={i} onClick={()=>go(i)}>
          <span>{!forward&&<ArrowLeft aria-hidden="true"/>}{forward?'下一站':'上一站'} · {leg.shared?leg.text:leg.label}{forward&&<ArrowRight aria-hidden="true"/>}</span>
          <strong dir="auto">{item(n)}</strong>
          <small dir="auto">{names[n.brand]} · {nearbyName(n)||'#'+fmt(i+1)}</small>
        </button>;
      })}
    </div>
    {correction&&<div className="sf-note">
      <b>{field?'补漏版':'复核版'} · {{add:'新增点位',move:'校正位置',edit:'修订信息'}[correction.action]}</b>
      {!notice&&<p>{correction.reason}</p>}
      <button onClick={showCase}>{field?'查看查漏手记':'查看复核手记'}<ChevronRight aria-hidden="true"/></button>
      <EvidenceLinks entry={correction}/>
    </div>}
    {fresh&&<p className="fine">{fresh.evidence.replace(/。$/,'')}。<a href={fresh.url} target="_blank" rel="noreferrer">{fresh.basis} ↗</a></p>}
    {marker&&<p className="fine sf-local">品牌目录中的 {marker.label} 餐厅{marker.metres<.5?'与本站共用坐标':'标记距本站约 '+fmt(marker.metres)+' 米'}。保留本站原始坐标。</p>}
    {link&&<p className="fine sf-local"><a target="_blank" rel="noreferrer" href={link[1]}>{link[0]==='brand'?'查看当地品牌资料':'查询当地门店'} ↗</a>　{link[2]}</p>}
  </article>;
}
