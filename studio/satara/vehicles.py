"""Two original 1:1 miniature vehicles. +X forward, tyres touch Z=0.

build("lorry") and build("auto") return local collections for instancing.
All decoration is geometry. No external resources or operator context needed.
"""
from math import cos, sin, tau, radians

import bpy
import bmesh
from mathutils import Vector


class Paintshop:
    def __init__(self, name):
        self.root = bpy.data.collections.new(name)
        self.palette = []
        self.parts = {}

    def paint(self, name, color, roughness=.28, metal=.06, light=0):
        mat = bpy.data.materials.new(name)
        rgba = tuple((x/255)**2.2 for x in bytes.fromhex(color)) + (1,)
        mat.diffuse_color = rgba
        shader = mat.node_tree.nodes.get("Principled BSDF").inputs
        shader['Base Color'].default_value = rgba
        shader['Metallic'].default_value = metal
        shader['Roughness'].default_value = roughness
        shader['Coat Weight'].default_value = .24 if roughness < .45 else 0
        if light:
            shader['Emission Color'].default_value = rgba
            shader['Emission Strength'].default_value = light
        self.palette.append(mat)
        return len(self.palette)-1

    def mesh(self, name, verts, faces, color, bevel=0, smooth=False):
        bm = self.parts.setdefault((name, bevel), None)
        if bm is None:
            bm = self.parts[name, bevel] = bmesh.new()
        v = [bm.verts.new(p) for p in verts]
        for i, face in enumerate(faces):
            f = bm.faces.new(tuple(v[j] for j in face))
            f.material_index = color
            f.smooth = smooth and i >= 2

    def bridge(self, name, a, b, color, bevel=0, smooth=False):
        n = len(a)
        faces = [list(reversed(range(n))), list(range(n, n*2))]
        for i in range(n):
            j = (i+1) % n
            faces.append((i,j,j+n,i+n))
        self.mesh(name, a+b, faces, color, bevel, smooth)

    def box(self, name, pos, dims, color, bevel=0):
        x,y,z = pos
        a,b,h = [x*.5 for x in dims]
        def loop(k):
            return [(x+i*a, y+j*b, k) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]
        self.bridge(name, loop(z-h), loop(z+h), color, bevel)

    def rod(self, name, a, b, r, color, n=10):
        a,b = Vector(a), Vector(b)
        normal = (b-a).normalized()
        u = normal.orthogonal().normalized()
        v = normal.cross(u)
        ring = [r*(u*cos(t*tau/n)+v*sin(t*tau/n)) for t in range(n)]
        self.bridge(name, [a+p for p in ring], [b+p for p in ring], color, smooth=True)

    def press(self, name, profile, y, width, color, bevel=0):
        a = [(x, y-width/2, z) for x,z in profile]
        b = [(x, y+width/2, z) for x,z in profile]
        self.bridge(name, a, b, color, bevel)

    def finish(self, offset):
        for (name, bevel), bm in self.parts.items():
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            data = bpy.data.meshes.new(name)
            indices = sorted({f.material_index for f in bm.faces})
            for i in indices:
                data.materials.append(self.palette[i])
            for f in bm.faces:
                f.material_index = indices.index(f.material_index)
            bmesh.ops.translate(bm, verts=list(bm.verts), vec=(offset, 0, 0))
            bm.to_mesh(data)
            bm.free()
            data.update()
            obj = bpy.data.objects.new(name, data)
            self.root.objects.link(obj)
            if bevel:
                m = obj.modifiers.new("Cast edge", 'BEVEL')
                m.width, m.segments, m.limit_method = bevel, 3, 'ANGLE'
                m.angle_limit = radians(26)
                m.use_clamp_overlap = False
                m.harden_normals = True
                obj.modifiers.new("Enamel normals", 'WEIGHTED_NORMAL')
        return self.root


def build(kind):
    if kind not in ('lorry', 'auto'):
        raise ValueError(kind)
    truck = kind == 'lorry'
    art = Paintshop("Deccan  |  " + ("Peacock freight" if truck else "Saffron auto"))
    paint, box, rod, press = art.paint, art.box, art.rod, art.press
    black = paint("Lamp black", "1a2430")
    tire = paint("Rubber", "25262e", .66, 0)
    glass = paint("Tinted glass", "294653", .16, .31)
    teal = paint("Peacock", "01898a")
    if truck:
        red = paint("Vermilion", "e84524")
    ivory = paint("Ivory", "fff2cc")
    gold = paint("Marigold", "ffb51b")
    silver = paint("Nickel", "c8d6dc", .25, .68)
    dark = paint("Undercarriage", "37404a", .56, .38)
    glow = paint("Halogen", "ffe9b5", .2, .12, 1.6)
    stop = paint("Tail lamp", "e41c19", .2, .1, .65)
    amber = paint("Indicator", "ff8e0c", .2, .1, .45)
    sides = (-1,1)

    def wheel(x, y, r, w):
        # Turn a contoured shoulder, sidewall and stepped concentric hub.
        steps = [(-w/2,.73),(-w/2,.88),(-w*.43,.96),(-w*.3,1),
                 (w*.3,1),(w*.43,.96),(w/2,.88),(w/2,.73)]
        def loop(d, radius):
            return [(x+r*radius*cos(t*tau/32),y+d,r+r*radius*sin(t*tau/32))
                    for t in range(32)]
        rings = [loop(d,k) for d,k in steps]
        verts = sum(rings, [])
        faces = [list(range(32)), list(reversed(range(len(verts)-32,len(verts))))]
        for i in range(len(rings)-1):
            for j in range(32):
                a,b = i*32+j,i*32+(j+1)%32
                faces.append((a,b,b+32,a+32))
        art.mesh("Tyres", verts, faces, tire, smooth=True)
        for s in sides if y == 0 else [1 if y>0 else -1]:
            for i,(rad,c) in enumerate([(.64,silver),(.57,teal if truck else dark),
                                         (.46,black),(.30,gold),(.21,silver)]):
                p = y+s*(w/2+r*i*.025)
                rod("Hubcaps",(x,p-.005*s,r),(x,p+r*.025*s,r),r*rad,c,24)

    def lamp(x, y, z, r):
        for i,(rad,c) in enumerate([(1,black),(.89,silver),(.71,glow)]):
            a = x+i*.022
            rod("Headlamp",(a,y,z),(a+.024,y,z),r*rad,c,24)

    if truck:
        blue = paint("Tarp", "184663", .56)
        inlay = paint("Rose lacquer", "9a291e")
        aqua = paint("Mint", "8ddac6")
        box("Chassis",(0,0,.79),(7.57,1.48,.38),dark,.06)
        box("Silky cab",(2.72,0,1.415),(1.86,2.27,1.42),teal,.11)
        box("Window casing",(2.71,0,2.27),(1.82,2.22,1.07),teal,.095)
        box("Band",(2.72,0,1.825),(1.88,2.288,.145),ivory,.023)
        box("Coachline",(2.72,0,1.698),(1.88,2.285,.062),gold,.012)
        box("Canopy",(2.76,0,2.88),(2.13,2.419,.25),ivory,.093)
        box("Sun visor",(3.73,0,2.776),(.297,2.38,.125),red,.041)
        box("Roof board",(3.25,0,3.125),(.214,2.09,.285),teal,.065)
        for j in range(-6,7):
            rod("Cab lights",(3.34,j*.149,3.125),(3.381,j*.149,3.125),.05,
                ivory if j%2 else amber,12)
        box("Cab step",(3.745,0,.678),(.31,2.446,.298),silver,.063)
        box("Truck chin",(3.864,0,.676),(.092,2.389,.144),dark,.028)
        box("Grille recess",(3.648,0,1.21),(.11,1.15,.823),black,.052)
        for j in range(6):
            box("Radiator",(3.72,0,.91+j*.115),(.056,1.075,.046),silver,.012)
        box("Kerb plate",(3.922,0,.684),(.045,.51,.138),gold,.01)
        box("Load floor",(-1.09,0,1.133),(5.51,2.389,.287),teal,.052)
        box("Goods crate",(-1.09,0,1.972),(5.4,2.26,1.48),red,.055)
        box("Tarpaulin",(-1.09,0,2.882),(5.393,2.233,.48),blue,.156)
        box("Tarpaulin crest",(-1.09,0,3.066),(5.3,1.69,.326),blue,.146)
        for i in range(6):
            x = -3.76+i*1.068
            box("Tie downs",(x,0,3.201),(.065,1.628,.069),aqua,.021)
            for s in sides:
                path = [(x,s*y,z) for y,z in ((.77,3.202),(.85,3.124),(1.01,3.10),
                                              (1.102,3.005),(1.136,2.87),(1.173,2.646))]
                for a,b in zip(path,path[1:]):
                    rod("Ropes",a,b,.032,aqua)
        for x in (-2.91,-1.78,2.75):
            rod("Axle",(x,-1,.49),(x,1,.49),.112,dark)
            for s in sides:
                wheel(x,s*1.025,.49,.335)
        for s in sides:
            box("Front glass",(3.61,s*.521,2.325),(.077,.964,.747),glass,.03)
            box("Door glass",(2.773,s*1.104,2.325),(1.274,.09,.747),glass,.04)
            box("Handle",(2.28,s*1.16,1.822),(.243,.072,.064),silver,.021)
            box("Vent",(3.453,s*1.114,2.323),(.039,.087,.75),ivory,.008)
            rod("Wiper",(3.66,s*.27,2.012),(3.66,s*.776,2.126),.016,black)
            rod("Mirror bracket",(3.492,s*1.036,2.653),(3.418,s*1.258,2.536),.024,silver)
            box("Mirror",(3.422,s*1.259,2.423),(.095,.131,.293),black,.042)
            # A rising sun within a pair of painted wings.
            for d in sides:
                for j in range(3):
                    x = 2.745+d*(.49-j*.082)
                    a = 2.745+d*.145
                    z = 1.485-j*.075
                    press("Wing tips",[(a,z-.054),(x-d*.055,z-.013),(x,z+.04),(a,z)],
                          s*1.139,.015,ivory if j!=1 else gold)
            for j,(r,c) in enumerate([(.166,ivory),(.131,red),(.081,gold)]):
                y = s*(1.144+.009*j)
                rod("Door seal",(2.745,y,1.392),(2.745,y+s*.01,1.392),r,c,24)
            box("Fender",(2.75,s*1.104,1.089),(1.235,.254,.159),red,.047)
            box("Fender",(-2.345,s*1.101,1.086),(2.355,.242,.158),gold,.048)
            lamp(3.659,s*.862,1.157,.196)
            box("Signal",(3.666,s*.865,1.48),(.074,.295,.117),amber,.018)
            box("Tank",(-.35,s*.929,.756),(1.364,.436,.483),silver,.088)
            for x in (-.735,.035):
                box("Tank band",(x,s*.929,.756),(.076,.45,.498),dark,.033)
            for hgt in (.573,.814):
                box("Footboard",(1.37,s*1.082,hgt),(1.245,.19,.073),teal,.019)
            for i in range(6):
                x = -3.76+i*1.068
                box("Ribs",(x,s*1.155,1.986),(.101,.118,1.483),ivory,.018)
            for height in (1.34,1.514,2.464,2.663):
                box("Cargo stripe",(-1.09,s*1.166,height),(5.457,.08,.076),gold,.013)
            for i in range(5):
                x,z = -3.226+i*1.068,1.99
                box("Handpainted panel",(x,s*1.134,z),(.882,.054,.801),inlay,.023)
                for r,m,d in ((.386,ivory,1.165),(.332,teal,1.175),(.266,blue,1.185)):
                    press("Diamonds",[(x+r,z),(x,z+r),(x-r,z),(x,z-r)],s*d,.011,m)
                for k in range(8):
                    def dot(r,angle):
                        t = tau*(k+angle)/8
                        return x+r*cos(t),z+r*sin(t)
                    press("Petals",[dot(.028,0),dot(.118,-.45),dot(.202,0),dot(.118,.45)],
                          s*1.196,.012,gold if k%2 else aqua)
                rod("Rosette",(x,s*1.2,z),(x,s*1.216,z),.071,red,16)
                rod("Rosette",(x,s*1.215,z),(x,s*1.221,z),.041,ivory,16)
            for z in (1.4,1.83,2.26,2.6):
                box("Tail rails",(-3.804,s*.56,z),(.048,1.108,.073),gold,.013)
            box("Tail gate",(-3.813,s*.53,2.015),(.06,.683,.23),teal,.024)
            for i in range(5):
                y = s*(.32 + i*.105)
                rod("Tail dots",(-3.848,y,2.015),(-3.863,y,2.015),.038,
                    gold if i%2 else ivory,12)
            box("Tail lamp",(-3.854,s*.927,1.12),(.081,.35,.154),stop,.022)
            box("Corner",(-3.803,s*1.071,1.998),(.1,.11,1.506),teal,.021)
        box("Tail guard",(-3.789,0,.605),(.19,2.22,.268),ivory,.038)
        box("Cargo rail",(-3.81,0,1.996),(.081,.096,1.47),ivory,.017)
    else:
        fabric = paint("Soft hood", "24262d", .52)
        saddle = paint("Seat vinyl", "754536", .38)
        box("Frame",(-.135,0,.371),(2.235,1.236,.141),dark,.045)
        box("Body",(-.728,0,.629),(1.228,1.309,.611),black,.096)
        box("Rear ribbon",(-.761,0,.889),(1.193,1.343,.128),gold,.05)
        box("Bonnet",(.749,0,.737),(.697,1.173,.684),gold,.124)
        box("Bonnet black",(.75,0,.509),(.711,1.2,.189),black,.059)
        box("Lower trim",(.741,0,.947),(.77,1.183,.048),silver,.018)
        box("Cowl",(.683,0,1.049),(.851,1.235,.134),gold,.045)
        box("Hood",(-.275,0,1.764),(1.953,1.373,.21),fabric,.101)
        box("Hood piping",(-.259,0,1.68),(2.01,1.381,.077),gold,.034)
        box("Hood brim",(.618,0,1.677),(.377,1.396,.107),black,.052)
        press("Windscreen",[(1.024,1.072),(1.078,1.072),(.707,1.673),(.651,1.673)],0,1.109,glass,.019)
        rod("Screen wiper",(1.031,-.33,1.156),(.898,.29,1.369),.013,black)
        for side in sides:
            rod("Windscreen posts",(1.033,side*.54,1.062),(.69,side*.62,1.685),.049,gold)
            rod("Wind deflector",(.63,side*.602,1.68),(.45,side*.547,1.07),.026,silver)
            rod("Hood stay",(-.163,side*.633,.851),(-.163,side*.633,1.701),.025,silver)
            rod("Mirror post",(.938,side*.54,1.229),(.89,side*.71,1.356),.013,silver)
            box("Mirror",(.89,side*.708,1.36),(.064,.103,.141),black,.03)
            box("Running board",(.195,side*.57,.31),(.79,.215,.096),silver,.024)
            box("Rear trim",(-.728,side*.649,.779),(1.048,.029,.045),teal,.011)
            box("Tail lights",(-1.325,side*.505,.676),(.072,.121,.184),stop,.028)
            box("Blinker",(1.073,side*.429,.789),(.074,.154,.116),amber,.03)
            wheel(-.871,side*.594,.24,.14)
        wheel(1.094,0,.24,.154)
        rod("Rear axle",(-.871,-.619,.24),(-.871,.619,.24),.055,dark)
        for s in sides:
            rod("Fork",(1.094,s*.101,.24),(.974,s*.101,.564),.022,silver)
            box("Mud skirts",(-.871,s*.613,.531),(.616,.159,.091),black,.041)
        box("Taxi plate",(-1.294,0,1.077),(.057,.298,.096),gold,.021)
        box("Mudguard",(1.11,0,.503),(.473,.276,.114),gold,.049)
        lamp(1.091,0,.773,.156)
        box("Plate",(1.135,0,1.016),(.046,.321,.083),ivory,.016)
        press("Back of hood",[(-1.318,.926),(-1.157,.926),(-1.059,1.731),(-1.194,1.731)],0,1.278,fabric,.058)
        press("Back glass",[(-1.277,1.238),(-1.24,1.238),(-1.193,1.541),(-1.229,1.541)],0,.93,glass,.013)
        for s in sides:
            press("Side curtains",[(-1.265,.917),(-.987,.917),(-.91,1.683),(-1.175,1.683)],s*.623,.061,fabric,.021)
        box("Cushion",(-.638,0,.948),(.541,1.124,.128),saddle,.058)
        box("Backrest",(-.92,0,1.114),(.114,1.129,.438),saddle,.051)
        box("Driver cushion",(.125,0,.726),(.412,.569,.115),saddle,.052)
        box("Driver back",(-.104,0,.862),(.103,.541,.411),saddle,.046)
        box("Seat base",(.109,0,.541),(.376,.472,.282),dark,.036)
        rod("Handlebars",(.497,-.37,.987),(.497,.37,.987),.022,dark)
        rod("Column",(.51,0,.987),(.788,0,.598),.031,black)
        for z in (.552,.631,.71):
            box("Vent",(-1.346,0,z),(.028,.641,.035),dark,.01)
    # Centre the bumper-to-bumper extents, not the wheelbase.
    return art.finish(-.025 if truck else .00725)
