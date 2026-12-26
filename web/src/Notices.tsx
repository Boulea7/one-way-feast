import {useState} from 'react';
import {ArrowLeft,ArrowUpRight,FileText,Search} from 'lucide-react';
import {type Data,fmt,REPO} from './data';
import audit from '../../sources/cn/disclosures.json';
import './notices.css';

export function Notices({data,back}:{data:Data;back:()=>void}){
  const [query,setQuery]=useState('');
  const rows=data.notices.filter(([name])=>name.includes(query.trim()));
  const sum=rows.reduce((n,r)=>n+r[1],0);
  const limit=data.notices[0][1];
  return <div className="notice-page">
    <div className="kicker">中国内地　/　{audit.dates_utc[0]}</div>
    <p className="lead">逐页核对了<a href={audit.source} target="_blank" rel="noreferrer">麦当劳官网</a>列出的 {fmt(audit.cities)} 个城市或地区。点选一行，可查看当地的公示原文。</p>
    <div className="notice-head">
      <div>公示条数<strong>{fmt(audit.rows)}</strong></div>
      <div>查阅页数<strong>{fmt(audit.pages)}</strong></div>
      <div>不同名称<strong>{fmt(audit.names)}</strong></div>
    </div>
    <p className="fine">{fmt(audit.ambiguous)} 行出现多个不同证照链接编号。公示条数与开业店数可能不同，目录也缺少门店坐标。这批统计单列，未加入路线。</p>
    <label className="searchbox"><Search/><input aria-label="搜索公示地区" value={query} placeholder="输入地区，如上海、北京、成都" onChange={e=>setQuery(e.target.value)} type="search"/></label>
    <div className="notice-menu" role="status"><span>{rows.length} 个地区 · {fmt(sum)} 条公示</span><span>按条数降序</span></div>
    <div className="notice-index">
      {rows.map(([name,n,pages,ambiguous,url])=><a href={url} target="_blank" rel="noreferrer" key={name} title={name+' · 其中 '+ambiguous+' 条有多个链接编号'}>
        <div>{name}<small>{fmt(pages)} 页</small></div>
        <div className="notice-track"><i style={{width:n/limit*100+'%'}}/></div>
        <b>{fmt(n)}</b><ArrowUpRight/>
      </a>)}
      {!rows.length&&<p>没有匹配项。可试试地名的前两个字。</p>}
    </div>
    <div className="actions"><button className="soft" onClick={back}><ArrowLeft/>全球对照</button>
      <a className="soft" href={REPO+'/tree/main/sources/cn'} target="_blank" rel="noreferrer"><FileText/>公示表和核对方法</a>
    </div>
  </div>;
}
