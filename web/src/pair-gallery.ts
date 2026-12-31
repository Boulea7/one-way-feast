import {names,normalize,type Stop} from './data';
import records from './pair-records.json';

export type PairRoute=readonly Pick<Stop,'id'|'brand'>[];
// Match addresses copied with full-width punctuation as well as a city typed
// directly next to a mall name. Keep shop numbers and source IDs distinct.
const keyText=(s:string)=>normalize(s).replace(/[’']/g,'').replace(/[–—]/g,'-').trim();
export const pairs=records.map(pair=>{
  const stops=pair.stops.map(stop=>{
    const {brand}=stop;
    if(brand!=='mcd'&&brand!=='kfc')throw Error('Unknown brand for '+stop.id);
    const code=stop.key.match(/^mcd-(TH\d+)$/)?.[1];
    return {...stop,code,brand:brand as Stop['brand']};
  });
  const search=keyText([pair.title,pair.city+pair.venue,...stops.flatMap(s=>[
    s.address,s.code,names[s.brand],s.brand,s.brand==='mcd'?'McDonalds':''
  ])].join(' '));
  return {...pair,stops,search};
});

// Bangkok starts on the cut to the elevator. The final overview at 23 s
// shows all pairs and opens on the first item when linked without a pair.
export function filmPair(seconds:number){
  return seconds>=12&&seconds<23?'曼谷':'秦皇岛';
}

export function pairIndex(key?:string){
  if(!key)return 0;
  const value=keyText(key);
  const index=pairs.findIndex((p,i)=>String(i+1)===value||keyText(p.title)===value||
    keyText(p.city)===value||keyText(p.venue)===value||
    p.stops.some(s=>s.id===value||s.code?.toLowerCase()===value||keyText(s.key)===value));
  if(index!==-1)return index;
  // Numeric deep links address the gallery position. Do not silently treat
  // an out-of-range position as a unit number in somebody else's address.
  if(/^\d+$/.test(value))return 0;
  const hits=findPairs(value);
  return hits.length===1?pairs.indexOf(hits[0]):0;
}

export function findPairs(query:string){
  const terms=keyText(query).split(/[\s、,·]+/);
  return pairs.filter(p=>terms.every(t=>p.search.includes(t)||p.stops.some(s=>s.id===t||keyText(s.key)===t)));
}

// Keep the evidence in source order even if a different tour visits the shops in reverse.
const brands=new Map(pairs.flatMap(p=>p.stops.map(s=>[s.id,s.brand] as const)));
// A deep link from a single-brand route can point at one half of a pair.
export function sceneForStop(id:string){
  if(!brands.has(id))return undefined;
  const pair=pairs[pairIndex(id)];
  const stand=pair.stops.find(s=>s.id===id)!;
  const t=pair.city==='曼谷'?(stand.code==='TH261'?17.5:12):
    pair.city==='秦皇岛'?(stand.brand==='mcd'?4:6):23;
  return {id,t,title:pair.title};
}
export function visitNumbers(route:PairRoute|null){
  const visits=new Map<string,number>();
  route?.forEach(({id,brand},i)=>{
    if(brands.get(id)===brand)visits.set(id,i+1);
  });
  return visits;
}
