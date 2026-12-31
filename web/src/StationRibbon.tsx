import {type Stop,fmt,names,locationName} from './data';
import {RouteSymbol} from './RoutePicker';
import {segment} from './segment';

type Props={seq:Stop[];at:number;go:(i:number)=>void};

// Slide along the actual itinerary, including custom departures. Neither
// end wraps. A smaller window is always a subset of the five displayed stops.
export function stationWindow(length:number,at:number,count:number){
  const width=Math.min(count,length);
  const start=Math.max(0,Math.min(at-Math.floor(width/2),length-width));
  return Array.from({length:width},(_,j)=>start+j);
}

export function StationRibbon({seq,at,go}:Props){
  if(seq.length<2)return null;
  const stops=stationWindow(seq.length,at,5);
  const compact=stationWindow(seq.length,at,3);
  return <nav className="station-ribbon" aria-label="按路线站序跳转">
    <div className="sr-heading">
      <b>点站号跳转</b>
      <span>球面距离 · 间距不按比例</span>
    </div>
    <ol role="list">
      {stops.map(i=>{
        const stop=seq[i],current=i===at;
        const leg=i>stops[0]?segment(seq[i-1],stop):null;
        const station='第 '+fmt(i+1)+' 站';
        const title=station+'，'+names[stop.brand]+'，'+locationName(stop);
        const name=title+(stop.branch?'，'+stop.branch.name:'')+(stop.address?'，'+stop.address:'')+
          (leg?'，距第 '+fmt(i)+' 站'+(leg.shared?'为 0 米，共用坐标':' '+leg.label):'');
        const mark=<><RouteSymbol brand={stop.brand}/><span className="sr-number">{fmt(i+1)}</span></>;
        return <li key={stop.id} className={compact.includes(i)?'sr-inner':'sr-outer'}>
          {leg&&<div aria-hidden="true" data-brand={stop.brand}
            className={'sr-segment'+(leg.shared?' sr-shared':leg.km<1?' sr-short':'')}>
            <span>{leg.text}</span>
          </div>}
          {current?<span className="sr-stop" role="img" aria-current="step" aria-label={'本站，'+name}>{mark}</span>:
            <button className="sr-stop" type="button" onClick={()=>go(i)} title={title} aria-label={'前往'+name}>{mark}</button>}
        </li>;
      })}
    </ol>
  </nav>;
}
