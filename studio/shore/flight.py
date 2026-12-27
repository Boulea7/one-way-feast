"""Black-tipped gulls. The near bird banks, glides, then gains height."""
from math import cos, sin, pi, tau, atan2, radians, hypot
from mathutils import Vector as V
from workshop import Batch, key, new, mat, ellipsoid, slab, ribbon, U
from path import gull, curve, blend, clamp, SEA


def flight():
    milk=mat('Feathers · porcelain','fff9e7',.56,.0,.22)
    grey=mat('Feathers · gull grey','baccd4',.46,.0,.17)
    black=mat('Feathers · charred tips','182530',.51,.0,.038)
    orange=mat('Beak','ffab20',.32,.01,.21)
    def bird(name, scale, primary=False):
        bird=new(name)
        bird.scale=(scale,)*3
        b=Batch()
        # Breast and neck stretched out along the line of flight.
        profile=[(-.306,.041,.042,.029),(-.194,.092,.085,.002),
                 (-.043,.129,.106,.0),(.119,.116,.091,.006),
                 (.224,.073,.061,.027),(.32,.064,.062,.078),(.373,.045,.048,.081)]
        b.loft(milk,[[(x,ry*cos(i*tau/12),z+rz*sin(i*tau/12))
                     for i in range(12)] for x,ry,rz,z in profile])
        ellipsoid(b,milk,(.311,0,.083),(.093,.075,.083),12,7)
        b.lathe(orange,(.358,0,.074),[(.0,.036),(.108,.022),(.151,.01)],0,9)
        for q in (-1,1):
            ellipsoid(b,black,(.345,q*.064,.10),(.016,.012,.016),7,5)
            b.tube(orange,(-.19,q*.042,-.038),(-.291,q*.057,-.047),.012,6)
            b.box(orange,(-.305,.058*q,-.049),(.065,.039,.015),.006,1)
        for i in range(-4,5):
            a=i*.121
            b.box(milk,(-.298-.002*abs(i),.038*i,.021),(.319,.047,.018),.022,2,ang=(0,.113,-a))
        b.finish('Streamlined breast and tail',parent=bird)
        wings=[]
        for q in (-1,1):
            b=Batch()
            rows=[]
            for y,fore,aft,z in ((0.,.169,-.175,.0),(.16,.143,-.199,.087),
                                  (.288,.107,-.131,.118),(.431,.144,-.076,.111),(.565,.198,-.005,.064)):
                rows.append([(fore,q*y,z),(.62*fore+.38*aft,q*y,z+.036),(aft,q*y,z-.012)])
            ribbon(b,grey,rows,q<0,True)
            for i in range(8):
                t=i/7
                b.box(milk,(-.11+.117*t,q*(.124+.387*t),.08-.034*t),
                      (.247-.069*t,.077,.021),.034,2,ang=(0.,-.19,-q*.21))
            arm=b.finish('Wing · greater coverts',loc=(0.,q*.058,.04),parent=bird)
            b=Batch()
            rows=[]
            for y,fore,aft,z in ((0.,.198,-.007,.066),(.173,.155,-.043,.011),
                                  (.277,.089,-.101,-.022),(.384,-.013,-.106,-.057),(.51,-.176,-.174,-.096)):
                rows.append([(fore,q*y,z),(.62*fore+.38*aft,q*y,z+.014),(aft,q*y,z-.014)])
            ribbon(b,milk,rows[:3],q<0,True)
            ribbon(b,black,rows[2:],q<0,True)
            for j in range(8):
                t=j/7
                root=V((.116-.071*t,q*(.056+.218*t),.042-.064*t))
                final=V((-.085-.137*t,q*(.126+.397*t),.029-.136*t))
                n=V((.042,q*.026,.003))
                slab(b,grey if j<3 else black,[root-n,(root+final)*.5-n,final,
                        (root+final)*.5+n,root+n])
            tip=b.finish('Wing · black-tipped primaries',loc=(0.,q*.565,0.),parent=arm)
            wings.append((q,arm,tip))
        return bird,wings

    def travel(bird,wings,pos,phase,near=False):
        for f in range(1,289):
            loc=V(pos(f))
            before=V(pos(max(1,f-1)))
            after=V(pos(min(288,f+1)))
            d=after-before
            az=atan2(d.y,d.x)
            pitch=atan2(d.z,hypot(d.x,d.y))
            roll=radians(curve(f,[(75,-10.),(105,24.),(121,13.),(147,-12.),
                                   (166,-5.),(188,6.),(209,-14.),(226,5.),(240,-9.),
                                   (256,-31.),(276,-9.)])) if near else .13*sin(f*.071+phase)
            flap=blend((121-f)/8.)+blend((f-205)/7.)*(1.-blend((f-226)/7.))+blend((f-242)/8.) if near else .61
            t=f*.66+phase
            # Weight transfer lifts the torso slightly after each downstroke.
            lift=-.026*flap*sin(t-.52)
            bird.location=loc+V((0.,0.,lift))
            bird.rotation_euler=(roll,-pitch+.031*flap*cos(t),az)
            key(bird,f,'location','rotation_euler')
            for q,arm,tip in wings:
                arm.rotation_euler.x=q*(.067+.13*sin(f*.095+phase)*.28+flap*.41*sin(t))
                tip.rotation_euler.x=q*(.107+flap*.34*sin(t-1.04))
                tip.rotation_euler.y=.09*flap*cos(t)
                key(arm,f,'rotation_euler')
                key(tip,f,'rotation_euler')

    travel(*bird('Whitecap · lead gull',1.,True),gull,.45,True)
    for i,(x,y,z,vx,vy) in enumerate([
          (153.,-59.,-5.11,.38,-.17),(159.,-55.,-6.02,.39,-.172),
          (156.,-51.,-5.73,.42,-.14),(179.,-81.,-4.36,.45,.197),
          (182.,-87.,-3.61,.42,.191),(184.,-82.,-4.18,.47,.195)]):
        # The second group crosses the solar path as the foreground bird rises.
        def arc(f):
            return (x+vx*(f-205),y+vy*(f-205),z+1.21*sin(f*.025+i))
        travel(*bird('Whitecap · offshore flight %02d'%i,U(.69,.92)),arc,i*1.46)
