import {memo,useEffect,useLayoutEffect,useMemo,useRef,useState} from 'react';
import {ArrowUpRight,ChevronRight,Layers2,MapPin,Mountain,Music2,Square,Play,Maximize2,Minimize2} from 'lucide-react';
import {REPO} from './data';
import {useAngle} from './Questions';
import {relief} from './relief';
import {
  type Detail,type Pack,type Rule,type XY,Chimes,modes,available,whichPin,between,
  detailView,loadRoads,stations,passage
} from './roadSurvey';
import './roads.css';

const rules:Record<Rule,string>={
  sphere:'球面连线',baseline:'允许重走',strict:'路段不重',detour:'路口不重',near:'开进停车场'
};
const labels:Record<Rule,string>={
  sphere:'球面连线',baseline:'允许重走路段',strict:'不重复路段',detour:'连路口也不重复',near:'开进停车场'
};
const paint:Record<Rule,string>={
  sphere:'#fffdf8',baseline:'#ff817e',strict:'#ffd14a',detour:'#fffdf7',near:'#ff95a0'
};
const point=([x,y]:XY)=>x.toFixed(2)+','+y.toFixed(2);
const path=(p:XY[])=>'M'+p.map(point).join('L');
const offset=(mm:number)=>(mm/1000).toFixed(1)+' 米';
const delta=(mm:number)=>(mm/1000).toFixed(3)+' 米';
const precise=(mm:number)=>(mm/1e6).toFixed(6);
const initials=['01','02','03','04','05'];
const codes:Record<Rule,string>={sphere:'GREAT CIRCLES',baseline:'ROUNDABOUT',strict:'JUNCTIONS',detour:'DIVERSION',near:'LAST METRES'};

type Stage={sheet:Pack;rule:Rule;spot:Detail;};
type MapProps=Stage&{hit:string;progress:number|null;select:(n:string)=>void};

function Regional({sheet,rule,spot,hit,progress,select}:MapProps){
  const frame=useRef<HTMLDivElement>(null),surface=useRef<HTMLCanvasElement>(null);
  const [size,adjust]=useState({w:680,h:380});
  const [gl,draw]=useState<ReturnType<typeof relief>>(null);
  const [tilted,tilt]=useState(true);
  useLayoutEffect(()=>{
    const node=frame.current!,canvas=surface.current!;
    const read=()=>adjust({w:Math.max(1,node.clientWidth),h:Math.max(1,node.clientHeight)});
    const ro=new ResizeObserver(read);
    ro.observe(node);read();
    const gpu=relief(canvas,sheet.photo,sheet.grid,true);
    const lost=(e:Event)=>{e.preventDefault();draw(null)};
    canvas.addEventListener('webglcontextlost',lost);
    draw(gpu);
    return ()=>{ro.disconnect();canvas.removeEventListener('webglcontextlost',lost);gpu?.dispose()};
  },[sheet]);
  const angle=useAngle(gl&&tilted?39:0);
  const {w,h}=size;
  const map=useMemo(()=>stations(sheet,rule,w,h,gl?angle:0),[sheet,rule,w,h,angle,gl]);
  const {view,paths,markers,xy}=map;
  const lines=useMemo(()=>paths.map(path),[paths]);
  const trip=sheet.cases[rule];
  useLayoutEffect(()=>{
    if(!gl)return;
    const canvas=surface.current!,dpr=Math.min(2.5,devicePixelRatio||1);
    const width=Math.round(w*dpr),height=Math.round(h*dpr);
    if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height}
    gl.draw(view);
  },[map,gl,w,h]);
  const [x0,y0]=xy([0,0]);
  const mask=progress==null?7:progress;
  const leg=Math.min(6,Math.floor(mask));
  const [xx,yy]=between(paths[leg],mask-leg);
  const colour=paint[rule];
  const pin=available[rule].length?xy(detailView(sheet,rule,spot).loc):null;
  return <div className="ice-range" ref={frame}>
    {!gl&&<img alt="" src={sheet.photo.src} style={{left:x0,top:y0,width:w/view.span}}/>}
    <canvas aria-hidden ref={surface} style={{opacity:gl?1:0}}/>
    <div className="ice-haze"/>
    <svg aria-label={labels[rule]+'，沿途顺序 '+[...trip.order].join('、')} role="img" className="ice-ink"
      viewBox={'0 0 '+w+' '+h} fill="none" strokeLinejoin="round" strokeLinecap="round">
      {lines.map((d,i)=><g key={i}>
        <path d={d} stroke="#100f0e" strokeOpacity=".82" strokeWidth="5.6"/>
        <path d={d} stroke="#e0dedc" strokeOpacity=".67" strokeWidth="1.25"/>
        <path d={d} stroke={colour} strokeWidth={w<500?2.25:2.85} pathLength="1"
          strokeDasharray={Math.max(0,Math.min(1,mask-i))+' 1.1'}/>
      </g>)}
      {pin&&<g transform={'translate('+point(pin)+')'}>
        <circle r="10" stroke="#fff2c4" strokeWidth="1.35" strokeDasharray="3 3"/>
        <circle r="2.6" fill="#fff7e2"/>
      </g>}
      {markers.map(({name,x,y,lx,ly})=><g key={name}>
        <line x1={x} y1={y} x2={lx} y2={ly} stroke="#1f1d1b" strokeWidth="2.4"/>
        <line x1={x} y1={y} x2={lx} y2={ly} stroke={hit===name?'#fff6d9':'#ffffff'} strokeWidth="1"/>
        <circle cx={x} cy={y} r={hit===name?5:3} fill={hit===name?'#fff':colour} stroke="#211f1d" strokeWidth="1.3"/>
      </g>)}
      {progress!==null&&<g transform={'translate('+xx+','+yy+')'}>
        <circle r="11" fill={colour} fillOpacity=".34"/>
        <circle r="5" fill="#fff" stroke="#3b3834" strokeWidth="1.5"/>
      </g>}
    </svg>
    {markers.map(({name,lx,ly})=><button key={name} className="ice-pin" style={{left:lx,top:ly}}
      aria-pressed={hit===name} onClick={()=>select(name)} title={sheet.stops[name].name}
      aria-label={name+' 站，'+sheet.stops[name].name}>
      {name}
    </button>)}
    <div className="ice-foil"><span>64° N</span><i/> ÍSLAND</div>
    {gl&&<button className="ice-tilt" aria-label={tilted?'切到俯视图':'切到立体地形'} onClick={()=>tilt(!tilted)}>
      {tilted?<Layers2/>:<Mountain/>}{tilted?'俯视':'立体'}</button>}
    <div className="ice-meter">
      <span>{rule==='near'?'允许重走时':rule==='sphere'?'球面最短':'街道最短'}</span>
      <strong>{precise(trip.mm).slice(0,-3)}<em>{precise(trip.mm).slice(-3)}</em> <small>km</small></strong>
    </div>
    <div className="ice-terminal">
      <span>{trip.order[0]} <i/> {trip.order.at(-1)}</span>
      <small>{rule==='near'?'重走 '+offset(trip.overlap):rule==='sphere'?'8 家肯德基':trip.edges.toLocaleString('en-US')+(trip.overlap?' 段次':' 段路')}</small>
    </div>
  </div>
}

const Magnifier=memo(function Magnifier({sheet,rule,spot}:Stage){
  const {focus,cases,stops}=sheet;
  const svg=(title:string,inner:React.ReactNode)=><svg className="road-loupe" viewBox="0 0 310 200" fill="none"
    strokeLinecap="round" strokeLinejoin="round" role="img" aria-label={title}>
    <defs><pattern id="sounding" width="14" height="14" patternUnits="userSpaceOnUse">
      <circle cx="7" cy="7" r=".85" fill="#e7e6e4" fillOpacity=".21"/>
    </pattern></defs>
    <rect width="310" height="200" fill="url(#sounding)"/>{inner}
  </svg>;
  if(rule==='detour'){
    const point=([x,y]:XY):XY=>[(x-54800)*.021+155,(y-20220)*.021+100];
    const [x,y]=point(focus.old[0]),[x2,y2]=point(focus.old.at(-1)!);
    return svg('末段的两种走法，白色实线避开环岛',<>
      <path d={path(focus.old.map(point))} stroke={paint.baseline} strokeWidth="2.7" strokeDasharray="4 4"/>
      <path d={path(focus.new.map(point))} stroke={paint.detour} strokeWidth="3.8"/>
      <g fill="#fff4df"><circle cx={x} cy={y} r="4"/><circle cx={x2} cy={y2} r="4"/></g>
      <text x={x-11} y={y+3} textAnchor="end">分流</text><text x={x2+11} y={y2+3}>汇合</text>
      <text x="87" y="96" textAnchor="end" style={{fill:paint.detour}}>13.100 km</text>
      <text x="238" y="139" style={{fill:paint.baseline}}>12.994 km</text>
    </>);
  }
  if(rule==='sphere'){
    // Draw the Reykjavik cluster using the same projected positions and sphere arcs.
    const pt=([x,y]:XY):XY=>[(x-48900)*.017+155,(y-20500)*.017+100];
    const casesHere=cases.sphere;
    return svg('球面连线在首都附近经过的六站',<>
      {casesHere.legs.map(({pair,xy})=><path key={pair} d={path(xy.map(pt))} stroke={paint.sphere} strokeWidth="2.5"/>)}
      {[...'BCDEGH'].map(name=>{
        const [x,y]=pt(stops[name].store);
        return <g key={name}><circle cx={x} cy={y} r="6" stroke={paint.sphere} strokeWidth="2" fill="#141312"/>
          <text x={x+11} y={y+5}>{name}</text></g>
      })}
    </>);
  }
  const {centre,half,legs,port,loc,context}=detailView(sheet,rule,spot);
  const scale=100/half;
  const pt=([x,y]:XY):XY=>[(x-centre[0])*scale+155,(y-centre[1])*scale+100];
  const p=(line:XY[])=>path(line.map(pt));
  const bar=spot==='loop'?20:50;
  const mark=(q:XY,r:number,fill:string)=>{
    const [x,y]=pt(q);
    return <circle cx={x} cy={y} r={r} fill={fill} stroke="#1b1a18" strokeWidth="1.6"/>;
  };
  const first=spot==='loop'?paint.baseline:paint.strict;
  return svg(port?spot+' 站附近的唯一出口':spot==='loop'?'环岛上重走的三段弧':'两次经过同一个路口',<>
    {context.map(([category,points],i)=><path key={i} d={p(points)}
      stroke={['#433e3a','#534d48','#5f5853'][category]} strokeWidth={2.3+category*1.5}/>)}
    {!port&&legs.map((leg,i)=><g key={leg.pair}>
      <path d={p(leg.xy)} stroke="#171514" strokeWidth="6.9"/>
      <path d={p(leg.xy)} stroke={i===0?first:paint.detour} strokeWidth="3.6"/>
      <path d={p(leg.xy)} className="ice-motion" stroke="#fff" strokeWidth="2.2" strokeDasharray="1 20"/>
    </g>)}
    {spot==='loop'&&<>
      <path d={p(focus.studs)} stroke="#ff344c" strokeWidth="9"/>
      {focus.studs.map((z,i)=><g key={i}>{mark(z,3.2,'#fff8cc')}</g>)}
      <path d="M112 122l7 7 -9 1 M194 133l9 -6 -9 -3" stroke="#ffd8be" strokeWidth="2"/>
      <text x="155" y="166" textAnchor="middle" className="ice-arc">17.676 m</text>
    </>}
    {!port&&spot!=='loop'&&<>
      <circle cx="155" cy="100" r="15" stroke="#f5eed1" strokeDasharray="2 3" strokeWidth="1.3"/>
      {mark(loc,4.5,'#fffbe2')}
    </>}
    {port&&<>
      {legs.map((leg,i)=><path key={i} d={p(leg.xy)} stroke={paint.near} strokeWidth="2.5"/>)}
      <path d={p(port)} stroke="#ff344c" strokeWidth="8"/>
      <path d={p([stops[spot].store,stops[spot].near])} stroke="#fff" strokeDasharray="3 3" strokeWidth="1.8"/>
      {mark(stops[spot].store,7,'#fff9dc')}{mark(stops[spot].near,5,paint.near)}
      <text x={pt(stops[spot].store)[0]} y={pt(stops[spot].store)[1]-13} textAnchor="middle">{spot} 店</text>
    </>}
    <g transform="translate(15 181)"><path d={'M0 -4V0H'+(bar*scale)+'V-4'} stroke="#c2bdb8"/>
      <text x={bar*scale+6} y="3">{bar} m</text></g>
  </>);
});

const Inset=memo(function Inset({sheet,rule,spot,zoom,wide,expand}:Stage&{zoom:(s:Detail)=>void;wide:boolean;expand:(v:boolean)=>void}){
  const options=available[rule];
  const loc=options.indexOf(spot);
  const group=rule==='near';
  const {cases,stops}=sheet;
  const summary:Record<Rule,[string,string,string]>={
    sphere:['八站，四万种排法','首都附近有六站','直接在球面上相连，比较 40,320 种顺序。从 A 或 F 出发一样短。'],
    baseline:['同一个弯，转了两次','重复 '+delta(cases.baseline.overlap),'去 D 店和离开 D 店时，车轮绕过同样四颗路钉。虽然方向相同，仍算重走。'],
    strict:['比允许重走的路线','多开 '+delta(cases.strict.mm-cases.baseline.mm),'先把原路线倒过来，再对调 D 和 B。路段不再重复，仍有两个路口各过两次。'],
    detour:['比允许重走的路线','多开 '+delta(cases.detour.mm-cases.baseline.mm),'前六段和允许重走时完全一样。从 D 去 A 的中段改走白色实线，连路口都只经过一次。'],
    near:['三条尽头路，两个端点','禁止重走就无解','B、D、G 各有一条必经支路。起点和终点用完，第三处仍须原路进出。']
  };
  const [title,measure,description]=summary[rule];
  const [a,b]=options.length?detailView(sheet,rule,spot).legs:[];
  const leg=(v:string)=>v[0]+' → '+v[1];
  return <div className="road-survey">
    <div className="road-inset">
      <div className="road-index"><span>{codes[rule]}</span>
        {options.length>1&&<div role="group" aria-label={group?'查看单出口区域':'查看重复路口'}>
          {options.map((name,i)=><button aria-pressed={loc===i} key={name} onClick={()=>zoom(name)}>
            {group?name+' 店':'路口 '+(i+1)}</button>)}</div>}
      </div>
      <button className="ice-enlarge" aria-label={wide?'收起局部图':'放大局部图'} onClick={()=>expand(!wide)} aria-expanded={wide}>
        <Magnifier sheet={sheet} rule={rule} spot={spot}/>
        <i>{wide?<Minimize2/>:<Maximize2/>}</i>
      </button>
      <div className="ice-legend">
        {group?<><i style={{background:'#ff344c'}}/>唯一出口<span>距店 {offset(stops[spot].streetMM)} → {offset(stops[spot].nearMM)}</span></>:
          a&&b?<><i style={{background:rule==='baseline'?paint.baseline:paint.strict}}/>{leg(a.pair)}
          <i style={{background:paint.detour}}/>{leg(b.pair)}</>:rule==='sphere'?[...cases.sphere.order.slice(1,-1)].join(' · '):
          <><i style={{background:paint.baseline}}/>原路<i style={{background:paint.detour}}/>绕行</>}
      </div>
    </div>
    <div className="ice-verdict" aria-live="polite">
      <span>{title}</span><strong style={{color:paint[rule]}}>{measure}</strong>
      <p>{description}</p>
      {wide&&(rule==='strict'||rule==='detour')&&<p className="ice-equation">{precise(cases[rule].mm)} − {precise(cases.baseline.mm)} km</p>}
      {wide&&group&&<p className="ice-equation">允许重走时，全程 {precise(cases.near.mm)} km。其中 {offset(cases.near.overlap)} 为重复行程。</p>}
    </div>
  </div>
});

const names:Record<Rule,string>={sphere:'球面连线',baseline:'允许重走的公路',strict:'路段不重复的公路',detour:'路口不重复的公路',near:'含服务道路，允许重走'};
const pitches:Record<string,number>={A:0,B:2,C:12,D:3,E:14,F:7,G:5,H:10};

type Props={rule:Rule;change:(r:Rule)=>void;watch?:()=>void;puzzle:()=>void};
function Listen({sheet,rule,change,watch,puzzle}:Props&{sheet:Pack}){
  const [wide,expand]=useState(false);
  const [spot,zoom]=useState<Detail>(available[rule][0]??'loop');
  const [selected,hit]=useState('');
  const [pos,seek]=useState<number|null>(null);
  const [quiet,setQuiet]=useState(false);
  const player=useRef<Chimes|null>(null);
  const raf=useRef(0),ticket=useRef(0);
  const trip=sheet.cases[rule];
  const current=pos===null?selected||trip.order[0]:trip.order[Math.floor(pos)];
  const station=sheet.stops[current];
  const segment=trip.legs[trip.order.indexOf(current)];
  useEffect(()=>{
    player.current=new Chimes(sheet.chimes);
    return ()=>{ticket.current++;cancelAnimationFrame(raf.current);player.current?.close()};
  },[sheet]);
  function stop(){
    ticket.current++;
    cancelAnimationFrame(raf.current);
    player.current?.stop();
    seek(null);
  }
  async function listen(key=''){
    stop();
    const active=ticket.current;
    const sound=player.current!;
    if(key)hit(key);
    else hit('');
    let clock:()=>number;
    try{
      const timer=await sound.play(key||trip.order,key?[0]:trip.beats);
      if(!timer)return;
      clock=timer;
      if(active===ticket.current)setQuiet(false);
    }catch{
      const start=performance.now();
      clock=()=>(performance.now()-start)/1000;
      if(active===ticket.current)setQuiet(true);
    }
    if(active!==ticket.current||key)return;
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const advance=()=>{
      if(active!==ticket.current)return;
      const t=clock();
      if(t>=trip.beats.at(-1)!+1.1){
        hit(trip.order.at(-1)!);seek(null);return;
      }
      const k=passage(trip.beats,t);
      seek(reduced?Math.floor(k):k);
      raf.current=requestAnimationFrame(advance);
    };
    advance();
  }
  function choose(next:Rule){
    if(next===rule)return;
    stop();hit('');change(next);
    zoom(available[next][0]??'loop');
  }
  function select(name:string){
    if(rule==='near'&&available.near.includes(name as Detail))zoom(name as Detail);
    void listen(name);
  }
  const entry=whichPin(rule);
  return <>
    <div className="road-switch" role="group" aria-label="选择行驶规则">
      {modes.map((mode,i)=><button key={mode} aria-label={rules[mode]} title={labels[mode]} aria-pressed={rule===mode} onClick={()=>choose(mode)}>
        <span>{initials[i]}</span>{rules[mode]}</button>)}
    </div>
    <div className="road-workbench" data-wide={wide}>
      <Regional sheet={sheet} rule={rule} spot={spot} hit={current} progress={pos} select={select}/>
      <Inset wide={wide} expand={expand} sheet={sheet} rule={rule} spot={spot} zoom={s=>{stop();zoom(s);if(rule==='near')hit(s)}}/>
    </div>
    <div className="ice-record">
      <div className="road-score">
        <button className="ice-play" onClick={()=>pos===null?void listen():stop()}
          aria-label={pos===null?'按顺序听八站':'停止播放'}>
          {pos===null?<Music2/>:<Square/>}{pos===null?'听八站':'停止'}
        </button>
        <div className="ice-music" role="group" aria-label={names[rule]+'，点站名可试听'}>
          {[...trip.order].map((name,i)=>{
            const pitch=sheet.stops[name].pitch.replace('#','♯');
            return <button onClick={()=>select(name)} key={name} title={sheet.stops[name].name+' · '+pitch}
              aria-pressed={name===current} aria-label={'第 '+(i+1)+' 站 '+name+'，'+pitch}>
              <i style={{top:6+1.5*(14-pitches[name])}}/><b>{name}</b><small>{pitch}</small>
            </button>
          })}
        </div>
      </div>
      <div className="road-stop" aria-live={pos===null?'polite':'off'}>
        <span><MapPin/> {current} · {station.name}<small>{station.city}</small></span>
        {entry!=='store'&&<em>路边点距店 {offset(entry==='street'?station.streetMM:station.nearMM)}</em>}
        <strong>{segment?'到 '+segment.pair[1]+' 站 '+(segment.mm/1e6).toFixed(3)+' km':'终点'}</strong>
      </div>
      {quiet&&<div role="status" className="fine">浏览器暂时无法发声，仍可查看站序和音高。</div>}
    </div>
    <div className="road-end">
      {watch&&<button className="action" onClick={watch}><Play/>看《只差三十九米》</button>}
      <button className="soft" onClick={puzzle}>自己连八站<ChevronRight/></button>
      <a href={REPO+'/tree/main/solver/iceland'} target="_blank" rel="noreferrer">最短性与无解证明 <ArrowUpRight/></a>
    </div>
    <p className="fine">八家肯德基，各对应《晨星下的八个音》里的一个音。玻璃音比主题旋律高八度，前三种走法按影片节拍演奏。里程差以允许重走的街道路线为准。开进停车场时重新选点，图上仅展示允许重走的行程。</p>
    <p className="fine">结论限 {sheet.time.slice(0,10)} 冰岛西南路网样本及选定接入点。同一对节点反向走也算重复，分开画的两幅车道可分别通过。未计下车步行，没核实停车条件。小数供复算，不作导航。<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a> · 地形 ÍslandsDEM 与 IS 50V © <a href="https://www.natt.is/en/resources/open-data" target="_blank" rel="noreferrer">Náttúrufræðistofnun</a> · <a href="./NOTICE.txt" target="_blank" rel="noreferrer">ODbL / CC BY 4.0</a></p>
  </>;
}

export function Roads(props:Props){
  const [sheet,set]=useState<Pack|null>(null);
  const [retry,again]=useState(0);
  const [error,fail]=useState(false);
  useEffect(()=>{
    let alive=true;
    fail(false);
    loadRoads().then(p=>{if(alive)set(p)}).catch(()=>{if(alive)fail(true)});
    return ()=>{alive=false};
  },[retry]);
  if(!sheet)return <div className="ice-wait" role="status">{error?<button onClick={()=>again(retry+1)}>地形加载失败，点此重试</button>:'正在展开冰岛西南的路网…'}</div>;
  return <Listen {...props} sheet={sheet}/>;
}
