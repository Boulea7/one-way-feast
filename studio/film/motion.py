"""Software orthographic Earth and data particles for the two transition shots."""
import csv
import math
from functools import lru_cache

import cv2
import numpy as np
import skia as sk

from graphics import (PROJECT, W, H, blend, smooth, ease, gate,
                      GOLD, SUN, RED, PAPER, SOFT, ICE, SKY, INK)

cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)


def vectors(lat, lon):
    lat, lon = np.radians(lat), np.radians(lon)
    return np.stack((np.cos(lat)*np.sin(lon), np.sin(lat), np.cos(lat)*np.cos(lon)),axis=-1)


@lru_cache(1)
def texture(path):
    im = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if im is None:
        raise FileNotFoundError(path)
    return im


def add_image(f, bgr, a=1):
    bgra = cv2.cvtColor(bgr,cv2.COLOR_BGR2BGRA)
    img = sk.Image.fromarray(bgra,colorType=sk.ColorType.kBGRA_8888_ColorType,copy=False)
    f.image(img,a=a)


class Earth:
    def __init__(self,lon,lat,bank,r,cx,cy):
        l,b,k = np.radians([lon,lat,bank])
        sl,sb,skew = np.sin([l,b,k])
        cl,cb,ck = np.cos([l,b,k])
        right = np.array([cl,0,-sl])
        up = np.array([-sl*sb,cb,-cl*sb])
        self.rot = np.array([ck*right+skew*up,skew*right-ck*up,vectors(lat,lon)],np.float32)
        self.lon, self.r, self.cx, self.cy = lon, r,cx,cy

    def project(self,pos):
        x,y,z = np.moveaxis(pos@self.rot.T,-1,0)
        return self.cx+self.r*x,self.cy+self.r*y,z

    def draw(self,f,a=1):
        if a<.002: return
        # A supersampled silhouette hides the singularity at the globe's limb.
        src = texture(f.art/"globe/atlas.png")
        h,w = f.h//2, f.w//2
        u = ((np.arange(w,dtype=np.float32)+.5)*(W/w)-self.cx)/self.r
        v = ((np.arange(h,dtype=np.float32)+.5)*(H/h)-self.cy)/self.r
        r2 = v[:,None]**2+u[None,:]**2
        z = np.sqrt(np.maximum(0,1-r2))
        x,y,t = (u[None,:]*j+v[:,None]*k+z*l for j,k,l in self.rot.T)
        # Unwrap on the far side of the camera before sampling through ±180°.
        longitude = (np.arctan2(x,t) - np.radians(np.float32(self.lon))+np.pi)%(2*np.pi)
        m1 = (longitude/(2*np.pi)+self.lon/360)*src.shape[1]-.5
        m2 = (.5-np.arcsin(np.clip(y,-1,1))/np.pi)*src.shape[0]-.5
        px = cv2.resize(m1,(f.w,f.h),interpolation=cv2.INTER_LINEAR)
        py = cv2.resize(m2,(f.w,f.h),interpolation=cv2.INTER_LINEAR)
        pixels = cv2.remap(src,px,py,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
        light = np.clip(.93+.30*z-.23*u[None,:]-.16*v[:,None],.45,1.6)
        edge = np.clip((1-z)**3,0,1)
        glow = edge
        light = cv2.resize(light,(f.w,f.h))
        glow = cv2.resize(glow,(f.w,f.h))
        for c,extra in enumerate((152,117,35)):
            pixels[:,:,c]=np.clip(pixels[:,:,c]*light+extra*glow,0,255)
        f.haze(self.cx,self.cy,self.r*1.22,0xff197bb6,.7*a)
        f.dot(self.cx,self.cy,self.r,SKY,.42*a,40,58)
        f.c.save()
        f.c.clipPath(sk.Path().addCircle(self.cx,self.cy,self.r),doAntiAlias=True)
        add_image(f,pixels,a)
        f.c.restore()
        f.dot(self.cx,self.cy,self.r,ICE,.83*a,6)
        f.dot(self.cx,self.cy,self.r,SKY,.65*a,17,14)


@lru_cache(3)
def star_field(w,h):
    rng = np.random.default_rng(517)
    y,x = np.mgrid[0:h,0:w].astype('f')
    v = np.exp(-((x/w-.65)**2*7+(y/h-.42)**2*2))
    grain = rng.normal(0,.68,(h,w))
    bgr = np.stack([14+v*29+grain,7+v*16+grain,3+v*5+grain],axis=-1)
    for _ in range(1250):
        px,py = rng.integers(0,w),rng.integers(0,h)
        level = rng.exponential(21)
        bgr[py,px] += level
        if level>72:
            cv2.circle(bgr,(int(px),int(py)),max(1,round(w/1900)),(level*1.12,level,level*.81),-1)
    return np.clip(bgr,0,255).astype('uint8')


def sky(f,t):
    # Tiny parallax across the field, without making the stars flicker.
    if not hasattr(sky,'texture') or sky.texture.width()!=f.w:
        sky.texture = sk.Image.fromarray(cv2.cvtColor(star_field(f.w,f.h),cv2.COLOR_BGR2BGRA),
                                          colorType=sk.ColorType.kBGRA_8888_ColorType)
    f.image(sky.texture,-80+t*2,-42-t*1.5,W+155,H+130)


def census(f,t):
    sky(f,t)
    phase = gate(t,-.14,3.37,.5,.45)
    close = smooth((t-2.74)/.60)
    f.haze(1960,1470,1900,0xff164A72,.30*phase)
    f.haze(570,1030,782,0xffEC8E26,.16*phase)
    f.haze(3350,1030,760,0xffCA4620,.16*phase)
    if phase>.001:
        for i,(asset,name,number,color) in enumerate([
                ("burger","麦当劳",46554,GOLD), ("bucket","肯德基",35421,RED)]):
            x = 636+i*2568
            k = smooth((t-.09*i+.03)/.44)*(1-close)
            sz = 795+56*math.sin(t*1.6-i*.5)
            cy = 909 + 125*(1-k) - t*19
            f.c.save()
            f.c.translate(x,cy+sz*.405)
            f.c.scale(1,.175)
            f.dot(0,0,sz*.372,0xff000000,.89*k,0,48)
            f.c.restore()
            f.image(f.art/f"food/frames/{asset}/{int(t*24)%72:04d}.png",
                    x-sz/2,cy-sz/2,sz,sz,k)
            f.text(name,x,1457+52*(1-k),80,"medium",PAPER,k,"m",5)
            f.text(f"{number:,}",x,1641+48*(1-k),152,"digits",color,k,"m")
        f.text("财报披露的全球门店数",1920,573+40*(1-phase),82,"medium",PAPER,phase,"m",8)
        # Settle the sum in the first second, leaving two full seconds to read.
        n = int(round(ease(t/.95)*81975))
        f.text(f"{n:,}",1920,1177+122*(1-phase),437,"digits",SUN,phase,"m",-14)
        f.line(1290,1329,1290+1260*ease(t/.98),1329,GOLD,.78*phase,4)
        f.text("2026.09.30",1920,1489,76,"mono",SOFT,phase,"m",6)
        f.text("麦当劳与百胜集团第三季度财报",1920,1624,54,"cn",SOFT,phase*.9,"m",4)
    if t<2.82: return
    d = t-3.15
    intro = smooth((d+.33)/.64)
    pan = smooth((d+.38)/4.35)
    earth=Earth(-142+7*pan,28+1.5*pan,-4+2*pan,3010+270*pan,2144-174*pan,1080+25*pan)
    earth.draw(f,intro)
    f.fade(0,0,1730,0,.64*intro,0)
    labels = [
        (21.2766,-157.8269,"夏威夷","HONOLULU",-.1),
        (37.778,-122.431,"美国本土","SAN FRANCISCO",.52)]
    for j,(lat,lon,name,detail,delay) in enumerate(labels):
        x,y,_=earth.project(vectors(lat,lon))
        q=d-delay
        k=smooth(q/.3)
        f.pin(x,y,k,GOLD,q%1,1.25)
        f.text(name,x+48,y+166-45*k,99,"bold",PAPER,k,"l",4,24)
        f.text(detail,x+53,y+233-36*k,47,"mono",SUN,k,"l",5,14)
    f.header("NORTH PACIFIC",209,217,intro)
    k=smooth((d-1.15)/.52)
    f.text("公路到此为止",205,424+39*(1-k),121,"title",PAPER,k,shadow=25)
    f.text("太 平 洋",2000,1060,81,"serif",ICE,k*.79,"m",21,20)

@lru_cache(1)
def catalogue():
    with (PROJECT/"data/stores.csv").open(encoding="utf-8",newline="") as file:
        rows = list(csv.DictReader(file))
    pos = vectors([float(row["lat"]) for row in rows],[float(row["lon"]) for row in rows]).astype("f")
    brand = np.asarray([r["brand"]=="mcd" for r in rows])
    rng = np.random.default_rng(94)
    stream = np.arange(len(rows))%4
    phase,rand,depth = rng.random((3,len(rows)),dtype=np.float32)
    grain = rng.normal(size=len(rows)).astype("f")
    return pos, brand, stream, phase, rand, depth, grain


def particles(f,x,y,levels,groups,colors):
    # Rectangular subpixel splats, optical rolloff and two falloffs of additive glow.
    w,h = f.w//2,f.h//2
    x,y = x*(w/W),y*(h/H)
    ok = (x>0)&(x<w-1)&(y>0)&(y<h-1)&(levels>.001)
    x,y,levels,groups = x[ok],y[ok],levels[ok],groups[ok]
    xx,yy = x.astype('i'),y.astype('i')
    fx,fy=x-xx,y-yy
    idx = yy*w+xx
    rgb = np.array([[(color&255),(color>>8)&255,(color>>16)&255] for color in colors],np.float32)
    points = np.zeros((h*w,3),np.float32)
    tone = rgb[groups] * levels[:,None]
    for di, mult in [(0,(1-fx)*(1-fy)),(1,fx*(1-fy)),(w,(1-fx)*fy),(w+1,fx*fy)]:
        np.add.at(points,idx+di,tone*mult[:,None])
    flux = points.reshape(h,w,3)
    pool = cv2.GaussianBlur(flux,(0,0),max(.6,w/1940))
    detail = cv2.GaussianBlur(flux,(0,0),max(.45,w/3900))
    aura = cv2.resize(flux,(w//5,h//5),interpolation=cv2.INTER_AREA)
    aura = cv2.GaussianBlur(aura,(0,0),max(1.5,w/870))
    pooled = detail*2.7+pool*.96+cv2.resize(aura,(w,h))*.94
    rgb = np.clip(pooled*255/(175+pooled.max(axis=2,keepdims=True)*.86),0,248).astype(np.uint8)
    img = sk.Image.fromarray(cv2.cvtColor(rgb,cv2.COLOR_BGR2BGRA),colorType=sk.ColorType.kBGRA_8888_ColorType,copy=False)
    add = sk.Paint(BlendMode=sk.BlendMode.kScreen)
    f.c.drawImageRect(img,sk.Rect.MakeWH(W,H),sk.SamplingOptions(sk.CubicResampler.Mitchell()),add)


def data_flow(f,t):
    sky(f,t)
    pos, brand, stream, phase, rand, depth, grain = catalogue()
    # Four illustrative streams become one particle for each retained ID.
    # Source totals at left are independent counts, not inferred from the particles.
    p = smooth((t-2.46)/5.54)
    end = smooth((t-5.42)/2.58)
    radius = blend(762,3840/2.37,end)
    earth = Earth(-27-77*p,16+13*p,12-26*p,radius,blend(2740,1920+.29*radius,end),
                  blend(1014,1080+.19*radius,end))
    earth.draw(f,smooth((t-4.28)/2.21))
    tx,ty,tz=earth.project(pos)
    # Phase motion eases to a stop before trajectories detach. A wrap mid-flight
    # would otherwise teleport a particle from one side of the frame to the other.
    u = min(1.,max(0.,(t-1.42)/.65))
    clock = min(1.42,t)+.65*(u-.5*u*u)
    s=((phase+clock*.242+depth*.122)%1)
    wave=s**.8
    angle=stream*math.pi/2+wave*4.7-t*1.51
    x = 1420+wave*2890+grain*14
    ring = (72+wave*628)*(1+.127*grain)
    y = 1058+(stream-1.5)*189*(1-wave)**2+ring*np.sin(angle)+(rand-.5)*wave*400
    travel = np.clip((t-2.08-.74*rand-1.06*(1-phase))/2.08,0,1)
    travel=travel**2*(3-2*travel)
    x += travel*(tx-x) + 439*np.sin(travel*math.pi)*np.cos(phase*13+t)
    y += travel*(ty-y) + 720*np.sin(travel*math.pi)*np.sin(phase*15+t)
    flux = (1-travel)*np.minimum(1,s*12)*(1+np.cos(angle)*.32)*np.clip((t-.13*stream)*4.3,0,1)*.29
    flux += travel*np.clip(tz*15,0,1)*1.84
    palette = [GOLD,ICE,RED,PAPER,GOLD,RED]
    groups = np.where(travel>rand, np.where(brand,4,5),stream)
    particles(f,x,y,flux*(.54+depth*.61)*(1+4.4*(1-smooth((t-3.9)/1.85)))*min(1,(f.w/W)**1.52),groups,palette)
    a = gate(t,-.1,3.62,.46,.41)
    f.fade(0,0,2000,0,.59*a,0)
    f.header("01   /   DATA SOURCES",204,329,a)
    f.text("265,246",188,778+76*(1-a),295,"digits",PAPER,a,space=-8)
    f.text("条地图候选记录",205,952,80,"cn",SOFT,a,space=4)
    for i,(name,n) in enumerate(zip(("Overture Maps","Foursquare","All The Places","OpenStreetMap"),(81868,79863,48942,54573))):
        b=gate(t,.13+i*.135,3.25+i*.09,.4,.32)
        line=1172+i*151
        f.dot(231,line-24,17,palette[i],b)
        f.text(name,295+43*(b-1),line,70,"latin",PAPER,b)
        f.text(f"{n:,}",1160,line,66,"mono",SOFT,b,"r")
    q = gate(t,3.47,7.76,.36,.52)
    k = ease((t-3.5)/1.18)
    f.fade(0,0,1630,0,.83*q,0)
    f.header("02   /   STORE SAMPLE",204,411,q)
    f.text(f"{int(round(blend(265246,65843,k))):,}",186,918+90*(1-q),331,"digits",SUN,q,space=-8)
    f.text("正在筛选",211,1098+58*(1-q),99,"bold",PAPER,q*(1-smooth((t-4.09)/.22)),space=3)
    f.text("个门店点参与计算",211,1098+58*(1-q),94,"bold",PAPER,q*smooth((t-4.35)/.26),space=3)
    sub=gate(t,4.57,7.49,.45,.4)
    f.line(216,1272,216+895*sub,1272,SOFT,.5*sub,3)
    f.text("仍有门店未收录",210,1424,72,"medium",SOFT,sub)
