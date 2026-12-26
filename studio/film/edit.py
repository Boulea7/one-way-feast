"""Cut the Blender plates, animated maps and typography on a single 24 fps timeline."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path

import cv2
import skia as sk

from graphics import (PROJECT, W, H, Frame, clamp, blend, smooth, ease, gate, width, emblem,
                      GOLD, SUN, RED, PAPER, SOFT, ICE, SKY, INK)
from motion import census, data_flow, sky
from poster import cover

FPS = 24
LENGTH = 84*FPS
SUMMARY = json.loads((PROJECT/"data/summary.json").read_text())
ROUTES = SUMMARY["routes"]
OSM = "© OpenStreetMap contributors · ODbL 1.0"
DEFAULT_ART = Path.home()/".cache/one-way-feast/art"


@lru_cache(6)
def meta(path):
    return json.loads(path.read_text(encoding="utf-8"))


def source(f, folder, frame, start="shot_", *, preview=False, a=1, **kwargs):
    path = f.art/folder/f"{start}{frame:04d}.png"
    if preview and not path.is_file():
        root = f.art/folder.split('/')[0]
        if folder.startswith("orbit/cuts/"):
            path=f.art/"globe/check/cuts"/folder.split("/")[-1]/"shot_0048.png"
        elif folder=="orbit/frames":
            path=f.art/"globe/check/start.png" if frame<65 else (
                f.art/"globe/hero0174.png" if frame<222 else f.art/"globe/check/map-end.png")
        else:
            candidates=list((root/"preview").glob("key_*.png"))
            if folder.startswith("bridges/"):
                candidates=list(root.glob("test0[34]/preview_*.png"))
            if folder.startswith("iceland/"):
                candidates=list(root.glob("check_*.png"))+list(root.glob("preview_*.png"))
            if not candidates:
                raise FileNotFoundError(path)
            path=min(candidates,key=lambda k:abs(int(k.stem.split("_")[-1])-frame))
    if not preview:
        # No substitution of layout studies or intermediate-resolution imagery in the export.
        with path.open("rb") as handle:
            head=handle.read(24)
        if head[12:16]!=b"IHDR" or int.from_bytes(head[16:20],"big")!=W or int.from_bytes(head[20:24],"big")!=H:
            raise ValueError("Check the 4K render "+str(path))
    f.image(path,a=a,**kwargs)


def logotype(f,x,y,a=1):
    emblem(f,x,y,2.40,a)
    f.text("单程食旅",x+184,y+79,72,"bold",PAPER,a,space=11)
    f.text("ONE WAY FEAST",x+187,y+132,32,"mono",GOLD,a,space=6)


def title(f,t,cover=False):
    a=gate(t,1.97,6.92,.64,.36)
    f.fade(0,0,1630,0,.43*a,0)
    logotype(f,192,410+54*(1-ease((t-2)/.77)),a)
    for line,(s,col,y) in enumerate([("吃遍全球，",PAPER,973),("要走多远？",SUN,1305)]):
        for i,ch in enumerate(s):
            start=2.24+line*.43+i*.06
            k=ease((t-start)/.72)
            f.text(ch,194+i*271,y+109*(1-k),258,"title",col,gate(t,start,6.98,.34,.24),shadow=14)
    a=gate(t,3.42,6.84,.61,.31)
    d=ease((t-3.42)/.96)
    f.line(212,1465,212+883*d,1465,GOLD,.70*a,4)
    f.dot(212+883*d,1465,9,GOLD,a)
    note="麦当劳  ×  肯德基" if cover else "一条路   ·   不走回头路"
    f.text(note,209,1612+38*(1-d),79,"medium",PAPER,a,space=3)
    if cover:
        f.text("三条路线    ·    65,843 个门店点",211,1737,61,"cn",SOFT,a,space=1)


def bridge(f,t,i,preview):
    f.fade(0,0,0,460,.78,0)
    f.header("CANADA   /   ROAD NETWORK",205,172,.93)
    k=gate(t,.01,4.35,.45,.18)
    f.text("三条支路",201,357+29*(1-k),136,"title",PAPER,k,shadow=18)
    k=gate(t,4.21,6.98,.27,.2)
    f.text("起终点只能选两处",203,355+29*(1-k),114,"title",PAPER,k,shadow=17)
    k=gate(t,6.9,10.11,.27,.2)
    f.text("第三处必须折返",203,355+29*(1-k),119,"title",SUN,k,shadow=17)
    f.text("路网示意  ·  非地理比例",3634,166,50,"medium",SOFT,.92,"r",3,14)
    if t<3.1: return
    labels=f.art/"bridges/labels.json"
    if preview and not labels.exists():
        xy=[(588,1316),(1940,744),(3220,1456)]
    else:
        xy=meta(labels)["xy"][i-1]
    for j,(x,y) in enumerate(xy):
        col=RED if j==1 else SUN
        s=["起点","折返","终点"][j]
        start=[3.64,6.33,4.42][j]
        k=gate(t,start,10.10,.39,.29)
        if k<.001: continue
        # Keep the land, house and car visible, labeling out into the water.
        dx=-522 if j==1 else (208 if j==0 else -202)
        dy=-85 if j==1 else -491
        xx,yy=x+dx,y+dy
        f.line(x+dx*.16,y+dy*.36,xx,yy+52,col,.86*k,4)
        f.dot(xx,yy+52,8,col,k)
        f.text(s,xx,yy,76,"bold",col,k,"m",8,23)


def globe(f,t):
    f.fade(0,0,1350,0,.67*gate(t,.92,11.95,.83,.5),0)
    a=gate(t,1.13,5.76,.41,.31)
    if a>.001:
        f.header("03   /   GREAT CIRCLE",204,538,a)
        f.text("沿球面",198,882+57*(1-a),199,"title",PAPER,a,shadow=18)
        f.text("取最短弧",197,1120+68*(1-a),199,"title",SUN,a,shadow=18)
        v=gate(t,1.78,5.62,.45,.35)
        # An inset geometric diagram of a minor arc on a sphere.
        x,y,r=632,2114,742
        end=ease((t-1.8)/1.97)
        for j in range(90):
            p=(j/90-.5)*1.1
            q=((j+1)/90-.5)*1.1
            sx,sy=x+r*math.sin(p),y-r*math.cos(p)
            ex,ey=x+r*math.sin(q),y-r*math.cos(q)
            f.line(sx,sy,ex,ey,SUN if j/90<end else SOFT,v if j/90<end else v*.38,6)
        for p in (-.55,.55): f.dot(x+r*math.sin(p),y-r*math.cos(p),13,SUN,v)
        f.pin(x+r*math.sin((end-.5)*1.1),y-r*math.cos((end-.5)*1.1),v,GOLD,end,.95)
        f.text("示意弧线已抬高",630,1620,55,"cn",SOFT,v,"m",4)
    a=gate(t,5.85,11.85,.47,.34)
    if a>.001:
        f.header("04   /   OPEN PATH",201,613,a)
        for j,s in enumerate(["每店一次","不回起点"]):
            k=gate(t,5.99+j*.58,11.76,.39,.32)
            f.text(s,194,948+j*259+71*(1-k),210,"title",[PAPER,SUN][j],k,shadow=20)
        # A single stroke between five positions, with different end markers.
        dots=[(230,1521),(392,1425),(625,1559),(821,1482),(1100,1464)]
        p=smooth((t-6.36)/3.11)*4
        for j,((x,y),(ex,ey)) in enumerate(zip(dots,dots[1:])):
            z=clamp(p-j)
            f.line(x,y,blend(x,ex,z),blend(y,ey,z),GOLD,a,6)
        for j,(x,y) in enumerate(dots):
            color=SUN if j<=p else SOFT
            if j==4:
                f.rect(x-19,y-19,38,38,color,a*(1 if j<=p else .38),3)
            else:
                f.dot(x,y,17,INK,a)
                f.dot(x,y,17,color,a*(1 if j<=p else .38),6)
        j=min(3,int(p))
        f.pin(*[blend(z,w,p-j) for z,w in zip(dots[j],dots[j+1])],a,GOLD,p/4,.70)


def iceland(f,t,i):
    labels = meta(f.art/"iceland/labels.json")
    f.fade(0,0,0,690,.78,0)
    f.fade(0,0,1420,0,.29,0)
    f.header("KFC   /   ICELAND",199,184)
    a=gate(t,-.1,4.92,.43,.29)
    f.text("冰岛八站",190,420+60*(1-a),167,"title",PAPER,a,shadow=14)
    b=gate(t,.92,4.98,.42,.26)
    f.text("40,320 种顺序",200,565+34*(1-b),82,"medium",SUN,b,shadow=17)
    k=gate(t,4.88,10.12,.43,.31)
    f.text("94.23",183,482+57*(1-k),275,"digits",SUN,k,space=-6,shadow=18)
    f.text("公里",958,471+54*(1-k),87,"medium",PAPER,k,shadow=17)
    f.text("八站最短球面距离",202,641+27*(1-k),70,"medium",PAPER,k,space=4,shadow=18)
    station=min(7,int(t))
    a=gate(t,-.2,9.88,.38,.46)
    f.text(f"0{station+1}  /  08",3624,211,67,"mono",PAPER,a,"r",2,18)
    for j in range(8):
        f.dot(3174+j*60,290,12 if j<=station else 9,SUN if j<=station else PAPER,a if j<=station else a*.49)
    loc=labels["xy"][i-1]
    since=t-station
    x,y=loc[station]
    # One active pinpoint avoids illegible stacked labels in the capital.
    a=gate(since,-.01,1.05 if station<7 else 2.78,.15,.30)
    if station==0: a*=smooth((3920-x)/360)
    f.pin(x,y,a,SUN,since/.85,1.42)
    if station==7:
        b=gate(t,7.14,9.86,.39,.31)
        f.line(x+35,y+22,x+140,y+90,SUN,b,3)
        f.text("雷克雅内斯拜尔",x+169,y+116,64,"bold",PAPER,b,shadow=17)
        sx,sy=loc[0]
        b=gate(t,8.21,10.02,.33,.3)
        f.text("塞尔福斯",sx-61,sy+104,64,"bold",PAPER,b,"r",1,18)
        f.line(sx-10,sy+21,sx-46,sy+78,SUN,b,3)

def figures(f,t,b):
    key,label,color={"kfc":("01","只吃肯德基",RED),
                     "mcd":("02","只吃麦当劳",GOLD),
                     "both":("03","两家一起吃",SUN)}[b]
    r=ROUTES[b]
    f.fade(0,0,1780,0,.72,.0)
    inset=140 if b=="both" else 0
    f.c.save()
    f.c.translate(0,-inset)
    k=gate(t,-.1,4.1,.41,.33)
    f.header(key+"   /",203,484,k,color)
    f.text("全球样本 · 近似解",578,485,58,"medium",color,k,space=5,shadow=9)
    f.text(label,194,769+67*(1-k),157,"title",PAPER,k,shadow=15)
    # A short odometer roll, one digit at a time. The result stays on screen.
    s=f"{round(r['distance_km']):,}"
    x,y=183,1189
    size=285
    for j,ch in enumerate(s):
        com=ch==","
        w=width("0" if not com else ",",size,"digits")
        p=ease((t-j*.044)/.66)
        if com:
            f.text(ch,x+w/2,y,size,"digits",color,k,"m")
        else:
            f.c.save()
            f.c.clipRect(sk.Rect.MakeLTRB(x-3,y-size*.78,x+w+3,y+12))
            offset=3*p
            for n in (math.floor(offset),math.floor(offset)+1):
                numeral=str((int(ch)-3+n)%10)
                f.text(numeral,x+w*.5,y+size*(n-offset),size,"digits",color,k,"m")
            f.c.restore()
        x+=w-5
    f.text("公里",x+29,y-17,74,"medium",PAPER,k,shadow=15)
    f.c.restore()
    if b=="both":
        compare(f,t)
        return
    k=gate(t,.41,4.08,.43,.26)
    f.line(210,1331,210+1150*k,1331,SOFT,.50*k,3)
    f.text(f"{r['stops']:,} 站    ·    球面距离",213,1490+45*(1-k),79,"medium",PAPER,k,shadow=14)
    desc=f"比最短解至多长 {r['gap_ceiling_pct']:.2f}%"
    f.text(desc,214,1620+49*(1-k),65,"cn",SOFT,k,shadow=14)


def compare(f,t):
    """Keep the two preceding distances visible against one common zero."""
    total=ROUTES["both"]
    turns=total["distance_km"]/(2*math.pi*SUMMARY["radius_km"])
    a=gate(t,.17,4.08,.39,.28)
    f.text(f"{total['stops']:,} 站   ·   约绕地球 {turns:.1f} 圈",207,1192+38*(1-a),73,"medium",PAPER,a,shadow=14)
    for j,(b,label,tone) in enumerate((("kfc","肯德基",RED),("mcd","麦当劳",GOLD),("both","两家一起",SUN))):
        distance=ROUTES[b]["distance_km"]
        y=1330+132*j
        x=512
        a=gate(t,.36+j*.133,4.05,.32,.27)
        grow=ease((t-.37-j*.154)/(.91 if j==2 else .71))
        tip=x+803*distance/700000*grow
        f.text(label,206,y+20,63,"medium",PAPER,a,space=1.4,shadow=11)
        f.rect(x,y-13,803,26,SKY,.18*a,6)
        f.rect(x,y-13,tip-x,26,tone,a,6)
        f.text(f"{distance:,.0f}",tip+37,y+23,68,"digits",tone,a*grow,shadow=13)


def pacific(f,t,i):
    route=ROUTES["both"]
    leg=route["top_legs"][0]
    if (leg["origin"],leg["destination"])!=("m-3fb1a2bfc73b2","m-f3beeb0a0d2a7"):
        raise ValueError("Restage the longest leg with the new endpoints.")
    coords = meta(f.art/"pacific/labels.json")["xy"][i-1]
    a=gate(t,-.02,3.97,.42,.37)
    f.header(f"{leg['seq']-1:03d}    /    {leg['seq']:03d}",200,263,a)
    f.text("合并路线最长一段",193,446+56*(1-a),100,"bold",PAPER,a,shadow=18)
    f.text(f"{leg['km']:,.0f}",184,777+68*(1-a),269,"digits",SUN,a,space=-9,shadow=18)
    f.text("公里",928,762+68*(1-a),72,"medium",SOFT,a,shadow=12)
    for j,s in enumerate(("夏威夷","塔希提岛")):
        x,y=coords[j]
        a=gate(t,.31+j*1.42,4.25,.37,.37)
        f.text(s,x-18,y+165,77,"medium",PAPER,a,"m",3,24)
    a=gate(t,3.99,8.06,.39,.33)
    f.fade(0,0,1732,0,.75*a,0)
    f.header("OPTIMALITY GAP",208,509,a)
    f.text("合并路线比最短解",199,750+48*(1-a),116,"title",PAPER,a,shadow=12)
    f.text("至多长",211,1105+42*(1-a),94,"bold",PAPER,a)
    f.text(f"{route['gap_ceiling_pct']:.2f}%",550,1128+42*(1-a),266,"digits",SUN,a,space=-4)
    k=gate(t,4.52,8.03,.36,.28)
    f.text(f"球面下界   {math.floor(route['lower_km']):,} 公里",214,1360,69,"medium",SOFT,k,shadow=14)
    f.text(f"合并路线   {route['distance_km']:,.0f} 公里",214,1489,69,"medium",SOFT,k,shadow=14)
    f.text("球面连线示意",3634,188,51,"medium",SOFT,.88,"r",3,16)


def finale(f,t):
    a=gate(t,1.65,6.12,.49,.30)
    f.fade(0,0,1590,0,.5*a,0)
    f.header("65,843   /   STOPS",207,584,a)
    f.text("每天三家",198,915+57*(1-a),209,"title",PAPER,a,shadow=18)
    a=gate(t,2.45,6.13,.47,.34)
    f.text("约",204,1394+71*(1-a),136,"medium",SUN,a)
    f.text("60",382,1407+88*(1-a),456,"digits",SUN,a,space=-4)
    f.text("年",1013,1395+71*(1-a),185,"title",SUN,a)
    f.text("按全年无休估算",211,1592+41*(1-a),62,"cn",SOFT,a,space=3)
    f.fade(0,0,W,0,smooth((t-5.76)/.30),smooth((t-5.76)/.30),INK)


def credits(f,t):
    sky(f,t)
    f.haze(1930,430,1770,0xff1B5B84,.23)
    a=gate(t,-.03,3.98,.4,.36)
    emblem(f,1796,181+66*(1-a),4,a)
    f.text("单程食旅",1920,694+34*(1-a),185,"title",PAPER,a,"m",24)
    f.text("ONE WAY FEAST",1920,819,57,"mono",GOLD,a,"m",18)
    f.text("github.com/Boulea7/one-way-feast",1920,1081,96,"digits",PAPER,a,"m")
    f.line(993,1240,2847,1240,GOLD,a*.51,3)
    f.text("Blender 三维制作    ·    原创配乐《子午线》    ·    Qwen3-TTS 合成旁白",1920,1406,55,"cn",PAPER,a,"m")
    for j,line in enumerate((
        "© OpenStreetMap contributors  ·  ODbL 1.0  ·  openstreetmap.org/copyright",
        "Overture Maps  /  Foursquare  /  All The Places  /  Natural Earth",
        "ÍslandsDEM v1.0  +  IS 50V  ·  Náttúrufræðistofnun  ·  adapted  /  CC BY 4.0")):
        f.text(line,1920,1602+j*98,50,"cn",SOFT,a,"m",.5)
    f.fade(0,0,W,0,1-a,1-a,0xff01050a)


def mark(f,t):
    if not 24<=t<80: return
    a=gate(t,24.01,79.89,.43,.47)
    f.fade(0,1950,0,H,0,.72*a)
    f.text(OSM,109,2095,39,"cn",SOFT,a,shadow=9)
    if 44<=t<54:
        credit="ÍslandsDEM + IS 50V  ·  Náttúrufræðistofnun  /  CC BY 4.0"
        f.text(credit,3730,2095,39,"cn",SOFT,a,"r",shadow=9)


def frame(art,index,preview=False,w=W):
    if not 0<=index<LENGTH: raise ValueError(index)
    f=Frame(art,w)
    t=index/FPS
    if t<7:
        source(f,"prologue/frames",index+1,preview=preview)
        title(f,t)
        b=1-smooth(t/.38)+smooth((t-6.82)/.23)*.75
        f.fade(0,0,0,H,b,b)
    elif t<14:
        census(f,t-7)
    elif t<24:
        i=index-14*FPS+1
        source(f,"bridges/frames",i,preview=preview)
        bridge(f,t-14,i,preview)
    elif t<32:
        data_flow(f,t-24)
        if t>31.67:
            source(f,"orbit/frames",1,"atlas_",preview=preview,a=smooth((t-31.67)/.35))
    elif t<44:
        source(f,"orbit/frames",index-32*FPS+1,"atlas_",preview=preview)
        globe(f,t-32)
    elif t<54:
        i=index-44*FPS+1
        source(f,"iceland/frames",i,preview=preview)
        iceland(f,t-44,i)
    elif t<66:
        n=(index-54*FPS)//96
        b=("kfc","mcd","both")[n]
        source(f,"orbit/cuts/"+b,(index-54*FPS)%96+1,preview=preview)
        figures(f,t-54-4*n,b)
    elif t<74:
        i=index-66*FPS+1
        source(f,"pacific/frames",i,preview=preview)
        pacific(f,t-66,i)
    elif t<80:
        source(f,"finale/frames",index-74*FPS+1,preview=preview)
        finale(f,t-74)
    else:
        credits(f,t-80)
    mark(f,t)
    return f


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--art",type=Path,default=DEFAULT_ART)
    p.add_argument("--cover",type=Path)
    p.add_argument("--layout",nargs="+",type=float,help="Mock up specific seconds. Never use mockups for the master.")
    p.add_argument("--width",type=int,default=1280,help="Mockups only")
    p.add_argument("--start",type=int,default=0,help="First frame (0-based)")
    p.add_argument("--end",type=int,default=LENGTH,help="First frame to omit")
    p.add_argument("--resume",action="store_true")
    args=p.parse_args()
    if args.cover:
        return cover(args.art,args.cover)
    if args.layout:
        for t in args.layout:
            f=frame(args.art,round(t*FPS),True,args.width)
            f.save(args.art/"edit/layout"/f"{t:05.2f}.jpg",94)
        return
    dest=args.art/"edit/picture"
    dest.mkdir(exist_ok=True,parents=True)
    for i in range(args.start,args.end):
        p=dest/f"shot_{i:04d}.png"
        if p.is_file() and args.resume:
            continue
        f=frame(args.art,i)
        buf=cv2.cvtColor(f.pixels(),cv2.COLOR_RGBA2BGR)
        tmp=p.with_suffix(".part.png")
        if not cv2.imwrite(str(tmp),buf,[cv2.IMWRITE_PNG_COMPRESSION,1]):
            raise OSError(p)
        tmp.replace(p)
        if (i+1)%24==0:
            print("Finished through",i+1,flush=True)


if __name__=="__main__":
    main()
