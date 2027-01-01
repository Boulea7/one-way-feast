import raw from '../../sources/field/dec_corners/blocks.json';

// Each path is centimetres east and north of the midpoint. Keep the pin
// coordinates and courtyard winding from the offline geospatial audit.
type Pair=[number,number];
type Block=[number,string,number,number[][]];
export type Survey={key:string;metres:number;ids:[string,string];latlon:[Pair,Pair];
  pins:[number,number,number,number];roofs:[number|null,number|null];blocks:Block[];parcels:Block[]};
export const surveys=raw as Survey[];
export const findSurvey=(name:string|null)=>surveys.find(s=>s.key===name)||surveys[0];
export const surveyFor=(id:string)=>id?surveys.find(s=>s.ids.includes(id)):undefined;
export const radians=Math.PI/180;

type Feature={id:number;kind:string;floors:number;path:Path2D;rings:number[][];x:number;y:number;r:number};
const atlas=new WeakMap<Survey,Feature[]>();
function features(s:Survey){
  const cached=atlas.get(s);
  if(cached)return cached;
  const rows=[...s.blocks,...s.parcels].map(([id,kind,floors,rings])=>{
    const path=new Path2D();
    let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity;
    for(const ring of rings){
      for(let i=0;i<ring.length;i+=2){
        const x=ring[i]/100,y=ring[i+1]/100;
        if(!i)path.moveTo(x,y);else path.lineTo(x,y);
        minX=Math.min(x,minX);minY=Math.min(y,minY);
        maxX=Math.max(maxX,x);maxY=Math.max(maxY,y);
      }
      if('bmglpa'.includes(kind))path.closePath();
    }
    return {id,kind,floors,path,rings,x:(minX+maxX)/2,y:(minY+maxY)/2,
      r:Math.hypot(maxX-minX,maxY-minY)/2};
  });
  atlas.set(s,rows);
  return rows;
}

export function bearing(s:Survey){
  const [a,b,c,d]=s.pins;
  const adjust=s.key==='L256'?-29:s.key==='L243'?25:s.key==='L225'?22:s.key==='L4029'?-18:-14;
  return Math.atan2(d-b,c-a)/radians+adjust;
}

export function framing(s:Survey,width:number,height:number,turn:number,tilt:number){
  const alpha=tilt*.916, cos=Math.cos(turn*radians),sin=Math.sin(turn*radians);
  const squash=Math.cos(alpha),up=Math.sin(alpha);
  const span=s.metres*(s.key==='L256'?3.0:s.key==='L4029'?2.36:s.key==='R004'?1.63:2.04);
  const [xa,ya,xb,yb]=s.pins;
  const ax=cos*xa+sin*ya,ay=(sin*xa-cos*ya)*squash;
  const bx=cos*xb+sin*yb,by=(sin*xb-cos*yb)*squash;
  const scale=Math.min(Math.min(width,height*1.23)/span,(width-92)*100/Math.abs(bx-ax),
    (height-147)*100/Math.abs(by-ay));
  const x=width/2,y=height/2+Math.min(34,height*.084);
  const map=(east:number,north:number,z=0):Pair=>[x+(east*cos+north*sin)*scale,
    y+((east*sin-north*cos)*squash-z*up)*scale];
  const a=map(xa/100,ya/100),b=map(xb/100,yb/100);
  const bar=[1,2,5,10,20,25,50,100,200,500].filter(m=>m*scale<Math.min(93,width*.205)).at(-1)||1;
  return {map,a,b,bar,scale,x,y,cos,sin,squash,up,turn,width,height};
}

type Frame=ReturnType<typeof framing>;
type Pen=CanvasRenderingContext2D;
const colours={
  sun:{ground:'#e7e1d5',paving:'#e9e4db',road:'#fffdf8',edge:'#cfc7b9',park:'#bdc9a8',
    water:'#a8cbd1',roof:'#fffdf9',west:'#d5ccbc',east:'#b6ab9c',border:'#8a75632e',shadow:'#674f3935',dot:'#ad9c8954',
    trim:'#fffcf6',hot:'#e4002b',cold:'#685b52',old:'#f2e9dd',trail:'#221c18'},
  night:{ground:'#262524',paving:'#302e2c',road:'#45423f',edge:'#151411',park:'#374333',
    water:'#38545c',roof:'#625f59',west:'#46433d',east:'#35322f',border:'#c0b29450',shadow:'#02020190',dot:'#c5b49235',
    trim:'#c0afa0',hot:'#ff4860',cold:'#e4d9c4',old:'#726558',trail:'#fffcf4'}
};

export function paint(canvas:HTMLCanvasElement,s:Survey,f:Frame,night:boolean,ratio:number,settled:boolean){
  const ctx=canvas.getContext('2d')!;
  const {map,width:w,height:h,cos:C,sin:S,x,y,scale:k,squash:q,up:u}=f;
  const ink=night?colours.night:colours.sun, chicken=s.key==='L256';
  const hot=chicken?ink.hot:'#ffbc0d';
  const transform=(dx=0,dy=0)=>ctx.setTransform(C*k*ratio,S*k*q*ratio,S*k*ratio,-C*k*q*ratio,
    (x+dx)*ratio,(y+dy)*ratio);
  const screen=()=>ctx.setTransform(ratio,0,0,ratio,0,0);
  const pen=(path:Path2D,stroke:string,px:number)=>{
    ctx.strokeStyle=stroke;ctx.lineWidth=px;ctx.stroke(path);
  };
  const fill=(path:Path2D,colour:string)=>{ctx.fillStyle=colour;ctx.fill(path,'evenodd')};
  screen();
  ctx.fillStyle=ink.ground;ctx.fillRect(0,0,w,h);
  ctx.lineJoin='round';ctx.lineCap='round';
  transform();
  const layer=features(s).filter(o=>{
    const [a,b]=map(o.x,o.y),r=o.r*k+42;
    return a>=-r&&b>=-r&&a<=w+r&&b<=h+r;
  });
  const grouped=(kind:string)=>layer.filter(g=>g.kind===kind);
  for(const {path,kind} of layer){
    if(kind==='p')fill(path,ink.water);
    if(kind==='g')fill(path,ink.park);
    if(kind==='m'||kind==='a')fill(path,ink.paving);
  }
  // The dot grid is projected with the ground plane.
  const step=f.bar*(k*f.bar>40?.25:.5);
  const limit=Math.hypot(w,h)/(k*q)*.62;
  const max=Math.min(48,Math.ceil(limit/step));
  ctx.fillStyle=ink.dot;
  for(let a=-max;a<=max;a++)for(let b=-max;b<=max;b++)
    ctx.fillRect(a*step,b*step,1.25/k,1.25/(k*q));

  const widths:Record<string,number>={w:4,r:7.1,s:4.65,t:2.8,f:1.5};
  const roads=layer.filter(o=>o.kind in widths);
  for(const outline of [true,false])for(const o of roads){
    const size=Math.max((o.kind==='f'?1:1.7)/k,widths[o.kind]);
    if(o.kind==='w'){if(outline)pen(o.path,ink.water,size);continue}
    pen(o.path,outline?ink.edge:ink.road,size+(outline?1.55/k:0));
  }
  ctx.setLineDash([1.9,2.2]);
  for(const o of grouped('r'))pen(o.path,ink.edge,.95/k);
  ctx.setLineDash([]);
  for(const o of grouped('m')){
    fill(o.path,hot+'36');
    ctx.setLineDash([5/k,4/k]);pen(o.path,'#ae7100',1.6/k);ctx.setLineDash([]);
  }
  const land=grouped('l');
  if(land.length){
    const ring=new Path2D();ring.arc(s.pins[2]/100,s.pins[3]/100,107,0,2*Math.PI);
    fill(ring,hot+'26');ctx.setLineDash([6/k,4/k]);pen(ring,night?hot:'#946203',1.35/k);ctx.setLineDash([]);
    for(const o of land){
      fill(o.path,o.id===420?ink.old:hot);pen(o.path,ink.cold,1.15/k);
    }
  }

  const blocks=grouped('b').map(o=>{
    // A diagram, not surveyed heights. Unknown levels have a common height.
    const height=(chicken&&s.roofs[0]===o.id?10.5:o.floors?Math.min(8,o.floors)*3.1:8);
    const dz=Math.min(height*k,Math.min(48,h*.12))*u;
    const depth=(S*o.x-C*o.y),mark=s.roofs.indexOf(o.id);
    const cast=s.roofs[0]===o.id&&!s.ids[0];
    return {...o,dz,depth,mark,cast};
  }).sort((a,b)=>a.depth-b.depth);
  if(u>.005){
    const shade=new Path2D();
    for(const o of blocks)shade.addPath(o.path);
    // A soft ambient edge plus directional contact shadows. Disable blur
    // while turning so even the 640-object Tokyo block stays responsive.
    transform(-3*u,5*u);
    if(settled){ctx.shadowColor=ink.shadow;ctx.shadowBlur=ratio*10*u}
    ctx.fillStyle=ink.shadow;ctx.fill(shade);
    ctx.shadowBlur=0;ctx.shadowColor='transparent';
    for(const o of blocks){
      transform(-.45*o.dz,.57*o.dz);
      fill(o.path,ink.shadow);
    }
  }
  const anchors:[Pair,Pair]=[[...f.a],[...f.b]];
  for(const o of blocks){
    const {dz,mark,cast}=o;
    if(dz>.2)walls(ctx,o.rings,dz,map,screen,cast?[ink.west,ink.east]:mark<0?[ink.west,ink.east]:
      chicken?['#e4002b','#aa001e']:['#f3a30d','#c5790c'],chicken&&mark>=0);
    transform(0,-dz);
    fill(o.path,cast?ink.old:mark<0?ink.roof:chicken?(night?'#993143':'#fff8eb'):(night?'#c68b18':'#ffda74'));
    const trim=cast?ink.cold:mark<0?ink.border:chicken?ink.hot:'#b37706';
    pen(o.path,trim,(mark<0?.88:1.65)/k);
    if(dz>8&&o.r*k>20){
      ctx.save();ctx.clip(o.path,'evenodd');
      pen(o.path,mark<0?ink.border:trim,5/k);
      pen(o.path,mark<0?ink.trim:cast?ink.old:hot,3.5/k);
      ctx.restore();
    }
    if(chicken&&mark>=0){
      // Printed trim on the model, aligned to the measured mall rectangle.
      // A single pin plane keeps the floor-to-floor distance out of the map.
      ctx.save();
      ctx.clip(o.path);
      ctx.rotate(-.0895);
      ctx.fillStyle=night?'#ffd8d9':'#e4002b';
      for(const edge of [-1,1])for(const offset of [-12,0,12])
        ctx.fillRect(6+offset-3,edge<0?-53:28,6,7);
      ctx.restore();
    }
    if(mark>=0)s.roofs.forEach((ref,i)=>{if(ref===o.id)anchors[i][1]-=dz});
  }
  screen();
  return anchors;
}

function walls(ctx:Pen,rings:number[][],height:number,map:Frame['map'],screen:()=>void,paint:string[],stripe:boolean){
  screen();
  for(const ring of rings){
    let [x,y]=map(ring.at(-2)!/100,ring.at(-1)!/100);
    for(let j=0;j<ring.length;j+=2){
      const [a,b]=map(ring[j]/100,ring[j+1]/100);
      // Front faces only. The courtyard winding reverses this naturally.
      if(a>x+.01){
        ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(a,b);ctx.lineTo(a,b-height);ctx.lineTo(x,y-height);ctx.closePath();
        ctx.fillStyle=(b-y)>(a-x)*.07?paint[0]:paint[1];ctx.fill();
        ctx.lineWidth=.5;ctx.strokeStyle=ctx.fillStyle;ctx.stroke();
        if(stripe&&height>4){
          const shade=ctx.fillStyle===paint[0]?'#fff5dd':'#dfcdb2';
          const step=Math.hypot(b-y,a-x)>180?15:9;
          ctx.fillStyle=shade;
          for(let i=1;i<step-1;i+=2){
            const p=i/step,t=(i+1)/step,X=x+(a-x)*p,Y=y+(b-y)*p;
            const endX=x+(a-x)*t,endY=y+(b-y)*t;
            ctx.beginPath();
            ctx.moveTo(X,Y-height*.09);ctx.lineTo(endX,endY-height*.09);
            ctx.lineTo(endX,endY-height*.95);ctx.lineTo(X,Y-height*.95);
            ctx.closePath();ctx.fill();
          }
        }else if(height>11&&a-x>5){
          ctx.beginPath();ctx.moveTo(x,y-.78*height);ctx.lineTo(a,b-.78*height);
          ctx.lineWidth=.95;ctx.strokeStyle='#fff7ed50';ctx.stroke();
        }
      }
      x=a;y=b;
    }
  }
}
