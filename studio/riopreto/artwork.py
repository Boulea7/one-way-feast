"""Typography and coordinate-locked notes for the six chapters of the Brazil film."""
from functools import lru_cache
from pathlib import Path
import csv
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
from render import SHOTS
sys.path.insert(0,str(HERE.parent/"film"))
from graphics import Frame, W, H, PROJECT, PAPER, SUN, GOLD, SOFT, INK, RED
from graphics import smooth, ease, gate, width, emblem
from captions import caption

UPDATES=PROJECT/"data/updates"
IG=json.loads((UPDATES/"iguatemi.json").read_text())
FPS,SECONDS=24,44
LENGTH=FPS*SECONDS
TITLE="一座商场，两个答案 · One Way Feast"
CHAPTERS=[(0,"一张小票"),(6,"巴西补站"),(11,"肯德基的绕行"),(18,"一座商场"),
          (30,"两条路线"),(38,"位置偏差")]
CUES=json.loads((HERE/"subtitles.json").read_text())
assert sum(SHOTS.values())==LENGTH
MINT=0xff9ce3db


def csv_rows(path):
    with path.open(encoding="utf8") as file:
        return list(csv.DictReader(file))


@lru_cache(None)
def read(path):
    return json.loads(path.read_text())


@lru_cache(None)
def totals():
    costs=csv_rows(UPDATES/"detours.csv")
    by_mode={}
    local={}
    for mode in ("kfc","both"):
        legs=[l for l in costs if l["mode"]==mode and l["country"]=="BR"]
        by_mode[mode]=sum(float(l["extra_km"]) for l in legs)
        local[mode],=[l for l in legs if l["added_ids"]==IG["added_id"]]
        if mode=="both":
            assert len(legs)==23 and sum(l["previous_id"][0]==l["next_id"][0]=="m" for l in legs)==22
    assert abs(by_mode["both"]-float(IG["recorded"]["group_upper_km"]))<.00002
    return by_mode,local


@lru_cache(None)
def readings(art):
    """Reinsert the moving point at the cheapest gap on every frame, including at both ends."""
    shots=read(art/"compass/labels.json")
    stores=csv_rows(PROJECT/"data/stores.csv")
    stores.extend(row for row in csv_rows(UPDATES/"extra.csv") if row["country"]=="BR")
    coord={r["id"]:[float(r["lat"]),float(r["lon"])] for r in stores}
    order=[r["id"] for r in csv_rows(UPDATES/"both.csv")
           if r["id"] in coord and r["id"]!=IG["added_id"]]
    assert len(order)==IG["global_count"]+22
    a=np.deg2rad(np.array([coord[i] for i in order]))
    def dist(a,b):
        h=np.sin((a[:,0]-b[:,0])*.5)**2+np.cos(a[:,0])*np.cos(b[:,0])*np.sin((a[:,1]-b[:,1])*.5)**2
        return 12742.0176*np.arcsin(np.sqrt(np.clip(h,0,1)))
    legs=dist(a[1:],a[:-1])
    def extra(k):
        point=np.deg2rad(np.array(IG["recorded_lat_lon"],float)*(1-k)
                         +np.array(IG["simulated_lat_lon"],float)*k)
        d=dist(a,point[None,:])
        cost=np.r_[d[0],d[:-1]+d[1:]-legs,d[-1]]
        j=cost.argmin()
        assert order[j-1]==IG["mcd_id"] or order[j]==IG["mcd_id"]
        return cost[j]
    base=float(IG["recorded"]["group_upper_km"])-extra(0.)
    result={x["west_m"]:base+extra(x["west_m"]/60.) for x in shots}
    assert abs(result[60]-float(IG["simulated"]["group_upper_km"]))<1e-7
    return result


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


def pair(f,route,value,x,y,color,a):
    f.dot(x+16,y-24,16,color,a)
    copy(f,route,x+61,y,73,"medium",PAPER,a,space=2)
    figure(f,value,x,y+224,205,"公里",color,a)


def badge(f,x,y,a):
    emblem(f,x,y,2.14,a)
    copy(f,"单程食旅",x+165,y+64,63,"bold",PAPER,a,space=10)
    copy(f,"ONE WAY FEAST",x+168,y+116,31,"mono",GOLD,a,space=4)


def start(f,t):
    f.fade(0,0,1900,0,.46,0)
    a=gate(t,.16,5.97,.6,.28)
    badge(f,191,236,a)
    headline(f,"一座商场",187,720,212,t-.37,a)
    headline(f,"两个答案",187,992,212,t-.75,a,SUN)
    b=gate(t,1.48,5.88,.46,.21)
    f.line(201,1127,201+90*b,1127,GOLD,b,5)
    copy(f,"巴西篇",336,1151,68,"medium",PAPER,b,space=9)
    copy(f,"BRASIL",613,1151,59,"latin",SUN,b,space=7)


def country(f,t):
    a=gate(t,6.01,10.98,.34,.19)
    f.fade(0,0,1860,0,.37,0)
    eyebrow(f,"BRASIL",192,479,a)
    headline(f,"补上",183,805,193,t-6,a)
    figure(f,"23",174,1161,370,"家肯德基",SUN,gate(t,6.41,10.98,.43,.19))
    b=gate(t,7.90,10.98,.43,.19)
    f.line(192,1306,192+790*b,1306,SUN,.43*b,2)
    copy(f,"保留原站序",193,1454,82,"medium",PAPER,b,space=4)
    copy(f,"按球面短弧计算",193,1586,69,"cn",SOFT,b,space=3)


def regional(f,t,j):
    _,one=totals()
    leg=one["kfc"]
    a=gate(t,11.02,17.98,.22,.19)
    f.fade(0,0,1730,0,.66,.0)
    eyebrow(f,"KFC",193,498,a,RED)
    headline(f,"只吃肯德基",184,805,162,t-11,a)
    b=gate(t,11.52,17.98,.29,.18)
    copy(f,"原路段",192,1024,69,"medium",SOFT,b)
    copy(f,format(float(leg["before_km"]),".2f")+" km",1110,1024,79,"latin",PAPER,b,"r")
    c=gate(t,13.55,17.98,.37,.18)
    copy(f,"经新店",192,1162,69,"medium",SOFT,c)
    copy(f,format(float(leg["after_km"]),".2f")+" km",1110,1162,79,"latin",PAPER,c,"r")
    d=gate(t,15.32,17.98,.35,.19)
    f.line(196,1278,196+907*d,1278,RED,.55*d,3)
    figure(f,format(float(leg["extra_km"]),"+.2f"),182,1540+40*(1-d),206,"公里",RED,d)
    points=read(f.art/"brazilmap/labels.json")[j-1]
    for k,name,at in [("start","Uberlândia",11.13),("end","Ribeirão Preto",11.43),
                      ("extra","São José do Rio Preto",14.22)]:
        x,y=points[k]
        extra=k=="extra"
        alpha=gate(t,at,17.99,.27,.21)
        w=width(name,65,"digits")
        if extra:
            # Leave the lower sixth of the frame free for two-line player captions.
            x+=193+w/2
            y+=25
        else:
            y-=151
        f.haze(x,y-25,w*.74,INK,.43*alpha)
        copy(f,name,x,y,65,"digits",SUN if extra else PAPER,alpha,"m",.4)


def mall(f,t):
    _,one=totals()
    a=gate(t,18,21.5,.37,.51)
    f.fade(0,0,1450,0,.62*a,0)
    eyebrow(f,"RIO PRETO",176,563,a)
    headline(f,"同一座",166,839,175,t-18,a)
    headline(f,"商场",166,1066,175,t-18.3,a,SUN)
    copy(f,"Iguatemi",176,1226,96,"latin",SOFT,a)
    b=gate(t,24.43,29.98,.55,.38)
    f.fade(0,0,1320,0,.88*b,0)
    f.fade(367,0,1145,0,.53*b,0)
    eyebrow(f,"KFC + McD",151,649,b)
    headline(f,"两家都吃",139,899,144,t-24.47,b)
    c=gate(t,25.97,29.93,.44,.36)
    figure(f,format(float(one["both"]["extra_km"])*1000,"+.2f"),129,1239+37*(1-c),210,"米",SUN,c)
    copy(f,"球面净增程",153,1404,67,"cn",PAPER,c,space=3)


def ledger(f,t):
    cost,_=totals()
    a=gate(t,30,37.99,.33,.18)
    f.fade(0,0,1490,0,.63,0)
    eyebrow(f,"BRASIL",187,343,a)
    copy(f,"新增 23 家",176,605,148,"title",PAPER,a,space=4)
    b=gate(t,31.23,37.99,.42,.17)
    pair(f,"只吃肯德基",format(cost["kfc"],"+.2f"),189,887+34*(1-b),RED,b)
    f.line(191,1223,191+898*b,1223,SOFT,.31*b,2)
    c=gate(t,34.50,37.99,.38,.17)
    pair(f,"两家都吃",format(cost["both"],"+.2f"),189,1401+36*(1-c),SUN,c)
    d=gate(t,35.20,37.95,.40,.25)
    f.fade(0,1660,0,2130,0,.32*d)
    copy(f,"其中 22 家插在两家麦当劳之间",187,1758,61,"medium",SOFT,d)


def compass(f,t,j):
    m=read(f.art/"compass/labels.json")[j-1]["west_m"]
    km=readings(f.art)[m]
    a=gate(t,38,44.1,.28,.25)
    f.fade(0,0,1925,0,.85,0)
    f.fade(540,0,1470,0,.33,0)
    eyebrow(f,"IGUATEMI",186,544,a,MINT)
    copy(f,"假设坐标西移",179,823,133,"title",PAPER,a,space=4)
    figure(f,str(round(m)),178,1098,223,"米",MINT,a)
    f.line(188,1224,188+853*a,1224,SOFT,.38*a,2)
    copy(f,"两家都吃  ·  23 家合计",187,1370,67,"medium",PAPER,a)
    figure(f,format(km,"+.2f"),181,1620,227,"公里",SUN,a)
    badge(f,180,156,gate(t,40.42,44.2,.47,.14))


def foot(f,t):
    if t<6:
        return
    a=gate(t,6.02,44.2,.38,.23)
    f.fade(0,1910,0,H,0,.75*a)
    f.text("© OpenStreetMap contributors · ODbL 1.0",100,2091,39,"cn",SOFT,.94*a,shadow=8)
    note=("Natural Earth   /   地形高度为艺术示意" if t<18 else
          "外轮廓取自地图   /   建筑与室内为示意" if t<30 else
          "保留原有站序   /   球面距离" if t<38 else
          "商场内模拟移位   /   实际步行距离未知")
    f.text(note,3738,2091,42,"cn",SOFT,a,"r",shadow=8)


def shot(n):
    assert 0<=n<LENGTH
    for key,length in SHOTS.items():
        if n<length:
            return key,n+1
        n-=length


def frame(art,n,w=W,preview=False,captions=False):
    key,j=shot(n)
    path=art/key/f"frames/shot_{j:04d}.png"
    if not path.is_file() and preview:
        stills=[p for p in (art/key).glob("*_????.png") if p.stem.split("_")[0] in ("final","proof","thumb")]
        path=min(stills,key=lambda p:abs(int(p.stem[-4:])-j))
    f=Frame(art,w)
    f.image(path)
    t=n/FPS
    if t<6:
        start(f,t)
    elif t<11:
        country(f,t)
    elif t<18:
        regional(f,t,j)
    elif t<30:
        mall(f,t)
    elif t<38:
        ledger(f,t)
    else:
        compass(f,t,j)
    foot(f,t)
    if captions:
        caption(f,t,cues=CUES)
    fade=smooth(t/.245)*smooth((44-t)/.415)
    if fade<1:
        f.rect(0,0,W,H,INK,1-fade)
    return f
