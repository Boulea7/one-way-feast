"""The missing span. Build seven connected miniature camera moves in Blender 5.3."""
import argparse
from math import acos, cos, pi, radians, sin, sqrt, tan, tau
from pathlib import Path
from random import Random
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench import Stock, add, arc, circle, curve, finish, key, lamp, mix, rgb, section, smooth

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path)
parser.add_argument("--fraction", type=float, default=.96634, help="Saved distance / centre distance")
parser.add_argument("--preview", type=int, nargs="+")
parser.add_argument("--scale", type=int, default=33, help="Preview percentage")
parser.add_argument("--samples", type=int, default=6, help="Preview samples")
parser.add_argument("--save", action="store_true", help="Also save when rendering previews")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
if not (0 < args.fraction < 1):
    parser.error("The travel fraction must be strictly between 0 and 1.")
if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Run this builder from a clean background Blender process.")
work = args.directory.resolve()
work.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.name = "The missing span • a mechanical comparison"
scene.frame_start,scene.frame_end = 1,624
rr = scene.render
rr.engine = "BLENDER_EEVEE"
rr.fps = 24
rr.resolution_x, rr.resolution_y, rr.resolution_percentage = 3840,2160,100
rr.image_settings.file_format,rr.image_settings.color_mode,rr.image_settings.color_depth = "PNG","RGB","8"
rr.image_settings.compression = 15
rr.filepath = "//frames/shot_"
rr.threads_mode, rr.threads = "FIXED",2
rr.use_stamp_filename = False
rr.use_motion_blur = True
rr.motion_blur_shutter = .28
ee = scene.eevee
ee.taa_render_samples = 18
ee.shadow_pool_size = "1024"
ee.shadow_ray_count, ee.shadow_step_count = 2, 8
ee.motion_blur_steps = 1
ee.use_fast_gi = True
ee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
ee.fast_gi_distance = .64
ee.fast_gi_ray_count = 2
ee.bokeh_max_size = 125
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Blue hour")
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.020,.041,.076,1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .74
rng = Random(52071)
r = rng.uniform
Z = 3.47  # centreline of both bodies
L = 10.0
RAIL = 1.28
TRACK = -1.18
HALF = .146
scene["centre_span"] = L
scene["travel_fraction"] = args.fraction
scene["rail_height"] = RAIL
scene["datum_height"] = Z
scene["geometry_note"] = "Compare vertical projections of the two centres. Both bodies enlarged."
scene["stop_frame"] = 493


def travel(f):
    # A positive velocity plateau, eased take-up and a gentle mechanical stop.
    t = curve(f, [(239,0,0),(273,.053,.0033),(375,.565,.00545),
                  (454,.945,.00315),(493,1,0)])
    return L*args.fraction*t


brass = finish("Gilded bronze","d99b51",.269,.82,.18,grain=116.,brush=(1,1,.14))
honey = finish("Polished arris","ffcd75",.203,.85,.3)
copper = finish("Rose copper","b36131",.31,.77,.14,grain=89.)
burnt = finish("Patinated undercut","673816",.356,.62)
tarnish = finish("Dark brass","74543e",.376,.77)
nickel = finish("Watch spring","c6d8d9",.24,.82)
blue = finish("Cobalt lacquer","0a3040",.28,.38,.52,grain=183.)
black = finish("Japanned ebony","17191e",.317,.27,.51)
slot = finish("Flocked lining","070e18",.71)
cream = finish("Bone china","fff2d9",.31,.04,.29,grain=116.)
pearl = finish("Moonstone","e8eeec",.318,.16,.41,.17)
rim = finish("Illuminated index","ffdb81",.26,.54,.3,.95)
wax = finish("Vermilion lacquer","df0515",.23,.19,.52,.09)
garnet = finish("Garnet bearing","a60d12",.18,.38,.59,.2)
saffron = finish("Marigold lacquer","ffb812",.24,.13,.48,.115)
lapis = finish("Lapis cabochon","056486",.17,.36,.65,.04)
page = finish("Deckle","f9dca1",.53,grain=92.)
stars = [finish("Pin light "+str(j),col,.38,.02,.02,emit)
         for j,(col,emit) in enumerate([("ffd18b",6.1),("fff1d7",3.),("bddeff",2.1),
                                      ("829fbb",.85),("ffd486",1.54),("c2986e",.43)])]


def packed(name, raw=False):
    name += ".png"
    if name in bpy.data.images:
        return bpy.data.images[name]
    payload = (work/name).read_bytes()
    image = bpy.data.images.new(name,width=1,height=1)
    image.source = "FILE"
    image.filepath = "//"+name
    image.pack(data=payload,data_len=len(payload))
    if raw:
        image.colorspace_settings.name = "Non-Color"
    return image


def print_stock(brand, gate=None):
    mat = finish(("Ribbon • " if gate else "Ticket • ")+brand,
                 "f9bd0a" if brand=="wafer" else "e00027",.44,.04,.16)
    nodes,links = mat.node_tree.nodes,mat.node_tree.links
    p = nodes["Principled BSDF"].inputs
    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-680,240)
    tex.image = packed(brand)
    coord = nodes.new("ShaderNodeTexCoord")
    coord.location = (-1630,190)
    delta = nodes.new("ShaderNodeVectorMath")
    delta.location = (-916,230)
    delta.operation = "ADD"
    if gate:
        coord.object = gate
        sep = nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-1450,210)
        compose = nodes.new("ShaderNodeCombineXYZ")
        compose.location = (-1270,210)
        scale = nodes.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = (1/(HALF*6),1/HALF,0)
        scale.location = (-1090,230)
        links.new(coord.outputs["Object"],sep.inputs[0])
        links.new(sep.outputs["X"],compose.inputs["X"])
        links.new(sep.outputs["Z"],compose.inputs["Y"])
        links.new(compose.outputs[0],scale.inputs[0])
        links.new(scale.outputs[0],delta.inputs[0])
        delta.inputs[1].default_value = (.06,0,0)
    else:
        links.new(coord.outputs["UV"],delta.inputs[0])
        for frame,x in ((1,0),(144,-.029*143/(4*.435))):
            delta.inputs[1].default_value = (x,0,0)
            key(delta.inputs[1],frame,"default_value")
    links.new(delta.outputs[0],tex.inputs[0])
    links.new(tex.outputs[0],p["Base Color"])
    links.new(tex.outputs[0],p["Emission Color"])
    p["Emission Strength"].default_value = .24 if gate else .105
    bump = nodes.new("ShaderNodeBump")
    bump.location = (-320,-290)
    bump.inputs["Distance"].default_value = .0018
    bump.inputs["Strength"].default_value = .55
    links.new(tex.outputs[0],bump.inputs["Height"])
    fibre = nodes.new("ShaderNodeTexNoise")
    fibre.location = (-720,-345)
    fibre.inputs["Scale"].default_value = 143
    fibre.inputs["Detail"].default_value = 2
    grain = nodes.new("ShaderNodeBump")
    grain.location = (-505,-345)
    grain.inputs["Distance"].default_value = .0011
    grain.inputs["Strength"].default_value = .23
    links.new(delta.outputs[0],fibre.inputs[0])
    links.new(fibre.outputs["Fac"],grain.inputs["Height"])
    links.new(grain.outputs["Normal"],bump.inputs["Normal"])
    links.new(bump.outputs["Normal"],p["Normal"])
    return mat


def orb(name, radius, plate, height, parent, n=256, moon=False):
    relief = packed(height,True)
    mat = finish(name, "ede0c9" if moon else "294557",.62 if moon else .337,
                 .07 if moon else .32,.08 if moon else .36)
    tree = mat.node_tree
    p = tree.nodes["Principled BSDF"].inputs
    texture = tree.nodes.new("ShaderNodeTexImage")
    texture.location = (-904,246)
    texture.image = packed(plate)
    emboss = tree.nodes.new("ShaderNodeTexImage")
    emboss.location = (-904,-120)
    emboss.image = relief
    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (-420,-175)
    bump.inputs["Distance"].default_value = .022 if moon else .012
    bump.inputs["Strength"].default_value = .93 if moon else .53
    tree.links.new(emboss.outputs[0],bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"],p["Normal"])
    tree.links.new(texture.outputs[0],p["Base Color"])
    tree.links.new(texture.outputs[0],p["Emission Color"])
    p["Emission Strength"].default_value = .118 if moon else .073
    # Coarser relief is physical. Fine coastlines and impact scars use the same
    # height map in the material. The values are ornamental, not elevation data.
    pixels = np.empty(len(relief.pixels),np.float32)
    relief.pixels.foreach_get(pixels)
    width,height = relief.size
    assert width > 2048 and height == width//2
    map_z = pixels.reshape((height,width,4))[:,:,0]
    kit = Stock()
    uv = []
    k = n//2
    for j in range(k+1):
        v = j/k
        a = (v-.5)*pi
        for i in range(n+1):
            u = i/n
            t = (u-.5)*tau
            relief_value = map_z[min(height-1,int(v*height)),int(u*width)%width]
            fade = smooth(min(v,1-v),0,.063)
            dist = radius*(1+fade*(.049*(relief_value-.535) if moon else .008*relief_value))
            kit.v.append((dist*cos(a)*sin(t), -dist*cos(a)*cos(t), dist*sin(a)))
            uv.append((u,v))
            if i and j:
                q = j*(n+1)+i
                kit.face((q-n-2,q-n-1,q,q-1),mat,True)
    ob = kit.make(name,parent=parent)
    layer = ob.data.uv_layers.new(name="Plate")
    layer.data.foreach_set("uv",[c for face in kit.faces for idx in face for c in uv[idx]])
    return ob


def screw(kit, loc, radius, angle, axis="F"):
    x,y,z = loc
    kit.drum(honey,loc,radius,.036,axis,.006,n=20)
    face = (x,y-.0184,z) if axis=="F" else (x,y,z+.0184)
    kit.box(burnt,face,(1.57*radius,.19*radius,.001),angle,axis)


def wheel(name, n, module, axis_root, loc, phase, speed, yoke=6, metal=brass, jewel=garnet):
    """A drilled spur wheel. Approximate involute flanks, relieved tips and roots."""
    hub = add(name,loc,axis_root)
    hub["teeth"] = n
    hub["module"] = module
    pitch = module*n/2
    base = pitch*cos(radians(20))
    foot, tip = pitch-1.16*module,pitch+.885*module
    h = min(.112,pitch*.26)
    bore = foot-.132*pitch
    ring = Stock()
    path = []
    def halfwidth(a):
        angle = acos(min(1,base/a))
        return (.47*pi/n) + tan(radians(20))-radians(20)-tan(angle)+angle
    for i in range(n):
        t = tau*i/n
        low = max(base,foot+.19*module)
        path.extend([(t-pi/n,foot),(t-halfwidth(low)-.19/n,foot)])
        radii = [low,(low+pitch)/2,pitch,(tip+pitch)/2,tip]
        path.extend((t-halfwidth(a),a) for a in radii)
        path.extend((t+halfwidth(a),a) for a in reversed(radii))
        path.append((t+halfwidth(low)+.19/n,foot))
    for t,rad in path:
        for d,b in ((bore,h/2),(rad,h/2),(rad,-h/2),(bore,-h/2)):
            ring.v.append((d*cos(t),b,d*sin(t)))
    for i in range(len(path)):
        a,b = 4*i,4*((i+1)%len(path))
        for j in range(4):
            k = (j+1)%4
            ring.face((a+j,b+j,b+k,a+k),metal)
    ring.make("Cut brass • "+name,parent=hub,bevel=min(.0031,.047*module))
    block,cap = Stock(),Stock()
    for i in range(yoke):
        angle = tau*i/yoke
        block.spoke(metal,(0,0,0),angle,pitch*.177,bore+.009,
                    pitch*.135,h*.72,"F",pitch*.071)
        block.spoke(honey,(0,-h*.37,0),angle,pitch*.27,bore,
                    pitch*.028,h*.097,"F",pitch*.012)
        cap.drum(burnt,((bore+.06*pitch)*cos(angle),-h/2,(bore+.06*pitch)*sin(angle)),
                 .033*pitch,.003,"F",n=16)
    block.make("Spokes • "+name,parent=hub,bevel=.0039)
    cap.annulus(honey,(0,-h/2,0),bore,bore+.019*pitch,.013,"F",n=104)
    cap.annulus(burnt,(0,-h/2,0),foot-.023*pitch,foot-.011*pitch,.003,"F",n=104)
    cap.drum(copper,(0,0,0),pitch*.26,h*1.45,"F",.009,n=64)
    cap.drum(black,(0,-h*.7,0),pitch*.209,.045,"F",.007,n=64)
    cap.annulus(honey,(0,-h*.7-.02,0),pitch*.147,pitch*.207,.036,"F",.005,n=64)
    cap.sphere(jewel,(0,-h*.7-.024,0),pitch*.15,36,"F",.63)
    cap.make("Cabochon • "+name,parent=hub)
    for f in (1,145,239,493,624):
        hub.rotation_euler.y = -phase-speed*(f-1)
        key(hub,f,"rotation_euler")
    # Keep angular speed exact, including the match at the ends of a gear train.
    for layer in hub.animation_data.action.layers:
        for strip in layer.strips:
            for channel in strip.channelbags:
                for channel_curve in channel.fcurves:
                    for pt in channel_curve.keyframe_points:
                        pt.interpolation = "LINEAR"
    return hub


# Opening cutaway, on the same watchmaker's bench as the full model.
section("01  •  The two feeds")
CUTAWAY = -42.
press = add("Paper transport",(CUTAWAY,0,0))
kit = Stock()
kit.box(black,(1,.02,-1.28),(11.,5.,.28),rounded=.68)
kit.box(brass,(1,.02,-1.146),(10.87,4.87,.061),rounded=.63)
kit.box(blue,(1,.02,-1.09),(10.7,4.7,.074),rounded=.58)
kit.box(black,(.58,1.47,.01),(10.5,.4,2.56),rounded=.18)
for i in range(35):
    x = -.1+(i-17)*.27
    kit.box(tarnish if i%3 else brass,(x,1.23,.01),(.082,.075,2.45),rounded=.034)
for z in (-.94,.91,1.034):
    kit.rod(brass,(-4.,1.16,z),(5.7,1.16,z),.043,24)
kit.make("Blue enamel deck",parent=press,bevel=.012)

# Each strip has arclength UVs. Printed marks follow the circumference continuously
# onto the free paper. The tiny height difference leaves a real seam at the outlet.
for x,y,z,sign,brand,accent in [(-1.11,.024,.493,1,"wafer",saffron),
                                 (-.454,-.285,-.493,-1,"carton",wax)]:
    rad = .826
    stock = print_stock(brand)
    w = .435
    path = [(x+rad*sin(a),y-rad*cos(a),z) for a in (-tau+tau*i/172 for i in range(173))]
    for i in range(1,111):
        q = mix(x,3.795,i/110)
        t = smooth(q,.153,2.15)
        path.append((q,mix(y-rad,-.993,t),mix(z,sign*.219,t)))
    web = Stock()
    uv = []
    dist = -tau*rad
    for i,(u,v,h) in enumerate(path):
        if i:
            dist += (Vector(path[i])-Vector(path[i-1])).length
        web.v.extend(((u,v,h-w/2),(u,v,h+w/2)))
        uv.extend(((dist/(4*w),0),(dist/(4*w),1)))
        if i:
            web.face((2*i-2,2*i,2*i+1,2*i-1),stock,True)
    ob = web.make("Gold feed" if sign>0 else "Red feed",parent=press)
    uvmap = ob.data.uv_layers.new(name="Feed length")
    uvmap.data.foreach_set("uv",[c for face in web.faces for idx in face for c in uv[idx]])
    solid = ob.modifiers.new("Paper stock","SOLIDIFY")
    solid.thickness = .005
    solid.offset = -1
    cap = add("Feed spindle",(x,y,z),press)
    components = Stock()
    components.drum(page,(0,0,0),rad-.003,w,b=.003,n=152)
    components.drum(burnt,(0,0,0),.191,.747,b=.012)
    for side in (-1,1):
        for i in range(39):
            a = .375+.0115*i
            components.annulus(cream if i%4 else brass,(0,0,side*(w/2+.0009)),
                               a,a+.0027,.0015,n=96)
        components.drum(copper,(0,0,side*.231),.418,.036,b=.009,n=80)
        components.drum(black,(0,0,side*.253),.378,.028,b=.006,n=80)
        components.drum(accent,(0,0,side*.27),.312,.024,b=.005,n=80)
        components.annulus(honey,(0,0,side*.279),.31,.34,.017,b=.004,n=80)
        components.drum(brass,(0,0,side*.307),.196,.096,b=.011,n=80)
        components.drum(nickel,(0,0,side*.364),.117,.061,b=.007)
        for i,(a,b) in enumerate(circle(8)):
            screw(components,(.253*a,.253*b,side*.282),.026,i*.743,"Z")
            components.spoke(brass,(0,0,side*.242),i*tau/8,.367,.788,.108,.03,"Z",.053)
        components.annulus(brass,(0,0,side*.241),.759,.798,.053,b=.006,n=128)
        components.annulus(honey,(0,0,side*.266),.778,.792,.011,n=128)
    components.make("Filigree take-up",parent=cap)
    pillar = Stock()
    pillar.drum(brass,(x,y,(z-1.05)/2),.092,z+1.05,b=.009)
    pillar.drum(burnt,(x,y,-.995),.204,.103,b=.021)
    pillar.drum(brass,(x,y,-.946),.165,.026,b=.004)
    pillar.make("Feed arbor",parent=press)
    for f in (1,144):
        cap.rotation_euler.z = .029*(f-1)/rad
        key(cap,f,"rotation_euler")

for x,cy,rad in [(2.26,-.824,.163),(2.62,-1.169,.17),(3.52,-.807,.18)]:
    pivot = add("Pressure roll",(x,cy,0),press)
    kit = Stock()
    kit.drum(copper,(0,0,0),rad-.009,1.47,b=.015,n=64)
    kit.drum(cream,(0,0,0),rad,1.022,b=.008,n=72)
    kit.annulus(brass,(0,0,0),rad-.004,rad+.002,.039,n=60)
    for side in (-1,1):
        for h,radius,t,m in [(.498,rad+.009,.067,brass),(.58,rad+.076,.113,black),
                          (.635,rad+.057,.039,honey),(.66,rad-.002,.049,brass),
                          (.691,rad-.056,.047,tarnish)]:
            kit.drum(m,(0,0,h*side),radius,t,b=.005,n=48)
        kit.drum(nickel,(0,0,side*.756),.071,.17,b=.003)
    for a in range(0,360,15):
        kit.spoke(honey,(0,0,.584),radians(a),rad+.066,rad+.085,.029,.073,"Z")
    kit.make("Knurled grip",parent=pivot)
    for f in (1,144):
        pivot.rotation_euler.z = (.029*(f-1)/rad)*(1 if cy>-.993 else -1)
        key(pivot,f,"rotation_euler")
    kit = Stock()
    kit.drum(brass,(x,cy,-.923),.104,.302,b=.013)
    kit.drum(black,(x,cy,-.978),.187,.135,b=.012)
    kit.drum(honey,(x,cy,-.898),.166,.046,b=.009)
    kit.make("Pressure foot",parent=press)

section("02  •  Gear train")
# A pair of gears with common circular pitch. Their counter-rotation matches
# tangential velocities and the tooth on the first faces a space on the second.
PITCH = .046
A = (4.712,-1.086,.058)
ANGLE = radians(19)
PAIR = (40+22)*PITCH/2
B = (A[0]+PAIR*cos(ANGLE),A[1],A[2]+PAIR*sin(ANGLE))
wheel("Great wheel",40,PITCH,press,A,ANGLE,.022,7,brass,lapis)
wheel("Reversing pinion",22,PITCH,press,B,ANGLE+pi+pi/22,-.022*40/22,5,copper)
wheel("Hidden arbor",37,.052,press,(5.46,-.724,.285),.04,-.013,6,copper)
wheel("Escapement",24,.049,press,(4.11,-.617,-.329),.02,.041,5,brass)
wheel("Power reserve",56,.052,press,(4.14,-.367,1.18),.11,.008,9,tarnish)
kit = Stock()
for x,y,z in (A,B):
    kit.rod(nickel,(x,1.187,z),(x,y,z),.097,28)
kit.box(blue,(6.113,-.215,-.061),(.527,.238,2.13),rounded=.134)
for side in (-1,1):
    kit.box(brass,(3.817,-.966,side*.525),(.188,.462,.076),rounded=.043)
    kit.box(honey,(3.817,-1.173,side*.526),(.179,.036,.091),rounded=.015)
kit.box(blue,(3.852,-.936,.013),(.117,.24,1.037),rounded=.031)
kit.make("Rail guides",parent=press,bevel=.007)
# An iris of nested jewels, matched into the next shot of the globe.
great = bpy.data.objects["Great wheel"]
kit = Stock()
kit.annulus(brass,(0,-.169,0),.211,.313,.063,"F",.009,n=90)
kit.annulus(blue,(0,-.206,0),.232,.299,.023,"F",.005,n=90)
kit.annulus(honey,(0,-.224,0),.212,.231,.026,"F",.005,n=90)
kit.sphere(lapis,(0,-.202,0),.214,64,"F",.689)
for j,(x,y) in enumerate(circle(60)):
    kit.spoke(honey,(0,-.219,0),j*tau/60,.24 if j%5==0 else .269,.29,
              .008 if j%5 else .013,.004)
kit.make("Minute register",parent=great)
for i in range(115):
    x,y,z = r(-5,9),r(1.9,7.1),r(-1.1,4.7)
    if i == 0:
        kit = Stock()
    kit.sphere(rng.choice(stars[:4]),(x,y,z),r(.012,.097),8)
kit.make("Workshop bokeh",parent=press)
lamp("Print key",(-1,-3.2,3.47),(-.3,-.85,.02),"ffe1ab",249,2.81,True,press)
lamp("Burning edge",(-2.65,.703,1.16),(-.1,0,.1),"ff9b35",301,(.72,2.5),True,press)
lamp("Rim on gears",(5.67,-.21,2.36),(5.4,-1,.32),"ffc251",198,(2.5,.48),True,press)
lamp("Card reflection",(3.9,-4.1,2.),(4.4,-.9,.23),"ffe4c4",167,(1.49,2.5),False,press)
lamp("Cool reflection",(4.02,-3.11,-.72),(4.7,-1,.1),"70c8ff",71,(4.1,.26),False,press)
lamp("Crown blue",(1.55,.45,3.3),(1.32,-1,0),"88dfff",141,(3.07,1.82),False,press)


# Earth and Moon share a common centre height and are mounted over two plumb lines.
section("03  •  Atlas and armillary")
earth = add("Earth datum",(0,0,Z))
tilt = add("Oblique spindle",parent=earth)
tilt.rotation_euler.y = radians(21.)
globe = orb("Earth • inlaid relief",1.317,"meridian","landform",tilt,288)
for f,a in [(1,-7),(145,-21),(221,-50),(337,-85),(493,-113),(624,-132)]:
    globe.rotation_euler.z = radians(a)
    key(globe,f,"rotation_euler")
kit = Stock()
for side in (-1,1):
    for off,rad,height,m in [(1.314,.145,.04,copper),(1.345,.114,.038,honey),
                             (1.398,.066,.093,brass),(1.464,.098,.068,honey),
                             (1.51,.123,.029,black),(1.544,.081,.083,brass),
                             (1.628,.052,.154,nickel),(1.725,.095,.07,copper),
                             (1.76,.07,.023,honey)]:
        kit.drum(m,(0,0,side*off),rad,height,b=.004,n=36)
    kit.sphere(garnet,(0,0,side*1.787),.053,24)
kit.make("North and south pivots",parent=tilt)
kit = Stock()
kit.annulus(brass,(0,0,0),1.505,1.69,.146,"F",.018,n=212)
kit.annulus(blue,(0,-.076,0),1.536,1.658,.021,"F",.006,n=212)
kit.annulus(honey,(0,-.092,0),1.533,1.547,.019,"F",.004,n=212)
kit.annulus(honey,(0,-.092,0),1.65,1.665,.019,"F",.004,n=212)
kit.annulus(copper,(0,.067,0),1.696,1.722,.054,"F",.008,n=212)
for i in range(180):
    t = tau*i/180
    q = i%15
    if q == 0:
        c = (1.598*cos(t),-.099,1.598*sin(t))
        kit.star(rim,c,.048,.016,8,.34,angle=t)
    elif q%5 == 0:
        kit.spoke(rim,(0,-.09,0),t,1.56,1.639,.018,.008)
    else:
        kit.spoke(honey,(0,-.09,0),t,1.553,1.598,.009,.008)
kit.make("Equinoctial dial",parent=earth)
# A curved rear cage catches the edge light. Two front needles carry the brand colours.
for i,(rx,rz,rad) in enumerate([(73,17,1.54),(101,-28,1.694)]):
    hoop = add("Inclined orbit",parent=earth)
    hoop.rotation_euler = Euler((radians(90-rx),radians(rz),0),"XYZ")
    arc("Copper track",[(rad*a,rad*b,0.) for a,b in circle(208)],
        brass if not i else honey,.011 if not i else .009,hoop,True)
    shuttle = add("Travelling bead",parent=hoop)
    kit = Stock()
    kit.sphere(saffron if not i else wax,(rad,0,0),.071 if not i else .064,32)
    for side in (-1,1):
        kit.rod(copper,(rad,.052*side,0),(rad,.099*side,0),.042,20,.024)
        kit.rod(honey,(rad,.048*side,0),(rad,.062*side,0),.051,24)
    kit.make("Orbit marker",parent=shuttle)
    for f in (1,145,239,385,493,624):
        angle = (-.831+.0192*(f-145)) if i==0 else (-2.412-.0144*(f-145))
        shuttle.rotation_euler.z = angle
        key(shuttle,f,"rotation_euler")
# Nested arcs behind the atlas, with clearance for the full sphere.
for angle,rad in ((-.09,1.477),(.67,1.514)):
    arc("Rear meridian",[(rad*a*sin(angle),rad*a*cos(angle),rad*b)
                         for a,b in circle(80,-pi/2,pi/2)],copper,.022,earth)

section("04  •  The porcelain satellite")
moon = add("Moon datum",(L,0,Z))
luna = orb("Moon • porcelain relief",.705,"luna","kaolin",moon,320,True)
luna.rotation_euler.y = radians(-8.)
for f,a in ((1,-64),(241,-47),(385,-25),(493,-7),(624,13)):
    luna.rotation_euler.z = radians(a)
    key(luna,f,"rotation_euler")
kit = Stock()
kit.annulus(honey,(0,.115,0),.836,.869,.067,"F",.007,n=164)
kit.annulus(copper,(0,.12,0),.882,.892,.022,"F",n=164)
# A graduated cradle, thinner above the horizon.
kit.annulus(brass,(0,.031,0),.813,.971,.135,"F",.011,n=122,
            start=radians(158),end=radians(382))
kit.annulus(blue,(0,-.039,0),.849,.942,.036,"F",.007,n=122,
            start=radians(159),end=radians(381))
for i in range(87):
    t = radians(162.5+2.5*i)
    kit.spoke(honey if i%4 else rim,(0,-.062,0),t,.862,
              .927 if i%4==0 else .897,.013 if i%4==0 else .007,.009)
for side in (-1,1):
    kit.rod(brass,(side*.702,0,0),(side*.861,0,0),.043,28)
    kit.rod(honey,(side*.737,0,0),(side*.768,0,0),.072,28)
    kit.drum(copper,(.892*side,-.054,0),.096,.119,"F",.015)
    kit.drum(honey,(.892*side,-.115,0),.072,.036,"F",.008)
    kit.sphere(garnet,(.892*side,-.13,0),.052,24,"F",.71)
kit.make("Crescent cradle",parent=moon)
halo = add("Lunar ring",parent=moon)
kit = Stock()
for i in range(12):
    t = i*pi/12+pi/24
    c = (.917*cos(t),.149,.917*sin(t))
    if i%3:
        kit.sphere(honey,c,.013,12)
    else:
        kit.star(brass,c,.069,.012,8,.264,angle=t)
kit.make("Sprinkled gold",parent=halo)

section("05  •  Ebonised chassis")
# Raised tumbler feet and a layered bed. The gold rule in front is on its own plane.
def walnut():
    wood = finish("Oiled walnut","4f2516",.328,.074,.18)
    tree = wood.node_tree
    n,l = tree.nodes,tree.links
    coord = n.new("ShaderNodeTexCoord")
    coord.location = (-1240,211)
    factors = n.new("ShaderNodeVectorMath")
    factors.location = (-1020,211)
    factors.operation = "MULTIPLY"
    factors.inputs[1].default_value = (.47,9.,18.7)
    curls = n.new("ShaderNodeTexNoise")
    curls.location = (-810,211)
    curls.inputs["Scale"].default_value = 1.52
    curls.inputs["Detail"].default_value = 4.5
    curls.inputs["Roughness"].default_value = .59
    curls.inputs["Distortion"].default_value = .93
    tones = n.new("ShaderNodeValToRGB")
    tones.location = (-563,215)
    a,b = tones.color_ramp.elements
    a.position,a.color=.222,(*rgb("261217"),1)
    b.position,b.color=.762,(*rgb("9b4d24"),1)
    c = tones.color_ramp.elements.new(.515)
    c.color = (*rgb("5c2b1b"),1)
    bump = n.new("ShaderNodeBump")
    bump.location = (-412,-112)
    bump.inputs["Distance"].default_value = .0067
    bump.inputs["Strength"].default_value = .33
    l.new(coord.outputs["Object"],factors.inputs[0])
    l.new(factors.outputs[0],curls.inputs["Vector"])
    l.new(curls.outputs["Fac"],tones.inputs["Fac"])
    l.new(tones.outputs["Color"],n["Principled BSDF"].inputs["Base Color"])
    l.new(curls.outputs["Fac"],bump.inputs["Height"])
    l.new(bump.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    return wood


wood = walnut()
kit = Stock()
kit.box(wood,(3.,1.,-.23),(49,18,.45),rounded=.65)
kit.make("Worktop",bevel=.027)
kit = Stock()
for x in (-.848,3.,7.,10.494):
    for y in (-.957,.957):
        kit.revolve(brass,(x,y,0),[(.246,0),(.279,.026),(.271,.079),(.187,.102),
                    (.164,.138),(.197,.185),(.273,.213),(.279,.246)])
        kit.drum(black,(x,y,.045),.282,.037,b=.006)
kit.make("Pad feet")
kit = Stock()
for m,depth,width,h,z,turn in [(burnt,3.06,13.438,.129,.26,.56),
                                (honey,3.03,13.43,.043,.333,.57),
                                (black,2.965,13.331,.318,.506,.52),
                                (wood,2.946,13.319,.228,.524,.51),
                                (brass,3.041,13.404,.08,.691,.585),
                                (black,3.073,13.521,.091,.757,.59),
                                (honey,2.99,13.42,.043,.815,.558),
                                (blue,2.936,13.355,.063,.856,.521)]:
    kit.box(m,(4.71,0,z),(width,depth,h),rounded=turn,n=12)
kit.make("Black lacquer case",bevel=.012)
kit = Stock()
kit.box(blue,(4.71,-1.483,.517),(12.22,.207,.026),axis="F",rounded=.09)
for z in (.415,.621):
    kit.rod(brass,(-1.266,-1.501,z),(10.69,-1.501,z),.009,8)
for i in range(141):
    x = 4.71+(i-70)*.084
    if i%14==0:
        screw(kit,(x,-1.502,.521),.058,.773*i)
    elif i%7==0:
        kit.star(honey,(x,-1.505,.517),.065,.011)
    else:
        kit.box(tarnish,(x,-1.508,.52),(.026,.123,.023),axis="F",rounded=.009,n=2)
kit.make("Fluted frieze")
kit = Stock()
for center,y,diameter in [(0.,0.,1.15),(L,0.,.83)]:
    k = diameter
    for z,rad,h,m in [(.913,k,.052,copper),(.955,k-.041,.062,brass),
                     (1.036,k-.09,.124,black),(1.117,k-.109,.046,honey),
                     (1.17,k-.172,.063,copper),(1.229,k-.252,.066,blue)]:
        kit.drum(m,(center,y,z),rad,h,b=.011,n=104)
    for j,(a,b) in enumerate(circle(60)):
        kit.drum(honey,(center+(k-.094)*a,y+(k-.094)*b,1.037),.014,.106,n=8)
    hmax = 1.877 if center==0 else 2.58
    kit.revolve(brass,(center,y,0),[(k*.498,1.246),(k*.486,1.293),(.212,1.368),
                (.146,1.493),(.141,hmax-.19),(.189,hmax-.134),(.214,hmax-.071),(.17,hmax)],
                n=72)
    for level,radius,height,m in [(1.371,.23,.043,copper),(1.438,.21,.051,honey),
                                  (1.498,.186,.072,black),(hmax-.221,.173,.07,black),
                                  (hmax-.153,.185,.041,honey),(hmax-.087,.216,.053,copper)]:
        kit.drum(m,(center,y,level),radius,height,b=.006,n=64)
    if center:
        kit.drum(blue,(center,y,2.016),.158,.618,b=.011,n=64)
        for side in (-1,1):
            kit.drum(honey,(center,y,2.016+side*.293),.174,.029,b=.005,n=64)
        for t in range(12):
            a = tau*t/12
            kit.drum(brass,(center+.156*sin(a),y-.156*cos(a),2.016),.011,.568,n=12)
kit.make("Turned and fluted columns")
# Paired registering sights are physically in line with the centres.
kit = Stock()
for x,height in [(0,1.794),(L,2.511)]:
    kit.box(brass,(x,-.561,1.534),(.212,1.124,.139),rounded=.027)
    kit.box(black,(x,-1.067,(height+1.497)/2),(.108,.081,height-1.497),rounded=.023)
    kit.box(rim,(x,-1.115,(height+1.497)/2),(.021,.018,height-1.497))
    kit.rod(brass,(x,-.05,height),(x,-1.061,height),.042,20)
    kit.drum(honey,(x,-1.094,height),.06,.095,"F",.006)
    kit.sphere(garnet,(x,-1.14,height),.039,22,"F",.52)
kit.make("Two plumb lines")


section("06  •  The comparison rule")
kit = Stock()
kit.box(black,(L/2,-1.024,1.237),(L+.72,.217,.728),rounded=.076)
kit.box(blue,(L/2,-1.122,1.227),(L+.632,.671,.048),axis="F",rounded=.065)
kit.box(slot,(L/2,-1.151,RAIL),(L+.042,2*HALF+.033,.027),axis="F",rounded=.009)
for z,m,rad in [(1.56,brass,.044),(1.499,honey,.011),(1.454,copper,.013),
                (1.105,brass,.014),(.939,honey,.009),(.89,brass,.035)]:
    kit.rod(m,(-.212,-1.146,z),(L+.212,-1.146,z),rad,24)
for x,side in [(0,-1),(L,1)]:
    kit.box(brass,(x+side*.147,-1.16,1.243),(.294,.748,.13),axis="F",rounded=.058)
    kit.box(blue,(x+side*.154,-1.23,1.243),(.204,.651,.041),axis="F",rounded=.037)
    for z in (1.005,1.5):
        screw(kit,(x+.154*side,-1.25,z),.057,1.17+side)
    kit.drum(copper,(x+side*.154,-1.244,RAIL),.101,.058,"F",.007)
    kit.drum(black,(x+side*.154,-1.277,RAIL),.083,.029,"F",.006)
    kit.sphere(lapis if x==0 else pearl,(x+side*.154,-1.303,RAIL),.06,28,"F",.69)
kit.make("Anodised channel")
kit = Stock()
for i in range(101):
    x = i*L/100
    h = .133 if i%10==0 else .099 if i%5==0 else .054
    w = .021 if i%10==0 else .014 if i%5==0 else .009
    kit.box(cream if i%5 else rim,(x,-1.159,1.085-h/2),(w,.014,h))
    if i%10==0:
        kit.star(honey,(x,-1.172,1.474),.024,.005,4,.49)
    else:
        kit.box(honey,(x,-1.158,1.475),(.006,.009,.036 if i%5 else .047))
for x,side in [(0,-1),(L,1)]:
    kit.box(rim,(x+side*.009,-1.229,RAIL),(.018,.034,.598))
    kit.prism(rim,(x,-1.246,1.547),[(-.05,.046),(0,-.016),(.05,.046)],.023,"F")
    kit.prism(rim,(x,-1.242,.957),[(-.05,-.043),(.05,-.043),(0,.026)],.023,"F")
kit.make("One hundred divisions")
leading = add("End of saved span",(0,TRACK,RAIL))
belt = Stock()
for j,brand in enumerate(("carton","wafer")):
    mat = print_stock(brand,leading)
    z = (j-1)*HALF
    first = len(belt.v)
    belt.v.extend(((0,0,z),(1.,0,z),(1.,0,z+HALF),(0,0,z+HALF)))
    belt.face(range(first,first+4),mat)
ribbon = belt.make("Distance ribbon",(0,TRACK,RAIL))
thickness = ribbon.modifiers.new("Creased stock","SOLIDIFY")
thickness.thickness = .008
thickness.offset = -1
kit = Stock()
kit.box(copper,(-.061,-.004,0),(.118,.336,.058),axis="F",rounded=.014)
kit.box(brass,(-.06,-.034,0),(.12,.325,.023),axis="F",rounded=.012)
kit.box(black,(-.068,-.049,0),(.078,.266,.017),axis="F",rounded=.018)
kit.box(rim,(-.009,-.056,0),(.018,.018,.314))
for z in (-.096,.096):
    screw(kit,(-.069,-.066,z),.024,pi/4)
kit.drum(honey,(-.068,-.056,0),.055,.048,"F",.007,n=44)
kit.sphere(garnet,(-.068,-.084,0),.042,28,"F",.61)
kit.make("Sliding index",parent=leading)
for f in range(239,495):
    distance = travel(f)
    leading.location.x = distance
    ribbon.scale.x = max(.000001,distance)
    key(leading,f,"location")
    key(ribbon,f,"scale")

# The planetarium's vaulted back plate. A moving hand is attached at its true centre.
section("07  •  Celestial vault")
vault = add("Vault",(4.76,2.42,-2.872))
kit = Stock()
for m,rad,b,h,y in [(burnt,9.183,.317,.157,0),(brass,9.198,.292,.158,-.018),
                    (blue,9.203,.213,.145,-.049),(honey,9.341,.024,.036,-.125),
                    (honey,9.059,.031,.044,-.121),(brass,8.768,.043,.08,-.016),
                    (tarnish,9.530,.074,.074,.076)]:
    kit.annulus(m,(0,y,0),rad-b/2,rad+b/2,h,"F",.007,n=328,start=.337,end=pi-.337)
for i in range(-85,86):
    t = pi/2+radians(i*.8)
    if i%15==0:
        x,z = 9.195*cos(t),9.195*sin(t)
        kit.drum(copper,(x,-.161,z),.142,.115,"F",.015)
        kit.drum(honey,(x,-.234,z),.111,.051,"F",.009)
        kit.sphere(garnet if i%30==0 else lapis,(x,-.255,z),.087,24,"F",.67)
        kit.spoke(brass,(0,0,0),t,8.767,9.53,.067,.053)
    else:
        kit.spoke(honey if i%5 else cream,(0,-.137,0),t,9.134,9.222 if i%5 else 9.277,
                  .011 if i%5 else .021,.023)
for i in range(-20,21):
    t = pi/2+radians(i*3.6)
    kit.star(brass,(8.927*cos(t),-.091,8.927*sin(t)),.076,.041,angle=t)
kit.make("Quadrant •  celestial arc",parent=vault)
kit = Stock()
kit.star(brass,(0,-.152,9.19),.587,.065,16,.25)
kit.star(honey,(0,-.21,9.19),.492,.077,8,.32)
kit.drum(copper,(0,-.249,9.19),.237,.106,"F",.021)
kit.drum(black,(0,-.307,9.19),.193,.061,"F",.018)
kit.annulus(honey,(0,-.345,9.19),.141,.163,.031,"F",.005)
kit.sphere(saffron,(0,-.355,9.19),.118,36,"F",.78)
kit.make("Heliostat",parent=vault)
# Above the rule, one very thin orbital arc passes behind the earth assembly.
kit = Stock()
for rad,m in [(9.55,tarnish),(9.832,brass),(10.108,tarnish)]:
    kit.annulus(m,(0,3.2,11.78),rad-.015,rad+.015,.035,"F",n=149,
                start=pi+.43,end=tau-.43)
kit.make("Ecliptic",parent=vault)
for x in (-1.95,11.71):
    kit = Stock()
    kit.revolve(brass,(x,2.399,0),[(.32,.012),(.36,.084),(.33,.21),(.214,.321),
                (.134,.489),(.113,2.791),(.172,2.904),(.272,3.183)])
    for z in (.287,1.314,2.029,2.762):
        kit.drum(blue,(x,2.399,z),.19,.207,b=.012)
        for side in (-1,1):
            kit.drum(honey,(x,2.399,z+side*.106),.191,.02,b=.005)
    kit.make("Vault posts")

section("08  •  Night behind the bench")
# An ink-blue sky surrounds the stage. Coloured particles are in geometry, at
# different depths, so lens blur and parallax come from the moving camera.
sky = bpy.data.materials.new("Night blue")
tree = sky.node_tree
coord = tree.nodes.new("ShaderNodeTexCoord")
coord.location = (-1060,217)
clouds = tree.nodes.new("ShaderNodeTexNoise")
clouds.location = (-792,224)
clouds.inputs["Scale"].default_value = 9.37
clouds.inputs["Detail"].default_value = 5.5
clouds.inputs["Roughness"].default_value = .596
clouds.inputs["Distortion"].default_value = .87
tones = tree.nodes.new("ShaderNodeValToRGB")
tones.location = (-510,223)
lo,hi = tones.color_ramp.elements
lo.position,lo.color = .249,(*rgb("020719"),1)
hi.position,hi.color = .779,(*rgb("174560"),1)
med = tones.color_ramp.elements.new(.497)
med.color = (*rgb("0a1d36"),1)
glow = tree.nodes.new("ShaderNodeEmission")
glow.location = (-151,210)
glow.inputs["Strength"].default_value = .84
tree.links.new(coord.outputs["Generated"],clouds.inputs[0])
tree.links.new(clouds.outputs["Fac"],tones.inputs["Fac"])
tree.links.new(tones.outputs[0],glow.inputs[0])
tree.links.new(glow.outputs[0],tree.nodes["Material Output"].inputs[0])
kit = Stock()
kit.sphere(sky,(5,0,0),82.,48)
sky_dome = kit.make("Vaulted night")
sky_dome.visible_shadow = False
kit = Stock()
for j in range(2190):
    x,y,z = r(-22.,34.),r(11,29),r(-4,24)
    s = r(.002,.012) + rng.random()**8*.024
    material = rng.choices(stars,weights=[4,9,17,48,12,10])[0]
    kit.drum(material,(x,y,z),s,.006,"F",n=7)
    if j%46==0:
        kit.star(material,(x,y-.006,z),s*3.37,.004,4,.124,1.4)
dust = kit.make("Distant points")
dust.visible_shadow = False
kit = Stock()
for i in range(243):
    loc = (r(-8.,18.),r(3.1,12.),r(.7,8.4))
    rad = r(.004,.018)
    if i%9==0:
        kit.star(stars[4],loc,rad*4.7,.002,8,.136,1.39)
    else:
        kit.sphere(stars[3+i%3],loc,rad,6)
for i in range(88):
    x = r(-5.4,14.9)
    h = r(.11,2.7) if x<1.4 or x>8.7 else r(.11,1.78)
    kit.sphere(stars[i%3],(x,r(2.,8.2),h),r(.014,.078),10)
kit.make("Gold dust").visible_shadow = False

section("09  •  The light tent")
lamp("Warm silk",(-3.64,-4.64,7.88),(1.,0,2.),"ffe4b8",771,4.28,True)
lamp("Setting sun",(-4.07,3.73,4.71),(.46,0,2.61),"ff9631",1250,(3.54,2.64),True)
lamp("Top strip",(4.7,-.37,8.36),(4.57,0,1.),"ffdcae",516,(8.36,1.127),True)
lamp("Cold gem light",(3.32,3.117,6.23),(-.13,0,2.72),"70bcff",421,(1.83,4.3),False)
lamp("Lunar grazing",(7.46,-1.18,5.703),(L,0,Z),"fff1d7",229,1.98,True)
lamp("Rim of the moon",(12.386,2.319,4.646),(L,0,Z),"8ccfff",563,(1.42,3.21),True)
lamp("Silver card",(11.247,-4.53,4.833),(8.988,-1.,1.3),"a5c8ff",184,(2.12,5.37))
lamp("Rail glint",(5.06,-3.71,2.067),(5.,-1.16,1.28),"ffcc83",179,(9.125,.473))
lamp("Lapis bounce",(-1.31,-2.42,.54),(.2,-.63,2.4),"6ab7f1",31,(2.72,.237))
lamp("Copper return",(10.11,-2.24,.64),(L,-1.,1.28),"ff9242",29,(3.2,.43))


# Seven editorial cameras, no frame handlers or scripted drivers.
section("10  •  Cinematography")
moves = [(1,"Twin feeds"),(97,"Gear mesh"),(145,"Earth rises"),(241,"Instrument"),
         (337,"Track the index"),(385,"Read the span"),(529,"The space left over")]
cameras = []
for start,title in moves:
    cam = add(title,data=bpy.data.cameras.new(title))
    cameras.append(cam)
    cam.rotation_mode = "QUATERNION"
    cam.data.clip_start,cam.data.clip_end = .027,153
    if start==385:
        cam.data.type = "ORTHO"
    else:
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_blades = 8
        cam.data.dof.aperture_ratio = 1.083
    scene.timeline_markers.new(title,frame=start).camera = cam
    if start > 1:
        for frame,value in [(start-2,.28),(start-1,0),(start,0),(start+1,.28)]:
            rr.motion_blur_shutter = value
            key(rr,frame,"motion_blur_shutter")
scene.camera = cameras[0]
scene.timeline_markers.new("Tape leaves the sleeve",frame=240)
scene.timeline_markers.new("Mechanical stop",frame=493)


def pose(f):
    """Subject, azimuth, elevation, gate width, focal length, aperture, focus offset, bank."""
    def c(*controls):
        return curve(f,controls)
    if f<=96:
        t = (f-1)/95
        x = c((1,-.912,.021),(29,-.039,.044),(67,1.437,.037),(96,2.87,.068))
        y = c((1,-.788,.0001),(43,-.984,-.002),(96,-1.014,0))
        z = c((1,.468,-.004),(32,.057,-.009),(60,.007,0),(96,.072,.004))
        w = c((1,1.855,.043),(32,3.962,.065),(52,4.274,0),(94,2.345,-.048))
        az = c((1,7,.714),(41,33.,0),(96,-23.,-.77))
        elev = c((1,13.6,.32),(32,19.1,0),(72,5.6,-.336),(96,-2.,-.19))
        return (CUTAWAY+x,y,z),az,elev,w,53-10*t,.985-.25*t,-.02,5.1-8*t
    if f<=144:
        t = (f-97)/47
        x = c((97,.831,-.011),(115,.62,-.018),(141,.016,-.006),(144,0.,0))
        z = c((97,.251,.005),(109,.292,0),(144,.003,0))
        w = c((97,1.321,.033),(112,1.788,0),(132,1.167,-.051),(144,.611,-.025))
        az = mix(-23,4,smooth(t))
        return (CUTAWAY+A[0]+x,A[1]-.05-.213*smooth(t),A[2]+z),az,19-24*t,w,64,1.47+.99*t,\
               -.068*smooth(t),-4+7*smooth(t)
    if f<=336:
        # One uninterrupted crane move across two markers. The joint at 241
        # places the take-up of the tape on the first beat of a new phrase.
        width = c((145,3.74,.022),(193,5.909,.037),(241,8.367,.089),
                  (289,13.811,.084),(336,15.458,.008))
        az = c((145,32,-.318),(187,.07,-1.15),(241,-49,0),
               (296,-14,.613),(336,7,.343))
        alt = c((145,-4,.15),(196,13,.34),(241,23,0),
                (300,11.5,-.321),(336,4.31,-.127))
        x = c((145,.01,0),(183,-.342,-.002),(210,-.079,.025),
              (241,1.462,.065),(288,4.123,.034),(336,4.783,-.006))
        y = -.07-.20*smooth(f,199,293)
        z = c((145,Z,0),(241,2.706,-.005),(302,2.889,.002),(336,2.933,.001))
        focus = c((145,-1.226,.003),(213,-.671,.004),(253,-1.273,0),
                  (306,-.451,.008),(336,-.282,.003))
        lens = c((145,52,-.094),(241,39,0),(336,46,.06))
        aperture = c((145,.59,-.003),(241,.371,0),(336,.521,.001))
        return (x,y,z),az,alt,width,lens,aperture,focus,3*(1-smooth(f,145,278))
    if f<=384:
        t = (f-337)/47
        x = travel(f)
        return (x+.247-.11*t,TRACK,RAIL+.046),-57+36*t,13-19*t,3.197-.74*t,\
               43+14*t,.874-.19*t,-.16+.11*t,-5+7*t
    if f<=528:
        t = (f-385)/143
        width = 15.28-.896*(1-(1-t)**2)
        return (4.71,0,3.036-.043*t),0,0,width,52,1,0,0
    t = (f-529)/95
    endpoint = L*args.fraction
    gap_mid = (L+endpoint)/2
    span = max(1.756,2.25*(L-endpoint))
    x = c((529,L+.089,-.009),(556,L-.523,0),(594,gap_mid-.063,.003),(624,gap_mid,0))
    z = c((529,Z-.102,-.007),(556,2.371,-.028),(582,1.652,-.026),
          (606,RAIL+.063,-.002),(624,RAIL+.028,-.001))
    y = -.12-(1.18-.12)*smooth(f,538,597)
    width = c((529,2.807,.036),(556,6.861,0),(585,max(span+.19,3.323),-.089),
              (608,span+.181,-.02),(624,span,-.006))
    az = c((529,21,-.446),(579,-8,0),(624,0,.028))
    alt = c((529,-6,.147),(575,8.73,0),(624,2.05,-.042))
    return (x,y,z),az,alt,width,55-13*sin(t*pi)+9*t,.681+.57*t,\
           -.47+.43*smooth(f,542,578),-1.1+1.1*t


for f in range(1,625):
    index = sum(int(f>=start) for start,_ in moves)-1
    camera = cameras[index]
    look,az,alt,width,lens,aperture,focus,roll = pose(f)
    yaw,pitch = radians(az),radians(alt)
    ray = Vector((cos(pitch)*sin(yaw),-cos(pitch)*cos(yaw),sin(pitch)))
    dist = width*lens/36 if index != 5 else 18
    camera.location = Vector(look)+dist*ray
    camera.rotation_quaternion = (-ray).to_track_quat("-Z","Y") @ Euler((0,0,radians(roll))).to_quaternion()
    camera.data.lens = lens
    camera.data.dof.aperture_fstop = aperture
    camera.data.dof.focus_distance = dist+focus
    camera.data.ortho_scale = width
    key(camera,f,"location","rotation_quaternion")
    key(camera.data,f,"lens","ortho_scale")
    key(camera.data.dof,f,"aperture_fstop","focus_distance")

comp = bpy.data.node_groups.new("Warm halation","CompositorNodeTree")
scene.compositing_node_group = comp
comp.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
layers = comp.nodes.new("CompositorNodeRLayers")
layers.location = (-329,0)
glare = comp.nodes.new("CompositorNodeGlare")
glare.inputs["Type"].default_value = "Fog Glow"
glare.inputs["Threshold"].default_value = 1.07
glare.inputs["Size"].default_value = .571
glare.inputs["Strength"].default_value = .67
output = comp.nodes.new("NodeGroupOutput")
output.location = (330,0)
comp.links.new(layers.outputs["Image"],glare.inputs["Image"])
comp.links.new(glare.outputs["Image"],output.inputs[0])

scene.frame_set(1)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=="FILE_BROWSER" and space.params:
                space.params.directory = b" "*256
                space.params.directory = b"//"
            if space.type=="VIEW_3D":
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"

if not args.preview or args.save:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(work/"shot.blend"),compress=True,relative_remap=False)
if args.preview:
    rr.resolution_percentage = args.scale
    ee.taa_render_samples = args.samples
    for f in args.preview:
        scene.frame_set(f)
        rr.filepath = str(work/f"preview_{f:04d}.png")
        print("Preview",f,scene.camera.name,flush=True)
        bpy.ops.render.render(write_still=True)
