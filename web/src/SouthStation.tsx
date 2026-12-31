import {useMemo} from 'react';
import {ArrowUpRight,ChevronDown,TrainFront} from 'lucide-react';
import {fmt,names,type Stop} from './data';
import {VenueModel} from './VenueModel';
import {type Model} from './venue';
import south from '../../sources/field/dec_labels/south.json';
import gates from '../../sources/field/dec_labels/notices.json';
import './south-station.css';

type XY=[number,number];
type Props={seq:Stop[];at:number;go:(index:number)=>void};

// Fixed positions on the paper margin. Leaders follow the measured points
// as the view moves from an axonometric overview to the north-up plan.
const margin:Record<string,XY>={K1:[281,58],K2:[37,106],K3:[277,163],M1:[281,112],M2:[161,20],M3:[66,44]};
const extent=(axis:number)=>{
  const values=south.points.map(p=>p[axis]);
  return (Math.max(...values)-Math.min(...values))/100;
};
const model:Model={ref:south.ref,points:south.points as XY[],gap:0,east:extent(0),north:extent(1),
  ids:south.pins.map(p=>p.id)};
export const railKey=new Map(south.pins.map(p=>[p.id,p.key]));

export function SouthStation({seq,at,go}:Props){
  const active=seq[at].id;
  const indexes=useMemo(()=>new Map(seq.flatMap((p,i)=>railKey.has(p.id)?[[p.id,i] as const]:[])),[seq]);
  const current=railKey.get(active);
  const single=indexes.size<south.pins.length;
  return <section className="south" aria-label="广州南站的六个地图点">
    <header><TrainFront aria-hidden="true"/><strong>广州南站</strong><span>本站图号 {current}</span></header>
    <VenueModel model={model} brand="both" overlay={{
      caption:single?'灰色图号不在当前路线':'点图号跳到相应路线站',
      keys:south.pins.map(({id,key})=>{
        const i=indexes.get(id);
        const [x,y]=margin[key];
        const station=i===undefined?'不在当前路线':(id===active?'当前站':'前往第 '+fmt(i+1)+' 站');
        const brand=id.startsWith('k-')?'kfc':'mcd';
        return <button key={id} className="south-key" data-brand={brand}
          style={{left:(x/3.2)+'%',top:(y/2.02)+'%'}} aria-current={id===active?'location':undefined}
          disabled={i===undefined||id===active} onClick={()=>i!==undefined&&go(i)}
          aria-label={'图号 '+key+'，'+names[brand]+'，'+station}>{key}</button>;
      }),
      pins:plot=><>
        {south.pins.map(({id,xy,key})=>{
          const [x,y]=plot(xy),[tx,ty]=margin[key];
          const elbow=key==='M1'?[x+1,ty]:key==='M2'?[x,ty+16]:[tx+(x>tx?24:-24),ty];
          return <path key={key} d={'M'+x+' '+y+'L'+elbow.join(' ')+'L'+tx+' '+ty}
            fill="none" stroke={id===active?'var(--south-active)':'#94734e'} strokeWidth={id===active?2:1.2}
            strokeLinejoin="round" strokeDasharray={indexes.has(id)?undefined:'3 3'}/>;
        })}
        {south.pins.map(({id,xy,key})=>{
          const c=!indexes.has(id)?'#bbb6ad':key.startsWith('K')?'#e4002b':'#ffbc0d';
          return <g key={key} transform={'translate('+plot(xy).join(' ')+')'} stroke="#21170d" strokeWidth="1.35" fill={c}>
            {id===active&&<circle r="7" strokeWidth="1.6" fill="none"/>}
            {key.startsWith('K')?<rect x="-3.7" y="-3.7" width="7.4" height="7.4" rx=".9"/>:<circle r="4"/>}
          </g>;
        })}
        {south.entrances.map(({side,xy})=>{
          const [x,y]=plot(xy);
          const dx=side==='东'?18:-18,dy=side==='东'?-16:16;
          return <g key={side} transform={'translate('+x+' '+y+')'} fill="#705438">
            <path d={'M0 0l'+dx+' '+dy} stroke="#705438" strokeWidth="1.3"/>
            <path d="M0-4L4 0 0 4-4 0Z"/>
            <text x={dx} y={dy+(dy<0?-4:13)} textAnchor="middle" className="south-entry">{side}进站口</text>
          </g>;
        })}
      </>
    }}/>
    <div className="south-notes">
      <p className="south-legend"><span><i/>麦当劳 3 个点</span><span><i/>肯德基 3 个点</span></p>
      <p>M1 和 M3 都叫「南站店」，相距 {fmt(south.separation_m)} 米。M2 的地址还提到配送站，可能与两侧重复。</p>
      <details>
        <summary>麦当劳为何有 6 条公示？<ChevronDown aria-hidden="true"/></summary>
        <p>4 条写明三楼检票口上方，另 2 条是快捷小站。点下面的检票口或位置，可查对应公示页。</p>
        <div className="south-gates">
          {gates.map(({url,key,page,row},i)=><a key={key} href={url} target="_blank" rel="noreferrer"
            aria-label={key+(i<4?' 检票口上方餐厅':'快捷小站')+'，公示第 '+page+' 页第 '+row+' 行'}>
            {key}{i<4?'':'快捷小站'}<ArrowUpRight aria-hidden/>
          </a>)}
        </div>
        <p>公示和地图缺少共同的铺号。图号仅供对照，不能据此确定哪一站对应哪个柜台、能否进站或是否仍营业。</p>
      </details>
    </div>
  </section>;
}
