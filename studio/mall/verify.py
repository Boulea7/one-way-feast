"""Reopen the miniature and check its timeline, camera clearance and framing."""
from math import radians
from pathlib import Path
import subprocess

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = bpy.context.scene
camera = scene.camera
render = scene.render
assert (scene.frame_start, scene.frame_end, render.fps, render.fps_base) == (1, 288, 24, 1)
assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (3840, 2160, 100)
assert render.filepath == '//frames/shot_' and render.engine == 'BLENDER_EEVEE'
assert render.image_settings.file_format == 'PNG' and render.image_settings.color_mode == 'RGB'
assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=False)
assert not [image for image in bpy.data.images if image.source == 'FILE']
assert camera.data.dof.use_dof and camera.data.type == 'PERSP'
assert len(scene.objects['OSM • 52 vertices'].data.vertices) == 104
assert scene.objects['OSM • 52 vertices']['source'].endswith('way/529263041')
west = scene.objects['Skylight • West']
east = scene.objects['Skylight • East']
signs = [o for o in scene.objects if o.name.startswith('Letreiro • luzes')]
assert len(signs) == 2

previous = None
crossing = []
extents = []
for frame in range(1, 289):
    scene.frame_set(frame)
    rotation = camera.rotation_quaternion.copy()
    if previous:
        assert previous.rotation_difference(rotation).angle < radians(3), frame
    previous = rotation
    assert abs(east.location.x + west.location.x) < .001
    if frame <= 73:
        assert 0 < east.location.x < .018
    if frame >= 120:
        assert east.location.x > 4.6
    if 2.71 < camera.location.z < 3.22:
        crossing.append(frame)
        assert abs(camera.location.x) < east.location.x - .15, frame
        assert abs(camera.location.y) < 3.51, (frame, camera.location)
    if frame >= 138:
        for sign in signs:
            points = [sign.matrix_world @ Vector((x, -1.0, 4.39 + z))
                      for x, z in ((0, 0), (-1.35, 0), (1.35, 0), (0, 1.35), (0, -1.35))]
            for p in points:
                pixel = world_to_camera_view(scene, camera, p)
                assert .03 < pixel.x < .972 and .24 < pixel.y < .98 and pixel.z > 0, (frame, pixel)
                if frame >= 158:
                    extents.append((pixel.x, 1 - pixel.y))
            if frame in (138, 163, 194, 233, 268, 288):
                graph = bpy.context.evaluated_depsgraph_get()
                ray = points[0] - camera.location
                hit, _, _, _, obj, _ = scene.ray_cast(graph, camera.location, ray.normalized())
                assert hit and obj.name.startswith(('Frango', 'X-búrguer')), (frame, obj)
assert len(crossing) >= 2
print('Frames crossing the roof', crossing)
print('Sign ranges in screen space', [(min(axis), max(axis)) for axis in zip(*extents)])
data = subprocess.check_output(['zstd', '-qdc', bpy.data.filepath])
for prefix in [b'/Users/', b'/private/', b'/home/', b'/var/folders/', bytes(Path.home())]:
    assert prefix not in data, prefix
print('Verified 288 frames and', len(scene.objects), 'objects, no external dependencies or home path.')
