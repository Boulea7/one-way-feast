"""An invented fluted island relief, pocket beach and sea stacks, no DEM."""
from math import pi, sin, cos, floor, exp, tau, sqrt, hypot
from random import Random
from path import road, heading, SEA, clamp, blend, curve

# Monotone arc-length-to-x table for both outer edges of the road.
edges={}
for side in (-1,1):
    xs=[]; ys=[]
    for i in range(-600,3801):
        x,y,_=road(i*.05,4.*side)
        xs.append(x); ys.append(y)
    edges[side]=xs,ys


def edge(x,side):
    from bisect import bisect_left
    xs,ys=edges[side]
    j=bisect_left(xs,x)
    if j==0: return ys[0]
    if j==len(xs): return ys[-1]
    return ys[j-1]+(ys[j]-ys[j-1])*(x-xs[j-1])/(xs[j]-xs[j-1])


def shoreline(x):
    """Wet sand line. Positive depth samples lie in the ocean."""
    a = curve(x,[(-120,-12),(-36,-26),(-5,-23),(19,-16),
                 (37,-19),(56,-23.8),(72,-19.75),(93,-7.2),(115,-13.6),
                 (142,1.6),(172,-16.7),(193,-5.6),(222,6.2),(280,32.)])
    return min(a+1.21*sin(.241*x)+.74*sin(.494*x+.22)+.26*sin(1.7*x),edge(x,-1)-6.8)


def terrain(x,y):
    left,right=edge(x,1), edge(x,-1)
    if y>=left:
        d = y-left
        # Eroded fins sweeping from spurs out towards the viewer.
        offset = x+.18*d+1.7*sin(.15*x+.124*d)+.58*sin(.44*x-.17*d)
        spine = (.5+.5*cos(offset*.577))**.62
        groove = (.5+.5*sin(offset*1.88+.22*d))**.85
        coarse = 5*sin(x*.126+.38)+8*sin(x*.071-2.5)+3*cos(.283*x)
        height = 20+coarse+4.*spine+1.5*groove
        threshold = .94+1.87*(.5+.5*sin(.185*x))**3
        lift = max(0.,d-threshold)
        slope = 1.02+1.05*spine+.32*groove
        h = (.15+lift*slope) * (1-.31*blend((d-11)/25))
        z = height*(1-exp(-max(0.,h/height)**1.54))
        ripple=(sin(.62*x-1.8*d)*.37+.15*sin(1.8*x+.81*d)
                +.27*cos(1.65*x+1.12*d)+.15*cos(4.37*x-.51*d))
        return -.09+.24*blend(d/2)+z+ripple*blend(d/5)
    if y>right: return -.099
    d = right-y
    w = right-shoreline(x)
    # A steep notch under the rail, then a sand shelf at the foot of the bluff.
    crest = 1.07+.86*(.5+.5*sin(.44*x))
    beach = min(w*.43,6.4+3.8*sin(.138*x-1.57)+1.23*sin(.47*x))
    run=max(.9,w-crest-beach)
    slope=blend((d-crest)/run)
    cut=(.53*sin(1.45*x+.78*d)+.24*sin(2.24*x-.57*d)+.56*sin(.48*x+1.3*d))
    cliff=(-.095-.12*blend(d/3))*(1-slope)+(SEA+.131*(w-d))*slope
    return cliff + cut*4*slope*(1-slope) + .11*sin(x*.67+d)*slope*blend((w-d)/3)


# x, y, nominal horizontal radii, height above mean water level
STACKS=[
    (57.,-62.,6.5,4.6,21.7),(51.,-61.,4.5,3.5,13.6),
    (64.,-60.,4.4,3.1,10.2),(44.,-65.,2.5,2.3,7.1),
    (94.,-37.,2.2,1.52,2.1),(100.,-41.3,1.4,1.9,1.73),
    (114.,-28.7,3.7,2.6,6.4),(119.,-27.,1.5,2.2,3.15),
    (131.5,-51.6,4.72,3.97,7.7),(137.,-52.8,3.4,2.6,4.1),
    (142.,-50.74,1.37,1.25,1.51),(124.,-48.,1.3,1.1,1.39),
    (138.,-36.54,1.88,1.6,2.32),(145.,-36.,1.11,1.4,1.52),
]


def island():
    from workshop import Batch, mat, palette, key, pick, U, ellipsoid, Graph, slab
    basalt=palette('Salted basalt','564040 474046 594142 524644 46343b 322931 665049',
                   grain=2.8,dis=.124,rough=.63)
    green=palette('Velvet ridge','386835 617832 678441 4f742f 395f3c 294e3f 748836',
                   grain=4.8,dis=.074,rough=.71)
    amber=palette('Ochre soil','c98449 915132 a66336',grain=8.1,dis=.05,rough=.68)
    gravel=palette('Sandstone','dfa567 b57e50 c88854', grain=16., dis=.018)
    sand=mat('Coral sand','ffdb90',.67,grain=33,dis=.012,tone='c5864f')
    g=Graph(sand)
    xyz=g.node('NewGeometry').outputs['Position']
    z=g.math('SUBTRACT',g.xyz(xyz),SEA)
    broad=g.noise(g.vec('MULTIPLY',xyz,(.68,1.38,2.)),1.4,3.)
    wet=g.scalar(g.math('ADD',z,g.math('MULTIPLY',broad,.29)),.26,.53,1.,0.)
    base=g.p['Base Color'].links[0].from_socket
    g.link(g.mix(base,'be8452',wet),g.p['Base Color'])
    g.link(g.scalar(wet,0.,1.,.74,.26),g.p['Roughness'])
    g.layout()
    # Use a single continuous strip from water to the inland face.
    b=Batch()
    def surface(x, y):
        h=terrain(x,y)
        return (x,y,h)

    def grid(x0,x1,count,samples,generator,colorfn):
        rows=[]
        for i in range(count+1):
            x=x0+(x1-x0)*i/count
            row=[]
            for j in range(samples+1):
                # Break the straight draw of the facets without changing the join.
                u=(j+U(-.27,.27) if 0<j<samples else j)/samples
                xp=x+U(-.19,.19)*(x1-x0)/count if 0<i<count else x
                y=generator(xp,u)
                row.append(surface(xp,y))
            rows.append(row)
        for i,row in enumerate(rows):
            start=len(b.v)
            b.v.extend(row)
            if not i: continue
            for j in range(samples):
                a=start+j
                vs=(a-(samples+1),a,a+1,a-samples)
                x,y,z=b.v[a]
                dx,dy,dz=(c-d for c,d in zip(b.v[vs[2]],b.v[vs[1]]))
                m,smooth=colorfn(x,y,z,dz/(abs(dy)+.0001))
                if smooth:
                    b.face(m,vs,True)
                else:
                    i0,i1,i2,i3=vs
                    if U(0.,1.)>.5: i0,i1,i2,i3=i1,i2,i3,i0
                    b.face(m,(i0,i1,i2))
                    b.face(m,(i2,i3,i0))

    def cliff(x,y,z,slope):
        if abs(slope)<.91 and z>.46: return green[int(2.3+1.87*cos(.17*x+.07*y)+U(0,2))],False
        if z<.17: return pick(green),False
        a=abs(slope)
        if a<1.4 and sin(.53*x+.41*y)>.28: return pick(green),False
        if a>1.3 and sin(.25*x+z+U(-.32,.32))>.78: return pick(amber[1:]),False
        return basalt[int(2.3+1.5*sin(.69*x+1.06*z)+U(0,2))],False

    def ledge(x,y,z,slope):
        if z<SEA+1.15 and slope<.56: return sand,True
        if z>-.31 and slope<.62:
            return (pick(amber),True) if edge(x,-1)-y<.85 else (pick(green),False)
        if slope<.82 and z>SEA+1.5: return pick(green),False
        return pick(basalt),False

    def terrace(x,t):
        y0=shoreline(x)-5.
        return y0+(edge(x,-1)+.45-y0)*t

    grid(-26.,214.,479,47,terrace,ledge)
    grid(-26.,214.,423,59,lambda x,t:edge(x,1)-.47+43.*t**1.36,cliff)
    grid(-26.,181.,242,10,lambda x,t: edge(x,-1)+.22+(edge(x,1)-edge(x,-1)-.44)*t,
         lambda *a:(amber[1],True))
    b.finish('The pocket beach, wet sand and fluted rock')

    b=Batch()
    # Further layers of steep green blades, with a ragged line against the sky.
    for ridx in range(3):
        origin_y=40.+ridx*42.
        for i in range(180):
            x=72.+1.3*i
            y=origin_y+sin(x*.143)*3.4
            height=23.+9*ridx+14*sin(.09*x+ridx)+6*cos(.64*x-2*ridx)+3.2*sin(1.24*x)
            if x>179: y-=52*blend((x-179)/47)
            rings=[]
            for j in range(7):
                u=j/6
                r=(1.12-u)**.74
                rings.append([(x+U(-.26,.26)+sin(k*tau/8)*r*9+6.*u**2,
                               y+cos(k*tau/8)*r*29+U(-.5,.5),
                               SEA+height*u+U(-.9,.9)) for k in range(7,-1,-1)])
            b.loft(pick(green),rings,False)
    b.finish('Rain-cut ridgelines')

    def stone(b,x,y,z,rx,ry,h,mats,cap=False,steps=7):
        phi=U(0.,tau)
        sh=U(-.56,.56)
        tilt=U(-.21,.19)
        jitter=[U(.74,1.2) for k in range(steps)]
        rows=[]
        for j,(w,r) in enumerate(((-.41,.89),(.24,1.),(.77,.76),(.99,.54))):
            row=[]
            for k in range(steps):
                t=phi+k*tau/steps
                v=jitter[k]*r*U(.91,1.1)
                row.append((x+rx*(v*cos(t)+w*sh),y+ry*v*sin(t),
                            z+h*(w+tilt*cos(t)+U(-.081,.081))))
            rows.append(row)
        b.loft(pick(mats),rows,False)
        if cap:
            b.loft(pick(green),[[(x,y,z-.07) for x,y,z in rows[-1]],
                   [(x,y,z+.18) for x,y,z in rows[-1]]],False)

    b=Batch()
    for x,y,rx,ry,h in STACKS:
        stone(b,x,y,SEA-.10,rx*.78,ry*.83,h,basalt,h>11.,9)
        for i in range(16):
            t=U(0.,tau)
            s=U(.46,1.)
            size=(1.3-s)*U(.29,.73)
            height=h*(1.11-s)*U(.51,1.21)
            stone(b,x+rx*s*cos(t),y+ry*s*sin(t),SEA-.06,
                  rx*size,ry*size,height,basalt,height>7.)
        for i in range(23):
            t=U(0,tau)
            s=U(.86,1.53)
            k=U(.11,.69)
            stone(b,x+rx*s*cos(t),y+ry*s*sin(t),SEA-.12,k,k*.78,U(.36,.8),basalt)
    b.finish('Lava stacks · leeward channel')

    b=Batch()
    for i in range(1520):
        x=U(-12.,179.)
        y=shoreline(x)+U(-1.8,2.1)
        if sin(.252*x+1.8)<0. and U(0.,1.)<.86: continue
        z=terrain(x,y)-.028
        r=U(.011,.46)**1.33
        stone(b,x,y,z,r,r*.82,r*U(.5,1.61),basalt if r>.16 else gravel,steps=5)
    for i in range(490):
        side=pick((-1,1))
        x=U(-13.,83.)
        d=U(.09,1.78)
        y=edge(x,side)+side*d
        r=U(.034,min(.52,d*.9))
        stone(b,x,y,terrain(x,y)-r*.17,r,r*.86,r*U(.37,1.53),pick((basalt,gravel)),steps=5)
    b.finish('Scree and sand pearls')
