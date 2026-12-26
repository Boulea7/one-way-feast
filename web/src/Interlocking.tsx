import {useLayoutEffect,useRef,useState,type CSSProperties} from 'react';
import {Switch} from '@base-ui/react/switch';
import {Collapsible} from '@base-ui/react/collapsible';
import {ArrowRight,ArrowUpRight,ChevronDown,CirclePlay,RotateCcw} from 'lucide-react';
import {fmt,REPO} from './data';
import {bySeq,changes,diagram,entry,exit,saved,segment,separation,states,total,tracks,zones,
        type State,type Block,type Zone} from './rail-points';
import './interlocking.css';

type Props={go:(i:number)=>void;watch?:()=>void};
type Car=ReturnType<typeof segment>;

function Rail({path,loop=false}:{path:string;loop?:boolean}){
  return <g className={loop?'rail-loop':'rail-main'}>
    <path d={path} stroke="#03121a" strokeWidth="11"/>
    <path d={path} stroke="currentColor" strokeWidth="13" strokeDasharray="2 6" opacity=".42"/>
    <path d={path} stroke="currentColor" strokeWidth="7"/>
    <path d={path} stroke="#0a202a" strokeWidth="4"/>
    <path d={path} className="rail-spark" strokeLinecap="round" strokeWidth="4" stroke="currentColor"
          pathLength="100" strokeDasharray="3 97"/>
  </g>;
}

type DiagramProps=Pick<Props,'go'>&{state:State;selected:Block;select:(n:Block)=>void;toggle:(bit:number)=>void};

function Schematic({state,selected,select,go,toggle}:DiagramProps){
  const ref=useRef<HTMLDivElement>(null);
  const [width,resize]=useState(660);
  useLayoutEffect(()=>{
    const node=ref.current!;
    const measure=()=>resize(node.clientWidth);
    measure();
    const observer=new ResizeObserver(measure);
    observer.observe(node);
    return ()=>observer.disconnect();
  },[]);
  const {cars,main,wide,loop,start,end,carWidth}=tracks(state,width);
  const ports=[{...start,label:'进',seq:entry},{...end,label:'出',seq:exit}];
  return <div className="rail-stage" data-wide={wide}>
    <div className="rail-controls" role="group" aria-label="两地道岔">
      {zones.map(z=><Signal key={z.id} zone={z} wide={wide} on={!!(state.mask&z.bit)} change={()=>toggle(z.bit)}/>)}
    </div>
    <div className="rail-graph" ref={ref} role="group" aria-label="沿途八段，选择字母查看站序">
      <svg className="rail-track" fill="none" aria-hidden="true">
        <g key={state.mask}>
          <Rail path={main}/>
          {loop&&<Rail path={loop} loop/>}
          {cars.map((c,i)=>{
            const next=cars[i+1];
            if(c.pitch-carWidth<12||c.y!==next?.y)return null;
            return <path key={c.name} transform={'translate('+((c.x+next.x)/2)+' '+c.y+') scale('+(next.x>c.x?1:-1)+' 1)'}
              d="M-5 -6 5 0 -5 6 -2 0Z" fill={c.detached?'#ff8675':'#ffe18f'} stroke="#0b2333" strokeWidth="1"/>;
          })}
          {!loop&&<path d={'M'+(width-start.x-6)+' 76l6 10 6-10-6 2Z'} fill="#ffe18f"/>}
          {loop&&!state.valid&&<path d={'M'+(width/2+4)+(wide?' 91':' 154')+'l-10 6 10 6-2-6Z'} fill="#ff8675"/>}
        </g>
      </svg>
      {ports.map(({x,y,label,seq})=>
        <button type="button" key={label} className="rail-port" style={{left:x,top:y}}
            aria-label={'查看补站版第 '+seq+' 站，'+bySeq.get(seq)!.city} onClick={()=>go(seq-1)}>
          {label}<small>#{seq}</small>
        </button>)}
      {cars.map(c=><button key={c.name} className="rail-car" type="button"
          data-loop={c.detached} data-name={c.name} aria-pressed={selected===c.name}
          style={{left:c.x,top:c.y,width:Math.min(c.pitch,carWidth+14),'--car':carWidth+'px'} as CSSProperties}
          aria-label={describe(c)} onClick={()=>select(c.name)}>
          <span aria-hidden="true"><b>{c.reversed?c.name.toLowerCase():c.name}</b><small>{c.count} 站</small></span>
          {c.reversed&&<i aria-hidden="true">逆</i>}
        </button>)}
      {loop&&<span aria-hidden="true" className="rail-break" key={state.mask}>
        {!state.valid?state.detached_cycles[0]+' 站独立成环':!state.mask?'独立环 · 0 站':
          <b>{zones.map(({id})=>fmt(changes[id].old_km-changes[id].new_km,2)).join(' + ')} = {fmt(saved,2)} km</b>}
      </span>}
    </div>
  </div>;
}

function describe(c:Car){
  return [c.detached?'独立环':'主线',c.name+' 段',c.count+' 站',c.reversed?'逆序':'原序',
    '第 '+c.start+' 站'+(c.end!==c.start?'至第 '+c.end+' 站':'')].join('，');
}

function Signal({zone,on,change,wide}:{zone:typeof zones[number];on:boolean;change:()=>void;wide:boolean}){
  const {remove}=changes[zone.id];
  const drag=useRef<{id:number;start:number;span:number;moved:boolean}|null>(null);
  const ignoreClick=useRef(false);
  // Keep native switch activation for a tap or a key. Dragging the track snaps at its midpoint.
  function preview(event:React.PointerEvent<HTMLSpanElement>){
    const d=drag.current;
    if(!d||event.pointerId!==d.id)return;
    const offset=(wide?-event.clientY:event.clientX)-d.start;
    if(!d.moved&&Math.abs(offset)<4)return;
    d.moved=true;
    const shift=Math.max(0,Math.min(d.span,(on?d.span:0)+offset));
    event.currentTarget.dataset.dragging='';
    event.currentTarget.style.setProperty('--rail-position',(wide?d.span-shift+14:shift+18)+'px');
    return shift>d.span/2;
  }
  function release(event:React.PointerEvent<HTMLSpanElement>){
    if(drag.current?.id!==event.pointerId)return;
    delete event.currentTarget.dataset.dragging;
    event.currentTarget.style.removeProperty('--rail-position');
    drag.current=null;
  }
  return <Switch.Root className="rail-switch" data-zone={zone.id} checked={on} onCheckedChange={change}
      nativeButton render={<button type="button"/>} aria-label={zone.label+'侧换线，'+zone.name+'，替换 '+remove.length+' 条连线'}
      onPointerDownCapture={()=>{ignoreClick.current=false}}
      onClickCapture={e=>{if(ignoreClick.current&&e.detail){e.preventDefault();e.stopPropagation()}}}
      onKeyDown={e=>{
        const activate=e.key==='ArrowRight'||e.key==='ArrowUp';
        if(activate||e.key==='ArrowLeft'||e.key==='ArrowDown'){
          e.preventDefault();
          if(activate!==on)change();
        }
      }}>
    <span className="rail-channel" aria-hidden="true"
          onPointerDown={e=>{
            if(!e.isPrimary||e.button!==0)return;
            e.currentTarget.setPointerCapture(e.pointerId);
            const span=wide?e.currentTarget.clientHeight-28:e.currentTarget.clientWidth-36;
            drag.current={id:e.pointerId,start:wide?-e.clientY:e.clientX,span,moved:false};
          }}
          onPointerMove={e=>{preview(e)}}
          onLostPointerCapture={release}
          onPointerUp={e=>{
            const result=preview(e);
            release(e);
            if(result!==undefined){
              ignoreClick.current=true;
              if(result!==on)change();
            }
          }}>
      <Switch.Thumb className="rail-grip"/>
    </span>
    <span className="rail-tag"><span>{zone.label}侧 <em>{zone.id.replace('_',' · ')}</em></span>
      <small>{on?'已换':'原线'} · {remove.length} 条</small></span>
  </Switch.Root>;
}

function Inspector({car,go}:{car:Car;go:Props['go']}){
  const {start,end,name,count,reversed,detached}=car;
  return <div className="rail-inspector" role="group" aria-label="补站版原站序">
    <div className="rail-chosen" aria-live="polite" aria-atomic="true"><span data-loop={detached}>{reversed?name.toLowerCase():name}</span>
      <div><b>{detached?'独立环':'主线'} · {count} 站</b>
        <small>{start===end?'单站':reversed?'区段逆序':'区段原序'}</small>
      </div>
    </div>
    <div className="rail-cities">
      {(start===end?[start]:[start,end]).map((seq,i)=>{
        const p=bySeq.get(seq)!;
        return <button key={seq} type="button" onClick={()=>go(seq-1)}
            aria-label={'查看补站版第 '+seq+' 站，'+p.city+'，'+p.region}>
          {i===1&&<ArrowRight aria-hidden="true"/>}
          <span><b>{p.city}</b><small>#{seq} · {p.region} <ArrowUpRight aria-hidden="true"/></small></span>
        </button>;
      })}
    </div>
  </div>;
}

// Positions keyed by station number keep labels away from both sets of connections.
const leftLabels=new Set([1949,2173,2174,1377,1379,1383,2097]);
function PanelMap({zone,on,toggle}:{zone:typeof zones[number];on:boolean;toggle:()=>void}){
  const {coords,original,replacement}=diagram(zone.id);
  const {old_km,new_km}=changes[zone.id];
  return <figure className="rail-local">
    <figcaption><b>{zone.name}</b><span>{on?'换线后':'原线'} {fmt(on?new_km:old_km,2)} km</span></figcaption>
    <svg viewBox="0 0 320 168" role="img" aria-label={zone.name+' '+coords.length+' 个点，实线是当前连接，虚线是另一方案'}>
      <g fill="none" strokeWidth="2" strokeLinecap="round">
        <path d={on?original:replacement} stroke="#9cb3c3" strokeDasharray="4 5"/>
        <path d={on?replacement:original} stroke={on?'#87eee2':'#fcd997'} strokeWidth="3"/>
      </g>
      {coords.map(({x,y,seq,city})=>{
        const dir=leftLabels.has(seq)?-1:seq===1943||seq===1950?0:1;
        const nearest=seq===1963||seq===1377;
        return <g key={seq} transform={'translate('+x+' '+y+')'} fill={nearest?'#ffcb73':'#e7f6fa'}>
          <title>#{seq} {city}</title>
          {nearest&&<circle r="9" fillOpacity=".28"/>}
          <circle r={nearest?5.5:4.5} stroke="#0c2435" strokeWidth="2"/>
          <text x={10*dir} y={seq===1943?20:seq===1950?-10:4}
                textAnchor={dir===0?'middle':dir<0?'end':'start'}>#{seq}</text>
        </g>;
      })}
    </svg>
    <button type="button" aria-pressed={on} aria-label={zone.label+'侧地图换线'} onClick={toggle}>
      {on?'恢复':'换掉'}{zone.label}侧 {changes[zone.id].remove.length} 条连接
      <span>{on?'已缩短':'可缩短'} {fmt(old_km-new_km,2)} km</span>
    </button>
  </figure>;
}

function report(state:State){
  if(!state.mask)return '拨动开关，重排中间 '+(exit-entry-1)+' 站。怎样让全程更短，又不漏一站？';
  if(state.valid)return <>两处一起换线，G、E 两段反向。全线接通，<b>少走 {fmt(saved,2)} 公里</b>。</>;
  const side=zones.find(z=>z.bit===state.mask)!;
  return '只改'+side.label+'侧，'+state.paths[1].toUpperCase().split('').join('、')+' 自成一圈。沿主线走会漏掉 '+state.detached_cycles[0]+' 站。';
}

export function Interlocking({go,watch}:Props){
  const [mask,setMask]=useState(0);
  const toggle=(bit:number)=>setMask(m=>m^bit);
  const notes=useRef<HTMLButtonElement>(null);
  const [selected,select]=useState<Block>('F');
  const state=states[mask];
  const row=state.paths.find(s=>s.toUpperCase().includes(selected))!;
  const car=segment(row[row.toUpperCase().indexOf(selected)],row!==state.paths[0]);
  return <section className="rail">
    <div className="rail-opening">
      <span>肯德基 · 补站版</span>
      <button className="rail-reset" type="button" onClick={()=>{setMask(0);select('F')}} aria-label="复位道岔"><RotateCcw aria-hidden="true"/>复位</button>
      {watch&&<button type="button" onClick={watch}><CirclePlay aria-hidden="true"/>看《两处换线》</button>}
    </div>
    <div className="rail-deck" data-valid={state.valid}>
      <div className="rail-reading" role="status" aria-atomic="true">
        <div className="rail-readout">
          <span><i aria-hidden="true"/>{state.valid?'全线接通':'主线可达'}</span>
          <b>{fmt(state.open_stops)} <small>站</small></b>
          <span className="rail-distance" key={mask}>
            {state.valid?<>{fmt(state.edge_sum_km,2)} <small>km</small></>:
              <>{fmt(state.detached_cycles[0])} <small>站脱离</small></>}
          </span>
        </div>
        <div className="rail-message">{report(state)}</div>
      </div>
      <Schematic state={state} selected={selected} select={select} go={go} toggle={toggle}/>
    </div>
    <div className="rail-helper">点字母看站序，点地名定位。<span>小写表示逆序。</span></div>
    <Inspector car={car} go={go}/>
    <Collapsible.Root className="rail-notes" onOpenChange={open=>{
        if(open)requestAnimationFrame(()=>notes.current?.scrollIntoView({block:'start'}));
    }}>
      <Collapsible.Trigger ref={notes}>相隔 {fmt(separation,2)} 公里，怎么一起换线？<ChevronDown aria-hidden="true"/></Collapsible.Trigger>
      <Collapsible.Panel>
        <p>九条连接分布在美国两地。金点标出相距最近的两站，南边是 {bySeq.get(1963)!.city}，北边是 {bySeq.get(1377)!.city}。实线是当前走法，虚线是另一种接法。</p>
        <div className="rail-maps">{zones.map(z=><PanelMap key={z.id} zone={z} on={!!(mask&z.bit)} toggle={()=>toggle(z.bit)}/>)}</div>
        <p className="fine">北向上，比例不同，编号沿用补站版站序。各图只统计换线涉及的连接，里程分别保留两位小数。© <a target="_blank" rel="noreferrer" href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ODbL 1.0</p>
        <p className="rail-outcome">{mask?report(state):"两地还保留原线。试试下面的思路，或点地图下的按钮换线。"}</p>
        <p>两个区域之间原本就有长区段相连。比如 F 段从南侧到北侧，共 {segment('F',false).count} 站。只换一地，部分区段的首尾会接成圈。两地一起改，才能把圈接回主线。</p>
        <p>字母代表原路线第 {fmt(entry+1)} 至 {fmt(exit-1)} 站之间的八个连续区段。其余站点保持原序。这个例子只比较 {fmt(total)} 个点的四种接法，按球面距离计算，无法证明全球最短。道岔用来演示连接关系，不代表真实铁路。</p>
        <p className="fine"><a href={REPO+'/blob/main/solver/path/RELAY.md'} target="_blank" rel="noreferrer">查看九条改线与复算方法 ↗</a></p>
      </Collapsible.Panel>
    </Collapsible.Root>
  </section>;
}
