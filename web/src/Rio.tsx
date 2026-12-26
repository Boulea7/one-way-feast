import {useState,useMemo} from 'react';
import {ArrowUpRight,ChevronRight,CirclePlay,RotateCcw} from 'lucide-react';
import {type Data,fmt,REPO} from './data';
import {update,additions} from './additions';
import {iguatemi,mallStudy,type MallRoute} from './iguatemi';
import './rio.css';

const mcLink='https://www.mcdonalds.com.br/restaurantes/sao-jose-do-rio-preto/shopping-iguatemi-rio-preto-isj-isj';
const chicken=update.extra.find(s=>s.id===iguatemi.added_id)!;
const shift=([x,y]:number[])=>[193+x,145-y];
const outline=iguatemi.boundary_xy_m.map(p=>shift(p).join(',')).join(' ');
const [mx,my]=shift(iguatemi.mcd_xy_m);
const link={target:'_blank',rel:'noreferrer'};

export function Plan({metres}:{metres:number}){
  const x=193-metres;
  return <svg viewBox="0 0 330 364" role="img" aria-label="巴西购物中心平面轮廓与两家店的公开坐标。北向上，西向左。">
    <defs>
      <pattern id="rio-grid" width="25" height="25" patternUnits="userSpaceOnUse" x="18" y="20">
        <path d="M0 25V0H25" stroke="#a0e1ef" strokeWidth=".65" strokeOpacity=".25" fill="none"/>
      </pattern>
      <pattern id="rio-roof" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(33)">
        <path d="M0 7V0" stroke="#8ae0db" strokeWidth="1.2" opacity=".38"/>
      </pattern>
    </defs>
    <rect width="330" height="364" fill="url(#rio-grid)"/>
    <polygon points={outline} transform="translate(3,6)" fill="#081420" stroke="#598b93" strokeWidth="1.2"/>
    <polygon points={outline} fill="#214759" stroke="#8be4dd" strokeWidth="1.6"/>
    <polygon points={outline} fill="url(#rio-roof)"/>
    <path d="M298 37L302 24L306 37L302 35Z" fill="#a8d3e7"/>
    <text x="302" y="52" textAnchor="middle">N</text>
    <path d="M22 320v6h50v-6" stroke="#b0c8db" strokeWidth="1.5" fill="none"/>
    <text x="22" y="345">50 m</text>
    <path d="M133 145H193" stroke="#dfe6ee" strokeDasharray="3 3"/>
    <path d={`M${mx} ${my}l21 -44h34`} className="rio-mc" fill="none"/>
    <text x="214" y="85" fill="#ffd791">麦当劳</text>
    <path d={`M${x} 145L113 211H78`} className="rio-kfc" fill="none"/>
    <text x="71" y="232" fill="#ffb499">肯德基</text>
    <circle cx={mx} cy={my} r="5" stroke="#081528" strokeWidth="2" fill="#ffd188"/>
    {metres>6&&<circle cx="193" cy="145" r="4" fill="none" stroke="white" opacity=".66"/>}
    <circle cx={x} cy="145" r="15" fill="#ff7861" opacity=".25"/>
    <circle cx={x} cy="145" r="5" stroke="#081528" strokeWidth="2" fill="#ff795b"/>
  </svg>;
}

type Props={data:Data;go:(mode:MallRoute)=>void;all:()=>void;watch?:()=>void};
export function Rio({data,go,all,watch}:Props){
  const [west,setWest]=useState(0);
  const trial=useMemo(()=>mallStudy(data),[data]);
  const result=trial(west);
  const where=result.left.id===iguatemi.mcd_id?'之后':result.right.id===iguatemi.mcd_id?'之前':'附近';
  return <div className="rio-case">
    <div className="kicker">BRASIL　/　SÃO JOSÉ DO RIO PRETO</div>
    {watch&&<button className="rio-entry" onClick={watch}><CirclePlay/><span>看巴西篇 · <b>44 秒</b></span><ChevronRight/></button>}
    <p className="lead">保留原来站序，补上巴西的 23 家肯德基。只吃肯德基要多走 <b>405.64 公里</b>，两家一起吃只多 <b>1.92 公里</b>。其中 22 家都能插在两家麦当劳之间。</p>
    <p>这座商场里就有一家<a {...link} href={mcLink}>麦当劳</a>和一家<a {...link} href={chicken.url}>肯德基</a>。两条记录相距 7.91 米。假设肯德基的坐标往西偏一点，结果会差多少？</p>
    <section className="rio-board" aria-label="坐标误差试验">
      <div className="rio-plan"><Plan metres={west}/></div>
      <div className="rio-meters">
        <span>这一站多走</span>
        <strong>+{fmt(result.km*1000,2)} <small>米</small></strong>
        <span>23 家合计多走</span>
        <strong>+{fmt(result.total,3)} <small>公里</small></strong>
        <div>这家肯德基排在<br/>商场麦当劳<b>{where}</b></div>
      </div>
      <div className="rio-slider">
        <label htmlFor="rio-shift">{west===0?'公开坐标':'假设向西移动 '+west+' 米'}</label>
        <button onClick={()=>setWest(0)} disabled={!west}><RotateCcw/>复位</button>
        <input type="range" min="0" max="60" step="1" id="rio-shift" value={west} aria-label="肯德基坐标向西移动的米数"
          aria-valuetext={west+' 米，23 家共增加 '+fmt(result.total,3)+' 公里'} onChange={e=>setWest(+e.currentTarget.value)}/>
        <span>原位</span><button onClick={()=>setWest(60)}>向西 60 米</button>
      </div>
    </section>
    <p className="fine">北向上 · <a {...link} href={iguatemi.osm}>© OpenStreetMap contributors</a> · ODbL 1.0。外框来自商场多边形。图中移动仅为假设，实际入口与步行距离未知。</p>
    <h3>同一家店，两种插法</h3>
    <div className="rio-visit">
      {(['kfc','both'] as const).map((b,i)=><button key={b} onClick={()=>go(b)}>
        <span>{i?'两家一起吃':'只吃肯德基'}<small>{i?'商场麦当劳 → 新站 → Catanduva':'Uberlândia → 新站 → Ribeirão Preto'}</small></span>
        <b>+{i?'8.62 米':'161.68 公里'}</b><ChevronRight/>
      </button>)}
    </div>
    <p className="fine">点击查看补站版原始位置。试验按球面短弧计算，固定原路线和另 22 个巴西补站的相对顺序，只移动这一站。滑杆两端还独立重算了 23 站的最优插法。<a {...link} href={REPO+'/tree/main/data/updates'}>计算与限制 ↗</a></p>
    <button className="show-updates" onClick={all}>查看所有 {additions.size} 个补站<ArrowUpRight/></button>
  </div>;
}
