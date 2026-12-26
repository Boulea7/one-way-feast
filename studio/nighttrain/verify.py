"""Inspect the reopened train, its track and both camera moves at every frame."""
from math import radians
from pathlib import Path
import subprocess

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = bpy.context.scene
render = scene.render
camera = scene.camera
assert (scene.frame_start, scene.frame_end, render.fps, render.fps_base) == (1, 384, 24, 1)
assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (3840, 2160, 100)
assert render.engine == 'BLENDER_EEVEE' and render.filepath == '//frames/shot_'
assert render.image_settings.file_format == 'PNG' and render.image_settings.color_mode == 'RGB'
assert camera.data.dof.use_dof and camera.data.type == 'PERSP'
assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=False)
assert not [image for image in bpy.data.images if image.source == 'FILE']
assert not any(o.type == 'FONT' for o in scene.objects) and not bpy.data.texts
train = scene.objects['Midnight express']
meals = [scene.objects[k] for k in ('Frango', 'X-búrguer')]
wheels = [o for o in scene.objects if o.name.startswith('Wheelset')]
assert len(wheels) == 12
track = [o for o in scene.objects if o.name.startswith('Main line')]
assert len(track) == 2
assert all(abs(max(v.co.z for v in o.data.vertices)) < 1e-6 for o in track)
for obj in meals:
    assert max((obj.matrix_world @ v.co).z for v in obj.data.vertices) < 3.61
assert len([o for o in scene.objects if o.instance_collection]) == 2


def check_visibility(obj):
    d = obj.matrix_world.translation - camera.location
    hit, _, _, _, target, _ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(),
                                             camera.location, d.normalized())
    assert hit and target == obj, (scene.frame_current, obj, target)


last = None
centers = [[], []]
foods = [[], []]
target = scene.objects['Switch target']
for f in range(1, 385):
    scene.frame_set(f)
    t = (f-1)/24
    expected = (.277*t + 3.956*(t*t/6.8 if t<3.4 else t-1.7)
                if f <= 192 else 400+3.463*(f-193)/24)
    assert abs(expected - train.location.x) < .0001
    rotation = camera.rotation_quaternion.copy()
    if last and f != 193:
        assert last.rotation_difference(rotation).angle < radians(3), f
    last = rotation
    for wheel in wheels:
        assert abs(wheel.matrix_world.translation.z - .319) < .00001
        assert abs(wheel.rotation_euler.y * .319 - expected) < .0001
    if f >= 62:
        assert abs(target.rotation_euler.z + radians(90)) < .0001
    if f == 62:
        assert max(o.matrix_world.translation.x for o in wheels) < 6.65
    if 73 <= f <= 192 or f >= 289:
        index = int(f >= 289)
        for offset, h in [(-9.65,1.1),(2.335,1.37)]:
            pos = world_to_camera_view(scene,camera,Vector((expected+offset,0,h)))
            centers[index].append(pos.x)
            assert .34 < pos.x < .98 and .15 < pos.y < .98, (f, pos)
        for obj in meals:
            for corner in obj.bound_box:
                pos = world_to_camera_view(scene,camera,obj.matrix_world @ Vector(corner))
                foods[index].append(pos.x)
                assert .34 < pos.x < .95 and .15 < pos.y < .975 and pos.z>0, (f,pos)
    if f in (83,107,152,192,193,217,256,296,336,384):
        for obj in meals:
            check_visibility(obj)

for n in (0,1):
    print('Title interval', n+1, 'couplers', min(centers[n]),max(centers[n]),
          'food extent',min(foods[n]),max(foods[n]))
data = subprocess.check_output(['zstd','-qdc',bpy.data.filepath])
for prefix in [b'/Users/', b'/private/', b'/home/', b'/var/folders/', bytes(Path.home())]:
    assert prefix not in data, prefix
print('Verified',len(scene.objects),'objects and 384 frames. No external dependencies or home paths.')
