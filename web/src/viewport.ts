import { position, radians as rad, type Stop } from './data';

export const baseRadius=.417;
type Camera={lon:number;lat:number;zoom:number};
type Screen={x:number;y:number};
const clamp=(n:number,a:number,b:number)=>Math.max(a,Math.min(b,n));

// Use elapsed time so that 24, 60 and 120 Hz displays follow the same arc.
// Longitude takes the shorter turn across ±180°. Scale runs in log space.
export function advanceCamera(old:Camera,goal:Camera,elapsedMs:number,reduced=false) {
  let distance=(goal.lon-old.lon)%360;
  if(distance>180)distance-=360;
  if(distance< -180)distance+=360;
  const elapsed=Math.max(0,elapsedMs);
  const turn=Math.exp(-elapsed/84), scale=Math.exp(-elapsed/75);
  const lon=old.lon+distance*(1-turn);
  const lat=goal.lat+(old.lat-goal.lat)*turn;
  const zoom=goal.zoom*Math.pow(old.zoom/goal.zoom,scale);
  const settled=reduced||(Math.abs(distance)*turn+Math.abs(lat-goal.lat))*zoom<.035&&Math.abs(zoom-goal.zoom)<.003;
  return {camera:settled?{...goal}:{lon,lat,zoom},settled};
}

// Invert an orthographic projection at a CSS pixel, then place the same point
// at a second pixel. The second position may be the new midpoint of a pinch.
export function zoomAt(old:Camera,zoom:number,size:number,anchor?:Screen,target=anchor):Camera {
  const next={...old,zoom:clamp(zoom,.82,1800)};
  if(!anchor || !target || size<=0)return next;
  const r=baseRadius*size;
  const plane=(c:Camera,p:Screen)=>{
    const u=(p.x-size/2)/(r*c.zoom), v=(size/2-p.y)/(r*c.zoom);
    return [u,v,Math.sqrt(Math.max(0,1-u*u-v*v))];
  };
  const [x,y,z]=plane(old,anchor),[u,v,w]=plane(next,target);
  if(z<.04 || w<.04)return next;
  const a=old.lat*rad;
  const sinPhi=z*Math.sin(a)+y*Math.cos(a);
  const lon=old.lon*rad+Math.atan2(x,z*Math.cos(a)-y*Math.sin(a));
  const theta=Math.asin(clamp(sinPhi/Math.hypot(v,w),-1,1));
  const off=Math.atan2(v,w);
  const options=[theta-off,Math.PI-theta-off,-Math.PI-theta-off];
  const lat=options.filter(x=>Math.abs(x)<Math.PI/2).sort((a1,a2)=>Math.abs(a1-a)-Math.abs(a2-a))[0]??theta-off;
  next.lat=clamp(lat/rad,-89.95,89.95);
  next.lon=(lon-Math.atan2(u,w*Math.cos(next.lat*rad)-v*Math.sin(next.lat*rad)))/rad;
  return next;
}

export function scaleBar(zoom:number,size:number){
  const r=size*baseRadius*zoom;
  const target=Math.min(108,.23*size)*6371.0088/r;
  const unit=10**Math.floor(Math.log10(target));
  const km=[5,2,1].find(x=>x*unit<=target)!*unit;
  return {text:km>=1?Math.round(km)+' km':Math.round(km*1000)+' m',
          width:2*r*Math.sin(km/(2*6371.0088))};
}

// Sample the visible disk by distance to its centre. One nearby stop per city,
// independently of traversal order, so the labels work for custom starts too.
export function nearbyTags(c:Camera,size:number,seq:Stop[]){
  const a=c.lon*rad,b=c.lat*rad,sa=Math.sin(a),ca=Math.cos(a),sb=Math.sin(b),cb=Math.cos(b);
  const r=baseRadius*c.zoom*size;
  type Tag={x:number;y:number;d:number;index:number;name:string};
  const sorted=new Map<string,Tag>();
  for(let i=0;i<seq.length;i++){
    const p=seq[i], [u,v,w]=p.xyz;
    const z0=u*sa+w*ca;
    if(z0*cb+v*sb<0)continue;
    const x=r*(u*ca-w*sa),y=-r*(v*cb-z0*sb),d=x*x+y*y;
    if(d>(size*.38)**2||Math.abs(y)>size*.32)continue;
    const name=p.area||(p.nearby ? p.nearby[0]+'附近' : (p.city||p.region||p.country));
    const key=p.cc+' '+name;
    if(name && d<(sorted.get(key)?.d??Infinity))sorted.set(key,{x,y,d,index:i,name});
  }
  const picked:Tag[]=[];
  for(const tag of [...sorted.values()].sort((a,b)=>a.d-b.d)){
    if(picked.every(p=>Math.abs(tag.x-p.x)>202||Math.abs(tag.y-p.y)>size*.16)){
      picked.push(tag);
      if(picked.length===(size<550?2:4))break;
    }
  }
  return picked.map(({name,index})=>({name,index}));
}

/** Look at the geodesic bisector from an oblique angle to keep coastline in view. */
export function legFrame(a:Stop,b:Stop){
  const sum=a.xyz.map((value,i)=>value+b.xyz[i]);
  const cross=a.xyz.map((_,i)=>a.xyz[(i+1)%3]*b.xyz[(i+2)%3]-b.xyz[(i+1)%3]*a.xyz[(i+2)%3]);
  const d=Math.tan(26*rad)*Math.hypot(...sum)/Math.max(1e-8,Math.hypot(...cross));
  const [x,y,z]=sum.map((v,i)=>v+d*cross[i]);
  const lat=Math.atan2(y,Math.hypot(x,z))/rad;
  const lon=Math.atan2(x,z)/rad;
  return {lat,lon,zoom:1.035};
}

// The two crossing labels must fit inside the disk together. Keep the usual
// outward-facing labels where possible, then try the sides of each marker.
type LegEnd=Screen & {width:number;height:number};
export function legLabelLayout(size:number,ends:LegEnd[],radius=size/2,path:Screen[]=[]){
  if(ends.length!==2)return [];
  const r=size/2,edge=radius-3,gap=17;
  const choices=ends.map(({x,y,width:w,height:h})=>{
    const above=y-gap-h,below=y+gap;
    const vertical=(top:number)=>{
      const dy=Math.max(Math.abs(top-r),Math.abs(top+h-r));
      const half=Math.sqrt(Math.max(0,edge*edge-dy*dy));
      // A large sideways shift would put the card over the arc itself.
      const center=clamp(x,r-half+w/2,r+half-w/2);
      return {left:clamp(center,x-6,x+6)-w/2,top};
    };
    return [
      vertical(y<r?above:below),
      {left:x-gap-w,top:y-h/2},
      {left:x+gap,top:y-h/2},
      vertical(y<r?below:above)
    ].filter(({left,top})=>{
      const right=left+w,bottom=top+h;
      const dx=Math.max(Math.abs(left-r),Math.abs(right-r));
      const dy=Math.max(Math.abs(top-r),Math.abs(bottom-r));
      return dx*dx+dy*dy<=edge*edge+.01 && ends.every(p=>
        p.x<=left-13||p.x>=right+13||p.y<=top-13||p.y>=bottom+13);
    });
  });
  // A narrow screen can fit a label on the pin's inner side yet hide
  // the route. Test the projected, lifted arc (not just the chord).
  const coversPath=({left,top}:{left:number;top:number},i:number)=>path.some(({x,y})=>
    x>left-4&&x<left+ends[i].width+4&&y>top-4&&y<top+ends[i].height+4);
  let fallback;
  for(const a of choices[0])for(const b of choices[1]){
    if(a.left+ends[0].width+4<=b.left||b.left+ends[1].width+4<=a.left||
       a.top+ends[0].height+4<=b.top||b.top+ends[1].height+4<=a.top){
      if(!coversPath(a,0)&&!coversPath(b,1))return [a,b];
      fallback??=[a,b];
    }
  }
  // In an exceptionally tight layout prefer a small overhang over hiding a
  // restaurant. The true geographic disk sits inside the circular canvas.
  if(radius<r)return legLabelLayout(size,ends,Math.min(r,radius+4),path);
  if(fallback)return fallback;
  // Very large accessibility fonts can exceed the space around either pin.
  return ends.map(({width,height},i)=>choices[i][0]??{left:r-width/2,top:i?r+4:r-height-4});
}

/** Uniform in the angular direction, using unit-vector slerp. */
export function arcPoints(a:Stop,b:Stop,count=48){
  const theta=Math.acos(clamp(a.xyz.reduce((sum,n,i)=>sum+n*b.xyz[i],0),-1,1));
  if(theta<1e-7)return [a.xyz,b.xyz];
  const scale=1/Math.sin(theta);
  return Array.from({length:count+1},(_,i)=>{
    // Match the lifted arcs used in planet.ts. Elevation is illustrative.
    const lift=1+Math.min(.078,Math.max(0,(theta-.05)*.145))*Math.sin(Math.PI*i/count);
    const alpha=Math.sin(theta*(1-i/count))*scale;
    const beta=Math.sin(theta*i/count)*scale;
    return a.xyz.map((n,k)=>(n*alpha+b.xyz[k]*beta)*lift);
  });
}

// City labels live inside a circular clipping region, including while zooming.
// Try the outward leader first, then flip it inward near the rim. Bounds are
// conservative CSS pixels, so the animation never measures layout on a frame.
type LabelBox=[number,number,number,number];
export function placeLabel(x:number,y:number,size:number,width:number,used:LabelBox[],start=false,below=false){
  const r=size/2,edge=r-4, flag=size<460?41:50;
  const upper=y-(start?(below?10:flag):16),lower=y+(start?(below?flag:10):16);
  const outward=x>size*.55;
  for(const right of start?[x<r]:[outward,!outward]){
    const pad=start?(size<460?8:14):4;
    const l=x-(right?pad:width),h=x+(right?width:pad);
    const dx=Math.max(Math.abs(l-r),Math.abs(h-r)),dy=Math.max(Math.abs(upper-r),Math.abs(lower-r));
    if(dx*dx+dy*dy>edge*edge)continue;
    if(used.some(([a,b,c,d])=>a<h+8&&c>l-8&&b<lower+5&&d>upper-5))continue;
    used.push([l,upper,h,lower]);
    return right;
  }
  return null;
}

const cities:[string,number,number][]=[
  ['东京',35.68,139.7],['新加坡',1.32,103.84],['悉尼',-33.88,151.21],['迪拜',25.2,55.26],
  ['北京',39.9,116.4],['伦敦',51.51,-.13],['开普敦',-33.91,18.43],['巴黎',48.86,2.3],
  ['洛杉矶',34.06,-118.22],['墨西哥城',19.43,-99.14],['纽约',40.72,-74],['圣保罗',-23.55,-46.6],
  ['檀香山',21.3,-157.85],['温哥华',49.28,-123.11],['雷克雅未克',64.13,-21.89],['奥克兰',-36.85,174.75],
  ['孟买',19.07,72.88],['开罗',30.04,31.23],['布宜诺斯艾利斯',-34.6,-58.39],
];

// Only stops in the latitude bands touching the 25 km circle can label
// a city. Inspect each stop once, keeping ties in the original route order.
const nearbyCities=new Map<number,number[]>();
const cityVectors=cities.map(([,lat,lon],i)=>{
  for(let k=Math.floor(lat-.23);k<=Math.floor(lat+.23);k++){
    const list=nearbyCities.get(k)||[];
    list.push(i);
    nearbyCities.set(k,list);
  }
  return position(lat,lon);
});
const labelsFor=new WeakMap<Stop[],{name:string;index:number}[]>();
export function cityTags(seq:Stop[]){
  const existing=labelsFor.get(seq);
  if(existing)return existing;
  const best=cities.map(()=>(25/6371)**2),closest=cities.map(()=>-1);
  for(let i=0;i<seq.length;i++){
    const p=seq[i],near=nearbyCities.get(Math.floor(p.lat));
    if(!near)continue;
    const q=p.xyz;
    for(const k of near){
      const [x,y,z]=cityVectors[k];
      const dist=(q[0]-x)**2+(q[1]-y)**2+(q[2]-z)**2;
      if(dist<best[k]){best[k]=dist;closest[k]=i}
    }
  }
  const tags=cities.flatMap(([name],i)=>closest[i]<0?[]:[{name,index:closest[i]}]);
  labelsFor.set(seq,tags);
  return tags;
}
