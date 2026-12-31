import {useEffect,useMemo,useState} from 'react';
import {Input} from '@base-ui/react/input';
import {ArrowUpRight,MapPin,NotebookPen,Search,X} from 'lucide-react';
import {type Data} from './data';
import gates from '../../sources/field/dec_labels/notices.json';
import south from '../../sources/field/dec_labels/south.json';
import {findNotice,nameIndex,type NoticeHit} from './notice-search';

type Props={
  data:Data;
  term:string;
  change:(s:string)=>void;
  showNote:(id:string)=>void;
  locate:(id:string)=>void;
};
const campus='北京京东1号园区';
type Reply={term:string;hits:(NoticeHit&{name:string})[]|null};

export function NoticeLookup({data,term,change,showNote,locate}:Props){
  const index=useMemo(()=>nameIndex(data),[data]);
  const [reply,setReply]=useState<Reply>();
  const value=term.trim();
  useEffect(()=>{
    if(!value)return;
    let current=true;
    findNotice(index,value).then(hits=>{
      if(current)setReply({term:value,hits});
    },()=>{if(current)setReply({term:value,hits:null})});
    return ()=>{current=false};
  },[index,value]);
  const hits=reply?.term===value?reply.hits:undefined;
  return <div className="notice-local">
    <label className="searchbox"><Search aria-hidden="true"/>
      <Input aria-label="按完整店名查公示" type="search" placeholder="城市和店名，如三明新市北路" maxLength={100}
        value={term} onValueChange={change} autoComplete="off" spellCheck={false}/>
      {value&&<button aria-label="清除店名" onClick={()=>change('')}><X/></button>}
    </label>
    <div className="lookup-samples">
      <span>试一试</span>
      {['三明新市北路','上海龙腾大道','昌都茶马广场',campus].map(v=>
        <button key={v} className="soft" aria-pressed={v===value} onClick={()=>change(v)}>{v===campus?'员工餐厅':v}</button>)}
    </div>
    <div role="status" className="lookup-result" aria-atomic="true">
      {!value?<p>输入完整店名，可以省略开头的「麦当劳」和结尾的「餐厅」。</p>:
        hits===null?<p>当前浏览器无法本地检索。请用下方的官网公示，或切换到地区列表。</p>:
        hits===undefined?<p>正在核对店名…</p>:
        hits.length===0?<p>这期公示没有匹配到完整店名。请核对城市、商场或道路的写法，也可以按地区查看官网原文。</p>:
        hits.map(h=><div key={h.url+'-'+h.row} className="lookup-row">
          <div className="lookup-title"><strong>{h.name}</strong><span>{h.city} · 第 {h.page} 页 · 第 {h.row} 行</span></div>
          {h.name.endsWith('（仅限内部员工）')?<small>官网注明仅限内部员工，普通访客无法进店。</small>:
            !h.stop&&<small>已匹配官网公示。这行尚未关联地图点。</small>}
          <div className="lookup-buttons">
            <a href={h.url} target="_blank" rel="noreferrer">官网原文<ArrowUpRight/></a>
            {h.note&&<button className="lookup-proof" onClick={()=>showNote(h.note!)}><NotebookPen/>本站核查</button>}
            {h.city==='广州市'&&gates.some(c=>c.page===h.page&&c.row===h.row)&&
              <button onClick={()=>locate(south.pins[1].id)}><MapPin/>查看南站点群</button>}
            {h.stop&&<button onClick={()=>locate(h.stop!)}><MapPin/>门店详情</button>}
          </div>
          {h.ambiguous&&<small>这行公示包含不同编号的证照链接，仍按一行统计。</small>}
        </div>)}
    </div>
  </div>;
}
