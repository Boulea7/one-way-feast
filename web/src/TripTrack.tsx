import { Tooltip } from '@base-ui/react/tooltip';
import { Popover } from '@base-ui/react/popover';
import { Input } from '@base-ui/react/input';
import { ArrowRight, ChevronDown, X } from 'lucide-react';
import { memo, useCallback, useId, useLayoutEffect, useMemo, useRef, useState, type PointerEvent } from 'react';
import { type Stop, fmt, locationName, names } from './data';
import { RouteSymbol } from './RoutePicker';
import { columnsFor, histogram, stopAt, readStation, stationDigits } from './histogram';
import './station-jump.css';

type Props={acc:Float64Array;seq:Stop[];at:number;seek:(index:number)=>void;onOpen?:()=>void};

// coss/ui Popover and Input adapted to the compact trip counter (MIT, web/licenses/coss.txt).
function StationJump({acc,seq,at,seek,onOpen}:Props){
  const [open,setOpen]=useState(false);
  const [query,setQuery]=useState('');
  const field=useRef<HTMLInputElement>(null);
  const trigger=useRef<HTMLButtonElement>(null);
  const anchor=useCallback(()=>trigger.current?.closest('.deck')??trigger.current,[]);
  const hint=useId(), result=useId();
  const n=seq.length;
  const index=readStation(query,n);
  const stop=index===null?null:seq[index];
  const invalid=index===null&&!!query.trim();
  useLayoutEffect(()=>setOpen(false),[seq]);
  return <Popover.Root open={open} modal={false} onOpenChange={next=>{
    if(next){onOpen?.();setQuery(String(at+1))}
    setOpen(next);
  }}>
    <Popover.Trigger ref={trigger} className="station-cue" title="输入站号跳转"
      aria-label={'跳转到指定站，当前第 '+fmt(at+1)+' 站，共 '+fmt(n)+' 站'}>
      <span><span className="track-current">第 </span><strong>{fmt(at+1)}</strong><span className="track-total"> / {fmt(n)}</span> 站</span>
      <ChevronDown aria-hidden/>
    </Popover.Trigger>
    <Popover.Portal>
      <Popover.Positioner anchor={anchor} side="top" sideOffset={9} collisionPadding={12} positionMethod="fixed"
        sticky collisionAvoidance={{side:'shift',align:'shift'}} className="station-anchor">
        <Popover.Popup className="station-jump" initialFocus={field} data-slot="station-jump">
          <header>
            <Popover.Title>跳到第几站？</Popover.Title>
            <span id={hint}>共 {fmt(n)} 站</span>
            <Popover.Close aria-label="关闭站号跳转"><X aria-hidden/></Popover.Close>
          </header>
          <form onSubmit={event=>{
            event.preventDefault();
            if(index===null){field.current?.focus();return}
            setOpen(false);seek(index);
          }}>
            <Input ref={field} aria-label="站号" placeholder="输入站号" inputMode="numeric" enterKeyHint="go"
              autoComplete="off" value={query} onValueChange={raw=>setQuery(stationDigits(raw))} aria-describedby={hint+' '+result}
              aria-invalid={invalid} onFocus={event=>event.currentTarget.select()}/>
            <button type="submit" disabled={index===null}>跳转<ArrowRight aria-hidden/></button>
          </form>
          <div className="station-preview" id={result} role="status" aria-atomic="true">
            {stop&&index!==null?<><strong title={locationName(stop)}>{locationName(stop)}</strong>
              <span><RouteSymbol brand={stop.brand}/>{names[stop.brand]}
                <span>累计 {fmt(acc[index],acc[index]>0&&acc[index]<10?2:0)} km</span>
              </span></>:<span className="station-prompt">请输入 1 到 {fmt(n)} 之间的整数</span>}
          </div>
        </Popover.Popup>
      </Popover.Positioner>
    </Popover.Portal>
  </Popover.Root>;
}

const Bars=memo(function Bars({heights,done}:{heights:number[];done:number}){
  return <div className="ticks" aria-hidden="true">
    {heights.map((height,i)=><i key={i} style={{height:height+'%'}} className={i<done?'done':''}/>)}
  </div>;
});

// A column can contain hundreds of stops. The tooltip describes only the
// incoming leg of the selected stop, never the tallest leg in the column.
export function legLabel(acc:Float64Array,index:number){
  if(index===0)return '路线起点';
  const km=acc[index]-acc[index-1];
  if(km===0)return '同一坐标 · 0 米';
  if(km<.001)return '本段不足 1 米';
  return '本段 '+(km<1?fmt(km*1000)+' 米':fmt(km,km<10?2:1)+' 公里');
}

export function TripTrack({acc,seq,at,seek,onOpen}:Props){
  const track=useRef<HTMLDivElement>(null);
  // In the two-row deck, keep the tooltip above the controls and current stop.
  const clearance=useCallback(()=>{
    const bar=track.current, deck=bar?.closest('.deck');
    return bar&&deck?bar.getBoundingClientRect().top-deck.getBoundingClientRect().top+8:36;
  },[]);
  const id=useId();
  const [width,setWidth]=useState(0);
  const [preview,setPreview]=useState<number|'current'|null>(null);
  useLayoutEffect(()=>{
    const el=track.current!;
    setWidth(el.getBoundingClientRect().width);
    const observer=new ResizeObserver(([entry])=>setWidth(entry.contentRect.width));
    observer.observe(el);
    return ()=>observer.disconnect();
  },[]);
  const columns=columnsFor(width);
  const heights=useMemo(()=>{
    const values=histogram(acc,columns).map(Math.log1p);
    const high=Math.max(...values,1);
    return values.map(value=>8+92*(value/high)**2);
  },[acc,columns]);

  const n=seq.length, last=Math.max(1,n-1);
  const km=fmt(acc[at],acc[at]>0&&acc[at]<10?2:0);
  const index=typeof preview==='number'?Math.min(preview,n-1):at;
  const stop=seq[index], current=seq[at];
  const leg=legLabel(acc,at);
  const offset=(index/last-.5)*width;
  function hover(event:PointerEvent<HTMLInputElement>){
    if(event.pointerType==='touch'||event.buttons)return;
    const rect=event.currentTarget.getBoundingClientRect();
    setPreview(stopAt(event.clientX-rect.left,rect.width,n));
  }

  return <div className="odometer">
    <div className="reading">
      <StationJump acc={acc} seq={seq} at={at} seek={seek} onOpen={()=>{setPreview(null);onOpen?.()}}/>
      <span><span className="track-prefix">累计 </span>{km}<span className="track-unit"> km</span></span>
    </div>
    <div className="terrain" ref={track}>
      <Bars heights={heights} done={Math.ceil(at/last*heights.length)}/>
      <div className="hair" data-place={current.brand} style={{left:100*at/last+'%'}}/>
      {preview!==null&&index!==at&&<div className="track-guide" style={{left:100*index/last+'%'}}/>}
      {/* coss/ui tooltip (MIT, web/licenses/coss.txt), anchored to the preview station. */}
      <Tooltip.Root open={preview!==null} triggerId={id} disableHoverablePopup
        onOpenChange={(_,event)=>{
          if(event.reason==='escape-key'||event.reason==='outside-press')setPreview(null);
        }}>
        <Tooltip.Trigger id={id} delay={0} closeOnClick={false} data-slot="tooltip-trigger"
          render={<input type="range" min="1" max={n} value={at+1} aria-label="选择路线站点"
            aria-valuetext={'第 '+fmt(at+1)+' 站，共 '+fmt(n)+' 站，'+names[current.brand]+'，'+locationName(current)+'，'+leg+'，累计 '+km+' 公里'}
            onPointerEnter={hover} onPointerMove={hover}
            onPointerDown={()=>setPreview('current')}
            onPointerLeave={e=>{if(!e.buttons)setPreview(null)}}
            onPointerUp={e=>{if(e.pointerType==='touch'||!e.currentTarget.matches(':hover'))setPreview(null)}}
            onPointerCancel={()=>setPreview(null)}
            onFocus={()=>setPreview('current')} onBlur={()=>setPreview(null)}
            onChange={e=>{setPreview('current');seek(e.currentTarget.valueAsNumber-1)}}
          />}/>
        <Tooltip.Portal>
          <Tooltip.Positioner side="top" sideOffset={clearance} alignOffset={offset} collisionPadding={10}
            className="hint-anchor" data-slot="tooltip-positioner">
            <Tooltip.Popup className="hint-bubble track-tip" data-slot="tooltip-popup">
              <Tooltip.Viewport data-slot="tooltip-viewport">
                <span className="track-station">
                  <RouteSymbol brand={stop.brand}/>{names[stop.brand]} · 第 {fmt(index+1)} 站
                  <b>{index===at?leg:legLabel(acc,index)}</b>
                </span>
                <strong>{locationName(stop)}</strong>
                {index>0&&<span className="track-from">上一站 · {locationName(seq[index-1])}</span>}
              </Tooltip.Viewport>
            </Tooltip.Popup>
          </Tooltip.Positioner>
        </Tooltip.Portal>
      </Tooltip.Root>
    </div>
  </div>;
}
