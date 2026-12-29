import qr from 'qrcode-generator';
import {cityLabel,editionNames,fmt,type Edition,type Route,type Stop} from './data';
import {initPlanet,project,type View} from './planet';
import burger from './burger.webp';
import bucket from './bucket.webp';
import mark from '../public/icon.svg';

export type CardInput={route:Route;version:Edition;seq:Stop[];total:number;custom:boolean;areas:number};
export const dimensions=[1200,1500] as const;
export const atlasURL='https://boulea7.github.io/one-way-feast/';
export function cardLink({route,version,custom,seq}:CardInput){
  // Never copy tracking parameters, local addresses or temporary playback state.
  const url=new URL(atlasURL);
  url.searchParams.set('edition',version);
  if(route!=='both')url.searchParams.set('route',route);
  if(custom)url.searchParams.set('from',seq[0].id);
  return url.href;
}
export const station=(s:Stop)=>cityLabel(s)||(s.nearby?s.nearby[0]+' 附近':s.region||s.country);
export const stationArea=(s:Stop)=>
  s.cc==='US'&&['HI','Hawaii'].includes(s.region)?s.country+' · 夏威夷':s.country;
export const cardName=(p:CardInput,reverse=false)=>['one-way-feast',p.route,p.version,p.seq[0].id].join('-')+(reverse?'-reverse':'')+'.png';
export const bearingOf=(s:Stop,opposite:boolean)=>{
  // Place the departure to the right, leaving the dense westward leg visible.
  const lon=s.lon-48+(opposite?180:0);
  const lat=Math.max(-42,Math.min(42,s.lat));
  return {lon,lat:opposite?-lat:lat};
};
const ink='#101111',yellow='#ffbc0d',red='#e4002b',white='#ffffff',cream='#f7f4ef';
const sans='"Speedee","AkzidenzGroteskBQ","Feast Sans","PingFang SC","Microsoft YaHei","Noto Sans CJK SC",system-ui,sans-serif';
const narrow='"Kentucky Stripes","Kentucky Fried Stripes","Kentucky Fried Bold","Kentucky","Feast Condensed",sans-serif';
const caps='"Feast Wordmark",'+sans;
const mono='Plex,monospace';
type Ctx=CanvasRenderingContext2D;

function code(ctx:Ctx,url:string,x:number,y:number,width:number){
  const matrix=qr(0,'M');
  matrix.addData(url,'Byte');matrix.make();
  const n=matrix.getModuleCount(),unit=Math.floor(width/(n+8));
  const inset=Math.floor((width-n*unit)/2);
  ctx.fillStyle=white;ctx.fillRect(x,y,width,width);
  ctx.fillStyle=ink;
  for(let i=0;i<n;i++)for(let j=0;j<n;j++){
    if(matrix.isDark(i,j))ctx.fillRect(x+inset+j*unit,y+inset+i*unit,unit,unit);
  }
}
async function resource(src:string){
  const img=new Image();
  img.src=src;
  await img.decode();
  return img;
}
const cardFonts=[['850',caps,'单程食旅'],['700',narrow,'0123456'],['850',sans,'01234567'],['400',mono,'ABC']];

export async function paintCard(p:CardInput,reverse=false){
  const {route,version,seq,total,custom,areas}=p;
  const first=seq[0],last=seq[seq.length-1];
  const canvas=document.createElement('canvas');
  [canvas.width,canvas.height]=dimensions;
  const ctx=canvas.getContext('2d');
  if(!ctx)throw Error('Canvas unavailable');
  const earth=document.createElement('canvas');
  const view:View={...bearingOf(first,reverse),size:1050,zoom:1.12,step:-1,dim:false,lines:true,print:true};
  const plate=new Promise<void>((resolve,reject)=>{
    // The renderer uses the bundled Natural Earth texture and the selected route,
    // so the exported artwork works offline and never needs a tile service.
    const planet=initPlanet(earth,seq,()=>{
      try{planet!.paint(view);resolve()}catch(error){reject(error)}
      finally{planet?.destroy()}
    },'2d',err=>{planet?.destroy();reject(err)});
    if(!planet)reject(Error('Missing terrain renderer'));
  });
  const [logo,meal,bird]=await Promise.all([resource(mark),resource(burger),resource(bucket),plate,
    ...cardFonts.map(([weight,family,sample])=>document.fonts.load(weight+' 48px '+family,sample))]);
  const kfc=route==='kfc',both=route==='both';
  const bg=both?ink:kfc?red:yellow,fg=route==='mcd'?ink:white;
  const label=both?yellow:fg;
  const type=(text:string,x:number,y:number,size:number,color=fg,weight=750,family=sans,max=1050,align:CanvasTextAlign='left')=>{
    ctx.fillStyle=color;ctx.textAlign=align;
    ctx.font=weight+' '+size+'px '+family;
    ctx.fillText(text,x,y,max);
  };
  const line=(x1:number,y1:number,x2:number,y2:number,color:string,width=2)=>{
    ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.lineWidth=width;ctx.strokeStyle=color;ctx.stroke();
  };
  const disk=(x:number,y:number,r:number,color:string)=>{
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
  };
  const drawFood=(img:HTMLImageElement,x:number,y:number,w:number)=>{
    ctx.save();ctx.shadowColor='#13080048';ctx.shadowOffsetY=12;ctx.shadowBlur=14;
    ctx.drawImage(img,x,y,w,w*img.naturalHeight/img.naturalWidth);ctx.restore();
  };
  ctx.fillStyle=bg;ctx.fillRect(0,0,1200,1500);
  disk(96,94,43,white);ctx.drawImage(logo,64,62,64,64);
  type('单程食旅',159,112,49,fg,850,caps);
  type('ONE WAY FEAST',395,107,30,fg,750);
  type('0'+(both?1:kfc?3:2)+'   /   03',932,107,31,fg,400,mono,330,'right');
  for(let i=0;i<3;i++){
    ctx.fillStyle=both?[yellow,white,red][i]:fg;
    ctx.fillRect(1001+i*54,0,28,130);
  }
  line(64,169,1136,169,fg+'55');
  if(kfc){
    // Give the condensed figures the same measure as the other tickets.
    ctx.font='700 227px '+narrow;
    const width=ctx.measureText(fmt(total)).width;
    ctx.save();ctx.translate(48,365);ctx.scale(Math.min(1.33,840/Math.max(1,width)),1);
    type(fmt(total),0,0,227,fg,700,narrow);ctx.restore();
  }else type(fmt(total),48,365,211,fg,850,sans,852);
  type('公里',1134,359,80,label,850,caps,205,'right');
  type('KM',1132,256,36,label,400,mono,150,'right');
  const size=752,ex=438,ey=379;
  ctx.save();
  ctx.shadowColor=route==='mcd'?'#67300067':'#0007';ctx.shadowOffsetY=26;ctx.shadowBlur=48;
  ctx.drawImage(earth,ex,ey,size,size);
  ctx.restore();
  const [x,y,z]=project(view,first.xyz);
  if(z>.05){
    const X=ex+x*size/view.size,Y=ey+y*size/view.size;
    if(first.brand==='mcd'){
      disk(X,Y,18,white);disk(X,Y,13,ink);disk(X,Y,7,yellow);
    }else{
      for(const [radius,color] of [[17,white],[12,ink],[7,red]] as const){
        ctx.beginPath();ctx.roundRect(X-radius,Y-radius,2*radius,2*radius,radius*.24);
        ctx.fillStyle=color;ctx.fill();
      }
    }
  }
  type(both?'两家':'只吃',64,544,97,fg,850,caps,354);
  type(both?'一起':kfc?'肯德基':'麦当劳',64,666,108,label,850,caps,350);
  type(both?'BOTH BRANDS':kfc?'KFC':'McDONALD’S',68,727,37,fg,800,kfc?narrow:sans,344);
  if(route!=='mcd')drawFood(bird,both?216:65,765,both?181:214);
  if(!kfc)drawFood(meal,53,both?790:745,both?200:242);
  type(editionNames[version]+'  /  '+(custom?'自选起点':'预设路线'),65,1029,31,fg,600,sans,415);
  // The perforated stub carries the complete route, not just the visible hemisphere.
  const paper=kfc?cream:white;
  ctx.fillStyle=paper;ctx.fillRect(0,1087,1200,413);
  ctx.setLineDash([12,12]);line(0,1087,1200,1087,bg,8);ctx.setLineDash([]);
  type('起点  FROM',66,1164,28,'#595959',650);
  type('终点  TO',493,1164,28,'#595959',650);
  const fit=(value:string,x:number,subtitle=false)=>{
    const max=subtitle?354:332,weight=subtitle?550:800;
    const minSize=subtitle?24:36;
    let size=subtitle?32:61;
    ctx.font=weight+' '+size+'px '+sans;
    const width=ctx.measureText(value).width;
    if(width>max){
      size=Math.max(minSize,Math.floor(size*max/width));
      ctx.font=weight+' '+size+'px '+sans;
      if(ctx.measureText(value).width>max){
        const letters=Array.from(value);
        while(letters.length&&ctx.measureText(letters.join('')+'…').width>max)letters.pop();
        value=letters.join('').trimEnd()+'…';
      }
    }
    type(value,x,subtitle?1300:1244,size,subtitle?'#454545':ink,weight,sans,max);
  };
  fit(station(first),63);fit(station(last),490);
  line(407,1219,462,1219,ink,5);line(462,1219,442,1200,ink,5);line(462,1219,442,1238,ink,5);
  fit(stationArea(first),66,true);fit(stationArea(last),493,true);
  line(65,1338,831,1338,'#0003');
  type(fmt(seq.length)+' 站   ·   '+fmt(areas)+' 个国家和地区',65,1401,42,ink,780,sans,798);
  type('球面估算 · 门店不全',65,1461,30,'#454545',560,sans,268);
  type('© OpenStreetMap contributors · ODbL',352,1461,30,'#454545',570,sans,506);
  code(ctx,cardLink(p),880,1124,274);
  type('扫码打开路线',1017,1451,31,ink,750,sans,260,'center');
  return canvas;
}
