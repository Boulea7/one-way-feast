import {useLayoutEffect,useRef,useState} from 'react';
import type {PointerEvent as Mouse,KeyboardEvent as Key} from 'react';
import {ToggleGroup} from '@base-ui/react/toggle-group';
import {Toggle} from '@base-ui/react/toggle';
import {ArrowRight,ArrowUpRight,Box,Map as MapIcon,RotateCcw,RotateCw,LocateFixed,Compass} from 'lucide-react';
import {RouteSymbol} from './RoutePicker';
import {REPO} from './data';
import bucket from './bucket.svg';
import burger from './burger.svg';
import {surveys,bearing,framing,paint,type Survey} from './streets';
import './corners.css';

type Scene={country:string;city:string;place:string;tag:string;title:string;story:string;
  a:[string,string,string];b:[string,string,string];links:[string,string][]};
const notes:Record<string,Scene>={
  L256:{
    country:'印度',city:'巴雷利',place:'Phoenix United',tag:'同楼分店',title:'两家肯德基',
    story:'同一座商场里，地面层的 2、3 号铺共用一个店号。二层的 S-42 另有店号。两家都注明可以堂食。',
    a:['地面层','2、3 号铺','店号 35089'],b:['二层','S-42 号铺','店号 618996'],
    links:[
      ['地面层门店','https://restaurants.kfc.co.in/kfc-kfc-bareilly-phoenix-mall-restaurants-pilibhit-bypass-road-bareilly-35089/Home'],
      ['二层门店','https://restaurants.kfc.co.in/kfc-kfc-phoenix-bareilly-restaurants-mahanagar-colony-bareilly-618996/Home']
    ]
  },
  L243:{
    country:'意大利',city:'热那亚',place:'Piazza della Vittoria',tag:'街角迁址',title:'只算一家',
    story:'旧址坐标紧贴菲乌梅街的外墙。当地报道说，这家麦当劳搬到了胜利广场。路线沿用原站号，只去新址。',
    a:['旧址','Via Fiume','原定位已停用'],b:['新址','Piazza della Vittoria 12','胜利广场 12 号'],
    links:[
      ['迁址报道','https://www.lavocedigenova.it/2026/12/22/leggi-notizia/argomenti/attualita-4/articolo/mcdonalds-lascia-via-fiume-e-trasloca-in-piazza-della-vittoria-apertura-il-28-dicembre.html'],
      ['新店官网','https://www.mcdonalds.it/ristorante/liguria/genova/genova-vittoria']
    ]
  },
  L4029:{
    country:'乌拉圭',city:'蒙得维的亚',place:'Punta Carretas',tag:'内外两店',title:'各算一站',
    story:'一间临街，另一间在三层美食广场。门牌都是 José Ellauri 350。麦当劳把它们分列为 PCE 和 PCS，商场目录也列出了楼层。',
    a:['临街','商场外侧','门店代码 PCE'],b:['三层','美食广场','门店代码 PCS'],
    links:[
      ['临街门店','https://www.mcdonalds.com.uy/restaurantes/montevideo/punta-carretas-shopping-exterior-pce'],
      ['商场内门店','https://www.mcdonalds.com.uy/restaurantes/montevideo/punta-carretas-plaza-comidas-pcs'],
      ['商场目录','https://www.puntacarretas.com.uy/tiendas/gastronomia/mc-donalds/']
    ]
  },
  L225:{
    country:'日本',city:'东京',place:'氷川台駅前',tag:'跨街迁址',title:'沿用原站号',
    story:'冰川台站前店在 12 月 11 日结束营业，新址的开业报道指向 12 月 24 日。品牌坐标离最近的楼体轮廓约 6 米，地图保留了这段偏差。',
    a:['旧址','冰川台 3-37-8','原定位已停用'],b:['新址','樱台 3-14-18','门店号 70525'],
    links:[['迁址报道','https://www.narimasu.tokyo/?p=65305'],['新店官网','https://map.mcdonalds.co.jp/map/70525']]
  },
  R004:{
    country:'法国',city:'朗尼利斯',place:'Kerosven',tag:'地块估位',title:'入口待核',
    story:'品牌定位偏离了许可地块。地籍图显示原地块已拆分，按相邻关系和面积推算店位。圆圈覆盖原地块，半径 107 米，入口仍待核实。',
    a:['原定位','门店目录','未采用此坐标'],b:['估计位置','AB 151 与 AB 421','场地中心，待核'],
    links:[
      ['建设许可','https://basedespermis.fr/autorisation-pc-0291172500041-2026-06-15'],
      ['法国地籍','https://cadastre.data.gouv.fr/datasets/cadastre-etalab'],
      ['计算过程',REPO+'/tree/main/sources/field/dec_locator26']
    ]
  }
};
const reduce=()=>matchMedia('(prefers-reduced-motion:reduce)').matches;
const letter=(i:number)=>i?'B':'A';

type RowProps={s:Survey;night:boolean;select:(i:number)=>void;focus:number};
function BlockMap({s,night,select,focus}:RowProps){
  const layer=useRef<HTMLCanvasElement>(null), compass=useRef<SVGSVGElement>(null);
  const stack=useRef<HTMLDivElement>(null),tape=useRef<HTMLDivElement>(null),ruler=useRef<HTMLSpanElement>(null);
  const [view,set]=useState({flat:false,angle:bearing(s)});
  const pose=useRef({yaw:bearing(s),tilt:1});
  const [moving,setMoving]=useState(false);
  const [touched,didTurn]=useState(false);
  const drag=useRef<{id:number;x:number;angle:number}|null>(null);
  const scene=notes[s.key],chicken=s.key==='L256';
  const [a,b]=[scene.a,scene.b];
  useLayoutEffect(()=>{
    const canvas=layer.current!;
    let raf=0;
    const old={...pose.current},roll=view.flat?0:view.angle;
    const delta=((roll-old.yaw)%360+540)%360-180;
    const start=performance.now(),goal=view.flat?0:1;
    function draw(now:number){
      const width=canvas.clientWidth,height=canvas.clientHeight;
      if(!width||height<160)return;
      const t=reduce()||moving||(!delta&&old.tilt===goal)?1:Math.min(1,Math.max(0,(now-start)/470));
      const mix=t*t*(3-2*t),yaw=old.yaw+delta*mix,tilt=old.tilt+(goal-old.tilt)*mix;
      pose.current={yaw,tilt};
      const frame=framing(s,width,height,yaw,tilt);
      const ratio=Math.min(devicePixelRatio||1,2.5);
      const w=Math.round(width*ratio),h=Math.round(height*ratio);
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
      const pins=paint(canvas,s,frame,night,ratio,t===1&&!moving);
      for(let i=0;i<2;i++){
        const pin=stack.current!.children[i] as HTMLButtonElement;
        const [east,north]=i?frame.b:frame.a;
        pin.style.left=east+'px';pin.style.top=north+'px';
        // Measure only on the ground. Posts lift badges above the model.
        const room=Math.max(0,north-86);
        pin.style.setProperty('--lift',Math.min(room,north-pins[i][1])+'px');
      }
      const [[x,y],[x2,y2]]=[frame.a,frame.b];
      const tapeStyle=tape.current!.style;
      tapeStyle.left=x+'px';tapeStyle.top=y+'px';
      tapeStyle.width=Math.hypot(x2-x,y2-y)+'px';
      tapeStyle.transform='rotate('+Math.atan2(y2-y,x2-x)+'rad)';
      // Nearby pins get compact badges when looking along a short baseline.
      const compact=Math.abs(x2-x)<(width<450?101:126);
      stack.current!.dataset.tight=String(compact);
      stack.current!.dataset.lead=y<=y2?'a':'b';
      stack.current!.dataset.close=String(Math.abs(y2-y)<100&&compact);
      compass.current!.style.transform='rotate('+Math.atan2(Math.sin(yaw*Math.PI/180),Math.cos(yaw*Math.PI/180)*frame.squash)+'rad)';
      ruler.current!.style.width=frame.bar*frame.scale+'px';
      ruler.current!.textContent=frame.bar+' 米';
      if(t<1)raf=requestAnimationFrame(draw);
    }
    draw(start);
    const watch=new ResizeObserver(()=>{cancelAnimationFrame(raf);draw(performance.now())});
    watch.observe(canvas);
    return ()=>{watch.disconnect();cancelAnimationFrame(raf)};
  },[view,moving,s,night]);
  function turn(deg:number){didTurn(true);set(v=>({flat:false,angle:(v.flat?0:v.angle)+deg}))}
  function key(e:Key<HTMLCanvasElement>){
    if(e.key==='ArrowLeft'||e.key==='ArrowRight')turn(e.key==='ArrowLeft'?-30:30);
    else if(e.key==='Home')set({flat:false,angle:bearing(s)});
    else if(e.key==='Enter')set(v=>({...v,flat:!v.flat}));
    else return;
    e.preventDefault();
  }
  function begin(e:Mouse<HTMLCanvasElement>){
    if(!e.isPrimary||e.button!==0)return;
    drag.current={id:e.pointerId,x:e.clientX,angle:pose.current.yaw};
    e.currentTarget.setPointerCapture(e.pointerId);
  }
  function move(e:Mouse<HTMLCanvasElement>){
    const p=drag.current;
    if(!p||p.id!==e.pointerId)return;
    const dx=e.clientX-p.x;
    if(!moving&&Math.abs(dx)<5)return;
    setMoving(true);didTurn(true);set({flat:false,angle:p.angle+dx*180/e.currentTarget.clientWidth});
  }
  function end(e:Mouse<HTMLCanvasElement>){
    if(drag.current?.id!==e.pointerId)return;
    drag.current=null;setMoving(false);
  }
  return <div className="corner-stage">
    <canvas ref={layer} tabIndex={0} onPointerDown={begin} onPointerMove={move} onLostPointerCapture={end}
      onPointerUp={end} onPointerCancel={end} onKeyDown={key} aria-label={scene.city+'街区。左右键旋转，回车键切换俯视，Home 键复位。'}/>
    <div className="corner-trace" ref={tape}/>
    <div className="corner-posts" ref={stack}>
      {[a,b].map(([name,title],i)=><button key={name} type="button" className="corner-pin" data-held={!s.ids[i]}
        aria-pressed={focus===i} onClick={()=>select(i)} aria-label={letter(i)+' '+name+'，'+title}>
        <span className="pin-enamel">
          {s.ids[i]?<img src={chicken?bucket:burger} alt=""/>:<Compass/>}<b>{name}</b><i>{letter(i)}</i>
        </span>
      </button>)}
    </div>
    <div className="corner-north" aria-hidden="true">
      N<svg ref={compass} viewBox="0 0 30 30" width="30" height="30">
        <path d="M15 1 8.5 17 15 15 21.5 17Z" fill="#db0007"/><path d="M15 29 8.5 17 15 15 21.5 17Z" fill="#2e241b"/>
      </svg>
    </div>
    <ToggleGroup aria-label="街区视角" className="corner-mode" value={[view.flat?'plan':'iso']}
      onValueChange={v=>{if(v[0])set({flat:v[0]==='plan',angle:bearing(s)})}}>
      <Toggle value="iso"><Box/>立体</Toggle><Toggle value="plan"><MapIcon/>俯视</Toggle>
    </ToggleGroup>
    <span className="corner-ruler" data-iso={!view.flat} ref={ruler}/>
    {!touched&&!view.flat&&<span className="corner-hint" aria-hidden>拖动旋转</span>}
    <div className="corner-orbit" role="group" aria-label="旋转地图">
      <button aria-label="向左旋转" onClick={()=>turn(-35)}><RotateCcw/></button>
      <button aria-label="复位街区视角" onClick={()=>set({flat:false,angle:bearing(s)})}><LocateFixed/><span>复位</span></button>
      <button aria-label="向右旋转" onClick={()=>turn(35)}><RotateCw/></button>
    </div>
  </div>
}

type Props={survey:Survey;select:(k:string)=>void;night:boolean;visit:(id:string)=>void};
export function Corners({survey:s,select,night,visit}:Props){
  const scene=notes[s.key],brand=s.key==='L256'?'kfc':'mcd';
  const [chosen,pick]=useState(-1);
  const shell=useRef<HTMLElement>(null);
  useLayoutEffect(()=>{
    const frame=shell.current?.closest('.inside');
    if(frame)frame.scrollTop=0;
  },[s]);
  function focus(i:number){pick(i===chosen?-1:i)}
  return <section ref={shell} className="corner-book" data-brand={brand} aria-label="五个街区的门店对照">
    <ToggleGroup className="corner-index" value={[s.key]} aria-label="选择街区"
      onValueChange={v=>{if(v[0]&&v[0]!==s.key){pick(-1);select(v[0])}}}>
      {surveys.map(({key},i)=><Toggle key={key} value={key} aria-label={notes[key].country+' · '+notes[key].city+' · '+notes[key].tag}>
        <span>0{i+1}</span>{notes[key].country}<small>{notes[key].tag}</small>
      </Toggle>)}
    </ToggleGroup>
    <span role="status" className="corner-announcement">{scene.city}，{s.metres.toFixed(2)} 米，{scene.title}</span>
    <div className="corner-spread" key={s.key}>
      <BlockMap s={s} night={night} select={focus} focus={chosen}/>
      <article>
        <div className="corner-place"><RouteSymbol brand={brand}/><span>{scene.city}<span> · </span>{scene.place}</span></div>
        <h3><strong>{Math.round(s.metres)}</strong><span> 米，</span>{scene.title}</h3>
        <p>{scene.story}</p>
        <div className="corner-address">
          {[scene.a,scene.b].map(([name,title,note],i)=><div key={i} data-held={!s.ids[i]} data-picked={chosen===i}>
            <button className="corner-entry" aria-label={letter(i)+' '+title+'，'+name+'，'+note+'，在图上查看'} aria-pressed={chosen===i} onClick={()=>focus(i)}>
              <b>{letter(i)}</b><span><strong>{title}</strong><small>{name} · {note}</small></span>
            </button>
            {s.ids[i]&&<button className="corner-go" aria-label={'查看'+name+'在双品牌补漏版的站点'}
              onClick={()=>visit(s.ids[i])}>看本站<ArrowRight/></button>}
          </div>)}
        </div>
        <nav aria-label="门店证据">
          {scene.links.map(([name,href])=><a target="_blank" key={name} href={href} rel="noreferrer">{name}<ArrowUpRight/></a>)}
        </nav>
      </article>
    </div>
    <footer><span>两点相距 <b>{s.metres.toFixed(2)} 米</b>，按球面直线计算。楼高和配色示意。</span>
      <span>© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a>
        {s.key==='R004'&&<> · <a href="https://cadastre.data.gouv.fr/datasets/cadastre-etalab" target="_blank" rel="noreferrer">DGFiP · 2026-12</a></>}
        <a className="corner-source" href={REPO+'/tree/main/sources/field/dec_corners'} rel="noreferrer" target="_blank">测绘说明<ArrowUpRight/></a>
      </span>
    </footer>
  </section>
}
