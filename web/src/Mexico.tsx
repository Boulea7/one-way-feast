import {useMemo} from 'react';
import {ArrowUpRight,ChevronRight,Play,Route} from 'lucide-react';
import {fmt,REPO,type Data} from './data';
import {routeFor} from './additions';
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
const release=REPO+'/releases/download/v1.8.1/one-way-feast-mexico-4k.mp4';
const stories=[
  {id:'add-a2fa8a247793f',city:'梅里达',label:'Mérida',how:'1129 → 1397',kind:'leg',count:'两家'},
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
  const indices=useMemo(()=>{
    const route=routeFor(data,'both','fieldcheck');
    return ['k-9e349e20ce418',stories[0].id].map(id=>route.findIndex(p=>p.id===id));
  },[data]);
  const adjacent=indices[1]===indices[0]+1;
  return <article className="satara-body">
    <div className="satara-scroll">
      {reel}
      <section className="mx-notes">
        <div className="mx-heading">
          <h3>跟着店号查一遍</h3><span lang="es">México</span>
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
        <p>梅里达的实线连接两个店号。韦拉克鲁斯的虚线只比较名录坐标，两个铺位目前只查到一个店号。街景为示意。</p>
      </section>
    </div>
    <footer className="satara-actions">
      {indices[0]>=0&&<button onClick={()=>go(indices[0])} aria-label={'定位梅里达第 '+fmt(indices[0]+1)+' 站'}>
        <Route/>梅里达<span>{adjacent?'两站':'路线'}</span><ChevronRight/></button>}
      {subtitles}
      <a href={release}>下载 4K<span> 短片</span><ArrowUpRight/></a>
    </footer>
  </article>;
}
