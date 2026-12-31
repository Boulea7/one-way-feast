import {countryName,names,normalize,type Stop} from './data';
import records from './pair-records.json';
import supplement from './pair-supplement.json';

// Keep the film's source order and the original numeric links stable across releases.
export const filmCount=records.length;
export const addedCount=supplement.length;
const catalogue:typeof records=[...records,...supplement];

export type PairRoute=readonly (Pick<Stop,'id'|'brand'>&{cc?:string})[];
// Match addresses copied with full-width punctuation as well as a city typed
// directly next to a mall name. Keep shop numbers and source IDs distinct.
const keyText=(s:string)=>normalize(s).replace(/[’']/g,'').replace(/[–—]/g,'-').trim();
export const pairs=catalogue.map((pair,index)=>{
  const stops=pair.stops.map(stop=>{
    const {brand}=stop;
    if(brand!=='mcd'&&brand!=='kfc')throw Error('Unknown brand for '+stop.id);
    const code=stop.key.match(/^mcd-(TH\d+)$/)?.[1];
    // The cited directory prints its own store number next to the source
    // link. Accept the number without displaying it twice on the stub.
    const branch=stop.label.match(/ · ([A-Z]{2,3}\d{3,4})$/)?.[1];
    return {...stop,code,branch,brand:brand as Stop['brand']};
  });
  const search=keyText([pair.title,pair.city+pair.venue,...stops.flatMap(s=>[
    s.address,s.code,s.branch,names[s.brand],s.brand,s.brand==='mcd'?'McDonalds':''
  ])].join(' '));
  return {...pair,stops,search,added:index>=filmCount};
});

// Bangkok starts on the cut to the elevator. The final overview at 23 s
// shows the original pairs and opens on the first item when linked without a pair.
export function filmPair(seconds:number){
  return seconds>=12&&seconds<23?'曼谷':'秦皇岛';
}

export function pairIndex(key?:string){
  if(!key)return 0;
  const value=keyText(key);
  const index=pairs.findIndex((p,i)=>String(i+1)===value||keyText(p.title)===value||
    keyText(p.city)===value||keyText(p.venue)===value||
    p.stops.some(s=>s.id===value||s.code?.toLowerCase()===value||s.branch?.toLowerCase()===value||keyText(s.key)===value));
  if(index!==-1)return index;
  // Numeric deep links address the gallery position. Do not silently treat
  // an out-of-range position as a unit number in somebody else's address.
  if(/^\d+$/.test(value))return 0;
  const hits=findPairs(value);
  return hits.length===1?pairs.indexOf(hits[0]):0;
}

// A bare number is a unit number. Only # refers to a stop on this tour.
export function findPairs(query:string,visits?:ReadonlyMap<string,number>,onlyAdded=false){
  const list=onlyAdded?pairs.slice(filmCount):pairs;
  const station=keyText(query).match(/^#\s*(\d+|\d{1,3}(?:,\d{3})+)$/);
  if(station){
    const n=Number(station[1].replaceAll(',',''));
    return list.filter(p=>p.stops.some(s=>visits?.get(s.id)===n));
  }
  const terms=keyText(query).split(/[\s、,·]+/);
  return list.filter(p=>terms.every(t=>p.search.includes(t)||p.stops.some(s=>s.id===t||keyText(s.key)===t)));
}

// Keep the evidence in source order even if a different tour visits the shops in reverse.
const brands=new Map(pairs.flatMap(p=>p.stops.map(s=>[s.id,s.brand] as const)));
// A one-brand route hides a visit, but the site itself still hosts both brands.
export function siteBrand(ids:readonly string[],brand:Stop['brand']){
  return ids.some(id=>brands.has(id)&&brands.get(id)!==brand)?'both':brand;
}
// Only the four shops shown close-up have their own cue. A second venue
// in the same city still opens on the overview, with its own evidence pinned.
const cues=new Map([
  ['add-265c0e1b6ca4d',4],['add-26779afcd061e',6],
  ['m-f1ba72b3d59c8',12],['add-711076f5dd1f0',17.5]
]);
export function sceneForStop(id:string){
  if(!brands.has(id))return undefined;
  return {id,t:cues.get(id)??23,title:pairs[pairIndex(id)].title};
}
export function visitNumbers(route:PairRoute|null){
  const visits=new Map<string,number>();
  route?.forEach(({id,brand},i)=>{
    if(brands.get(id)===brand)visits.set(id,i+1);
  });
  return visits;
}

// Use the two live records to establish a market. Do not guess from a place name
// or publish partial totals while a route is missing.
export function marketCounts(route:PairRoute|null,visits:ReadonlyMap<string,number>){
  const counts=new Map<string,number>();
  for(const pair of pairs){
    const [a,b]=pair.stops.map(stop=>route?.[(visits.get(stop.id)??0)-1]?.cc);
    if(!a||a!==b)return [];
    counts.set(a,(counts.get(a)??0)+1);
  }
  return [...counts].map(([cc,count])=>({cc,label:countryName(cc),count}));
}
