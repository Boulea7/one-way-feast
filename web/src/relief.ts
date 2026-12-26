export type Field={cols:number;rows:number;hmax:number;mesh:Uint8Array;w:number;h:number};
export type ReliefView={cx:number;cy:number;span:number;angle:number;width:number;height:number};

// Each grid strip splits its cells along the NE–SW diagonal. Interpolate
// on that same triangle so a marker stays anchored even on steep ridges.
function elevation({cols,rows,mesh}:Field,x:number,y:number){
  const u=Math.max(0,Math.min(1,x))*(cols-1),v=Math.max(0,Math.min(1,y))*(rows-1);
  const i=Math.min(cols-2,Math.floor(u)),j=Math.min(rows-2,Math.floor(v));
  const k=j*cols+i,a=u-i,b=v-j;
  return (a+b<=1
    ? mesh[k]*(1-a-b)+mesh[k+1]*a+mesh[k+cols]*b
    : mesh[k+cols+1]*(a+b-1)+mesh[k+1]*(1-b)+mesh[k+cols]*(1-a))/255;
}

// Map width is the world unit. Fit the full relief to 5% of it, with
// less exaggeration at close range. The optical axis meets the ground.
function camera(f:Field,v:ReliefView){
  const t=v.angle*Math.PI/180,s=Math.sin(t),c=Math.cos(t);
  const aspect=f.h/f.w,rise=Math.min(.05,.15*v.span);
  const perspective=.42*s/Math.max(.5,v.span);
  const scale=2/v.span,vertical=scale*v.width/v.height;
  const z=elevation(f,v.cx,v.cy);
  // Column-major clip transform on center-relative (u, v, height, 1).
  return {z,s,m:[
    scale,0,0,0,
    0,-vertical*c*aspect,-.4*s*aspect,-perspective*s*aspect,
    0,vertical*s*rise,-.4*c*rise,-perspective*c*rise,
    0,0,0,1
  ]};
}

export function projectRelief(f:Field,v:ReliefView,x:number,y:number):[number,number]{
  const {m,z}=camera(f,v);
  const dy=y-v.cy,dz=elevation(f,x,y)-z,w=1+m[7]*dy+m[11]*dz;
  return [v.width*(1+m[0]*(x-v.cx)/w)/2,v.height*(1-(m[5]*dy+m[9]*dz)/w)/2];
}

const vertex=`#version 300 es
layout(location=0) in vec4 point;
uniform mat4 camera;
uniform vec3 center;
out vec2 uv;
out float shade;
void main(){
  uv=point.xy;
  shade=point.w;
  gl_Position=camera*vec4(point.xyz-center,1.);
}`;
const fragment=`#version 300 es
precision highp float;
in vec2 uv;
in float shade;
uniform sampler2D plate;
uniform float tilt;
uniform bool soften;
out vec4 color;
void main(){
  vec3 ink=texture(plate,uv).rgb;
  float cover=1.;
  if(soften){
    vec2 edge=min(uv,1.-uv);
    cover=smoothstep(0.,.055,edge.x)*smoothstep(0.,.145,edge.y);
  }
  color=vec4(ink*(1.+tilt*shade)*cover,cover);
}`;

function surface({cols,rows,mesh,w,h}:Field){
  const vertices=new Float32Array(4*mesh.length);
  const indices=new Uint32Array((2*cols+1)*(rows-1));
  let n=0;
  for(let j=0;j<rows;j++){
    for(let i=0;i<cols;i++){
      const k=j*cols+i;
      vertices[4*k]=i/(cols-1);
      vertices[4*k+1]=j/(rows-1);
      vertices[4*k+2]=mesh[k]/255;
      // Soft northwest light supplements the baked detail when tilted.
      const dx=(mesh[i+1<cols?k+1:k]-mesh[i?k-1:k])*(cols-1)/510;
      const dy=(mesh[j+1<rows?k+cols:k]-mesh[j?k-cols:k])*(rows-1)*w/h/510;
      vertices[4*k+3]=.22*(dx+dy)/Math.hypot(10,dx,dy);
      if(j+1<rows){
        indices[n++]=k;
        indices[n++]=k+cols;
      }
    }
    if(j+1<rows)indices[n++]=0xffffffff; // WebGL2 fixed restart index
  }
  return {vertices,indices};
}

export function relief(canvas:HTMLCanvasElement,img:HTMLImageElement,field:Field,soften=false){
  const gl=canvas.getContext('webgl2',{alpha:true,depth:true,antialias:true});
  if(!gl)return null;
  const program=gl.createProgram(),vao=gl.createVertexArray(),texture=gl.createTexture();
  const points=gl.createBuffer(),strip=gl.createBuffer();
  const dispose=()=>{
    if(gl.getParameter(gl.CURRENT_PROGRAM)===program)gl.useProgram(null);
    gl.deleteVertexArray(vao);
    gl.deleteBuffer(points);
    gl.deleteBuffer(strip);
    gl.deleteTexture(texture);
    gl.deleteProgram(program);
  };
  try{
    if(!program||!vao||!texture||!points||!strip)throw Error('Terrain allocation failed');
    for(const [type,source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]] as const){
      const shader=gl.createShader(type);
      if(!shader)throw Error('Terrain shader unavailable');
      gl.shaderSource(shader,source);
      gl.compileShader(shader);
      gl.attachShader(program,shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program) || 'Terrain link failed');
    const transform=gl.getUniformLocation(program,'camera'),center=gl.getUniformLocation(program,'center');
    const tilt=gl.getUniformLocation(program,'tilt');
    gl.useProgram(program);
    gl.uniform1i(gl.getUniformLocation(program,'soften'),soften?1:0);
    const {vertices,indices}=surface(field),count=indices.length;
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER,points);
    gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0,4,gl.FLOAT,false,0,0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,strip);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
    gl.bindTexture(gl.TEXTURE_2D,texture);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    gl.generateMipmap(gl.TEXTURE_2D);
    if(gl.getError()!==gl.NO_ERROR)throw Error('Terrain upload failed');
    return {dispose,draw(v:ReliefView){
      const {z,s,m}=camera(field,v);
      gl.viewport(0,0,canvas.width,canvas.height);
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.useProgram(program);
      gl.bindVertexArray(vao);
      gl.bindTexture(gl.TEXTURE_2D,texture);
      gl.uniformMatrix4fv(transform,false,m);
      gl.uniform3f(center,v.cx,v.cy,z);
      gl.uniform1f(tilt,s);
      gl.drawElements(gl.TRIANGLE_STRIP,count,gl.UNSIGNED_INT,0);
    }};
  }catch(error){
    dispose();
    console.warn('Terrain renderer unavailable',error);
    return null;
  }
}
