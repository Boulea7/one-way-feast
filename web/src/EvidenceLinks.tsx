import {ArrowUpRight,ChevronDown} from 'lucide-react';
import {type Correction,type Removal} from './data';
import {sourceLinks} from './review';

type Source=ReturnType<typeof sourceLinks>[number];

function Link({href,title,site}:Source){
  return <a href={href} title={site} target="_blank" rel="noreferrer">
    {title}<ArrowUpRight aria-hidden="true"/>
  </a>;
}

export function EvidenceLinks({entry,withSheet=false}:{entry:Correction|Removal;withSheet?:boolean}){
  const [first,...more]=sourceLinks(entry,withSheet);
  const rest=more.filter(l=>!l.sheet),sheets=more.filter(l=>l.sheet);
  const visible=[first,...rest.slice(0,1),...sheets.slice(0,1)];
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
