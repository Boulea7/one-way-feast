import { radians as rad, type Stop } from './data';

export const baseRadius=.417;
type Camera={lon:number;lat:number;zoom:number};
type Screen={x:number;y:number};
const clamp=(n:number,a:number,b:number)=>Math.max(a,Math.min(b,n));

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
    const name=p.nearby ? p.nearby[0]+'附近' : (p.city||p.region||p.country);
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
export function placeLabel(x:number,y:number,size:number,width:number,used:LabelBox[],start=false){
  const r=size/2,edge=r-4, upper=y-(start?(size<460?41:50):16),lower=y+(start?10:16);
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
