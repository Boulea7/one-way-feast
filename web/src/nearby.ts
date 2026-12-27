import type {Data,Stop} from './data';
import {routeFor} from './additions';

// Generic brand names cannot distinguish two outlets in the same city.
export function shopLabel({name,address,id}:Pick<Stop,'name'|'address'|'id'>){
  // The brand is shown separately. Lead with the branch in narrow selectors.
  const label=name.trim().replace(/^(?:KFC|McDonald[’']?s|肯德基|麦当劳|麥當勞)(?:\s*·\s*|\s+(?=\S))/i,'');
  const generic=/^(?:KFC(?: Bangladesh)?|McDonald[’']?s(?: India)?|肯德基|麦当劳|麥當勞|دجاج كنتاكي|ماكدونالدز)$/i;
  return label&&!generic.test(name.trim())&&!generic.test(label)?label:address.trim()||id;
}

// Always measure against the preceding edition. A second new restaurant
// must not accidentally become the first restaurant's historic neighbour.
export function nearbyCases(data:Data){
  const {changes,comparisons}=data.editions.fieldcheck;
  const candidates=new Map(changes.map(row=>[row.id,row]));
  const wanted=new Set(comparisons.map(([,old])=>old));
  const prior=new Map(routeFor(data,'both','revised').filter(s=>wanted.has(s.id)).map(s=>[s.id,s]));
  return comparisons.map(([id,peer,km])=>{
    const entry=candidates.get(id),other=prior.get(peer);
    if(!entry||!other||other.brand!==entry.brand||entry.action!=='add'||!(km>0))
      throw Error('Invalid locator comparison '+id);
    return {entry,other,km};
  }).sort((a,b)=>a.km-b.km||a.entry.id.localeCompare(b.entry.id));
}

export const within=(km:number,metres:number)=>km<=metres/1000;
