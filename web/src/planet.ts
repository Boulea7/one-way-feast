import relief from './relief.webp';
import { type Stop, radians } from './data';

export type View={lon:number;lat:number;zoom:number;size:number;dim:boolean;lines:boolean;step:number};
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
  vec3 rim=mix(vec3(.15,.68,.92),vec3(.11,.42,.65),light);
  float coverage=1.-smoothstep(1.-fwidth(r)*.60,1.+fwidth(r)*.60,r);
  float u=max(0.,r-1.);
  float a=(.52*exp(-u*130.)+.20*exp(-u*31.)+.1*exp(-u*13.))*(1.-.54*light);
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
  vec3 lighting=normalize(vec3(-.72,.9,.86));
  float side=clamp(dot(lighting,n),-.75,1.);
  float edge=pow(1.-z,3.);
  float high=smoothstep(4.,50.,scale);
  vec3 night=c*vec3(.93,1.,1.04)*(.57+side*.40)+vec3(.003,.012,.023);
  float bright=smoothstep(.13,.37,c.g);
  vec3 paper=mix(vec3(.38,.62,.67),vec3(.85,.86,.72),bright)*(.88+side*.14);
  paper+=vec3(c.g-.26)*.33;
  c=mix(night,paper,light);
  c=mix(c,mix(vec3(.048,.123,.163),vec3(.67,.76,.73),light),high*.87);
  c+=rim*(edge*.72+pow(1.-z,12.)*.42)*(.63+side*.37)*(1.-light*.69);
  c+=vec3(.04,.11,.16)*max(.0,side-.55)*pow(1.-z,.60);
  // Regional views use a subtle, zoom-dependent geographic graticule.
  vec2 ll=vec2(360.*(uv.x-.5),180.*(.5-uv.y));
  float interval=scale<10.?2.:(scale<40.?1.:(scale<120.?.2:(scale<700.?.05:.01)));
  vec2 g=ll/interval;
  vec2 d=abs(fract(g-.5)-.5)/max(fwidth(g),vec2(.00001));
  float line=(1.-smoothstep(.14,1.,min(d.x,d.y)))*smoothstep(4.,10.,scale);
  c=mix(c,mix(vec3(.74,.93,1.),vec3(.2,.4,.38),light),.12*line);
  outColor=mix(glow,vec4(c,1.),coverage);
}`;
const pins=`#version 300 es
precision highp float;
layout(location=0) in vec3 xyz;
layout(location=1) in float brand;
layout(location=2) in float seq;
uniform mat3 basis;
uniform float scale, width, current, light, pass;
out vec3 tint;
out float alpha;
void main(){
  vec3 surface=normalize(xyz);
  vec3 rot=basis*mix(xyz,surface,smoothstep(1.15,3.2,scale));
  gl_Position=vec4(rot.xy*scale,0.,1.);
  gl_PointSize=width;
  float visible=smoothstep(-.006,.05,rot.z);
  if(rot.z<0. && length(rot.xy)>1.001) visible=.65;
  float head=1.-smoothstep(.0,4.,abs(current-seq));
  float done=step(seq,current);
  vec3 gold=mix(vec3(1.,.75,.20),vec3(.98,.56,.015),light);
  vec3 red=mix(vec3(1.,.29,.14),vec3(.76,.055,.04),light);
  tint=mix(gold,red,brand);
  if(pass<.5) {
    tint=mix(tint,vec3(.75,.97,1.),.12);
    alpha=visible*(current<0.?.69:.29+.48*done);
  }else if(pass<1.5){
    alpha=visible*mix(.082,.031,light);
  }else{
    alpha=visible*(current<0.?.95:.56+.43*done);
  }
  if(current>=0.)tint=mix(tint,mix(vec3(1.,1.,.98),vec3(.04,.17,.23),light),head*.92);
}`;
const paint=`#version 300 es
precision highp float;
in vec3 tint;
in float alpha;
uniform float pass;
out vec4 outColor;
void main(){
  float a=alpha;
  if(pass>.5) {
    vec2 p=gl_PointCoord*2.-1.;
    float f=dot(p,p);
    a*=pass>1.5?1.-smoothstep(.32,.99,f):max(0.,(exp(-f*3.)-.05));
  }
  outColor=vec4(tint*a,a);
}`;

function buildData(route:Stop[]){
  const points=new Float32Array(route.length*5);
  const trail:number[]=[];
  for(let i=0;i<route.length;i++){
    const s=route[i],v=s.xyz,color=s.brand==='kfc'?1:0;
    points.set([v[0],v[1],v[2],color,i],i*5);
    if(i){
      const u=route[i-1].xyz;
      const angle=Math.acos(Math.min(1,Math.max(-1,u[0]*v[0]+u[1]*v[1]+u[2]*v[2])));
      const count=Math.ceil(angle/(.25*radians));
      if(count>1){
        for(let j=1;j<count;j++){
          const t=j/count;
          const lift=Math.min(.078,Math.max(0,(angle-.05)*.145));
          const co=(1+lift*Math.sin(t*Math.PI))/Math.sin(angle);
          const a=Math.sin((1-t)*angle)*co,b=Math.sin(t*angle)*co;
          trail.push(a*u[0]+b*v[0],a*u[1]+b*v[1],a*u[2]+b*v[2],color,i-1+t);
        }
      }
    }
    trail.push(v[0],v[1],v[2],color,i);
  }
  return [points,new Float32Array(trail)];
}

export function initPlanet(canvas:HTMLCanvasElement,seq:Stop[],repaint:()=>void):Planet{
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
      width:loc('width'),current:loc('current')};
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
  const meshes=[0,1].map(()=>({vao:gl.createVertexArray(),buf:gl.createBuffer(),n:0}));
  function setRoute(seq:Stop[]){
    buildData(seq).forEach((data,i)=>{
      const item=meshes[i];item.n=data.length/5;
      gl!.bindVertexArray(item.vao);gl!.bindBuffer(gl!.ARRAY_BUFFER,item.buf);
      gl!.bufferData(gl!.ARRAY_BUFFER,data,gl!.STATIC_DRAW);
      for(const [k,n,offset] of [[0,3,0],[1,1,12],[2,1,16]]){
        gl!.enableVertexAttribArray(k);gl!.vertexAttribPointer(k,n,gl!.FLOAT,false,20,offset);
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
        gl.bindVertexArray(meshes[1].vao);gl.uniform1f(path.pass,0);
        gl.drawArrays(gl.LINE_STRIP,0,meshes[1].n);
      }
      gl.bindVertexArray(meshes[0].vao);
      const size=dpr*(Math.min(1,view.size/680)*.67+.83+Math.min(5,Math.log2(view.zoom)*.68));
      gl.uniform1f(path.pass,1);gl.uniform1f(path.width,size*2.75);
      gl.drawArrays(gl.POINTS,0,meshes[0].n);
      gl.uniform1f(path.pass,2);gl.uniform1f(path.width,size);
      gl.drawArrays(gl.POINTS,0,meshes[0].n);
      gl.bindVertexArray(null);
    },
    destroy(){
      image.onload=null;
      for(const geo of meshes){gl.deleteBuffer(geo.buf);gl.deleteVertexArray(geo.vao)}
      gl.deleteTexture(tex);gl.deleteProgram(map.program);gl.deleteProgram(path.program);
    }
  };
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
  let prev='',back=document.createElement('canvas'), trail=buildData(seq)[1];
  return {setRoute(list){seq=list;trail=buildData(seq)[1];prev=''},
    paint(view){
      const n=Math.min(1100,Math.round(view.size*Math.min(devicePixelRatio,1.5))),r=n*baseRadius*view.zoom,c=n/2;
      const signature=[n,view.lon,view.lat,view.zoom,view.dim,view.lines,!!pixels].join('/');
      if(prev===signature)return;
      prev=signature;canvas.width=canvas.height=n;
      const t=view.lon*D,u=view.lat*D,st=Math.sin(t),ct=Math.cos(t),su=Math.sin(u),cu=Math.cos(u);
      const raw=ctx.createImageData(n,n);
      for(let j=0;j<n;j++) for(let i=0;i<n;i++) {
        const x=(i-c)/r,y=(c-j)/r,z2=1-x*x-y*y;
        if(z2<0) continue;
        const z=Math.sqrt(z2),q=z*cu-y*su;
        const lat=Math.asin(Math.min(1,Math.max(-1,y*cu+z*su)));
        const lon=Math.atan2(x*ct+q*st,q*ct-x*st);
        const off=((Math.min(1023,Math.floor(1024*(.5-lat/Math.PI)))*2048)+(Math.floor(2048*(.5+lon/(2*Math.PI)))%2048))*4;
        const a=(j*n+i)*4, shade=.76+.28*(-x*.64+y*.7+z*.85);
        const halo=(1-z)**3,base=pixels?.[off+1]??32;
        if(view.dim) {
          raw.data[a]=(pixels?.[off]??11)*shade+32*halo;
          raw.data[a+1]=base*shade+135*halo;
          raw.data[a+2]=(pixels?.[off+2]??54)*shade+175*halo;
        }else{
          raw.data[a]=(74+base*1.8)*shade;raw.data[a+1]=(148+base*1.05)*shade;raw.data[a+2]=(165+base*.6)*shade;
        }
        raw.data[a+3]=255;
      }
      ctx.putImageData(raw,0,0);
      const v={...view,size:n};
      if(view.lines){
        ctx.strokeStyle=view.dim?'#ffc078a0':'#774822aa';ctx.lineWidth=.83;ctx.beginPath();
        let move=true;
        for(let i=0;i<trail.length;i+=5){
          const k=view.zoom>2?1/Math.hypot(trail[i],trail[i+1],trail[i+2]):1;
          const [x,y,z]=project(v,[trail[i]*k,trail[i+1]*k,trail[i+2]*k]);
          if(z<=0){move=true;continue}
          if(move)ctx.moveTo(x,y);else ctx.lineTo(x,y);move=false;
        }
        ctx.stroke();
      }
      const radius=Math.min(4,.81+Math.log2(view.zoom)*.36);
      for(const b of ['mcd','kfc']){
        ctx.fillStyle=b==='mcd'?(view.dim?'#ffbf42':'#e59405'):'#ff543c';
        ctx.beginPath();
        for(const s of seq){
          if(s.brand!==b) continue;
          const [x,y,z]=project(v,s.xyz);
          if(z>0 && x>=0 && y>=0 && x<n && y<n){ctx.moveTo(x+radius,y);ctx.arc(x,y,radius,0,2*Math.PI)}
        }
        ctx.fill();
      }
      back.width=back.height=Math.ceil(n/3);
      const g=back.getContext('2d')!;g.drawImage(canvas,0,0,back.width,back.height);
      if(view.dim){
        ctx.save();ctx.globalCompositeOperation='screen';ctx.globalAlpha=.19;ctx.filter='blur(4px)';
        ctx.drawImage(back,0,0,n,n);ctx.restore();
      }
    },destroy(){image.onload=null;pixels=undefined;back.width=0}
  };
}
