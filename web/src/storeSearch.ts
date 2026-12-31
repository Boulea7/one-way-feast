import {normalize,type Stop} from './data';

export const pageSize=40;

export function pageFor(matches:number[],selected:number|null){
  const index=selected===null?0:matches.indexOf(selected);
  return 1+Math.floor(Math.max(0,index)/pageSize);
}

// Results use zero-based route indices. Only #<number> denotes a station,
// so bare numbers still match addresses and store references.
export function findStops(seq:Stop[],origin:number,term:string):number[]{
  return rankStops(seq,origin,term).matches;
}

export function rankStops(seq:Stop[],origin:number,term:string):{matches:number[];full:number}{
  // The station illustration and the search results both print codes like
  // “南站店 · M1”. Accept the printed form and the full-width equivalent.
  const query=normalize(term).trim().replace(/\s*·\s*(?=(?:图号\s*)?[mk][123]$)/,' ')
    .replace(/图号\s*([mk][123])$/,'图号 $1').trim().replace(/\s+/g,' ');
  if(!query){
    if(!seq.length)return {matches:[],full:0};
    const upcoming=Array.from({length:8},(_,i)=>Math.min(origin+i+1,seq.length-1));
    return {matches:[...new Set([origin,0,seq.length-1,...upcoming])],full:0};
  }
  if(/^#(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(query)){
    const station=Number(query.slice(1).replaceAll(',',''));
    return {matches:station<=seq.length&&station>0?[station-1]:[],full:0};
  }

  // A brand is a filter even where the local listing uses a different script.
  const parts=query.replace(/(麦当劳|肯德基)/g,' $1 ').trim().split(/\s+/);
  const brandWord=(word:string)=>/^(?:肯德基|kfc)$/.test(word)?'kfc':
    /^(?:麦当劳|mcd|mcdonald['’]?s)$/.test(word)?'mcd':null;
  const brands=parts.map(brandWord).filter(Boolean);
  const words=parts.filter(word=>!brandWord(word));
  const place=words.join(' ');
  const fullLabel=(label:string)=>{
    const value=normalize(label).trim();
    if(value===place)return true;
    const bare=value.replace(/^(?:麦当劳|肯德基|(?:kfc|mcd|mcdonald['’]?s)\s+)\s*/,'');
    return bare===place||words.includes(bare);
  };
  const exact:number[]=[],other:number[]=[];
  for(let i=0;i<seq.length;i++){
    const s=seq[i];
    if(brands.length && !brands.includes(s.brand))continue;
    if(!words.every(word=>s.search.includes(word)))continue;
    // Prefer complete geographic names and IDs over incidental text matches.
    // Append in route order within each group, without sorting the full list.
    const precise=place&&(
      normalize(s.city)===place||normalize(s.region)===place||
      s.aliases?.includes(place)||
      (s.branch&&fullLabel(s.branch.name))||
      normalize(s.address)===place||normalize(s.name)===place||
      normalize(s.country)===place||normalize(s.cc)===place||
      normalize(s.id)===place||normalize(s.ref)===place
    );
    if(precise)exact.push(i);
    else other.push(i);
  }
  return {matches:exact.concat(other),full:exact.length};
}
