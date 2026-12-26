import {useRef, useState} from 'react';
import {ArrowDownToLine, Download, ZoomIn, ZoomOut} from 'lucide-react';
import {type Route, REPO, names} from './data';

const modes:Route[]=['kfc','mcd','both'];
const assets=REPO+'/releases/latest/download/';

export function Plates({which}:{which:Route}){
  const [plate,pick]=useState(which);
  const [zoom,setZoom]=useState(false);
  const area=useRef<HTMLDivElement>(null);
  function change(){
    if(!zoom && area.current){
      const view=area.current;
      requestAnimationFrame(()=>{
        view.scrollTop=(view.scrollHeight-view.clientHeight)/2;
        view.scrollLeft=(view.scrollWidth-view.clientWidth)/2;
      });
    }
    setZoom(!zoom);
  }
  return <>
    <div className="plate-tabs">
      {modes.map(b=><button key={b} data-brand={b} aria-pressed={b===plate} onClick={()=>{pick(b);setZoom(false)}}>{names[b]}</button>)}
      <button onClick={change}>{zoom?<ZoomOut/>:<ZoomIn/>}{zoom?'全图':'放大'}</button>
    </div>
    <div ref={area} className={'print-area'+(zoom?' zoomed':'')}>
      <button onClick={change} aria-label={zoom?'缩小印刷地图':'放大印刷地图'}>
        <img src={'./plates/'+plate+'.jpg'} alt={names[plate]+' · 世界门店路线图与局部放大'}/>
      </button>
    </div>
    <div className="actions">
      <a className="action" href={assets+'one-way-feast-atlas.pdf'}><ArrowDownToLine/>全本图册 · 12 页 PDF</a>
      <a className="soft" href={assets+'feast-plates.zip'}><ArrowDownToLine/>三张印刷地图 · PDF + PNG</a>
      <a className="soft" href={REPO+'/releases/download/v1.2.0/feast-'+plate+'.zip'}><Download/>{names[plate]} · CSV + KMZ</a>
    </div>
    <p className="fine">海报和地球仪文件使用预先求得的访问顺序。自选起点后，点播放器上的“导出”即可下载自定义行程。地图为等面积投影，球面路径仅用于比较距离。</p>
  </>
}
