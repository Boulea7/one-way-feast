/** Standalone 0.01° coordinate pairs, intentionally kept out of the tour. */
import {position, type Stop} from './data';

export type Gap=0|5|20;
export type Match={stop:Stop;seq:number;km:number};
export type Category='restaurant_name'|'review'|'excluded';
export type Filter=Category|'all';
export type DirectoryRow=[
  id:string,region:string,city:string,alias:string,name:string,category:Category,
  reason:string,northHundredths:number,eastHundredths:number,
];
export type DirectoryRows={
  places:DirectoryRow[];
  citations?:Record<string,string>;
  comparisons:[region:string,menuCount:number,url:string][];
};
export const categories:Record<Filter,string>={
  all:'全部',restaurant_name:'餐厅线索',review:'待核实',excluded:'其他记录'
};
export const reasons:Record<string,string>={
  restaurant:'名称含餐厅',brand:'名称含品牌',drive_through:'车速取标记',
  coffee:'咖啡',other_concept:'其他品牌或业态',mobile_or_event:'临时或流动',
  delivery_or_pickup:'配送或取餐',dessert_or_drink:'甜品或饮料',inactive_or_test:'停业或测试提示',
  weak_name:'店名信息有限',secondary_id:'疑似附属编号',limited_format:'特殊经营形式',
  access_check:'准入待核',
};
export type Place={
  id:string;region:string;city:string;alias:string;name:string;category:Category;
  reason:string;lat:number;lon:number;cell:number;search:string;
};
export type Group={cell:number;lat:number;lon:number;items:Place[]};
export type Directory=ReturnType<typeof readDirectory>;
export type Result=ReturnType<typeof findPlaces>;
const clean=(x:string)=>x.normalize('NFKC').toLowerCase().replace(/[\s'’_-]+/gu,'');
export const cellNumber=(lat:number,lon:number)=>lat*100000+lon;
export const degree=(angle:number)=>(angle/100).toFixed(2)+'°';
export const coordinates=(p:Group)=>degree(p.lat)+' N   '+degree(p.lon)+' E';
export const locality=(p:Place)=>p.region===p.alias?p.alias:p.region+' · '+p.alias;

/**
 * A sorted latitude index over unit vectors. Squared chord distance is
 * monotone in great-circle distance over the whole sphere. Visit neighbours
 * in order of absolute y offset: its square lower-bounds every remaining
 * chord, so we can stop early without excluding cross-border or polar hits.
 */
export function closestStops(cells:Iterable<Group>,route:readonly Stop[]){
  if(!route.length)throw Error('No KFC stops for comparison');
  const sorted=route.map((stop,i)=>({stop,seq:i+1,y:stop.xyz[1]})).sort((a,b)=>a.y-b.y);
  const matches=new Map<number,Match>();
  for(const cell of cells){
    const [x,y,z]=position(cell.lat/100,cell.lon/100);
    let lo=0,hi=sorted.length;
    while(lo<hi){
      const mid=(lo+hi)>>>1;
      if(sorted[mid].y<y)lo=mid+1;
      else hi=mid;
    }
    let left=lo-1,right=lo,nearest=sorted[0],best=Infinity;
    while(left>=0||right<sorted.length){
      const a=left>=0?y-sorted[left].y:Infinity;
      const b=right<sorted.length?sorted[right].y-y:Infinity;
      const dy=Math.min(a,b);
      if(dy*dy>best)break;
      const candidate=a<b?sorted[left--]:sorted[right++];
      const xyz=candidate.stop.xyz;
      const d2=(xyz[0]-x)**2+dy*dy+(xyz[2]-z)**2;
      if(d2<best||(d2===best&&candidate.seq<nearest.seq)){
        best=d2;nearest=candidate;
      }
    }
    matches.set(cell.cell,{stop:nearest.stop,seq:nearest.seq,
      km:12742.0176*Math.asin(Math.min(1,Math.sqrt(best)/2))});
  }
  return matches;
}

export function readDirectory({places,comparisons,citations}:DirectoryRows,route?:readonly Stop[]){
  const regions=new Map<string,{total:number;menu:number;url:string}>();
  for(const [region,n,url] of comparisons)regions.set(region,{total:0,menu:n,url});
  const cells=new Map<number,Group>();
  const exact=new Map<string,Place[]>();
  const all=places.map(([id,region,city,alias,name,category,reason,lat,lon])=>{
    const cell=cellNumber(lat,lon);
    const labels=new Set([id,region,city,alias,region+alias,region+'省'+alias,alias+'市'].map(clean));
    const search=[...labels,clean(name)].join(' ');
    const item={id,region,city,alias,name,category,reason,lat,lon,cell,search};
    for(const label of labels){
      const known=exact.get(label);
      if(known)known.push(item);
      else exact.set(label,[item]);
    }
    regions.get(region)!.total++;
    const group=cells.get(cell);
    if(group)group.items.push(item);
    else cells.set(cell,{cell,lat,lon,items:[item]});
    return item;
  });
  const matches=route?closestStops(cells.values(),route):new Map<number,Match>();
  const evidence=new Map<string,Match>();
  const references=new Map<string,string>();
  const exceptions:Place[]=[];
  if(route&&citations){
    const byStop=new Map(route.map((stop,i)=>[stop.id,{stop,seq:i+1}]));
    for(const origin of all){
      const id=citations[origin.id];
      if(!id)continue;
      const entry=byStop.get(id);
      if(!entry||entry.stop.cc!=='CN'||entry.stop.brand!=='kfc'||references.has(id))
        throw Error('Check KFC station '+id);
      const [x,y,z]=position(origin.lat/100,origin.lon/100);
      const [u,v,w]=entry.stop.xyz;
      const km=12742.0176*Math.asin(Math.min(1,.5*Math.hypot(x-u,y-v,z-w)));
      evidence.set(origin.id,{...entry,km});
      references.set(id,origin.id);
      if(matches.get(origin.cell)!.stop.id!==id)exceptions.push(origin);
    }
    if(evidence.size!==Object.keys(citations).length)throw Error('Unknown directory numbers');
    // Start with the two Guangzhou unit 101s. Keep a stable order for the rest.
    const first=(code:string)=>['GZ3159','MAI007','HZ3195'].indexOf(code);
    const score=(p:Place)=>first(p.id)===-1?3:first(p.id);
    exceptions.sort((a,b)=>score(a)-score(b)||a.id.localeCompare(b.id,'en'));
  }
  return {all,cells,regions,exact,matches,evidence,references,exceptions,menu:comparisons.reduce((sum,[,n])=>sum+n,0)};
}


export function findPlaces(index:Directory,region:string,query:string,filter:Filter,gap:Gap=0){
  const tokens=query.trim().split(/\s+/).map(clean).filter(Boolean);
  const counts:Record<Filter,number>={all:0,restaurant_name:0,review:0,excluded:0};
  const byCell=new Map<number,Group>();
  let records=0,matchedRows=0;
  if(gap&&index.matches.size!==index.cells.size)throw Error('Directory comparison is incomplete');
  // A full city label should match its own records. "Xi'an" also occurs
  // inside "Xianyang", and businesses in other cities can share the name.
  const matched=index.exact.get(clean(query));
  for(const place of matched??index.all){
    if(region&&region!==place.region)continue;
    if(!matched&&tokens.length&&!tokens.every(word=>place.search.includes(word)))continue;
    matchedRows++;
    if(gap&&index.matches.get(place.cell)!.km<=gap)continue;
    counts.all++;
    counts[place.category]++;
    if(filter!=='all'&&filter!==place.category)continue;
    records++;
    const group=byCell.get(place.cell);
    if(group)group.items.push(place);
    else byCell.set(place.cell,{cell:place.cell,lat:place.lat,lon:place.lon,items:[place]});
  }
  const groups=Array.from(byCell.values());
  groups.sort(gap
    ?(a,b)=>index.matches.get(b.cell)!.km-index.matches.get(a.cell)!.km||b.items.length-a.items.length
    :(a,b)=>b.items.length-a.items.length);
  return {records,counts,groups,matchedRows,gap,matches:index.matches};
}

export function nearby(index:Directory,center:Group){
  return Array.from({length:25},(_,i)=>{
    const north=center.lat+2-Math.floor(i/5),east=center.lon+i%5-2;
    return index.cells.get(cellNumber(north,east));
  });
}

type Plane={x:number;y:number};
export type Dot=Plane&{group:Group};
// Orthographic view of the reported values. The grid is not georeferenced
// against a basemap because the origin of the published coordinates is unknown.
const rad=Math.PI/18000;
export function project(groups:Group[],w:number,h:number){
  let minLat=9000,maxLat=-9000,minLon=18000,maxLon=-18000;
  for(const g of groups){
    minLat=Math.min(minLat,g.lat);maxLat=Math.max(maxLat,g.lat);
    minLon=Math.min(minLon,g.lon);maxLon=Math.max(maxLon,g.lon);
  }
  if(!groups.length)return null;
  const latitude=(minLat+maxLat)/2,longitude=(minLon+maxLon)/2;
  const north=Math.sin(latitude*rad),vertical=Math.cos(latitude*rad);
  const globe=(lat:number,lon:number):Plane=>{
    const dy=lat*rad,dx=(lon-longitude)*rad;
    return {x:Math.cos(dy)*Math.sin(dx),y:north*Math.cos(dy)*Math.cos(dx)-vertical*Math.sin(dy)};
  };
  let x0=1,y0=1,x1=-1,y1=-1;
  const dots=groups.map(group=>{
    const {x,y}=globe(group.lat,group.lon);
    x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
    return {x,y,group};
  });
  const pad=Math.min(24,w/15,h/12);
  const k=Math.min((w-2*pad)/Math.max(x1-x0,9*rad),(h-2*pad)/Math.max(y1-y0,9*rad));
  const px=(x:number)=>w/2+k*(x-(x0+x1)/2);
  const py=(y:number)=>h/2+k*(y-(y0+y1)/2);
  for(const dot of dots){dot.x=px(dot.x);dot.y=py(dot.y)}
  const map=(lat:number,lon:number)=>{
    const {x,y}=globe(lat,lon);
    return {x:px(x),y:py(y)};
  };
  const step=[1,2,5,10,20,50,100,200,500,1000,2000].find(d=>d*rad*k>=41)??2000;
  const marks=(min:number,max:number)=>Array.from({length:Math.ceil((max-min)/step)+11},
    (_,i)=>step*(Math.floor(min/step)+i-5));
  return {dots,map,lats:marks(minLat,maxLat),lons:marks(minLon,maxLon),step};
}


function glow(color:string){
  const sprite=document.createElement('canvas');
  sprite.width=sprite.height=60;
  const brush=sprite.getContext('2d')!;
  const g=brush.createRadialGradient(30,30,0,30,30,30);
  g.addColorStop(0,color+'c9');g.addColorStop(.19,color+'65');g.addColorStop(.55,color+'21');g.addColorStop(1,color+'00');
  brush.fillStyle=g;brush.fillRect(0,0,60,60);
  return sprite;
}

function labelCities(ctx:CanvasRenderingContext2D,dots:Dot[],w:number,h:number){
  // Labels use a true directory point near the centre of each city cluster.
  // Search the empty margin on either side before placing a leader.
  const cities=new Map<string,{x:number;y:number;items:Dot[];name:string}>();
  const crowded=new Set<number>();
  for(const d of dots){
    crowded.add(Math.round(d.y/8)*10000+Math.round(d.x/8));
    for(const p of d.group.items){
      const key=locality(p);
      const city=cities.get(key)??{x:0,y:0,items:[] as Dot[],name:p.alias};
      city.x+=d.x;city.y+=d.y;city.items.push(d);cities.set(key,city);
    }
  }
  if(cities.size<2)return;
  const top=[...cities.values()].sort((a,b)=>b.items.length-a.items.length);
  ctx.font='500 11px "PingFang SC","Microsoft YaHei",sans-serif';
  ctx.textBaseline='middle';
  const labels:{x:number;y:number;left:number;right:number;ty:number}[]=[];
  for(const c of top){
    const {x,y}=nearestDot(c.items,c.x/c.items.length,c.y/c.items.length)??c.items[0];
    if(labels.some(a=>Math.hypot(a.x-x,a.y-y)<Math.min(w/7,54)))continue;
    const width=ctx.measureText(c.name).width;
    const direction=x>=w*.54?1:-1;
    let placed=false;
    for(let length=31;length<Math.min(w*.25,135)&&!placed;length+=12){
      for(const vertical of [-17,17,-29,29,-40,40]){
        const ox=x+direction*length,oy=y+vertical;
        const left=ox+(direction>0?6:-6-width),right=left+width;
        if(left<6||right>w-6||oy<11||oy>h-11)continue;
        if(labels.some(a=>Math.abs(a.ty-oy)<25&&a.left<right+20&&a.right>left-20))continue;
        let busy=false;
        for(let i=Math.round((left-6)/8);i<=Math.round((right+6)/8);i++)for(let j=-1;j<=1;j++){
          if(crowded.has((Math.round(oy/8)+j)*10000+i))busy=true;
        }
        if(busy)continue;
        labels.push({x,y,left,right,ty:oy});
        ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(ox-8*direction,oy);ctx.lineTo(ox,oy);
        ctx.lineWidth=.85;ctx.strokeStyle='#eae8e7a6';ctx.stroke();
        ctx.beginPath();ctx.arc(x,y,2.2,0,Math.PI*2);
        ctx.fillStyle='#fff2c9';ctx.fill();ctx.strokeStyle='#2f2c29';ctx.stroke();
        ctx.lineWidth=2;ctx.lineJoin='round';ctx.strokeStyle='#201e1cec';
        ctx.strokeText(c.name,left,oy);ctx.fillStyle='#f9f8f8';ctx.fillText(c.name,left,oy);
        placed=true;
        break;
      }
    }
    if(labels.length>=(w<380?5:8))break;
  }
}

export function drawDirectory(canvas:HTMLCanvasElement,groups:Group[]):Dot[]{
  const ctx=canvas.getContext('2d');
  if(!ctx)return [];
  const w=canvas.clientWidth,h=canvas.clientHeight;
  if(!w||!h)return [];
  const device=Math.min(window.devicePixelRatio||1,2);
  canvas.width=Math.round(w*device);canvas.height=Math.round(h*device);
  ctx.scale(canvas.width/w,canvas.height/h);
  const grid=project(groups,w,h);
  if(!grid)return [];
  const {dots,map,lats,lons,step}=grid;
  ctx.beginPath();
  for(const lat of lats)for(let i=0;i<=64;i++){
    const {x,y}=map(lat,lons[0]+i*step*(lons.length-1)/64);
    if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y);
  }
  for(const lon of lons)for(let i=0;i<=64;i++){
    const {x,y}=map(lats[0]+i*step*(lats.length-1)/64,lon);
    if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y);
  }
  ctx.strokeStyle='#cbc7c423';ctx.lineWidth=.8;ctx.stroke();
  ctx.fillStyle='#d3cfcc44';
  for(const lat of lats)for(const lon of lons){
    const {x,y}=map(lat,lon);
    ctx.fillRect(x-.75,y-.75,1.5,1.5);
  }
  const warm=glow('#e4002b'),cool=glow('#f7f4ef');
  const spread=Math.max(1,Math.min(3,15/Math.sqrt(dots.length)));
  // Limit additive glow by screen area, not by city population. Every
  // coordinate is drawn at its own projected location below.
  const lights=new Set<number>();
  const dense=dots.length>900;
  ctx.globalAlpha=dense?.38:.58;
  for(const d of dots){
    const id=Math.round(d.x/5)+10000*Math.round(d.y/5);
    if(lights.has(id))continue;
    lights.add(id);
    const size=spread*(7+Math.sqrt(d.group.items.length));
    ctx.drawImage(d.group.items.length>1?warm:cool,d.x-size,d.y-size,2*size,2*size);
  }
  ctx.globalAlpha=1;
  // Draw individual points before glowing shared cells to preserve dense areas.
  for(let i=dots.length-1;i>=0;i--){
    const {x,y,group}=dots[i];
    const n=group.items.length;
    const r=n===1?.83:1.05+.22*Math.sqrt(n);
    const radius=r*spread*(dense?Math.min(.8,w/550):1);
    ctx.fillStyle=n>1?'#ff4f5ef8':'#fffdf2df';
    ctx.beginPath();ctx.arc(x,y,radius,0,Math.PI*2);ctx.fill();
  }
  labelCities(ctx,dots,w,h);
  return dots;
}

export function nearestDot(dots:Dot[],x:number,y:number){
  let nearest:Dot|undefined,sq=16**2;
  for(const point of dots){
    const d=(point.x-x)**2+(point.y-y)**2;
    if(d<sq){sq=d;nearest=point}
  }
  return nearest;
}

export type PlotPoint={x:number;y:number};
type StationMark={point:PlotPoint;label:PlotPoint;key:string};

// A local azimuthal equidistant drawing. The origin is the unmodified grid
// pair, not a POI or a restaurant. Distances from it are true spherical arcs.
export function evidencePlot(focus:Place,cited:Match,closest:Match){
  const both=cited.stop.id!==closest.stop.id;
  const toRad=Math.PI/180;
  const phi1=focus.lat/100*toRad;
  function xy(hit:Match):PlotPoint{
    const phi2=hit.stop.lat*toRad;
    const lon=(hit.stop.lon-focus.lon/100)*toRad;
    const east=Math.sin(lon)*Math.cos(phi2);
    const north=Math.cos(phi1)*Math.sin(phi2)-Math.sin(phi1)*Math.cos(phi2)*Math.cos(lon);
    const theta=Math.atan2(east,north);
    return {x:hit.km*1000*Math.sin(theta),y:-hit.km*1000*Math.cos(theta)};
  }
  const raw=[{x:0,y:0},xy(cited)];
  if(both)raw.push(xy(closest));
  const xs=raw.map(p=>p.x),ys=raw.map(p=>p.y);
  const minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
  const scale=Math.min(232/Math.max(.001,maxX-minX),144/Math.max(.001,maxY-minY));
  const coords=raw.map(({x,y})=>({x:198+(x-(minX+maxX)/2)*scale,y:126+(y-(minY+maxY)/2)*scale}));
  const norm=(a:PlotPoint,b:PlotPoint)=>Math.hypot(b.x-a.x,b.y-a.y);
  // Labels live outside the measured geometry. Choose measured offsets,
  // never displace a real point to separate overlapping badges.
  const badges:StationMark[]=[];
  for(const [i,point] of coords.entries()){
    let label:PlotPoint|undefined,score=-Infinity;
    for(const r of [30,38,46,53])for(let s=0;s<16;s++){
      const a=Math.PI*s/8;
      const q={x:point.x+r*Math.cos(a),y:point.y-r*Math.sin(a)};
      if(q.x<42||q.x>353||q.y<19||q.y>224)continue;
      const near=Math.min(...coords.filter(p=>p!==point).map(p=>norm(p,q)));
      const room=Math.min(80,...badges.map(p=>norm(p.label,q)));
      if(room<49||near<32)continue;
      let crossing=0;
      for(const p of coords.slice(1)){
        const start=coords[0],dx=p.x-start.x,dy=p.y-start.y;
        const k=Math.max(0,Math.min(1,((q.x-start.x)*dx+(q.y-start.y)*dy)/(dx*dx+dy*dy||1)));
        if(norm({x:start.x+dx*k,y:start.y+dy*k},q)<22)crossing++;
      }
      const quality=.4*Math.min(near,68)+.35*room-1.8*r-120*crossing-7*Math.abs(Math.sin(2*a));
      if(quality>score){label=q;score=quality}
    }
    if(!label)throw Error('Cannot place grid badge '+focus.id);
    badges.push({key:['格点','A','B'][i],point,label});
  }
  const bar=[500,250,200,100,50,25,20,10,5,2,1].find(m=>m*scale<=70)??1;
  return {badges,bar,pixels:bar*scale,scale};
}
