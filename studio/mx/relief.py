"""Metric street relief and the two different types of distance measurement."""
import json
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

from craft import Parts, disc, group, key, lines, mat, ring, swatch, typeface, unit
from paints import (brass, china, ebony, gold, ink, paper, red, rose, teal, turq)
from survey import BOOK

land = mat('Pressboard sand','e9bf87',.74)
stone = mat('Boulevards','837c72',.74)
lanes = mat('Pale pavement','a9a696',.74)
walk = mat('Sidewalk','fff2c9',.71)
shrubs = swatch('Canopy','337956 44925b 7bad55 216851 0d8370 669d65 98b359')
walls = swatch('Stucco','e9a578 ddb388 d28566 d1ac7e e8bd86 d08c60 d8c0a0')
homes = swatch('Terraces','ffd4b1 f8d6a1 ffe5b4 ffe9c1 f1c595 f9d6a4 fccf99 ffe1b9')
roofs = swatch('Landmarks','b9604d ec9972 c3604a d86b54 eb854c c85942')
rubber = mat('Car roofs','48525c')
cars = [red,ebony,china,china,china,gold,teal]
atlas = json.loads(BOOK.read_text())


def roof_lines(verts, z, stride):
    if len(verts)!=4:
        return []
    a,b,c,d=verts
    distance = hypot(c[0]-b[0],c[1]-b[1])
    if distance<10:
        return []
    n=int(distance/stride)
    def point(p,q,t):
        return (p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1]),z)
    return [[point(a,d,v/n),point(b,c,v/n)] for v in range(1,n)]


def landform(data, parent, m):
    rng=Random(1397 if m else 1439)
    U= rng.uniform
    a=Parts()
    roofs_inset=[]
    for pts in data['courts']:
        h=U(3.,7.3) if m else U(2.8,6.9)
        facade=rng.choice(walls)
        top=rng.choice(homes)
        a.slab(pts,.04,h,facade,top)
        if rng.random()<.19 and len(pts)==4:
            x,y = (sum(v)/len(v) for v in zip(*pts))
            a.drum(x,y,h,.64,1.4,china,10)
            a.drum(x,y,h+.98,.67,.19,facade,10)
    a.make('Sun-bleached city blocks  ·  illustrative',.164,parent)
    a=Parts()
    for ident, pts in data['places']:
        h=6.8 if ident in (196178903,469548648) else U(5.,8.2)
        a.slab(pts,.016,h,rng.choice(walls),rng.choice(roofs) if m else rng.choice(homes))
        if len(pts)<=11:
            roofs_inset.append([(*p,h+.09) for p in pts])
        if not m and ident==469548653:
            # Raised bands and inset equipment on the illustrative mall roof.
            for y in (35,44,53,62,71):
                for x in (-62,-53,-44):
                    if y>39 or x<-49:
                        a.box(x,y,h+.01,7.8,4.88,.61,land,.02,walk)
            for x in (-61,-53):
                a.drum(x,27,h+.01,1.86,1.33,lanes,16)
                a.drum(x,27,h+1.23,1.49,.42,china,16)
    a.make('Mapped buildings  ·  selected footprints',.19,parent)
    lines('Eaves',roofs_inset,china,.282,parent,True)
    a=Parts()
    for x,y,r in data['trees']:
        h=r*1.21
        a.drum(x,y,0,.41,h,land,9)
        a.oval(x,y,h,r,r,r*1.19,rng.choice(shrubs),9,6)
        if rng.random() < .3:
            a.oval(x+r*.68,y+r*.4,h*.53,r*.61,r*.63,r*.85,rng.choice(shrubs),7,6)
    a.make('Paper trees',parent=parent)
    a=Parts()
    for x,y,ang in data['cars']:
        color=rng.choice(cars)
        a.box(x,y,.44,4.46,1.92,.67,color,ang)
        a.box(x,y,1.06,2.9,1.75,.64,rubber,ang,color)
    a.make('Lacquered cars',.11,parent)


def streets(data, parent, m):
    unit('Urban ground',0,0,-6,944 if m else 619,714 if m else 555,6,land,.34,parent)
    apron,side,road,mark=Parts(),Parts(),Parts(),Parts()
    for kind, half, coords in data['lanes']:
        express = kind in ('secondary','primary','tertiary')
        if not express:
            paint=lanes
        else:
            paint=stone
        for x,y in coords:
            apron.drum(x,y,.015,half+2.28,.087,walk,22)
            side.drum(x,y,.103,half+.35,.071,land,22)
            road.drum(x,y,.212 if express else .177,half,.037,paint,24)
        for (x0,y0),(x1,y1) in zip(coords,coords[1:]):
            dx,dy=x1-x0,y1-y0
            d=hypot(dx,dy)
            if d<.2:
                continue
            yaw=atan2(dy,dx)
            x,y=(x0+x1)/2,(y0+y1)/2
            apron.box(x,y,.015,d,2*half+4.6,.09,walk,yaw)
            side.box(x,y,.105,d,2*half+.72,.07,land,yaw)
            road.box(x,y,.216 if express else .177,d,2*half,.04,paint,yaw)
            if not express:
                continue
            count=int(d/7)
            for i in range(count):
                u=(i+.5)/count
                mark.box(x0+dx*u,y0+dy*u,.257,3.79,.35,.043,paper,yaw)
            if d>70:
                for u in (7/d,1-7/d):
                    for i in range(-4,5):
                        mark.box(x0+dx*u-i*sin(yaw),y0+dy*u+i*cos(yaw),.258,2.4,.48,.043,china,yaw)
    for layer,name in zip((apron,side,road,mark),('Sidewalks','Kerb','OSM centreline ribbons','Tiny crossings')):
        layer.make(name,parent=parent)
    if not m:
        # Graphic convention for an open plaza forecourt.
        a=Parts()
        for k in range(3):
            for j in range(14):
                x=-29-k*12
                y=-58+j*3.46
                a.box(x,y,.06,5.6,.18,.067,walk,-.10)
                if (k*5+j*7)%8<3:
                    a.box(x,y+1.7,.07,4.41,2.,1.42,rngcolor(k,j),-.10)
            a.box(x-6,-34,.053,1.5,47,.084,walk)
        a.make('Plaza forecourt  ·  schematic',.017,parent)
        trunks=Parts()
        for x,y in ((-28,16),(-34,14),(-40,16),(-45,15),(-50,14),(-55,15),
                    (-88,12),(-84,9),(-77,13),(-83,18),(-101,18),(-51,-55)):
            trunks.drum(x,y,0,.42,3.88,land,10)
            trunks.oval(x,y,4.34,3.47,3.21,3.08,shrubs[abs(x)%5],9,6)
        trunks.make('Forecourt trees',parent=parent)


def rngcolor(k,j):
    return cars[(k*4+j*5)%len(cars)]


def chip(parent,name,p,t,top,stamp,inkcolor,scale,tilt=0.):
    x,y=p
    root=group(name,(x,y,0),tilt,parent)
    root['x_m'],root['y_m']=x,y
    main=group('Raised seal',parent=root)
    main.scale=(scale,)*3
    accent = rose if inkcolor==red else ebony
    disc('Foot',0,0,.2,7.1,1.12,brass,.28,main)
    disc('Stem',0,0,1.13,1.58,18.9,inkcolor,.24,main)
    disc('Ferrule',0,0,8.9,1.67,3.66,brass,.123,main)
    disc('Sealing wax',0,0,15.81,22.64,4.92,accent,1.,main,96)
    disc('Ink',0,0,19.04,22.68,4.54,inkcolor,1.16,main,96)
    disc('Porcelain stripe',0,0,22.37,21.62,1.78,china,.443,main,96)
    disc('Seal face',0,0,23.04,20.06,1.71,inkcolor,.423,main,96)
    typeface(stamp,(0,0,25.23),top,china,main,'display',.394,(0,0,0))
    key(root,'scale',[(t-11,(.00002,)*3),(t-3,(1.086,)*3),(t,(1.,)*3),
                      (t+5,(1.031,)*3),(t+10,(1.,)*3)])
    key(root,'location',[(t-12,(x,y,45*scale)),(t-2,(x,y,0.)),(t+2,(x,y,2.4*scale)),(t+6,(x,y,0.))])
    return root


def build(name,src,offset):
    m=name=='merida'
    sample=atlas[name]
    layout=json.loads((src/(name+'.json')).read_text())
    parent=group('Relief · '+name.title(),offset)
    parent['geodesic_m']=sample['metres']
    streets(layout,parent,m)
    landform(layout,parent,m)
    A,B=sample['xy']
    phi = atan2(B[1]-A[1],B[0]-A[0])
    dist=sample['metres']
    k=1.29 if m else .602
    for j, pin in enumerate([A,B]):
        coords=sample['points'][j]
        chip(parent,coords['id'],pin,([214,252] if m else [302,330])[j],
             26.5 if m else [30.,19.][j],
             (['67','65'] if m else ['?', '1439'])[j],
             (red if j else ink),k,0. if m else -.87)
    track=group('Geodesic · '+name,(A[0],A[1],14.5 if m else 9.8),phi,parent)
    track['length_m']=dist
    # A continuous measuring thread only joins two real stops. For two rows,
    # leave air between the dashes; that comparison is not a travelled leg.
    if m:
        body=group('Route · 61300 to 61301',parent=track)
        unit('Lower seam',dist/2,0,0,dist,7.4,1.66,rose,.44,body)
        unit('Top stitch',dist/2,0,1.31,dist,6.2,1.64,red,.51,body)
        for i in range(4,28):
            unit('Tenth of a block',10*i,0,2.92,.553,3.22 if i%5==0 else 1.37,.27,china,.088,body)
        key(body,'scale',[(217,(.00001,1,1)),(250,(1,1,1))])
    else:
        for i in range(3,14):
            o=unit('Compare · dashed',dist*i/16,0,0,3.73,1.69,1.16,ink,.41,track)
            key(o,'scale',[(300+i*2,(.00001,)*3),(306+i*2,(1.,)*3)])
    return parent
