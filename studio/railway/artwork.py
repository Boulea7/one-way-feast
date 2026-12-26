"""Track the brass ruler and the nine switches across five railway miniature sets."""
from functools import lru_cache
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
from render import SHOTS
sys.path.insert(0,str(HERE.parent/"film"))
from graphics import Frame, W, H, PROJECT, PAPER, SUN, GOLD, SOFT, INK, RED
from graphics import smooth, ease, gate, width, emblem
from captions import caption

FPS,SECONDS=24,88
LENGTH=FPS*SECONDS
TITLE="两处换线 · One Way Feast"
CHAPTERS=[(0,"两处换线"),(8,"相隔九百三十公里"),(16,"八块磁片"),(24,"左边的开关"),
          (32,"右边的开关"),(40,"两个一起扳"),(48,"换九段线"),(54,"全球重排"),
          (64,"伊基托斯"),(70,"河上的清晨"),(80,"晨行")]
CUES=json.loads((HERE/"subtitles.json").read_text())
CUTS=[("nighttrain",1,192),("switchmap",1,192),("signalbox",1,768),
      ("switchmap",193,144),("mileage",1,240),("iquitos",1,384),("nighttrain",193,192)]
FRAMES=[(key,k) for key,first,count in CUTS for k in range(first,first+count)]
assert set(FRAMES)=={(k,n+1) for k,t in SHOTS.items() for n in range(t)}
assert len(FRAMES)==LENGTH==sum(SHOTS.values())
MINT=0xff7fe6ce

@lru_cache(None)
def read(path):
    return json.loads(path.read_text())


REGIONS=read(PROJECT/"web/src/interlocking.json")
STATES=REGIONS["states"]
BOARDS=["原来顺序","只扳左边","只扳右边","两边都扳"]
def copy(f,s,x,y,size,face="cn",color=PAPER,a=1,align="l",space=0):
    f.text(s,x,y,size,face,color,a,align,space,shadow=13)


def eyebrow(f,s,x,y,k,c=GOLD):
    f.line(x,y-17,x+90*k,y-17,c,k,4)
    copy(f,s,x+121,y,45,"mono",c,k,space=4)


def headline(f,s,x,y,size,t,opacity=1,col=PAPER,space=5):
    for j,c in enumerate(s):
        off=(t-j*.046)/.59
        a=smooth(off)*opacity
        copy(f,c,x+j*(size+space),y+64*(1-ease(off)),size,"title",col,a)


def figure(f,value,x,y,size,unit,col,a=1):
    copy(f,value,x,y,size,"digits",col,a,space=-3)
    left=width(value,size,"digits",-3)+x
    copy(f,unit,left+36,y-7,size*.355,"medium",PAPER,a)


def badge(f,x,y,a):
    emblem(f,x,y,2.14,a)
    copy(f,"单程食旅",x+165,y+64,63,"bold",PAPER,a,space=10)
    copy(f,"ONE WAY FEAST",x+168,y+116,31,"mono",GOLD,a,space=4)



def start(f,t):
    a=gate(t,.45,7.97,.68,.27)
    f.fade(0,0,1863,0,.78*a,0)
    badge(f,191,243,a)
    headline(f,"两处",175,879,275,t-.74,a)
    headline(f,"换线",175,1186,275,t-1.29,a,SUN)
    b=gate(t,1.87,7.93,.53,.22)
    f.line(199,1331,199+113*b,1331,GOLD,b,5)
    copy(f,"THE SWITCHES",354,1354,52,"mono",SUN,b,space=5)
    c=gate(t,3.18,7.91,.48,.25)
    copy(f,"肯德基  ·  24,159 站",197,1554,68,"medium",PAPER,c,space=3)


def leader(f,xy,t,local,latin,align,a,color=SUN):
    x,y=xy
    direction=1 if align=="l" else -1
    shift=direction*142
    f.pin(x,y,a,color,smooth(t/1.08),1.03)
    k=ease(t/.49)
    f.line(x,y-30,x+shift*k,y-30-154*k,color,a,4)
    f.line(x+shift*k,y-30-154*k,x+(shift+direction*119)*k,y-30-154*k,color,a,4)
    px=x+shift+direction*8
    yy=y-229+40*(1-k)
    f.haze(x+shift+direction*107,y-280,468,INK,.51*a)
    copy(f,local,px,yy-74,76,"bold",PAPER,a,align,2)
    copy(f,latin,px,yy,49,"latin",color,a,align,2)


def divide(f,x,y,w,a,col=GOLD):
    f.line(x,y,x+w*ease(a),y,col,.62*a,2)
    f.dot(x+w*ease(a),y,5,col,a)

def usa(f,t,j,art):
    p=read(art/"switchmap/labels.json")[j-1]
    a=gate(t,8.04,15.99)
    f.fade(0,0,1697,0,.56*a,0)
    eyebrow(f,"KFC   /   USA",188,486,a)
    headline(f,"两组店",181,793,167,t-8.11,a)
    headline(f,"最近相隔",181,998,167,t-8.41,a)
    k=smooth((j-72)/72)
    d=REGIONS["min_between_km"]*k
    b=gate(t,10.8,15.95,.31)
    figure(f,format(d,".2f"),171,1306+32*(1-b),192,"公里",SUN,b)
    c=gate(t,12.17,15.98,.43)
    divide(f,193,1411,811,c)
    copy(f,"测距线不计入行程",191,1534,64,"cn",SOFT,c)
    leader(f,p["1963"],t-9.14,"俄克拉何马州","Bartlesville","r",
           gate(t,9.14,15.97,.42),GOLD)
    leader(f,p["1377"],t-10.16,"威斯康星州","Tomah","l",
           gate(t,10.16,15.97,.39),MINT)

def board(f,t,j):
    # One mask each eight seconds. Read the route fragments in the exact tracer order.
    m,local=divmod(j-1,192)
    state=STATES[m]
    first=16+8*m
    now=local/FPS
    color=(SUN,RED,RED,MINT)[m]
    a=gate(now,.01,8,.33,.23)
    b=gate(now,.45,7.98,.47,.2)
    f.fade(0,0,1206,0,.69,0)
    eyebrow(f,f"0{m+1}   /   04",187,451,a,color)
    headline(f,BOARDS[m],180,717,140,t-first-.05,a)
    if not m:
        figure(f,"796",177,1058,221,"站",SUN,b)
        c=gate(now,1.1,7.99)
        copy(f,"分成八段",186,1229,83,"medium",PAPER,c,space=5)
        divide(f,191,1353,629,c)
        copy(f,"小写字母",189,1505,65,"medium",SOFT,c)
        copy(f,"表示这段倒着走",189,1600,64,"cn",SOFT,c)
        return

    # Synchronized to the two actual handles, no success light while the tiles are in air.
    for i,(value,tint) in enumerate([(1,SUN),(2,MINT)]):
        x=192+i*349
        active=bool(value & m)
        level=1 if active else .16
        f.line(x+5,893,x+69,893,tint,.61*b,8)
        f.dot(x+5+64*active,893,24,tint,level*b)
        f.dot(x+5+64*active,893,24,tint,b,4)
        copy(f,["左","右"][i]+["关","开"][active],x+124,915,62,"medium",
             tint if active else SOFT,b,space=6)
    c=gate(now,3.91,7.99,.28,.19)
    divide(f,191,1062,654,b,color)

    if state["valid"]:
        n=state["open_stops"]
        figure(f,f"{n:,}",179,1334,181,"站",MINT,c)
        copy(f,"全线接通",186,1535,100,"bold",MINT,c,space=5)
    else:
        n,=state["detached_cycles"]
        figure(f,f"{n:,}",177,1326+29*(1-c),235,"站",RED,c)
        copy(f,"脱离主线",186,1508,102,"bold",RED,c,space=5)
        copy(f,f'主线剩 {state["open_stops"]:,} 站',189,1658,65,"cn",SOFT,c)


def dials(f,t,j,art):
    p=read(art/"switchmap/labels.json")[j-1]
    f.fade(0,0,1846,0,.689,0)
    a=gate(t,48.02,54,.4,.29)
    b=gate(t,49.83,53.96,.35,.21)
    eyebrow(f,"USA   /   KFC",185,459,a)
    headline(f,"换掉九段",178,784,174,t-48.07,a)
    divide(f,191,925,760,a)
    for k,(key,count) in enumerate([("OK",4),("WI_MI",5)]):
        x=p[key][0]
        y=291
        color=SUN if k==0 else MINT
        label="南部" if k==0 else "五大湖区"
        f.haze(x,0,714,INK,.52*a)
        copy(f,f"{label}  ·  {count} 段",x,y,74,"bold",color,a,"m",5)
        for i in range(count):
            x0=x+(i-(count-1)/2)*88
            f.line(x0-28,y+68,x0+28,y+68,color,a,10)
            f.dot(x0-28,y+68,10,color,a)
            f.dot(x0+28,y+68,10,color,a)
    saved=STATES[0]["edge_sum_km"]-STATES[3]["edge_sum_km"]

    copy(f,"合计少走",189,1168,88,"medium",PAPER,b,space=3)
    c=gate(t,50.61,53.99,.39)
    figure(f,f"{saved:.2f}",179,1460+31*(1-c),239,"公里",SUN,c)


def globe(f,t):
    # Keep the route total and the globe visible all the way into the match cut.
    a=gate(t,54.48,62.93,.39,.54)
    f.fade(0,0,0,344,.855*a,0)
    copy(f,"65,878 站",192,121,66,"medium",SUN,a,space=3)
    copy(f,"同一批点，重新排顺序",588,121,62,"medium",PAPER,a,space=2)


def peru(f,t,j,art):
    p=read(art/"iquitos/labels.json")[j-1]
    k=gate(t,64.04,69.99,.37)
    f.fade(0,0,1661,0,.591*k,0)
    eyebrow(f,"AMAZONAS   /   PERU",184,476,k,MINT)
    headline(f,"伊基托斯",178,791,173,t-64.16,k)
    b=gate(t,65.56,69.99)
    copy(f,"新补的肯德基",191,981,72,"medium",PAPER,b,space=4)
    divide(f,193,1110,774,b,MINT)
    c=gate(t,66.49,69.98,.34)
    copy(f,"最近的旧点",189,1286,75,"medium",SOFT,c)
    figure(f,"533.14",180,1552,190,"公里",MINT,c)
    leader(f,p["Pucallpa"],t-64.92,"普卡尔帕","Pucallpa","r",
           gate(t,64.92,69.99,.44),GOLD)
    leader(f,p["Iquitos"],t-65.61,"伊基托斯","Iquitos","l",
           gate(t,65.61,69.99,.4),MINT)

def morning(f,t):
    if t<75:
        a=gate(t,70,74.97,.5,.22)
        f.fade(0,0,1562,0,.466*a,0)
        eyebrow(f,"PERU",184,455,a)
        copy(f,"亚马孙河",182,722,151,"title",PAPER,a,space=4)
        copy(f,"Río Amazonas",187,834,63,"latin",SUN,a,space=3)
    elif t>=83:
        a=gate(t,83.16,88,.55,.42)
        f.fade(0,0,1512,0,.63*a,0)
        badge(f,193,274,a)
        headline(f,"地图之外",186,811,192,t-83.36,a)
        headline(f,"如何抵达",186,1050,192,t-83.95,a,SUN)
        b=gate(t,84.44,88,.51,.39)
        divide(f,195,1227,795,b)
        copy(f,"Boulea7  /  One Way Feast",192,1382,56,"latin",PAPER,b)
        copy(f,"原创配乐  ·  灯阵",193,1516,60,"cn",SOFT,b,space=2)


def foot(f,t):
    if t<8: return
    a=gate(t,8,87.99,.31,.4)
    f.fade(0,1803,0,H,0,.694*a)
    f.text("© OpenStreetMap contributors · ODbL 1.0",103,2091,39,"cn",SOFT,.94*a,shadow=8)
    note=("Natural Earth   /   球面距离" if t<16 else
          "磁片大小与站数无关   /   上方为独立环线" if t<48 else
          "只画改动的连接   /   两图比例不同" if t<54 else
          "全球多处重排   /   总长和节省里程分别取整" if t<64 else
          "Natural Earth   /   两点测距，不代表路线顺序" if t<70 else
          "河港与交通为微缩模型示意" if t<80 else
          "三维制作  Blender    /    合成旁白  Qwen3-TTS")
    f.text(note,3738,2091,42,"cn",SOFT,a,"r",shadow=8)

def shot(n):
    if n<0 or n>=LENGTH: raise IndexError(n)
    return FRAMES[n]


def frame(art,n,w=W,preview=False,captions=False):
    key,j=shot(n)
    path=art/key/f"frames/shot_{j:04d}.png"
    if preview and not path.is_file():
        prefix={"iquitos":"proof","signalbox":"final","nighttrain":"uhd",
                "switchmap":"proof","mileage":"key"}[key]
        stills=(art/key).glob(f"{prefix}_????.png")
        path=min(stills,key=lambda p:abs(int(p.stem[-4:])-j))
    f=Frame(art,w)
    f.image(path)
    t=n/FPS
    if t<8:
        start(f,t)
    elif t<16:
        usa(f,t,j,art)
    elif t<48:
        board(f,t,j)
    elif t<54:
        dials(f,t,j,art)
    elif t<64:
        globe(f,t)
    elif t<70:
        peru(f,t,j,art)
    else:
        morning(f,t)
    foot(f,t)
    if captions:
        caption(f,t,cues=CUES)
    fade=smooth(t/.265)*smooth((SECONDS-t)/.677)
    if fade<1:
        f.rect(0,0,W,H,INK,1-fade)
    return f
