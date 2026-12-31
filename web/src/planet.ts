import relief from './relief.webp';
import { type Stop, radians } from './data';

export type View={lon:number;lat:number;zoom:number;size:number;dim:boolean;lines:boolean;step:number;fast?:boolean;adaptive?:boolean;highlightLeg?:number;print?:boolean};
export interface Planet {
  paint(view:View):void;
  setRoute(seq:Stop[]):void;
  destroy():void;
}
import {baseRadius} from './viewport';
const D=Math.PI/180;
// The foreground crossing is a separate, precisely projected SVG. Leave the other routes on the surface.
const liftScale=(v:View)=>v.highlightLeg?0:.022/.078;
const routeOpacity=(v:View)=>v.highlightLeg?(v.dim?.34:.29):1;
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
  vec3 rim=vec3(.98,.89,.73);
  float coverage=1.-smoothstep(1.-fwidth(r)*.60,1.+fwidth(r)*.60,r);
  float u=max(0.,r-1.);
  float a=(.18*exp(-u*132.)+.05*exp(-u*32.))*(1.-light);
  vec4 glow=vec4(rim*a,a);
  float z=sqrt(max(0.,1.-dot(p,p)));
  vec3 n=vec3(p,z);
  vec3 s=n*basis;
  vec2 uv=vec2(atan(s.x,s.z)/6.283185307+.5,.5-asin(clamp(s.y,-1.,1.))/3.141592654);
  // Use the short derivative across the wrap, not the coarsest mip level.
  vec2 dx=dFdx(uv),dy=dFdy(uv);
  dx.x-=floor(dx.x+.5);dy.x-=floor(dy.x+.5);
  if(coverage<=0.){outColor=glow;return;}
  // The plate already contains shaded relief. Keep the ridges, but give
  // the sea and the matte land different responses to the same soft light.
  float bias=1.-.22*light;
  float h=textureGrad(relief,uv,dx*bias,dy*bias).g;
  float land=smoothstep(.109,.236,h);
  vec3 sea=mix(vec3(16.,22.,28.),vec3(163.,208.,228.),light)/255.;
  vec3 stone=mix(vec3(91.,93.,92.),vec3(255.,251.,239.),light)/255.;
  float nearView=smoothstep(4.,42.,scale);
  float reliefInk=mix(.46*clamp(h-.079,-.02,.042),.74*clamp(h-.355,-.11,.098),land);
  float side=dot(normalize(vec3(-.57,.73,1.)),n);
  float key=smoothstep(-.7,.94,side);
  float edge=1.-z;
  float shine=pow(max(side,0.),9.);
  vec3 c;
  if(light>.5){
    // Grazing light from the upper left casts a shallow shadow beyond shore.
    float slope=textureGrad(relief,uv+(.95*dy-.74*dx),dx*bias,dy*bias).g;
    float coast=(land-smoothstep(.109,.236,slope))*smoothstep(.06,.38,z);
    float incident=dot(normalize(vec3(-.61,.75,1.22)),n);
    float diffuse=.49*(incident+sqrt(incident*incident+.09));
    vec3 reflected=vec3(.035,.064,.084)*(1.-diffuse);
    vec3 clay=mix(sea,stone,land)+(reliefInk*1.48+coast*.085)*(1.-nearView);
    c=clay*(.59+.41*diffuse)+reflected;
    c+=vec3(.99,.99,.97)*shine*(.113-.107*land);
    c+=vec3(.88,.97,1.)*edge*edge*edge*(.116-.084*diffuse);
    c*=.93+.07*smoothstep(.0,.35,z);
  }else{
    vec3 base=mix(sea,stone,land)+reliefInk*(1.-.92*nearView);
    c=mix(base*.49+vec3(.02),base,key);
    c+=vec3(1.,.99,.94)*shine*(.104-.077*land);
    c+=rim*edge*edge*edge*(.09+.22*key);
    c+=vec3(.99,.95,.87)*pow(edge,12.)*(.16+.16*key);
  }
  c=mix(c,mix(sea,stone,.44),nearView*.78);
  // Widely spaced meridians on open water. Fade out where they converge.
  vec2 ll=vec2(360.*(uv.x-.5),180.*(.5-uv.y));
  float interval=scale<2.?30.:(scale<5.?10.:(scale<10.?2.:(scale<40.?1.:(scale<120.?.2:(scale<700.?.05:.01)))));
  vec2 g=ll/interval;
  vec2 pixel=(abs(dx)+abs(dy))*vec2(360.,180.)/interval;
  vec2 d=abs(fract(g-.5)-.5)/max(pixel,vec2(.00001));
  vec2 marks=(1.-smoothstep(vec2(.13),vec2(1.03),d))*(1.-smoothstep(vec2(.02),vec2(.08),pixel));
  float line=max(marks.x,marks.y)*smoothstep(.09,.46,z);
  c=mix(c,vec3(1.),line*mix(.13-.11*land-.03*light,.18,nearView));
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
uniform float scale, width, current, pass, radius, light, lift, opacity, featured;
out vec3 tint;
out float alpha;
out float distancePx;
flat out float bucket;
vec3 turn(vec3 p){
  // Taper the elevated great-circle arcs back onto the sphere before the
  // horizon. A far-side leg must never leave a second line above the limb.
  vec3 base=basis*normalize(p);
  float rise=lift*(1.-smoothstep(1.15,3.2,scale))*smoothstep(.12,.36,base.z);
  return mix(base,basis*p,rise);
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
    // Gold needs a slightly stronger edge on the pale terrain. The host
    // passes the wider underlay only in the daylight pass.
    float extra=pass<-.5?light*brand*.44*scale/(2.*radius):0.;
    offset=vec2(-d.y,d.x)/max(length(d),1.e-8)*(width-extra)*wing.y*(1.+.83*lead);
    rot=mix(from,rot,t);
    at=mix(startSeq,seq,t);
    distancePx=mix(fract(startSeq)==0.?0.:startAlong,radiansAlong,t)*radius;
  }
  gl_Position=vec4(rot.xy*scale+offset,0.,1.);
  gl_PointSize=width;
  float visible=smoothstep(.015,.155,rot.z);
  float head=1.-smoothstep(.0,4.,abs(current-at));
  float done=step(at,current);
  bucket=brand;
  vec3 gold=mix(vec3(255.,195.,49.),vec3(255.,188.,13.),light)/255.;
  vec3 red=mix(vec3(255.,94.,111.),vec3(228.,0.,43.),light)/255.;
  tint=mix(gold,red,brand);
  if(pass<.5){
    alpha=visible*(current<0.?.95:.30+.65*done);
  }else if(pass<1.5){
    alpha=visible*(.028+.047*smoothstep(1.,3.,scale));
    tint=mix(tint,vec3(.19,.13,.07),light*.70);
  }else{
    alpha=visible*(current<0.?.93:.48+.50*done);
    alpha*=mix(.63,1.,smoothstep(.74,1.8,scale));
  }
  if(pass<-.5){
    vec3 outline=mix(vec3(.35,.18,.004),vec3(.46,.025,.083),brand);
    tint=mix(vec3(.023,.052,.073),outline,light);
    alpha*=mix(.66,.85-.45*brand,light);
  }else if(current>=0.){
    tint=mix(tint,mix(vec3(1.),vec3(.13,.17,.22),light),head*.94);
  }
  // The featured crossing is already drawn in the SVG layer above us.
  if(pass<.5 && ceil(seq)==featured)alpha=0.;
  alpha*=opacity;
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
  // Most legs are short. Expand only for long great-circle arcs and
  // custom itineraries, avoiding arrays of boxed numbers per vertex.
  let trail=new Float32Array(Math.ceil(route.length*1.5)*6),offset=0;
  function vertex(x:number,y:number,z:number,brand:number,index:number,angle:number){
    if(offset===trail.length){
      const buffer=new Float32Array(trail.length*2);
      buffer.set(trail);
      trail=buffer;
    }
    trail[offset++]=x;trail[offset++]=y;trail[offset++]=z;
    trail[offset++]=brand;trail[offset++]=index;trail[offset++]=angle;
  }
  for(let i=0;i<route.length;i++){
    const s=route[i],v=s.xyz,color=s.brand==='kfc'?1:0;
    let angle=0;
    const j=i*5;
    points[j]=v[0];points[j+1]=v[1];points[j+2]=v[2];points[j+3]=color;points[j+4]=i;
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
          vertex(a*u[0]+b*v[0],a*u[1]+b*v[1],a*u[2]+b*v[2],color,i-1+t,angle*t);
        }
      }
    }
    vertex(v[0],v[1],v[2],color,i,angle);
  }
  return [points,trail.subarray(0,offset)];
}

// A canvas that acquired WebGL cannot be reused for 2D. Return null only
// for GPU setup failures so the caller can mount a fresh drawing surface.
export function initPlanet(canvas:HTMLCanvasElement,seq:Stop[],repaint:()=>void,renderer:'webgl2'|'2d',onError?:(e:unknown)=>void):Planet|null{
  if(renderer==='2d')return simplePlanet(canvas,seq,repaint,onError);
  const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,depth:false,premultipliedAlpha:true});
  if(!gl)return null;
  const context=gl;
  function program(v:string,f:string) {
    const program=context.createProgram();
    if(!program)return null;
    for(const [type,src] of [[context.VERTEX_SHADER,v],[context.FRAGMENT_SHADER,f]] as const){
      const shader=context.createShader(type);
      if(!shader){context.deleteProgram(program);return null}
      context.shaderSource(shader,src);context.compileShader(shader);
      if(!context.getShaderParameter(shader,context.COMPILE_STATUS)){
        console.warn('WebGL shader compilation failed. Switching to 2D.',context.getShaderInfoLog(shader));
        context.deleteShader(shader);context.deleteProgram(program);return null;
      }
      context.attachShader(program,shader);context.deleteShader(shader);
    }
    context.linkProgram(program);
    if(!context.getProgramParameter(program,context.LINK_STATUS)){
      console.warn('WebGL program linking failed. Switching to 2D.',context.getProgramInfoLog(program));
      context.deleteProgram(program);return null;
    }
    const loc=(name:string)=>context.getUniformLocation(program,name);
    return {program,basis:loc('basis'),scale:loc('scale'),pass:loc('pass'),light:loc('light'),
      width:loc('width'),current:loc('current'),radius:loc('radius'),lift:loc('lift'),opacity:loc('opacity'),featured:loc('featured')};
  }
  const map=program(quad,ground);
  if(!map)return null;
  const path=program(pins,paint);
  if(!path){gl.deleteProgram(map.program);return null}
  const tex=gl.createTexture(),image=new Image();
  gl.bindTexture(gl.TEXTURE_2D,tex);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([6,20,36,255]));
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
      const w=view.adaptive?Math.min(1024,Math.round(view.size*Math.min(1.22,devicePixelRatio||1))):
        Math.min(2560,Math.round(view.size*Math.min(2.4,Math.max(1.65,devicePixelRatio||1))));
      const dpr=w/view.size;
      if(canvas.width!==w || canvas.height!==w)canvas.width=canvas.height=w;
      gl.viewport(0,0,w,w);gl.disable(gl.BLEND);
      const a=view.lon*D,b=view.lat*D,sa=Math.sin(a),ca=Math.cos(a),sb=Math.sin(b),cb=Math.cos(b);
      const m=new Float32Array([ca,-sb*sa,cb*sa, 0,cb,sb, -sa,-sb*ca,cb*ca]);
      const apply=(p:NonNullable<typeof map>)=>{
        gl.useProgram(p.program);gl.uniform1f(p.light,view.dim?0:1);
        gl.uniform1f(p.scale,baseRadius*2*view.zoom);gl.uniformMatrix3fv(p.basis,false,m);
      };
      apply(map);
      gl.bindVertexArray(null);gl.drawArrays(gl.TRIANGLES,0,3);
      apply(path);gl.uniform1f(path.current,view.step);
      gl.uniform1f(path.lift,liftScale(view));
      gl.uniform1f(path.featured,view.highlightLeg??-1);
      gl.uniform1f(path.opacity,routeOpacity(view));
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
      if(view.lines){
        gl.bindVertexArray(meshes[1].vao);
        const pixels=lineWidth(view);
        gl.uniform1f(path.radius,view.size*baseRadius*view.zoom);
        if(!view.adaptive){
          gl.uniform1f(path.pass,-1);gl.uniform1f(path.width,(pixels+(view.dim?1:1.44))/view.size);
          gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,meshes[1].n);
        }
        gl.uniform1f(path.pass,0);gl.uniform1f(path.width,pixels/view.size);
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,meshes[1].n);
      }
      gl.bindVertexArray(meshes[0].vao);
      const size=dpr*(Math.min(1,view.size/680)*.68+.81+Math.min(5,Math.log2(view.zoom)*.68));
      if(!view.fast){
        gl.uniform1f(path.pass,1);gl.uniform1f(path.width,size*2.5);
        gl.drawArrays(gl.POINTS,0,meshes[0].n);
      }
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

function lineWidth({zoom,dim}:View){
  return (dim?1.16:1.10)+Math.min(1.05,Math.log2(zoom)*.15);
}

// Keep the altitude transition identical to the turn() shader.
export function flattenFactor(zoom:number){
  const t=Math.max(0,Math.min(1,(baseRadius*2*zoom-1.15)/(3.2-1.15)));
  return t*t*(3-2*t);
}

// CPU orthographic fallback for browsers with GPU acceleration disabled.
function simplePlanet(canvas:HTMLCanvasElement,seq:Stop[],repaint:()=>void,onError?:(e:unknown)=>void):Planet{
  const ctx=canvas.getContext('2d')!, image=new Image(), temp=document.createElement('canvas');
  let pixels:Uint8ClampedArray|undefined;
  image.onerror=()=>onError?.(Error('Missing terrain texture'));
  image.onload=()=>{
    try{
      temp.width=2048;temp.height=1024;
      const c=temp.getContext('2d')!;c.drawImage(image,0,0,2048,1024);
      pixels=c.getImageData(0,0,2048,1024).data;
    }catch(e){if(onError){onError(e);return}}
    repaint();
  };
  image.src=relief;
  let cache:ImageData|undefined,terrain='',lastDraw='',trail=buildData(seq)[1];
  return {setRoute(list){seq=list;trail=buildData(seq)[1];lastDraw=''},
    paint(view){
      const n=Math.min(view.fast?472:1050,Math.round(view.size*Math.min(devicePixelRatio,1.5)));
      const ratio=n/view.size,r=n*baseRadius*view.zoom,c=n/2;
      const key=[n,view.lon,view.lat,view.zoom,view.dim,!!pixels].join('/');
      const signature=[key,view.size,view.lines,view.step,view.highlightLeg,view.print].join('/');
      if(lastDraw===signature)return;
      lastDraw=signature;
      if(canvas.width!==n)canvas.width=canvas.height=n;
      const t=view.lon*D,u=view.lat*D,st=Math.sin(t),ct=Math.cos(t),su=Math.sin(u),cu=Math.cos(u);
      if(!cache||key!==terrain){
        const raw=ctx.createImageData(n,n);
        const sea=view.dim?[16,22,28]:[163,208,228];
        const stone=view.dim?[91,93,92]:[255,251,239];
        const shadow=view.dim?[5,5,5]:[9,16,21];
        const near=smooth((view.zoom*baseRadius*2-4)/38);
        // Precompute the plate response for each value of its green channel.
        const ink=new Float32Array(256*4);
        const mask=new Float32Array(256),coastline=new Float32Array(n*2);
        for(let h=0;h<256;h++){
          const land=smooth((h-28)/32);
          mask[h]=land;
          const marks=(1-land)*.46*Math.max(-5,Math.min(11,h-20))+land*.74*Math.max(-28,Math.min(25,h-91));
          for(let k=0;k<3;k++)ink[h*4+k]=sea[k]+(stone[k]-sea[k])*land+marks*(view.dim?1-.92*near:1.48*(1-near));
          ink[h*4+3]=view.dim?26.5-19.6*land:28.8-27.3*land;
        }
        for(let j=0;j<n;j++) for(let i=0;i<n;i++) {
          const x=(i+.5-c)/r,y=(c-j-.5)/r,z2=1-x*x-y*y;
          if(z2<0) continue;
          const z=Math.sqrt(z2),q=z*cu-y*su;
          const lat=Math.asin(Math.min(1,Math.max(-1,y*cu+z*su)));
          const lon=Math.atan2(x*ct+q*st,q*ct-x*st);
          const off=((Math.min(1023,Math.floor(1024*(.5-lat/Math.PI)))*2048)+(Math.floor(2048*(.5+lon/(2*Math.PI)))%2048))*4;
          const a=(j*n+i)*4,h=(pixels?.[off+1]??20)*4;
          const side=(-x*.57+y*.73+z)/1.363,key=smooth((side+.7)/1.64);
          const edge=(1-z)**3, power=Math.max(0,side)**3;
          const shine=power*power*power*ink[h+3];
          if(!view.dim){
            const land=mask[h/4];
            const coast=(land-(coastline[(1-(j%2))*n+i-1]||0))*smooth((z-.06)/.32)*21.7*(1-near);
            coastline[(j%2)*n+i]=land;
            const incident=(-.61*x+.75*y+1.22*z)/1.5566;
            const diffuse=.49*(incident+Math.sqrt(incident*incident+.09));
            const bounce=edge*(28-20*diffuse),falloff=.93+.07*smooth(z/.35);
            for(let k=0;k<3;k++){
              const lit=((ink[h+k]+coast)*(.59+.41*diffuse)+shadow[k]*(1-diffuse)+shine+bounce)*falloff;
              raw.data[a+k]=lit+near*.78*(sea[k]*.56+stone[k]*.44-lit);
            }
            raw.data[a+3]=255*Math.min(1,z2*r*.5);
            continue;
          }
          const glow=edge*(23+56*key)+edge**4*(41+41*key);
          for(let k=0;k<3;k++){
            const lit=ink[h+k]*(.49+.51*key)+shadow[k]*(1-key)+shine+glow*(.98-.09*k);
            raw.data[a+k]=lit+near*.78*(sea[k]*.56+stone[k]*.44-lit);
          }
          raw.data[a+3]=255*Math.min(1,z2*r*.5);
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
      const colours=view.dim?['#ffc331','#ff5e6f']:['#ffbc0d','#e4002b'];
      const headColor=view.dim?'#fff':'#212b38';
      if(view.lines){
        const f=1-(1-flattenFactor(view.zoom))*liftScale(view);
        const paths=Array.from({length:5},()=>new Path2D());
        let prev:number[]|undefined,last=-1;
        for(let i=0;i<trail.length;i+=6){
          const inv=1/Math.hypot(trail[i],trail[i+1],trail[i+2]);
          const loc=projectFast(trail[i],trail[i+1],trail[i+2],inv);
          const depth=loc[2]*inv;
          if(depth<=.055){prev=undefined;continue}
          const rise=(1/inv-1)*(1-f)*smooth((depth-.12)/.24);
          loc[0]+=(loc[0]-c)*rise;loc[1]+=(loc[1]-c)*rise;
          const [x,y]=loc;
          if(prev&&Math.max(prev[0],x)>=0&&Math.max(prev[1],y)>=0&&Math.min(prev[0],x)<n&&Math.min(prev[1],y)<n){
            const leg=Math.ceil(trail[i+4]);
            if(leg===view.highlightLeg){prev=loc;continue}
            const draw=paths[leg===view.step?4:group(leg)+trail[i+3]];
            if(last!==i-6||Number.isInteger(trail[i-2]))draw.moveTo(prev[0],prev[1]);
            draw.lineTo(x,y);last=i;
          }
          prev=loc;
        }
        for(const [i,path] of paths.entries()){
          const dashed=i===4?seq[view.step]?.brand==='kfc':i%2;
          const alpha=routeOpacity(view)*(i===4?1:i<2?.32:.86);
          ctx.lineWidth=lineWidth(view)*ratio*(view.print?1.82:i===4?1.8:1);
          const underlay=ratio*(view.print?1.5:view.dim||dashed?1:1.44);
          ctx.lineWidth+=underlay;
          ctx.globalAlpha=(view.dim?.66:dashed?(view.print?.65:.4):.85)*alpha;
          ctx.strokeStyle=view.dim?'#060d13':dashed?'#750615':'#592e01';
          if(dashed)ctx.setLineDash([5*ratio,3*ratio]);
          ctx.stroke(path);
          ctx.lineWidth-=underlay;
          ctx.strokeStyle=i===4?headColor:colours[i%2];
          if(dashed){
            ctx.setLineDash([]);ctx.globalAlpha=.22*alpha;ctx.stroke(path);ctx.setLineDash([5*ratio,3*ratio]);
          }
          ctx.globalAlpha=alpha;ctx.stroke(path);ctx.setLineDash([]);
        }
      }
      const radius=ratio*(view.print?1.20:Math.min(3.35,.69+Math.log2(view.zoom)*.38));
      const marks=Array.from({length:5},()=>new Path2D());
      for(let i=0;i<seq.length;i++){
        const s=seq[i],[x,y,z]=projectFast(...s.xyz);
        if(z<=.055||x<0||y<0||x>=n||y>=n)continue;
        const square=s.brand==='kfc',head=view.step>=0&&Math.abs(i-view.step)<=1;
        const draw=marks[head?4:group(i)+Number(square)];
        if(square)draw.rect(x-radius,y-radius,2*radius,2*radius);
        else{draw.moveTo(x+radius,y);draw.arc(x,y,radius,0,2*Math.PI)}
      }
      for(const [i,draw] of marks.entries()){
        ctx.globalAlpha=routeOpacity(view)*(i===4?1:i<2?.43:.84);
        ctx.fillStyle=i===4?headColor:colours[i%2];
        ctx.fill(draw);
      }
      ctx.globalAlpha=1;
    },destroy(){image.onload=null;image.onerror=null;pixels=undefined;cache=undefined}
  };
}

function smooth(x:number){
  const t=Math.min(1,Math.max(0,x));
  return t*t*(3-2*t);
}
