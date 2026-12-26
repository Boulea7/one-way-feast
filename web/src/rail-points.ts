// Frozen example on the 24,159-stop KFC supplement. Regenerate via interlocking.test.mjs.
import proof from './interlocking.json';

export const {stations,changes,blocks,states,min_between_km:separation}=proof;
export type Zone=keyof typeof changes;
export type Block=keyof typeof blocks;
export type Station=typeof stations[number];
export type State=typeof states[number];
export const zones:{id:Zone;bit:number;label:string;name:string}[]=[
  {id:'OK',bit:1,label:'南',name:'俄克拉何马州'},
  {id:'WI_MI',bit:2,label:'北',name:'威斯康星州、密歇根州'},
];
export const bySeq=new Map(stations.map(s=>[s.seq,s]));
export const entry=blocks.A[0]-1, exit=blocks.H[1]+1;
export const total=states[0].open_stops;
export const saved=states[0].edge_sum_km-states[3].edge_sum_km;

export function segment(ch:string,detached:boolean){
  const name=ch.toUpperCase() as Block;
  const [lo,hi]=blocks[name];
  const reversed=ch!==name;
  return {name,reversed,detached,count:hi-lo+1,start:reversed?hi:lo,end:reversed?lo:hi};
}

export function tracks(state:State,width:number){
  const [line,ring]=state.paths;
  // Room for eight readable keycaps in one row mirrors the film's physical model.
  // On phones, keep the through path on top and fold it below when fully connected.
  const wide=width>=580, fold=!wide&&!ring;
  const rows=fold?[line.slice(0,4),line.slice(4)]:[line,ring||''];
  const margin=wide?width*.088:width*.135;
  const lever=width*.19;
  const pitch=wide?(width-2*margin)/8:(width-2*margin)/Math.max(rows[0].length,rows[1].length);
  const carWidth=Math.min(wide?65:78,pitch-Math.min(width*.028,14));
  const y=wide?[166,43]:[42,120];
  const cars=rows.flatMap((row,r)=>{
    const detached=r===1&&!!ring;
    const step=wide?pitch:(width-2*margin)/row.length;
    return [...row].map((letter,i)=>{
      const index=fold&&r===1?row.length-1-i:i;
      const x=width/2+(index-(row.length-1)/2)*step;
      return {...segment(letter,detached),x,y:y[r],pitch:step};
    });
  });
  const a=Math.min(42,width*.08), b=width-a, bend=Math.min(39,width*.083);
  const main=fold?'M'+a+' 42H'+(b-bend)+'a'+bend+' 39 0 0 1 0 78H'+a:
    'M'+a+' '+y[0]+'H'+b;
  const inset=wide?lever+33:margin+6, radius=wide?27:20;
  const loop='M'+inset+' '+y[1]+'H'+(width-inset)+'a'+radius+' '+radius+' 0 0 1 0 '+2*radius+
    'H'+inset+'a'+radius+' '+radius+' 0 0 1 0 '+(-2*radius)+'Z';
  return {cars,wide,carWidth,main,loop:fold?null:loop,
    start:{x:a,y:y[0]},end:{x:fold?a:b,y:fold?y[1]:y[0]}};
}

// Separate local projections use true positions. No map scale comparison between panels.
export function diagram(zone:Zone){
  const {remove,add}=changes[zone];
  const points=stations.filter(s=>remove.some(leg=>leg.includes(s.seq)));
  const lat=points.map(s=>Number(s.lat));
  const scale=Math.cos((Math.min(...lat)+Math.max(...lat))*Math.PI/360);
  const lon=points.map(s=>Number(s.lon)*scale);
  const center=(a:number[])=>(Math.min(...a)+Math.max(...a))/2;
  const gain=Math.min(255/(Math.max(...lon)-Math.min(...lon)),128/(Math.max(...lat)-Math.min(...lat)));
  const coords=points.map((p,i)=>({seq:p.seq,city:p.city,x:160+(lon[i]-center(lon))*gain,y:84-(lat[i]-center(lat))*gain}));
  const xy=new Map(coords.map(({seq,x,y})=>[seq,x.toFixed(2)+' '+y.toFixed(2)]));
  const path=(group:number[][])=>group.map(([a,b])=>'M'+xy.get(a)+'L'+xy.get(b)).join(' ');
  return {coords,original:path(remove),replacement:path(add)};
}
