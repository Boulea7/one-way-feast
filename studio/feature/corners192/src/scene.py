import bpy, math, os
from mathutils import Vector
from pathlib import Path
import os
# clean
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.materials, bpy.data.curves, bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
    pass
# palette
CREAM=(0.98,0.93,0.82,1); INK=(0.055,0.045,0.035,1); MCD=(1.0,0.57,0.02,1); KFC=(0.86,0.0,0.08,1); WHITE=(1,0.97,0.90,1); TEAL=(0.02,0.42,0.39,1)
def mat(name, color, metallic=0.0, rough=.45, emission=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=color; m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=color; bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metallic
    if emission:
        bs.inputs['Emission Color'].default_value=color; bs.inputs['Emission Strength'].default_value=emission
    return m
m_cream=mat('cream',CREAM); m_ink=mat('ink',INK); m_mcd=mat('golden arches',MCD,metallic=.1,rough=.25,emission=.2); m_kfc=mat('kfc red',KFC,metallic=.05,rough=.3,emission=.15); m_white=mat('paper',WHITE); m_teal=mat('teal',TEAL)
def cube(name, loc, scale, material, bevel=.08):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=name; o.scale=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('soft edges','BEVEL'); mod.width=bevel; mod.segments=3
    o.data.materials.append(material); return o
def text(name, body, loc, size, material, align='CENTER'):
    cu=bpy.data.curves.new(name,'FONT'); cu.body=body; cu.align_x=align; cu.align_y='CENTER'; cu.size=size; cu.extrude=.012; cu.bevel_depth=.004; cu.materials.append(material)
    o=bpy.data.objects.new(name,cu); bpy.context.collection.objects.link(o); o.location=loc; return o
# world and camera
world=bpy.context.scene.world or bpy.data.worlds.new('World'); bpy.context.scene.world=world; world.use_nodes=True; world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.012,0.009,0.008,1); world.node_tree.nodes['Background'].inputs['Strength'].default_value=.25
bpy.ops.object.camera_add(location=(0,0,22)); cam=bpy.context.object; cam.data.type='ORTHO'; cam.data.ortho_scale=15.0; cam.rotation_euler=(0,0,0); bpy.context.scene.camera=cam
# camera points down -Z
cam.rotation_euler=(0,0,0)
# lights
bpy.ops.object.light_add(type='AREA', location=(0,2,12)); key=bpy.context.object; key.data.energy=1300; key.data.shape='DISK'; key.data.size=12
bpy.ops.object.light_add(type='AREA', location=(-8,-5,8)); fill=bpy.context.object; fill.data.energy=600; fill.data.size=8
# floor
cube('stage',(0,0,-.35),(8,5,.18),m_ink,.12)
# headline
headline=text('title','迁址篇  /  THE RELOCATION CUT',(0,4.15,.5),.42,m_cream)
sub=text('subtitle','五组真实街区，把地图点还原成空间',(0,3.55,.5),.20,mat('muted',(0.66,.59,.46,1)))
# timeline ribbon
ribbon=cube('timeline',(0,-4.35,.1),(6.8,.08,.08),m_cream,.02)
# station panels
samples=[
 ('L256','BAREILLY · INDIA','两层 KFC 仍是两家店',KFC),
 ('L243','GENOVA · ITALIA','旧址 → 新址，沿街迁移',MCD),
 ('L4029','MONTEVIDEO · URUGUAY','独栋店 × 美食广场',MCD),
 ('L225','TOKYO · JAPAN','旧点保留约 6 m 偏移',MCD),
 ('R004','LANNILIS · FRANCE','入口待核 · 地籍候选点',KFC),
]
xs=[-6.0,-3.0,0,3.0,6.0]
for i,(code,place,desc,brand) in enumerate(samples):
    x=xs[i]; y=0.2
    card=cube('card_'+code,(x,y,.12),(1.28,2.0,.14),m_white,.12)
    # colored top stripe
    stripe=cube('stripe_'+code,(x,y+1.72,.3),(1.05,.13,.08),mat('stripe'+code,brand),.03)
    # map block with roads
    mapbox=cube('map_'+code,(x,y-.1,.32),(1.05,1.05,.08),mat('map'+code,(.16,.17,.16,1)),.04)
    # roads as thin bars
    road1=cube('road1_'+code,(x-.12,y-.1,.44),(.9,.035,.025),m_cream,.01); road1.rotation_euler[2]=math.radians(18-i*7)
    road2=cube('road2_'+code,(x+.1,y-.1,.45),(.7,.03,.025),m_cream,.01); road2.rotation_euler[2]=math.radians(-35+i*5)
    # pins old/new
    pin1=cube('old_'+code,(x-.34,y-.15,.53),(.07,.07,.05),m_kfc,.02)
    pin2=cube('new_'+code,(x+.27,y+.18,.54),(.07,.07,.05),m_mcd,.02)
    text('code_'+code,code,(x,y+1.24,.52),.28,mat('code'+code,brand), 'CENTER')
    text('place_'+code,place,(x,y+.86,.52),.12,m_ink,'CENTER')
    text('desc_'+code,desc,(x,y-1.47,.52),.12,m_ink,'CENTER')
    # animate card entrance and slight bob
    for obj in (card,stripe,mapbox,road1,road2,pin1,pin2):
        obj.keyframe_insert('location',frame=1); obj.location.x += (i-2)*.15; obj.keyframe_insert('location',frame=18+i*7)
        obj.location.z += .10; obj.keyframe_insert('location',frame=42+i*7); obj.location.z -= .10; obj.keyframe_insert('location',frame=672)
    for obj in [bpy.data.objects.get('code_'+code),bpy.data.objects.get('place_'+code),bpy.data.objects.get('desc_'+code)]:
        obj.keyframe_insert('location',frame=1); obj.location.y += .25; obj.keyframe_insert('location',frame=18+i*7); obj.keyframe_insert('location',frame=672)
# central route line and nodes
route=cube('route_line',(0,-3.4,.35),(5.9,.035,.04),m_mcd,.01)
for i,x in enumerate([-5.8,-2.9,0,2.9,5.8]):
    n=cube('node'+str(i),(x,-3.4,.45),(.10,.10,.08),m_mcd,.03)
    n.scale=(.2,.2,.2); n.keyframe_insert('scale',frame=1+i*10); n.scale=(1,1,1); n.keyframe_insert('scale',frame=25+i*10)
text('foot','ONE WAY FEAST  ·  67,666 IDs  ·  72 co-located pairs',(0,-4.7,.4),.18,m_cream)
# camera move through panels
for frame,x in [(1,0),(120,-6),(240,-3),(360,0),(480,3),(600,6),(672,0)]:
    cam.location.x=x; cam.data.ortho_scale=15 if frame in (1,672) else 8.0; cam.keyframe_insert('location',frame=frame); cam.data.keyframe_insert('ortho_scale',frame=frame)
# render settings
sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=672; sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x=640; sc.render.resolution_y=360; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'; sc.render.film_transparent=False
ROOT=Path(os.environ.get('OWF_CINEMA_DIR', Path(__file__).resolve().parents[1]))
sc.render.filepath=str(ROOT/'frames'/'frame_')
sc.render.image_settings.color_mode='RGBA'; sc.render.fps=24
# color management
sc.view_settings.look='AgX - Medium High Contrast'
# compositor vignette-ish via world only
# audio strip
try:
    seq=sc.sequence_editor_create(); strips=getattr(seq,'strips',None) or getattr(seq,'sequences',None); snd=strips.new_sound('migration-score',str(ROOT/'source'/'score.wav'),channel=1,frame_start=1)
except Exception as e: print('audio',e)
# save
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'迁址篇.blend'))
# render still at hero frame
sc.frame_set(1); sc.render.filepath=str(ROOT/'render'/'hero.png'); bpy.ops.render.render(write_still=True)
