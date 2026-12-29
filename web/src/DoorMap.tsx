import {useId,useState,type ReactNode,type RefObject} from 'react';
import {Toggle} from '@base-ui/react/toggle';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {fmt,type Stop} from './data';
import {ChevronRight} from 'lucide-react';
import {doors,doorIds,pinTag,surveyTag,type MexicoSheet,type District,type XY} from './door-maps';
import {CityConflict,misplaced} from './CityConflict';
import './door-map.css';

type Zoom='compare'|'detail'|'local';
type Props={point:Stop;children:ReactNode;survey?:MexicoSheet;retired?:boolean;addition?:boolean};
const span=(n:number)=>n>=1000?fmt(n/1000,2)+' 公里':fmt(n)+' 米';

function StreetSheet({point,compare,survey:mexico,retired}:Omit<Props,'children'>&{compare:boolean}){
  const id=useId();
  const sheet=mexico?{...mexico,distance:[mexico.distance]}:doors.get(point.id)!;
  const tags=mexico?.labels;
  const mall=mexico?.case===misplaced,merged=!!mexico?.match;
  // Only the Mérida comparison joins successive stops. The Veracruz
  // comparison measures two directory entries for a single counted stop.
  const leg=compare&&mexico?.case==='9469356';
  const map=compare?sheet.compare:sheet.detail;
  const {stop,old,outline,bar,width,adjacent,layers}=map;
  const kfc=point.brand==='kfc',south=sheet.case==='5';
  const ink=kfc?'#e4002b':'#ffbc0d',rim=kfc?'#990220':'#925300',text=kfc?'#fff':'#151515';
  const building=point.flags.includes('building');
  const subtitle=tags?(compare?span(sheet.distance[0])+' · '+tags[2]:tags[5]):compare?(old.length===2?'两个旧点相距 2.53 公里':
    sheet.case==='42'?'旧点也在地块内':'旧点距新点 '+span(sheet.distance[0])):building?'楼体中心':'地块中心';
  const at=tags?(compare?tags[0]:tags[4]):compare?(south?'8 号 · 采用':old.length===2?'北国商城':'采用点'):
    south?'中越路 8 号':sheet.case==='37'?'8 号楼':point.address.split(' · ')[0].replace(/\s/g,'');
  const legend=leg?'相邻两站':tags?(compare?tags[3]:merged?'保留点':mexico?.case?'名录与街区':'原址'):compare?old.length===2?'两旧点均未入复核版':'旧点未入复核版':building?'建筑轮廓':'地块轮廓';
  const intro=leg?'从 67 街到 65 街，'+subtitle:tags?(compare?tags[0]+'与'+tags[1]+'相距 '+subtitle:tags[4]+'，'+subtitle):compare?(old.length===1?'旧点与采用点相距 ':'两个旧点距采用点分别为 ')+sheet.distance.map(span).join('、'):'采用点为'+subtitle;
  const site=mall?'阿卡普尔科 La Gran Plaza':point.address||point.name||point.city;
  const description=[site,intro,'北朝上',legend].filter(Boolean).join('。');
  function pin(p:XY,peer:XY,label:string,chosen:boolean){
    const [x,y]=p;
    const w=18+Array.from(label).reduce((a,b)=>a+(/[0-9 .]/.test(b)?8:15),0);
    const [tx,ty]=(mexico?surveyTag:pinTag)(p,peer,w);
    const selected=mall||leg||(chosen&&!retired);
    const d='M'+x+' '+y+'L'+tx+' '+(ty-18*Math.sign(ty-y))+'V'+ty;
    return <g key={label}>
      <path d={d} fill="none" stroke="#fff" strokeWidth="4.5"/>
      <path d={d} fill="none" stroke="#222" strokeWidth="1.65"/>
      {selected?<g transform={'translate('+x+' '+y+')'}>
        <circle r="12" fill="white" opacity=".82"/>
        {kfc?<rect x="-8" y="-8" width="16" height="16" rx="3" stroke="#161616" strokeWidth="2" fill={ink}/>:
          <circle r="8.3" fill={ink} stroke="#171717" strokeWidth="2"/>}
        <circle r="3.25" fill={text}/>
      </g>:<g transform={'translate('+x+' '+y+')'}>
        <circle r="9" fill="#202123" stroke="white" strokeWidth="2"/>
        {mexico&&!retired&&!merged?<circle r="3" fill="white"/>:<path d="M-3-3L3 3M-3 3L3-3" stroke="white" strokeWidth="2" strokeLinecap="round"/>}
      </g>}
      <rect x={tx-w/2} y={ty-12.5} width={w} height="28" rx="7" fill="#28221c" opacity=".19"/>
      <rect x={tx-w/2} y={ty-14} width={w} height="28" rx="7" fill={selected?ink:'#222'}
        stroke={selected&&kfc?'white':selected?rim:'#fff'} strokeWidth="1.3"/>
      <text textAnchor="middle" fill={selected?text:'#fff'} x={tx} y={ty+5} fontSize="15" fontWeight="700">{label}</text>
    </g>;
  }
  return <figure className="rv-map rv-footprint door-map">
    <svg key={String(compare)} viewBox="0 0 352 232" role="img" aria-label={description}>
      <defs>
        <pattern id={id+'paper'} width="17" height="17" patternUnits="userSpaceOnUse">
          <circle cx="4" cy="4" r=".8" fill="#625e56" opacity=".19"/>
        </pattern>
        <pattern id={id+'lines'} width="13" height="13" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
          <path d="M0 0V13" stroke={rim} strokeOpacity=".38" strokeWidth="4"/>
        </pattern>
      </defs>
      <rect width="352" height="232" fill="#eae6df"/>
      <rect width="352" height="232" fill={'url(#'+id+'paper)'}/>
      <g transform="scale(.5)" strokeLinejoin="round" strokeLinecap="round">
        <Streets layers={layers}/>
        {adjacent&&<path d={adjacent} fill="#c2c2c0" stroke="#636468" strokeWidth="2.8" strokeDasharray="7 7"/>}
        {outline&&<>
        <path d={outline} transform="translate(0 6)" fill={rim} fillOpacity=".7" stroke={rim} strokeWidth="3"/>
        <path d={outline} fill="#fff" stroke="#fff" strokeWidth="5.5"/>
        <path d={outline} fill={ink} fillOpacity={kfc?.32:.74} stroke={rim} strokeWidth="3.25"/>
        <path d={outline} fill={'url(#'+id+'lines)'}/>
        </>}
      </g>
      {old.map(([x,y],i)=><g key={i}>
        <line x1={x} y1={y} x2={stop[0]} y2={stop[1]} stroke="#fff" strokeWidth={leg?6:4}/>
        <line x1={x} y1={y} x2={stop[0]} y2={stop[1]} stroke={leg?ink:'#1a1a1a'}
          strokeWidth={leg?3:2} strokeDasharray={leg?undefined:'5 4'}/>
        {leg&&<path transform={'translate('+(stop[0]+x)/2+' '+(stop[1]+y)/2+') rotate('+
          Math.atan2(stop[1]-y,stop[0]-x)*180/Math.PI+')'} d="M-6 -7L9 0-6 7-3 0Z"
          stroke="white" strokeWidth="3.5" strokeLinejoin="round" paintOrder="stroke" fill={ink}/>}
      </g>)}
      <g stroke="white" strokeWidth="4" paintOrder="stroke" fill="#161616" fontWeight="720" fontSize="13">
        <text x="14" y="23">N</text>
        <path d="M19 28L12 47 19 43 26 47Z" strokeLinejoin="round"/>
      </g>
      {old.map((p,i)=>pin(p,stop,tags?tags[1]:south?'7 号 · 旧点':old.length===1?'旧点':'旧点 '+(i+1)+' · '+span(sheet.distance[i]),false))}
      {pin(stop,old[0]??[stop[0],stop[1]+200],at,true)}
      <g fill="#171717" fontSize="13" fontWeight="620">
        <path d={'M16 209v6h'+width+'v-6'} fill="none" stroke="#fff" strokeWidth="5"/>
        <path d={'M16 209v6h'+width+'v-6'} fill="none" stroke="currentColor" color="#171717" strokeWidth="2"/>
        <g stroke="white" strokeWidth="4.25" paintOrder="stroke" strokeLinejoin="round">
          <text x={22+width} y="219">{bar} m</text>
          <text x="337" y="219" fontSize="14" textAnchor="end">{subtitle}</text>
        </g>
      </g>
    </svg>
    <figcaption><span>{legend}</span>
      {mexico&&<a href="https://www.inegi.org.mx/app/mapa/denue/" target="_blank" rel="noreferrer">INEGI</a>}
      <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap 贡献者</a>
    </figcaption>
  </figure>;
}

function Streets({layers:l}:{layers:District['layers']}){
  return <>
    <path d={l.park} fill="#d3debb"/>
    <path d={l.water} fill="#a5cddd"/>
    <path d={l.river} stroke="#a5cddd" strokeWidth="10" fill="none"/>
    <g stroke="#cdc9c3" fill="none">
      <path d={l.alley} strokeWidth="4"/>
      <path d={l.street} strokeWidth="9"/>
      <path d={l.main} strokeWidth="18"/>
    </g>
    <g stroke="#fff" fill="none">
      <path d={l.alley} strokeWidth="3"/>
      <path d={l.street} strokeWidth="7"/>
      <path d={l.main} strokeWidth="15"/>
    </g>
    <path d={l.main} stroke="#e1d3b4" strokeWidth="1.7" fill="none" strokeDasharray="7 7"/>
    <path d={l.block} fill="#b8b5af" transform="translate(0 4)"/>
    <path d={l.block} fill="#f8f6f1" stroke="#bdbab4" strokeWidth="1.4"/>
  </>;
}

export function DoorLink({open,active}:{open:()=>void;active:RefObject<HTMLButtonElement|null>}){
  const m=doors.get(doorIds[0])!.compare;
  return <button ref={active} className="island-link" onClick={open} aria-label="门牌核查，查看 17 处新站的旧点与地图轮廓">
    <span>
      <svg viewBox="125 114 443 294" aria-hidden="true">
        <rect width="704" height="464" fill="#e6e0d5"/>
        <Streets layers={m.layers}/>
        <path d={m.outline} fill="#ffbc0d" stroke="#fff" strokeWidth="8"/>
        <path d={m.adjacent} fill="#aaa8a5"/>
        <path d="M266 317Q178 218 251 171C329 136 356 233 299 292L271 324Z" fill="#e4002b" stroke="white" strokeWidth="9"/>
        <circle cx="267" cy="222" r="25" fill="white"/>
      </svg>
    </span>
    <b>门牌核查<small>地图对照 · {doorIds.length} 站</small></b><ChevronRight/>
  </button>;
}

export function DoorMap({point,children,survey:mexico,retired,addition}:Props){
  const [mode,choose]=useState<Zoom>('compare');
  const conflict=mexico?.case===misplaced;
  return <div className={'rv-site door-site '+point.brand+(mexico?' mx-site':'')}>
    <ToggleGroup<Zoom> value={[mode]} aria-label="地图范围" onValueChange={values=>{if(values[0])choose(values[0])}}>
      <Toggle value="compare">{conflict?'跨州错位':mexico?'两点对照':'旧点对照'}</Toggle>
      <Toggle value="detail">{conflict?'商场两站':mexico?.match?'保留点':mexico?'场地细节':point.flags.includes('building')?'放大楼体':'放大地块'}</Toggle>
      <Toggle value="local">{addition?'最近旧站':'周边示意'}</Toggle>
    </ToggleGroup>
    {mode==='local'?children:conflict&&mode==='compare'?<CityConflict/>:
      <StreetSheet point={point} survey={mexico} retired={retired} compare={conflict||mode==='compare'}/>}
  </div>;
}
