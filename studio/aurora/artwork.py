"""Typeset the Iceland miniature. All coordinates are 3840 by 2160, origin at upper left."""
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
import json
import sys

from render import SHOTS

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"film"))
from graphics import Frame, W, H, PROJECT, PAPER, SUN, GOLD, SOFT, INK, ICE
from graphics import clamp, smooth, ease, gate, width, emblem
from captions import caption

FPS,SECONDS=24,104
LENGTH=FPS*SECONDS
TITLE="只差三十九米 · One Way Feast"
CHAPTERS=[
    (0,"极光公路"), (8,"同一段路只走一次"), (12,"八个点八个音"), (20,"让车沿着路开"),
    (28,"四颗路钉"), (36,"下一桶炸鸡"), (42,"又是这个弯"), (48,"换一家店出发"),
    (59,"两处路口"), (64,"只改最后一段"), (76,"离店近一点"), (80,"三个出口，两个端点"),
    (87,"第三家呢"), (92,"天亮以后")
]
CUES=json.loads((HERE/"subtitles.json").read_text())
CUTS=[("frostcar",1,288),("icefield",1,384),("looproad",1,480),
      ("icefield",385,384),("looproad",481,288),("lastmetres",1,384),("frostcar",289,288)]
FRAMES=[(key,k) for key,first,count in CUTS for k in range(first,first+count)]
assert set(FRAMES)=={(k,n+1) for k,t in SHOTS.items() for n in range(t)}
assert len(FRAMES)==LENGTH==sum(SHOTS.values())
MINT,VIOLET,ROSE=0xff78ffdb,0xffd3bbff,0xffff7b6b
SKY,BUTTER=0xffbaf8ff,0xffffca72
SCORE={"A":0,"B":2,"C":12,"D":3,"E":14,"F":7,"G":5,"H":10}


@lru_cache(None)
def read(path):
    return json.loads(path.read_text())


ROAD=read(PROJECT/"data/iceland-roads/routes.json")
MODEL=ROAD["routes"]
EXACT=read(PROJECT/"data/iceland.json")
FIRST=MODEL["baseline"]
SAVE={name:(route["mm"]-FIRST["mm"])/1000 for name,route in MODEL.items()}


def txt(f,s,x,y,size,style="cn",color=PAPER,a=1,align="l",space=0,shadow=12):
    f.text(s,x,y,size,style,color,a,align,space,shadow=shadow)


def stroke(f,x,y,length,col,a):
    f.line(x,y,x+length*a,y,col,.77*a,3.6)
    f.dot(x+length*a,y,7.1,col,a)


def reveal(f,s,x,y,size,t,a,col=PAPER,spacing=4,delay=.046):
    for i,c in enumerate(s):
        k=(t-i*delay)/.46
        txt(f,c,x,y+49*(1-ease(k)),size,"title",col,smooth(k)*a)
        x+=width(c,size,"title")+spacing


def brand(f,x,y,a):
    emblem(f,x,y,1.94,a)
    txt(f,"单程食旅",x+149,y+57,59,"bold",PAPER,a,space=10)
    txt(f,"ONE WAY FEAST",x+151,y+105,32,"mono",GOLD,a,space=3)


def figure(f,num,x,y,size,unit,c,a=1):
    txt(f,num,x,y,size,"digits",c,a,space=-3)
    xx=x+width(num,size,"digits",-3)
    txt(f,unit,xx+28,y-4,size*.38,"medium",PAPER,a)
    return xx+width(unit,size*.38,"medium")+28


def tab(f,x,y,s,color,a):
    f.line(x,y-16,x+79*a,y-16,color,a,4)
    f.dot(x+79*a,y-16,7,color,a)
    txt(f,s,x+113,y,52,"medium",color,a,space=3)


def veil(f,a=1,wide=1600,x=180,y=415):
    # A radial veil preserves the headlight on the road underneath the copy.
    f.haze(x,y,wide,INK,.81*a)
    f.haze(x+422,y+34,wide*.57,INK,.39*a)


def coast(f,t):
    if t<4:
        a=gate(t,.16,3.99,.44,.25)
        veil(f,a,1940,y=535)
        brand(f,178,159,a)
        reveal(f,"只差",169,620,224,t-.29,a,PAPER,12,.085)
        reveal(f,"三十九米",166,900,242,t-.60,a,BUTTER,9,.073)
        b=gate(t,1.04,3.93,.5,.23)
        # A short brass measuring scale, engraved with 39 divisions.
        left,y=186,1028
        for i in range(40):
            x=left+i*24.9
            k=b*ease((t-1.01-i*.014)/.55)
            half=15 if i%5==0 or i==39 else 7
            f.line(x,y-k*half,x,y+k*half,BUTTER,k*.97,3.2)
        txt(f,"39 METRES",left,1138,51,"mono",PAPER,b,space=6)
        txt(f,"ICELAND",left+974,1138,51,"mono",SUN,b,"r",6)
    elif t<8:
        a=gate(t,4.15,7.78,.52,.38)
        veil(f,.60*a,1310)
        tab(f,174,226,"ICELAND",SUN,a)
        reveal(f,"冰岛八站",167,439,133,t-4.35,a)
    elif t<12:
        a=gate(t,8.09,11.92,.39,.31)
        veil(f,.86*a,1566,x=105,y=500)
        tab(f,173,262,"行车规则",BUTTER,a)
        reveal(f,"同一段路",169,498,129,t-8.5,a)
        reveal(f,"只走一次",169,664,129,t-9.49,a,BUTTER)
    elif t>96.25:
        a=gate(t,96.60,103.90,.95,.55)
        veil(f,a,2100,130,560)
        brand(f,179,189,a)
        b=gate(t,97.5,103.79,.85,.45)
        stroke(f,191,424,588,GOLD,b)
        txt(f,"晨星下的八个音",185,589,87,"title",SUN,b,space=5)
        txt(f,"原创配乐    /    104 秒",189,692,49,"medium",PAPER,b,space=2)
        txt(f,"Boulea7  /  One Way Feast",188,825,55,"latin",PAPER,
            gate(t,99.48,103.74,.6,.36),space=1)


def notes(f,score,j,x,y,col,a):
    """Eight station letters and the exact pitch intervals, timed to the glass notes."""
    gap=109
    for step in range(5):
        yy=y-27*step
        f.line(x-47,yy,x+gap*7+47,yy,SOFT,.26*a,2.1)
    for i,(letter,arrival) in enumerate(zip(score["order"],score["frames"])):
        d=(j-arrival)/FPS
        level=1. if d>=0 else .38
        cx=x+gap*i
        cy=y-SCORE[letter]*108/14
        beat=1-clamp(d/.56) if d>=0 else 0
        if beat:
            f.dot(cx,cy,47,col,.75*a*beat,glow=24)
            f.dot(cx,cy,24+39*(1-beat),col,.9*a*beat,3)
        f.dot(cx,cy,14.5+6*beat,col,level*a,0 if d>=0 else 2.8)
        txt(f,letter,cx,y+98-10*beat,57,"digits",PAPER if d>=0 else SOFT,level*a,"m")


def locator(f,meta,j,letter,col,delta,a):
    k=meta["names"].index(letter)
    x,y=meta["xy"][j-1][k]
    edge=min(x-90,W-90-x,y-258,1788-y)/99
    a*=smooth(edge)
    if not meta["visible"][j-1][k] or a<.001:
        return
    yy=y-174+40*(1-ease(delta/.25))
    f.dot(x,y,45+86*ease(delta/.49),col,a*clamp(1-delta/.55),5.2)
    f.line(x,y-44,x,yy+42,col,a,3.2)
    f.dot(x,yy,57,INK,.92*a)
    f.dot(x,yy,56,col,.98*a,4.3)
    txt(f,letter,x,yy+24,69,"digits",PAPER,a,"m",shadow=0)


def island(f,t,j,art):
    meta=read(art/"icefield/labels.json")
    if t<20:
        phase,key,col=12,"globe",SKY
        note="球面最短距离"
        num,unit=f"{EXACT['distance_km']:.2f}","公里"
    elif t<28:
        phase,key,col=20,"baseline",BUTTER
        note="街道  ·  可以重走"
        num,unit=f"{FIRST['mm']/1e6:.3f}","公里"
    elif t<60:
        phase,key,col=48,"strict",MINT
        note="街道  ·  路段不重复"
        num,unit=f"+{SAVE['strict']:.3f}","米"
    else:
        a=gate(t,60.13,63.99)
        veil(f,a)
        tab(f,178,229,"再看两个路口",ROSE,a)
        reveal(f,"各经过两次",173,458,132,t-60.42,a)
        for i,letter in enumerate(("J1","J2")):
            since=(j-meta["crossings"][i])/FPS
            b=smooth(since/.26)*a
            if b<=0: continue
            k=meta["names"].index(letter)
            x,y=meta["xy"][j-1][k]
            off=-1 if i==0 else 1
            f.dot(x,y,68,ROSE,.36*b,glow=37)
            f.dot(x,y,86+16*sin(since*pi)**2,ROSE,.91*b,7)
            f.line(x+off*87,y-40,x+off*184,y-147,ROSE,b,3.8)
            f.line(x+off*184,y-147,x+off*315,y-147,ROSE,b,3.8)
            f.haze(x+off*255,y-222,182,INK,.88*b)
            txt(f,f"0{i+1}",x+off*251,y-176,85,"digits",PAPER,b,"m")
        return
    score=meta["beats"][key]
    a=gate(t,phase+.03,60 if phase==48 else phase+7.94,.33,.32)
    veil(f,a)
    tab(f,178,222,note,col,a)
    start=phase+(.60 if phase==12 else 1.21 if phase==20 else 1.53)
    show=phase+(3.45 if phase==12 else 4.11 if phase==20 else 7.31)
    closed=gate(t,start,show+.19,.35,.25)
    if phase<48:
        if phase==12:
            reveal(f,"连起八家店",173,428,119,t-start,closed)
        else:
            reveal(f,"从F站出发",173,428,117,t-start,closed)
    else:
        reveal(f,"换到A站出发",173,428,106,t-start,closed)
    b=smooth((t-show)/.33)*a
    figure(f,num,166,443+25*(1-b),155,unit,col,b)
    notes(f,score,j,233,633,col,a)
    for i,(letter,hit) in enumerate(zip(score["order"],score["frames"])):
        d=(j-hit)/FPS
        delay=1.25 if i in (0,7) else .65 if phase!=48 else .91
        if 0<=d<delay:
            locator(f,meta,j,letter,col,d,gate(d,-.02,delay,.105,.185)*a)

def studs(f,t,art,j):
    q=read(art/"looproad/labels.json")
    points=dict(zip(q["keys"],q["frames"][j-1]))
    if 30.5<t<34.45 or 40.5<t<44.45:
        earlier=t<38
        first=30.5 if earlier else 40.5
        a=gate(t,first,first+3.95,.48,.33)
        col=BUTTER if earlier else ROSE
        veil(f,a,1272)
        tab(f,177,237,"第一次经过" if earlier else "第二次经过",col,a)
        for i,at in enumerate(q["cues"]["first" if earlier else "again"]):
            x,y=225+i*160,456-24*i
            d=(j-at)/FPS
            if i!=3:
                f.line(x+35,y-5,x+124,y-19,SOFT,a*.78,4)
            hot=(1-clamp(d/.52)) if d>=0 else 0
            if hot:
                f.dot(x,y,33+69*ease(1-hot),col,a*hot,5)
                f.dot(x,y,52,col,.58*a*hot,glow=28)
            f.dot(x,y,29,col,a if d>=0 else a*.54,0 if d>=0 else 4)
            f.dot(x,y,12,INK,a if d>=0 else 0)
    elif 35<t<39:
        a=gate(t,35,39,.38,.3)
        x,y,ok=points["D"]
        if ok:
            x1,y1=x-166,y-282
            f.haze(x1-155,y1-79,501,INK,.86*a)
            f.line(x-52,y-93,x1,y1,BUTTER,a,3.5)
            f.line(x1,y1,x1-249,y1,BUTTER,a,3.5)
            txt(f,"D 站",x1-23,y1-49,95,"bold",PAPER,a,"r")
    elif 44.45<=t<48:
        a=gate(t,44.45,47.994,.28,.26)
        veil(f,a,1500,y=263)
        tab(f,178,224,"同向重走",ROSE,a)
        figure(f,f"{FIRST['repeat_mm']/1e3:.3f}",170,440,177,"米",ROSE,a)
        for n in range(3):
            x,y,_=points[f'r{n}']
            xx,yy,_=points[f'r{n+1}']
            b=a*smooth((t-44.75-n*.205)/.27)
            f.dot((x+xx)*.5,(y+yy)*.5+182,44,INK,.68*b)
            txt(f,str(n+1),(x+xx)*.5,(y+yy)*.5+204,62,"digits",PAPER,b,"m")
    elif t>=64:
        a=gate(t,64,67.52,.32,.22)
        veil(f,a,1226)
        tab(f,178,241,"路口也只过一次",VIOLET,a)
        reveal(f,"换回原站序",174,439,129,t-64.5,a)
        b=gate(t,67.54,75.98,.51,.25)
        veil(f,b,1618)
        tab(f,178,231,"只改最后一段",VIOLET,b)
        txt(f,"原路",178,464,73,"medium",BUTTER,b)
        figure(f,"12.994",399,474,125,"公里",BUTTER,b)
        c=b*smooth((t-68.50)/.35)
        txt(f,"绕行",178,637,73,"medium",VIOLET,c)
        figure(f,"13.100",399,647,125,"公里",VIOLET,c)
        d=b*smooth((t-71.84)/.46)
        stroke(f,183,757,785,VIOLET,d)
        figure(f,f"+{SAVE['detour']:.3f}",169,977,170,"米",VIOLET,d)


def parking(f,t,art,j):
    q=read(art/"lastmetres/labels.json")
    p=q["frames"][j-1]
    if t<79.6:
        a=gate(t,76.07,79.54,.29,.29)
        veil(f,a,1410,y=279)
        tab(f,176,219,"D 站  ·  直线距离",SUN,a)
        for k,name in enumerate(("street","near")):
            start,end=(76.11,77.49) if k==0 else (77.45,79.5)
            value=ROAD["stops"]["D"][name+"_mm"]/1000
            b=gate(t,start,end,.24,.17)
            figure(f,f"{value:.1f}",169,438,163,"米",BUTTER if k==0 else MINT,b)
    elif t<85.71:
        a=gate(t,79.68,85.70,.37,.36)
        f.fade(0,40,0,830,.81*a,0)
        for i,key in enumerate("BDG"):
            x,_,_=p[key+".dial"]
            when=t-(80.23+i*.45)
            b=smooth(when/.34)*a
            active=key!="D" and t>(83 if key=='B' else 84.5)
            if key=='D':
                col,label=ROSE,"单一出入口"
            elif active:
                col,label=(MINT,"起点") if key=="B" else (SUN,"终点")
            else:
                col,label=ROSE,"单一出入口"
            place={"B":"Grafarholt","D":"Mosfellsbær","G":"Faxafen"}[key]
            txt(f,place,x,371,45,"latin",SOFT,b,"m",2)
            f.dot(x,205,67,col,b,4.5)
            txt(f,key,x,236,87,"digits",col,b,"m")
            txt(f,label,x,507,80,"bold",PAPER,b,"m",4)
    elif t<90.23:
        a=gate(t,86.34,90.16,.42,.27)
        veil(f,a,1355,y=245)
        tab(f,177,213,"D 站",ROSE,a)
        reveal(f,"第三家呢？",169,405,112,t-86.71,a)
    else:
        a=gate(t,90.25,92,.2,.23)
        f.fade(0,50,0,880,.78*a,0)
        txt(f,"三个尽头",1778,392,142,"title",ROSE,a,"r",space=6)
        f.dot(1920,339,13,BUTTER,a)
        txt(f,"两个端点",2062,392,142,"title",PAPER,a,space=6)


def footer(f,t):
    if t<12: return
    a=gate(t,12,103.92,.3,.43)
    f.fade(0,1800,0,H,0,.73*a)
    source="© OpenStreetMap contributors · ODbL 1.0"
    if 12<=t<28 or 48<=t<64 or 67.50<=t<76:
        source+="    /    © Náttúrufræðistofnun · CC BY 4.0"
    txt(f,source,102,2090,39,"cn",SOFT,.97*a,shadow=8)
    note=("球面最短路线   /   地形高度放大" if t<20 else
          "冰岛西南部街道样本   /   固定接入点" if t<28 else
          "环岛按道路几何绘制   /   灯塔和房屋为示意" if t<48 else
          "相对可重走的最短路线   /   同一份截取路网" if t<60 else
          "同一节点经过两次   /   路段没有重走" if t<64 else
          "比较分流至汇合的一段   /   里程分别取整" if t<76 else
          "计入服务道路   /   重新选取接入点" if t<79.6 else
          "三盘比例各异   /   起终点为示例" if t<86 else
          "本例无法全程开车且不重走路段" if t<92 else
          "Blender   /   合成旁白  Qwen3-TTS   /   片尾为原创布景")
    txt(f,note,3738,2091,41,"cn",SOFT,a,"r",shadow=8)


def shot(n):
    if n<0 or n>=LENGTH: raise IndexError(n)
    return FRAMES[n]


def frame(art,n,w=W,preview=False,captions=False):
    key,j=shot(n)
    path=art/key/f"frames/shot_{j:04d}.png"
    if preview and not path.is_file():
        stills=list((art/key).glob("preview_????.png"))
        path=min(stills,key=lambda p:abs(int(p.stem[-4:])-j))
    f=Frame(art,w)
    f.image(path)
    t=n/FPS
    if key=="frostcar":
        coast(f,t)
    elif key=="icefield":
        island(f,t,j,art)
    elif key=="looproad":
        studs(f,t,art,j)
    else:
        parking(f,t,art,j)
    footer(f,t)
    if captions:
        caption(f,t,cues=CUES)
    fade=smooth(t/.33)*smooth((SECONDS-t)/.78)
    if fade<1:
        f.rect(0,0,W,H,INK,1-fade)
    return f
