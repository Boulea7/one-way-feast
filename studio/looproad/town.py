"""Cast houses, a working bronze orrery, raised kerbs and enamel signs."""
import numpy as np
from objects import *


def pavement(g,root):
    b=Model()
    b.block(snow,(0,0,-1.05),(1620,1620,2))
    b.finish('Snowfield',parent=root)
    tris = g['paving']
    b=Model()
    for pts in tris:
        v=len(b.v)
        b.v.extend([(x,y,0.) for x,y in pts])
        u,w = pts[1]-pts[0],pts[2]-pts[0]
        b.face(road,(v,v+1,v+2) if u[0]*w[1]>u[1]*w[0] else (v,v+2,v+1))
    for x,y,a in g['dashes']:
        b.block(pack,(x,y,.009),(1.69,.126,.015),a)
    b.finish('Paved OSM ways',parent=root)
    idx=0
    for stop in np.where(np.isnan(g['kerbs'][:,0]))[0]:
        pts=g['kerbs'][idx:stop-1]
        idx=stop+1
        if len(pts)<3: continue
        path('Ploughed kerb',[(x,y,.017) for x,y in pts],pack,.224,root,True,1)
        path('Slush',[(x,y,.155) for x,y in pts],frost,.129,root,True,1)
    b=Model()
    for x,y,a in g['bollards']:
        b.block(iron,(x,y,.41),(.145,.16,.99),a)
        b.block(brass,(x,y,.735),(.156,.18,.28),a)
        b.block(hot,(x,y,.785),(.172,.188,.09),a)
        b.block(white,(x,y,.935),(.17,.17,.071),a)
    b.finish('Roadside reflectors',parent=root)


def lanterns(g,root):
    b=Model()
    standpoints=[]
    for x,y,a in g['lights']:
        if math.hypot(x,y)<33: continue
        h = rng.uniform(4.8,6.6)
        b.disc(iron,x,y,-.08,.269,.87,8,.17)
        b.disc(bronze,x,y,.65,.194,.15,8)
        b.disc(iron,x,y,.70,.092,h-.51,8,.062)
        for u in (1.13,h-.47,h+.11): b.disc(brass,x,y,u,.112,.098,8)
        dx,dy=cos(a),sin(a)
        b.tube(iron,(x,y,h-.61),(x+dx*.52,y+dy*.52,h),.051,6)
        b.tube(bronze,(x,y,h),(x+dx,y+dy,h),.07,7)
        b.disc(brass,x+dx,y+dy,h-.15,.354,.208,10,.117)
        b.disc(hot,x+dx,y+dy,h-.29,.232,.153,10,.32)
        if abs(x)<100 and abs(y)<105: standpoints.append((x+dx,y+dy,h-.5))
    b.finish('Copper street lamps',parent=root)
    for p in standpoints[:19]:
        lamp('Pool on snow',p,'ffae60',3.88,.13,root)


def sign(b,x,y,yaw):
    """A blue disc with three clockwise-spaced counterclockwise arrows."""
    b.disc(iron,x,y,-.10,.102,3.,10)
    b.disc(brass,x,y,.11,.174,.152,10)
    b.disc(bronze,x,y,.27,.136,.68,10,.112)
    def point(u,v,z):
        return (x+u*cos(yaw)-v*sin(yaw),y+u*sin(yaw)+v*cos(yaw),2.51+z)
    b.tube(ink,point(0,0,0),point(0,-.16,0),1.,48)
    b.tube(white,point(0,-.15,0),point(0,-.21,0),.982,48)
    b.tube(blue,point(0,-.21,0),point(0,-.23,0),.903,48)
    for i in range(3):
        base=tau*i/3-.18
        coords = [point(.561*cos(a),-.255,.561*sin(a)) for a in
                  np.linspace(base,base+1.21,10)]
        for p,q in zip(coords,coords[1:]): b.tube(white,p,q,.068,7)
        a=base+1.21
        for w in (.77,.354):
            b.tube(white,coords[-1],point(w*cos(a-.38),-.255,w*sin(a-.38)),.062,7)


def municipal(g,root):
    b=Model()
    sign(b,-16.5,-8.1,-.58)
    sign(b,-50.,-40.,-.36)
    sign(b,18.,-7.,.48)
    sign(b,-88.,94.,1.13)
    sign(b,-27.,-42.,-.84)
    b.finish('Roundabout signs',parent=root)
    b=Model()
    for i in range(112):
        a = tau*i/112
        r = 19.12
        b.block(brass if i%4==0 else bronze,(r*cos(a),r*sin(a),.144),
                ((1.32 if i%4==0 else .62),.146,.205),a)
    for r in (18.1,19.98): b.hoop(brass,(0,0,.125),r,.110,160)
    for i in range(28):
        a=tau*i/28
        p=(18.13*cos(a),18.13*sin(a))
        b.disc(iron,*p,.102,.30,.19,12)
        b.disc(fire,*p,.285,.211,.11,12,.15)
    # A toy Icelandic landscape, contained inside the central brass bezel.
    for _ in range(165):
        t=rng.random()*tau
        r=rng.uniform(6.4,16.42)
        x,y=r*cos(t),r*sin(t)
        w=rng.uniform(.3,1.9)
        h=w*rng.uniform(.56,1.9)
        b.pebble(rng.choice(rock),x,y,-.1,w,h)
        b.pebble(snow,x,y,h*.725,w*.74,h*.304)
    for _ in range(51):
        t=rng.random()*tau
        r=rng.uniform(7,15.36)
        b.fir(r*cos(t),r*sin(t),.29,rng.uniform(2.83,5.09),True)
    b.disc(iron,0,0,-.25,6.5,1.1,80)
    b.disc(brass,0,0,.80,6.58,.20,80)
    b.disc(teal,0,0,.98,6.18,.97,80,5.88)
    for i in range(64):
        a=tau*i/64
        b.block(gold,(6.035*cos(a),6.035*sin(a),1.44),(.36,.096,.82),a,-.255)
    b.disc(bronze,0,0,1.89,6.13,.34,80,6.24)
    b.disc(snow,0,0,2.21,6.18,.29,80,5.84)
    # Enamel lighthouse in the centre. Its break in colour remains legible
    # through the armillary rings during both passes.
    b.disc(iron,0,0,2.46,3.10,.76,40,2.88)
    b.disc(gold,0,0,3.17,2.91,.215,40)
    for i in range(5):
        b.disc((white,red)[i%2],0,0,3.37+1.58*i,2.45-i*.18,1.60,40,2.27-i*.18)
        for j in range(3):
            a=tau*j/3+i*.36
            r=2.375-i*.18
            b.box(iron,(r*cos(a),r*sin(a),4.19+1.58*i),(.19,.57,.91),.08,2,
                  ang=(0,-.106,a))
            b.box(fire,((r+.104)*cos(a),(r+.104)*sin(a),4.19+1.58*i),(.14,.39,.68),.06,2,
                  ang=(0,-.106,a))
    b.disc(bronze,0,0,11.12,1.65,.55,48,2.79)
    b.disc(gold,0,0,11.64,2.88,.19,48)
    b.disc(iron,0,0,11.81,2.75,.21,48)
    for i in range(20):
        a=tau*i/20
        b.disc(brass,2.54*cos(a),2.54*sin(a),11.99,.067,1.06,8)
    b.hoop(brass,(0,0,13.06),2.54,.095,64)
    b.disc(teal,0,0,11.94,1.53,.72,24)
    b.disc(hot,0,0,12.64,1.29,2.22,24)
    for i in range(10):
        a=tau*i/10
        b.disc(iron,1.394*cos(a),1.394*sin(a),12.59,.094,2.37,8)
    for h in [12.71,13.84,14.77]: b.hoop(bronze,(0,0,h),1.42,.089)
    b.disc(brass,0,0,14.91,1.9,.24,40)
    b.disc(teal,0,0,15.14,2.03,1.26,40,.31)
    b.disc(gold,0,0,16.34,.26,1.30,12,.19)
    b.pebble(hot,0,0,17.58,.38,.62,16,True)
    b.finish('Armillary lighthouse',parent=root)
    b=Model()
    for i,t in enumerate(((.91,.2,.46),(-1.11,.26,.76),(.27,.33,.1))):
        b.hoop(brass if i<2 else gold,(0,0,0),10.1+i*.64,.177,112,9,t)
        rot=Euler(t).to_matrix()
        for j in range(4):
            q=tau*j/4+.22*i
            r=10.1+i*.64
            p=rot@Vector((r*cos(q),r*sin(q),0))
            b.pebble(gold,*p,.54,.65,16,True)
            b.pebble(glow if i%2 else hot,*(p+Vector((0,0,.35))),.25,.59,12,True)
    orb=b.finish('Celestial rings',(0,0,10.44),root)
    for f in (1,768):
        orb.rotation_euler.z=f*.007
        key(orb,f,'rotation_euler')
    lamp('Beacon',(0,-1.91,13.86),'ffb851',6.0,.15,root)
    lamp('Copper bounce',(-4,-6,4.9),'ffc268',3.4,.22,root)
    # Smaller physical island at the split.
    b=Model()
    x,y = -114.97,124.14
    b.disc(iron,x,y,-.08,8.3,.32,64)
    b.disc(snow,x,y,.23,7.96,.45,64,7.6)
    b.hoop(brass,(x,y,.43),8.18,.18,64)
    for i in range(12):
        t=tau*i/12
        b.fir(x+5.5*cos(t),y+5.5*sin(t),.44,rng.uniform(2.25,4.6))
    b.fir(x,y,.52,9.67,True)
    for i in range(68):
        a=i*.38
        rad=1.95-i*.021
        b.pebble(hot,x+rad*cos(a),y+rad*sin(a),2.4+i*.105,.107,.21)
    b.finish('Junction miniature',parent=root)


def village(g,root):
    walls=[material('Painted wood %s'%h,h,.51,.05,.016) for h in
           ('773937','29545d','8d5f3b','376583','315259','adc6cf','2d455d')]
    tiles=[iron,red,bronze,teal]
    b=Model()
    for x,y,w,a,n in g['houses']:
        wall=rng.choice(walls)
        tile=rng.choice(tiles)
        h=n*3.2+.8
        c,s=cos(a),sin(a)
        def pos(u,v,z):
            return (x+c*u-s*v,y+s*u+c*v,z)
        def block(m,u,v,z,dim,tilt=0.):
            b.block(m,pos(u,v,z),dim,a,0.,tilt)
        block(wall,0,0,h*.5-.10,(w,w*.73,h+.10))
        block(iron,0,0,.24,(w+.26,w*.73+.28,.51))
        block(wall,0,0,h+.64,(w*.998,w*.35,1.48))
        for k in (-1,1):
            block(tile,0,k*w*.202,h+.066*w,(w*1.11,w*.483,.352),-k*.505)
            block(snow,0,k*w*.218,h+.090*w,(w*1.088,w*.47,.211),-k*.505)
            for floor in range(int(n)):
                for i in range(4):
                    u=(i-1.5)*w*.236
                    z=2.04+floor*3.15
                    light=rng.choice((fire,glass,glass,glass,glow,fire,hot))
                    block(light,u,k*w*.366,z,(1.12,.16,1.45))
                    block(iron,u,k*(w*.366+.094),z,(.089,.091,1.51))
                    block(white,u,k*(w*.366+.031),z-.78,(1.30,.32,.143))
                for i in (-1,1):
                    block(rng.choice((glass,glass,fire)),k*w*.50,i*w*.179,z,(.16,.98,1.48))
            for i in (-1,1):
                block(white,k*(w*.50-.092),i*w*.363,h*.5,(.315,.205,h))
        block(rock[1],w*.263,-.48,h+.18*w,(.89,.69,2.44))
        block(iron,w*.263,-.48,h+.18*w+1.25,(1.1,.91,.245))
        block(snow,w*.263,-.48,h+.18*w+1.44,(1.06,.82,.201))
    b.finish('Snowbound roofs',parent=root)
    b=Model()
    for x,y,h in g['trees']: b.fir(x,y,-.07,h)
    for x,y,r in g['rocks']:
        b.pebble(rng.choice(rock),x,y,-.15,r,r*1.07,6)
        b.pebble(snow,x,y,r*.64,r*.739,r*.36,6)
    b.finish('Firs and boulders',parent=root)
    b=Model()
    for j in range(185):
        a=tau*j/185
        x,y=650*cos(a),650*sin(a)
        h=rng.uniform(46,137)+26*cos(a*11)
        w=rng.uniform(66,155)
        b.disc(rng.choice(rock),x,y,-1,w,h,7,rng.uniform(7,29),False)
        b.disc(pack,x,y,h*.71,w*.48,h*.34,7,6,False)
    b.finish('The high country',parent=root)


def drift(root):
    # Two quiet layers of windblown flakes, visible mostly from the chase
    # camera. Each flake is a real octahedron and inherits optical defocus.
    pearl=material('Falling snow','cfecff',.51,0.,.97)
    for index in range(2):
        b=Model()
        for _ in range(1840):
            x,y,z=rng.uniform(-99,29),rng.uniform(-89,47),rng.uniform(0.,33.)
            w=rng.uniform(.013,.042)
            v=len(b.v)
            b.v.extend(((x-w,y,z),(x,y-w,z),(x+w,y,z),(x,y+w,z),
                        (x,y,z+w*1.34),(x,y,z-w*1.34)))
            for k in range(4):
                b.face(pearl,(v+k,v+(k+1)%4,v+4))
                b.face(pearl,(v+(k+1)%4,v+k,v+5))
        flakes=b.finish('Snow flurry',parent=root)
        for f in (1,480):
            flakes.location=(f*(.024+index*.01),-f*.0041,-f*(.049+index*.011))
            key(flakes,f,'location')
        switch(flakes,1,480)
    b=Model()
    for _ in range(112):
        x,y=rng.uniform(-23,11),rng.uniform(-37.8,-33.19)
        rad=rng.uniform(.06,.30)
        b.pebble(rng.choice((pack,frost,snow)),x,y,-.096,rad,.815*rad,6,True)
    b.finish('Glacial grit',parent=root)
