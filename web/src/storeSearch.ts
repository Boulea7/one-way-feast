import {normalize,type Stop} from './data';

export const pageSize=40;

export function pageFor(matches:number[],selected:number|null){
  const index=selected===null?0:matches.indexOf(selected);
  return 1+Math.floor(Math.max(0,index)/pageSize);
}

// Results use zero-based route indices. Only #<number> denotes a station,
// so bare numbers still match addresses and store references.
export function findStops(seq:Stop[],origin:number,term:string):number[]{
  const query=normalize(term).trim().replace(/\s+/g,' ');
  if(!query){
    if(!seq.length)return [];
    const upcoming=Array.from({length:8},(_,i)=>Math.min(origin+i+1,seq.length-1));
    return [...new Set([origin,0,seq.length-1,...upcoming])];
  }
  if(/^#(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(query)){
    const station=Number(query.slice(1).replaceAll(',',''));
    return station<=seq.length&&station>0?[station-1]:[];
  }

  // A brand is a filter even where the local listing uses a different script.
  const parts=query.replace(/(麦当劳|肯德基)/g,' $1 ').trim().split(/\s+/);
  const brandWord=(word:string)=>/^(?:肯德基|kfc)$/.test(word)?'kfc':
    /^(?:麦当劳|mcd|mcdonald['’]?s)$/.test(word)?'mcd':null;
  const brands=parts.map(brandWord).filter(Boolean);
  const words=parts.filter(word=>!brandWord(word));
  const place=words.join(' ');
  const exact:number[]=[],other:number[]=[];
  for(let i=0;i<seq.length;i++){
    const s=seq[i];
    if(brands.length && !brands.includes(s.brand))continue;
    if(!words.every(word=>s.search.includes(word)))continue;
    // Prefer complete geographic names and IDs over incidental text matches.
    // Append in route order within each group, without sorting the full list.
    const precise=place&&(
      normalize(s.city)===place||normalize(s.region)===place||
      normalize(s.country)===place||normalize(s.cc)===place||
      normalize(s.id)===place||normalize(s.ref)===place
    );
    if(precise)exact.push(i);
    else other.push(i);
  }
  return exact.concat(other);
}
