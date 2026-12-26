"""One Way Feast • nine-by-sixteen cut, scored at 120 BPM."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
import pyloudnorm as pyln
import skia as sk
import soundfile as sf
from scipy.signal import resample_poly

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "film"))
from graphics import (Frame, PROJECT, INK, RED, GOLD, SUN, SOFT, SKY, PAPER,
                      blend, ease, smooth, gate, paint, emblem, width)

ART = Path.home()/".cache/one-way-feast/art"
ROUTES = json.loads((PROJECT/"data/summary.json").read_text())["routes"]
W, H, FPS, SR = 1080, 1920, 24, 48000
DURATION = 36
RNG = np.random.default_rng(84)
STARS = RNG.random((240, 4))


@lru_cache(1)
def waypoints(art):
    return json.loads((art/"pacific/labels.json").read_text())["xy"]


class Shot(Frame):
    def __init__(self, art):
        self.art = art
        self.w, self.h, self.s = W, H, 1
        self.surface = sk.Surface(W, H)
        self.c = self.surface.getCanvas()
        self.c.clear(INK)

    def center(self, text, y, size, face="bold", col=PAPER, a=1, space=0, shadow=0):
        if width(text, size, face, space) > 1000:
            raise ValueError(text)
        self.text(text, 540, y, size, face, col, a, "m", space, shadow)

    def plate(self, folder, number, cx, cy, h, y=960, feather=175):
        name = "atlas" if folder == "orbit" else "shot"
        path = self.art/folder/"frames"/f"{name}_{number:04d}.png"
        img = sk.Image.open(str(path))
        if img.width() != 3840 or img.height() != 2160:
            raise ValueError(f"Expected UHD material at {path}")
        k = h / 2160
        x0, y0 = 540-cx*k, y-cy*k
        if x0>0 or x0+3840*k<W:
            raise ValueError(f"Crop outside {path}")
        self.image(img, x0, y0, k*3840, h)
        self.fade(0, y0+2, 0, y0+feather, 1, 0)
        self.fade(0, y0+h-2, 0, y0+h-feather, 1, 0)
        return lambda x, y: (x0+x*k, y0+y*k)

    def sky(self, t, col=SKY):
        self.haze(539, 836, 1030, 0xff104072, .48)
        self.haze(600, 809, 557, col, .19)
        for x,y,a,d in STARS:
            self.dot(x*W,(y*H-t*(4+d*16))%H,.6+1.7*a*a,PAPER,
                     .21+.14*math.sin(4*d*t+x*77))

    def kicker(self, title, a=1, col=SUN):
        self.center(title, 210, 30, "mono", col, a, 4)
        off = width(title, 30, "mono", 4)/2 + 36
        for s in (-1, 1):
            x = 540+s*off
            self.dot(x, 198, 4, col, a)
            self.line(x,198,x+s*83*a,198,col,.74*a,2)


def opening(f,n):
    t = n/FPS
    # Keep all of the sandwich assembly and the striped bucket in view.
    p = smooth((t-.17)/.71)
    q = smooth((t-.86)/2.6)
    f.plate("prologue", n+25, blend(2280, 2615, p), 1080,
            blend(2490, 991, p)-29*q, 1017, 103)
    f.fade(0,345,0,742,.79*(1-q),0)
    f.haze(555,431,650,0xff193557,.34)
    a = gate(t, .08, 4.1, .29, .34)
    f.kicker("ONE WAY FEAST", a)
    f.center("一条路", 359+59*(1-a), 122, "title", PAPER, a, 12, 9)
    for i,c in enumerate("吃遍全球？"):
        b = gate(t, .4+.065*i, 4.08, .34,.29)
        f.text(c,210+i*169,538+48*(1-b),157,"title",SUN,b,shadow=10)
    a = gate(t, 1.08, 4, .32,.22)
    f.center("肯德基  ×  麦当劳", 1583+41*(1-a), 65, "bold", PAPER, a)
    b = gate(t, 1.65, 4, .32, .25)
    f.center("不走回头路", 1680+32*(1-b), 48, "cn", SUN, b, 12)
    f.fade(0,0,0,H,1-smooth(t/.15),1-smooth(t/.15))


@lru_cache(1)
def bridge_ends(art):
    return json.loads((art/"bridges/labels.json").read_text())["xy"]


def roads(f,n):
    t = n/FPS
    # Track the car in close-up and pull back to reveal all three ends.
    k = smooth(t/1.06)
    project = f.plate("bridges", 111+n, 1910, 1060, 1360-674*k, 978, 133)
    # Draw attention to the three ends before the red return stroke begins.
    for i,pt in enumerate(bridge_ends(f.art)[110+n]):
        x,y = project(*pt)
        pulse = (t-.84-.09*i)/.73
        a = gate(pulse,0,1,.17,.68)
        f.dot(x,y,38+30*ease(pulse),SUN,a,4)
        f.dot(x,y,46+30*ease(pulse),SUN,.4*a,11,12)
    f.fade(0,423,0,757,.88,0)
    f.fade(0,1514,0,1233,.94,0)
    a = gate(t, -.12, 3.1)
    f.kicker("ROAD NETWORK", a)
    f.center("只走公路", 385+40*(1-a), 118, "title", PAPER, a, 7, 12)
    b = gate(t,.25,3.1)
    f.center("行不通", 537+33*(1-b), 133, "title", RED, b, 12, 14)
    c = gate(t,.59,3.1,.26)
    f.center("三个尽头，起终点最多占两处",1468+33*(1-c),55,"bold",PAPER,c,shadow=8)
    d = gate(t,(150-111)/FPS,3.1,.22)
    f.center("总有一段得重走",1554+29*(1-d),68,"title",SUN,d,5,9)
    f.center("加拿大路网示意",1650,35,"cn",SOFT,a,5)


def survey(f,n):
    t = n/FPS
    f.plate("orbit", n+25, 2505, 1045, 1340-304*ease(t/2.36), 885, 87)
    f.fade(0,405,0,663,.87,0)
    f.fade(0,1430,0,1248,.84,0)
    a = gate(t,-.08,3.09)
    f.kicker("GREAT CIRCLE", a)
    f.center("改用球面最短弧",358+47*(1-a),112,"title",SUN,a,3,14)
    a = gate(t,.29,3.11)
    f.center(f"{ROUTES['both']['stops']:,} 个门店点",1460+45*(1-a),92,"bold",PAPER,a,shadow=11)
    b = gate(t,.71,3.09)
    f.center("每店一次，不回起点",1565+45*(1-b),61,"medium",PAPER,b,4)
    f.center("公开数据样本  ·  仍有门店未收录",1663,40,"cn",SOFT,a)


SCALE = 700000
CARDS = [("kfc","只吃肯德基",RED),
         ("mcd","只吃麦当劳",GOLD),
         ("both","两家一起吃",SUN)]


def engraving(f,cy,r):
    # Upright radial lettering follows the outside edge at six o'clock.
    label = f"一圈 {SCALE//10000} 万公里"
    size,space = 43,4
    x = -width(label,size,"medium",space)/2
    for char in label:
        w = width(char,size,"medium")
        theta = (x+w/2)/r
        f.c.save()
        f.c.translate(540+r*math.sin(theta),cy+r*math.cos(theta))
        f.c.rotate(-math.degrees(theta))
        f.text(char,0,0,size,"medium",SOFT,1,"m")
        f.c.restore()
        x += w+space


def dial(f,t,col,km,index):
    radius,cy = 391,824
    arc = km/SCALE * ease((t-.15)/1.48)
    # Seventy graduations. Each long tick means 100,000 km.
    ring = sk.Rect.MakeXYWH(540-radius,cy-radius,2*radius,2*radius)
    f.c.drawOval(ring,paint(SOFT,.29,3))
    for i in range(70):
        theta = math.tau*i/70
        u,v = math.sin(theta), -math.cos(theta)
        r = radius+17
        r2 = r + (26 if i%10==0 else 12 if i%5==0 else 6)
        a = 1 if i/70 < arc else .33
        f.line(540+r*u,cy+r*v,540+r2*u,cy+r2*v,col,a,5 if i%10==0 else 3)
    f.c.drawArc(ring,-90,360*arc,False,paint(col,.48,20,10))
    f.c.drawArc(ring,-90,360*arc,False,paint(col,1,7))
    f.pin(540+radius*math.sin(math.tau*arc),cy-radius*math.cos(math.tau*arc),
          1,col,(t-.92)/1.54,.53)
    f.dot(540,cy-radius,7,PAPER)
    engraving(f,cy,radius+87)
    if index:
        prior,_,tint = CARDS[index-1]
        theta = math.tau*ROUTES[prior]["distance_km"]/SCALE
        u,v = math.sin(theta),-math.cos(theta)
        x,y = 540+radius*u,cy+radius*v
        # Leave a short index at the previous dial's final hand position.
        f.line(x+u*7,y+v*7,x+u*59,y+v*59,INK,.8,13)
        f.line(x+u*7,y+v*7,x+u*59,y+v*59,tint,.88,8)
        f.dot(x+u*59,y+v*59,7,tint,.92)


def numbers(f,t,km,col,a):
    s = f"{km:,}"
    x = 540-width(s,204,"digits",-4)/2
    f.c.save()
    f.c.clipRect(sk.Rect.MakeLTRB(10,1150,1070,1462))
    for j,ch in enumerate(s):
        cw = width(ch,204,"digits")
        b = ease((t-.14-j*.037)/.58)
        f.text(ch,x,1424+222*(1-b),204,"digits",col,a)
        x += cw-4
    f.c.restore()


def comparison(f,n):
    index, pos = divmod(n,4*FPS)
    t = pos/FPS
    b,title,col = CARDS[index]
    data = ROUTES[b]
    f.sky(n/FPS,col)
    a = gate(t,-.14,4.1,.30,.28)
    f.kicker(f"ROUTE  0{index+1} / 03",a,col)
    f.center(title,335+33*(1-a),102,"title",PAPER,a,9,8)
    f.c.save()
    f.c.translate(540,350)
    f.c.scale(.928,.928)
    f.c.translate(-540,-350)
    dial(f,t,col,data["distance_km"],index)
    # Run the looping 72-frame turntables at their native 24 fps.
    for j,(food,x,y,size) in enumerate({
        "kfc":[("bucket",520,824,745)],
        "mcd":[("burger",540,824,699)],
        "both":[("bucket",676,742,469),("burger",421,908,478)]
    }[b]):
        p = ease((t-j*.075)/.45)
        q = smooth((t-3.71)/.45)
        y += 128*(1-p)+11*math.cos(math.pi*t*.76-j*1.85)
        s = size*(.76+.24*p+.06*math.sin(t*1.27)-.11*q)
        f.image(f.art/f"food/frames/{food}/{pos%72:04d}.png",
                x-s/2,y-s/2,s,s,(1-q)*p)
    f.c.restore()
    numbers(f,t,round(data["distance_km"]),col,a)
    k = gate(t,.34,4.13)
    f.center(f"公里    /    {data['stops']:,} 站",1522+37*(1-k),61,"medium",PAPER,k,3)
    h = gate(t,1.19,4.1)
    f.center(f"比最短解至多长 {data['gap_ceiling_pct']:.2f}%",1625,48,"medium",SOFT,h)
    f.center("样本球面近似解  ·  不供导航",1717,40,"medium",SOFT,a,3)


def ocean(f,n):
    t = n/FPS
    xy = waypoints(f.art)[n]
    x0 = (xy[0][0]+xy[1][0])/2
    h = 2160*818/(xy[1][0]-xy[0][0])
    project = f.plate("pacific",n+1,x0,1100,h,965,108)
    for i,place in enumerate(("夏威夷","塔希提岛")):
        x,y = project(*xy[i])
        a = gate(t,.04+1.88*i,4.1,.27,.24)
        f.line(x,y+36,x,y+78,SUN,a,3)
        f.text(place,x,y+139,48,"bold",PAPER,a,"m",shadow=9)
    c = gate(t,-.07,4.08)
    f.kicker("087   /   088", c)
    f.center("合并路线最长一段",361+27*(1-c),78,"medium",PAPER,c,3)
    f.center("横跨太平洋",536+27*(1-c),135,"title",SUN,c,6,10)
    b = gate(t,.96,4.08)
    f.center(f"{round(ROUTES['both']['top_legs'][0]['km']):,}",
             1519+72*(1-b),212,"digits",SUN,b,-4,14)
    f.center("公里   ·   球面距离",1625,51,"medium",SOFT,b,3)


def dinner(f,n):
    t = n/FPS
    k = smooth((t-1.22)/1.16)
    h = 1820-805*k+30*smooth((t-2.5)/3.52)
    f.plate("finale",n+1,2675,1070,h,960,102)
    f.fade(0,417,0,697,.82,0)
    a = gate(t,.24,5.99,.51,.32)
    f.kicker(f"{ROUTES['both']['stops']:,}   /   STOPS",a)
    f.center("每天吃三家",365+47*(1-a),133,"title",PAPER,a,7,16)
    b = gate(t,1.59,5.98,.52,.3)
    f.center("一天也不歇",474+38*(1-b),62,"medium",SOFT,b,11,10)
    c = gate(t,1.99,6.01,.49,.31)
    f.text("约",150,1616+88*(1-c),116,"title",SUN,c,shadow=9)
    f.text("60",525,1627+88*(1-c),359,"digits",SUN,c,"m",-12,9)
    f.text("年",770,1614+88*(1-c),147,"title",SUN,c,shadow=10)
    fade = smooth((t-5.71)/.30)
    f.fade(0,0,0,H,fade,fade)


def credits(f,n):
    t = n/FPS
    f.sky(t+15)
    a = gate(t,-.05,4,.36,.48)
    emblem(f,429,287+60*(1-a),3.6,a)
    f.center("单程食旅",663,129,"title",PAPER,a,13)
    f.center("ONE WAY FEAST",749,43,"mono",SUN,a,12)
    f.center("交互地图   /   三份行程   /   4K 正片",919,48,"cn",PAPER,a)
    f.center("github.com/Boulea7/one-way-feast",1019,51,"digits",SUN,a)
    f.line(182,1110,182+716*a,1110,SUN,.63*a,2)
    f.center("Blender 三维制作    ·    原创配乐《子午线》",1220,41,"medium",PAPER,a)
    for i,line in enumerate((
        "© OpenStreetMap contributors   /   ODbL 1.0",
        "openstreetmap.org/copyright",
        "Overture Maps   ·   Foursquare",
        "All The Places   ·   Natural Earth")):
        f.center(line,1362+i*64,39,"latin",SOFT,a)
    f.fade(0,0,0,H,1-a,1-a)


def frame(art,i):
    f = Shot(art)
    for start,func in reversed([(0,opening),(4,roads),(7,survey),(10,comparison),
                                (22,ocean),(26,dinner),(32,credits)]):
        if i>=start*FPS:
            func(f,i-start*FPS)
            break
    if 7*FPS<=i<32*FPS:
        f.fade(0,1718,0,1903,0,.62)
        f.center("© OpenStreetMap contributors   ·   ODbL 1.0",
                 1833,30,"latin",SOFT,.9,shadow=6)
    return f


def soundtrack(art,out):
    """Edit two 48 kHz stereo stems. Crossfades end with the next downbeat."""
    def stem(name):
        x, sr = sf.read(art/"music"/(name+".wav"))
        if sr != SR or x.shape != (84*SR,2):
            raise ValueError(f"Check {name} stem")
        return x
    score = stem("score")
    foley = stem("foley")
    mix = np.zeros((DURATION*SR,2))
    for dest,end,source in [(0,4,0),(4,26,48),(26,36,74)]:
        a,b = dest*SR,end*SR
        shift = (source-dest)*SR
        if a:
            q = round(SR*.31)
            alpha = np.linspace(0, np.pi/2,q)[:,None]
            mix[a-q:a] *= np.cos(alpha)
            mix[a-q:a] += score[a-q+shift:a+shift]*np.sin(alpha)
        mix[a:b] = score[a+shift:b+shift]
    for dest,end,source,gain in [(0,4,1,1.12),(4,7,14+110/24,1.13),
                                 (7,10,32,.8),(10,26,54,1),(26,36,74,1)]:
        a,b = dest*SR,end*SR
        src = round(source*SR)
        x = foley[src:src+b-a].copy()
        fade = np.sin(np.linspace(0,np.pi/2,round(SR*.08)))[:,None]**2
        x[:len(fade)] *= fade
        x[-len(fade):] *= fade[::-1]
        mix[a:b] += x*gain
    meter = pyln.Meter(SR)
    integrated = meter.integrated_loudness(mix)
    tp = 20*np.log10(max(abs(resample_poly(s,4,1)).max() for s in mix.T))
    gain = min(-15-integrated,-1.8-tp)
    sf.write(out,mix*10**(gain/20),SR,subtype="PCM_24")
    print(f"PCM {integrated+gain:.2f} LUFS, {tp+gain:.2f} dBTP")


def render(art,out,pcm):
    dest = out/"one-way-feast-vertical.mp4"
    temp = dest.with_suffix(".rendering.mp4")
    cmd = ["ffmpeg","-y","-nostdin","-loglevel","error","-filter_threads","1",
           "-threads","1","-f","rawvideo","-pixel_format","rgba","-video_size","1080x1920",
           "-framerate",str(FPS),"-i","pipe:0","-i",str(pcm),
           "-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,setsar=1,"
                 "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
           "-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709",
           "-color_trc","bt709","-c:v","libx264","-threads:v","2","-crf","15.5",
           "-preset","medium","-g","48","-force_key_frames","0,4,7,10,14,18,22,26,32",
           "-c:a","aac","-b:a","256k","-movflags","+faststart",
           "-metadata","title=单程食旅 | One Way Feast",
           "-metadata","comment=github.com/Boulea7/one-way-feast",str(temp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        for i in range(DURATION*FPS):
            process.stdin.write(memoryview(frame(art,i).pixels()).cast("B"))
            if (i+1)%48==0:
                print(f"Rendered {(i+1)//FPS}s",flush=True)
    if process.returncode:
        raise subprocess.CalledProcessError(process.returncode,cmd)
    temp.replace(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--art",type=Path,default=ART)
    parser.add_argument("--audio-only",action="store_true")
    args = parser.parse_args()
    if (ROUTES["both"]["top_legs"][0]["seq"] != 88 or ROUTES["both"]["stops"] != 65843
            or any(r["distance_km"] > SCALE for r in ROUTES.values())):
        raise ValueError("Review geography, dial limits and duration for the new data.")
    output = args.art/"portrait"
    output.mkdir(parents=True,exist_ok=True)
    pcm = output/"portrait.wav"
    soundtrack(args.art,pcm)
    if not args.audio_only:
        render(args.art,output,pcm)
