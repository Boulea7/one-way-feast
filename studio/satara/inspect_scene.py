"""Read-only QC for the standalone Satara scene, no sibling files required.

blender -b --factory-startup --disable-autoexec -t 1 nh48.blend --python-exit-code 1 -P inspect_scene.py
"""
from math import asin, cos, isfinite, radians, sin, sqrt

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def close(actual, expected, label, tolerance=.0001):
    assert abs(actual - expected) < tolerance, (scene.frame_current, label, actual, expected)


def visible(obj, offset=0):
    point = obj.matrix_world.translation + Vector((0, 0, offset))
    x, y, depth = world_to_camera_view(scene, camera, point)
    assert .03 < x < .97 and .03 < y < .97 and lens.clip_start < depth < lens.clip_end, (
        scene.frame_current, obj.name, x, y, depth)


scene = bpy.context.scene
objects = scene.objects
assert not bpy.data.libraries and not bpy.utils.blend_paths(), bpy.utils.blend_paths()
for blocks in (bpy.data.collections, bpy.data.meshes, bpy.data.materials):
    for block in blocks:
        assert not block.library_weak_reference, block.name
for image in bpy.data.images:
    assert not image.filepath or image.packed_file, image.name
for kind in ('sounds', 'movieclips', 'cache_files', 'volumes'):
    assert not list(getattr(bpy.data, kind)), kind

render = scene.render
assert (render.fps, render.fps_base) == (24, 1)
assert (scene.frame_start, scene.frame_end, scene.frame_step) == (1, 480, 1)
assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (3840, 2160, 100)
assert sorted(m.frame for m in scene.timeline_markers) == [1, 97, 169, 241, 277, 381, 433]
assert render.engine == 'CYCLES' and scene.unit_settings.scale_length == 1
camera = scene.camera
lens = camera.data
assert lens.dof.use_dof and not lens.dof.focus_object

# v1.8.0 stops.csv, the two Satara references. Independently recover the
# centre-to-centre distance from lat/lon rather than reading the tape length.
ids = ('k-f3ca6c8666228', 'add-596af33db984c')
a, b, dl = map(radians, (17.729405, 17.729799, 74.017502 - 74.017601))
length = 2 * 6371008.8 * asin(sqrt(sin((b-a)/2)**2 + cos(a)*cos(b)*sin(dl/2)**2))
assert scene['point_ids'] == ', '.join(ids)
close(scene['separation_m'], length, 'reference distance', 1e-7)
x0 = -length/2
scene.frame_set(480)
pins = [objects['Pin · '+key] for key in ids]
food = [objects['Bucket'], objects['Sesame']]
rail, tape, head = (objects[name] for name in ('Rule · from K to M', 'Tape', 'Travelling head'))
assert tape.parent == rail
close(tape.dimensions.x, length, 'ruler mesh')
close(tape.location.x, length/2, 'ruler centre')
for index, model in enumerate(food):
    stop = model.parent
    assert stop['id'] == ids[index]
    assert len(model.instance_collection.objects) == (31, 23)[index]
    for obj in (model, stop, pins[index]):
        close(obj.matrix_world.translation.x, x0 + index*length, obj.name)
    close(stop.matrix_world.translation.y, 0, stop.name)
    close(pins[index].location.y, rail.location.y, 'projected pin')
close(rail.location.x, x0, 'zero mark')
ticks = [objects[f'Metre {i:02d}'] for i in range(1, 45)]
for i, tick in enumerate(ticks, 1):
    close(tick.location.x, x0+i, tick.name)

# The two one-way OSM axes are directed oppositely. Test the evaluated
# world transform against the lane at every frame, including outside shot 1.
roads = [objects['OSM w211854787'], objects['OSM w211854786']]
for i, road in enumerate(roads):
    close(road.location.y, (-42.3349385, -55.6569498)[i], road.name)
    close(road.rotation_euler.z, (.52582010, -2.61580417)[i], road.name)
fleet = [obj for obj in objects if 'metres_per_second' in obj]
assert len(fleet) == 7
hubs = [obj for obj in objects if obj.name.startswith('Driven axle')]
assert len(hubs) == 9 and all(hub.parent in fleet for hub in hubs)
truck = objects['lorry · moving']
assert truck['metres_per_second'] == 9
scene.frame_set(1)
for vehicle in fleet:
    assert vehicle.parent in roads and vehicle['metres_per_second'] > 0
    assert vehicle.instance_collection.objects and not vehicle.hide_render
starts = [(v, v.matrix_world.translation.copy(),
           v.parent.matrix_world.to_3x3().col[0] * v['metres_per_second']) for v in fleet]

cuts = []
last = None
for frame in range(1, 481):
    scene.frame_set(frame)
    seconds = (frame-1)/24
    pos = camera.matrix_world.translation.copy()
    assert all(isfinite(x) for row in camera.matrix_world for x in row)
    assert 45 < lens.lens < 56 and 10 < lens.dof.focus_distance < 130
    if last is not None:
        if (pos-last).length > 4:
            cuts.append(frame)
        elif frame <= 400:  # The camera settles before the final hold.
            assert (pos-last).length > 0, ('camera freeze', frame)
    last = pos
    for vehicle, origin, velocity in starts:
        close((vehicle.matrix_world.translation - origin - velocity*seconds).length,
              0, vehicle.name, .0003)
    for hub in hubs:
        close(hub.rotation_euler.y*.49, hub.parent['metres_per_second']*seconds, hub.name)
    if frame <= 96:
        visible(truck, 1.8)
    elif frame <= 240:
        visible(food[int(frame >= 169)], 1.8)
    elif frame >= 381:
        for obj in pins + food:
            visible(obj)
    span = length * min(1, max(0, (frame-277)/104))
    close(head.location.x, x0+span, 'travelling head')
    close(head.location.y, rail.location.y, 'travelling head alignment')
    # The mesh starts at a nonzero scale to avoid a singular transform.
    close(rail.scale.x*length, span+.00001*(length-span), 'deployed length')
    if 278 <= frame <= 379:
        visible(head)
        close(head.scale.x, 1, 'travelling head size')
    if 276 <= frame <= 381 or frame == 480:
        for i, tick in enumerate(ticks, 1):
            # Linear reveal begins half a frame before the slider passes.
            progress = min(1, max(0, (frame-277-104*i/length+.5)/1.5))
            close(tick.scale.x, progress, tick.name)
            if frame == 480:
                close(tick.dimensions.y, .456 if i % 5 else .81, tick.name)
    if frame >= 387:
        for pin in pins:
            close(pin.scale.x, 1, pin.name)
assert cuts == [97, 169, 241], cuts
print(f'Satara scene verified: 480 frames, {1+len(cuts)} shots, {len(fleet)} moving vehicles, '
      f'{length:.6f} m, {len(ticks)} intermediate marks, no external dependencies')
