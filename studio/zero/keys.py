"""An adding machine with 49 double keys. Each key represents two separate restaurant IDs."""
from figures import *
from mathutils import Euler
from supper import seeds,bun,bread,patty,lettuce,cheese,crumb,fried

trim=mat('Anodised steel','491721',.34,metal=.4)
scarlet=mat('Vermilion rubber','C10B1D',.47)
whisper=mat('Tusk white','FFF5DC',.22,coat=.18)
chicken=mat('Tangerine','F57316',.44,grain=(55,.009,.47))


def sandwich(p,q,u,v,z):
    p.oval(u,v,z,.31,.31,.125,bread,28,10)
    p.oval(u,v,z+.078,.371,.346,.079,lettuce,20,9)
    p.oval(u,v,z+.147,.347,.328,.107,patty,32,10)
    q.box(u,v,z+.209,.551,.556,.039,cheese,-.561)
    p.oval(u,v,z+.303,.339,.34,.152,bun,32,11)
    for j in range(15):
        a=j*2.394
        r=sqrt((j+.5)/15)*.266
        p.oval(u+r*cos(a),v+r*sin(a),z+.305+.151*sqrt(1-(r/.34)**2),
               .03,.018,.013,seeds,8,6)


def takeaway(p,q,u,v,z):
    z-=.098
    for i in range(48):
        a=i*tau/48
        b=(i+1)*tau/48
        at=lambda t,r,h:(u+r*cos(t),v+r*sin(t),z+h)
        q.face([at(a,.222,0),at(b,.222,0),at(b,.297,.38),at(a,.297,.38)],
               rouge if (i//4)%2 else white)
    p.drum(u,v,z+.359,.311,.044,milk,32)
    p.drum(u,v,z+.401,.272,.042,oxblood,32)
    for i in range(3):
        a=2*pi*(i/3+.054)
        x,y=cos(a),sin(a)
        p.rod((u+.121*x,v+.121*y,z+.422),(u+.273*x,v+.273*y,z+.735-.095*(i%2)),.039,seeds,9)
        p.oval(u+.281*x,v+.281*y,z+.734-.095*(i%2),.066,.052,.049,seeds,8,5)
        p.oval(u+.155*x,v+.155*y,z+.499,.15,.134,.171,chicken,12,9)
        for j in range(7):
            a=2.399*j
            p.oval(u+.16*x+.101*cos(a),v+.16*y+.1*sin(a),z+.521+.091*cos(j*1.749),
                   .064,.059,.062,crumb if j%2 else chicken,7,5)


def keytop(num,x,y,both,root):
    par=group('Double key %02d'%num,(x,y,.364),parent=root)
    light=butter if both else brass
    group0=group('Pair • '+('M + M' if both else 'M + K'),parent=par)
    for name,w,d,z,height,r,m in [('Spring',1.68,.824,-.416,.522,.32,trim),
            ('Rim',1.958,1.049,.048,.216,.211,light),
            ('Deck',1.897,1.002,.232,.084,.204,navy if both else whisper)]:
        pill(name,0,0,z,w,d,height,r,m,group0,.028)
    p,q=Parts(),Parts()
    for j in (-1,1):
        is_mcd=j==-1 or both
        u=j*.462
        q.drum(u,0,.3,.426,.046,butter if is_mcd else rouge,40)
        q.drum(u,0,.336,.382,.033,deep_red if is_mcd else paper,40)
        (sandwich if is_mcd else takeaway)(p,q,u,0,.464)
    p.make('Menu',parent=group0,smooth=True)
    q.make('Two saucers',parent=group0)
    if both:
        for i in (-1,1):
            unit('Accent',i*.871,0,.3,.039,.501,.027,lamp,.01,par)
    return par


deep_red=mat('Oxblood plate','830D14',.34,coat=.33)


def build(zero):
    root=group('Forty-nine pairs',zero)
    backdrop('Cranberry','AD0021',root,-.39,back=24.)
    softbox(root,.1,.726)
    spotlight('Amber kick',(-9.45,.3,8.31),(-4,0,.31),(1,.71,.48),998,6.,root)
    spotlight('Porcelain',(9.855,.466,8.7),(4,0,.41),(.81,.91,1),1200,6.,root)
    for z,sz,h,paint in [(-.36,.11,.14,redwood),(-.23,.23,.159,brass),(-.1,.12,.294,scarlet),(.162,.0,.115,rouge)]:
        pill('Console',0,0,z,15.666+sz,9.364+sz,h,.64,paint,root,.048)
    for sign in (-1,1):
        for side in (-1,1):
            x,y=7.511*sign,4.382*side
            disc('Fastener',x,y,.258,.104,.042,brass,.016,root,n=32)
            unit('Slot',x,y,.298,.126,.024,.004,flank,.001,root).rotation_euler.z=sign*.396
    p=Parts()
    for row in range(7):
        for col in range(7):
            number=row*7+col+1
            x,y=2.142*(col-3),1.254*(3-row)
            p.slab(lozenge(x,y,2.046,1.157,.261),.276,.018,trim)
            p.slab(lozenge(x,y,2.003,1.107,.244),.293,.01,oxblood)
            pair=keytop(number,x,y,number==25,root)
            if number!=25:
                pop=578+round(hypot(col-3,row-3)*10.49)+col+row
                slide(pair,[(548,(0,0,-.239)),(pop-7,(0,0,-.223)),(pop,(0,0,.211)),
                            (pop+6,(0,0,-.031)),(pop+11,(0,0,.01)),(pop+15,(0,0,0))])
            else:
                slide(pair,[(548,(0,0,.496)),(569,(0,0,.635)),(582,(0,0,-.047)),
                            (591,(0,0,.079)),(604,(0,0,.01)),(637,(0,0,0)),
                            (650,(0,0,.296)),(665,(0,0,.152))])
    p.make('Switch wells',.006,root)


def motion(idx,q):
    # Begin on the only pair with two McDonald's restaurants.
    t=.124*q+.876*smooth((q-.068)/.604)
    u=.911*smooth((q-.211)/.49)+.089*q
    return ((540-4.128*u,-.22+.541*t,1.512-.805*t),3.103+23.51*t,59-5*t,
            -19+19*u,22.1+39.2*t,.472+2.211*t,.013*(1-u))
