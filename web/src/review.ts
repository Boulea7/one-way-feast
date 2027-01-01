import {type Correction,type Data,type EditKind,type Removal,type Stop,normalize,locationName,names,distance,REPO} from './data';
import {offsets,routeFor} from './additions';
import {doorIds,doors,mexicoIds,mexicoSheets} from './door-maps';

export const actionLabel:Record<EditKind,string>={move:'校位',add:'新增',edit:'修订',omit:'移出'};
export const showcase=['m-5d4eec72fb126','k-51c060dd6c3d0','k-93755ded99efa','add-9dabea6cb7ab7'];

// Evidence URLs and review files are independent lists, not paired by index.
export function reviewLinks(value:string,label:string,kind:'url'|'review_file'){
  const links=value.split('|').map(s=>s.trim()).filter(Boolean);
  return links.map((link,i)=>{
    const href=kind==='review_file'?REPO+'/blob/main/'+link:link;
    if(!href.startsWith('https://'))throw Error('Invalid review link');
    return {href,title:links.length===1?label:label+' '+(i+1)};
  });
}

export function evidenceLinks(entry:Correction|Removal,label='查看依据'){
  return [...reviewLinks(entry.url,label,'url'),...reviewLinks(entry.second_url||'','补充资料','url')];
}

type Rank={point:Stop;i:number};
export type ReviewCase={
  entry:Correction|Removal;
  point:Stop;
  before?:Rank;after?:Rank;
  paired:boolean;
  meters:number;
  search:string;
};

// Keep the previous update separately replayable. Edits retain their IDs.
export function latestNotes({entry}:ReviewCase){
  return /^sources\/field\/dec_(locator26|japan|counter|shopfront)\//.test(entry.review_file);
}

export function hostNotes({entry}:ReviewCase){
  return /^sources\/field\/dec_(host|shvenues|centres)\//.test(entry.review_file);
}

export function zeroNotes({entry}:ReviewCase){
  return /^sources\/field\/dec_(sites|szm|binjiang|planet|direct|cross|mexico_id|near|coast|italia)\//.test(entry.review_file);
}

export function mexicoNotes({entry}:ReviewCase){
  return entry.review_file.startsWith('sources/field/dec_mexico/');
}

export function sataraNotes({entry}:ReviewCase){
  return /^sources\/field\/dec_(satara|gallery_[km]|brazil|zhuhai)\//.test(entry.review_file);
}

const highlights=[
  'add-d8cc606374f2a','m-9ffdc24e2f3f4','add-f1206af8fa6e6','m-26fa89de7f45b','add-9ba7ee04786f4',
  'add-9df621ede4c9b','add-0b3763bbbea00','add-e368765cf1594','add-90939bd9b4a34','add-952c51b99ad2c',
  'add-fd8490d142807','add-0c4a10973e68e','add-65b01b0d6bd3c','add-9b8732757e3df',
  'm-a6ed83b6d1f6f','add-ba721b1f138ed','add-6a4b356151d01','add-6321f871d6c26',
  'add-2c031d6def40c','add-e7cf3a951a465',
  'add-265c0e1b6ca4d','add-26779afcd061e','add-91fed24f36e20','add-ccf67fa6c31ab',
  'add-f505c391e9c4a','m-2fb0929f6edbd','add-3c5fc4ce2c0d8','add-0bdee7c10ec92',
  'add-73aeb010bc6bf','add-ec25c3770093e','add-4bcec87072720','m-ba8526a39c1db',...mexicoIds,'add-596af33db984c','m-3828bbfff262b','add-dc7faa8cc4326','add-0bc7290c306be',
  'add-ea4346bb7f30d','add-6832341395909','add-20c494823fb28','add-e2f1f4c9989e9','add-cb49ac0f78a85','add-b268d3488b6df','add-9504e7df7e9b1','k-4c3d139cfe13f','m-ff01b67d9cb81','add-5b2caf2f94526','add-8172e4e756813','add-49e0962926d65','add-132f2e8b28e99',...doorIds];
export function reviewCases(data:Data,field=false){
  const register=routeFor(data,'both',field?'revised':'record'), active=routeFor(data,'both',field?'fieldcheck':'revised');
  const {changes,removed}=field?data.editions.fieldcheck:data.editions;
  const order=field?highlights:showcase;
  const ranks=(seq:Stop[])=>new Map(seq.map((point,i)=>[point.id,{point,i}]));
  const old=ranks(register),live=ranks(active);
  const entries=[...changes,...removed.filter(q=>q.action==='omit')];
  const list=entries.map(entry=>{
    const before=old.get(entry.id);
    const peer='same_as' in entry&&entry.same_as;
    const after=live.get(peer||entry.id);
    if((!!before===(entry.action==='add'))|| (!!after!==(entry.action!=='omit'||!!peer)))throw Error('Unpaired field note');
    const point=(after||before)!.point;
    const meters=before&&after?1000*distance(before.point,after.point):0;
    const sheet=field?mexicoSheets.get(entry.id):undefined;
    const search=normalize([sheet?.branch,sheet?.case,sheet?.match?.marker,sheet?.match?.denue,
      sheet?.match?.street,sheet?.match?.house,peer?'重号 归并 合并 保留点':'',before?.point.search,after?.point.search,locationName(point),names[point.brand],
      entry.id,entry.reason,doors.has(entry.id)?'门牌核实':'',entry.review_file,actionLabel[entry.action],'basis' in entry?entry.basis:''].join(' '));
    // A negative statement in the evidence must not mark an unassigned
    // retirement as a merge. The full reason stays visible in the note.
    const index=peer?search:search.replace(/不指定归并对象/g,'不指定对象');
    return {point,before,after,entry,paired:!!peer,meters,search:index};
  });
  const rank=(r:ReviewCase)=>{const i=order.indexOf(r.entry.id);return i<0?order.length:i};
  list.sort((a,b)=>rank(a)-rank(b)||a.point.cc.localeCompare(b.point.cc)||a.entry.id.localeCompare(b.entry.id));
  return {active,list,register};
}

// Local azimuthal equidistant view. Use the older point as the origin so
// both bearing and distance to the corrected point remain exact here.
export function neighborhood(active:Stop[],item:ReviewCase,near?:Stop){
  const origin=near||(item.before||item.after)!.point;
  const vector=offsets(origin,item.point);
  const span=Math.hypot(vector.x,vector.y);
  const target=span>0?span*1.6:1.8;
  const radius=Math.max(.15,target);
  const scale=96/radius;
  const x=scale*vector.x,y=scale*vector.y;
  const A={x:165-x/2,y:123-y/2},B={x:165+x/2,y:123+y/2};
  const pins=[];
  const cells=new Set<string>();
  for(const site of active){
    if(site.id===near?.id||site.id===item.point.id||Math.abs(site.lat-origin.lat)*110>radius*3)continue;
    if(distance(site,origin)>radius*3)continue;
    const p=offsets(origin,site);
    const px=A.x+p.x*scale,py=A.y+p.y*scale;
    const tile=site.brand+'/'+Math.floor(px/6)+'/'+Math.floor(py/6);
    if(px>6&&px<324&&py>8&&py<238&&!cells.has(tile)){
      cells.add(tile);
      pins.push({x:px,y:py,brand:site.brand,id:site.id});
    }
  }
  const limit=52/scale;
  const unit=10**Math.floor(Math.log10(limit));
  const km=([5,2,1].find(k=>k*unit<=limit)||1)*unit;
  return {A,B,pins,bar:km*scale,km,bearing:span>0?(360+Math.atan2(x,-y)*180/Math.PI)%360:null};
}

// Name checked sources explicitly. Other sites keep their visible hostname.
const kfcSources=new Set([
  'kfc.com.ph','kfc.kz','kfc.pt','kfc.com.py','kfc.co.th','kfc.com.mx','kfc.tj','kfc.de',
  'kfc.bg','kfc.com.tn','kfc.hr','kfc.hu','kfc.co.uk','kfc.cz','kfc.co.tz','kfc.com.np',
  'order.kfc.mu','kfc.ca','kfcbd.com','kfccostarica.cr','prensa.kfc.es',
  'restaurants.kfc.co.in','search.kfc.co.jp','locations.kfc.com','kfckorea.com','kfcturkiye.com',
]);
const mcdSources=new Set([
  'mcdonalds.com','mcdonalds.com.mx','mcdonalds.com.hk','mcdonalds.co.kr','mcdonalds.es','mcdonalds.fr',
  'mcdonalds.com.tr','mcdonalds.it','mcdonalds.co.id','mcdonalds.co.za','mcdonalds.be',
  'mcdonalds.at','mcd.lt','mcdonalds.com.my','mcdonaldsrestaurant.nl',
  'mcdonalds.mu','mcdonalds.pt','mcdonalds.ge','mcdonalds.com.sg','map.mcdonalds.co.jp',
]);
function sourceName(url:URL){
  const host=url.hostname.replace(/^www\./,'');
  if(host==='openstreetmap.org'){
    if(url.pathname.endsWith('/history'))return '制图历史';
    if(url.pathname.startsWith('/changeset/'))return '地图编辑';
    if(url.pathname.startsWith('/node/'))return '地图节点';
    return '地图地物';
  }
  if(host==='mcdonalds.com.cn'){
    if(url.pathname.includes('/deliveryinfo'))return '麦当劳公示';
    if(url.pathname.includes('giftcard-available-stores'))return '礼品卡餐厅';
    if(url.pathname.endsWith('LBS-Store'))return '品牌活动名单';
    if(url.pathname.endsWith('drive-thru-2020'))return '得来速名单';
    return '麦当劳中国';
  }
  if(host.endsWith('.gov.cn'))return '政府资料';
  if(host==='mcdindia.com'||host==='mcdonaldsindia.com')return '麦当劳印度';
  if(host==='kfc.it')return url.pathname==='/ristoranti'?'肯德基定位器':'肯德基签约门店';
  if(host==='merlatabloommilano.com')return '商场餐厅目录';
  if(host==='strapi-kfc-bucket.s3.eu-west-3.amazonaws.com')return '开业公告';
  if(host==='arcosdoradosdigital.com')return 'Arcos Dorados 公告';
  if(host==='drivethruindex.com')return '分店价目';
  if(host==='api.jifenfu.net')return '商户名单';
  if(host==='amap.com')return '高德地图';
  if(host.endsWith('.trip.com')||host.endsWith('.ctrip.com'))return '携程餐厅页';
  if(host==='alltheplaces.xyz')return 'All The Places';
  if(host==='gasometer.at'||host==='mallcribbs.com'||host==='panorama.lt'||host==='ametzondoshopping.com'||host==='palaciodogelo.pt'||host==='marshopping.com'||host==='ubbo.pt'||host==='alegro.pt')return '商场目录';
  if(host==='centerparcs.be'||host==='photo.centerparcs.com')return '度假村资料';
  if(host==='mcdonalds-recrute.fr')return '麦当劳法国招聘页';
  if(host==='kitchenchecked.com'||host==='localhealthinspections.com')return '卫生检查汇编';
  if(host==='ratings.food.gov.uk')return '英国卫生评级';
  if(host==='annual-reports.kfcku.com')return '运营方年报';
  if(host==='epaper.ekantipur.com')return '报纸存档';
  if(host==='ubereats.com')return 'Uber Eats';
  if(host==='afrpm.com.mx')return '加盟商协会';
  if(host==='situg.mx')return '工会地址表';
  if(host==='quecomer.com')return '当地餐厅目录';
  if(host==='tuciudadhoy.com')return '当地商家目录';
  if(host==='esferamonterrey.com')return '商场楼层目录';
  if(host==='municipiodequeretaro.gob.mx')return '市府招牌许可';
  if(host==='walmart.com.mx')return '沃尔玛门店';
  if(host==='periodicocorreo.com.mx')return '当地报道';
  if(host==='repositorio.veracruz.gob.mx')return '州政府公开票据';
  if(host==='operadoracolima.com')return '运营商门店表';
  if(host==='cupones.mcdonalds.com.mx')return '品牌餐厅名单';
  if(host==='mcdonalds.com.mx'&&/gran-plaza-kap/.test(url.pathname))return 'KAP 店页';
  if(host==='mcdonalds.com.mx'&&/papagayo-027/.test(url.pathname))return '027 店页';
  if(host==='web.didiglobal.com')return 'DiDi Food';
  if(host==='rappi.com.mx')return 'Rappi';
  if(host==='diarioavanzada.com.mx'||host==='colimanoticias.com')return '当地报道';
  if(host==='new-food.bolt.eu')return 'Bolt Food';
  if(host==='github.com')return '仓库记录';
  if(kfcSources.has(host))return '肯德基官网';
  if(mcdSources.has(host))return '麦当劳官网';
  return host;
}

export function sourceLinks(entry:Correction|Removal,withSheet=false){
  const street=doors.has(entry.id)&&'precision' in entry?entry:null;
  const items=evidenceLinks(entry).map(({href},i)=>{
    const url=new URL(href);
    const title=street&&url.hostname==='www.openstreetmap.org'?
      url.pathname==='/'+street.source_id?(street.precision==='building'?'建筑轮廓':'地块轮廓'):
      i===2?'相邻道路':sourceName(url):sourceName(url);
    return {href,site:url.hostname,title,sheet:false};
  });
  if(withSheet)items.push(...reviewLinks(entry.review_file,'核对表','review_file')
    .map(l=>{
      const labels:Record<string,string>={
        'review.csv':'核查记录','sites.csv':'选址依据','documents.csv':'名单索引',
        'places.geojson':'地图轮廓','notice-lookup.csv':'公示索引','cn-kfc.csv':'区域目录',
        'evidence.csv':'证据表','extra.csv':'新增记录','remove.csv':'移出记录',
        'duplicates.csv':'重号核查','conflicts.csv':'地址冲突','observations.csv':'名录摘录','checks.csv':'距离核算','footprints.geojson':'建筑轮廓','README.md':'核查说明'
      };
      return {...l,title:labels[l.href.split('/').at(-1)!]||l.title,site:'github.com',sheet:true};
    }));
  const used=new Map<string,number>();
  return items.map(l=>{
    if(items.filter(o=>o.title===l.title).length===1)return l;
    const n=(used.get(l.title)??0)+1;
    used.set(l.title,n);
    return {...l,title:l.title+' '+n};
  });
}
