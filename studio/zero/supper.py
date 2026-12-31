"""A sesame stack and a fluted bucket, modelled by hand for the title sequence."""
from bench import *
from mathutils.noise import noise, seed_set
seed_set(184)

bun=mat('Milk bread • crust','D86516',.43,coat=.11,grain=(27,.011,.42))
shade=mat('Milk bread • toast','A63C10',.47,grain=(36,.014,.33))
bread=mat('Milk bread • cut','FFA940',.63,grain=(32,.021,.43))
seeds=mat('Sesame • cut ivory','FFE4AD',.49)
sauce=mat('Mustard sauce','FFDA80',.33)
patty=mat('Beef • char','522119',.5,coat=.12,grain=(26,.034,.72))
caramel=mat('Caramelised edges','8B3D1D',.41,grain=(30,.021,.45))
fruit=mat('Tomato • red','F02A0E',.25,coat=.24)
lettuce=mat('Lettuce • butter','8DC221',.38,coat=.15,grain=(24,.021,.32))
leaf=mat('Lettuce • curls','B4E23F',.43,coat=.18)
cheese=mat('Cheddar','FFB20C',.32,coat=.26)
onion=mat('Onion','E2A2BB',.27,coat=.21)
white_onion=mat('Sweet onion','FFF1DC',.26)
panko=mat('Golden crumbs','F6841B',.53,grain=(23,.018,.42))
fried=mat('Crisp fried','DC5211',.5,coat=.15,grain=(21,.021,.46))
crumb=mat('Extra crisp','FFAA31',.52,grain=(21,.01,.5))


def revolve(name,profile,m,par,n=96,perturb=None):
    p=Parts()
    for j,(r,z) in enumerate(profile):
        for i in range(n):
            angle=i*tau/n
            u,v=perturb(r,z,angle,j) if perturb else (r,z)
            p.verts.append((u*cos(angle),u*sin(angle),v))
            if j:
                a=(j-1)*n+i
                b=(j-1)*n+(i+1)%n
                p.polygon([a,b,b+n,a+n],m(j,i) if callable(m) else m)
    k=(len(profile)-1)*n
    p.polygon(list(range(n-1,-1,-1)),m(0,0) if callable(m) else m)
    p.polygon(list(range(k,k+n)),m(len(profile),0) if callable(m) else m)
    return p.make(name,parent=par,smooth=True)


def burger(name,pos,par,size=1,animate=False):
    rng=Random(135)
    b=group(name,pos,parent=par)
    b.scale=(size,)*3
    def bread_skin(r,z,a,j):
        u=.014*sin(5*a+z*2)+.009*sin(2*a)+.011*sin(3*a)
        return r*(1+u),z+.013*r*sin(3*a+.45)
    revolve('Bottom roll',[(.05,.025),(.75,.025),(.86,.055),(.92,.109),(.94,.185),
            (.937,.256),(.91,.303),(.80,.312),(.02,.312)],
            lambda j,i: bun if j<5 else bread,b,perturb=bread_skin)
    revolve('Mayonnaise',[(.02,.29),(.85,.29),(.949,.318),(.93,.36),(.02,.37)],sauce,b,perturb=bread_skin)
    for i in range(2):
        base=.37+.342*i
        def ridges(r,z,a,j):
            u=noise((r*8*sin(a),r*8*cos(a),z*14.))
            v=noise((r*15*cos(a),z*13,r*15*sin(a)))
            return r*(1+.047*u+.017*v+.012*cos(9*a+z)),z+.022*(u+v)+.018*sin(2*a)
        revolve('Seared edge',[(.08,base-.034)]+[(.943+.073*sin(pi*j/12),base+.241*j/12) for j in range(13)]
                +[(.08,base+.235)],lambda j,i: caramel if j in (2,12) or rng.random()<.08 else patty,
                b,144,ridges)
        p=Parts()
        n=160
        for j in range(24):
            u=j/23
            for k in range(n):
                a=tau*k/n+.29+.97*i
                w=tau*k/n
                r=u*.865/(abs(sin(w))**15+abs(cos(w))**15)**(1/15)
                sag=max(0,r-.864)
                p.verts.append((r*cos(a),r*sin(a),
                    base+.273-2.66*sag*sag+.023*sin(6*a)*u+.009*cos(a*11)))
                if j:
                    z=(j-1)*n+k
                    v=(j-1)*n+(k+1)%n
                    p.polygon([z,z+n,v+n,v],cheese)
        ob=p.make('Melting cheddar',parent=b,smooth=True)
        ob.modifiers.new('Slice','SOLIDIFY').thickness=.058
        bevel(ob,.016,3).modifiers[1].use_clamp_overlap=True
    for j in range(3):
        c=.479*cos(2*pi*j/3+.2)
        d=.479*sin(2*pi*j/3+.2)
        disc('Roma tomato',c,d,.956,.559,.153,fruit,.048,b)
        torus('Shallot',c,d,1.117,.391,.042,onion,b)
        torus('Shallot • sweet',c,d,1.135,.324,.034,white_onion,b)
    for j in range(2):
        p=Parts()
        n=220
        for k in range(21):
            u=k/20
            for i in range(n):
                a=tau*i/n
                t=a+3*j
                r=.03+u*(1.032+.095*sin(9*t)+.038*cos(19*a+j)+.04*sin(6*a+.3))
                z=1.163+.074*j-.085*(u**7)+u**3*(.067*cos(16*t)+.038*sin(33*t)+.062*sin(10*a+j))
                p.verts.append((r*cos(a),r*sin(a),z))
                if k:
                    l=(k-1)*n+i
                    v=(k-1)*n+(i+1)%n
                    p.polygon([l,l+n,v+n,v],leaf if k>17 and j else lettuce)
        ob=p.make('Lettuce • ruffled edges',parent=b,smooth=True)
        ob.modifiers.new('Thickness','SOLIDIFY').thickness=.054
        ob.modifiers[-1].offset=0
        ob.modifiers[-1].thickness=.037
        ob.modifiers[-1].thickness_clamp=.49
    disc('Pickle',0,0,1.116,.207,.123,leaf,.025,b)
    cap=group('Brioche',parent=b)
    profile=[(.01,1.187),(.895,1.202),(.97,1.247),(.994,1.298)]
    for i in range(32):
        a=(i+1)/32*pi/2
        profile.append((max(.012,.994*cos(a)),1.298+.537*sin(a)**.78))
    revolve('Glazed crown',profile,lambda j,i: bread if j<=4 else bun,cap,128,bread_skin)
    p=Parts()
    for i in range(92):
        a=i*2.399963+rng.uniform(-.16,.16)
        r=sqrt((i+.5)/92)*.953
        z=1.298+.537*(1-(r/.994)**2)**.39
        r,z=bread_skin(r,z,a,0)
        normal=Vector((.55*r*cos(a),.55*r*sin(a),sqrt(1-r*r))).normalized()
        centre=Vector((r*cos(a),r*sin(a),z))+.013*normal
        turn=a+rng.uniform(-2.,2.)
        u=Vector((cos(turn),sin(turn),0)).cross(normal).normalized()
        v=u.cross(normal)
        k=len(p.verts)
        p.oval(0,0,0,.062,.027,.021,seeds,12,6)
        for j in range(k,len(p.verts)):
            x,y,z=p.verts[j]
            p.verts[j]=tuple(centre+u*x+v*y+normal*z)
    p.make('Sesame • 92 individual seeds',parent=cap,smooth=True)
    if animate:
        slide(cap,[(0,(.07,.03,.74)),(13,(0,0,-.07)),(17,(0,0,.12)),(23,(0,0,0))])
        spin(cap,[(0,-12),(13,3),(22,0)],1)
    return b


def joint(name,at,tilt,yaw,size,par,rng):
    """Breaded drumstick. Follow the perturbed skin with individually faceted flakes."""
    ob=group(name,at,radians(yaw),par)
    ob.rotation_euler.y=radians(tilt)
    ob.scale=(size,)*3
    p=Parts()
    p.rod((0,0,.73),(0,0,1.53),.122,seeds,24,.087)
    p.oval(-.077,0,1.55,.112,.132,.133,seeds,24,12)
    p.oval(.077,0,1.55,.112,.132,.133,seeds,24,12)
    p.make('Ceramic bone',parent=ob,smooth=True)
    def skin(t,a):
        z=.658+.613*t
        w=.41*sqrt(max(.0003,1-t*t))*(1.02-.61*t)
        fac=1+.15*noise((3*cos(a)*w,3*sin(a)*w,z*3.9))+.055*sin(6*a+t)
        r=w*fac
        return Vector((r*cos(a),r*sin(a),z))
    p=Parts()
    n=88
    for j in range(65):
        t=-cos(pi*j/64)
        for i in range(n):
            v=skin(t,tau*i/n)
            p.verts.append(v)
            if j:
                k=(j-1)*n+i
                l=(j-1)*n+(i+1)%n
                p.polygon([k,l,l+n,k+n],fried)
    p.make('Buttermilk crust',parent=ob,smooth=True)
    p=Parts()
    for i in range(650):
        t=rng.uniform(-.99,.998)
        a=rng.uniform(0,tau)
        v=skin(t,a)
        normal=Vector((cos(a),sin(a),1.45*t+.39)).normalized()
        g=rng.uniform(.036,.113)*(1-.19*t)
        offset=rng.uniform(0,tau)
        left=normal.cross(Vector((cos(offset),sin(offset),.61))).normalized()
        up=normal.cross(left)
        base=len(p.verts)
        sides=rng.randint(5,7)
        for j in range(sides):
            th=j*tau/sides
            p.verts.append(v+g*((left*cos(th)+up*.81*sin(th))*rng.uniform(.67,1.23)+normal*rng.uniform(-.19,.28)))
        p.verts.extend([v+normal*g*rng.uniform(.42,1.12),v-normal*g*.63])
        m=rng.choices([panko,fried,crumb],[.59,.27,.14])[0]
        for j in range(sides):
            a,b=base+j,base+(j+1)%sides
            p.polygon([a,b,base+sides],m)
            p.polygon([b,a,base+sides+1],m)
    p.make('Panko crumbs',parent=ob,smooth=False)
    # Fold the breading into the tapered cup where it passes the rolled rim.
    # A smooth falloff retains the visual irregularity of each crumb.
    R=ob.rotation_euler.to_matrix()
    at=Vector(at)
    inv=R.transposed()
    for part in ob.children:
        for vertex in part.data.vertices:
            v=at+R@(vertex.co*size)
            r=hypot(v.x,v.y)
            limit=.763+.533*smooth((v.z-1.234)/.23)
            if r>limit-.146:
                f=(limit-.146*exp(-(r-limit+.146)/.146))/r
                v.x*=f
                v.y*=f
                vertex.co=(inv@(v-at))/size
    return ob


def bucket(name,pos,par,size=1.,animate=False):
    rng=Random(81)
    b=group(name,pos,parent=par)
    b.scale=(size,)*3
    def paint(j,i):
        return (rouge if (i//12)%2 else white) if j in (3,4) else milk
    revolve('Alternating enamel ribs',[(.03,.024),(.675,.024),(.71,.09),(.895,1.102),(.91,1.164),
            (.858,1.164),(.65,.165),(.02,.165)],paint,b,n=168)
    torus('Rolled rim',0,0,1.163,.884,.043,milk,b)
    torus('Base ring',0,0,.054,.685,.035,cream,b)
    torus('Gold line',0,0,1.092,.895,.012,brass,b)
    torus('Gold line',0,0,.1,.715,.012,brass,b)
    for i,(x,y,z,a,u,s) in enumerate([
            (-.272,.161,.987,26,129,.91),(.252,.21,1.026,19,62,.94),
            (.212,-.121,.934,30,-17,.86),(-.135,-.19,.973,35,223,.88),
            (.023,.07,1.256,7,166,.866)]):
        ob=joint('Crispy • %02d'%i,(x,y,z),a,u,s,b,rng)
        if animate and i in (2,4):
            stop=25+12*(i==4)
            slide(ob,[(stop-15,(.03,.02,1.52)),(stop,(0,0,-.023)),(stop+4,(0,0,.093)),(stop+10,(0,0,0))])
            spin(ob,[(stop-15,35),(stop,-4),(stop+11,0)])
    return b


def build(zero):
    set=group('Overture',zero)
    backdrop('Red velvet','B60022',set,back=8)
    softbox(set,s=.69)
    base=group('Turntable',parent=set)
    spin(base,[(1,-11),(38,1.3),(68,-1.7),(96,1.2),(673,-8),(708,3),(768,10)])
    for title,z,r,h,m,e in [
            ('Foot',.008,2.66,.12,oxblood,.045),('Bead',.123,2.895,.142,brass,.055),
            ('Lip',.24,2.992,.168,rouge,.046),('Ivory plinth',.376,3.053,.306,cream,.09),
            ('Face',.675,2.883,.04,milk,.016)]:
        disc(title,0,0,z,r,h,m,e,base,n=192)
    for z,r,t,m in [(.315,2.996,.013,gold),(.665,2.909,.017,brass),
                    (.716,2.774,.01,butter),(.717,2.687,.007,brass)]:
        torus('Pinstriping',0,0,z,r,t,m,base,u=180)
    d=Parts()
    for i in range(120):
        ang=tau*i/120
        x,y=cos(ang),sin(ang)
        d.box(2.53*x,2.53*y,.711,.187 if i%5==0 else .087,.023,.01,
              tomato if i%5==0 else brass,ang)
        d.box(2.89*x,2.89*y,.142,.025,.023,.091,flank,ang)
    d.make('Dial marks',.003,base)
    for k,x in enumerate((-1.157,1.157)):
        disc('Brass coaster',x,-.206,.709,1.149,.097,brass,.033,base,n=96)
        disc('Serving dish',x,-.206,.798,1.112,.047,milk,.022,base,n=96)
        torus('Painted coaster',x,-.206,.849,1.065,.018,rouge if k else butter,base)
    burger('Double stack',(-1.157,-.206,.82),base,.99,True)
    bucket('Family bucket',(1.157,-.206,.813),base,.847,True)
    pin0=pin('Shared marker',(0,.876,3.648),.796,base,flipped='?')
    slide(pin0,[(0,(0,0,4.43)),(31,(0,0,4.07)),(50,(0,0,-.107)),(59,(0,0,.057)),
                (78,(0,0,0)),(96,(0,0,.048)),(673,(0,0,-.07)),(712,(0,0,.093)),
                (738,(0,0,-.01)),(768,(0,0,.012))])
    spin(pin0,[(1,-147),(31,-121),(54,17),(66,-5),(96,-.5),(673,8),(690,183),
               (701,171),(720,367),(737,348),(757,356),(768,356)])
