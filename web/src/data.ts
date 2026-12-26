import { gunzipSync, strFromU8, strToU8, zipSync } from 'fflate';
import clues from '../../sources/questions/points.json';
export const doubts=new Map(clues.map(q=>[q.id,q]));
import notice from '../../NOTICE.txt';

export type Route = 'mcd' | 'kfc' | 'both';
export type Brand = Exclude<Route,'both'>;
export type Nearby = [string,string,number]|null;
export type Links = Record<string,['locator'|'brand',string,string]>;
export type Stop = {
  id: string; lat: number; lon: number; cc: string; city: string; address: string; name: string;
  nearby:Nearby; source: string; flags: string; region: string; ref: string; brand: Brand; country: string;
  xyz: [number,number,number]; search: string;
};
type Wire = [string,number,number,string,string,string,string,string,string,string,string];
export type Market = [string,Brand,number,number,string,number];
export type Summary = {
  stops:number; distance_km:number; lower_km:number; areas:number; gap_ceiling_pct:number;
  co_located:number; median_km:number; over_1000_km:number;
  geometry:{overlap_pairs:number;crossing_pairs:number};
  top_legs:{km:number;seq:number;origin:string;destination:string}[];
};
export type Edition='film'|'plus'|'control'|'record';
export const editionNames={film:'影片版',plus:'补站版',control:'同点重排',record:'扩展版'};
export type Additional=typeof import('../../data/updates/plan.json').extra[number]&{
  precision:'poi'|'building'; radius_m:string; review_id:string; directory:string;
};
export type RouteStats=Summary & {
  first:string;last:string;brand_changes:number;additional_points:Record<string,number>;
  route_sha256:string;saved_km?:number;changed_links?:number;removed_links?:number;
};
export type Data = {
  editions:{
    stats:Record<Edition,{routes:Record<Route,RouteStats>;optimal_saving_pct:[string,string];saving_km:number;saving_pct:number}>;
    extra:Additional[];
    plans:Record<'control'|'record',Record<Route,number[]>>;
  };
  directory:import('./china-directory').DirectoryRows;
  notices:[string,number,number,number,string][];
  links:Links; nodes:Stop[]; orders:Record<Route,number[]>; markets:Market[];
  summary:{snapshot:string; routes:Record<Route,Summary>};
  selection:{input:Record<string,number>; decisions:Record<string,number>; flags:Record<string,number>;review_clusters:number};
  official:Record<Route,number>; unlocated:number;
  ice:{nodes:string[]; order:string[]; distance_km:number; permutations:number; median_km:number;max_km:number};
};
export const REPO='https://github.com/Boulea7/one-way-feast';
export const names={both:'两家一起',mcd:'麦当劳',kfc:'肯德基'};
export const sources: Record<string,string>={atp:'All The Places',osm:'OpenStreetMap',overture:'Overture',fsq:'Foursquare',semas:'韩国 SEMAS',mlit:'日本国土交通省 · 街区',local:'自填坐标'};
const places = new Intl.DisplayNames(['zh-Hans'],{type:'region'});
export const countryName = (cc:string) => cc==='CN'?'中国大陆':places.of(cc)||cc;
export const fmt=(n:number,d=0)=>n.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
export const locationName=(p:Stop)=>[p.country,p.city||(p.nearby?p.nearby[0]+'附近':p.region)].filter(Boolean).join(' · ');
export const radians = Math.PI/180;
export function position(lat:number,lon:number):[number,number,number] {
  const a=lat*radians,b=lon*radians;
  return [Math.cos(a)*Math.sin(b),Math.sin(a),Math.cos(a)*Math.cos(b)];
}
export function distance(a:Stop,b:Stop) {
  const dx=Math.sin((a.lat-b.lat)*radians/2), dy=Math.sin((a.lon-b.lon)*radians/2);
  return 12742.0176*Math.asin(Math.sqrt(Math.min(1,dx*dx+Math.cos(a.lat*radians)*Math.cos(b.lat*radians)*dy*dy)));
}
export function normalize(s:string){
  return s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'');
}

export function unpack():Data {
  const raw=atob(window.FEAST);
  window.FEAST='';
  const buf=new Uint8Array(raw.length);
  for(let i=0;i<buf.length;++i)buf[i]=raw.charCodeAt(i);
  const {cities,...obj}=JSON.parse(strFromU8(gunzipSync(buf))) as Omit<Data,'nodes'>&{nodes:Wire[];cities:Nearby[]};
  const nodes: Stop[]=obj.nodes.map(([id,lat,lon,cc,city,address,name,source,flags,region,ref],i)=>{
    const nearby=cities[i];
    const brand:Brand=id.startsWith('k-')?'kfc':'mcd', country=countryName(cc);
    const clue=doubts.get(id);
    if(clue)flags=[flags,'question'].filter(Boolean).join('|');
    const search=normalize([cc,country,city,region,address,name,ref,id,names[brand],nearby?.[0],nearby?.[1],clue?.tag,clue?.city,clue?'存疑':''].join(' '));
    return {id,lat,lon,cc,city,address,name,source,flags,region,ref,brand,country,nearby,xyz:position(lat,lon),search};
  });
  return {...obj,nodes};
}

export function totals(list:Stop[]) {
  const acc=new Float64Array(list.length);
  for(let i=1;i<list.length;i++) acc[i]=acc[i-1]+distance(list[i-1],list[i]);
  return acc;
}

// Visit all indices once. Keep either half of the original path, then reverse the other.
// Check every possible second cut too, as it can avoid a long jump between the two ends.
export function fromIndex(list:Stop[],start:number) {
  const n=list.length;
  if(start===0) return list;
  if(start===n-1) return list.slice().reverse();
  const d=(a:number,b:number)=>distance(list[a],list[b]);
  let min=Infinity, cut=0, reverse=false;
  // Endpoints are free. Try starting in either direction, then join the two remaining pieces.
  for(const rev of [false,true]) {
    const p=rev?n-1-start:start;
    const at=(i:number)=>rev?n-1-i:i;
    const km=(a:number,b:number)=>d(at(a),at(b));
    for(let j=p;j<n;j++){
      const delta=km(j,p-1)-km(p-1,p)+(j<n-1?km(0,j+1)-km(j,j+1):0);
      if(delta < min){min=delta;cut=j;reverse=rev}
    }
  }
  const a=reverse?list.slice().reverse():list;
  const p=reverse?n-1-start:start;
  return a.slice(p,cut+1).concat(a.slice(0,p).reverse(),a.slice(cut+1));
}

function cell(value:string|number) {
  let s=String(value);
  if(typeof value==='string' && /^[\s\uFEFF]*[=+@\-＝＋＠－]/u.test(s))s="'"+s;
  return '"'+s.replaceAll('"','""')+'"';
}
export function downloadRoute(seq:Stop[],acc:Float64Array,brand:Route,version?:Edition) {
  const text=['seq,id,brand,country,city,address,name,lat,lon,leg_km,total_km,sources,flags'];
  seq.forEach((s,i)=>text.push([i+1,s.id,s.brand,s.cc,s.city,s.address,s.name,s.lat,s.lon,
    (acc[i]-(acc[i-1]||0)).toFixed(6),acc[i].toFixed(6),s.source,s.flags].map(cell).join(',')));
  const trial=seq.some(s=>s.flags==='hypothetical'), update=seq.some(s=>s.id.startsWith('add-'));
  const edition=trial?'-trial':version==='record'||version==='control'?'-'+version:update?'-plus':'';
  const guide=[
    '单程食旅 · '+names[brand]+' · '+fmt(seq.length)+' 个门店点',
    '首站 '+seq[0].id+'，末站 '+seq[seq.length-1].id+'。请按 seq 列从小到大读取。',
    'leg_km 为从前一站抵达本站的大圆距离，total_km 是累计值。未核验路网和营业时间。',
    '自选起点只做快速重排。公开快照未覆盖所有门店，亦未证明全球最优。',
    ...(seq.some(s=>doubts.has(s.id))?['question 表示品牌或地址存疑，保留原站位用于复算。',...seq.filter(s=>doubts.has(s.id)).map(s=>s.id+' '+doubts.get(s.id)!.info),REPO+'/tree/main/sources/questions']:[]),
    ...(version?['底表版本为'+editionNames[version]+'。如改变了起点，实际顺序以本文件为准。']:[]),
    ...(update?['含补站。新增编号以 add- 开头，第一批资料见 '+REPO+'/tree/main/data/updates'] : []),
    ...(edition==='-record'||edition==='-control'?['重排证据与编号见 '+REPO+'/tree/main/data/records',
       'building 标记表示采用建筑参考点。点位不能代替入口或营业状态核验。']:[]),
    ...(trial?['含一个假设位置。trial- 为本地试算坐标，未经核验。请在分享文件前检查坐标。']:[]),
    '© OpenStreetMap contributors | ODbL 1.0 | Overture Maps | Foursquare | All The Places',
    'https://www.openstreetmap.org/copyright',REPO,'完整署名与许可请参见 NOTICE.txt。'
  ].join('\r\n');
  const files=zipSync({
    'itinerary.csv':strToU8('\uFEFF'+text.join('\r\n')+'\r\n'),
    'NOTICE.txt':strToU8(notice),'README.txt':strToU8(guide)
  },{level:2});
  const url=URL.createObjectURL(new Blob([files as BlobPart],{type:'application/zip'}));
  const a=document.createElement('a');
  a.download='one-way-feast-'+brand+edition+'-'+seq[0].id+'.zip';
  a.href=url;a.click();window.setTimeout(()=>URL.revokeObjectURL(url),6000);
}
