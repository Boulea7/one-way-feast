"""Check the reopened standalone film by reading only its Blender data blocks.

Run blender -b movie.blend --python-exit-code 1 -P inspect_scene.py.
Margins are fractions of the whole picture during selected readable holds.
The camera may crop the same objects during macro shots and transitions.
"""
from math import hypot, isfinite, radians
import bpy
from mathutils import Vector


db = bpy.data
s = bpy.context.scene
r = s.render
obj = s.objects
assert s['edition'] == 'v1.9.0' and len(db.scenes) == 1
assert not db.libraries and not db.texts and not bpy.utils.blend_paths()
assert all(im.packed_file or not im.filepath for im in db.images)
assert len(obj) == len(db.objects) and all(not o.library and o.type != 'FONT' for o in obj)
assert (r.engine, r.fps, r.fps_base, r.resolution_x, r.resolution_y, r.resolution_percentage) == (
    'CYCLES', 24, 1., 3840, 2160, 100)
assert (s.frame_start, s.frame_end, s.frame_step) == (1, 768, 1)
assert r.use_motion_blur and s.cycles.samples == 24 and s.cycles.use_denoising
cuts = (1, 97, 145, 193, 289, 361, 421, 481, 553, 673)
markers = sorted(s.timeline_markers, key=lambda m: m.frame)
assert tuple(m.frame for m in markers) == cuts
cameras = [m.camera for m in markers]
assert len(db.cameras) == len(set(cameras)) == len({c.data for c in cameras}) == 10
assert all(c.name == f'{i:02} • {m.name}' for i, (c, m) in enumerate(zip(cameras, markers), 1))


def child(parent, stem):
    result, = [c for c in parent.children if c.name.split('.')[0] == stem]
    assert not result.hide_render
    return result


def mesh(o):
    assert o.type == 'MESH' and not o.hide_render and len(o.data.polygons) > 0, o.name
    return o


# Confirm the menu by its geometry and paints, not just its parent label.
keys = [obj[f'Double key {i:02}'] for i in range(1, 50)]
assert sum(o.name.startswith('Double key ') for o in obj) == 49
menus, peaks = [], {}
for index, key in enumerate(keys):
    row, col = divmod(index, 7)
    assert key.parent == obj['Forty-nine pairs']
    assert abs(key.location.x - (col - 3) * 2.142) < .0001
    assert abs(key.location.y - (3 - row) * 1.254) < .0001
    special = index == 24
    pair = child(key, 'Pair • M + M' if special else 'Pair • M + K')
    menu = mesh(child(pair, 'Menu'))
    menus.append(menu)
    mesh(child(pair, 'Two saucers'))
    paints = menu.data.materials
    assert 'Milk bread • crust' in paints and ('Extra crisp' in paints) != special
    for sign in (-1, 1):
        food = {paints[p.material_index].name for p in menu.data.polygons if sign * p.center.x > .1}
        assert ('Milk bread • crust' in food) == (sign < 0 or special)
        assert ('Extra crisp' in food) == (sign > 0 and not special)
    if not special:
        peaks[key] = 578 + round(hypot(col-3, row-3)*10.49) + col + row

numbers = [mesh(obj[k]) for k in ('1025', '1026', '1033')]
for n in numbers:
    assert n.parent == obj['Unit ' + n.name]
left, adjacent, right = [n.parent.parent for n in numbers]
assert left == adjacent and left != right
assert obj['Burger sign'].parent.parent == left
assert obj['Chicken sign'].parent.parent == right
floors = [obj[f'Floor {i}'] for i in range(6)]
for floor, title, level in ((floors[0], 'FOOD HALL', 'G'), (floors[5], 'CINEMA', '5')):
    assert mesh(obj[title]).parent == mesh(obj[level]).parent == floor
    mesh(child(floor, 'Meal emblem'))
    mesh(child(floor, 'Illuminated signs'))
car = obj['Elevator']
assert car.parent == floors[0].parent == floors[5].parent
assert all(abs(o.location.z - .636 - 1.575*i) < .0001 for i, o in enumerate(floors))
cables = [o for o in obj if o.name.split('.')[0] == 'Cable']
assert len(cables) == 2
opening = mesh(child(child(obj['Shared marker'], 'Face 1'), '0 m'))
question = mesh(child(child(obj['Shared marker'], 'Face 2'), '?'))
shared = mesh(child(child(obj['One map point'], 'Face 1'), '0 m'))
badges = [mesh(child(o, 'Billboard')) for o in obj if o.name.split('.')[0] == 'Match']
assert len(badges) == 2
assert abs(abs(badges[0].parent.location.z-badges[1].parent.location.z)-7.875) < .0001

# Project the entire local bounding box of each subject onto its active camera.
holds = (
    (52, 96, 'Opening', [opening]),
    (116, 144, 'Double frontage', numbers[:2]),
    (157, 192, 'Single frontage', numbers[2:]),
    (231, 288, 'Both shops', numbers),
    (235, 288, 'Common pin', [shared]),
    (289, 340, 'Lower level', [obj['G'], obj['FOOD HALL']]),
    (361, 420, 'Lift', [obj['Direction']]),
    (421, 480, 'Upper level', [obj['5'], obj['CINEMA']]),
    (526, 552, 'Tower', [obj['G'], obj['5'], *badges]),
    (553, 577, 'Centre', [menus[24]]),
    (634, 672, 'All 49', menus),
    (673, 678, 'Return', [opening]),
    (689, 702, 'Question', [question]),
    (722, 768, 'Final', [opening]),
)
margins = {}
last = None
graph = bpy.context.evaluated_depsgraph_get()
for f in range(1, 769):
    s.frame_set(f)
    cam = s.camera
    assert cam == cameras[sum(k <= f for k in cuts)-1], f
    assert cam.data.dof.use_dof and cam.data.dof.focus_distance > 1
    assert all(isfinite(v) for v in (*cam.location, *cam.rotation_quaternion, cam.data.lens))
    if f not in cuts:
        assert 0 < (cam.location-last).length < 2.5, f
    last = cam.location.copy()
    proj = cam.calc_matrix_camera(graph, x=3840, y=2160) @ cam.matrix_world.inverted()
    for start, stop, label, items in holds:
        if start <= f <= stop:
            for item in items:
                transform = proj @ item.matrix_world
                for corner in item.bound_box:
                    x, y, z, w = transform @ Vector((*corner, 1.))
                    assert w > 0 and -w < z < w
                    space = .5*(1-max(abs(x), abs(y))/w)
                    margins[label] = min(margins.get(label, (1.,)), (space, f, item.name))
    if 289 <= f <= 552:
        t = min(1., max(0., (f-337)/100))
        dz = 7.875*t*t*(3-2*t)
        assert abs(car.location.z - floors[0].location.z - dz) < .0001, f
        assert all(abs(c.scale.z + dz - 7.975) < .0001 for c in cables)
    if 553 <= f <= 672:
        for key, peak in peaks.items():
            target = {553: .125, peak: .575, 672: .364}.get(f)
            if target is not None:
                assert abs(key.location.z-target) < .0001, (f, key.name)
        if f in (569, 582, 650):
            assert abs(keys[24].location.z-{569: .999, 582: .317, 650: .66}[f]) < .0001
    if f in (106, 116, 157):
        plate = numbers[(106, 116, 157).index(f)].parent
        assert abs(plate.rotation_euler.x-radians(-8)) < .0001
    if f in (690, 720):
        assert abs(obj['Shared marker'].rotation_euler.z-radians(183 if f == 690 else 367)) < .0001

assert len(margins) == len(holds)
for label, (space, frame, name) in margins.items():
    print(f'{label}: {space:.2%} minimum edge clearance at frame {frame} ({name})')
assert min(v[0] for v in margins.values()) > .015
print('PASS', len(obj), 'objects', len(db.meshes), 'meshes', len(db.materials),
      'paints, 768 frames, 10 shots, 49 pairs, 0 external files.')
