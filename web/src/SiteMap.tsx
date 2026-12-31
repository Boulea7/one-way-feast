import {useId,useState,type ReactNode} from 'react';
import {Toggle} from '@base-ui/react/toggle';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {fmt,radians,type Stop} from './data';
import {siteMaps,siteShapes} from './mauritius';
import {doors} from './door-maps';
import {DoorMap} from './DoorMap';
import {models} from './venue';
import {VenueModel} from './VenueModel';

type Props={point:Stop;near:{point:Stop;km:number};children:ReactNode};
type Site=NonNullable<ReturnType<typeof siteMaps.get>>;

// Local tangent plane at the new stop. Distances are in metres and north is up.
// Keep one scale for both axes, including in the narrowest portrait layout.
function survey(point:Stop,near:Props['near'],site:Site){
  const metre=6371008.8*radians,parallel=metre*Math.cos(point.lat*radians);
  const local=([lon,lat]:number[])=>({x:(lon-point.lon)*parallel,y:(point.lat-lat)*metre});
  const rings=site.shapes.map(id=>siteShapes.get(id)!.map(local));
  const other=site.mode==='pair'?local([near.point.lon,near.point.lat]):local(site.marker);
  const span=[{x:0,y:0},other,...rings.flat()];
  const xs=span.map(p=>p.x),ys=span.map(p=>p.y);
  const left=Math.min(...xs),top=Math.min(...ys),w=Math.max(...xs)-left,h=Math.max(...ys)-top;
  const scale=Math.min(248/w,172/h);
  const project=({x,y}:typeof other)=>({x:165+scale*(x-left-w/2),y:104+scale*(y-top-h/2)});
  const unit=10**Math.floor(Math.log10(78/scale));
  const bar=unit*[5,2,1].find(n=>n*unit*scale<=78)!;
  const paths=rings.map(ring=>ring.map(p=>{
    const {x,y}=project(p);
    return x.toFixed(2)+','+y.toFixed(2);
  }).join(' '));
  const metres=site.mode==='pair'?near.km*1000:Math.hypot(other.x,other.y);
  return {paths,bar,width:bar*scale,metres,a:project(other),b:project({x:0,y:0})};
}

function Footprint({point,near,site}:{point:Stop;near:Props['near'];site:Site}){
  const id=useId();
  const {paths,bar,width,metres,a,b}=survey(point,near,site);
  const pair=site.mode==='pair',shift=site.mode==='shift';
  const ink=point.brand==='kfc'?'#ff425b':'#ffbc0d';
  const note=pair?'两站相距 '+fmt(metres)+' 米':shift?'两点相差 '+fmt(metres)+' 米':'官网标记在轮廓内';
  const caption=pair?'白圈为原有，金点为新增':site.labels[0];
  const labelA=pair?site.labels[0]:'官网标记';
  const labelB=pair?site.labels[1]:shift?'采用点':'官网标记';
  // Label a marker from above or below, leaving the edge of a tiny building visible.
  function tag(p:typeof a,text:string,solid:boolean){
    const other=p===a?b:a;
    const close=site.mode!=='inside'&&Math.abs(other.x-p.x)<90;
    const dy=p.y<101?1:-1;
    const y=p.y+dy*51;
    const side=close?(p.x<other.x?-52:52):0;
    const x=Math.min(280,Math.max(59,p.x+side));
    const d='M'+p.x+' '+p.y+'L'+x+' '+(y-dy*22)+'V'+y;
    return <g>
      <path d={d} stroke="#131518" strokeWidth="3.5" fill="none"/>
      <path d={d} stroke={solid?ink:'#fff'} strokeWidth="1.5" fill="none"/>
      {solid&&point.brand==='kfc'
        ?<rect x={p.x-5} y={p.y-5} width="10" height="10" rx="1" fill={ink} stroke="white" strokeWidth="1.6"/>
        :<circle cx={p.x} cy={p.y} r={solid?4.7:5} fill={solid?ink:'#17191b'} stroke="white" strokeWidth="2"/>}
      <rect x={x-39} y={y-13} width="78" height="26" rx="6" fill="#17191b" stroke={solid?ink:'#eee'}/>
      <text x={x} y={y+5.2} fill="#fff" fontSize="15" fontWeight="620" textAnchor="middle">{text}</text>
    </g>;
  }
  return <figure className="rv-map rv-footprint">
    <svg viewBox="0 0 330 232" role="img" aria-label={caption+'。北方在上。'+(pair?'原有独栋餐厅与新增美食广场分属两栋建筑。':shift?'空心圆为官网标记，实心点为采用的参考位置。':'')+note}>
      <defs>
        <pattern id={id+'grid'} width="22" height="22" patternUnits="userSpaceOnUse">
          <path d="M0 22V0H22" stroke="#fff" strokeOpacity=".15" fill="none"/>
        </pattern>
        <pattern id={id+'hatch'} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(32)">
          <path d="M0 0V6" stroke="#fff" strokeOpacity=".16" strokeWidth="2"/>
        </pattern>
      </defs>
      <rect width="330" height="232" fill={'url(#'+id+'grid)'}/>
      {paths.map((points,i)=><g key={site.shapes[i]} strokeLinejoin="round">
        <polygon points={points} transform="translate(0 3)" fill="#0c0e10" stroke="#0c0e10" strokeWidth="2"/>
        <polygon points={points} fill={ink} fillOpacity=".24" stroke={ink} strokeWidth="1.5"/>
        <polygon points={points} fill={'url(#'+id+'hatch)'}/>
      </g>)}
      {(pair||shift)&&<>
        <path d={'M'+a.x+' '+a.y+'L'+b.x+' '+b.y} fill="none" stroke="#fff" strokeWidth="1.8" strokeDasharray="4 3"/>
        {tag(a,labelA,false)}
      </>}
      {tag(b,labelB,true)}
      <g fill="white" fontSize="13" fontWeight="550">
        <text x="16" y="24">N</text><path d="M21 28l-6 19 6-5 6 5z"/>
        <path d={'M16 209v6h'+width+'v-6'} stroke="white" strokeWidth="1.7" fill="none"/>
        <text x={22+width} y="219">{bar} m</text>
        <text x="314" y="219" textAnchor="end" fontSize="15">{note}</text>
      </g>
    </svg>
    <figcaption>
      <span>{caption}</span>
      <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap 贡献者</a>
    </figcaption>
  </figure>;
}

export function SiteMap({point,near,children}:Props){
  const site=siteMaps.get(point.id);
  const [view,choose]=useState<'site'|'local'>('site');
  if(doors.has(point.id))return <DoorMap point={point}>{children}</DoorMap>;
  const model=models.get(point.id);
  if(!site&&!model)return children;
  return <div className="rv-site">
    <ToggleGroup<'site'|'local'> value={[view]} aria-label="地图范围" onValueChange={values=>{if(values[0])choose(values[0])}}>
      <Toggle value="site">场地轮廓</Toggle>
      <Toggle value="local">周边示意</Toggle>
    </ToggleGroup>
    {view==='local'?children:site?<Footprint point={point} near={near} site={site}/>:
      <VenueModel model={model!} brand={point.brand}/>}
  </div>;
}
