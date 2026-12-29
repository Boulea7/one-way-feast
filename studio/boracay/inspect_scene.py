"""Open a copy in Blender in background mode, with auto-execution off."""
from math import isfinite

import bpy


scene = bpy.context.scene
assert not bpy.data.libraries
assert not bpy.utils.blend_paths()
for blocks in (bpy.data.collections, bpy.data.meshes, bpy.data.materials):
    assert all(not b.library_weak_reference for b in blocks)
for image in bpy.data.images:
    assert not image.filepath or image.packed_file, image.name
for kind in ('sounds', 'movieclips', 'cache_files', 'volumes'):
    assert not list(getattr(bpy.data, kind)), kind

assert scene.render.fps == 24 and scene.render.fps_base == 1
assert scene.frame_start == 1 and scene.frame_end == 384
assert scene.render.resolution_x == 3840 and scene.render.resolution_y == 2160
assert sorted(m.frame for m in scene.timeline_markers) == [1, 79, 193, 289]
assert len(bpy.data.collections['01 · Double sesame'].objects) == 23
assert len(bpy.data.collections['02 · Crispy bucket'].objects) == 31
camera = scene.camera
assert camera and camera.data.dof.use_dof
for index in (1, 78, 79, 122, 192, 193, 243, 288, 289, 384):
    scene.frame_set(index)
    assert all(isfinite(v) for row in camera.matrix_world for v in row)
    assert 68 < camera.data.lens < 89 and 1 < camera.data.dof.focus_distance < 25
print('Island scene verified:', len(bpy.data.objects), 'objects, 4 shots, no external dependencies')
