"""The planet, celestial compass, signal lamps and enamel path inlays."""
import math
from math import cos, sin, pi, radians, tau
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

from course import R, unit

Z=Vector((0,0,1))
X=Vector((1,0,0))
Y=Vector((0,1,0))
scene = bpy.context.scene


def group(label):
    global layer
    layer = bpy.data.collections.new(label)
    scene.collection.children.link(layer)
    return layer


def item(label,data=None,parent=None,at=(0,0,0)):
    obj = bpy.data.objects.new(label,data)
    layer.objects.link(obj)
    obj.parent = parent
    obj.location = at
    if not data:
        obj.empty_display_size = .15
    return obj


def set_at(obj,name,f,value):
    setattr(obj,name,value)
    obj.keyframe_insert(data_path=name,frame=f)


def when(obj,start,end):
    for key in ("hide_render","hide_viewport"):
        for f,v in [(start-1,True),(start,False),(end,False),(end+1,True)]:
            set_at(obj,key,f,v)


def rgb(code):
    return tuple(((int(code[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1.,)


def finish(name,code,metal=0,rough=.4,emit=0,coat=.1):
    surface = bpy.data.materials.new(name)
    surface.use_nodes = True
    shader = surface.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = rgb(code)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Emission Color"].default_value = rgb(code)
    shader.inputs["Emission Strength"].default_value = emit
    surface.diffuse_color = rgb(code)
    return surface


def prepare():
    global gold,brass,black,ivory,red,amber,wick,earth,coast,pearl,hint
    gold = finish("Brushed sun / 18 ct","ffc466",.84,.23,.047)
    brass = finish("Old brass","bf6f2e",.87,.36,.028)
    black = finish("Midnight carbon","221c1c",.62,.24,.02)
    red = finish("K / signal","f50526",.15,.27,.22,.4)
    amber = finish("M / saffron","ffba00",.22,.23,.38,.37)
    ivory = finish("Eggshell","fff7e4",.035,.35,.18)
    wick = finish("Tungsten filament","ffbc50",0,.25,4.4)
    earth = finish("Cut paper / land","aaa17f",.22,.43,.04)
    coast = finish("Coastal lip / copper","d69d4d",.73,.28,.08)
    pearl = finish("Twill cloud / warm uncoated","fff5d8",.04,.65,.032)
    hint = finish("Calibrated line","ffb951",.67,.35,.14)


def solid(label,verts,faces,mat,parent=None,at=(0,0,0),smooth=False):
    me = bpy.data.meshes.new(label)
    if isinstance(verts,np.ndarray) and isinstance(faces,np.ndarray):
        me.vertices.add(len(verts))
        me.vertices.foreach_set("co",np.asarray(verts,dtype="f").ravel())
        me.loops.add(faces.size)
        me.loops.foreach_set("vertex_index",np.asarray(faces,dtype="i").ravel())
        me.polygons.add(len(faces))
        me.polygons.foreach_set("loop_start",np.arange(0,faces.size,faces.shape[1],dtype="i"))
        me.update(calc_edges=True)
    else:
        me.from_pydata(verts,[],faces)
        me.update()
    me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set("use_smooth",np.ones(len(me.polygons),dtype=np.bool_))
    return item(label,me,parent,at)


def chamfer(ob,amount):
    v = ob.modifiers.new("Machined edges","BEVEL")
    v.width,v.segments=amount,3
    return ob


def cube(name,dims,center,mat,parent=None,bevel=0):
    x,y,z=(v/2 for v in dims)
    pts=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    obj=solid(name,pts,faces,mat,parent,center)
    return chamfer(obj,bevel) if bevel else obj


def lathe(name,contour,mat,parent=None,at=(0,0,0),n=84,loop=False):
    t = np.arange(n)*tau/n
    ring = np.column_stack((np.cos(t),np.sin(t),np.zeros(n)))
    points = np.concatenate([ring*r+[0.,0.,z] for r,z in contour])
    i = np.arange(n*(len(contour)-int(not loop)),dtype="i")
    j = (i//n)*n + (i+1)%n
    faces = np.column_stack((i,j,(j+n)%len(points),(i+n)%len(points)))
    return solid(name,points,faces,mat,parent,at,True)


def torus(name,r,w,mat,parent=None,at=(0,0,0),n=96):
    return lathe(name,[(r+w*cos(t),w*sin(t)) for t in np.arange(10)*tau/10],mat,parent,at,n,True)


def bead(name,at,r,mat,parent,n=32):
    return lathe(name,[(max(.001,cos(t))*r,sin(t)*r) for t in np.linspace(-pi/2,pi/2,n//2+1)],
                 mat,parent,at,n)


def stroke(name,paths,r,mat,parent=None,depth=1):
    data=bpy.data.curves.new(name,"CURVE")
    data.dimensions="3D"
    data.resolution_u=1
    data.use_fill_caps=True
    data.bevel_depth,data.bevel_resolution=r,depth
    for pts in paths:
        s=data.splines.new("POLY")
        s.points.add(len(pts)-1)
        s.points.foreach_set("co",np.column_stack((pts,np.ones(len(pts)))).astype("f").ravel())
    data.materials.append(mat)
    return item(name,data,parent)


def read_texture(tree,path,raw,x,y):
    layer=tree.nodes.new("ShaderNodeTexImage")
    layer.location=(x,y)
    layer.image=bpy.data.images.new(path.name,width=1,height=1)
    layer.image.source="FILE"
    layer.image.filepath="//"+path.name
    blob=path.read_bytes()
    layer.image.pack(data=blob,data_len=len(blob))
    if raw:
        layer.image.colorspace_settings.name="Non-Color"
    return layer.outputs["Color"]


def globe_textures(folder,axis):
    mat=finish("Midnight graphite / engraved relief","13273f",.35,.55,.038,.09)
    tree=mat.node_tree
    nodes,link=tree.nodes,tree.links.new
    bs=nodes.get("Principled BSDF")
    bs.inputs["Specular IOR Level"].default_value=.085
    bs.inputs["Coat Roughness"].default_value=.34
    bump=nodes.new("ShaderNodeBump")
    bump.location=(-310,-240)
    bump.inputs["Strength"].default_value=.66
    bump.inputs["Distance"].default_value=.016
    diffuse=read_texture(tree,folder/"dispatch/lacquer.png",False,-880,390)
    height=read_texture(tree,folder/"dispatch/emboss.png",True,-880,-270)
    # Separate the lacquer and the raised land with the relief mask. The
    # softer clear coat keeps the moving key light off the route filaments.
    mask=nodes.new("ShaderNodeMath")
    mask.location=(-627,-341)
    mask.operation="MULTIPLY"
    mask.use_clamp=True
    mask.inputs[1].default_value=4.
    link(height,mask.inputs[0])
    tint=nodes.new("ShaderNodeMixRGB")
    tint.location=(-595,265)
    tint.inputs[1].default_value=(.29,1.24,2.2,1)
    tint.inputs[2].default_value=(.41,.61,.77,1)
    link(mask.outputs[0],tint.inputs[0])
    pigment=nodes.new("ShaderNodeVectorMath")
    pigment.location=(-311,362)
    pigment.operation="MULTIPLY"
    link(diffuse,pigment.inputs[0])
    link(tint.outputs[0],pigment.inputs[1])
    link(pigment.outputs[0],bs.inputs["Base Color"])
    link(height,bump.inputs["Height"])
    link(bump.outputs["Normal"],bs.inputs["Normal"])
    fres=nodes.new("ShaderNodeFresnel")
    fres.location=(-860,50)
    fres.inputs["IOR"].default_value=1.22
    mix=nodes.new("ShaderNodeMixRGB")
    mix.location=(-300,60)
    mix.inputs[1].default_value=(.001,.014,.057,1)
    mix.inputs[2].default_value=(.79,.63,.46,1)
    link(fres.outputs["Fac"],mix.inputs["Fac"])
    link(mix.outputs["Color"],bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value=.46
    nx,ny=768,384
    lon,lat=np.meshgrid(np.linspace(-pi,pi,nx+1),np.linspace(-pi/2,pi/2,ny+1))
    lon,lat=lon.ravel(),lat.ravel()
    pts=R*np.column_stack((np.cos(lat)*np.sin(lon),-np.cos(lat)*np.cos(lon),np.sin(lat)))
    a=(np.arange(ny)[:,None]*(nx+1)+np.arange(nx)).ravel()
    quads=np.column_stack((a,a+1,a+nx+2,a+nx+1))
    ob=solid("Globe • Natural Earth 1:10m",pts,quads,mat,axis,smooth=True)
    k=quads.ravel()
    ob.data.uv_layers.new().data.foreach_set("uv",np.column_stack(((k%(nx+1))/nx,(k//(nx+1))/ny)).astype("f").ravel())
    with np.load(folder/"passage/islets.npz") as detail:
        solid("Cut-paper islands",detail["points"],detail["faces"],earth,axis)
        sides=detail["sides"]
    sea,land=R-.002,R+.0055
    strips=np.stack((sea*sides[:,1],sea*sides[:,0],land*sides[:,0],land*sides[:,1]),axis=1)
    solid("Foil edges",strips.reshape(-1,3),np.arange(4*len(sides)).reshape(-1,4),coast,axis)
    stroke("Maritime rim",sides*land,.00072,gold,axis,0)
    return ob


def material(which,brand):
    signal="ff0829" if brand else "ffbf05"
    mat=finish("Luminous enamel • "+which+(" K" if brand else " M"),signal,.15,.26,1.17)
    tree=mat.node_tree
    nodes,link=tree.nodes,tree.links.new
    bs=nodes.get("Principled BSDF")
    a=nodes.new("ShaderNodeAttribute")
    a.attribute_name="progress"
    a.location=(-830,-130)
    limit=nodes.new("ShaderNodeValue")
    limit.location=(-820,110)
    limit.label="Distance along itinerary / total length"
    limit.name="Journey"
    gate=nodes.new("ShaderNodeMath")
    gate.operation="GREATER_THAN"
    gate.location=(-400,35)
    link(limit.outputs[0],gate.inputs[0])
    link(a.outputs["Fac"],gate.inputs[1])
    link(gate.outputs[0],bs.inputs["Alpha"])
    mat.surface_render_method="DITHERED"
    return mat, limit.outputs[0]


def filaments(plan,parent):
    # Solid, round-sided glass ribbons. Every change of brand is attributed to
    # the arriving store. Distances are interpolated at the vertices, never in UV space.
    edges, spans, value=plan.strips()
    side=unit(np.cross(spans[:,0],spans[:,1]))
    axis=unit(spans)
    width=.00465 if plan.which=="both" else .00535
    width=width*(1+.28*np.minimum(1,plan.arc[edges]/1200))
    mats=[material(plan.which,brand) for brand in (0,1)]
    slots=plan.b[edges]
    # A raised triangular fillet is bright and remains readable at film scale.
    verts=np.stack((spans-side[:,None]*width[:,None,None],
                    spans+axis*width[:,None,None]*.95,
                    spans+side[:,None]*width[:,None,None]),axis=2).reshape(-1,3)
    a=np.arange(len(edges))*6
    i=np.column_stack((a,a+1)).ravel()
    faces=np.column_stack((i,i+3,i+4,i+1))
    # derivative tangent × side points out. Check the complete surface for flipped normals.
    ob=solid("Thread / "+plan.which,verts,faces,mats[0][0],parent,smooth=True)
    ob.data.materials.append(mats[1][0])
    ob.data.polygons.foreach_set("material_index",np.repeat(slots,2).astype("i"))
    attr=ob.data.attributes.new("progress","FLOAT","POINT")
    attr.data.foreach_set("value",np.repeat(value.ravel()/plan.maximum,3).astype("f"))
    for mat,clock in mats:
        for j,d in enumerate(plan.ticks):
            v=d/plan.maximum
            set_at(clock,"default_value",plan.start+j,1.00001 if j==len(plan.ticks)-1 or v>=1 else v)
    when(ob,plan.start,plan.end)
    ob["route_sha256"]=plan.digest
    ob["stores"]=len(plan.series)
    ob["empty_legs"]=int(np.sum(plan.arc[1:]==0))
    ob["leg_count"]=len(set(edges))
    ob["length_km"]=float(plan.maximum)
    return ob


def beacon(plan,axis,index):
    p=plan.series[index]
    point=Vector(plan.u[index])
    signal=red if p["brand"]=="kfc" else amber
    name="Departure" if index==0 else "Terminus"
    label=name+" / "+plan.which
    mount=item(label,parent=axis,at=point*(R+.0075))
    mount["store_id"]=p["id"]
    mount["rank"]=int(p["seq"])
    mount.rotation_euler=point.to_track_quat("Z","Y").to_euler()
    # A little spring-mounted telegraph key. Tiny ticks lie flat on the curved face.
    torus(label+" / foot",.076,.008,gold,mount,at=(0,0,.005))
    lathe(label+" / ferrule",[(.001,0),(.064,0),(.076,.012),(.06,.026),(.052,.03),
                               (.022,.032),(.018,.036),(.018,.18),(.028,.198),(.001,.20)],gold,mount)
    torus(label+" / ink",.050,.0055,signal,mount,(0,0,.028))
    torus(label+" / backing",.102,.003,brass,mount)
    torus(label+" / halo",.118,.0017,wick,mount)
    strokes=[]
    for i in range(64):
        a=tau*i/64
        strokes.append([(r*cos(a),r*sin(a),.0015) for r in (.116,.146 if i%8==0 else .126)])
    stroke(label+" / register",strokes,.00155,gold,mount,0)
    if p["brand"]=="kfc":
        cube(label+" / gilt outline",(.158,.158,.138),(0,0,.265),gold,mount,.026)
        cube(label+" / square",(.163,.163,.117),(0,0,.265),red,mount,.022)
        cube(label+" / top coat",(.141,.141,.015),(0,0,.334),red,mount,.007)
        for off in (-.033,0,.033):
            cube(label+" / three lines",(.014,.090,.003),(off,0,.342),ivory,mount,.001)
            for angle in (0,pi/2,pi,3*pi/2):
                rib=cube(label+" / ribs",(.012,.004,.08),(0,0,0),ivory,mount,.002)
                rib.rotation_euler.z=angle
                rib.location=(off*cos(angle)+.081*sin(angle),off*sin(angle)-.081*cos(angle),.265)
    else:
        bead(label+" / golden orb",(0,0,.265),.091,amber,mount,64)
        for h in (-.024,0,.024):
            torus(label+" / knurl",math.sqrt(.091**2-h**2),.0029,gold,mount,(0,0,.265+h))
        bead(label+" / pilot",(0,0,.355),.018,wick,mount,24)
    return mount


def orientation(axis):
    return Matrix((Z.cross(axis).normalized(),axis.cross(Z.cross(axis)).normalized(),axis)).transposed()


def dawn_wisps(axis):
    # A hand-cut cloud bank. Layers have real thickness, bevels and separate cast shadows.
    from course import direction
    cloudshade=finish("Underside / warm paper","e8ae67",.18,.59,.11)
    def cloud(lon,lat,heading,alt,scale):
        normal=Vector(direction(lat,lon))
        anchor=item("Cloud bank",parent=axis,at=normal*(R+alt))
        anchor.rotation_euler=normal.to_track_quat("Z","Y").to_euler()
        mount=item("Dressed card",parent=anchor)
        mount.rotation_euler=(radians(50),0,radians(heading))
        mount.scale=(scale,)*3
        outlines=[(-.94,0),(-.85,.13),(-.78,.21),(-.7,.25),(-.6,.26),(-.5,.23)]
        for j in range(23):
            a=pi*(1-j/22)
            outlines.append((-.10+cos(a)*.405,.223+sin(a)*.41))
        outlines+= [( .40,.29),(.52,.31),(.63,.29),(.72,.25),(.79,.16),(.81,.11),(.91,.08),(.98,0)]
        for offset,sz,material in [(-.037,1.03,cloudshade),(0,1,pearl)]:
            n=len(outlines)
            verts=[(x*sz,y,v*sz) for y in (0,-.052) for x,v in outlines]
            faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
            faces+=[(i,(i+n),(i+1)%n+n,(i+1)%n) for i in range(n)]
            chamfer(solid("Cloud / embossed ply",verts,faces,material,mount,(offset,-offset*2,offset)),.014)
    for args in [(-151,17,17,.135,.112),(-151.6,28,27,.19,.14),(-147.8,29,35,.163,.077),
                 (-142,35,48,.22,.16),(-128,32,12,.22,.13),(-148.8,7,-67,.113,.091),
                 (-160,1,-73,.22,.161),(-155.5,-7,-41,.11,.078),(-142,-12,-44,.21,.145),
                 (-18,-24,-10,.22,.157),(-7,-25,-28,.17,.105),(13,-24,-23,.182,.084)]:
        cloud(*args)


def planetarium():
    # A real brass planisphere and punched stars. This sits behind the globe,
    # away from typography, and can move independently for parallax.
    rng=random.Random(4821)
    plate=item("Star chart / driven ring",at=(1.0,6.9,.68))
    plate.rotation_euler=(pi/2,0,radians(-5))
    for f,t in [(1,.22),(336,-.07),(672,.21),(1056,-.13)]:
        key=(pi/2,t,radians(-5))
        set_at(plate,"rotation_euler",f,key)
    bronze=finish("Bronze etching","956535",.72,.46,.049)
    shroud=finish("Velvet","0b1729",0.,1.,.27,0.)
    shroud.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=0.
    back=cube("Cyclorama",(90,.15,50),(0,14.1,0),shroud)
    for r,w in [(4.8,.009),(5.48,.014),(5.54,.006),(6.95,.008),(7.12,.013),(8.6,.006),(8.71,.028)]:
        torus("Armillary • outline",r,w,bronze,plate,n=360)
    lines=[]
    for r,up in [(5.58,.125),(6.87,-.15)]:
        for i in range(360):
            a=i*pi/180
            size=up*(2.3 if i%15==0 else 1.35 if i%5==0 else .65)
            lines.append([(v*cos(a),v*sin(a),.02) for v in (r,r+size)])
    stroke("Armillary • division",lines,.006,brass,plate,0)
    for j in range(24):
        a=j*tau/24
        line=[(r*cos(a),r*sin(a),.02) for r in (5.95,6.4)]
        stroke("Right ascension",[line],.007,bronze,plate,0)
        if j%2==0:
            v=(6.48*cos(a),6.48*sin(a),.02)
            torus("Crown",.087,.011,brass,plate,v,32)
            bead("Chart jewel",v,.051,amber if j%4==0 else red,plate,16)
    gleams=[finish("Spark / "+str(i),color,0,.62,power) for i,(color,power) in enumerate(
        [("ffd396",1.12),("ffdbb0",.26),("fdeedd",.16),("f2b977",.53)])]
    classes=[[],[],[],[]]
    for _ in range(1950):
        x,y,z=rng.uniform(-17.,17.),rng.uniform(4.92,13.2),rng.uniform(-9.,9.)
        k=rng.choices(range(4),weights=(.085,.315,.4,.2))[0]
        r=rng.uniform(.006,.028)*(.72 if k in (1,2) else 1)
        classes[k].extend([(x-r,y,z),(x,y,z-r),(x+r,y,z),(x,y,z+r)])
    for j,pts in enumerate(classes):
        solid("Starlight "+str(j),np.array(pts),np.arange(len(pts)).reshape(-1,4),gleams[j])
    return plate


def light(label,pos,target,energy,color,span,aspect=1,shadow=False):
    data=bpy.data.lights.new(label,"AREA")
    data.energy=energy
    data.color=color
    data.shape="ELLIPSE"
    data.use_shadow=shadow
    data.size,data.size_y=span,span*aspect
    lamp=item(label,data,at=pos)
    lamp.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    return lamp


def rig():
    world=bpy.data.worlds.new("Brass hour")
    scene.world=world
    world.color=(.115,.11,.115)
    light("Softbox • paper",(-4.1,-5.9,6.6),(0,0,0),1230,(1,.87,.72),4.9,.67,True)
    light("Telegraph • bounce",(3.9,-5.35,.7),(0,0,0),365,(.81,.90,1.),4.7,.72)
    sunset=light("Shutter • gold",(2.35,3.52,5.13),(0,0,.4),1487,(1,.645,.30),2.55,1.8,True)
    light("Shutter • red",(-4.8,1.7,-1.5),(0,0,0),556,(1,.144,.071),1.35,3)
    light("Horizon",(0,-3.2,-6.2),(0,0,0),107,(.93,.91,1.),5.2,.45)
    light("Grazing • chart",(-5,4.2,4.5),(0,7,0),190,(1,.61,.22),4.9,.37)
    for f,value in [(1,1440),(128,1750),(222,1520),(335,1840),(337,1260),(456,1430),(620,1780),(772,1840),(921,1590),(1056,1560)]:
        set_at(sunset.data,"energy",f,value)
