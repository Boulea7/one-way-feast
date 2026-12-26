"""One Way Feast · kilometer drums and a gimballed route globe. Blender 5.3."""
import argparse
import csv
import json
from math import cos, pi, radians, sin, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
LAST = 240
parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--preview", type=int, nargs="+")
parser.add_argument("--width", type=int, default=1088)
parser.add_argument("--samples", type=int, default=8)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
out = args.out.resolve()
if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Start Blender in background with --factory-startup.")
if not args.preview and (out / "shot.blend").exists():
    raise FileExistsError("Choose an unused output directory.")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
out.mkdir(exist_ok=True, parents=True)
from metal import (front, side, group, obj, mesh, coat, glow, plate, deck, disk,
                   label, sphere, pipe, aim, softbox)

scene.name = "Departure · 65,878"
scene.frame_start, scene.frame_end = 1, LAST
render = scene.render
render.engine = "BLENDER_EEVEE"
render.resolution_x, render.resolution_y = 3840, 2160
render.resolution_percentage = 100
render.threads_mode, render.threads = "FIXED", 3
render.fps, render.fps_base = 24, 1
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGB"
render.image_settings.compression = 20
render.filepath = "//frames/shot_"
render.use_motion_blur = True
render.motion_blur_shutter = .34
scene.eevee.taa_render_samples = 18
scene.eevee.shadow_pool_size = "1536"
scene.eevee.shadow_ray_count = 2
scene.eevee.shadow_step_count = 8
scene.eevee.motion_blur_steps = 1
scene.eevee.use_fast_gi = True
scene.eevee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
scene.eevee.fast_gi_distance = .45
scene.eevee.fast_gi_ray_count = 2
scene.eevee.bokeh_max_size = 240
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Blue hour")
scene.world.color = (.042, .084, .155)
sea = coat("Petrol · stove enamel", "076267", .285, .34, .32, 86)
jade = coat("Lagoon · trim", "189694", .25, .32, .38, 80)
dark = coat("Deep sea · bakelite", "05212B", .28, .18, .3, 110)
ink = coat("Black · roller rubber", "07111B", .54, grain=100)
brass = coat("Champagne brass", "FFCB77", .225, .85, .12, 175)
bronze = coat("Patinated brass", "89552C", .32, .76, grain=110)
felt = coat("Velvet · peacock", "073139", .48, .08, .05, 98)
blue = coat("Night counter", "061326", .37, .16, .12, 106)
slot = coat("Rail · charcoal", "031016", .39, .1, grain=125)
matte = coat("Patinated rim", "BE884B", .31, .78, grain=190)
cream = coat("Enamel · print", "FFE4A2", .37, .2, emission=.23)
plaque = coat("Black enamel", "072132", .49, .1, grain=96)
plaque.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .15

rng = random.Random(274)
pale = coat("Ivory inlay", "FFEFBB", .4, .08, emission=.22)
ruby = coat("Pilot · tail", "FC3524", .21, .12,.54, emission=.48)
starlight = coat("Overhead · frost","9AD7FF",.38, emission=2.95)
glass = coat("Rim · tourmaline","12A3A1",.285, .43,.45, emission=.3)
inlay = coat("Lights · honey","FFB345",.28,.21,.42, emission=3.85)
silk = coat("Matte · display","061521",.63, grain=75)
silk.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .075
wheels = []


def last(which, brand):
    with (ROOT/"data"/which/f"{brand}.csv").open() as stream:
        *_, row = csv.DictReader(stream)
    return float(row["total_km"])


def ease(t,a,b):
    u=min(1,max(0,(t-a)/(b-a)))
    return u*u*(3-2*u)


def hoist(path):
    img=bpy.data.images.load(str(path), check_existing=True)
    img.pack()
    img.filepath="//"+path.name
    return img


def aperture(text,x,y,z,w,h,mat,angle=0):
    return label(text,(x,y,z),w,h,mat,None,(pi/2,-angle,0))


def rim(title,x,y,z,r,style,s,axis="xz",parent=None):
    points=[]
    for i in range(192):
        c,t = r*cos(i*tau/192), r*sin(i*tau/192)
        points.append((x+c,y,z+t) if axis=="xz" else (x+c,y+t,z))
    return pipe(title,points,style,s,True,parent)


def screw(x,y,z,r=.052):
    disk("Countersink",bronze,(x,y,z),r*1.35,.024,.009,front)
    disk("Cap",brass,(x,y-.015,z),r,.035,.009,front)
    plate("Cross slot",dark,(x,y-.033,z),(r*1.53,r*.23,.005),
          .008,.002,(pi/2,rng.uniform(0,pi),0))


group("01 · Stationery")
deck("Midnight · worktop",blue,(0,0,-.34),(69,56,.665),1,.13)
for i in range(23):
    x=-16+i*1.68
    deck("Groove",slot,(x,0,-.004),(.014,38,.008),.003,.003)
for y in (-3.65,-3.77,2.35,2.48):
    deck("Inlaid trim",brass,(0,y,0),(40,.038,.012),.005,.005)
for i in range(80):
    deck("Fine scale",matte,((i-40)*.33,-3.92,.004),(.014,.19 if i%5==0 else .1,.01),.007,.002)

atx,aty,atz = -3.6,.03,3.16
gx=2.43
W, H = 6.52,5.18
for x,w,y,d in ((gx,W+.44,-.046,2.89),(atx,4.51,aty,3.9)):
    for sign in (-1,1):
        for sy in (-1,1):
            disk("Foot",brass,(x+sign*(w/2-.38),y+sy*(d/2-.38),.09),.18,.18,.045)
    for zz,h,k,m in [(.185,.18,.04,plaque),(.277,.062,0,brass),(.368,.148,.09,sea),
                     (.448,.035,.12,brass),(.506,.093,.16,dark)]:
        deck("Pedestal",m,(x,y,zz),(w-k,d-k,h),.355,.036)

group("02 · Atlas · 65,878 stations")
# The difference of two routes is easiest to see in the fully packed materials.
paper = coat("Gore · Natural Earth", "071734", .379, .18, .138)
node = paper.node_tree.nodes
join = paper.node_tree.links.new
p = node["Principled BSDF"]
p.inputs["Specular IOR Level"].default_value=.082
p.inputs["Coat Weight"].default_value=.039
a = node.new("ShaderNodeTexImage")
a.image = hoist(out.parent/"globe/atlas.png")
a.location=(-1390,420)
join(a.outputs[0],p.inputs["Base Color"])
b,c = [node.new("ShaderNodeTexImage") for _ in range(2)]
b.image,c.image = [hoist(out/name) for name in ("fixed.png","free.png")]
b.location,c.location = (-1390,80),(-1390,-245)
cross = node.new("ShaderNodeMixRGB")
cross.location=(-996,-164)
join(b.outputs[0],cross.inputs[1])
join(c.outputs[0],cross.inputs[2])
for f,v in [(1,0),(109,0),(169,1)]:
    cross.inputs[0].default_value=v
    cross.inputs[0].keyframe_insert("default_value",frame=f)
city = node.new("ShaderNodeMixRGB")
city.blend_type="ADD"
city.location=(-764,84)
city.inputs[0].default_value=4.45
join(a.outputs[0],city.inputs[1])
join(cross.outputs[0],city.inputs[2])
join(city.outputs[0],p.inputs["Emission Color"])
p.inputs["Emission Strength"].default_value=1.23

gimbal=obj("Meridian · latitude",None,(atx,aty,atz),(radians(7),radians(-17),0))
spinner=obj("Axle",parent=gimbal)
R=2.206
nx,ny = 320,160
vertices=[]
for j in range(ny+1):
    elev=(j/ny-.5)*pi
    for i in range(nx+1):
        lon=(i/nx-.5)*tau
        vertices.append((R*cos(elev)*sin(lon),-R*cos(elev)*cos(lon),R*sin(elev)))
faces=[(k,k+1,k+nx+2,k+nx+1) for j in range(ny) for i in range(nx) for k in [j*(nx+1)+i]]
earth=mesh("Globe · station lights",vertices,faces,paper,parent=spinner)
uv=earth.data.uv_layers.new()
for poly in earth.data.polygons:
    poly.use_smooth=True
for v in earth.data.loops:
    j,i=divmod(v.vertex_index,nx+1)
    uv.data[v.index].uv=(i/nx,j/ny)

for f in range(1,LAST+1):
    angle=-121+38*ease(f,-14,60)+121*ease(f,3,201)+37*ease(f,145,253)
    spinner.rotation_euler[2]=radians(angle)
    spinner.keyframe_insert("rotation_euler",frame=f,index=2)

for sign in (-1,1):
    disk("Polar axle",brass,(0,0,sign*2.35),.068,.407,.012,parent=gimbal)
    disk("End cap",brass,(0,0,sign*2.212),.159,.036,.015,parent=gimbal)
    disk("Pole seat",bronze,(0,0,sign*2.273),.112,.109,.019,parent=gimbal,teeth=29)
    disk("Finial",jade,(0,0,sign*2.434),.127,.066,.03,parent=gimbal)
    disk("Pole stud",brass,(0,0,sign*2.488),.105,.092,.031,parent=gimbal)
for radius,width,mat in ((2.358,.033,brass),(2.402,.061,bronze),(2.445,.039,brass)):
    rim("Meridian cage",0,0,0,radius,mat,width,"xz",gimbal)
for i in range(144):
    t=i*tau/144
    plate("Arcminute",cream,(2.398*cos(t),-.059,2.398*sin(t)),
          (.101 if i%4==0 else .041,.018,.009),.006,.003,(pi/2,-t,0),gimbal)

# Half cradle with torque lock.
for dx in (-1,1):
    for depth,w,material in [(0,.128,dark),(-.077,.042,brass),(.077,.042,matte)]:
        path=[(atx+dx*2.632*cos(i*pi/144),aty+depth,atz-2.522*sin(i*pi/144))
              for i in range(73)]
        pipe("Fork",path,material,w)
    x=atx+dx*2.633
    for y,m,r,d in ((-.03,brass,.307,.42),(-.223,sea,.251,.12),(-.295,brass,.191,.073),
                    (-.337,plaque,.13,.03),(-.358,brass,.059,.029)):
        disk("Lock",m,(x,aty+y,atz),r,d,.027,front)
    disk("Spring",matte,(atx+dx*2.507,aty,atz),.093,.301,.01,side)
for i,(r,z,m) in enumerate(((1.61,.56,brass),(1.52,.62,dark),(1.39,.67,brass),
                            (1.21,.728,sea),(.864,.795,bronze),(.754,.851,dark))):
    disk("Cradle",m,(atx,aty,z),r,.077,.02,teeth=146 if i==2 else 0)
for h in (-.037,.037):
    rim("Inlay",atx,aty,.557,1.704+h,brass,.011,"xy")
for n in range(56):
    t=n*tau/56
    if sin(t)>0: continue
    plate("Compass · tick",cream,(atx+1.793*cos(t),aty+1.793*sin(t),.558),
          (.16 if n%7==0 else .085,.014,.009),.006,.002,(0,0,t))
plate("Station plate",brass,(atx,-1.878,.482),(2.628,.431,.103),.086,.032)
plate("Station field",dark,(atx,-1.948,.482),(2.54,.352,.05),.059,.014)
for sign in (-1,1): screw(atx+sign*1.113,-1.972,.482,.039)
aperture("65,878   STATIONS",atx,-1.975,.488,1.755,.179,cream)

group("03 · Chronometer · carriage")
zc=3.093
for height,width,y,thick,r,m in [
    (H,W,-.02,2.239,.29,sea),(H-.086,W-.105,-1.112,.153,.249,matte),
    (H-.193,W-.207,-1.181,.076,.193,brass),(H-.255,W-.278,-1.232,.097,.156,plaque),
]:
    plate("Cast frame",m,(gx,y,zc),(width,height,thick),r,.064)

for dx in (-1,1):
    for z in (1.114,3.093,5.071):
        screw(gx+dx*(W/2-.201),-1.273,z,.051)
    for y in (-.946,.825):
        plate("Reeded corner",matte,(gx+dx*(W/2-.037),y,zc),(.094,H-.39,.133),.046,.038)
    disk("Roller · boss",matte,(gx+dx*(W/2+.076),-.04,zc),.31,.176,.024,side)
    disk("Knurl",brass,(gx+dx*(W/2+.224),-.04,zc),.27,.183,.026,side,teeth=54)
    disk("Stop",plaque,(gx+dx*(W/2+.326),-.04,zc),.186,.048,.016,side)
    for j in range(-4,5):
        deck("Fin",brass if j in (-4,4) else dark,
             (gx+dx*2.74,.049+j*.154,zc+H/2),(.53,.056,.032),.025,.014)
for extent,z,w,m in ((W-1.19,5.698,.021,brass),(W-1.26,5.722,.039,plaque)):
    deck("Top rail",m,(gx,0,z),(extent,1.409,w),.122,.016)

# Front view. The digit panels sit in a real aperture behind gold lips.
stats={}
for i,brand in enumerate(["kfc","mcd","both"]):
    z=zc+(1-i)*1.56
    group("0%d · Drum · %s"%(i+4,brand.upper()))
    a,b=last("updates",brand),last("records/control",brand)
    start,end=37+i*36,[85,121,169][i]
    stats[brand]=dict(before=a,after=b,change=a-b,roll=start,lock=end)
    name,hot,off=[("KFC","FF4021","8B170D"),("McD","FFB20E","B4520B"),
                  ("BOTH","2BF4C7","006159")][i]
    enamel=coat(name+" · label",off,.49,.07,.021,emission=.22)
    enamel.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.069
    pigment=coat(name+" · backlit",hot,.405,.02,.1,emission=.16)
    jewel=coat(name+" · pill",hot,.15,.15,.42,emission=.23)
    inset=coat(name+" · backlight",hot,.35,.11,.21,emission=.02)
    print_ink = inset.node_tree.nodes["Principled BSDF"].inputs
    print_ink["Base Color"].default_value=(.009,.013,.018,1)
    print_ink["Specular IOR Level"].default_value=.07
    print_ink["Coat Weight"].default_value=.02
    glow(pigment,[(1,.3),(start-2,.3),(start+4,1.75),(end-3,1.33),(end,3),(end+9,1.44)])
    glow(jewel,[(1,.081),(start-2,.081),(start+2,4.2),(end,4.5),(end+8,2.71)])
    glow(inset,[(1,.005),(end-3,.005),(end,3.74),(end+9,2.25)])
    x=gx
    plate("Station · bezel",brass,(x,-1.295,z),(5.843,1.335,.104),.199,.038)
    plate("Station · face",sea,(x,-1.339,z),(5.739,1.236,.085),.154,.031)
    plate("Station · field",dark,(x,-1.399,z),(5.56,1.066,.106),.126,.04)
    q=gx-2.014
    plate("Inlay · brass",matte,(q,-1.469,z+.095),(1.289,.661,.091),.123,.036)
    plate("Inlay · ceramic",enamel,(q,-1.515,z+.095),(1.211,.595,.061),.093,.027)
    aperture(name,q,-1.55,z+.095,.887 if i==2 else .726,.298,pale)
    for dx in (-1,1):
        plate("Pilot · groove",matte,(q+dx*.424,-1.452,z-.349),(.291,.015,.018),.007,.005)
    plate("Pilot · slot",brass,(q,-1.49,z-.352),(.431,.171,.105),.095,.044)
    sphere("Pilot · LED",jewel,(q,-1.525,z-.352),(.181,.097,.068))
    drum_x=gx+.315
    pitch=.477
    xs=[drum_x+(j-2.5)*pitch+(-.049 if j<3 else .049) for j in range(6)]
    # The panels are .75 from the spindle on a .788 circumscribed pitch circle.
    # Each counter turns backwards, with the least significant drum travelling fastest.
    plate("Brass bezel",matte,(drum_x,-1.458,z),(3.273,.86,.058),.117,.022)
    plate("Well",ink,(drum_x,-1.507,z),(3.204,.791,.057),.082,.023)
    for s in (-1,1):
        plate("Breast",plaque,(drum_x,-1.481,z+s*.538),(3.357,.428,.269),.041,.031)
        plate("Visor",sea,(drum_x,-1.624,z+s*.521),(3.281,.346,.082),.039,.023)
        plate("Louver",matte,(drum_x,-1.677,z+s*.592),(3.137,.036,.034),.015,.011)
        for side_x in (-1,1):
            screw(drum_x+1.532*side_x,-1.662,z+s*.493,.027)
        plate("Lip",brass,(drum_x,-1.652,z+s*.373),(3.18,.109,.135),.032,.025)
        plate("Shadow hood",dark,(drum_x,-1.638,z+s*.291),(3.129,.099,.125),.016,.015)
        for xx in xs:
            plate("Tick",pigment,(xx,-1.723,z+s*.371),(.199,.028,.01),.009,.005)

    for j,(x,d1,d2) in enumerate(zip(xs,str(round(a)),str(round(b)))):
        d1,d2=int(d1),int(d2)
        turns=(d1-d2)%10+[0,0,0,10,10,20][j]
        spindle=obj(f"{name} · 10^{5-j}",pos=(x,-.888,z))
        wheels.append(spindle)
        disk("Wheel",slot,(0,0,0),.738,pitch-.024,.031,side,spindle)
        for k in range(10):
            angle=tau*k/10
            axis=Vector((0,-cos(angle),sin(angle)))
            face=(pi/2-angle,0,0)
            plate("Segment",silk,axis*.742,(pitch-.034,.468,.047),.038,.015,face,spindle)
            if k==1:
                # The default vector typeface draws a pure vertical stroke.
                one=obj("1",pos=axis*.768,angles=face,parent=spindle)
                outline=[(-.12,-.195),(.118,-.195),(.118,-.134),(.05,-.134),
                         (.05,.195),(-.002,.195),(-.118,.116),(-.086,.057),
                         (-.031,.089),(-.031,-.134),(-.12,-.134)]
                numeral=mesh("1 · flag",[(x,y,.003) for x,y in outline],
                             [tuple(range(len(outline)))],pale,parent=one)
                numeral.modifiers.new("Enamel", "SOLIDIFY").thickness=.006
                edge=numeral.modifiers.new("Edge", "BEVEL")
                edge.width,edge.segments=.002,2
            else:
                label(str(k),axis*.768,.279,.391,pale,spindle,face)
        for f in range(1,LAST+1):
            done=end-(5-j)
            t=ease(f,start+(5-j)*2,done)
            spin=d1-turns*t
            if turns and done<f<done+5:
                spin-=.054*sin((f-done)*pi/2)*(5-f+done)/4
            spindle.rotation_euler[0]=spin*tau/10
            spindle.keyframe_insert("rotation_euler",index=0,frame=f)
    unit=gx+2.333
    aperture("km",unit,-1.469,z+.204,.459,.205,cream)
    plate("Saved",slot,(unit,-1.461,z-.124),(.684,.323,.082),.066,.023)
    aperture("-"+str(round(a-b)),unit,-1.509,z-.116,.585,.194,inset)
    for dx in (-1,1):
        for dy in (-1,1):
            screw(gx+dx*2.802,-1.372,z+.411*dy,.039)
    scene.timeline_markers.new(name+" · start",frame=start)
    scene.timeline_markers.new(name+" · lock",frame=end)

scene["kilometers"]=json.dumps(stats,sort_keys=True)
for z in (zc-.782,zc+.782):
    for span in (-1,1):
        plate("Pinstripe",brass,(gx+span*1.772,-1.287,z),(1.931,.024,.019),.01,.005)
    for j in range(4):
        plate("Index",glass,(gx+(j-1.5)*.14,-1.292,z),(.044,.118,.027),.019,.014,(pi/2,.418,0))

group("07 · Behind the counter")
# Two rows of out-of-focus pigeonholes and diffusers.
plate("Dado",blue,(0,10,4),(80,24,1),.7,.2)
for j in range(-14,15):
    x=j*2.04
    plate("Division",dark,(x,8,4),(.163,21,1.9),.08,.061)
    for z in (-1,1.7,4.4,7.1,9.8):
        plate("Box",plaque,(x+1.017,8.41,z),(1.841,2.454,1.493),.199,.131)
        plate("Bead",bronze,(x+1.017,7.637,z),(1.478,.068,.111),.032,.026)
        for k in range(3):
            y=7.322-rng.random()*.3
            if rng.random()>.43:
                bulb=rng.choice([starlight,ruby,inlay,glass,inlay])
                w=rng.uniform(.036,.157)
                sphere("Lights",bulb,(x+.344+k*.509,y,z+.422),(w,.082,w),12,8)
            if rng.random()>.75:
                plate("Glass",inlay,(x+.41+k*.505,7.613,z-.554),(.212,.61,.092),.05,.019)
for z in (1.97,2.135,6.179):
    pipe("Conduit",[(-42,5,z),(42,5,z)],brass,.056)

group("08 · Evening shift")
softbox("Skylight",(-6,-5.4,10.71),(1,0,2),1146,(8.41,4.7),(1,.793,.565))
softbox("Blue hour",(6.13,3,7),(0,0,2),1513,(1.64,7.4),(.192,.647,1))
softbox("Honey rim",(-4.86,4.812,4.86),(-2,0,3),758,(4,.928),(1,.428,.14))
softbox("Counters",(.964,-6.73,3.626),(3,0,2.787),319,(8,.816),(1,.881,.71),False)
softbox("Cradle",(-7.46,-1.93,1.215),(-4,0,2),171,(1,2),(.195,.563,1),False)
softbox("Brass",(7.279,-2.387,.832),(3,0,2),174,(1,3),(1,.315,.071),False)
cam=obj("Dolly",bpy.data.cameras.new("Anastigmat · 62 mm"))
scene.camera=cam
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=10
cam.data.clip_start,cam.data.clip_end=.1,131
cam.data.lens=62
for f in range(1,LAST+1):
    settle=ease(f,-4,57)
    swing=ease(f,-45,222)
    zoom=ease(f,190,256)**1.75
    az=radians(-19+11*settle+12*swing-10*zoom)
    el=radians(21-9*settle-11*swing+12*zoom)
    d=11.9+11.433*settle+1.96*swing-17.41*zoom
    axis=Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
    target=Vector((-3.498+4.06*settle-.92*swing-4.264*zoom,-.594,3.25-.48*settle+.193*swing+.17*zoom))
    cam.location=target+axis*d
    aim(cam,target)
    focus=Vector((atx,-1.776,3.62)).lerp((gx,-1.598,3.055),settle*(1-ease(f,183,227)))
    cam.data.dof.focus_distance=(cam.location-focus).dot(axis)
    cam.data.dof.aperture_fstop=.091+.093*settle-.085*zoom
    for prop in ("location","rotation_euler"):
        cam.keyframe_insert(prop,frame=f)
    for prop in ("dof.focus_distance","dof.aperture_fstop"):
        cam.data.keyframe_insert(prop,frame=f)
comp = bpy.data.node_groups.new('Optics', 'CompositorNodeTree')
scene.compositing_node_group = comp
comp.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
layers = comp.nodes.new('CompositorNodeRLayers')
layers.location = (-330, 0)
glare = comp.nodes.new('CompositorNodeGlare')
glare.inputs['Type'].default_value = 'Fog Glow'
glare.inputs['Size'].default_value = .67
glare.inputs['Threshold'].default_value = .85
glare.inputs['Strength'].default_value = 0.77
output = comp.nodes.new('NodeGroupOutput')
output.location = (330, 0)
comp.links.new(layers.outputs['Image'], glare.inputs['Image'])
comp.links.new(glare.outputs['Image'], output.inputs[0])
for track in (cam,cam.data,spinner,*wheels):
    for channel in track.animation_data.action.layers:
        for strip in channel.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation = "LINEAR"

if args.preview:
    render.resolution_x, render.resolution_y = args.width, round(args.width*9/16)
    scene.eevee.taa_render_samples = args.samples
    for frame in args.preview:
        scene.frame_set(frame)
        render.filepath = str(out / f"key_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    scene.frame_set(182)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"//"
                if space.type == "VIEW_3D":
                    space.region_3d.view_perspective = "CAMERA"
                    space.overlay.show_overlays = False
    assert not bpy.data.libraries
    assert not [p for p in bpy.utils.blend_paths() if p and not p.startswith("//")]
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "shot.blend"), compress=True, relative_remap=False)
