import {useRef, useState, type MouseEvent} from 'react';
import {BookOpen, Download, Files, MapPinned, ZoomIn, ZoomOut} from 'lucide-react';
import {type Data, type Route, REPO, fmt, names} from './data';
import {RoutePicker} from './RoutePicker';

const assets=REPO+'/releases/latest/download/';

export function Plates({data,which}:{data:Data;which:Route}){
  const [plate,pick]=useState(which);
  const {stops,distance_km}=data.editions.stats.film.routes[plate];
  const [zoom,setZoom]=useState(false);
  const area=useRef<HTMLDivElement>(null);
  function change(event?:MouseEvent<HTMLButtonElement>){
    if(!zoom&&area.current){
      const view=area.current;
      // The poster is contained inside a shorter viewport on landscape screens.
      const img=view.querySelector('img')!;
      const rect=img.getBoundingClientRect();
      const ratio=img.naturalWidth/img.naturalHeight;
      const width=Math.min(rect.width,rect.height*ratio);
      const height=Math.min(rect.height,rect.width/ratio);
      const x=event?.detail&&width?(event.clientX-rect.left-rect.width/2)/width+.5:.5;
      const y=event?.detail&&height?(event.clientY-rect.top-rect.height/2)/height+.5:.5;
      requestAnimationFrame(()=>{
        view.scrollTop=y*view.scrollHeight-view.clientHeight/2;
        view.scrollLeft=x*view.scrollWidth-view.clientWidth/2;
      });
    }
    setZoom(!zoom);
  }
  return <>
    <div className="plate-tools">
      <RoutePicker which={plate} label="选择印刷地图" onChoose={b=>{pick(b);setZoom(false)}}/>
      <button className="plate-zoom" onClick={()=>change()} aria-label={zoom?'查看全图':'放大地图'}>
        {zoom?<ZoomOut/>:<ZoomIn/>}<span>{zoom?'全图':'放大'}</span>
      </button>
    </div>
    <div ref={area} className={'print-area'+(zoom?' zoomed':'')}>
      <button onClick={change} aria-label={(zoom?'缩小':'放大')+names[plate]+'印刷地图'}>
        <img src={'./plates/'+plate+'.jpg'} alt={names[plate]+' · 世界门店路线图与局部放大'}/>
      </button>
    </div>
    <div className="plate-caption" aria-live="polite">
      <b>影片版 · {fmt(stops)} 站 · {fmt(distance_km)} 公里</b>
      <span>{zoom?'滚动查看细节，点击还原':'点击地图放大局部'}</span>
    </div>
    <div className="plate-files">
      <a href={assets+'one-way-feast-atlas.pdf'}><BookOpen/><span>全本图册<small>12 页 PDF</small></span><Download/></a>
      <a href={assets+'feast-plates.zip'}><Files/><span>三张印刷地图<small>PDF + PNG</small></span><Download/></a>
      <a href={REPO+'/releases/download/v1.4.0/feast-'+plate+'.zip'}><MapPinned/><span>{names[plate]}<small>五版 CSV + KMZ</small></span><Download/></a>
    </div>
    <p className="fine"><a href={REPO+'/releases/download/v1.7.1/feast-routes.zip'}>下载补漏版三条路线 · CSV、KML 和 GPX</a>。图册与海报采用等面积投影。自选起点后，可在首页导出重排后的行程。</p>
  </>
}
