"""Ticker tape into tarmac, guardrail, surfboard and four-wheel kinematics."""
from math import sin, cos, atan2, hypot, sqrt, pi, tau, radians
from mathutils import Vector as V
from vehicle import build_car, Batch, paint, color
from path import WIDTH, AXLE, LANE, heading, car, road, curvature, move, blend
from workshop import key, Graph, mat, palette, lamp, slab, ribbon, ellipsoid, U, pick


def highway():
    b = Batch()
    ivory = mat('Rag paper', 'fff7e6', .64, grain=59, dis=.0022, tone='f4e8cd')
    pulp = mat('Cut fibres','c99958',.63, grain=37,dis=.004)
    under = mat('Under the roll','5c4534')
    red = mat('Tomato ink','db0007',.44,.08)
    yellow = mat('Egg yolk ink','ffbc0d',.41,.1)
    pearl = mat('Shoulder paint','fff0cf',.52)
    asphalt = mat('Crushed volcanic glass','606467',.69,grain=34,dis=.009,tone='2d3540')
    g=Graph(asphalt)
    xyz = g.node('TexCoord').outputs['Object']
    varied=g.noise(g.vec('MULTIPLY',xyz,(.46,3.15,1.)),1.75,3.5)
    basetone = g.p['Base Color'].links[0].from_socket
    g.link(g.mix(basetone,g.ramp(varied,[(.164,'20252d'),(.71,'61635e')]),.24),g.p['Base Color'])
    g.layout()

    def band(m, a, c, v, w, h, step=.31):
        n=max(1,round((c-a)/step))
        rows=[[road(a+(c-a)*i/n,q,h) for q in (v-w/2,v+w/2)] for i in range(n+1)]
        ribbon(b,m,rows,True)

    # Perforations are actual die cuts on both sides. Visible centreline and ink
    # dimensions match the previous shot in the paper city.
    begin=-20.
    stop=11.
    end=190.
    half = WIDTH*.5
    margin = WIDTH*.027
    hole = WIDTH*.0175/2
    stride = WIDTH*.0625
    band(under,begin,stop,0.,WIDTH,-.068)
    band(ivory,begin,stop,0.,WIDTH-2*(margin+hole),0.)
    for side in (-1,1):
        v = side*(half-margin)
        for j in range(round((stop-begin)/stride)):
            x = begin + j*stride
            xc=x+.5*stride
            # Clip each half-margin with the curve of the punching die.
            for q in (-1,1):
                edge=v+q*(margin if q==side else hole)
                rows=[]
                for k in range(13):
                    t=pi*k/12
                    xx=xc-hole*cos(t)
                    rows.append([road(xx,v+q*hole*sin(t)),road(xx,edge)])
                ribbon(b,ivory,rows,q>0)
            for a,c in ((x,xc-hole),(xc+hole,x+stride)):
                band(ivory,a,c,v+side*(margin-hole)*.5,margin+hole,0.)
        band(red if side==1 else yellow,begin,stop,side*(half-.0585*WIDTH),.0042*WIDTH,.0035)
        ribbon(b,pulp,[[road(i*.25,side*half,-.18),road(i*.25,side*half,0.)]
                      for i in range(int(4*begin),int(4*end)+1)],side>0)
        band(pearl,stop,end,side*(half-.0585*WIDTH),.116,.0035)
        band(pulp,stop,end,side*3.899,.092,.0035)
    band(asphalt,stop,end,0.,WIDTH,0.)
    # The end of the print roll is hemmed with a thin brass splice.
    bright = mat('Edge of ruled brass','ebaa44',.31,.54,.04)
    band(bright,stop-.037,stop+.037,0,WIDTH,.0035)
    s=begin
    while s < end-WIDTH*.24:
        band(yellow,s,s+WIDTH*.24,0,.018*WIDTH,.006)
        s+=WIDTH*.41
    for j in range(60):
        s=stop+.45+j*WIDTH*.41
        if s>end-1: break
        b.box(bright,road(s,0,.016),(.13,.15,.036),.013,1,ang=(0.,0.,heading(s)))
    b.finish('Receipt leading into the coastal road')

    # Guardrail. A grooved silver rail rides timber supports with brass bolts.
    b=Batch()
    paintrail=mat('Salt and zinc','b6c0ba',.36,.51)
    shadow=mat('Railing shadow','405154',.45,.27)
    wood=mat('Koa posts','835034',.47,.04,grain=22,dis=.006,stretch=(2.,2.,.18),tone='442b20')
    orange=mat('Amber cat’s eye','ff702a',.27,.3,.63)
    start=6.
    def gv(s):
        return -4.31 - .41*(1-blend((s-start)/6))
    rows=[]
    for i in range(570):
        s=start+i*.26
        drop=.62*(1-blend((s-start)/2.4))
        rows.append([road(s,gv(s)+v,h-drop) for v,h in
                     ((0.,.46),(.09,.528),(.09,.57),(.027,.635),(.09,.69),
                      (.09,.74),(0.,.8),(-.11,.8))])
    ribbon(b,paintrail,rows)
    ribbon(b,shadow,[[r[-1],r[0]] for r in rows])
    for i in range(53):
        s=start+1.94+2.73*i
        if s>149: break
        angle=(0.,0.,heading(s))
        b.box(wood,road(s,gv(s)-.11,.31),(.20,.23,1.13),.022,1,ang=angle)
        b.box(shadow,road(s,gv(s)-.11,.856),(.217,.245,.068),.02,1,ang=angle)
        for z in (.546,.72):
            b.tube(bright,road(s,gv(s)+.078,z),road(s,gv(s)+.106,z),.029,6)
        if i%2==0:
            b.box(orange,road(s,gv(s)+.083,.64),(.151,.068,.087),.012,1,ang=angle)
    b.finish('Wave-profile steel rail and cat’s eyes')


def board(parent):
    """Fibreglass longboard with a wood stringer, ruby tip and two leather ties."""
    b=Batch()
    fin = mat('Apricot enamel','ffb208',.24,.11,.04,.5,haze=False)
    red = mat('Ruby dipped nose','e5251b',.24,.15,0,.57,haze=False)
    edge = mat('Rail tape','fff8dd',.25,.08,.02,.45,haze=False)
    m = mat('Mahogany stringer','904422',.35,.16,grain=33,dis=.0015,haze=False)
    brass = mat('Buckles','ffae36',.205,.7,.02,haze=False)
    iron = mat('Crossbar','233645',.32,.52,haze=False)
    hide = mat('Harness','653722',.42,.03,grain=42,dis=.0015,haze=False)
    for x in (-1.42,.222):
        for y in (-.691,.691):
            b.box(iron,(x,y,2.049),(.13,.102,.143),.029,3)
            b.box(brass,(x,y,2.079),(.124,.106,.018),.007,2)
        b.box(iron,(x,0.,2.118),(.122,1.55,.070),.028,2)
        b.box(hide,(x,-.1,2.169),(.14,.70,.045),.016,2)
    def surf(t,q,z=0):
        w=.381*(1-.21*abs(t)**2)*sqrt(max(.002,1-t**4))
        return (-.52+1.76*t,-.10+q*w,2.236+.123*t**4+.018*t-.033*q*q+z)
    rows=((-1.,-.08),(-.95,-.014),(-.88,0.),(-.74,.01),(-.70,.01),
          (-.032,.01),(.032,.01),(.70,.01),(.74,.01),(.88,0.),(.95,-.014),(1.,-.08))
    col=(edge,edge,fin,edge,fin,m,fin,edge,fin,edge,edge)
    for j in range(len(rows)-1):
        for i in range(60):
            a,c=(i-30)/30,(i-29)/30
            d,e=rows[j:j+2]
            mt=col[j]
            if 0<j<10 and i>=52: mt=red
            if 0<j<10 and i in (5,7,9): mt=red
            slab(b,mt,[surf(a,*d),surf(c,*d),surf(c,*e),surf(a,*e)])
    ribbon(b,fin,[[surf(i/30,-1.,-.08),surf(i/30,1.,-.08)] for i in range(-30,31)])
    # Two fins at the stern, tied upside-down.
    for q in (-.48,.48):
        levels=[]
        for z,dx,w in ((0,0,.175),(.018,0,.141),(.118,-.048,.081),(.169,-.119,.028),(.174,-.134,.011)):
            x,y,u=surf(-.816,q,z)
            levels.append([(x+dx+w*cos(i*tau/12),y+.013*sin(i*tau/12),u) for i in range(12)])
        b.loft(edge,levels)
    for x in (-1.42,.222):
        rows=[]
        for q in (-1.1,-1.05,-.82,-.43,0.,.42,.83,1.05,1.12):
            rows.append([surf((x+.52+u)/1.76,q,.018 if abs(q)<1.01 else -.015)
                           for u in (-.036,.036)])
        ribbon(b,hide,rows)
        for sign in (-1.,1.):
            p=rows[0 if sign<0 else -1][0]
            b.box(hide,(x,p[1],2.16),(.071,.019,.125),.004,1)
        b.box(brass,(x,.174,2.26),(.098,.084,.022),.009,2)
        b.box(hide,(x,.174,2.272),(.063,.05,.008),.003,1)
    b.finish('A longboard for the trip',parent=parent)


def spare(parent):
    """A small round, hand-painted spare cover on the rear door."""
    b=Batch()
    dark=paint('Frost · Winter rubber','161921')
    alloy=paint('Frost · Alloy','c5d2d2')
    enamel=mat('Spare · Lagoon','067d88',.24,.16,.05,.56,haze=False)
    milk=paint('Frost · Ivory','fff0cf')
    gold=mat('Spare · Sun','ffb014',.29,.22,.13,.57,haze=False)
    def lathe(m,x,y,z,r,d=.012):
        b.lathe(m,(x,y,z),[(-d,r*.93),(-d*.7,r),(d,r)],0,48)
    b.lathe(dark,(-2.1,0,1.044),[(-.144,.28),(-.12,.321),(-.107,.334),
             (.059,.334),(.085,.32),(.121,.27)],0,44)
    for i in range(36):
        t = tau*i/36
        b.box(dark,(-2.128,.326*cos(t),1.044+.326*sin(t)),(.161,.032,.04),
              .007,1,ang=(t,0.,0.))
    lathe(alloy,-2.245,0,1.044,.284)
    lathe(milk,-2.257,0,1.044,.253)
    lathe(enamel,-2.268,0,1.044,.228)
    lathe(gold,-2.28,0,1.116,.104)
    for i in range(3):
        w=(.166,.182,.207)[i]
        b.box(milk,(-2.298,0,.937+i*.046),(.018,w*2,.021),.009,2)
    b.finish('Spare tyre · Sunrise over the sea',parent=parent)


def patches(parent):
    # Broad penumbra painted on the paper. Real contact comes from sun shadows and AO.
    shadow = mat('Ambient occlusion under the chassis','141518',.84,haze=False)
    shadow.surface_render_method='BLENDED'
    g=Graph(shadow)
    dist=g.vec('LENGTH',g.node('TexCoord').outputs['Object'])
    g.link(g.scalar(dist,.23,1.,.82,0.,True),g.p['Alpha'])
    g.layout()
    b=Batch()
    slab(b,shadow,[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)])
    disk=b.finish('Contact · body',loc=(0.,0.,.010),parent=parent)
    disk.scale=(2.52,1.27,1.)
    for i,x in enumerate((-1.31,1.31)):
        for q in (-1,1):
            o=disk.copy()
            disk.users_collection[0].objects.link(o)
            o.name='Contact · tyre'
            o.location=(x,.834*q,.011)
            o.scale=(.359,.277,1.)


def journey():
    body,wheels=build_car()
    coach=next(c for c in body.children if c.name.endswith('Coachwork'))
    board(coach)
    spare(coach)
    patches(body)
    for name, value in [('Low beams',.43),('Amber',.48),('Tail lights',.848)]:
        g=Graph(paint('Frost · '+name,'ffffff'))
        g.p['Emission Strength'].default_value=value
    lamp('Silk over the bonnet',(-3.7,3.35,6.4),'fff1d1',227,'AREA',(5.4,1.13),parent=body)
    lamp('Light along the roof',(3.7,-3.7,4.3),'ffbb7a',176,'AREA',(4.5,.67),parent=body)
    spins=[0.]*4
    last=[]
    for f in range(1,289):
        p,angle,k=car(f)
        body.location=p
        body.rotation_euler.z=angle
        key(body,f,'location','rotation_euler')
        # Body rolls out of the bend. A damped impulse follows both axles over the joint.
        pulse=0.
        for axle in (-1.31,1.31):
            dx=p[0]+axle-10.8
            if 0 < dx < 4: pulse+=.012*sin(4*dx)*(1-dx/4)**3
        coach.location.z=pulse
        coach.rotation_euler=(k*.46,pulse*.42,0.)
        key(coach,f,'location','rotation_euler')
        points=[]
        for i,w in enumerate(wheels):
            x,y,z=w.location
            phi=atan2((x+AXLE)*k,1-y*k)
            point=V(move(p,angle,x,y,z))
            if last: spins[i]+=(point-last[i]).length/.4
            points.append(point)
            w.rotation_euler=(0.,spins[i],phi)
            key(w,f,'rotation_euler')
        last=points
