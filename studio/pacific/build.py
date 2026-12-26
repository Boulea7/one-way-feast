"""An orbit above the Pacific. Build in a clean Blender 5.3 background process."""
from math import sin, cos, radians, pi, exp
from pathlib import Path
import sys, json, hashlib
import bpy
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index('--')+1:]
out = Path(args[0]).resolve()
if bpy.data.filepath or not bpy.app.background or '--factory-startup' not in sys.argv:
    raise RuntimeError("Start a new Blender background session with --factory-startup")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = 'Pacific | 87 to 88'
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 24
sc.render.resolution_x, sc.render.resolution_y = 3840, 2160
sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, 192
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.use_stamp_filename = False
sc.render.filepath = '//frames/shot_'
sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.new('Night')
sc.world.color = (.001, .003, .006)

def geo(lat, lon):
    a,b = map(radians, (lat,lon))
    return Vector((cos(a)*sin(b), -cos(a)*cos(b), sin(a)))

A = geo(19.5033380, -154.9558820)
B = geo(-17.5251832, -149.5258479)
Z = (A+B).normalized()
X = (B-A).normalized()
Y = Z.cross(X)
sun = (Y*.87+X*.135-Z*.625).normalized()

def create(name, data):
    ob = bpy.data.objects.new(name, data)
    sc.collection.objects.link(ob)
    return ob

def shader(name):
    global tree, level
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    tree.nodes.clear()
    level = {}
    return mat

def node(name, *params, op=None, index=0):
    raw = tree.nodes.new('ShaderNode'+name)
    if op:
        raw.operation = op
    depth = 0
    for i,v in enumerate(params):
        if v is None:
            continue
        if hasattr(v,'node'):
            tree.links.new(v, raw.inputs[i])
            depth = max(depth, 1+int(v.node.location.x/320))
        else:
            raw.inputs[i].default_value = v
    raw.location = (320*depth, -560*level.get(depth,0))
    level[depth] = level.get(depth,0)+1
    return raw.outputs[index] if len(raw.outputs) else raw

def emit(rgb, strength=1):
    node('OutputMaterial', node('Emission', rgb, strength))

def vignette(rgb):
    # A camera-space graduated ND filter reserves a gutter for motion type.
    x = node('SeparateXYZ', node('TexCoord',index='Window'))
    offset = node('Value')
    for frame,start in ((1,.235),(45,.245),(96,.388),(192,.388)):
        offset.default_value = start
        offset.keyframe_insert('default_value',frame=frame)
    t = math(positive(mul(sub(x,offset),4.9)),1,'MINIMUM')
    stop = mul(mul(t,t),sub(3,mul(t,2)))
    return add(scale(rgb,math(.010,stop,'ADD')),
               scale((.001,.003,.008),sub(1,stop)))

def light(name, rgb, power):
    mat = shader(name)
    emit((*rgb,1), power)
    return mat

def vector(a,b,op):
    return node('VectorMath',a,b,op=op)

def math(a,b,op):
    return node('Math',a,b,op=op)

def dot(a,b):
    return node('VectorMath',a,b,op='DOT_PRODUCT',index='Value')

def scale(a,v):
    return node('VectorMath',a,None,None,v,op='SCALE')

def sub(a,b):
    return math(a,b,'SUBTRACT')

def mul(a,b):
    return math(a,b,'MULTIPLY')

def add(*args):
    v = args[0]
    for n in args[1:]:
        v = vector(v,n,'ADD')
    return v

def positive(v):
    return math(v,0,'MAXIMUM')

def power(v,p):
    return math(positive(v),p,'POWER')

def sphere(name, radius, material, center=(0,0,0), res=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=res, ring_count=res//2, radius=radius, location=center)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(material)
    ob.data.polygons.foreach_set('use_smooth',[True]*len(ob.data.polygons))
    return ob

def noise(p,freq,detail,distortion):
    n = node('TexNoise',p)
    n.node.inputs['Scale'].default_value = freq
    n.node.inputs['Detail'].default_value = detail
    n.node.inputs['Distortion'].default_value = distortion
    return n

# Atmosphere on a star dome. Impact parameter = |point cross sightline|.
sky = shader('Twilight | optical depths')
position = node('NewGeometry',index='Position')
eye = position.node.outputs['Incoming']
cross = vector(position, eye, 'CROSS_PRODUCT')
alt = positive(sub(node('VectorMath',cross,op='LENGTH',index='Value'),1))
align = dot(eye,-sun)
def fog(rate):
    return node('Math',mul(alt,-rate),op='EXPONENT')
star = power(noise(position,20,0,0),32)
emit(vignette(add((.0006,.0013,.004),scale((.012,.058,.14),fog(28)),
         scale((.14,.54,1.06),fog(180)), scale((.7,1,1.2),fog(950)),
         scale((.9,.58,.21),mul(fog(47),power(align,54))),
         scale((.15,.047,.009),power(align,45)),scale((2.4,1.35,.4),power(align,1300)),
         scale((18,13,6),power(align,12000)),scale((8,10,12),star))))
sphere('01 | Blue hour',12,sky)

ocean = shader('Ocean | cirrus and sun glitter')
pos = node('NewGeometry',index='Position')
n = pos.node.outputs['Normal']
eye = pos.node.outputs['Incoming']
atlas = (out/'atlas.png').read_bytes()
tex = node('TexImage')
img = bpy.data.images.new('atlas.png',width=1,height=1)
img.source = 'FILE'
img.filepath = '//atlas.png'
img.pack(data=atlas,data_len=len(atlas))
tex.node.image = img
sc['atlas_sha256'] = hashlib.sha256(atlas).hexdigest()
facing = dot(eye,n)
rim = sub(1,facing)
reflection = vector(eye,n,'REFLECT')
glint = dot(reflection,-sun)
warm = dot(eye, -sun)
foam = noise(n,1250,2,.25)
swell = noise(n,140,4,.2)
cloud = noise(vector(n,(1.2,1.4,3.5),'MULTIPLY'),4,8,1.9)
clouds = mul(mul(power(sub(cloud,.51),1.35),swell),positive(sub(.85,facing)))
emit(vignette(add(scale(tex,.78),
         scale((.015,.072,.145),power(rim,2)),
         scale((.47,.72,1),clouds),
         scale((.1,.38,.75),power(rim,10)),
         scale((.57,1.24,1.5),power(rim,30)),
         scale((1,.47,.1),mul(power(warm,38),power(rim,5))),
         scale((1,.48,.15),mul(power(glint,32),mul(foam,swell))),
         scale((4.4,2.4,.88),mul(power(glint,500),power(foam,2))))))
# Longitude and latitude are texture u and v, pole-to-pole.
nx,ny = 720,360
verts = [geo(j*180/ny-90,i*360/nx-180) for j in range(ny+1) for i in range(nx+1)]
cells = [(q,q+1,q+nx+2,q+nx+1) for j in range(ny) for q in range(j*(nx+1),j*(nx+1)+nx)]
surface = bpy.data.meshes.new('Pacific | geodetic grid')
surface.from_pydata(verts,[],cells)
surface.update()
earth = create('02 | Pacific',surface)
surface.materials.append(ocean)
surface.polygons.foreach_set('use_smooth',[True]*len(cells))
uv = surface.uv_layers.new()
for loop in surface.loops:
    j,i = divmod(loop.vertex_index,nx+1)
    uv.data[loop.index].uv = (i/nx,j/ny)

gold = light('Gold thread',(1,.46,.065),2.65)
ember = light('Ember',(1,.4,.047),8)
hot = light('White gold',(1,.77,.32),11)
def curve(name, path, radius, mat, closed=False):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 3
    spl = data.splines.new('POLY')
    spl.points.add(len(path)-1)
    spl.points.foreach_set('co',[q for p in path for q in (*p,1)])
    spl.use_cyclic_u = closed
    data.materials.append(mat)
    return create(name,data)

def arc(t):
    return A.slerp(B,t).normalized()*(1.002+.128*sin(t*pi))

trail = curve('03 | Great circle, lifted',[arc(i/512) for i in range(513)],.00106,gold)
trail.data.bevel_factor_mapping_end = 'RESOLUTION'
point = sphere('04 | Spark',.005,hot)
for j,loc in enumerate([A,B]):
    name = ['Pahoa','Arue'][j]
    sphere(name,.0042,ember,loc*1.002)
    for i,r in enumerate([.012,.022]):
        ring = curve(name+' | ring '+str(i),[r*(Y*cos(a*pi/64)+loc.cross(Y)*sin(a*pi/64)) for a in range(128)],.00058,gold,True)
        ring.location = loc*1.001

cam = create('05 | Orbital camera',bpy.data.cameras.new('Pacific lens'))
sc.camera = cam
cam.data.lens = 36
cam.data.clip_start = .01
cam.rotation_mode = 'QUATERNION'
labels = []
def smooth(x):
    t = min(1,max(0,x))
    return t*t*(3-2*t)

for frame in range(1,193):
    t = (frame-1)/191
    k = 1-(1-t)**2
    arrival = smooth((frame-2)/83)
    trail.data.bevel_factor_end = arrival
    trail.data.keyframe_insert('bevel_factor_end',frame=frame)
    point.location = arc(arrival)
    point.keyframe_insert('location',frame=frame)
    a = -.14+.46*k
    alpha = radians(42+1.4*k)
    roll = -.16+.27*k
    d = 1.08+.38*t+.055*sin(t*pi)
    side = Y*cos(a)+X*sin(a)
    back = Z*sin(alpha)-side*cos(alpha)
    u = Z*cos(alpha)+side*sin(alpha)
    r = X*cos(a)-Y*sin(a)
    cam.location = Z+back*d
    cam.rotation_quaternion = Matrix((r*cos(roll)-u*sin(roll),u*cos(roll)+r*sin(roll),back)).transposed().to_quaternion()
    cam.data.shift_x = -.105-.078*smooth(t*1.6)
    cam.data.shift_y = .028
    cam.keyframe_insert('location',frame=frame)
    cam.keyframe_insert('rotation_quaternion',frame=frame)
    cam.data.keyframe_insert('shift_x',frame=frame)
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    def project(v):
        x,y,_ = world_to_camera_view(sc,cam,v)
        return [round(3840*x,2),round(2160*(1-y),2)]
    labels.append([project(arc(0)),project(arc(1)),project(arc(arrival))])

(out/'labels.json').write_text(json.dumps({'order':['Pahoa','Arue','spark'],'xy':labels}))
comp = bpy.data.node_groups.new('Lens | halation','CompositorNodeTree')
sc.compositing_node_group = comp
comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
layers = comp.nodes.new('CompositorNodeRLayers')
layers.location = (-360,0)
glare = comp.nodes.new('CompositorNodeGlare')
for k,v in [('Type','Fog Glow'),('Size',.53),('Threshold',.72),('Strength',.78)]:
    glare.inputs[k].default_value = v
output = comp.nodes.new('NodeGroupOutput')
output.location = (300,0)
comp.links.new(layers.outputs['Image'],glare.inputs['Image'])
comp.links.new(glare.outputs['Image'],output.inputs[0])

sc.frame_set(85)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == 'FILE_BROWSER' and space.params:
                space.params.directory = b' '*256
                space.params.directory = b'//'
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = 'MATERIAL'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'shot.blend'),compress=True)
if len(args)>1:
    sc.render.resolution_percentage = 25
    sc.eevee.taa_render_samples = 12
    for f in map(int,args[1:]):
        sc.frame_set(f)
        sc.render.filepath = str(out/'preview'/f'key_{f:04d}.png')
        bpy.ops.render.render(write_still=True)

import runpy
bpy.ops.wm.open_mainfile(filepath=str(out/'shot.blend'))
runpy.run_path(str(Path(__file__).resolve().with_name('verify.py')),run_name='__main__')
