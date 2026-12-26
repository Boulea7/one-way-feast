"""Animate the actual footprint and a simulated 60 m error on a brass instrument."""
import argparse
import json
import math
from math import cos, sin, radians, tau, pi, hypot
from pathlib import Path
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("folder", type=Path)
cli.add_argument("--proof", nargs="+", type=int)
cli.add_argument("--width", default=1152, type=int)
cli.add_argument("--samples", default=8, type=int)
args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
out = args.folder.resolve()
if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("This builder needs background mode with --factory-startup")
out.mkdir(parents=True, exist_ok=True)
if not args.proof and (out/"shot.blend").exists():
    raise FileExistsError("Use a fresh folder")
record = json.loads((Path(__file__).resolve().parents[2]/"data/updates/iguatemi.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.name = "Iguatemi · O erro de sessenta metros"
s["source"] = "© OpenStreetMap contributors · ODbL 1.0 · " + record["osm"]
s["label"] = "Hypothetical shift of one restaurant coordinate. No physical entrance is implied."
s.frame_start, s.frame_end = 1, 144
r = s.render
r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.resolution_percentage = 3840, 2160, 100
r.fps, r.fps_base = 24, 1
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
r.image_settings.compression = 15
r.threads_mode, r.threads = "FIXED", 2
r.filepath = "//frames/shot_"
r.use_motion_blur = True
r.motion_blur_shutter = .32
ev = s.eevee
ev.taa_render_samples = 20
ev.shadow_pool_size = "1024"
ev.shadow_ray_count = 3
ev.shadow_step_count = 8
ev.motion_blur_steps = 1
ev.use_fast_gi = True
ev.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
ev.fast_gi_distance = .4
ev.fast_gi_ray_count = 2
ev.bokeh_max_size = 220
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.world = bpy.data.worlds.new("Veludo")
s.world.color = (.036,.055,.095)
rng = random.Random(529263041)


def layer(label):
    c = bpy.data.collections.new(label)
    s.collection.children.link(c)
    return c


def obj(label, data=None, loc=(0,0,0), parent=None):
    o = bpy.data.objects.new(label, data)
    col.objects.link(o)
    o.parent = parent
    o.location = loc
    return o


def mat(name, color, rough=.29, metal=0, glow=0, grain=0, coat=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color,1.)
    g = m.node_tree
    b = g.nodes.get("Principled BSDF")
    for key,value in {"Base Color":(*color,1.),"Roughness":rough,"Metallic":metal,
                      "Emission Color":(*color,1.),"Emission Strength":glow,
                      "Coat Weight":coat,"Coat Roughness":.17}.items():
        b.inputs[key].default_value=value
    if grain:
        n = g.nodes.new("ShaderNodeTexCoord")
        q = g.nodes.new("ShaderNodeTexNoise")
        q.inputs["Scale"].default_value = grain
        q.inputs["Detail"].default_value = 3
        q.inputs["Roughness"].default_value = .65
        bump = g.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .18
        bump.inputs["Distance"].default_value = .48/grain
        n.location,q.location,bump.location=(-850,0),(-640,0),(-410,0)
        g.links.new(n.outputs["Object"],q.inputs["Vector"])
        g.links.new(q.outputs["Fac"],bump.inputs["Height"])
        g.links.new(bump.outputs[0],b.inputs["Normal"])
    return m


def geom(name, vertices, faces, surface, loc=(0,0,0), parent=None, bevel=0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.update()
    data.materials.append(surface)
    if smooth:
        for face in data.polygons:
            face.use_smooth = True
    o = obj(name,data,loc,parent)
    if bevel:
        b = o.modifiers.new("Edge catchlight","BEVEL")
        b.width,b.segments,b.limit_method,b.harden_normals=bevel,3,"ANGLE",True
        o.modifiers.new("Silhouette","WEIGHTED_NORMAL")
    return o


def circle(a,d):
    return sin(a)*d,cos(a)*d


def tube(name, path, thick, m, loop=False, parent=None):
    line = bpy.data.curves.new(name,"CURVE")
    line.dimensions = "3D"
    line.bevel_depth, line.bevel_resolution, line.use_fill_caps = thick,3,True
    pts = line.splines.new("POLY")
    pts.points.add(len(path)-1)
    for vert,co in zip(pts.points,path):
        vert.co = (*co,1.)
    pts.use_cyclic_u = loop
    line.materials.append(m)
    return obj(name,line,parent=parent)


def ring(name,rad,z,w,m,center=(0,0),parent=None,n=256):
    a,b = center
    return tube(name,[(a+cos(tau*i/n)*rad,b+sin(tau*i/n)*rad,z) for i in range(n)],w,m,True,parent)


def lathe(name,prof,m,loc=(0,0,0),n=256,parent=None):
    points = [(cos(tau*i/n)*radius,sin(tau*i/n)*radius,z) for radius,z in prof for i in range(n)]
    faces = [(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
             for j in range(len(prof)-1) for i in range(n)]
    return geom(name,points,faces,m,loc,parent,smooth=True)


def extrusion(name,path,z,d,m,b=.006,parent=None):
    n = len(path)
    if sum(x*v-y*u for (x,y),(u,v) in zip(path,path[1:]+path[:1]))<0:
        path = path[::-1]
    verts = [(x,y,h) for h in (z-d,z) for x,y in path]
    faces = [tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return geom(name,verts,faces,m,parent=parent,bevel=b)


def disc(name,rad,z,d,m,b=.003,xy=(0,0),parent=None,n=80):
    return extrusion(name,[(xy[0]+cos(tau*i/n)*rad,xy[1]+sin(tau*i/n)*rad) for i in range(n)],z,d,m,b,parent)


def marker(name,affix,x,y,z,sz,m,rot=0):
    font=bpy.data.curves.new(name,"FONT")
    font.body, font.align_x, font.align_y = affix,"CENTER","CENTER"
    font.space_character = 1.11
    font.size, font.extrude, font.bevel_depth = sz,.002,.0008
    font.materials.append(m)
    ob = obj(name,font,(x,y,z))
    ob.rotation_euler[2]=rot
    return ob


def transition(t,a,b):
    v = min(1,max(0,(t-a)/(b-a)))
    return v*v*v*(v*(v*6-15)+10)


bronze = mat("Spun bronze",(.56,.282,.082),.25,.85,grain=42)
champ = mat("Chased brass",(.89,.584,.207),.22,.77,.055,95,.12)
gold = mat("Gold inlay",(1.,.657,.276),.33,.61,.38)
navy = mat("Midnight",(.004,.022,.038),.32,.5,grain=32)
rim = mat("Machined graphite",(.04,.087,.105),.29,.8,grain=64)
blue = mat("Deep blue enamel",(.003,.070,.095),.30,.43,grain=27,coat=.08)
bottle = mat("Bottle green",(.004,.112,.13),.32,.47,grain=28,coat=.32)
maptop = mat("Celadon relief",(.015,.227,.235),.33,.45,grain=85)
lume = mat("Phosphor",(.91,.83,.56),.34,.31,.98)
trace = mat("Onyx cartouche",(.024,.21,.233),.49,.42,.19)
cyan = mat("Ionised line",(.084,.765,.86),.33,.46,.98)
red = mat("Counter · KFC",(1.,.038,.007),.17,.29,1.07,coat=.48)
lemon = mat("Counter · McDonald's",(1.,.48,.012),.15,.27,1.35,coat=.55)
flux = mat("Optical brass",(1.,.246,.04),.29,.28,3.7)
fleck = mat("Polished crystal",(1.,.873,.57),.12,.09,4.5)
cloth = mat("Leather desk",(.003,.018,.029),.54,.07,grain=26)
col = layer("01 · Surveyor's case")
extrusion("Writing table",[(-60,-36),(60,-36),(60,36),(-60,36)],-1.18,.3,cloth,.03)
disc("Back",4.06,-.16,.995,navy,.125,n=320)
lathe("Bronze crown",[(3.98,-1.03),(4.09,-1.01),(4.13,-.93),(4.13,-.17),(4.11,-.095),
                     (4.085,-.074),(4.01,-.056),(3.995,-.072),(3.987,-.134),(3.98,-.34)],bronze)
for h in (-.83,-.74,-.3):
    ring("Gilt trim",4.13,h,.024,champ)
lathe("Bezel",[(4.05,-.18),(4.05,-.09),(4.0,-.02),(3.965,.02),(3.90,.092),(3.855,.12),
               (3.8,.122),(3.74,.06),(3.72,.014),(3.72,-.1)],rim)
for d,h,b,m in [(4.025,-.04,.012,gold),(3.974,.016,.016,champ),(3.86,.12,.025,champ),
                (3.8,.118,.008,gold),(3.743,.059,.018,champ),(3.712,.003,.014,bronze)]:
    ring("Retainer",d,h,b,m)
disc("Outer dial",3.753,-.005,.26,navy,.026,n=350)
disc("Projected scale",3.176,.012,.11,blue,.022,n=340)
for d,h,b,m in [(3.708,.008,.012,gold),(3.44,.004,.004,bronze),(3.194,.008,.011,gold),
                (3.113,.016,.004,trace),(3.070,.016,.004,trace)]:
    ring("Limb",d,h,b,m)
for k in range(180):
    a = radians(2*k)
    if k%5==0:
        path=[(*circle(a-.006,3.52),.004),(*circle(a-.003,3.672),.004),
              (*circle(a+.003,3.672),.004),(*circle(a+.006,3.52),.004)]
        geom("Index",path,[(3,2,1,0)],lume if k%15==0 else gold)
    else:
        tube("Two degrees",[(*circle(a,3.605),.001),(*circle(a,3.669),.001)],.005,champ)
    if k%15==0:
        lab = {0:"N",45:"E",90:"S",135:"W"}.get(k,str(k*2))
        marker("True bearing",lab,*circle(a,3.336),.005,.239 if len(lab)==1 else .149,
               red if k==0 else lume,-a)
    if k%10==5:
        disc("Rose dot",.019,.009,.012,bronze,.002,circle(a,3.33),n=22)
for k in range(180):
    a = tau*k/180
    tube("Knurl",[(*circle(a,3.913),.083),(*circle(a+.006,3.953),.04)],.007,bronze)
for k in range(8):
    a = tau*(k+.5)/8
    x,y = circle(a,3.84)
    disc("Screw",.059,.152,.061,champ,.011,(x,y),n=40)
    angle = rng.random()*pi
    tube("Slot",[(x+u*.044*cos(angle),y+u*.044*sin(angle),.151) for u in [-1,1]],.007,navy)

col = layer("02 · Iguatemi · OSM way 529263041")
for i in range(-15,16):
    x=i*.2
    y=math.sqrt(3.06**2-x**2)
    for line in [[(x,-y,.014),(x,y,.014)],[(-y,x,.014),(y,x,.014)]]:
        tube("50 m" if i%5==0 else "10 m",line,.004 if i%5==0 else .0018,trace)
for j in range(1,7):
    ring("Reticle",.5*j,.017,.002,trace)
for i in range(72):
    a=tau*i/72
    tube("Radial division",[(*circle(a,d),.019) for d in (3.064,3.132 if i%3 else 3.174)],
         .006 if i%3==0 else .003,cyan if i%18==0 else trace)


def xy(x,y):
    return ((x+29)*.02,(y+33)*.02)


fp = [xy(x,y) for x,y in record["boundary_xy_m"][:-1]]
assert len(fp)==52 and max(hypot(*q) for q in fp)<3.01
extrusion("Main building · 52 corners",fp,.16,.144,bottle,.017)
extrusion("Jade relief",fp,.235,.075,maptop,.012)
for size,z,m in [(.011,.165,bronze),(.008,.232,cyan)]:
    tube("Perimeter",[(x,y,z) for x,y in fp],size,m,True)
# Clip each geodetic grid line to the real footprint, preserving every little notch.
for axis in (0,1):
    for i in range(-18,14):
        coord=xy(*[i*10]*2)[axis]
        cross=[]
        for p,q in zip(fp,fp[1:]+fp[:1]):
            if (p[axis]<=coord<q[axis]) or (q[axis]<=coord<p[axis]):
                k=(coord-p[axis])/(q[axis]-p[axis])
                cross.append(p[1-axis]+k*(q[1-axis]-p[1-axis]))
        assert len(cross)%2==0
        cross.sort()
        for a,b in zip(cross[::2],cross[1::2]):
            if b-a<.036:
                continue
            tube("Plotting grid",[(coord,h,.236) if axis==0 else (h,coord,.236)
                                  for h in (a+.018,b-.018)],.0035 if i%5==0 else .002,
                 trace if i%5==0 else bottle)
# A physical scale bar occupies the empty south-east sector of the dial.
for i in range(6):
    x,y=.86+i*.20,-1.71
    tube("Graduation",[(x,y-.04,.031),(x,y+.036,.031)],.007,gold)
    if i<5:
        tube("10 m",[(x,y,.031),(x+.20,y,.031)],.018 if i%2==0 else .009,lume)
for text,x in [("0",.86),("50 m",1.86)]:
    marker("Scale",text,x,-1.871,.025,.119,lume)
for x,y in ((-2.37,.52),(-1.685,1.62),(1.74,-1.20)):
    for dx,dy in ((.047,0),(0,.047)):
        tube("Reference",[(x-dx,y-dy,.031),(x+dx,y+dy,.031)],.006,gold)
# No door locations are invented. Two separate stems stand on the input records.
col = layer("03 · Coordinates · WGS84")
u,v = xy(0,0)
atM = xy(*record["mcd_xy_m"])
atK = (u,v)
ring("Original KFC",.074,.243,.007,gold,atK,n=64)
line = tube("Displacement",[(0,0,0),(-1.2,0,0)],.012,flux)
line.location=(u,v,.26)
for i in range(1,7):
    x=u-i*.2
    tube("10 metres west",[(x,v-.045,.241),(x,v+.045,.241)],.005,lume)
for y in (v-.256,v-.403):
    tube("Rule",[(u-1.245,y,.243),(u+.045,y,.243)],.003,trace)
for k in range(31):
    x=u-k*.04
    tube("2 metres",[(x,v-.256,.246),(x,v-(.364 if not k%5 else .405),.246)],.004 if k%5 else .007,
         trace if k%5 else gold)
marker("Sixty metres","60 m",u-.6,v-.57,.246,.132,lume)
# One cap is physically taller than the other so the close-up reads at grazing angles.
def pin(name,center,m,tall):
    base=obj(name,None,(*center,.237))
    disc("Seat",.065,.033,.034,bronze,.006,parent=base,n=48)
    ring("Anchor",.063,.026,.008,m,parent=base,n=48)
    lathe("Tapered pin",[(.027,0),(.027,.059),(.017,.076),(.013,tall-.065),
                         (.035,tall-.055),(.038,tall-.043)],champ,n=48,parent=base)
    cap=.101 if name=="KFC" else .084
    prof=[(max(.0001,cap*cos(phi)),tall+cap*sin(phi)) for phi in [pi*(i/36-.5) for i in range(37)]]
    lathe("Glass head",prof,m,n=64,parent=base)
    ring("Equator",cap*.974,tall-.021,.007,champ,parent=base,n=64)
    ring("Upper bezel",cap*.60,tall+cap*.81,.005,champ,parent=base,n=48)
    disc("Lamp",cap*.37,tall+cap*1.014,.014,fleck,.004,parent=base,n=48)
    return base


hamburger = pin("McDonald's",atM,lemon,.523)
chicken = pin("KFC",atK,red,.335)
# A rising marker and an illuminated trace move in unison, never crossing the building edge.
halo = ring("Reading",1.,0,.011,flux,n=128)
for i in range(1,145):
    k = transition(i,20,82)
    x = u-1.2*k
    chicken.location=(x,v,.237+.074*sin(k*pi))
    chicken.keyframe_insert("location",frame=i)
    line.scale.x = max(.0001,k)
    line.keyframe_insert("scale",frame=i)
    halo.location=(x,v,.246)
    a = transition(i,5,20)*(1-transition(i,19,36))
    b = transition(i,72,85)*(1-transition(i,99,119))
    growth=.115+.187*transition(i,72,108)+.097*transition(i,7,28)
    halo.scale=(growth*(.75+.25*(a+b)),)*2+(.01,)
    halo.location.z=.193+.069*(a+b)
    halo.keyframe_insert("scale",frame=i)
    halo.keyframe_insert("location",frame=i)

col=layer("04 · Workbench")
# The ring and crown lie outside the measuring face.
rot=pi/2
for k,(d,y,radius,metal) in enumerate([(.48,4.245,.19,bronze),(.33,4.506,.283,champ),
                                       (.21,4.786,.155,bronze)]):
    ob=disc("Crown",radius,d*.5,d,metal,.025,n=72)
    ob.rotation_euler.x=rot
    ob.location=(0,y,-.61)
for y in (4.42,4.50,4.58):
    o=ring("Braid",.297,0,.012,rim)
    o.rotation_euler.x=rot
    o.location=(0,y,-.61)
loop=ring("Bow",.74,-.60,.069,bronze,center=(0,5.622))
for i in range(44):
    d=rng.uniform(4.4,16)
    a=rng.uniform(0,tau)
    x,y=circle(a,d)
    dsize=rng.uniform(.011,.029)
    disc("Speck",dsize,-1.157,.024,champ,.003,(x,y),n=10)
for i in range(7):
    rr = 4.99+i*.067
    ring("Engraved leather",rr,-1.185,.009,navy)
for i in range(4):
    tube("Gilt rule",[(x,4.56+i*.064+.204*x,-1.17) for x in (-30,30)],.011 if i in (0,3) else .004,bronze)
for i in range(6):
    # Out of focus highlights from a second instrument beyond frame.
    a = pi/12+i*.32
    x,y = circle(a,6.4)
    disc("Watchmaker's tray",.059,-1.121,.09,bronze,.012,(x,y),n=30)
    ring("Hot spot",.051,-1.106,.008,flux,(x,y),n=40)

col=layer("05 · Light")
def aim(o,at=(0,0,0)):
    o.rotation_euler=(Vector(at)-o.location).to_track_quat("-Z","Y").to_euler()


def area(name,p,color,energy,w,h,at=(0,0,0)):
    l=bpy.data.lights.new(name,"AREA")
    l.shape,l.size,l.size_y="RECTANGLE",w,h
    l.color,l.energy=color,energy
    ob=obj(name,l,p)
    aim(ob,at)


area("Clockmaker",(-4,-4,8),(1.,.719,.422),810,5.,2.)
area("Blue edge",(4.8,5.4,4.5),(.257,.721,1.),830,4.2,.80)
area("Soft window",(6.,-1.,6.),(.50,.834,1.),390,2.,4.)
area("Brass reflection",(-2.,6.4,1.74),(1.,.544,.187),550,3.,.74)
area("Overhead",(0,0,10),(.708,.87,1.),252,4.46,5.)
for i,(p,m,e) in enumerate([(atM,(1,.48,.044),1.46),(atK,(1,.039,.002),2.08)]):
    lamp=bpy.data.lights.new("Phosphor pool","POINT")
    lamp.color,lamp.energy,lamp.shadow_soft_size=m,e,.12
    obj("Pool",lamp,(0,0,.129),hamburger if i==0 else chicken)

col=layer("06 · Desvio")
cam = obj("Go west",bpy.data.cameras.new("79 mm"))
s.camera = cam
cam.data.lens,cam.data.sensor_width = 79.,36.
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 9
cam.data.clip_start = .06
for i in range(1,145):
    t=(i-1)/143
    retreat=transition(i,-15,127)
    centre=transition(i,4,95)
    alpha=radians(-15.4+16.1*transition(i,-9,139))
    el=radians(25.+32.5*transition(i,-28,139))
    axis=Vector((cos(el)*sin(alpha),-cos(el)*cos(alpha),sin(el)))
    focus=Vector((u-.60*centre,v,.45))
    target=Vector((u-.58*centre,v-.60*retreat,.618-.436*retreat))
    cam.location=target+axis*(6.42+19.1*retreat+1.33*t+4.85*transition(i,52,142))
    aim(cam,target)
    cam.data.shift_x=-.171-.009*centre
    cam.data.dof.focus_distance=(cam.location-focus).dot(axis)
    cam.data.dof.aperture_fstop=.40+.065*retreat
    for prop in ("location","rotation_euler"):
        cam.keyframe_insert(prop,frame=i)
    for prop in ("shift_x","dof.focus_distance","dof.aperture_fstop"):
        cam.data.keyframe_insert(prop,frame=i)
for ob in (chicken,line,halo,cam,cam.data):
    for layer in ob.animation_data.action.layers:
        for strip in layer.strips:
            for tracks in strip.channelbags:
                for ch in tracks.fcurves:
                    for k in ch.keyframe_points:
                        k.interpolation="LINEAR"
for i,n in [(1,"Dois pontos"),(20,"Oeste"),(82,"60 metros"),(121,"2,01 km")]:
    s.timeline_markers.new(n, frame=i)
tree=bpy.data.node_groups.new("Optical halation","CompositorNodeTree")
s.compositing_node_group = tree
tree.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
start=tree.nodes.new("CompositorNodeRLayers")
glow=tree.nodes.new("CompositorNodeGlare")
end=tree.nodes.new("NodeGroupOutput")
for key,value in {"Type":"Fog Glow","Threshold":1.36,"Size":.76,"Strength":.48}.items():
    glow.inputs[key].default_value=value
start.location,glow.location,end.location=(-420,0),(-100,0),(200,0)
tree.links.new(start.outputs["Image"],glow.inputs["Image"])
tree.links.new(glow.outputs["Image"],end.inputs[0])

if args.proof:
    r.resolution_x,r.resolution_y=args.width,round(args.width*9/16)
    ev.taa_render_samples=args.samples
    for i in args.proof:
        s.frame_set(i)
        r.filepath=str(out/f"proof_{i:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    labels=[]
    def project(p):
        c=world_to_camera_view(s,cam,Vector(p))
        return [round(c.x*r.resolution_x,3),round((1-c.y)*r.resolution_y,3)]
    for i in range(1,145):
        s.frame_set(i)
        west=round((u-chicken.location.x)/.02,4)
        mc=project(hamburger.location+Vector((0,0,.523)))
        kc=project(chicken.location+Vector((0,0,.335)))
        assert 0<=west<=60 and mc[0]>kc[0]
        assert 1450<kc[0] and mc[0]<3630 and 220<mc[1]<kc[1]<1780
        labels.append({"west_m":west,"mcd":mc,"kfc":kc})
    (out/"labels.json").write_text(json.dumps(labels,indent=2)+"\n")
    s.frame_set(123)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=="FILE_BROWSER" and space.params:
                    space.params.directory=b"//"
                if space.type=="VIEW_3D":
                    space.region_3d.view_perspective="CAMERA"
                    space.overlay.show_overlays=False
    assert not bpy.data.libraries and not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"shot.blend"),compress=True,relative_remap=False)
