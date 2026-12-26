"""A growing overview track alongside a perspective close-up of the moving Earth."""
import math

import numpy as np

from course import FPS, angles
from stations import PROGRAM
from graphics import (PAPER, SOFT, GOLD, SUN, RED, INK, sk, paint,
                      ease, smooth, emblem, width, gate)

DIM = 0xff89A6BC
LEFT, SPAN, MAP_Y = 190, 1032, 1228


def flat(points, w):
    """Kavrayskiy VII, with vertical units chosen so the equator spans w."""
    a,b = angles(points)
    x = .5 + a/360*np.sqrt(1 - 3*(b/180)**2)
    y = (.5 - b/180)/math.sqrt(3)
    return np.stack([x,y],-1)*w


def miniature(art,w,h):
    """Sample the packed Natural Earth shelf mask. Preserve the open sea in the background."""
    shelf = np.fromfile(art/'globe/shelf.raw',dtype=np.uint8).reshape(513,1024)
    y,x = np.mgrid[0:h,0:w].astype('f')+.5
    v = y/h
    u = (x/w-.5)/np.sqrt(1-3*(v-.5)**2)+.5
    mask = shelf[(v*513).astype(int),(u*1024).astype(int).clip(0,1023)]/255
    edges = abs(np.diff(mask,axis=0,prepend=0)) + abs(np.diff(mask,axis=1,prepend=0))
    inner = np.minimum(np.minimum(u,1-u)*w,np.minimum(v,1-v)*h)
    grid = (np.abs(np.sin(math.pi*v*6))<.016)|(np.abs(np.sin(math.pi*u*12))<.022)
    edge = (inner<1.5) | (abs(v-.5)<.0015)
    d = np.clip(np.sqrt((u-.5)**2+(v-.5)**2),0,.6)
    land = (mask * (.83-.19*d)+edges*.245).clip(0,1)
    grid = np.where(grid,.065,0)+np.where(edge,.185,0)
    tint = np.array([9,23,38])+np.array([44,88,101])*(land+grid)[:,:,None]
    a = np.clip(inner+.5,0,1)*255
    pixels = np.ascontiguousarray(np.dstack([tint,a]),dtype=np.uint8)
    return sk.Image.fromarray(pixels,colorType=sk.kRGBA_8888_ColorType,
                              alphaType=sk.kUnpremul_AlphaType,copy=True)


class Overview:
    def __init__(self, route, art):
        self.route = route
        self.w = SPAN
        self.h = round(self.w/math.sqrt(3))
        self.base = miniature(art,self.w,self.h)
        self.layer = sk.Surface(self.w,self.h)
        self.ink = self.layer.getCanvas()
        self.strokes = {sign:paint(tone,.97,2.5) for sign,tone in ((-1,RED),(1,GOLD))}
        self.parts = flat(route.vertices,self.w)
        self.heads = flat(route.pos,self.w)
        self.last = 0

    def add(self,a,b,p):
        x0,y0 = a
        x1,y1 = b
        # Split at 180°, rather than drawing a spurious chord across the map.
        if abs(x0-x1)>self.w*.32:
            y = (y0+y1)/2
            q = .5-y/self.h
            reach = self.w*.5*math.sqrt(1-3*q*q)
            sign = 1 if x0>x1 else -1
            self.ink.drawLine(x0,y0,self.w/2+sign*reach,y,p)
            self.ink.drawLine(self.w/2-sign*reach,y,x1,y1,p)
        else:
            self.ink.drawLine(x0,y0,x1,y1,p)

    def draw(self,f,n,a):
        k = self.route.travel[n]
        if self.last==0 or k<self.last:
            self.ink.clear(0)
            self.last = 1
        for j in range(self.last,k):
            tone = -1 if self.route.mesh[j,3]<0 else 1
            self.add(self.parts[j-1],self.parts[j],self.strokes[tone])
        self.last = k
        x,y = LEFT,MAP_Y
        f.image(self.base,x,y,self.w,self.h,.96*a)
        f.image(self.layer.makeImageSnapshot(),x,y,self.w,self.h,.94*a)
        hx,hy = self.heads[n]
        px,py = self.parts[k-1]
        if abs(hx-px)<self.w*.32:
            f.line(x+px,y+py,x+hx,y+hy,PAPER,a,2.5)
        f.dot(x+hx,y+hy,24,GOLD,.94*a,glow=17)
        f.dot(x+hx,y+hy,12,INK,a)
        f.dot(x+hx,y+hy,8,PAPER,a)
        f.dot(x+hx,y+hy,21,GOLD,a,2.6)


def number(f, value, x, y, size, color, a):
    """Tabular figures without changing the font or introducing a jumping separator."""
    row = f'{int(value):,}'
    cell = width('0',size,'digits')*1.035
    for ch in row:
        space = cell*(.41 if ch==',' else 1)
        f.text(ch,x+.5*space,y,size,'digits',color,a,'m')
        x += space
    return x


class Instruments:
    def __init__(self, plan, art):
        self.route = plan.route
        self.plan = plan
        self.overview = Overview(self.route,art)
        self.spec = PROGRAM[self.route.key]
        self.last_count = len(self.route.stops)
        self.caption = f'球面近似路线   /   {self.route.stats["areas"]} 个国家和地区'
        self.credit = '© OpenStreetMap contributors   ·   ODbL 1.0     /     Natural Earth'
        self.titlesize = 157
        self.stops = self.route.visits
        self.progress = (self.stops-1) / (self.last_count-1)

    def ocean(self,f,t):
        if self.route.key=='kfc':
            return
        pacific = self.route.key=='both'
        start,end = (4.46,7.99) if pacific else (69.61,74.61)
        a = gate(t,start,end,.45,.51)
        if a < .001:
            return
        x = 2630
        y = (320 if pacific else 244) + 28*(1-a)
        caption = '夏威夷至塔希提岛' if pacific else '巴西至南非'
        note = '太平洋' if pacific else '南大西洋'
        km = self.route.stats['top_legs'][0]['km']
        f.c.save()
        f.c.translate(x,y)
        f.c.scale(1.,.42)
        f.haze(0,75,1000,0xff000712,.92*a)
        f.c.restore()
        f.text(note+'    /    最长一段', x,y-74,46,'medium',SUN,a,'m',4,12)
        f.text(caption, x,y+63,101,'title',PAPER,a,'m',9,14)
        f.text(f'{km:,.2f} km',x,y+181,75,'digits',PAPER,a,'m',1.8,14)
        f.line(x-385,y+156,x-258,y+156,SUN,a*.84,3)
        f.line(x+258,y+156,x+385,y+156,SUN,a*.84,3)

    def draw(self,f,n):
        t = n/FPS
        no,title,tag,destination,score,tone = self.spec
        leader = ease(t/.93)
        # Leave the Earth lit for the opening and retain the complete course at the tail.
        cx,cy,radius,_ = self.plan.angles[n,4]
        shade = smooth((1420-(float(cx)-float(radius)))/389)
        f.fade(940,0,1800,0,.14+.82*shade,0,0xff020813)
        emblem(f,LEFT-9,119,1.61,.98)
        f.text('单程食旅',LEFT+118,189,57,'title',PAPER,.97,space=7)
        f.text('ONE WAY FEAST',LEFT+440,185,38,'mono',SOFT,.9,space=6.1)
        f.line(LEFT,272,LEFT+SPAN,272,DIM,.5,2)
        y = 395+50*(1-leader)
        f.text('ROUTE  '+no,LEFT,y,47,'mono',tone,1.,space=3)
        f.line(LEFT+306, y-17, LEFT+402, y-17, tone,.93,3)
        f.text(tag,LEFT+445,y,46,'digits',PAPER,.97,space=2.2)
        f.text(title,LEFT-6,607+53*(1-leader),self.titlesize,'title',PAPER,
               .5+.5*leader,space=13,shadow=12)
        f.text(self.caption,LEFT+3,713,47,'medium',SOFT,.94,space=1.7)
        a1 = smooth((t-.12)/.58)
        y = 927+36*(1-a1)
        number(f,self.stops[n],LEFT-1,y,148,tone,.35+.65*a1)
        f.text(f'/  {self.last_count:,}',LEFT+SPAN-98,y-5,78,'latin',PAPER,.9,'r')
        f.text('站',LEFT+SPAN,y-8,56,'medium',SOFT,.9,'r')
        f.line(LEFT,985,LEFT+SPAN,985,0xff345167,.67,5)
        for i in range(11):
            pos = LEFT+SPAN*i/10
            f.line(pos,977,pos,993,DIM,.64,2)
        end = LEFT+SPAN*self.progress[n]
        f.line(LEFT,985,end,985,tone,.99,6)
        f.dot(end,985,19,tone,.55,glow=12)
        f.dot(end,985,8,PAPER,1.)
        dist = self.route.dist[n]
        f.text('累计里程',LEFT+2,1122,52,'medium',SOFT,.97,space=5)
        f.text('km',LEFT+SPAN,1123,57,'latin',SOFT,.98,'r')
        value = int(round(dist))
        # Align the unit and the thousands separator across all 2,016 frames.
        x0 = LEFT+SPAN-119
        s = 102
        cell = width('0',s,'digits')*1.035
        number(f,value,x0-cell*(len(str(value))+.41*(value>=1000)),1125,s,PAPER,.99)
        self.overview.draw(f,n,.25+.75*smooth((t-.2)/.84))
        y = 1924
        f.text('夏威夷',LEFT,y,59,'medium',PAPER,.97,space=4)
        f.text(destination,LEFT+SPAN,y,59,'medium',PAPER,.97,align='r',space=4)
        x1,x2 = LEFT+248,LEFT+SPAN-331
        y -= 20
        f.dot(x1,y,7,tone,1.)
        f.line(x1,y,x2,y,tone,.85,3.3)
        f.line(x2-26,y-17,x2,y,tone,.96,4.)
        f.line(x2-26,y+17,x2,y,tone,.96,4.)
        f.text(self.credit,LEFT,2059,35,'latin',SOFT,.92,space=.45)
        self.ocean(f,t)
        item = self.plan.visible[n]
        if item is not None:
            item.draw(f,n)
        px,py,_ = self.plan.pins[n]
        color = tone if self.route.key!='both' else SUN
        f.dot(px,py,24,INK,.74,glow=13)
        f.pin(px,py,1.,color,(t%1.0),1.15)
        f.dot(px,py,24,0xff130D08,.82,5)
        f.dot(px,py,23,PAPER,.94,2.2)
        if t>76:
            c = smooth((t-76)/1.6)
            f.dot(px,py,31+245*ease((t-76)/2.6),PAPER,
                  .7*(1-smooth((t-76)/2.6)),3)
            f.haze(3500,2080,584,INK,.59*c)
            f.text('原声配乐',3638,1932,42,'medium',SOFT,.97*c,'r',4,10)
            f.text(f'《{score}》',3660,2046,76,'title',PAPER,.99*c,'r',4,12)
        else:
            q = 1-smooth((t-74.8)/1.1)
            f.haze(3384,2050,492,INK,.57*q)
            f.text('变速演示   /   非导航',3650,2056,39,'medium',PAPER,.92*q,'r',2,11)
            if self.route.key=='both':
                f.haze(2960,2050,319,INK,.65*q)
                for x,label,c in [(2758,'肯德基',RED),(2976,'麦当劳',GOLD)]:
                    f.dot(x,2040,10,c,q)
                    f.text(label,x+27,2056,39,'medium',PAPER,.98*q,'l',1.5,9)
                f.line(3179,2021,3179,2062,SOFT,.55*q,2)
