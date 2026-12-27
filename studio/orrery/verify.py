"""Check the packed film in a fresh offline Blender process, without the builder."""
import argparse
import json
from math import degrees, isclose
from pathlib import Path
import subprocess
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--fraction",type=float,help="Compare with this value instead of just the stored fraction")
parser.add_argument("--labels",action="store_true",help="Export measured 4K screen positions to labels.json")
parser.add_argument("--preview",type=int,nargs="+")
parser.add_argument("--scale",type=int,default=33)
parser.add_argument("--samples",type=int)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])

assert bpy.app.background and bpy.data.filepath and "--disable-autoexec" in sys.argv
root = Path(bpy.data.filepath).parent
s = bpy.context.scene
render = s.render
assert (s.frame_start,s.frame_end,render.fps,render.fps_base)==(1,624,24,1)
assert (render.resolution_x,render.resolution_y,render.resolution_percentage)==(3840,2160,100)
assert render.engine=="BLENDER_EEVEE" and render.filepath=="//frames/shot_"
assert render.image_settings.file_format=="PNG" and render.image_settings.color_mode=="RGB"
assert render.image_settings.color_depth=="8" and not render.film_transparent
assert s.eevee.use_fast_gi and 16<=s.eevee.taa_render_samples<=24
assert not bpy.data.libraries and not bpy.data.texts and not bpy.utils.blend_paths(packed=False)
assert not [o for o in s.objects if o.type=="FONT"]
for o in s.objects:
    assert not (o.animation_data and o.animation_data.drivers)
plates = {"meridian.png":4096,"landform.png":4096,"luna.png":3072,
          "kaolin.png":3072,"wafer.png":2048,"carton.png":2048}
seen = set()
for image in bpy.data.images:
    if image.source=="FILE":
        assert image.name in plates and image.size[0]==plates[image.name], (image.name,tuple(image.size))
        packed, = image.packed_files
        assert packed.filepath==image.filepath=="//"+image.name
        assert image.packed_file and image.packed_file.size>1000
        seen.add(image.name)
assert seen==set(plates)
contents = subprocess.check_output(["zstd","-qdc",bpy.data.filepath])
for prefix in [b"/Users/",b"/home/",b"/private/",b"/var/folders/",bytes(Path.home())]:
    assert prefix not in contents, prefix
del contents

a = s.objects["Earth datum"]
b = s.objects["Moon datum"]
gate = s.objects["End of saved span"]
clamp = s.objects["Sliding index"]
web = s.objects["Distance ribbon"]
great = s.objects["Great wheel"]
pinion = s.objects["Reversing pinion"]
fraction = s["travel_fraction"]
if args.fraction is not None:
    assert isclose(fraction,args.fraction,abs_tol=1e-12)
assert 0<fraction<1
L = s["centre_span"]
assert isclose((b.location-a.location).length,L,abs_tol=1e-6)
assert isclose(great["module"],pinion["module"])
assert isclose((great.location-pinion.location).length,
               great["module"]*(great["teeth"]+pinion["teeth"])/2, abs_tol=1e-6)
assert a.location.y==b.location.y and a.location.z==b.location.z
assert a.location.x==0 and b.location.x==L
assert abs(max(v.co.x for v in clamp.data.vertices))<1e-7
assert max(v.co.x for v in web.data.vertices)==1
cuts = {m.frame:m.camera for m in s.timeline_markers if m.camera}
assert sorted(cuts)==[1,97,145,241,337,385,529]
assert len(set(cuts.values()))==7


def projected(p):
    v = world_to_camera_view(s,s.camera,Vector(p))
    return (v.x*3840,(1-v.y)*2160,v.z)


def first_at(x):
    """At full scale the first surface in the gap must be black flocking."""
    source = Vector((x,s.camera.location.y,s["rail_height"]))
    hit,_,_,_,ob,_ = s.ray_cast(bpy.context.evaluated_depsgraph_get(),source,Vector((0,1,0)))
    assert hit
    return ob.name


labels = {}
previous = None
last_x = 0.
worst = 0.
max_err = 0.
for frame in range(1,625):
    s.frame_set(frame)
    if frame in cuts:
        cam = cuts[frame]
        previous = None
    assert s.camera==cam, (frame,s.camera.name,cam.name)
    if frame in (96,97,144,145,240,241,336,337,384,385,528,529):
        assert render.motion_blur_shutter==0
    if previous is not None:
        angle = degrees(previous.rotation_difference(cam.rotation_quaternion).angle)
        assert angle<3, (frame,angle)
        worst = max(worst,angle)
    previous = cam.rotation_quaternion.copy()
    if 385<=frame<=528:
        assert cam.data.type=="ORTHO" and not cam.data.dof.use_dof
    else:
        assert cam.data.type=="PERSP" and cam.data.dof.use_dof
    if frame==1:
        phase = great.rotation_euler.y*great["teeth"]+pinion.rotation_euler.y*pinion["teeth"]
    assert abs(great.rotation_euler.y*great["teeth"]+
               pinion.rotation_euler.y*pinion["teeth"]-phase)<.00012
    x = gate.location.x
    assert x>=last_x-1e-6 and x<=L*fraction+1e-6
    assert abs(web.scale.x-x)<1.1e-6
    if frame<=239:
        assert x==0
    if 240<=frame<=493:
        assert x>last_x, (frame,x,last_x)
    if frame>=493:
        assert abs(x/L-fraction)<1e-7
    last_x = x
    if frame>=145:
        earth = projected(a.location)
        moon = projected(b.location)
        origin,end = [projected((p,gate.location.y,gate.location.z)) for p in (0,L)]
        edge = projected(gate.location)
        pts = dict(earth=earth,moon=moon,start=origin,stop=end,index=edge)
        labels[frame] = {k:[round(u,3),round(v,3)] if d>0 else None for k,(u,v,d) in pts.items()}
    if 337<=frame<=528 or frame>=588:
        assert 120<edge[0]<3720 and 100<edge[1]<1790, (frame,edge)
    if 385<=frame<=528:
        for name,(u,v,depth) in pts.items():
            assert depth>0 and 170<u<3670 and 200<v<1780, (frame,name,u,v)
        assert abs(earth[0]-origin[0])<.001 and abs(moon[0]-end[0])<.001
        assert abs(earth[1]-moon[1])<.001 and abs(origin[1]-end[1])<.001
        assert abs(edge[1]-end[1])<.001
        error = abs(edge[0]-(earth[0]+x/L*(moon[0]-earth[0])))
        max_err=max(max_err,error)
        assert error<.002, (frame,error)
    if frame in (385,456,493,528):
        assert first_at(x-.012)=="Sliding index"
        assert first_at(x/2)=="Distance ribbon"
        assert first_at((x+L)/2)=="Anodised channel"
        print("Measured frame",frame,labels[frame],"gap (px)",round(end[0]-edge[0],3))
print(f"Verified 624 frames, {len(s.objects)} objects, {len(seen)} packed plates and {len(cuts)} cameras.")
print(f"Stopped at {fraction:.10f} of the centre span. Maximum projection error {max_err:.6f} px.")
print(f"Worst camera rotation step within a take {worst:.3f} degrees.")
if args.labels:
    (root/"labels.json").write_text(json.dumps(labels,ensure_ascii=False,separators=(",",":"))+"\n","utf-8")
if args.preview:
    render.resolution_percentage = args.scale
    if args.samples:
        s.eevee.taa_render_samples = args.samples
    for f in args.preview:
        if not 1<=f<=624:
            raise ValueError(f)
        s.frame_set(f)
        prefix = "uhd" if args.scale==100 else "check"
        render.filepath = str(root/f"{prefix}_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
