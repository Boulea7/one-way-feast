"""Two Yucatán street sets. They share a scale but do not claim exact elevations."""
from math import cos, pi, sin, sqrt, tau, radians
from random import Random

from craft import (Parts, disc, group, key, lines, ring, typeface, unit)
from paints import (banana, bone, brass, brick, calica, china, curb, ebony, glass,
                    glass2, gold, ink, lamp, mango, moss, oak, paper, paper_leaves, peach,
                    petals, pine, plaster, red, road, rose, ruby, teal, terracotta, tile,
                    turq, walnut, white_light)
from paints import pavers
from mercado import make_market, make_garland, make_pinata

R = Random(65476)
U, pick = R.uniform, R.choice


def plant(boxes, leaves, x,y,z, scale=1., flowers=False):
    """Hand-cut variegated leaves with a ridge down the centre."""
    r=scale
    boxes.drum(x,y,z,.125*r,.36*r,terracotta,24,.218*r)
    boxes.drum(x,y,z+.31*r,.236*r,.078*r,calica,24)
    boxes.drum(x,y,z+.255*r,.212*r,.025*r,china,24)
    boxes.drum(x,y,z+.376*r,.202*r,.019*r,walnut,24)
    for i in range(17):
        theta=i*2.39996
        u,v = cos(theta),sin(theta)
        h = (.5+U(.1,.37)-.027*i)*r
        d = (.056+.026*i)*r
        dx,dy = -v*.07*r,u*.07*r
        m,s=pick(paper_leaves),pick(paper_leaves)
        a=x,y,z+.38*r
        b=x+u*d*.51,y+v*d*.51,z+.38*r+.67*h
        f=x+u*d,y+v*d,z+.38*r+h
        for sign,paint in ((-1,m),(1,s)):
            e=b[0]+sign*dx,b[1]+sign*dy,b[2]-.044*r
            leaves.face([a,b,e],paint)
            leaves.face([b,f,e],paint)
        if flowers and i%3==0:
            leaves.oval(*f,.058*r,.061*r,.052*r,pick(petals),7,5)


def palm(x,y,z,h,parent):
    trunk,leaves=Parts(),Parts()
    direction=U(0,tau)
    def point(t):
        return x+cos(direction)*h*t*t*.09,y+sin(direction)*h*t*t*.09,z+t*h
    n = int(h/.165)
    for i in range(n):
        a=i/n
        trunk.rod(point(a),point(a+1.02/n),(.21-a*.052),pick([oak,walnut,calica]),14, .19-a*.055)
    x,y,z=point(1)
    for j in range(22):
        t = 2.4*j
        rad=U(1.6,2.65)*min(1.,h/5)
        tilt = .75-j*.074
        u,v = cos(t),sin(t)
        a,b=pick(paper_leaves),pick(paper_leaves)
        def spine(d):
            return x+rad*d*u,y+rad*d*v,z+rad*(d*tilt+d*(1-d)*1.12)
        for k in range(13):
            q=k/13
            leaves.rod(spine(q), spine(q+1/13),.022,pine,6)
            for s in (-1,1):
                w = .09+.33*sin(pi*q)
                l,r = spine(q),spine(q+.071)
                offset = .127*(1-q*.7)
                e=spine(q+offset)
                tip=(e[0]-v*w*s,e[1]+u*w*s,e[2]-.7*w)
                e2=spine(q+offset+.067)
                outside = (e2[0]-v*w*s*.9,e2[1]+u*w*s*.9,e2[2]-.67*w)
                leaves.face([l,r,outside,tip],a if s==1 else b)
    trunk.make('Palmera  ·  trunk',.004,parent)
    leaves.make('Palmera  ·  cut fronds',parent=parent)


def arch(wall,x,y,z,width,height,trim,frame):
    """Round arch with individually set stone voussoirs."""
    r = width/2
    sill = z+height-r
    n = 14
    for k in range(n):
        a,b = pi*k/n,pi*(k+1)/n
        R = r+(.167 if k in (6,7) else .123)
        def at(t,length,d):
            return x+cos(t)*length,y+d,sill+sin(t)*length
        wall.shell([at(a,r,-.045),at(a,R,-.045),at(b,R,-.045),at(b,r,-.045)],
                   [at(a,r,-.173),at(a,R,-.173),at(b,R,-.173),at(b,r,-.173)],trim)
        wall.face([(x,y-.04,sill),at(a,r,-.04),at(b,r,-.04)],glass)
    for i in (-1,1):
        wall.box(x+(r+.06)*i,y-.11,z,.12,.14,height-r,trim)
        wall.box(x+(r+.06)*i,y-.12,sill-.04,.19,.205,.12,frame)
    for i in range(1,6):
        a=pi*i/6
        wall.rod((x,y-.09,sill),(x+cos(a)*r,y-.09,sill+sin(a)*r),.025,trim)
    wall.box(x,y-.06,z,width,.1,height-r,glass)
    wall.box(x,y-.148,sill-.05,width,.08,.08,frame)
    for k in range(2):
        cx=x+(-.5+k)*r
        wall.box(cx,y-.158,z+.008,r-.021,.12,height-r-.06,frame)
        for j in range(8):
            wall.box(cx,y-.232,z+.32+(height-r-.54)/8*j,r-.15,.058,.073,teal)


def street_plate(parent,x,z,number):
    o=group('Azulejo  ·  calle '+number,(x,-.30,z),parent=parent)
    o.scale=(.87,)*3
    unit('Cobalt rim',0,0,-.48,1.26,.108,.96,tile,.04,o)
    unit('Glazed tile',0,-.065,-.445,1.18,.045,.89,china,.018,o)
    for dx in (-.53,.53):
        for sz in (-.34,.34):
            o2=disc('Enamel dot',dx,-.099,sz,.039,.018,tile,.005,o,18)
            o2.rotation_euler.x=pi/2
    typeface('CALLE',(0,-.117,.251),.249,tile,o,'ticket',.006)
    typeface(number,(0,-.104,-.125),.743,tile,o,'display',.009)
    return o


def fascia(parent,name,x,y,z,w,h,letter,paint):
    unit('Painted panel · '+name,x,y,z-h*.5,w,.19,h,paint,.047,parent)
    typeface(name,(x,y-.136,z),letter,china,parent,'sign',.017)


def awning(parent,x,y,z,w,depth,pigment,n):
    c=Parts()
    for i in range(n):
        m=pigment if i%2==0 else china
        size=w/n
        a=x-w/2+size*i
        b=a+size
        cut=.35*depth
        c.shell([(a,y,z),(a,y-depth,z-cut),(b,y-depth,z-cut),(b,y,z)],
                [(a,y,z+.046),(a,y-depth,z-cut+.046),(b,y-depth,z-cut+.046),(b,y,z+.046)],m)
        base=z-cut-.12
        c.box((a+b)/2,y-depth,base,size,.048,.14,m)
        shape=[(a+size*.5+cos(pi+i*pi/12)*size*.5,base+sin(pi+i*pi/12)*.095) for i in range(13)]
        c.shell([(u,y-depth+.011,v) for u,v in shape],[(u,y-depth-.022,v) for u,v in shape],m)
    for dx in (-.49*w,.49*w):
        c.rod((x+dx,y,z-.84),(x+dx,y-depth,z-cut),.034,brass)
        c.rod((x+dx,y,z),(x+dx,y-depth,z-cut),.034,walnut)
    c.make('Scalloped canvas',.006,parent)


def facade(parent,x,w,m,h=7.6,portico=False):
    house=Parts()
    house.box(x,4,-.3,w,8,h+.3,m)
    for zz,o,d,paint in [(0,.1,.42,calica),(.42,.14,.09,bone),(h-.51,.09,.12,bone),
                           (h-.31,.21,.15,plaster),(h-.12,.27,.12,bone)]:
        house.box(x,2.9-o,zz,w+.008,6,d,paint)
    for dx in (-w/2+.25,w/2-.25):
        house.box(x+dx,-.1,0,.45,.23,h-.31,bone)
        house.box(x+dx,-.16,0,.54,.30,.61,calica)
        for zz in [.57,h-.67]:
            house.box(x+dx,-.17,zz,.65,.33,.12,plaster)
    if portico:
        for d in [-1,0,1]:
            side=x+d*(w-1.)/3
            arch(house,side,-.003,0,w/3-.68,3.16,plaster,teal)
    if h > 6.4:
        for i in range(3):
            v=x+(i-1)*(w-1.)/3
            arch(house,v,-.002,h-3.12,1.44,2.35,plaster,teal if i%2 else turq)
            house.box(v,-.36,h-3.33,1.96,.81,.214,plaster)
            house.box(v,-.41,h-3.41,2.03,.84,.084,calica)
            for d in range(13):
                house.box(v-.9+d*.15,-.724,h-3.12,.031,.028,.76,ebony)
            for d in (0,.19,.76):
                house.box(v,-.726,h-3.12+d,1.91,.047,.04,ebony)
            for d in (-.92,.92):
                house.box(v+d,-.423,h-2.36,.045,.59,.04,ebony)
    house.make('Plastered house',.012,parent)


def restaurant(parent,late):
    """The branch ID comes from the delivery directory, not an inferred address."""
    house=Parts()
    paint=red if not late else china
    for i in range(13):
        x=(i-6)*.57
        house.box(x,-.112,0,.573,.27,3.91,paint if i%2 else red)
    house.box(0,-.265,.055,6.13,.15,2.94,ebony)
    for i in range(6):
        x=i-2.5
        house.box(x,-.36,.12,.946,.076,2.66,glass if i in (0,2,3,4) else glass2)
        if i not in (2,3):
            house.box(x,-.417,.04,.98,.06,.68,walnut)
            for off in range(5):
                house.box(x-.415+off*.21,-.462,.061,.042,.046,.622,oak)
            for z in (.9,2.19):
                house.box(x,-.402,z,.96,.047,.035,brass)
        else:
            xx = (-.135 if i==2 else .135)
            house.rod((xx,-.49,.86),(xx,-.49,1.71),.034,brass,24)
            for zz in (.88,1.66):
                house.rod((xx,-.49,zz),(xx,-.34,zz),.033,brass)
    for x in (-3.425,3.425):
        for i in range(7):
            house.box(x+(i-3)*.092,-.286,0,.044,.068,2.9,china if late else rose)
    house.box(0,-.4,2.809,7.74,.68,.195,ink)
    house.box(0,-.422,3.793,7.82,.72,.119,red)
    house.box(0,-.462,3.001,7.73,.465,.82,ink if late else red)
    for sign in (-1,1):
        for j in range(3):
            house.box(sign*(3.5-j*.284),-.72,3.01,.129,.056,.78,red if late else china)
    house.box(0,-.64,2.788,6.42,.18,.038,lamp)
    for x in (-.135,.135):
        house.rod((x,-.49,1.314),(x,-.55,1.314),.054,brass,18)
    house.make('Crimson lacquer and glass',.012,parent)
    logo = typeface('KFC',(0,-.764,3.43),1.06,white_light,parent,'display',.046,
                    name='Counter lettering')
    logo.data.shear=.18
    if not late:
        typeface('476',(2.19,-.752,3.423),.344,china,parent,'ticket',.01)
    for x in (-1.95,1.95):
        board='RED' if x<0 else 'GOLD'
        unit('Window card '+board,x,-.439,1.263,.77,.054,.505,red if x<0 else gold,.02,parent)
        typeface('POLLO' if x<0 else 'CRUJIENTE',(x,-.473,1.523),.201,
                 china if x<0 else ink,parent,'sign',.004)
    awning(parent,0,-.6,2.807,6.49,1.06,red if not late else ink,17)
    unit('Blade brackets',-3.59,-.94,4.5,.082,1.62,.125,ebony,.024,parent)
    unit('Blade brackets',-3.59,-.94,3.97,.082,1.62,.115,ebony,.023,parent)
    unit('Blade',-3.59,-1.2,3.774,.223,1.186,1.04,red,.039,parent)
    for sign in (-1,1):
        logo=typeface('KFC',(-3.59+.143*sign,-1.216,4.307),.461,china,parent,'display',.023,
                      (pi/2,0,sign*pi/2))
        logo.data.shear=.17


def gaslights(parent,x):
    p = Parts()
    for z,r,h,m in [(0,.184,.5,ebony),(.1,.218,.069,brass),(.46,.197,.076,brass),
                    (.534,.093,3.3,ebony),(3.49,.175,.068,brass),(3.72,.145,.22,ebony)]:
        p.drum(x,-3.4,z,r,h,m,24)
    for s in (-1,1):
        dx=x+s*.40
        p.rod((x,-3.4,3.53),(dx,-3.4,3.91),.058,ebony)
        p.drum(dx,-3.4,3.92,.164,.605,lamp,6,.244)
        p.drum(dx,-3.4,4.52,.314,.19,ebony,6,.06)
        p.drum(dx,-3.4,4.68,.059,.12,brass,12)
        for k in range(6):
            u,v=cos(k*pi/3),sin(k*pi/3)
            p.rod((dx+u*.17,-3.4+v*.17,3.92),(dx+u*.25,-3.4+v*.25,4.53),.018,ebony)
    p.make('Twin gaslights',.007,parent)



def cart_street(parent,late):
    area=Parts()
    leaves=Parts()
    unit('Paved road',0,-6,-.68,47,20,.52,road,.08,parent)
    unit('Mortar',0,-1.85,-.24,47,3.84,.18,brick,.01,parent)
    p=Parts()
    for j in range(7):
        for i in range(-27,28):
            xx=i*.78+(.39 if j%2 else 0)
            p.box(xx,-.256-j*.51,-.065,.768,.501,.065,pick(pavers))
    for i in range(-24,25):
        p.box(i*.96,-3.718,-.175,.945,.258,.178,curb if i%4 else gold)
    p.make('Staggered limestone and kerb',.008,parent)
    for x in (-17,-13,-9,-5,-1,3,7,11,15):
        area.box(x,-7.3,-.158,1.85,.095,.012,bone)
    for i in range(8):
        area.box(5.64,-4.3-i*.77,-.157,2.88,.381,.012,plaster)
    for x in (-10.6,10.8):
        gaslights(parent,x)
    for x in (-7.31,-3.06,3.14,8.88):
        plant(area,leaves,x,-.82,0,U(1.06,1.4),True)
    if late:
        for x in (4.63,7.63):
            for j in range(3):
                plant(area,leaves,x+j*.77,-1.6,0,.82,True)
    for x in (-10.2,-6.2,-2.23,2.27,6.18,9.72):
        for off in (-.52,0,.52):
            if late and abs(x)<3:
                continue
            plant(area,leaves,x+off,-.5,4.1 if abs(x)<3 else 4.38,.66,True)
    for x in (-12.68,-9.13,-3.85,3.52,8.39,12.68):
        area.drum(x,-3.41,0,.104,.67,ebony,16,.089)
        area.drum(x,-3.41,.51,.106,.099,gold,16)
        area.drum(x,-3.41,.67,.094,.045,brass,16)
    area.make('Handrails and planters',.004,parent)
    leaves.make('Street flowers',parent=parent)
    for x,y,h in [(-13.81,-1.01,5.88),(12.4,-2.26,6.32),(7.41,4.47,9.41),
                  (-5.6,5.5,9.54),(16.,.63,6.5)]:
        palm(x,y,0,h,parent)
    if not late:
        basket=make_market('Puesto de fruta',1,fixed_needle=False)
        basket.parent,basket.location=parent,(-5.63,-2.22,0)
        basket.rotation_euler.z=.089
        hand=Parts()
        hand.rod((0,0,-.034),(0,0,.121),.014,red,15,.002)
        hand=hand.make('Scale  ·  four clicks',parent=basket)
        hand.location=.845,-.388,1.178
        marks=[(-2,-1.83),(1,-.87),(4,-1.),(10,-1.),(13,-.32),(17,-.43),
               (22,-.43),(25,.28),(29,.17),(34,.17),(37,.92),(41,.69),(46,.765),(51,.744)]
        key(hand,'rotation_euler',[(f,(0,v,0)) for f,v in marks])
        for j,(x,y,z,size,ang) in enumerate([(-4.25,-2.1,4.23,1.03,-.10),(-6.01,-2.,4.32,.85,.6),
                                             (-7.31,-1.86,4.12,.88,.2),(6.53,-1.75,3.64,.94,-.18),
                                             (8.04,-2.11,3.94,.96,-.1)]):
            star = make_pinata(f'Piñata de siete picos  ·  {j+1:02}',j)
            star.parent,star.location=parent,(x,y,z)
            star.scale = (size,)*3
            lines('Cantilever',[[(x,y,4.585),(x,.03,4.585)],[(x,-1.49,4.585),(x,-.14,4.157)]],ebony,.022,parent)
            lines('Cotton cord',[[(x,y,z),(x,y,4.585)]],oak,.008,parent)
            key(star,'rotation_euler',[(f,(.05*sin(j+.10*f),.103*cos(j*1.65+.086*f),
                                               ang+.32*sin(j+.054*f))) for f in range(-6,156,5)])
    else:
        cart=make_market('Jugos',0)
        cart.parent,cart.location=parent,(7.85,-1.99,0)
        cart.rotation_euler.z=-.17
    for i in range(2):
        g = make_garland('Papel picado  '+str(i+1),11.67,i+2*int(late))
        g.location=(-5.835+11.67*i,-3.464,6.74)
        g.parent=parent
        g.rotation_euler.z=0.
        key(g,'rotation_euler',[(f,(.111*sin(i+f*.073),0,0.))
                                for f in range(-9,220,9)])
    for x in (-11.67,0.,11.67):
        back=5.97 if late and x==0 else 7.
        lines('Overhead support',[[(x,.04,back),(x,-3.462,6.74),(x,-16.8,9.7)]],ebony,.019,parent)


def build(late):
    parent=group('Calle 67' if late else 'Calle 65', (90.*late,0.,0.))
    facade(parent,-17.,9.,mango,8.4,True)
    facade(parent,-8.4,8.2,peach if late else mango,7.5,True)
    facade(parent,0,8.6,plaster if not late else banana,7.22 if not late else 5.36)
    facade(parent,8.4,8.2,turq if late else peach,7.5,True)
    facade(parent,17.,9.,plaster,7.37,True)
    restaurant(parent,late)
    street_plate(parent,4.645,3.605 if not late else 3.661,'67' if late else '65')
    if late:
        fascia(parent,'MERCADO',-8.34,-.158,3.58,6.98,.71,.72,teal)
        awning(parent,-8.28,-.21,3.18,7.25,1.27,red,15)
        awning(parent,8.81,-.21,3.14,6.19,1.2,mango,17)
        unit('Parapet',0,.099,5.297,3.93,.47,.71,mango,.067,parent)
        unit('Capping',0,.07,5.948,4.18,.61,.159,plaster,.044,parent)
        for i in range(4):
            x=-1.16+i*.77
            unit('Diamond',x,-.225,5.423,.243,.12,.243,calica,.028,parent).rotation_euler.y=pi/4
        typeface('CENTRO',(0,-.264,4.477),.644,teal,parent,'sign',.038)
    else:
        fascia(parent,'PIÑATAS',-8.73,-.212,3.686,5.76,.751,.714,teal)
        awning(parent,-8.82,-.15,3.17,6.42,1.14,turq,15)
        awning(parent,8.80,-.22,3.05,6.17,1.12,terracotta,15)
        fascia(parent,'FLORES',8.64,-.213,3.64,5.58,.69,.68,ruby)
    cart_street(parent,late)
    return parent
