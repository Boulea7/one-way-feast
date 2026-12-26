"""Original cast-toy 4x4. No operators, handlers, assets or scene settings required."""
from math import pi, sin, cos, sqrt
import bpy
from mathutils import Vector, Euler

def color(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c)+(1,)

def paint(name,h,rough=.36,metal=0.,emit=0.,coat=0.):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=color(h)
    p=m.node_tree.nodes.get('Principled BSDF').inputs
    p['Base Color'].default_value=color(h)
    p['Roughness'].default_value=rough
    p['Metallic'].default_value=metal
    p['Coat Weight'].default_value=coat
    p['Coat Roughness'].default_value=.19
    if emit:
        p['Emission Color'].default_value=color(h)
        p['Emission Strength'].default_value=emit
    return m

def new(name,mesh=None,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(o)
    o.parent=parent
    o.location=loc
    if mesh is None: o.empty_display_size=.25
    return o

def profile(x,y,r,n):
    r=min(r,x-.000001,y-.000001)
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(n+1):
            t=pi*.5*(i+j/n)
            yield u*(x-r)+cos(t)*r,v*(y-r)+sin(t)*r

class Batch:
    def __init__(self):
        self.v=[]; self.f=[]; self.mi=[]; self.ms=[]; self.s=[]
    def face(self,m,vs,s=False):
        if m not in self.ms: self.ms.append(m)
        self.f.append(vs); self.mi.append(self.ms.index(m)); self.s.append(s)
    def loft(self,m,rings,s=True,caps=True):
        vs=self.v
        for j,row in enumerate(rings):
            start=len(vs)
            vs.extend(row)
            n=len(vs)-start
            if not j:
                if caps: self.face(m,tuple(range(start+n-1,start-1,-1)))
            else:
                for a in range(start,start+n):
                    b=start if a==start+n-1 else a+1
                    self.face(m,(a-n,b-n,b,a),s)
        if caps: self.face(m,tuple(range(start,start+n)))
    def box(self,m,p,size,r=.01,n=2,ang=None,axis=2,edge=None):
        a=(axis+1)%3; b=(axis+2)%3
        x,y,z=[size[i]*.5 for i in (a,b,axis)]
        r=min(r,x*.999,y*.999)
        d=min(r*.999,z*.999,edge if edge is not None else r)
        mat=Euler(ang).to_matrix() if ang else None
        rings=[]
        for k in (-1,1):
            for j in range(n+1 if d else 1):
                t=pi*.5*((n-j if k<0 else j)/n)
                e=d*(1-cos(t))
                row=[]
                for xx,yy in profile(x-e,y-e,r-e,n if r else 0+1):
                    v=[0]*3
                    v[a]=xx; v[b]=yy; v[axis]=k*(z-d+d*sin(t))
                    q=mat@Vector(v) if mat else v
                    row.append((p[0]+q[0],p[1]+q[1],p[2]+q[2]))
                rings.append(row)
        self.loft(m,rings,r>0)
    def lathe(self,m,p,levels,axis=2,n=20,s=True,caps=True):
        rings=[]
        for w,r in levels:
            row=[]
            for i in range(n):
                t=2*pi*i/n
                v=list(p)
                v[axis]+=w; v[(axis+1)%3]+=r*cos(t); v[(axis+2)%3]+=r*sin(t)
                row.append(v)
            rings.append(row)
        self.loft(m,rings,s,caps)
    def tube(self,m,start,end,r,n=8):
        v=Vector(end)-Vector(start)
        a=v.orthogonal().normalized()*r
        b=v.normalized().cross(a)
        offsets=[a*cos(i*2*pi/n)+b*sin(i*2*pi/n) for i in range(n)]
        self.loft(m,[[Vector(p)+q for q in offsets] for p in (start,end)])
    def finish(self,name,loc=(0,0,0),parent=None):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        for m in self.ms: me.materials.append(m)
        me.polygons.foreach_set('material_index',self.mi)
        me.polygons.foreach_set('use_smooth',self.s)
        me.update()
        return new(name,me,loc,parent)

def build_car():
    def enamel(name,*args): return paint('Frost · '+name,*args)
    milk=enamel('Ivory','fff0cf',.26,.09,0,.53)
    red=enamel('Lingonberry','ed3920',.23,.15,.035,.66)
    dark=enamel('Seals','19232d',.46,.17)
    glass=enamel('Polarised','203848',.17,.43,.12,.65)
    tire=enamel('Winter rubber','161921',.68)
    alloy=enamel('Alloy','c5d2d2',.23,.8)
    brass=enamel('Bronze','ffaa51',.24,.63)
    amber=enamel('Amber','ff8a23',.2,.1,2.7)
    beam=enamel('Low beams','ffcb7f',.15,.02,6.7)
    stop=enamel('Tail lights','ff3015',.24,.03,3.2)
    car=new('Frost · 4×4')
    b=Batch()
    box=b.box
    lathe=b.lathe
    box(dark,(0,0,.59),(3.91,1.54,.46),.115)
    box(milk,(-.022,0,.973),(3.99,1.804,.56),.165,4,edge=.096)
    box(milk,(.04,0,.64),(1.81,1.80,.45),.078)
    box(milk,(1.28,0,1.218),(1.37,1.692,.147),.14,3)
    box(milk,(-.584,0,1.507),(2.74,1.762,.76),.185,4,edge=.06)
    box(dark,(-.583,0,1.903),(2.803,1.82,.106),.21,3)
    box(red,(-.584,0,1.949),(2.85,1.86,.134),.22,5)
    box(red,(-.58,0,1.997),(2.73,1.787,.038),.24,3)
    # Windshield and rear hatch
    for x,q in ((.784,1),(-1.95,-1)):
        box(dark,(x,0,1.565),(.043,1.563,.542),.107,4,axis=0)
        box(glass,(x+.009*q,0,1.569),(.05,1.513,.486),.088,3,axis=0)
    for y in (-.64,.035):
        b.tube(dark,(.827,y,1.33),(.827,y+.48,1.395),.012)
        b.tube(dark,(.829,y+.553,1.277),(.829,y+.21,1.365),.009)
    for q in (-1,1):
        for m,z,w,l,x,h in ((dark,.494,1.93,.27,1.954,.20),(alloy,.53,1.91,.239,1.977,.126)):
            box(m,(q*x,0,z),(l,w,h),.069,3)
        box(dark,(.0,.897*q,.401),(1.73,.194,.097),.042)
        box(alloy,(.0,.989*q,.412),(1.68,.021,.046),.012)
        box(red,(0,.902*q,1.103),(3.713,.016,.069),.008,1)
        box(brass,(0,.903*q,1.048),(3.69,.017,.014),.006,1)
        for x,w in ((-1.198,1.205),(.051,1.171)):
            box(dark,(x,q*.88,1.562),(w,.036,.555),.087,3,axis=1)
            box(glass,(x,q*.89,1.562),(w-.058,.034,.498),.066,3,axis=1)
        box(dark,(-.344,.91*q,1.19),(.2,.028,.05),.01)
        box(alloy,(-.344,.934*q,1.197),(.188,.032,.03),.012)
        for x in (-.562,.696):
            box(dark,(x,.904*q,.89),(.009,.008,.815),.003,1)
        b.tube(dark,(.575,.85*q,1.295),(.575,1.025*q,1.425),.029)
        box(red,(.575,1.039*q,1.486),(.105,.156,.199),.049,3)
        box(alloy,(.537,1.039*q,1.486),(.037,.135,.168),.017)
        for x in (-1.31,1.31):
            # Wheel arch cladding and thin ivory lip
            def arch(m,rin,rout,ya,yb):
                rows=[]
                for i in range(23):
                    t=pi*i/22
                    rows.append([(x+cos(t)*r,y*q,.428+sin(t)*r) for r,y in ((rin,ya),(rout,ya),(rout,yb),(rin,yb))][::q])
                b.loft(m,rows,False)
            arch(dark,.417,.511,.77,.994)
            arch(milk,.475,.52,.775,.998)
        box(dark,(1.973,q*.625,.921),(.084,.472,.506),.151,3,axis=0)
        lathe(alloy,(2,q*.625,.921),[(-.05,.222),(.033,.222),(.059,.206)],0,36)
        lathe(amber,(2,q*.625,.921),[(.05,.181),(.074,.175)],0,32)
        lathe(beam,(2,q*.625,.921),[(.067,.148),(.086,.139),(.098,.108),(.1,.07)],0,32)
        box(amber,(1.775,.902*q,1.111),(.158,.033,.07),.016)
        box(dark,(-2.01,.715*q,.896),(.086,.239,.493),.072,3,axis=0)
        for z,m,h in ((1.028,amber,.110),(.897,stop,.137),(.771,stop,.09)):
            box(m,(-2.05,.715*q,z),(.06,.176,h),.027,3)
        for x in (-2.025,2.025):
            box(dark,(x,q*.507,.54),(.15,.094,.245),.035)
    box(dark,(1.981,0,.886),(.075,.964,.379),.12,3,axis=0)
    for i in range(-3,4):
        box(alloy,(2.019,i*.1,.895),(.025,.038,.25),.012)
    for q in (-1,1):
        box(brass,(2.08*q,0,.555),(.037,.49,.141),.017)
        box(dark,(2.088*q,0,.555),(.03,.444,.116),.011)
        for i in range(-2,3):
            box(milk,(2.103*q,.07*i,.555),(.005,.032,.06),.002,1)
    # striped takeaway pail medallions
    for q in (-1,1):
        def disk(m,y,r):
            lathe(m,(.059,y*q,.826),[(-.008,r),(.008,r)],1,36)
        disk(brass,.908,.215); disk(red,.921,.193)
        for i in (-1,0,1):
            box(milk,(.059+.061*i,q*.935,.812),(.036,.011,.153),.004,1,ang=(0,.15*i,0))
        box(milk,(.059,q*.935,.895),(.225,.016,.029),.007)
        box(milk,(.059,q*.935,.734),(.155,.016,.024),.007)
        for i in (-1,0,1):
            lathe(brass,(.059+i*.059,.936*q,.924+(i==0)*.023),[(-.006,.033),(.006,.033)],1,12)
    b.finish('Frost · Coachwork',parent=car)
    wheels=[]
    for x in (-1.31,1.31):
        for q in (-1,1):
            b=Batch()
            def turn(m,lev,n=32):
                b.lathe(m,(0,0,0),[(q*t,r) for t,r in lev[::q]],1,n)
            turn(tire,[(-.148,.281),(-.14,.344),(-.104,.388),(.104,.388),(.135,.357),(.15,.303),(.145,.218)])
            for i in range(32):
                t=2*pi*i/32
                b.box(tire,(sin(t)*.382,0,cos(t)*.382),(.055,.235,.036),.007,1,ang=(0,t,0))
            turn(alloy,[(.14,.23),(.159,.23),(.17,.213)])
            turn(dark,[(.161,.179),(.177,.177)])
            turn(milk,[(.168,.14),(.183,.141),(.202,.107)])
            turn(red,[(.19,.079),(.211,.07),(.22,.046)])
            for i in range(5):
                t=i*2*pi/5
                b.lathe(alloy,(.11*cos(t),.201*q,.11*sin(t)),[(-.011,.016),(.011,.016)],1,8)
            wheels.append(b.finish('Frost · Tyre',(x,.834*q,.40),car))
    return car,wheels
