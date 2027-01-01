import {useMemo,useState,useEffect,useRef,useId} from 'react';
import {ArrowLeft,ChevronDown,ChevronLeft,ChevronRight,MapPin,Play,Search,SlidersHorizontal,X} from 'lucide-react';
import {type Data,type Edition,type EditKind,type Route,type Stop,countryName,fmt,locationName,names,normalize} from './data';
import {actionLabel,latestNotes,hostNotes,zeroNotes,mexicoNotes,neighborhood,reviewCases,type ReviewCase} from './review';
import {SiteMap} from './SiteMap';
import {EvidenceLinks} from './EvidenceLinks';
import {shopLabel} from './nearby';
import {IslandLink} from './Boracay';
import {SataraLink} from './Satara';
import {doorIds,doors,mexicoSheets} from './door-maps';
import {misplaced} from './CityConflict';
import {DoorLink,DoorMap} from './DoorMap';
import {single} from './additions';
import {RouteSymbol,routeOrder} from './RoutePicker';
import './review.css';

const metric=(m:number)=>m>=1000?fmt(m/1000,m<10000?2:1)+' 公里':m===0?'0 米':fmt(m,m<100?1:0)+' 米';
const coords=(p:Stop)=>p.lat.toFixed(5)+'°, '+p.lon.toFixed(5)+'°';
const title=(p:Stop)=>p.address||p.name||p.id;
function optionName(p:Stop,action:EditKind){
  const title=shopLabel(p);
  const city=p.city||countryName(p.cc);
  const place=normalize(title).startsWith(normalize(city))?title:title+' · '+city;
  return [names[p.brand],place,actionLabel[action]].join(' · ');
}

function LocalMap({active,item,near}:{active:Stop[];item:ReviewCase;near?:{point:Stop;km:number}}){
  const {A,B,pins,bar,km,bearing}=useMemo(()=>neighborhood(active,item,near?.point),[active,item,near]);
  const {before,after,point,paired}=item, x=B.x-A.x,y=B.y-A.y;
  const len=Math.hypot(x,y);
  const angle=Math.atan2(y,x)*180/Math.PI;
  const tag=(at:typeof A,t:string,direction:number)=>{
    const sign=direction*(x<0?-1:1);
    return <text x={at.x+sign*15} y={at.y+4.5} textAnchor={sign>0?'start':'end'} className="rv-tag">{t}</text>;
  };
  return <figure className="rv-map">
    <svg viewBox="0 0 330 246" role="img" aria-label={near?'距复核版最近同品牌站 '+metric(near.km*1000)+(bearing==null?'':'，从旧站向正北顺时针 '+fmt(bearing,1)+' 度'):bearing!=null?'从旧坐标向正北顺时针 '+fmt(bearing)+' 度，距离 '+metric(item.meters):'附近的两品牌分布，北方在上'}>
      <defs>
        <pattern id="rv-grid" width="24" height="24" x="9" y="3" patternUnits="userSpaceOnUse">
          <path d="M.5 24V.5H24" stroke="#fff2da" opacity=".14" fill="none"/>
        </pattern>
      </defs>
      <rect width="100%" height="100%" fill="#191d20"/>
      <rect width="100%" height="100%" fill="url(#rv-grid)"/>
      {[32,64,96,128,160].map((r,i)=><circle key={r} cx={A.x} cy={A.y} r={r} stroke="#fff2da" opacity={i%2?.2:.3} strokeDasharray={i%2?'2 4':undefined} fill="none"/>)}
      <g opacity=".75">{pins.map(p=>p.brand==='kfc'?
        <rect key={p.id} x={p.x-3} y={p.y-3} width="6" height="6" fill="#ff3753" stroke="#1e1e1e"/>:
        <circle key={p.id} cx={p.x} cy={p.y} r="3.5" fill="#ffbc0d" stroke="#1e1e1e"/>)}</g>
      {len>0&&<g transform={'translate('+A.x+' '+A.y+') rotate('+angle+')'}>
        <path d={'M0 0H'+len} stroke="#251b14" strokeWidth="5"/>
        <path d={'M0 0H'+len} stroke="#fff7de" strokeWidth="2" strokeDasharray={paired?'4 4':undefined} className="rv-trace"/>
        {len>38&&<path d="M-5 -5L1 0L-5 5" transform={'translate('+len*.61+' 0)'} fill="none" stroke="#fff" strokeWidth="2.5"/>}
      </g>}
      {near&&<>
        <circle cx={A.x} cy={A.y} r="8" fill="#242422" stroke="#fff" strokeWidth="1.75"/>
        <circle cx={A.x} cy={A.y} r="3.5" fill="#fff"/>
        {tag(A,'原有',-1)}
      </>}
      {before&&(!after||len>0)&&<>
        <circle cx={A.x} cy={A.y} r="9" fill="#201f1f" stroke="#fff" strokeWidth="2"/>
        <path transform={'translate('+A.x+' '+A.y+')'} d="M-3-3L3 3M-3 3L3-3" stroke="#fff" strokeWidth="1.5"/>
        {tag(A,'原点',-1)}
      </>}
      {after&&<>
        <circle cx={B.x} cy={B.y} r="15" fill={point.brand==='kfc'?'#e4002b':'#ffbc0d'} opacity=".26"/>
        {point.brand==='kfc'?<rect x={B.x-8} y={B.y-8} width="16" height="16" rx="1.5" stroke="white" strokeWidth="2" fill="#e4002b"/>:
        <circle cx={B.x} cy={B.y} r="9" stroke="white" strokeWidth="2" fill="#ffbc0d"/>}
        {tag(B,paired?'保留':before?(len?'校正':'原位'):'新增',1)}
      </>}
      <g fill="#fffdf4" fontSize="11" className="rv-readout">
        <text x="16" y="23">N</text><path d="M19.5 28l-6 19 6-5 6 5z"/>
        <path d={'M16 220v5h'+bar+'v-5'} fill="none" stroke="currentColor" strokeWidth="1.6"/>
        <text x={22+bar} y="228">{metric(km*1000)}</text>
        {bearing!=null&&<text x="314" textAnchor="end" y="23">{fmt(bearing,1)}°</text>}
      </g>
    </svg>
    <figcaption><span><i/>麦当劳</span><span><i/>肯德基</span><small>{near?'白点为复核版最近同品牌站':'周边点位 · 密集处合并'}</small></figcaption>
  </figure>;
}

type Props={
  onMexico?:(caseId:string)=>void;
  field:boolean;satara:()=>void;island:()=>void;returnText?:string;swap:()=>void;data:Data;chosen:string;select:(id:string)=>void;back:()=>void;
  apply:(b:Route,v:Edition,i:number)=>void;
};
const kinds=Object.keys(actionLabel) as EditKind[];
const features=Array.from(mexicoSheets,([id,s])=>({
  id,branch:s.branch,distance:fmt(s.distance)+' 米',
  verdict:s.branch==='1397'?'两家':'暂计一家',
  detail:s.branch==='1397'?'65 街与 67 街':'A15 与 A16'
})).filter(s=>s.branch==='1397'||s.branch==='1439');

export function Review({field,island,satara,onMexico,returnText,swap,data,chosen,select,back,apply}:Props){
  const searchBox=useRef<HTMLInputElement>(null);
  const reviewTitle=field?'查漏':'复核';
  const {list,active,register}=useMemo(()=>reviewCases(data,field),[data,field]);
  const [route,choose]=useState<Route>('both');
  const [filter,show]=useState<EditKind|'all'>('all');
  const [area,setArea]=useState('');
  const [query,search]=useState('');
  const batch=useMemo(()=>list.filter(latestNotes),[list]);
  const hostBatch=useMemo(()=>list.filter(hostNotes),[list]);
  const zeroBatch=useMemo(()=>list.filter(zeroNotes),[list]);
  const oldBatch=useMemo(()=>list.filter(mexicoNotes),[list]);
  type Period='all'|'new'|'host'|'zero'|'mx';
  const [recent,limit]=useState<Period>(()=>{
    if(!field||!chosen)return 'all';
    if(hostBatch.some(r=>r.entry.id===chosen))return 'host';
    if(oldBatch.some(r=>r.entry.id===chosen))return 'mx';
    return batch.some(r=>r.entry.id===chosen)?'new':'all';
  });
  const [expanded,expand]=useState(false),facetId=useId();
  const filters=Number(route!=='both')+Number(filter!=='all')+Number(!!area);
  const singleArea=field&&recent==='mx';
  const pool=singleArea?oldBatch:field&&recent==='new'?batch:field&&recent==='host'?hostBatch:field&&recent==='zero'?zeroBatch:list;
  const areas=useMemo(()=>[...new Set(pool.map(q=>q.point.cc))].sort((a,b)=>countryName(a).localeCompare(countryName(b),'zh-Hans')),[pool]);
  const terms=normalize(query.trim()).split(/\s+/);
  const matches=pool.filter(q=>(route==='both'||q.point.brand===route)&&(!area||q.point.cc===area)
    &&terms.every(t=>q.search.includes(t)));
  const [streetOnly,setStreet]=useState(()=>field&&doors.has(chosen));
  const series=field&&streetOnly;
  const results=series?list.filter(q=>doors.has(q.entry.id)):filter==='all'?matches:matches.filter(q=>q.entry.action===filter);
  const idx=Math.max(0,results.findIndex(q=>q.entry.id===chosen)),item=results[idx];
  const selected=item?.entry.id||'';

  const comparison=useMemo(()=>{
    if(!field||item?.entry.action!=='add')return;
    const {near,nearest,extra}=single(register,item.point);
    return {point:register[nearest],km:near,extra,nearest};
  },[field,item,register]);
  const feature=field?features.find(s=>s.id===selected):undefined;
  // A jump from the short can land outside the current search. Keep compatible facets.
  const previous=useRef(chosen);
  useEffect(()=>{
    const jumped=previous.current!==chosen;
    previous.current=chosen;
    if(selected===chosen)return;
    const target=field&&jumped&&list.find(r=>r.entry.id===chosen);
    if(!target){select(selected);return}
    if(series)setStreet(false);
    if(!pool.includes(target))limit(mexicoNotes(target)?'mx':'all');
    if(route!=='both'&&route!==target.point.brand)choose('both');
    if(area&&area!==target.point.cc)setArea('');
    if(filter!=='all'&&filter!==target.entry.action)show('all');
    if(!terms.every(t=>target.search.includes(t)))search('');
  },[field,chosen,selected,select,list,pool,series,route,area,filter,query]);
  const pick=(delta:number)=>select(results[(idx+delta+results.length)%results.length].entry.id);
  const menu=(['all',...kinds.filter(k=>pool.some(q=>q.entry.action===k))] as const).map(k=>{
    const n=k==='all'?matches.length:matches.filter(q=>q.entry.action===k).length;
    return <button key={k} aria-pressed={filter===k} onClick={()=>show(k)}>{k==='all'?'全部':actionLabel[k]} <b>{n}</b></button>;
  });
  const reset=()=>{searchBox.current?.focus();show('all');setArea('');choose('both');search('');select(pool[0].entry.id)};
  function period(latest:Period){
    if(latest===recent)return;
    choose('both');show('all');setArea('');search('');
    limit(latest);expand(false);
  }
  const head=useRef<HTMLButtonElement>(null);
  function scope(enabled:boolean){
    show('all');setArea('');choose('both');search('');
    if(enabled&&!doors.has(selected))select(doorIds[0]);
    limit('all');expand(false);
    setStreet(enabled);
    requestAnimationFrame(()=>head.current?.focus());
  }
  const survey=field&&item?mexicoSheets.get(item.entry.id):undefined;
  const link=survey?.match,wrong=survey?.case===misplaced;
  const multi=!!item?.paired&&item.after&&list.filter(r=>r.paired&&r.after?.point.id===item.after?.point.id).length>1;
  const local=item&&<LocalMap key={item.entry.id} item={item} active={active} near={comparison}/>;
  const effect=comparison&&<div className="rv-effect">
    <span>距复核版最近同品牌站<b>{comparison.km<1?<>{fmt(comparison.km*1000)} <small>米</small></>:<>{fmt(comparison.km,2)} <small>公里</small></>}</b></span>
    <span>单独补入多走<b>{comparison.extra<1?(comparison.extra<.0001?'不足 0.1 米':'+'+metric(comparison.extra*1000)):<>+{fmt(comparison.extra,2)} <small>公里</small></>}</b></span>
  </div>;
  const topics=field&&!series&&<div className="rv-features"><SataraLink open={satara} chart/><IslandLink open={island}/><DoorLink active={head} open={()=>scope(true)}/></div>;
  return <div className={'rv-page'+(series?' rv-series':'')}>
    {series?<div className="rv-switch"><strong>门牌核查 · {idx+1} / {results.length}</strong>
      <button ref={head} onClick={()=>scope(false)}><Search aria-hidden="true"/>全部手记</button>
    </div>:<>
    <div className="rv-switch">
      {field?<div className="rv-period" role="group" aria-label="补漏版变动范围">
        <button aria-pressed={recent==='all'} onClick={()=>period('all')}>累计 <b>{fmt(list.length)}</b></button>
        <button aria-pressed={recent==='new'} onClick={()=>period('new')} aria-label={'本次核查 '+fmt(batch.length)+' 条变动'} title="与 v1.9.1 相比">本次 <b>{fmt(batch.length)}</b></button>
        <button aria-pressed={recent==='host'} onClick={()=>period('host')} aria-label={'场地篇核查 '+fmt(hostBatch.length)+' 条变动'} title="场地篇 · v1.9.1">场地 <b>{fmt(hostBatch.length)}</b></button>
        <button aria-pressed={recent==='zero'} onClick={()=>period('zero')} aria-label={'零米篇核查 '+fmt(zeroBatch.length)+' 条变动'} title="零米篇 · v1.9.0">零米 <b>{fmt(zeroBatch.length)}</b></button>
        <button aria-pressed={singleArea} onClick={()=>period('mx')} aria-label={'墨西哥篇核查 '+fmt(oldBatch.length)+' 条变动'} title="墨西哥篇 · v1.8.1">墨西哥 <b>{fmt(oldBatch.length)}</b></button>
      </div>:<strong>复核版 · {fmt(list.length)} 条变动</strong>}
      <button onClick={swap}>{field?'复核版':'本轮查漏'}<ChevronRight/></button>
    </div>
    {singleArea&&onMexico?<div className="rv-mexico" role="group" aria-label="墨西哥街景与核查案例">
      <button className="island-link" onClick={()=>onMexico(selected||features[0].id)} aria-label="播放墨西哥微缩街景短片，24 秒">
        <span><img src="./screen/mx.webp" alt=""/></span>
        <b>墨西哥街景<small><Play aria-hidden="true" fill="currentColor"/>00:24</small></b>
      </button>
      {features.map(s=><button key={s.id} className="rv-example" aria-label={s.distance+' · '+s.verdict} aria-pressed={selected===s.id} onClick={()=>select(s.id)}>
        <b>{s.distance}<span> · </span><em>{s.verdict}</em></b>
        <small>{s.detail}</small>
      </button>)}
    </div>:!onMexico&&topics}
    <div className={'rv-filter'+(expanded?' is-open':'')}>
      <div className="searchbox"><Search/><input ref={searchBox} type="search" value={query} onChange={e=>search(e.target.value)}
          placeholder="店名、城市或编号" aria-label={'搜索'+reviewTitle+'手记'}/>
        {query&&<button aria-label="清空手记搜索" onClick={()=>{search('');searchBox.current?.focus()}}><X/></button>}
      </div>
      <button className="rv-filter-toggle" aria-controls={facetId+' '+facetId+'-actions'}
        aria-expanded={expanded} onClick={()=>expand(!expanded)}>
        <SlidersHorizontal aria-hidden="true"/>筛选{filters>0&&<b>{filters}</b>}
      </button>
      <div id={facetId} className="rv-facets">
      {singleArea?<span className="rv-fixed-area"><MapPin aria-hidden="true"/>墨西哥</span>:<div className="rv-control">
        <select value={area} aria-label={reviewTitle+'区域'} onChange={e=>setArea(e.target.value)}>
          <option value="">所有地区</option>{areas.map(k=><option key={k} value={k}>{countryName(k)}</option>)}
        </select>
        <ChevronDown aria-hidden="true"/>
      </div>}
      <div className="rv-control rv-brands">
        <RouteSymbol brand={route}/>
        <select value={route} aria-label={reviewTitle+'品牌'} onChange={e=>choose(e.target.value as Route)}>
          {routeOrder.map(k=><option key={k} value={k}>{k==='both'?'两个品牌':names[k]}</option>)}
        </select>
        <ChevronDown aria-hidden="true"/>
      </div>
      </div>
    </div>
    <div id={facetId+'-actions'} className={'rv-actions'+(expanded?' is-open':'')} role="group" aria-label="按变动筛选">{menu.length>2&&menu}</div>
    </>}
    {item?<>
    <div className="rv-nav">
      <button aria-label="上一条手记" disabled={results.length<=1} onClick={()=>pick(-1)}><ChevronLeft/></button>
      <div className="rv-control">
        <select value={selected} aria-label={'选择'+reviewTitle+'手记'} onChange={e=>select(e.target.value)}>
          {results.map((r,i)=><option key={r.entry.id} value={r.entry.id}>
            {series?r.point.city.replace(/市$/,'')+' · '+shopLabel(r.point):(i+1)+'/'+results.length+' · '+
              (field&&mexicoSheets.has(r.entry.id)?(r.paired?'归并':actionLabel[r.entry.action])+' · '+(r.point.city||'墨西哥')+' · '+shopLabel(r.point):
                optionName(r.paired?r.before!.point:r.point,r.entry.action))}
          </option>)}
        </select>
        <ChevronDown aria-hidden="true"/>
      </div>
      <button aria-label="下一条手记" disabled={results.length<=1} onClick={()=>pick(1)}><ChevronRight/></button>
    </div>
    <div className="rv-ticket">
      {survey?
        <DoorMap key={item.entry.id} point={item.point} survey={survey} retired={!item.after} addition={!!comparison}>{local}{feature&&effect}</DoorMap>:
        comparison?<SiteMap key={item.entry.id} point={item.point} near={comparison}>{local}</SiteMap>:local}
      <section className="rv-case" aria-live="polite">
        <div><b><RouteSymbol brand={item.point.brand}/>{names[item.point.brand]}</b>{locationName(item.point)}
          {survey?.branch&&<span className="rv-branch">{survey.branch} 店</span>}
        </div>
        <h3 dir="auto">{wrong?'La Gran Plaza':shopLabel(item.point)}</h3>
        {feature?<>
          <strong className="rv-verdict">{feature.branch==='1397'?'两条街，两个店号':'同街区、同经营者，暂计一家'}</strong>
          <p className="rv-basis">{feature.branch==='1397'
            ?'65 街的 1397 店和 67 街的 1129 店在订餐目录中分别列出，联合路线连续经过这两站。'
            :'只有一条记录写明 A15、A16 铺号。两条记录中只查到一个对应的店号 1439。'}</p>
          <EvidenceLinks entry={item.entry} withSheet branch={feature.branch}/>
        </>:comparison?effect:<strong>{item.paired?(multi?'三个编号，保留一站':'两条记录，保留一站'):
          {add:'新增一站',omit:'暂时移出路线',edit:'更新资料，坐标不变',move:'校正参考坐标'}[item.entry.action]}</strong>}
        {(item.paired||item.entry.action==='move')&&
          <div className="rv-distance">{item.paired?'原点与保留点':'新旧坐标'}相距 {metric(item.meters)}</div>}
        {link&&<table className="rv-offset">
          <caption>与两份定位资料的距离</caption>
          <thead><tr><th scope="col">对照来源</th><th scope="col">保留点</th><th scope="col">移出点</th></tr></thead>
          <tbody>
            <tr><th scope="row">品牌官网</th><td>{metric(link.keep_brand_m)}</td><td>{metric(link.drop_brand_m)}</td></tr>
            <tr><th scope="row">统计名录</th><td>{metric(link.keep_denue_m)}</td><td>{metric(link.drop_denue_m)}</td></tr>
          </tbody>
        </table>}
        {feature?<p>{feature.branch==='1397'
          ?'两份资料都把 1397 店列在 65 街 476 号。67 街的旧站门牌为 500 号，统计名录写 496 号，两点相距不到一米。'
          :'公开票据写作 L15A–L16A，街道和邮编 91940 与名录一致。仍需查明另一条记录是否有独立门店。'}</p>
          :<p>{item.entry.reason}</p>}
        {'precision' in item.entry&&item.entry.precision!=='poi'&&<div className="rv-location">
          <MapPin aria-hidden="true"/>{item.entry.precision==='building'?'建筑参考点':'街区或设施参考点'}
          {item.entry.radius_m?' · 半径约 '+fmt(+item.entry.radius_m)+' 米':''}
        </div>}
        {!feature&&<EvidenceLinks entry={item.entry} withSheet/>}
      </section>
    </div>
    {(['before','after'] as const).map(key=>{
      const place=item[key],past=key==='before';
      if(!place)return null;
      const {point,i}=place,ed=field?(past?'revised':'fieldcheck'):(past?'record':'revised');
      return <button key={key} className="rv-stop" onClick={()=>apply('both',ed,i)}>
        <span>看{ed==='record'?'扩展版':ed==='fieldcheck'?'补漏版':'复核版'}{item.paired?(past?'移出点':'保留点'):''} #{fmt(i+1)}<small>{coords(point)}</small></span>
        <span>{title(point)}<small>{point.id}</small></span><MapPin/>
      </button>
    })}</>:<div className="rv-empty" role="status">没有匹配的记录。<button className="rv-reset" onClick={reset}>重置筛选</button></div>}
    {comparison&&<button className="rv-stop" onClick={()=>apply('both','revised',comparison.nearest)}>
      <span>复核版最近旧站 #{fmt(comparison.nearest+1)}<small>{coords(comparison.point)}</small></span>
      <span>{locationName(comparison.point)}<small>{title(comparison.point)}</small></span><MapPin/>
    </button>}
    <p className="fine">{singleArea?'此处只列墨西哥篇的 37 条记录。':field&&recent==='new'?'本次新增 227 站，移动 12 站，修订 8 站，移出 19 条记录。':
        field&&recent==='host'?'场地篇新增 262 站，另移出阿联酋 1 条身份不明的记录。':
        field&&recent==='zero'?'零米篇共十批，含墨西哥后续的 11 组同店归并。':''}站号取自各版本「两家一起」的预设路线。{comparison?'按复核版的原顺序单独补入此站，比较所有相邻站之间和两端的插入成本，取最小值。各点的增量不能相加。增量按球面短弧计算，不代表街道上的实际绕行距离。':'图中连线只比较参考坐标，不能据此判断门店搬迁或行程节省的距离。旧版仍可查看移出的记录。'}</p>
    {onMexico&&topics}
    <button className="rv-back" onClick={back}><ArrowLeft/>{returnText||'比较六个版本'}</button>
  </div>;
}
