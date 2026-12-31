import { gunzipSync, strFromU8, strToU8, zipSync } from 'fflate';
import clues from '../../sources/questions/points.json';
export const doubts=new Map(clues.map(q=>[q.id,q]));
import notice from '../../NOTICE.txt';
import {branchRefs,branchWarnings} from './mauritius';

export type Route = 'mcd' | 'kfc' | 'both';
export type Brand = Exclude<Route,'both'>;
export type Nearby = [string,string,number]|null;
export type Links = Record<string,['locator'|'brand',string,string]>;
export type Stop = {
  id: string; lat: number; lon: number; cc: string; city: string; address: string; name: string;
  area?:string; divisions?:string[]; district?:string; aliases?:string[];
  branch?:{name:string;node:number;version:number};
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
export type Edition='film'|'plus'|'control'|'record'|'revised'|'fieldcheck';
export const editionNames={film:'影片版',plus:'补站版',control:'同点重排',record:'扩展版',revised:'复核版',fieldcheck:'补漏版'};
export type Additional=typeof import('../../data/updates/plan.json').extra[number]&{
  precision:'poi'|'building'; radius_m:string; review_id:string; directory:string;
};
export type EditKind='add'|'move'|'edit'|'omit';
type Evidence={id:string; reason:string; url:string; second_url?:string; review_file:string};
export type Correction=Evidence & {
  action:Exclude<EditKind,'omit'>; brand:Brand; country:string; city:string; name:string; address:string;
  lat:string; lon:string; source:string; source_id:string; precision:'poi'|'building'|'block';
  basis:string; flags:string; radius_m:string; review_id:string;
};
export type Removal=Evidence & {action:Exclude<EditKind,'add'>; same_as:string};
export type RouteStats=Summary & {
  first:string;last:string;brand_changes:number;additional_points:Record<string,number>;
  route_sha256:string;saved_km?:number;changed_links?:number;removed_links?:number;
};
export type NearbyRow=[added:string,previous:string,separationKm:number];
export type AddressRow=[min:number,max:number,ids:string[]];
export type Data = {
  editions:{
    stats:Record<Edition,{routes:Record<Route,RouteStats>;optimal_saving_pct:[string,string];saving_km:number;saving_pct:number}>;
    extra:Additional[];
    plans:Record<'control'|'record'|'revised'|'fieldcheck',Record<Route,number[]>>;
    changes:Correction[];removed:Removal[];
    fieldcheck:{changes:Correction[];removed:Removal[];retiredSlots:number[];addresses:AddressRow[];comparisons:NearbyRow[];mainlandSites:number;
      areas:[string,string][];areaLabels:[string,number,number,number,number][];branchLabels:[string,string,number,number][]};
  };
  directory:import('./china-directory').DirectoryRows;
  notices:[string,number,number,number,string][];
  noticeLookup:{digests:string;multi:number[];notes:Record<number,string>;stops:Record<number,string>};
  links:Links; nodes:Stop[]; orders:Record<Route,number[]>; markets:Market[];
  summary:{snapshot:string; routes:Record<Route,Summary>};
  selection:{input:Record<string,number>; decisions:Record<string,number>; flags:Record<string,number>;review_clusters:number};
  official:Record<Route,number>; mainlandOfficial:number; mainlandByBrand:Record<Brand,number>; unlocated:number;
  ice:{nodes:string[]; order:string[]; distance_km:number; permutations:number; median_km:number;max_km:number};
};
export const REPO='https://github.com/Boulea7/one-way-feast';
export const names={both:'两家一起',mcd:'麦当劳',kfc:'肯德基'};
export const sources: Record<string,string>={atp:'All The Places',osm:'OpenStreetMap',overture:'Overture',fsq:'Foursquare',semas:'韩国 SEMAS',mlit:'日本国土交通省 · 街区',denue:'墨西哥 INEGI · DENUE',locator:'品牌门店定位器',local:'自填坐标'};
const places = new Intl.DisplayNames(['zh-Hans'],{type:'region'});
const labels:Record<string,string>={CN:'中国大陆',HK:'中国香港',MO:'中国澳门'};
// Intl.DisplayNames is shared by tens of thousands of records in 164 markets.
const localizedCountries=new Map(Object.entries(labels));
export function countryName(cc:string){
  const known=localizedCountries.get(cc);
  if(known)return known;
  const name=places.of(cc)||cc;
  localizedCountries.set(cc,name);
  return name;
}
export const fmt=(n:number,d=0)=>n.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
// Preserve unaccented source spellings in the downloadable register.
export function cityLabel(p:Stop){
  if(p.id==='m-4f7fe58172703')return 'Highlands 附近';
  if(p.cc==='US'&&(p.region==='HI'||p.region==='Hawaii')){
    if(p.city==='Eleele')return 'ʻEleʻele';
    if(p.city==='Lihue')return 'Līhuʻe';
  }
  if(p.area)return [p.area,p.district].filter(Boolean).join(' · ');
  return p.city;
}
export function locationName(p:Stop){
  const detail=cityLabel(p)||(p.nearby?p.nearby[0]+(/[a-z]$/i.test(p.nearby[0])?' 附近':'附近'):p.region);
  if(!detail||detail===p.country)return p.country;
  if(p.cc==='HK'&&/^(?:香港(?:特别行政区)?|hong kong)$/iu.test(detail))return p.country;
  if(p.cc==='MO'&&/^(?:澳[门門](?:特别行政区)?|maca[ou])$/iu.test(detail))return p.country;
  return p.country+' · '+detail;
}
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
  return s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f\u02bb]/g,'');
}

export function nearbyTerms(place:Nearby){
  return place?normalize(' '+place[0]+' '+place[1]):'';
}

export function unpack():Data {
  const raw=atob(window.FEAST);
  window.FEAST='';
  const buf=new Uint8Array(raw.length);
  for(let i=0;i<buf.length;++i)buf[i]=raw.charCodeAt(i);
  const {cities,...obj}=JSON.parse(strFromU8(gunzipSync(buf))) as Omit<Data,'nodes'>&{nodes:Wire[];cities:Nearby[]};
  const nodes: Stop[]=obj.nodes.map(([id,lat,lon,cc,city,address,name,source,flags,region,ref],i)=>{
    const marker=cc==='MU'&&branchRefs.get(id);
    const nearby:Nearby=marker?[marker.label,marker.label,marker.metres/1000]:cities[i];
    const brand:Brand=id.startsWith('k-')?'kfc':'mcd', country=countryName(cc);
    const clue=doubts.get(id),warning=cc==='MU'?branchWarnings.get(id):undefined;
    if(clue)flags=[flags,'question'].filter(Boolean).join('|');
    const search=normalize([cc,country,city,region,address,name,ref,id,names[brand],clue?.tag,clue?.city,warning,clue||warning?'存疑':''].join(' '))+nearbyTerms(nearby);
    return {id,lat,lon,cc,city,address,name,source,flags,region,ref,brand,country,nearby,xyz:position(lat,lon),search};
  });
  // Only the newest order travels as rank deltas. Long retained segments,
  // including reversed stretches, compress to runs of 1 or -1.
  const {plans}=obj.editions;
  if(plans.fieldcheck){
    const slots=new Int32Array(plans.revised.both.length);
    for(const i of obj.editions.fieldcheck.retiredSlots)slots[i]=-1;
    for(let i=0,next=0;i<slots.length;i++)if(slots[i]!==-1)slots[i]=next++;
    for(const key of ['both','kfc','mcd'] as const){
      const reference=plans.revised[key], deltas=plans.fieldcheck[key];
      let rank=0;
      for(let i=0;i<deltas.length;i++){
        rank+=deltas[i];
        deltas[i]=rank<reference.length?slots[reference[rank]]:rank-reference.length;
      }
    }
  }
  return {...obj,nodes};
}

export function totals(list:Stop[]) {
  const acc=new Float64Array(list.length);
  for(let i=1;i<list.length;i++) acc[i]=acc[i-1]+distance(list[i-1],list[i]);
  return acc;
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
  const edition=trial?'-trial':version&&version!=='film'&&version!=='plus'?'-'+version:update?'-plus':'';
  const reviewed=edition==='-revised'||edition==='-fieldcheck';
  const islandNotes=seq.filter(s=>s.cc==='MU'&&branchWarnings.has(s.id));
  const guide=[
    '单程食旅 · '+names[brand]+' · '+fmt(seq.length)+' 个门店点',
    '首站 '+seq[0].id+'，末站 '+seq[seq.length-1].id+'。请按 seq 列从小到大读取。',
    'leg_km 为从前一站抵达本站的大圆距离，total_km 是累计值。未核验路网和营业时间。',
    '自选起点只做快速重排。公开快照未覆盖所有门店，亦未证明全球最优。',
    ...(seq.some(s=>doubts.has(s.id))?['question 表示品牌或地址存疑，保留原站位用于复算。',...seq.filter(s=>doubts.has(s.id)).map(s=>s.id+' '+doubts.get(s.id)!.info),REPO+'/tree/main/sources/questions']:[]),
    ...(islandNotes.length?['毛里求斯还有以下旧记录待查。',...islandNotes.map(s=>s.id+' '+branchWarnings.get(s.id)),REPO+'/tree/main/sources/field/dec_mu']:[]),
    ...(version?['底表版本为'+editionNames[version]+'。如改变了起点，实际顺序以本文件为准。']:[]),
    ...(update?['含补站。第一批资料见 '+REPO+'/tree/main/data/updates'] : []),
    ...(edition==='-fieldcheck'?['补漏版变动和证据见 '+REPO+'/tree/main/data/fieldcheck',
       'fieldcheck 表示补漏版的新增或更正记录。']:[]),
    ...(reviewed?['复核版变动和证据见 '+REPO+'/tree/main/data/revised',
       'revised 表示本批更正或新增。poi 为餐厅参考点，building 为楼宇，block 为街区或服务区。',
       '地点无法精确到入口，车站内的餐厅可能需要进站凭证。']:[]),
    ...(edition==='-record'||edition==='-control'||reviewed?['重排证据与编号见 '+REPO+'/tree/main/data/records',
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
