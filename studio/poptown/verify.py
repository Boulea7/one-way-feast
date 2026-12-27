"""Cold-open checks for the three camera moves and the travelling paper props."""
import csv
import json
import subprocess
from math import acos, cos, pi, sin, sqrt
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sc = bpy.context.scene
r = sc.render
cam = sc.camera
work = Path(bpy.data.filepath).parent
labels = json.loads((work/"labels.json").read_text(encoding="utf-8"))
assert bpy.app.background and not bpy.app.autoexec_fail
assert (sc.frame_start,sc.frame_end,r.fps,r.fps_base,len(labels)) == (1,288,24,1.,288)
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,100)
assert (r.image_settings.color_mode,r.image_settings.file_format,r.image_settings.color_depth)==("RGB","PNG","8")
assert r.filepath=="//frames/shot_" and r.engine=="BLENDER_EEVEE"
assert r.use_motion_blur and cam.data.dof.use_dof
assert sc.eevee.use_fast_gi and 16<=sc.eevee.taa_render_samples<=24
assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=False)
assert not [im for im in bpy.data.images if im.source=="FILE"]
assert not [font for font in bpy.data.fonts if font.filepath!="<builtin>"]
assert not [ob for ob in sc.objects if ob.animation_data and ob.animation_data.drivers]
assert not bpy.data.texts
objects = sc.objects
clock = objects["Old Town Hall • fold"]
spire = objects["Belfry • copper crown"]
bucket, burger = (objects[name+" • folded menu"] for name in ("Bucket","Burger"))
red, gold = bucket.parent, burger.parent
pin = objects["One shared pin"]
axle = objects["Rolling brass spindle"]
road = objects["Ribbon • curved road"]
assert len(road.data.shape_keys.key_blocks)==48
assert all(ob.type=="MESH" for ob in (spire,bucket,burger,red,gold,pin,axle,road))
with (Path(__file__).resolve().parents[2]/"data/stores.csv").open(encoding="utf-8-sig") as file:
    rows = [row for row in csv.DictReader(file) if row["id"] in pin["location_records"].split(", ")]
assert len(rows)==2 and set(row["brand"] for row in rows)=={"kfc","mcd"}
assert {(float(row["lat"]),float(row["lon"])) for row in rows}=={
    (pin["latitude"],pin["longitude"])}=={(51.0967152,17.0341503)}
print("Two store records, one location",pin["location_records"],flush=True)


def project(point):
    u,v,z = world_to_camera_view(sc,cam,point)
    return np.array((3840*u,2160*(1-v)),float), z


def centre(name,obj,local,visible=False):
    p = obj.matrix_world@Vector(local)
    xy,z = project(p)
    if z>0:
        assert np.allclose(xy,row[name],atol=.08), (name,f,z,xy,row[name])
    if visible:
        assert z>0 and 0<xy[0]<3840 and 0<xy[1]<1820, (name,f,xy,z)
    return xy


def ray(obj,local,others=()):
    point = obj.matrix_world@Vector(local)
    graph = bpy.context.evaluated_depsgraph_get()
    direction = point-cam.location
    hit, _, _, _, ob, _ = sc.ray_cast(graph,cam.location,direction.normalized())
    assert hit and ob.name in (obj.name,*others),(f,obj.name,ob.name if ob else None)


def geometry(ob):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    m.calc_loop_triangles()
    v = np.empty(len(m.vertices)*3,"f")
    m.vertices.foreach_get("co",v)
    t = np.empty(len(m.loop_triangles)*3,"i4")
    m.loop_triangles.foreach_get("vertices",t)
    ev.to_mesh_clear()
    return v.reshape(-1,3),t.reshape(-1,3)


def solid(ob):
    v,t = cache[ob]
    matrix = np.asarray(ob.matrix_world)
    return BVHTree.FromPolygons(v@matrix[:3,:3].T+matrix[:3,3],t,all_triangles=True)


def plate_clearance():
    lower = (red,bucket,objects["Bucket • lettering"])
    upper = (gold,burger)
    all_parts = (*lower,*upper,pin)
    if not cache:
        for ob in all_parts:
            cache[ob] = geometry(ob)
    solids = {ob:solid(ob) for ob in all_parts}
    for a in lower:
        for b in upper:
            assert not solids[a].overlap(solids[b]), ("ticket contact",f,a.name,b.name)
    if f>=225:
        for a in (*lower,*upper):
            assert not solids[a].overlap(solids[pin]), ("pin contact",f,a.name)


cache = {}
max_turn = [0.,0.,0.]
max_step = [0.,0.,0.]
visible = {}
prev = None
for f,row in enumerate(labels,1):
    sc.frame_set(f)
    stage = 0 if f<=96 else 1 if f<=240 else 2
    for i,ob in enumerate((spire,red,road)):
        assert ob.hide_render==ob.hide_viewport==(i!=stage),(f,ob.name)
    assert abs(r.motion_blur_shutter) < 1e-6 if f in (96,97,240,241) else r.motion_blur_shutter>0
    if f not in (1,97,241):
        angle = 360/pi*acos(min(1.,abs(prev[0].dot(cam.rotation_quaternion))))
        max_turn[stage] = max(max_turn[stage],angle)
        max_step[stage] = max(max_step[stage],(cam.location-prev[1]).length)
    prev=cam.rotation_quaternion.copy(),cam.location.copy()
    assert cam.data.lens>0 and cam.data.dof.focus_distance>.4
    if stage==0:
        if f==1:
            v = [project(Vector((s*1.6,-1.998,.016)))[0] for s in (-1,1)]
            assert .61<(v[1][0]-v[0][0])/3840<.65
            assert clock.rotation_euler.x < -1.4
        if f>=60:
            assert abs(clock.rotation_euler.x)<.01
        xy = centre("clock",clock,(0,-.22,3.184+1.945*.345),f>=52)
        centre("spire",spire,(0,0,6.77))
        centre("tram",objects["Blue streetcar"],(0,0,.601),54<=f<=86)
        if f in (58,76,92):
            ray(clock.children[0],(0,-.22,3.184+1.945*.345))
        if f>=52:
            visible.setdefault("clock",[]).append(xy)
    elif stage==1:
        for name,obj in (("bucket",bucket),("burger",burger)):
            xy = centre(name,obj,(0,-.16,.729),135<=f<=173)
            centre(name+"Eye",obj.parent,(0,-.838,.031),188<=f<=217)
            if 149<=f<=168:
                assert abs(obj.rotation_euler.x)<.01 and abs(obj.parent.location.x)>1.9
                visible.setdefault(name,[]).append(xy)
            elif f>=193:
                assert abs(obj.rotation_euler.x+pi/2)<.001
            if f in (143,157,166):
                ray(obj,(0,-.04,.661))
        centre("pin",pin,(0,0,1.53),227<=f<=240)
        if f>=216:
            for tray in (red,gold):
                eyelet = tray.matrix_world@Vector((0,-.838,0))
                assert (eyelet.xy-pin.location.xy).length<.0001
        if f>=227:
            assert pin.location.z < red.location.z-.05
            assert pin.location.z+1.11 > gold.location.z+.051
        if f in (190,192,193,197,201,210,216,224,225,226,227,229,231,233,240):
            plate_clearance()
    else:
        centre("axle",axle,(-1.714,0,0))
        # Check the spindle rotation against the unrolled arc length and confirm its
        # height and orientation against the tangent of the rolling surface.
        s = float(road.data.shape_keys.key_blocks[f-241].name.split(" ")[-1]) if f>241 else 0.
        rad = sqrt(.287**2+.052*(26-s)/pi)
        angle = -max(0,s-14.2)/16.75
        y = min(s,14.2)-16.75*sin(angle)
        z = 16.75*(cos(angle)-1.)
        assert abs(axle.rotation_euler.x-angle-2*pi*(rad-.287)/.052)<.003
        assert (axle.location-Vector((0,y-(rad+.023)*sin(angle),z+(rad+.023)*cos(angle)))).length<.001
        if f>241:
            assert s>previous
            assert abs(road.data.shape_keys.key_blocks[f-241].value-1)<.001
        previous=s
        if f==288:
            horizon,_ = project(cam.location+Vector((0,50,0)))
            assert abs(horizon[0]-1920)<20 and abs(horizon[1]-929)<25
            assert abs(cam.data.lens-35)<.01
for tag,frames in visible.items():
    print(tag,"screen ranges",np.min(frames,axis=0),np.max(frames,axis=0),flush=True)
print("Peak camera rotation per frame",max_turn,"peak translation",max_step,flush=True)
assert max_turn[0]<4 and max_turn[1]<6 and max_turn[2]<16
assert max(max_step)<.7
payload = subprocess.check_output(["zstd","-qdc",bpy.data.filepath])
for prefix in (b"/Users/",b"/private/",b"/home/",b"/var/folders/",bytes(Path.home())):
    assert prefix not in payload,prefix
print(f"Verified {len(sc.objects)} objects, {len(labels)} frame projections and self-contained data.")
