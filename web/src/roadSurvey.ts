import {unzlibSync,strFromU8} from 'fflate';
import {type Field,type ReliefView,projectRelief} from './relief';

export const modes=['sphere','baseline','strict','detour','near'] as const;
export type Rule=typeof modes[number];
export type XY=[number,number];
export type Station={
  city:string; name:string; id:string; pitch:string;
  store:XY; street:XY; near:XY; streetMM:number; nearMM:number;
};
export type Line={pair:string;mm:number;xy:XY[]};
export type Trip={
  order:string; mm:number; overlap:number; repeats:XY[];
  legs:Line[]; edges:number; vertices:number; beats:number[];
};
export type Detail='loop'|'j1'|'j2'|'D'|'B'|'G';
type Focus={
  studs:XY[]; ring:XY[]; old:XY[]; new:XY[];
  clips:Record<Detail,[number,XY[]][]>; ports:Record<string,XY[]>;
};
export type Iceland={
  stops:Record<string,Station>; cases:Record<Rule,Trip>; focus:Focus;
  grid:Field; time:string; attribution:string;
};
export type Pack=Iceland&{photo:HTMLImageElement;chimes:Int16Array};
type Wire={data:string;url:string;bells:string};
declare global {interface Window {FEAST_ROADS?:Wire}}
const unpack=(base64:string)=>unzlibSync(Uint8Array.from(atob(base64),s=>s.charCodeAt(0)));

export function unpackRoads({data,bells}:Wire){
  const info=JSON.parse(strFromU8(unpack(data))) as Omit<Iceland,'grid'>&{grid:Omit<Field,'mesh'>&{mesh:string}};
  const grid={...info.grid,mesh:unpack(info.grid.mesh)};
  const chimes=new Int16Array(unpack(bells).buffer);
  if(chimes.length!==8*36000||grid.mesh.length!==grid.cols*grid.rows)throw Error('Bad road study dimensions');
  return {...info,grid,chimes};
}

let cached:Promise<Pack>|undefined;
export function loadRoads(){
  if(!cached){
    cached=(async()=>{
      if(!window.FEAST_ROADS){
        await new Promise<void>((resolve,reject)=>{
          const tag=document.createElement('script');
          tag.src='./terrain/roads.js?v=130';
          tag.onload=()=>{tag.remove();resolve()};
          tag.onerror=()=>{tag.remove();reject(Error('Missing road study'))};
          document.head.appendChild(tag);
        });
      }
      const source=window.FEAST_ROADS!;
      const photo=new Image();
      photo.src=source.url;
      const info=unpackRoads(source);
      await photo.decode();
      return {...info,photo};
    })().catch(e=>{cached=undefined;throw e});
  }
  return cached;
}

export const whichPin=(rule:Rule)=>rule==='sphere'?'store':rule==='near'?'near':'street';
export function stations(sheet:Iceland,rule:Rule,width:number,height:number,tilt:number){
  const view:ReliefView={cx:.5,cy:.50,span:.982,angle:tilt,width,height};
  const xy=([x,y]:XY)=>projectRelief(sheet.grid,view,x/sheet.grid.w,y/sheet.grid.h);
  const compact=width<500;
  const labels:Record<string,XY>=compact
    ? {A:[.90,.60], B:[.685,.38], C:[.345,.64], D:[.605,.185],
       E:[.51,.64],F:[.085,.425],G:[.272,.34],H:[.385,.155]}
    : {A:[.918,.616], B:[.6,.388], C:[.374,.604], D:[.601,.205],
       E:[.49,.584],F:[.085,.463],G:[.342,.323],H:[.417,.19]};
  const markers=[...sheet.cases[rule].order].map(name=>{
    const [x,y]=xy(sheet.stops[name][whichPin(rule)]);
    const [u,v]=labels[name];
    return {name,x,y,lx:u*width,ly:v*height};
  });
  const paths=sheet.cases[rule].legs.map(leg=>leg.xy.map(xy));
  return {view,markers,paths,xy};
}

export function between(path:XY[],where:number):XY{
  let d=0;
  const cumulative=path.map(([x,y],i)=>{
    if(i>0)d+=Math.hypot(path[i-1][0]-x,path[i-1][1]-y);
    return d;
  });
  if(d<=0||where<=0)return path[0];
  if(where>=1)return path.at(-1)!;
  const k=cumulative.findIndex(z=>z>=where*d);
  const t=(where*d-cumulative[k-1])/(cumulative[k]-cumulative[k-1]);
  return [path[k-1][0]*(1-t)+path[k][0]*t,path[k-1][1]*(1-t)+path[k][1]*t];
}

export function passage(beats:number[],t:number){
  const index=Math.max(0,beats.filter(b=>b<=t).length-1);
  const part=index===beats.length-1?0:Math.max(0,(t-beats[index])/(beats[index+1]-beats[index]));
  return index+Math.min(1,part);
}

export const available:Record<Rule,Detail[]>={
  sphere:[],baseline:['loop'],strict:['j1','j2'],detour:[],near:['D','B','G']
};
export function detailView(sheet:Iceland,rule:Rule,spot:Detail){
  const {cases,focus,stops}=sheet;
  const loc=spot==='loop'?[56031.4,16245] as XY:spot==='j1'?cases.strict.repeats[0]:
    spot==='j2'?cases.strict.repeats[1]:stops[spot].near;
  const port=focus.ports[spot];
  const half=port?131:spot==='loop'?59:110;
  const centre:XY=port?between([loc,stops[spot].store,...port],.51):loc;
  const itinerary=cases[rule];
  const legs=itinerary.legs.filter(leg=>{
    if(port)return leg.pair.includes(spot);
    const [x,y]=spot==='loop'?focus.studs[0]:loc;
    return leg.xy.some(p=>p[0]===x&&p[1]===y);
  });
  return {loc,port,legs,half,centre,context:focus.clips[spot]};
}

// Use the glass instrument from the film. One explicitly requested playback
// schedules all notices on the audio clock, including if animation is reduced.
export class Chimes {
  private generation=0;
  context:AudioContext|undefined;
  channels=new Map<string,AudioBuffer>();
  sources:AudioBufferSourceNode[]=[];
  constructor(private pcm:Int16Array){}
  stop(){
    this.generation++;
    for(const voice of this.sources)voice.stop();
    this.sources=[];
  }
  async play(order:string,beats:number[]){
    this.stop();
    const guard=this.generation;
    const ctx=this.context??=new AudioContext();
    if(ctx.state!=='running')await ctx.resume();
    if(guard!==this.generation||ctx.state==='closed')return null;
    const start=ctx.currentTime+.04;
    [...order].forEach((key,i)=>{
      let buffer=this.channels.get(key);
      if(!buffer){
        buffer=ctx.createBuffer(1,36000,24000);
        const offset='ABCDEFGH'.indexOf(key)*36000;
        const mono=buffer.getChannelData(0);
        for(let j=0;j<mono.length;j++)mono[j]=this.pcm[j+offset]/32768;
        this.channels.set(key,buffer);
      }
      const node=ctx.createBufferSource();
      node.buffer=buffer;
      node.connect(ctx.destination);
      node.start(start+beats[i]);
      this.sources.push(node);
    });
    return ()=>ctx.currentTime-start;
  }
  close(){
    this.stop();
    if(this.context)void this.context.close();
  }
}
