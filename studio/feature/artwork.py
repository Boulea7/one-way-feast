"""Picture lock and type for Postmarked Moon. 3840 by 2160, 24 fps. Origin at upper left."""
from functools import lru_cache
from math import atan2, degrees, hypot
from pathlib import Path
import csv
import json
import re
import sys

from render import CUTS, FPS, FRAMES, LENGTH, PROJECT, SECONDS
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"film"))
from graphics import Frame, W, H, PAPER, SOFT, INK, SUN, RED, GOLD
from graphics import clamp, smooth, gate, width, emblem
from captions import caption

TITLE = "单程食旅 · 从零米到月亮"
CUES = json.loads((HERE/"subtitles.json").read_text(encoding="utf8"))
CHAPTERS = [
    (0, "没动的里程表"), (10, "两张餐券，一个坐标"), (22, "夏威夷的公路"),
    (34, "三座桥，两个端点"), (44, "折一架纸飞机"), (56, "只吃肯德基"),
    (70, "只吃麦当劳"), (84, "两家穿插着吃"), (100, "巴西，补一家店"), (108, "去同一座商场"),
    (116, "省下的路有多长"), (132, "还差一点到月亮"), (142, "还能再短吗"),
    (150, "三条路线的误差"), (158, "每天三家"), (174, "从零米到月亮"),
]
DURATION = {c.name:c.count/FPS for c in CUTS}
START = {c.name:c.start for c in CUTS}
assert len(CUES) == 43 and len(FRAMES) == LENGTH
assert all(a[1] <= b[0] for a,b in zip(CUES,CUES[1:]))
assert all(0 <= a < b <= SECONDS and zh and en for a,b,zh,en in CUES)
assert all(0 <= a[0] < b[0] for a,b in zip(CHAPTERS,CHAPTERS[1:]))

WARM = 0xffffc332
POPPY = 0xffff6e60
RICE = 0xfffffbf1
BLUE = 0xffabdceb
PEARL = 0xffe7e3d7
BLACK = 0xff140f10
OSM = "© OpenStreetMap contributors · ODbL 1.0"
MEAN_MOON_KM = 384400  # NASA / Moon Facts, mean centre-to-centre distance.
BRANDS = {"kfc":"肯德基", "mcd":"麦当劳", "both":"两家一起"}
D = PROJECT/"data"

@lru_cache(32)
def read(path):
    return json.loads(path.read_text(encoding="utf8"))

REPORT = read(D/"revised/summary.json")
ROUTES = REPORT["routes"]
ICELAND = read(D/"iceland.json")
SAVED = REPORT["saving_km"]
FRACTION = SAVED / MEAN_MOON_KM
K, M, B = (ROUTES[k]["distance_km"] for k in BRANDS)
assert abs(K+M-B-SAVED)<.000002 and 0 < FRACTION < 1
assert [ROUTES[k]["stops"] for k in BRANDS] == [24548,41867,66415]


@lru_cache(1)
def brazil():
    extra = read(D/"updates/iguatemi.json")
    with (D/"updates/detours.csv").open(encoding="utf-8-sig",newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["added_ids"] == extra["added_id"]]
    values = {r["mode"]:float(r["extra_km"]) for r in rows}
    assert round(values["both"]*1000,3) == extra["recorded"]["added_m"]
    assert round(values["kfc"],3) == 161.681
    return values["kfc"],values["both"]*1000


def text(f, s, x, y, size, face="medium", c=RICE, a=1, align="l", track=0, blur=11):
    f.text(s,x,y,size,face,c,a,align,track,shadow=blur)


def reveal(f, s, x, y, size, t, a=1, c=RICE, delay=.05, track=3, face="title"):
    # Individual optically spaced characters rise out of the shadow.
    for i,ch in enumerate(s):
        b=smooth((t-i*delay)/.40)
        text(f,ch,x,y+28*(1-b)**2,size,face,c,a*b,track=0,blur=23)
        x+=width(ch,size,face)+track


def value(f, number, unit, x, y, size, a, c=RICE):
    text(f,number,x,y,size,"digits",c,a,blur=18)
    if unit:
        left=x+width(number,size,"digits")+size*.16
        text(f,unit,left,y-size*.04,size*.385,"medium",c,a,blur=12)


def kicker(f, label, x, y, a, c=WARM):
    if a<=.001: return
    f.line(x,y-17,x+76*a,y-17,c,a,7)
    text(f,label,x+108,y,48,"mono",c,a,track=4)


def place(f, city, label, t, start, end, color=WARM):
    k=gate(t,start,end,.44,.36)
    if k<=.001:return
    f.fade(0,0,0,740,.67*k,0,BLACK)
    kicker(f,label,172,177,k,color)
    reveal(f,city,163,365,128,t-start,k)


def stamp(f,t,j):
    # The die, stamp and counter carry the first six seconds without explanatory type.
    a=gate(t,6.03,9.55,.4,.3)
    if a>0:
        f.fade(0,0,0,480,.57*a,0,BLACK)
        kicker(f,"ONE WAY FEAST",160,159,a)
        text(f,"单程食旅",161,292,90,"bold",RICE,a,track=8)


def poptown(f,t,j):
    place(f,"波兰，弗罗茨瓦夫","WROCLAW   /   POLAND",t,.15,4.31)
    a=gate(t,4.78,9.28,.43,.32)
    if a>0:
        f.fade(0,0,0,694,.69*a,0,BLACK)
        kicker(f,"WROCLAVIA   /   LEVEL 2",172,160,a)
        text(f,"51.0967152° N    17.0341503° E",166,302,81,"mono",RICE,a)
        text(f,"同一地图点，柜台间距未知",169,431,66,"medium",RICE,gate(t,5.04,9.32,.42,.28),track=2)
        text(f,"第 30,477 站  ·  第 30,478 站",3660,168,57,"medium",RICE,a,"r")


def shore(f,t,j):
    place(f,"夏威夷","HAWAII   /   USA",t,.15,3.72)
    a=gate(t,7.19,11.66,.57,.43)
    if a>0:
        f.fade(0,0,0,700,.52*a,0,BLACK)
        kicker(f,"01   /   BY ROAD",166,188,a)
        reveal(f,"海上没有公路",156,386,137,t-7.2,a)


def bridges(f,t,j):
    # The labels follow the three car parks projected by the Blender camera.
    f.fade(0,0,0,504,.7,0)
    kicker(f,"CANADA   /   ROAD NETWORK",176,157,gate(t,0,10))
    for lo,hi,title in [(0,4.06,"三个尽头"),(4.06,6.86,"两个端点"),(6.86,10,"第三处得折返")]:
        if lo<=t<hi:
            reveal(f,title,167,358,148,t-lo,gate(t,lo,hi,.3,.18),RICE if lo<6 else WARM)
    points=read(f.art/"bridges/labels.json")["xy"][j-1]
    for k,((x,y),s,start) in enumerate(zip(points,("起点","折返","终点"),(3.64,6.41,4.42))):
        a=gate(t,start,9.995,.34,.24)
        if a<=.001:continue
        c=POPPY if k==1 else SUN
        dx,dy=[(208,-491),(-522,-85),(-202,-491)][k]
        f.line(x+dx*.16,y+dy*.36,x+dx,y+dy+52,c,.91*a,4)
        f.dot(x+dx,y+dy+52,9,c,a)
        text(f,s,x+dx,y+dy,79,"bold",c,a,"m",7,18)


def origami(f,t,j):
    a=gate(t,4,11.52,.47,.3)
    if a<=.001:return
    f.fade(0,0,0,725,.72*a,0,BLACK)
    kicker(f,"02   /   GREAT CIRCLES",176,156,a)
    reveal(f,"沿球面飞",166,366,150,t-4.14,a)
    b=gate(t,8.25,11.53,.43,.26)
    text(f,"每店一次    /    不回起点",3656,168,65,"medium",RICE,b,"r")


def passage(f,t,j):
    # The sweep has the exact arc-length time base used to pose the aeroplane.
    step=read(f.art/"passage/journey.json")["frames"][j-1]
    assert step["frame"]==j
    route=step["route"]
    local=(step["local"]-1)/FPS
    index=("kfc","mcd","both").index(route)
    last=(14,14,16)[index]
    a=gate(local,-.03,last,.39,.23)
    color=(POPPY,WARM,RICE)[index]
    bg=.755*a
    f.fade(0,0,1630,0,bg,0,BLACK)
    f.fade(0,0,0,712,.34*a,0,BLACK)
    kicker(f,("01   /   KFC","02   /   McDONALD'S","03   /   BOTH")[index],172,201,a,color)
    reveal(f,("只吃肯德基","只吃麦当劳","两家一起吃")[index],157,449,158,local-.06,a)
    # A single indicator shows actual progress, without a percentage obscuring the pin.
    x,y,span=174,635,900
    b=gate(local,.26,last,.39,.23)
    f.line(x,y,x+span,y,PEARL,.40*b,4)
    xx=x+span*step["distance_km"]/ROUTES[route]["distance_km"]
    f.line(x,y,xx,y,color,b,6)
    f.dot(xx,y,12,color,b)
    text(f,"已到第",x,773,60,"medium",PEARL,b)
    text(f,f'{step["seq"]:,}',x+208,775,85,"digits",RICE,b)
    text(f,f' / {step["total"]:,} 站',x+span,775,60,"medium",PEARL,b,"r")
    text(f,"累计飞行" if step["seq"]<step["total"] else "全程",x+span,970,54,"medium",PEARL,b,"r")
    value(f,f'{step["distance_km"]:,.0f}',"公里",x-6,981,123,b)
    # Use the chapter's static total for the wide answer, not an early odometer reading.
    facts = {
        "kfc":[(.5,5.34,"夏威夷 → 加州",None),
               (5.37,9.55,"公开坐标",f'{step["total"]:,} 家'),
               (9.6,14.,"终点在新西兰",None)],
        "mcd":[(.6,5.3,"夏威夷 → 大溪地",None),
               (7.03,11.84,"巴西 → 南非",f'{ROUTES["mcd"]["top_legs"][0]["km"]:,.0f} 公里'),
               (11.87,14.,"终点在毛里求斯",None)],
        "both":[(.42,4.25,"夏威夷 → 大溪地",None),
                (4.28,7.97,"全程换招牌",f'{ROUTES["both"]["brand_changes"]:,} 次'),
                (8.02,12.2,"已定位，名录仍有缺口",f'{step["total"]:,} 家'),
                (12.24,16.,"终点在毛里求斯",None)],
    }
    for begin,end,label,answer in facts[route]:
        alpha=gate(local,begin,end,.31,.2)
        if alpha<.001:continue
        f.line(x,1144,x+87*alpha,1144,color,alpha,6)
        text(f,label,x-3,1298+18*(1-alpha),82,"medium",RICE,alpha,track=2)
        if answer:
            text(f,answer,x-4,1485,111,"bold",color,alpha)
    text(f,"球面短弧  ·  飞行示意",3660,169,50,"medium",PEARL,a,"r",3)


def brazilmap(f,t,j):
    a=gate(t,-.05,8.5,.4,.28)
    f.fade(0,0,1600,0,.66*a,0,BLACK)
    kicker(f,"BRASIL   /   KFC",189,337,a,POPPY)
    reveal(f,"补一家店",179,606,172,t-.05,a)
    text(f,"固定原站序",188,792,82,"medium",PEARL,gate(t,.4,8.5),track=4)
    text(f,"早期路线实验",188,913,62,"medium",PEARL,gate(t,.55,8.5),track=3)
    c=gate(t,4.31,8.5,.38,.16)
    value(f,"+"+format(brazil()[0],".0f"),"公里",169,1355+34*(1-c),258,c,POPPY)
    points=read(f.art/"brazilmap/labels.json")[j-1]
    for k,s,beg in [("start","Uberlândia",.5),("end","Ribeirão Preto",.85),
                    ("extra","São José do Rio Preto",3.74)]:
        x,y=points[k]
        extra=k=="extra"
        z=gate(t,beg,8.,.33,.2)
        w=width(s,65,"digits")
        if extra:
            x+=193+w/2
            y+=25
        else:
            y-=151
        f.haze(x,y-25,w*.74,INK,.44*z)
        text(f,s,x,y,65,"digits",WARM if extra else PAPER,z,"m",.4)


def mall(f,t,j):
    c=1-smooth((t-.48)/.43)
    if c>.001:
        f.fade(0,0,1600,0,.66*c,0,BLACK)
        kicker(f,"BRASIL   /   KFC",189,337,c,POPPY)
        value(f,"+"+format(brazil()[0],".0f"),"公里",169,1355,258,c,POPPY)
    b=gate(t,1.03,7.98,.44,.26)
    f.fade(0,0,1380,0,.77*b,0,BLACK)
    kicker(f,"IGUATEMI   /   BOTH",189,337,b)
    reveal(f,"两家一起吃",175,606,158,t-1.05,b)
    text(f,"这座商场已有麦当劳",188,788,74,"medium",PEARL,b,track=2)
    c=gate(t,5.11,7.97,.42,.22)
    value(f,"+"+format(brazil()[1],".0f"),"米",164,1323+44*(1-c),346,c,WARM)
    text(f,"按地图坐标的净增程",190,1495,61,"medium",RICE,c,track=3)


def orrery(f,t,j):
    # Keep the panel steady during the equation change. Retire the first set
    # of values before the joint trip takes over the same line.
    panel=gate(t,.59,13.58,.36,.41)
    if panel>.001:
        f.fade(0,0,1830,0,.70*panel,0,BLACK)
    a=gate(t,.59,6.65,.36,.28)
    if a>.001:
        kicker(f,"01   +   02",184,418,a)
        for i,(brand,d,c) in enumerate((("肯德基",K,POPPY),("麦当劳",M,WARM))):
            b=gate(t,.76+1.16*i,6.65,.39,.28)
            y=666+235*i
            text(f,brand,177,y,84,"medium",c,b)
            text(f,f"{d:,.1f}",1230,y,132,"digits",RICE,b,"r")
        b=gate(t,3.28,6.65,.44,.28)
        f.line(181,1044,181+1030*b,1044,WARM,.71*b,4)
        value(f,f"{K+M:,.1f}","公里",166,1302,164,b)
    a=gate(t,6.66,13.58,.32,.41)
    if a>.001:
        kicker(f,"01   +   02   −   03",184,415,a)
        reveal(f,"两家一起吃",175,674,151,t-6.67,a)
        value(f,f"{B:,.1f}","公里",174,925,161,a)
        b=gate(t,9.16,13.59,.48,.43)
        text(f,"少走",185,1161,78,"medium",RICE,b,track=4)
        value(f,f"{SAVED:,.1f}","公里",166,1446+49*(1-b),198,b,WARM)
    # The drum reads in units of centre-to-centre mean distance, even during the reveal.
    a=gate(t,16.08,21.97,.48,.34)
    if a>.001:
        f.fade(0,0,0,880,.62*a,0,BLACK)
        text(f,"地月平均距离",1920,210,81,"medium",RICE,a,"m",11)
        text(f,f"{MEAN_MOON_KM:,} km",1920,364,119,"digits",PEARL,a,"m")
        b=gate(t,19.83,21.97,.49,.3)
        text(f,f"{FRACTION:.2%}",1920,689,245,"digits",WARM,b,"m",blur=23)
    b=gate(t,21.99,25.98,.45,.42)
    if b>.001:
        f.fade(0,0,1840,0,.67*b,0,BLACK)
        kicker(f,"EARTH   /   MOON",180,628,b)
        reveal(f,"还差",170,890,161,t-22.04,b)
        value(f,f"{MEAN_MOON_KM-SAVED:,.0f}","公里",160,1202,223,b,WARM)


def icefield(f,t,j):
    a=gate(t,.05,7.98,.42,.27)
    f.fade(0,0,1700,0,.69*a,0,BLACK)
    kicker(f,"ICELAND   /   KFC",190,487,a,POPPY)
    reveal(f,"冰岛八站",179,757,171,t-.17,a)
    b=gate(t,2.54,7.98,.48,.23)
    text(f,"8 × 7 × 6 × 5 × 4 × 3 × 2 × 1",190,988,67,"digits",PEARL,b)
    c=gate(t,4.76,7.98,.43,.24)
    value(f,f'{ICELAND["permutations"]:,}',"种顺序",165,1342+41*(1-c),246,c,WARM)
    d=gate(t,6.07,7.98,.39,.22)
    text(f,f'球面最短   {ICELAND["distance_km"]:.2f} 公里',187,1536,67,"medium",RICE,d)


def gauges(f,t,j):
    a=gate(t,-.07,7.99,.42,.26)
    f.fade(0,0,0,590,.72*a,0,BLACK)
    kicker(f,"03   /   LOWER BOUNDS",170,157,a)
    text(f,"比距离下限最多长多少？",166,329,96,"title",RICE,a,track=3)
    text(f,"球面模型  ·  尚未证明全局最短",3660,159,56,"medium",RICE,a,"r",3)
    if j<97:return
    gauges=read(f.art/"gauges/labels.json")
    for key,plate in gauges["frames"][j-1]["plates"].items():
        b=smooth((j-plate["read_from"]+1)/5)
        if not b:continue
        x,y=plate["xy"]
        gap=ROUTES[key]["gap_ceiling_pct"]
        assert abs(float(gap)-gauges["gaps"][key])<.000001
        tl,tr,br,bl=plate["quad"]
        uu,vv=tr[0]-tl[0],tr[1]-tl[1]
        cap=hypot(uu,vv)
        high=hypot(bl[0]-tl[0],bl[1]-tl[1])
        s=f"{float(gap):.2f}%"
        size=min(93.,high*.78)
        size*=min(1,min(380,cap*.91)/width(s,size,"digits"))
        f.c.save()
        f.c.translate(x,y)
        f.c.rotate(degrees(atan2(vv,uu)))
        text(f,s,0,size*.338,size,"digits",RICE,b,"m",blur=0)
        f.c.restore()


def sundial(f,t,j):
    # Keep the sun and three dishes entirely visible through the last calendar flip.
    a=gate(t,8.15,14.93,.62,.49)
    if a>.001:
        f.fade(0,0,1660,0,.66*a,0,BLACK)
        kicker(f,"EVERY DAY",175,466,a)
        reveal(f,"每天三家",158,730,157,t-8.16,a)
        text(f,f'{ROUTES["both"]["stops"]:,} 家店',173,943,91,"medium",RICE,a,track=3)
        c=gate(t,10.64,14.95,.54,.56)
        days=(ROUTES["both"]["stops"]+2)//3
        value(f,f"{days/365.2425:.1f}","年",151,1325+61*(1-c),290,c,WARM)
        text(f,"不计赶路时间",178,1498,65,"medium",RICE,c,track=4)
    a=smooth((t-15.75)/.85)
    if a<=.001:return
    f.fade(0,0,2030,0,.63*a,0,BLACK)
    emblem(f,262,333,.9,a)
    text(f,"单程食旅",422,326,84,"bold",RICE,a,track=13)
    text(f,"ONE WAY FEAST",426,394,39,"mono",WARM,a,track=5)
    reveal(f,"从零米",151,743,241,t-16.41,a,track=7,delay=.11)
    reveal(f,"到月亮",151,1055,241,t-16.96,a,WARM,track=7,delay=.11)
    b=smooth((t-18.35)/.67)
    text(f,"boulea7.github.io/one-way-feast",164,1229,53,"mono",RICE,b,track=1)
    text(f,"数据来源与许可见项目页",167,1332,49,"medium",PEARL,b,track=2)
    text(f,"音乐  ·  月亮邮差",166,1480,48,"medium",PEARL,b,track=2)
    text(f,"合成旁白  ·  Qwen3-TTS",166,1565,48,"medium",PEARL,b,track=2)


def credit(f,key,t):
    s=OSM
    if key=="icefield":
        s+="   /   © Náttúrufræðistofnun · CC BY 4.0"
    if key in ("poptown","bridges","passage","brazilmap","mall","icefield","sundial"):
        f.fade(0,H,0,H-220,.42,0,BLACK)
        text(f,s,3658,2073,38,"mono",PEARL,.94,"r",blur=10)
    if key=="bridges":
        text(f,"全年公路示意  ·  同一通道往返算重复",3660,167,51,"medium",PEARL,.93,"r",3)
    if key=="orrery" and t>14:
        text(f,"NASA  ·  地月平均距离，球体示意",3660,2073,42,"medium",PEARL,gate(t,14,26),"r")


SCENES={c.name:globals()[c.name] for c in CUTS}


def nearest(folder,frame):
    # A storyboard can deliberately use the nearest lighting test, masters never may.
    samples=[]
    for path in folder.glob("*.png"):
        match=re.fullmatch(r"(preview|rush|[a-z]|ref|proof|test)_(\d{3,4})",path.stem)
        if match:
            samples.append((abs(int(match[2])-frame),-path.stat().st_mtime_ns,path))
    if not samples:raise FileNotFoundError(f"No previews yet in {folder}")
    return min(samples)[2]


def frame(art,n,w=W,preview=False,captions=False):
    if not 0<=n<LENGTH:raise IndexError(n)
    key,j=FRAMES[n]
    f=Frame(art,w)
    folder=art/key
    path=folder/f"frames/shot_{j:04d}.png"
    if preview and not path.exists():
        path=nearest(folder,j)
    f.image(path)
    t=n/FPS-START[key]
    SCENES[key](f,t,j)
    credit(f,key,t)
    if captions:caption(f,n/FPS,cues=CUES)
    if n>=LENGTH-13:
        tail=smooth((n-LENGTH+14)/13)
        f.fade(0,0,W,0,tail,tail,BLACK)
    return f
