import type {Data} from './data';
import current from '../../sources/field/dec_city/fieldcheck.json';
import previous from '../../sources/field/dec_city/revised.json';

export const cityModes={all:'全部地区',empty:'地图空白',added:'新补站点',excess:'地图更多'};
export type CityMode=keyof typeof cityModes;
export function cityScope(v:string|null):CityMode{
  return v==='empty'||v==='added'||v==='excess'?v:'all';
}

export const cityNotes=new Map(current.map(r=>[r.city,(r as {notes?:string[]}).notes??[]]));

export const cityRemoved=new Map(current.map(r=>[r.city,(r as {removed?:string[]}).removed??[]]));
export const cityCorrections=new Map(current.map(r=>{
  const {incoming=[],outgoing=[]}=r as {incoming?:string[];outgoing?:string[]};
  return [r.city,{incoming,outgoing}] as const;
}));
const added=(city:string)=>cityNotes.get(city)?.length??0;

export function cityIndex(notices:Data['notices']){
  const old=new Map(previous.map(r=>[r.city,r.count]));
  const now=new Map(current.map(r=>[r.city,r.count]));
  const rows=notices.map(([city,n,pages,ambiguous,url])=>{
    const count=now.get(city),before=old.get(city);
    if(count==null||before==null)throw Error('Missing disclosure boundary: '+city);
    return {city,n,pages,ambiguous,url,count,before,diff:count-n};
  });
  const empty=rows.filter(r=>!r.count);
  return {rows,empty,assigned:rows.reduce((n,r)=>n+r.count,0),emptyRows:empty.reduce((n,r)=>n+r.n,0)};
}

export function cityMatches({rows}:ReturnType<typeof cityIndex>,mode:CityMode,query:string){
  const selected=rows.filter(r=>r.city.includes(query.trim())&&(
    mode==='all'||(mode==='empty'&&!r.count)||(mode==='excess'&&r.diff>0)||(mode==='added'&&added(r.city)>0)
  ));
  if(mode==='excess')selected.sort((a,b)=>b.diff-a.diff);
  if(mode==='added')selected.sort((a,b)=>Number(a.before>0)-Number(b.before>0)||added(b.city)-added(a.city));
  return {selected,limit:selected.reduce((n,r)=>Math.max(n,r.n,r.count),1),
    noticeCount:selected.reduce((n,r)=>n+r.n,0),mapCount:selected.reduce((n,r)=>n+r.count,0)};
}
