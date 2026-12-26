import relief from './relief.webp';
import { type Stop, radians } from './data';

export type View={lon:number;lat:number;zoom:number;size:number;dim:boolean;lines:boolean;step:number;fast?:boolean};
export interface Planet {
  paint(view:View):void;
  setRoute(seq:Stop[]):void;
  destroy():void;
}
import {baseRadius} from './viewport';
const D=Math.PI/180;
export function project(v:View,[x,y,z]:number[]) {
  const a=v.lon*D,b=v.lat*D,k=x*Math.sin(a)+z*Math.cos(a);
  const r=v.size*baseRadius*v.zoom;
  return [v.size/2+r*(x*Math.cos(a)-z*Math.sin(a)),v.size/2-r*(y*Math.cos(b)-k*Math.sin(b)),y*Math.sin(b)+k*Math.cos(b)];
}
export function pick(v:View,seq:Stop[],x:number,y:number,limit=17){
  let best=-1, min=limit**2;
  const a=v.lon*D,b=v.lat*D,sa=Math.sin(a),ca=Math.cos(a),sb=Math.sin(b),cb=Math.cos(b);
  const r=v.size*baseRadius*v.zoom,c=v.size/2;
  for(let i=0;i<seq.length;i++){
    const [u,t,w]=seq[i].xyz, k=u*sa+w*ca;
    if(t*sb+k*cb<=0)continue;
    const d=(x-c-r*(u*ca-w*sa))**2+(y-c+r*(t*cb-k*sb))**2;
    if(d<min){best=i;min=d}
  }
  return best;
}

const quad=`#version 300 es
precision highp float;
out vec2 xy;
void main(){
  vec2 u=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
  xy=u*2.-1.; gl_Position=vec4(xy,0.,1.);
}`;
const ground=`#version 300 es
precision highp float;
in vec2 xy;
out vec4 outColor;
uniform sampler2D relief;
uniform mat3 basis;
uniform float scale;
uniform float light;
void main(){
  vec2 p=xy/scale;
  float r=length(p);
  vec3 rim=vec3(.98,.88,.70);
  float coverage=1.-smoothstep(1.-fwidth(r)*.60,1.+fwidth(r)*.60,r);
  float u=max(0.,r-1.);
  float a=(.35*exp(-u*150.)+.11*exp(-u*38.)+.055*exp(-u*18.))*(1.-.91*light);
  vec4 glow=vec4(rim*a,a);
  float z=sqrt(max(0.,1.-dot(p,p)));
  vec3 n=vec3(p,z);
  vec3 s=n*basis;
  vec2 uv=vec2(atan(s.x,s.z)/6.283185307+.5,.5-asin(clamp(s.y,-1.,1.))/3.141592654);
  // Use the short derivative across the wrap, not the coarsest mip level.
  vec2 dx=dFdx(uv),dy=dFdy(uv);
  dx.x-=floor(dx.x+.5);dy.x-=floor(dy.x+.5);
  if(coverage<=0.){outColor=glow;return;}
  vec3 c=textureGrad(relief,uv,dx,dy).rgb;
  // Neutral charcoal relief with a warm key and a narrow reflected edge.
  vec3 lighting=normalize(vec3(-.74,.89,.93));
  float side=clamp(dot(lighting,n),-.8,1.);
  float edge=pow(1.-z,3.);
  float high=smoothstep(4.,50.,scale);
  float land=smoothstep(.105,.265,c.g);
  vec3 sea=vec3(.052,.070,.091)+.27*(c.g-.075);
  vec3 stone=vec3(.215,.236,.250)+.85*(c.g-.334);
  vec3 material=mix(sea,stone,land);
  c=(.78+.49*side)*material+vec3(.008,.011,.016);
  c+=vec3(.145,.138,.121)*pow(max(0.,side),5.)*(1.-.78*land);
  float key=clamp(.41+.57*dot(p,vec2(-.67,.79)),.05,1.);
  c+=rim*edge*(.24+.29*key);
  c+=vec3(1.,.72,.31)*pow(1.-z,10.)*key*.85;
  c+=vec3(.13,.095,.03)*smoothstep(.91,1.,r)*key;
  c+=vec3(.145,.063,.021)*max(0.,-side)*pow(1.-z,.64);
  c=mix(c,vec3(.135,.133,.127),high*.90);
  // Regional views use a subtle, zoom-dependent geographic graticule.
  vec2 ll=vec2(360.*(uv.x-.5),180.*(.5-uv.y));
  float interval=scale<10.?2.:(scale<40.?1.:(scale<120.?.2:(scale<700.?.05:.01)));
  vec2 g=ll/interval;
  vec2 d=abs(fract(g-.5)-.5)/max(fwidth(g),vec2(.00001));
  float line=(1.-smoothstep(.14,1.,min(d.x,d.y)))*smoothstep(4.,10.,scale);
  c=mix(c,vec3(.93,.91,.87),.14*line);
  outColor=mix(glow,vec4(c,1.),coverage);
}`;
const pins=`#version 300 es
precision highp float;
layout(location=0) in vec3 xyz;
layout(location=1) in float brand;
layout(location=2) in float seq;
layout(location=3) in float radiansAlong;
layout(location=4) in vec3 origin;
layout(location=5) in float startSeq;
layout(location=6) in float startAlong;
layout(location=7) in vec2 wing;
uniform mat3 basis;
uniform float scale, width, current, pass, radius;
out vec3 tint;
out float alpha;
out float distancePx;
flat out float bucket;
vec3 turn(vec3 p){
  return basis*mix(p,normalize(p),smoothstep(1.15,3.2,scale));
}
void main(){
  vec3 rot=turn(xyz);
  float at=seq;
  vec2 offset=vec2(0.);
  distancePx=0.;
  if(pass<.5){
    // One four-vertex strip for each short great-circle segment. Both sides
    // belong to the arriving brand. Reset the dash phase at each store.
    vec3 from=turn(origin);
    vec2 d=rot.xy-from.xy;
    float t=wing.x;
    float lead=current>0.?1.-step(.5,abs(current-ceil(seq))):0.;
    offset=vec2(-d.y,d.x)/max(length(d),1.e-8)*width*wing.y*(1.+.83*lead);
    rot=mix(from,rot,t);
    at=mix(startSeq,seq,t);
    distancePx=mix(fract(startSeq)==0.?0.:startAlong,radiansAlong,t)*radius;
  }
  gl_Position=vec4(rot.xy*scale+offset,0.,1.);
  gl_PointSize=width;
  float visible=smoothstep(-.006,.05,rot.z);
  if(rot.z<0. && length(rot.xy)>1.001) visible=.71;
  float head=1.-smoothstep(.0,4.,abs(current-at));
  float done=step(at,current);
  bucket=brand;
  vec3 gold=vec3(1.,.762,.057);
  vec3 red=vec3(1.,.116,.225);
  tint=mix(gold,red,brand);
  if(pass<.5){
    alpha=visible*(current<0.?.85:.30+.58*done);
  }else if(pass<1.5){
    alpha=visible*(.053+.045*smoothstep(1.,3.,scale));
  }else{
    alpha=visible*(current<0.?.93:.48+.50*done);
    if(scale<1.8)alpha*=mix(.84,1.,smoothstep(.74,1.8,scale));
  }
  if(pass<-.5){alpha*=.62;tint=vec3(.058,.038,.032);}
  else if(current>=0.)tint=mix(tint,vec3(1.,1.,.98),head*.94);
}`;
const paint=`#version 300 es
precision highp float;
in vec3 tint;
in float alpha;
in float distancePx;
flat in float bucket;
uniform float pass;
out vec4 outColor;
void main(){
  float a=alpha;
  if(pass>.5) {
    vec2 p=abs(gl_PointCoord*2.-1.);
    float f=dot(p,p);
    float shape=mix(f,max(p.x,p.y)*max(p.x,p.y),bucket);
    a*=pass>1.5?1.-smoothstep(.45,.99,shape):max(0.,(exp(-f*3.)-.05));
  }else if(bucket>.5){
    float mark=mod(distancePx,8.);
    a*=1.-.77*smoothstep(4.55,5.35,mark)*(1.-smoothstep(7.3,8.,mark));
  }
  outColor=vec4(tint*a,a);
}`;

export function buildData(route:Stop[]){
  const points=new Float32Array(route.length*5);
  const trail:number[]=[];
  for(let i=0;i<route.length;i++){
    const s=route[i],v=s.xyz,color=s.brand==='kfc'?1:0;
    let angle=0;
    points.set([v[0],v[1],v[2],color,i],i*5);
    if(i){
      const u=route[i-1].xyz;
      angle=Math.acos(Math.min(1,Math.max(-1,u[0]*v[0]+u[1]*v[1]+u[2]*v[2])));
      const count=Math.ceil(angle/(.25*radians));
      if(count>1){
        for(let j=1;j<count;j++){
          const t=j/count;
          const lift=Math.min(.078,Math.max(0,(angle-.05)*.145));
          const co=(1+lift*Math.sin(t*Math.PI))/Math.sin(angle);
          const a=Math.sin((1-t)*angle)*co,b=Math.sin(t*angle)*co;
          trail.push(a*u[0]+b*v[0],a*u[1]+b*v[1],a*u[2]+b*v[2],color,i-1+t,angle*t);
        }
      }
    }
    trail.push(v[0],v[1],v[2],color,i,angle);
  }
  return [points,new Float32Array(trail)];
}

export function initPlanet(canvas:HTMLCanvasElement,seq:Stop[],repaint:()=>void):Planet{
  if(new URLSearchParams(location.search).get('render')==='2d')return simplePlanet(canvas,seq,repaint);
  const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:true,preserveDrawingBuffer:true});
  if(!gl)return simplePlanet(canvas,seq,repaint);
  const context=gl;
  function program(v:string,f:string) {
    const program=context.createProgram()!;
    for(const [type,src] of [[context.VERTEX_SHADER,v],[context.FRAGMENT_SHADER,f]] as const){
      const shader=context.createShader(type)!;
      context.shaderSource(shader,src);context.compileShader(shader);
      if(!context.getShaderParameter(shader,context.COMPILE_STATUS))throw Error(context.getShaderInfoLog(shader)||'shader error');
      context.attachShader(program,shader);context.deleteShader(shader);
    }
    context.linkProgram(program);
    if(!context.getProgramParameter(program,context.LINK_STATUS))throw Error(context.getProgramInfoLog(program)||'link error');
    const loc=(name:string)=>context.getUniformLocation(program,name);
    return {program,basis:loc('basis'),scale:loc('scale'),pass:loc('pass'),light:loc('light'),
      width:loc('width'),current:loc('current'),radius:loc('radius')};
  }
  const map=program(quad,ground),path=program(pins,paint);
  const tex=gl.createTexture(),image=new Image();
  gl.bindTexture(gl.TEXTURE_2D,tex);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([14,49,61,255]));
  image.onload=()=>{
    gl.bindTexture(gl.TEXTURE_2D,tex);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    repaint();
  };
  image.src=relief;
  const corners=gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER,corners);
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([0,-1,0,1,1,-1,1,1]),gl.STATIC_DRAW);
  const meshes=[0,1].map(()=>({vao:gl.createVertexArray(),buf:gl.createBuffer(),n:0}));
  function setRoute(seq:Stop[]){
    buildData(seq).forEach((data,i)=>{
      const item=meshes[i];item.n=i?data.length/6-1:data.length/5;
      gl!.bindVertexArray(item.vao);gl!.bindBuffer(gl!.ARRAY_BUFFER,item.buf);
      gl!.bufferData(gl!.ARRAY_BUFFER,data,gl!.STATIC_DRAW);
      // Each line instance reads two adjacent [xyz, brand, seq, radians] records.
      const layout=i?[[0,3,24],[1,1,36],[2,1,40],[3,1,44],[4,3,0],[5,1,16],[6,1,20]]:[[0,3,0],[1,1,12],[2,1,16]];
      for(const [k,n,offset] of layout){
        gl!.enableVertexAttribArray(k);gl!.vertexAttribPointer(k,n,gl!.FLOAT,false,i?24:20,offset);
        if(i)gl!.vertexAttribDivisor(k,1);
      }
      if(i){
        gl!.bindBuffer(gl!.ARRAY_BUFFER,corners);
        gl!.enableVertexAttribArray(7);gl!.vertexAttribPointer(7,2,gl!.FLOAT,false,8,0);
      }
      gl!.bindVertexArray(null);
    });
  }
  setRoute(seq);
  return {
    setRoute,
    paint(view:View){
      const dpr=Math.min(2.4,Math.max(1.65,devicePixelRatio||1));
      const w=Math.min(3072,Math.round(view.size*dpr));
      if(canvas.width!==w || canvas.height!==w)canvas.width=canvas.height=w;
      gl.viewport(0,0,w,w);gl.disable(gl.BLEND);
      const a=view.lon*D,b=view.lat*D,sa=Math.sin(a),ca=Math.cos(a),sb=Math.sin(b),cb=Math.cos(b);
      const m=new Float32Array([ca,-sb*sa,cb*sa, 0,cb,sb, -sa,-sb*ca,cb*ca]);
      const apply=(p:typeof map)=>{
        gl.useProgram(p.program);gl.uniform1f(p.light,view.dim?0:1);
        gl.uniform1f(p.scale,baseRadius*2*view.zoom);gl.uniformMatrix3fv(p.basis,false,m);
      };
      apply(map);gl.bindVertexArray(null);gl.drawArrays(gl.TRIANGLES,0,3);
      apply(path);gl.uniform1f(path.current,view.step);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
      if(view.lines){
        gl.bindVertexArray(meshes[1].vao);
        const pixels=.96+Math.min(1.05,Math.log2(view.zoom)*.15);
        gl.uniform1f(path.radius,view.size*baseRadius*view.zoom);
        // A dark casing separates bright routes from the sunlit terrain.
        gl.uniform1f(path.pass,-1);gl.uniform1f(path.width,(pixels+1.03)/view.size);
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,meshes[1].n);
        gl.uniform1f(path.pass,0);gl.uniform1f(path.width,pixels/view.size);
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,meshes[1].n);
      }
      gl.bindVertexArray(meshes[0].vao);
      const size=dpr*(Math.min(1,view.size/680)*.68+.81+Math.min(5,Math.log2(view.zoom)*.68));
      gl.uniform1f(path.pass,1);gl.uniform1f(path.width,size*2.75);
      gl.drawArrays(gl.POINTS,0,meshes[0].n);
      gl.uniform1f(path.pass,2);gl.uniform1f(path.width,size);
      gl.drawArrays(gl.POINTS,0,meshes[0].n);
      gl.bindVertexArray(null);
    },
    destroy(){
      image.onload=null;
      for(const geo of meshes){gl.deleteBuffer(geo.buf);gl.deleteVertexArray(geo.vao)}
      gl.deleteBuffer(corners);gl.deleteTexture(tex);gl.deleteProgram(map.program);gl.deleteProgram(path.program);
    }
  };
}

// Keep the altitude transition identical to the turn() shader.
export function flattenFactor(zoom:number){
  const t=Math.max(0,Math.min(1,(baseRadius*2*zoom-1.15)/(3.2-1.15)));
  return t*t*(3-2*t);
}

// CPU orthographic fallback for browsers with GPU acceleration disabled.
function simplePlanet(canvas:HTMLCanvasElement,seq:Stop[],repaint:()=>void):Planet{
  const ctx=canvas.getContext('2d')!, image=new Image(), temp=document.createElement('canvas');
  let pixels:Uint8ClampedArray|undefined;
  image.onload=()=>{
    temp.width=2048;temp.height=1024;
    const c=temp.getContext('2d')!;c.drawImage(image,0,0,2048,1024);
    pixels=c.getImageData(0,0,2048,1024).data;repaint();
  };
  image.src=relief;
  const back=document.createElement('canvas');
  let cache:ImageData|undefined,terrain='',lastDraw='',trail=buildData(seq)[1];
  return {setRoute(list){seq=list;trail=buildData(seq)[1];lastDraw=''},
    paint(view){
      const n=Math.min(view.fast?472:1050,Math.round(view.size*Math.min(devicePixelRatio,1.5)));
      const ratio=n/view.size,r=n*baseRadius*view.zoom,c=n/2;
      const key=[n,view.lon,view.lat,view.zoom,!!pixels].join('/');
      const signature=[key,view.dim,view.lines,view.step].join('/');
      if(lastDraw===signature)return;
      lastDraw=signature;
      if(canvas.width!==n)canvas.width=canvas.height=n;
      const t=view.lon*D,u=view.lat*D,st=Math.sin(t),ct=Math.cos(t),su=Math.sin(u),cu=Math.cos(u);
      if(!cache||key!==terrain){
        const raw=ctx.createImageData(n,n);
        for(let j=0;j<n;j++) for(let i=0;i<n;i++) {
          const x=(i-c)/r,y=(c-j)/r,z2=1-x*x-y*y;
          if(z2<0) continue;
          const z=Math.sqrt(z2),q=z*cu-y*su;
          const lat=Math.asin(Math.min(1,Math.max(-1,y*cu+z*su)));
          const lon=Math.atan2(x*ct+q*st,q*ct-x*st);
          const off=((Math.min(1023,Math.floor(1024*(.5-lat/Math.PI)))*2048)+(Math.floor(2048*(.5+lon/(2*Math.PI)))%2048))*4;
          const a=(j*n+i)*4, side=(-x*.74+y*.89+z*.93)/1.485,base=pixels?.[off+1]??21;
          const land=Math.max(0,Math.min(1,(base-26)/42));
          const m=(18+.27*(base-19))*(1-land)+(60+.85*(base-85))*land;
          const key=Math.min(1,Math.max(.05,.41+.57*(-x*.67+y*.79)));
          const glow=(1-z)**3*(.24+.29*key)*255+215*(1-z)**10*key;
          const neutral=(.78+side*.49)*m+3+36*Math.max(0,side)**5*(1-.78*land);
          raw.data[a]=neutral+glow-4;raw.data[a+1]=neutral+glow*.81;raw.data[a+2]=neutral+4+glow*.48;
          raw.data[a+3]=255;
        }
        terrain=key;cache=raw;
      }
      ctx.putImageData(cache,0,0);
      const projectFast=(x:number,y:number,z:number,k=1)=>{
        const q=x*st+z*ct;
        return [c+k*r*(x*ct-z*st),c-k*r*(y*cu-q*su),y*su+q*cu];
      };
      // Draw future legs first, then completed legs, then the current stop.
      const group=(seq:number)=>view.step<0||seq<=view.step?2:0;
      const colours=['#ffc20e','#ff1e38'];
      if(view.lines){
        const f=flattenFactor(view.zoom);
        const paths=Array.from({length:5},()=>new Path2D());
        let prev:number[]|undefined,last=-1;
        for(let i=0;i<trail.length;i+=6){
          const k=f?1-f+f/Math.hypot(trail[i],trail[i+1],trail[i+2]):1;
          const loc=projectFast(trail[i],trail[i+1],trail[i+2],k);
          if(loc[2]<=0){prev=undefined;continue}
          const [x,y]=loc;
          if(prev&&Math.max(prev[0],x)>=0&&Math.max(prev[1],y)>=0&&Math.min(prev[0],x)<n&&Math.min(prev[1],y)<n){
            const leg=Math.ceil(trail[i+4]);
            const draw=paths[leg===view.step?4:group(leg)+trail[i+3]];
            if(last!==i-6||Number.isInteger(trail[i-2]))draw.moveTo(prev[0],prev[1]);
            draw.lineTo(x,y);last=i;
          }
          prev=loc;
        }
        for(const [i,path] of paths.entries()){
          const dashed=i===4?seq[view.step]?.brand==='kfc':i%2;
          const alpha=i===4?1:i<2?.32:.86;
          ctx.lineWidth=(.96+Math.min(1.05,Math.log2(view.zoom)*.15))*ratio*(i===4?1.8:1);
          ctx.lineWidth+=ratio;ctx.globalAlpha=.56*alpha;ctx.strokeStyle='#120b08';ctx.stroke(path);
          ctx.lineWidth-=ratio;
          ctx.strokeStyle=i===4?'#fff':colours[i%2];
          if(dashed){
            ctx.globalAlpha=.22*alpha;ctx.stroke(path);ctx.setLineDash([5*ratio,3*ratio]);
          }
          ctx.globalAlpha=alpha;ctx.stroke(path);ctx.setLineDash([]);
        }
      }
      const radius=ratio*Math.min(3.35,.69+Math.log2(view.zoom)*.38);
      const marks=Array.from({length:5},()=>new Path2D());
      for(let i=0;i<seq.length;i++){
        const s=seq[i],[x,y,z]=projectFast(...s.xyz);
        if(z<=0||x<0||y<0||x>=n||y>=n)continue;
        const square=s.brand==='kfc',head=view.step>=0&&Math.abs(i-view.step)<=1;
        const draw=marks[head?4:group(i)+Number(square)];
        if(square)draw.rect(x-radius,y-radius,2*radius,2*radius);
        else{draw.moveTo(x+radius,y);draw.arc(x,y,radius,0,2*Math.PI)}
      }
      for(const [i,draw] of marks.entries()){
        ctx.globalAlpha=i===4?1:i<2?.43:.84;
        ctx.fillStyle=i===4?'#fff':colours[i%2];
        ctx.fill(draw);
      }
      ctx.globalAlpha=1;
      if(view.dim&&!view.fast){
        back.width=back.height=Math.ceil(n/3);
        const g=back.getContext('2d')!;g.drawImage(canvas,0,0,back.width,back.height);
        ctx.save();ctx.globalCompositeOperation='screen';ctx.globalAlpha=.14;ctx.filter='blur(4px)';
        ctx.drawImage(back,0,0,n,n);ctx.restore();
      }
    },destroy(){image.onload=null;pixels=undefined;back.width=0}
  };
}
