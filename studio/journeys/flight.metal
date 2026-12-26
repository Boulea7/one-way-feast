#include <metal_stdlib>
using namespace metal;

struct View {
    float4 east, north, front;
    float4 canvas;  // width, height, time, aspect
    float4 globe;   // center xy, projected radius, camera distance
    float4 phase;   // pin size, exposure, sun drift, sunrise
};

float rand2(float2 xy) {
    float3 p=fract(xy.xyx*float3(.1031, .1030, .0973));
    p+=dot(p,p.yzx+33.33);
    return fract((p.x+p.y)*p.z);
}

float stars(float2 p,float density) {
    float2 id=floor(p);
    float seed=rand2(id);
    float2 d=fract(p)-float2(.2+.6*rand2(id+1.3),.2+.6*rand2(id+6.8));
    float light=exp2(-dot(d,d)*density);
    return light*smoothstep(.84,.999,seed)*(.11+.89*pow(seed,80.));
}

vertex float4 coverSky(uint ix [[vertex_id]]) {
    return float4(ix==1?3.:-1.,ix==2?3.:-1.,0.,1.);
}

fragment float4 shade(float4 px [[position]],constant View &v [[buffer(0)]],
                      texture2d<float> relief [[texture(0)]]) {
    constexpr sampler smp(filter::linear,mip_filter::linear,s_address::repeat,t_address::clamp_to_edge);
    float2 uv=px.xy/v.canvas.xy;
    float t=v.canvas.z;
    float2 p=(px.xy-v.globe.xy)*float2(1.,-1.)/v.globe.z;
    float r=length(p);
    float2 dir=normalize(p+float2(.000001));
    float2 sun=float2(cos(v.phase.z),sin(v.phase.z));
    float side=saturate(.48+.52*dot(dir,sun));
    float highlight=pow(side,22.);
    float3 blue=float3(.18,.71,.99);
    float3 gold=float3(1.,.73,.39);
    float3 limbColor=mix(blue,gold,.82*highlight);
    float outside=max(0.,r-1.);
    float3 fog=limbColor*(.57*exp(-outside*143.)+.28*exp(-outside*46.)+.102*exp(-outside*12.))*(.15+side);
    float edge=length(p-sun*1.003);
    float3 flare=gold*(.76*exp(-edge*58.)+.165*exp(-edge*8.));
    float2 delta=(p-sun*1.003);
    float streak=length(delta*float2(.28,4.85));
    flare+=v.phase.w*(gold*(exp(-edge*9.)*.39+exp(-streak*12.)*.52)+
                      float3(1.,.9,.74)*(1.-smoothstep(.010,.020,edge)));
    flare+=v.phase.w*float3(.27,.11,.068)*exp(-abs(r-1.)*7.)*highlight;
    float3 field=float3(.010,.024,.053)+float3(.008,.036,.051)*exp(-.6*length(p-float2(-.91,.59)));
    float2 space=px.xy/v.canvas.y*2160.;
    float2 wind=float2(-.98*t,2.*sin(t*.09));
    field+=float3(.68,.84,1.)*(stars((space+wind)*.04,331.)*.77+
                           stars((space+wind*1.62)*.021,422.)*.91+stars((space+wind*2.5)*.071,154.)*.21);
    float3 bg=field+fog;
    float cd=v.globe.w;
    float3 ray=normalize(float3(p/sqrt(cd*cd-1.),-1.));
    float c=-cd*ray.z;
    float h=1.-cd*cd+c*c;
    float3 n=normalize(float3(0.,0.,cd)+(c-sqrt(max(h,0.)))*ray);
    float3 q=n.x*v.east.xyz+n.y*v.north.xyz+n.z*v.front.xyz;
    float2 ll=float2(.5+atan2(q.x,q.z)/(2.*M_PI_F),.5-asin(clamp(q.y,-1.,1.))/M_PI_F);
    float2 dx=dfdx(ll),dy=dfdy(ll);
    dx.x-=round(dx.x);dy.x-=round(dy.x);
    float width=max(.00002,.68*fwidth(r));
    if(r>1.+width)return float4(bg+flare,1.);
    float3 map=relief.sample(smp,ll,gradient2d(dx*.87,dy*.87)).rgb;
    float fresnel=1.-saturate(-dot(n,ray));
    float land=smoothstep(.002,.05,map.r-.30*map.b);
    float3 L=normalize(float3(sun,.55));
    float diffuse=dot(n,L);
    float terminator=smoothstep(-.54,.85,diffuse);
    float3 paper=map*float3(.82,.96,1.035)+float3(.022,.010,.009);
    float3 deep=map*float3(.49,.84,1.15);
    float3 c0=mix(deep,paper,land)*(.36+.75*terminator);
    c0+=mix(float3(.003,.007,.014),float3(.011,.037,.053),side);
    float spec=pow(saturate(dot(n,normalize(L-ray))),130.);
    c0+=float3(.28,.55,.73)*(.34*spec)*(1.-land);
    c0+=mix(float3(.047,.18,.23),float3(.10,.26,.32),side)*pow(fresnel,1.75);
    c0+=limbColor*(.13+.8*side)*pow(fresnel,5.4);
    c0+=float3(.11,.043,.008)*land*highlight*pow(fresnel,.57);
    c0+=float3(.0016)*(rand2(px.xy)-.5);
    c0=mix(c0,bg,smoothstep(1.-width,1.+width,r));
    float3 lit=c0+flare;
    float peak=max(lit.r,max(lit.g,lit.b));
    float shoulder=.83+.17*(1.-exp(-max(peak-.83,0.)/.17));
    return float4(lit*min(1.,shoulder/max(peak,.0001)),1.);
}

struct Projected {float2 px; float depth;};
Projected cinema(float3 p,constant View &v) {
    float3 z=float3(dot(p,v.east.xyz),dot(p,v.north.xyz),dot(p,v.front.xyz));
    float f=v.globe.w;
    float k=v.globe.z*sqrt(f*f-1.)/(f-z.z);
    // Elevated tracks are visible over the limb until the sphere actually occludes them.
    float d=f*z.z-1.+sqrt(max(0.,(dot(z,z)-1.000001)*(f*f-1.)));
    return {v.globe.xy+k*z.xy*float2(1.,-1.),d};
}
float4 ndc(float2 p,constant View &v) {
    return float4(p*float2(2.,-2.)/v.canvas.xy+float2(-1.,1.),0.,1.);
}
float3 pigment(float w){
    return w<0.?float3(1.,.304,.155):float3(1.,.699,.178);
}
struct Trail {
    float4 pos [[position]];
    float4 local;
    float4 light;
};
vertex Trail strand(uint i [[vertex_id]],uint j [[instance_id]],
                    constant View &v [[buffer(0)]],device const float4 *vertices [[buffer(1)]]) {
    float4 begin=vertices[j], end=vertices[j+1];
    float ts=abs(begin.w),te=abs(end.w);
    float progress=saturate((v.canvas.z-ts)/max(1e-8,te-ts));
    Projected a=cinema(begin.xyz,v), b=cinema(mix(begin.xyz,end.xyz,progress),v);
    float2 range=b.px-a.px;
    float len=length(range);
    float2 tangent=range/max(len,.00001);
    float2 norm=float2(tangent.y,-tangent.x);
    float k=v.phase.x;
    float w=k*5.4;
    bool right=(i==1||i==2||i==4);
    float2 p=float2(right?len+w:-w,(i==0||i==1||i==4)?-w:w);
    float4 pos=ndc(a.px+p.x*tangent+p.y*norm,v);
    float fade=smoothstep(-.008,.05,min(a.depth,b.depth));
    float hot=exp(-10.*max(0.,v.canvas.z-te));
    return {pos,float4(p/k,len/k,fade),float4(pigment(end.w),hot)};
}
fragment float4 threadLight(Trail v [[stage_in]]) {
    float2 p=v.local.xy;
    p.x-=clamp(p.x,0.,v.local.z);
    float d2=dot(p,p);
    float core=exp2(-d2*1.31);
    float halo=exp2(-d2*.169);
    float hot=v.light.a;
    float a=min(1.,v.local.z)*v.local.w;
    float3 color=mix(v.light.rgb,float3(1.,.91,.57),.72*hot);
    return float4(color*(core*.80+halo*.20)*(1.+hot*.12)*a,(core*.80+halo*.066)*a);
}

struct Pin {
    float4 pos [[position]];
    float size [[point_size]];
    float4 light;
};
vertex Pin star(uint i [[vertex_id]],constant View &v [[buffer(0)]],device const float4 *nodes [[buffer(1)]]) {
    float4 q=nodes[i];
    Projected p=cinema(q.xyz,v);
    float elapsed=v.canvas.z-abs(q.w);
    float on=step(0.,elapsed);
    float hot=on*exp(-elapsed*7.*on);
    float3 color=mix(float3(.40,.64,.87),pigment(q.w),on);
    float strength=smoothstep(-.012,.04,p.depth)*(.208+.625*on);
    return {ndc(p.px,v),v.phase.x*(4.7+on*2.7+hot*4.5),float4(color+hot*.23,strength)};
}
fragment float4 pinLight(Pin p [[stage_in]],float2 coord [[point_coord]]) {
    float2 xy=coord-.5;
    float q=dot(xy,xy);
    float k=p.light.w*(.75*exp2(-q*106.)+.22*exp2(-q*24.));
    return float4(p.light.rgb*k,k*.81);
}
