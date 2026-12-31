import {useMemo} from 'react';
import {ArrowUpRight,ChevronRight,Play,Route} from 'lucide-react';
import {fmt,REPO,type Data} from './data';
import {routeFor} from './additions';
import {mexicoFilm,meridaVisit} from './mexico-stops';
import {mexicoSheets} from './door-maps';
import {useShortReel,type ReelMark} from './useShortReel';
import chinese from '../../docs/mx.vtt';
import english from '../../docs/mx.en.vtt';
import spanish from '../../docs/mx.es.vtt';
import './mexico.css';

const short={
  view:'mexico',file:'mx',seconds:24,title:'两家，还是一家？24 秒墨西哥微缩街景',
  captions:[{lang:'zh',label:'简体中文',text:chinese},{lang:'en',label:'English',text:english},
    {lang:'es',label:'Español',text:spanish}]
};
const release=REPO+'/releases/download/'+mexicoFilm.edition+'/one-way-feast-mexico-4k.mp4';
const stories=[
  {id:mexicoFilm.merida[1].id,city:'梅里达',label:'Mérida',how:mexicoFilm.merida.map(p=>p.branch).join(' → '),kind:'leg',count:'两家'},
  {id:'add-9a83db287d504',city:'韦拉克鲁斯',label:'Veracruz',how:'A15、A16 · 1439',kind:'records',count:'暂计一家'}
];

export function mexicoBookmark(q:URLSearchParams):ReelMark{
  const active=q.get('view')===short.view;
  const t=Number(q.get('t')),lang=active?q.get('lang'):'';
  return {t:active&&t>0&&t<short.seconds?t:0,lang:lang&&short.captions.some(c=>c.lang===lang)?lang:'',autoplay:false};
}

export function MexicoLink({open}:{open:()=>void}){
  return <button className="island-link mx-link" onClick={open} aria-label="播放墨西哥 3D 短片，两家，还是一家？24 秒">
    <span><img src="./screen/mx.webp" alt="" width={90} height={51}/></span>
    <b>两家，还是一家？<small><Play fill="currentColor"/>墨西哥 · 00:24</small></b>
    <ChevronRight/>
  </button>;
}

export function Mexico({data,mark,review,go}:{
  data:Data;mark:ReelMark;review:(id:string)=>void;go:(index:number)=>void;
}){
  const {reel,subtitles}=useShortReel(short,mark);
  const visit=useMemo(()=>meridaVisit(routeFor(data,'both','fieldcheck')),[data]);
  return <article className="satara-body">
    <div className="satara-scroll">
      {reel}
      <section className="mx-notes">
        <div className="mx-heading">
          <h3>片中测距 <small>{mexicoFilm.edition}</small></h3><span lang="es">México</span>
        </div>
        <div className="mx-cases">
          {stories.map(({id,city,label,how,count,kind})=>{
            const m=mexicoSheets.get(id)!;
            return <button key={id} className={'mx-'+kind} onClick={()=>review(id)}
              aria-label={'核对'+city+'的两条记录，'+fmt(m.distance,2)+' 米，'+count+'，'+how}>
              <span className="mx-label">{city}<small lang="es">{label}</small><ChevronRight aria-hidden/></span>
              <span className="mx-figure">{fmt(m.distance,2)} <small>米</small><span>{count}</span></span>
              <span className="mx-detail">{how}</span>
            </button>;
          })}
        </div>
        {visit&&<div className="mx-current"><span>梅里达 · 当前联合线</span><strong>{visit.order}</strong></div>}
        <p>片中实线连接当时相邻的两家肯德基。虚线只比较名录坐标，两个铺位只查到一个店号。街景为示意。</p>
      </section>
    </div>
    <footer className="satara-actions">
      {visit&&<button onClick={()=>go(visit.index)} aria-label={'定位当前联合线梅里达第 '+fmt(visit.index+1)+' 站'}>
        <Route/>梅里达<span>路线</span><ChevronRight/></button>}
      {subtitles}
      <a href={release}>下载 4K<span> 短片</span><ArrowUpRight/></a>
    </footer>
  </article>;
}
