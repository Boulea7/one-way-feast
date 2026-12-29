import {ArrowUpRight,ChevronDown} from 'lucide-react';
import {type Correction,type Removal} from './data';
import {sourceLinks} from './review';

type Source=ReturnType<typeof sourceLinks>[number];

function Link({href,title,site}:Source){
  return <a href={href} title={site} target="_blank" rel="noreferrer">
    {title}<ArrowUpRight aria-hidden="true"/>
  </a>;
}

export function EvidenceLinks({entry,withSheet=false,branch}:{entry:Correction|Removal;withSheet?:boolean;branch?:string}){
  const sources=sourceLinks(entry,withSheet);
  if(branch==='1397'){
    const href='https://web.didiglobal.com/mx/food/merida-yuc/categoria/pollo-alitas/';
    if(!sources.some(l=>l.href===href))sources.unshift({href,site:'web.didiglobal.com',title:'1129、1397 店目录',sheet:false});
  }
  if(branch==='1439'){
    const receipt=sources.findIndex(l=>l.site==='repositorio.veracruz.gob.mx');
    if(receipt>0)sources.unshift(...sources.splice(receipt,1));
  }
  const [first,...more]=sources;
  const rest=more.filter(l=>!l.sheet),sheets=more.filter(l=>l.sheet);
  const visible=branch==='1397'?sources.slice(0,3):[first,...rest.slice(0,1),...sheets.slice(0,1)];
  const folded=more.filter(l=>!visible.includes(l));
  const compact=folded.length>=2;
  return <section className="rv-evidence" aria-label="核查来源">
    <div className="rv-links">
      {(compact?visible:[first,...more]).map(l=><Link key={l.href} {...l}/>)}
    </div>
    {compact&&<details key={entry.id}>
      <summary>另有 {folded.length} 份资料<ChevronDown aria-hidden="true"/></summary>
      <div className="rv-links">{folded.map(l=><Link key={l.href} {...l}/>)}</div>
    </details>}
  </section>
}
