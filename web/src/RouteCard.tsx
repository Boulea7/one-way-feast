import {useEffect,useMemo,useRef,useState} from 'react';
import {Check,Copy,Download,FileArchive,Printer,RefreshCcw,Rotate3d} from 'lucide-react';
import {cardLink,cardName,paintCard,station,stationArea,type CardInput} from './postcard';
import {editionNames,fmt,names} from './data';
import {RouteSymbol} from './RoutePicker';
import './postcard.css';

function place(stop:CardInput['seq'][number]){
  const name=station(stop),area=stationArea(stop);
  return name===stop.country?area:name+'（'+area+'）';
}

export function RouteCard(p:CardInput&{download:()=>void}){
  const {route,version,seq,total,custom,areas}=p;
  const [reverse,turn]=useState(false);
  const [trial,retry]=useState(0);
  // Invalidate the previous image in the same render that changes its filename.
  const request=useMemo(()=>({route,version,seq,total,custom,areas,reverse,trial}),
    [route,version,seq,total,custom,areas,reverse,trial]);
  const [result,finish]=useState<{request:typeof request;src:string|null}>();
  const ready=result?.request===request?result.src:undefined;
  const failed=ready===null;
  const face=reverse?'地球另一面':'起点视角';
  const [copied,copy]=useState<'ok'|'manual'|null>(null);
  const input=useRef<HTMLInputElement>(null);
  const url=cardLink(p);
  useEffect(()=>{
    let active=true,source='';
    async function generate(){
      try{
        const image=await paintCard(request,request.reverse);
        if(!active)return;
        const blob=await new Promise<Blob|null>(done=>image.toBlob(done,'image/png'));
        if(!active)return;
        if(!blob)throw Error('Could not save picture');
        source=URL.createObjectURL(blob);
        finish({request,src:source});
      }catch{if(active)finish({request,src:null})}
    }
    generate();
    return ()=>{active=false;if(source)URL.revokeObjectURL(source)};
  },[request]);
  useEffect(()=>{
    if(copied!=='ok')return;
    const handle=window.setTimeout(()=>copy(null),2200);
    return ()=>window.clearTimeout(handle);
  },[copied]);
  useEffect(()=>{if(copied==='manual')input.current?.select()},[copied]);
  async function copyLink(){
    try{await navigator.clipboard.writeText(url);copy('ok')}
    catch{copy('manual')}
  }
  return <section className="route-card">
    <span className="shape-note" role="status" aria-atomic="true">
      {ready?face+'已生成，可以保存图片。':failed?'图片生成失败，请重新生成。':'正在绘制'+face+'…'}
    </span>
    <figure aria-busy={!ready&&!failed}>
      {ready?<img src={ready} alt={names[route]+'，'+editionNames[version]+(custom?'，自选起点，':'，预设路线，')+face+
        '，'+fmt(seq.length)+' 站，从 '+place(seq[0])+' 到 '+place(seq.at(-1)!)+
        '，共 '+fmt(total)+' 公里。扫码可打开这条路线。'}/>:
        <div>{failed?<button className="soft" onClick={()=>retry(n=>n+1)}><RefreshCcw/>重新生成图片</button>:'正在绘制路线…'}</div>}
    </figure>
    <div className="card-copy">
      <div className="card-meta"><RouteSymbol brand={route}/>{names[route]} · {editionNames[version]}</div>
      <h3>{fmt(seq.length)} 站，<br/>一张单程票。</h3>
      <p>扫一扫，打开{custom?'从 '+station(seq[0])+' 出发的自选行程':'同一版本的完整路线'}。切换地球视角可以看另一面。</p>
      <div className="card-ops">
        <a className="action" href={ready||undefined} aria-disabled={!ready} download={cardName(p,reverse)}><Download/>保存图片</a>
        <button className="soft" aria-disabled={!ready} onClick={()=>{if(ready)turn(!reverse)}}><Rotate3d/>{reverse?'起点视角':'地球另一面'}</button>
        <button className="soft" onClick={copyLink}>{copied==='ok'?<Check/>:<Copy/>}
          <span aria-live="polite">{copied==='ok'?'已复制':'复制链接'}</span></button>
        <button className="soft card-csv" onClick={p.download}><FileArchive/>逐站 CSV · ZIP</button>
      </div>
      {copied==='manual'&&<input ref={input} value={url} aria-label="手动复制完整路线链接" readOnly onClick={e=>e.currentTarget.select()}/>}
      {version==='fieldcheck'&&!custom&&
        <a className="print-sheet" href="./one-way-feast-tickets.pdf" download>
          <Printer/>三张双面路线票 PDF<span>A4 横向 · 短边翻转</span>
        </a>}
      <p className="fine">保存图片为 1200 × 1500 PNG · 本机生成<br/>按球面估算，门店有缺漏，不作导航。</p>
    </div>
  </section>;
}
