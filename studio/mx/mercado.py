"""Miniature Yucatán market cart and pierced papel picado for Blender.

Only Blender and its bundled Python are needed. Local coordinates are in
metres, with +Z up, -Y towards the viewer. All three functions return a
single empty; use its transform to position the complete prop.
"""

from itertools import pairwise
from math import atan2, ceil, cos, pi, sin, sqrt, tau
from random import Random

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# Swatches in sRGB. Metallic finishes are reserved for exposed metal and foil.
COLORS = {
    'linen': 'FFF1CE',
    'red': 'E43134',
    'paint': '08705C',
    'jade': '00A99A',
    'mint': '7ED5A9',
    'night': '103F3A',
    'rose': 'EE376D',
    'gold': 'FFB516',
    'orange': 'FF7216',
    'rubber': '282634',
    'board': '163431',
    'umber': '57301D',
    'oak': 'A95128',
    'honey': 'DE8841',
    'wood': 'E9A354',
    'sap': 'F9C97B',
    'clay': 'C95832',
    'leaf': '357B3B',
    'fern': '79AD43',
    'lime': '94C936',
    'citrus': 'FF9624',
    'flesh': 'EB3845',
    'ripe': 'FF4826',
    'corn': 'FFE16A',
    'peel': '07804B',
    'pear': 'B4DA53',
    'olive': '6D8724',
    'soil': '47332B',
    'brass': 'ECAB44',
    'steel': 'C9DEDB',
    'rope': 'A55A33',
    'sunfoil': 'FFCD42',
    'rosefoil': 'FF487D',
    'seafoil': '2DD6B2',
    'cherry': 'AF132E',
    'pacific': '0F928F',
    'nectar': 'FF7A06',
}
METALS = {'brass', 'steel', 'sunfoil', 'rosefoil', 'seafoil'}
PAPER = ('red', 'jade', 'gold', 'rose', 'linen', 'paint', 'orange')


def _linear(value):
    x = value / 255.0
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def _material(key):
    name = 'Mercado • ' + key
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    rgba = (*(_linear(v) for v in bytes.fromhex(COLORS[key])), 1.0)
    m.diffuse_color = rgba
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = rgba
    p.inputs['Metallic'].default_value = 0.78 if key in METALS else 0.0
    p.inputs['Roughness'].default_value = (
        0.29 if key in METALS else 0.41 if key in ('citrus', 'lime', 'peel', 'flesh', 'ripe') else 0.67
    )
    return m


def _root(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = 0.18
    return obj


def _circle(n):
    return ((cos(tau * i / n), sin(tau * i / n)) for i in range(n))


class _Batch:
    """Accumulate loose parts in memory, grouped by finish, not by fruit."""

    def __init__(self, parent, name):
        self.parent = parent
        self.name = parent.name + ' • ' + name
        self.verts, self.faces, self.ids, self.soft = [], [], [], []
        self.palette = {}

    def face(self, pts, key, smooth=False):
        self.faces.append(tuple(pts))
        self.ids.append(self.palette.setdefault(key, len(self.palette)))
        self.soft.append(smooth)

    def points(self, pts):
        start = len(self.verts)
        self.verts.extend(tuple(p) for p in pts)
        return list(range(start, len(self.verts)))

    def flush(self, bevel=0.0, thick=0.0):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        for key in self.palette:
            mesh.materials.append(_material(key))
        mesh.polygons.foreach_set('material_index', self.ids)
        mesh.polygons.foreach_set('use_smooth', self.soft)
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = self.parent
        if thick:
            m = obj.modifiers.new('Paper edge', 'SOLIDIFY')
            m.thickness, m.offset = thick, 0
        if bevel:
            m = obj.modifiers.new('Hand-rounded edges', 'BEVEL')
            m.width, m.segments, m.harden_normals = bevel, 2, True
            m = obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
            m.keep_sharp = True
        return obj

    def bridge(self, a, b, key, smooth=True, loop=True):
        n = len(a)
        for i in range(n if loop else n - 1):
            j = (i + 1) % n
            self.face((a[i], a[j], b[j], b[i]), key[i] if isinstance(key, list) else key, smooth)

    def box(self, pos, size, key, axes=(X, Y, Z)):
        pos = Vector(pos)
        x, y, z = (v * d / 2 for v, d in zip(axes, size))
        a, b = (
            self.points(pos + u * x + v * y + w * z for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
            for w in (-1, 1)
        )
        self.face(a[::-1], key)
        self.bridge(a, b, key, False)
        self.face(b, key)

    def beam(self, a, b, width, depth, key, normal=Y):
        a, b = Vector(a), Vector(b)
        dz = (b - a).normalized()
        dx = normal.cross(dz).normalized()
        self.box((a + b) / 2, (width, depth, (b - a).length), key, (dx, dz.cross(dx), dz))

    def tube(self, path, radius, key, n=8, cycle=False, ref=None):
        path = list(map(Vector, path))
        end = len(path) - 1
        first = prev = None
        for i, p in enumerate(path):
            tangent = (
                path[(i + 1) % len(path) if cycle else min(i + 1, end)] - path[i - 1 if cycle else max(i - 1, 0)]
            ).normalized()
            if ref is None:
                ref = X if abs(tangent.x) < 0.91 else Y
            across = tangent.cross(ref).normalized()
            ref = across.cross(tangent)
            r = radius[i] if isinstance(radius, (list, tuple)) else radius
            row = self.points(p + r * (u * ref + v * across) for u, v in _circle(n))
            if i == 0:
                first = row
            else:
                self.bridge(prev, row, key[i - 1] if isinstance(key, list) else key)
            prev = row
        if cycle:
            self.bridge(prev, first, key)
        else:
            self.face(first[::-1], key[0] if isinstance(key, list) else key)
            self.face(prev, key[-1] if isinstance(key, list) else key)

    def ring(self, center, r, section, key, axis=Y, n=32):
        center = Vector(center)
        a = X if axis == Z or axis == Y else Y
        b = axis.cross(a)
        self.tube([center + r * (u * a + v * b) for u, v in _circle(n)], section, key, 8, True, axis)

    def fruit(self, pos, size, key, n=12, bands=8, tilt=0.0, taper=0.0, skew=0.0):
        """Low-poly ellipsoid including optional shoulder, lean and two-tone rind."""
        x, y, z = size
        pos = Vector(pos)
        up, right = cos(tilt) * Z + sin(tilt) * X, cos(tilt) * X - sin(tilt) * Z
        bottom, top = self.points((pos - z * up, pos + z * up))
        shade = lambda i: key[i] if isinstance(key, list) else key
        prev = None
        for i in range(1, bands):
            h = -cos(pi * i / bands)
            r = sin(pi * i / bands) * (1 + taper * h)
            row = self.points(
                pos + (u * x * r + skew * x * r * r) * right + v * y * r * Y + z * h * up for u, v in _circle(n)
            )
            if prev is None:
                for j in range(n):
                    self.face((bottom, row[(j + 1) % n], row[j]), shade(j), True)
            else:
                self.bridge(prev, row, key)
            prev = row
        for j in range(n):
            self.face((top, prev[j], prev[(j + 1) % n]), shade(j), True)

    def leaf(self, start, end, half, bend, key='leaf', back='fern', across=X):
        a, b, d = Vector(start), Vector(end), Vector(bend)
        side = across.normalized()
        rib = side.cross(b - a).normalized()
        prev = None
        for i in range(6):
            t = i / 5
            mid = a + (b - a) * t + 4 * t * (1 - t) * d
            w = half * (0.017 + sin(pi * t) ** 0.75)
            row = self.points((mid - w * side, mid + 0.33 * w * rib, mid + w * side))
            if prev is not None:
                self.bridge(prev, row, [key, back], False, False)
            prev = row


def _cart(frame, detail, accent):
    # Posts and rolling chassis. The deck surface is at 0.92 m.
    for x in (-0.855, 0.855):
        detail.tube([(x, -0.658, 0.303), (x, 0.658, 0.303)], 0.042, 'night', 14)
        for y in (-0.35, 0.35):
            frame.box((x, y, 0.362), (0.116, 0.115, 0.182), 'night')
        for s in (-1, 1):
            # Cast brass hub, lacquered spokes and cream pinstripe on the tyre.
            c = Vector((x, 0.554 * s, 0.303))
            detail.ring(c, 0.264, 0.039, 'rubber', n=44)
            detail.ring(c, 0.235, 0.021, 'brass', n=38)
            detail.ring(c + 0.036 * s * Y, 0.264, 0.0068, 'linen', n=42)
            detail.ring(c + 0.017 * s * Y, 0.22, 0.009, accent)
            for u, v in _circle(12):
                detail.tube([c, c + 0.23 * (u * X + v * Z)], [0.015, 0.010], 'brass', 7)
            detail.tube([c - 0.041 * Y, c + 0.041 * Y], 0.060, 'paint', 20)
            detail.tube(
                [c + 0.036 * s * Y, c + 0.071 * s * Y, c + 0.079 * s * Y], [0.049, 0.044, 0.030], 'brass', 14
            )
            detail.tube([c + 0.076 * s * Y, c + 0.084 * s * Y], 0.017, 'steel')
    frame.box((0, 0, 0.623), (2.34, 0.91, 0.433), 'night')
    frame.box((0, 0, 0.446), (2.41, 0.974, 0.082), 'paint')
    frame.box((0, 0, 0.495), (2.39, 0.945, 0.021), 'brass')
    frame.box((0, 0, 0.840), (2.45, 1.008, 0.059), 'paint')
    frame.box((0, 0, 0.893), (2.56, 1.108, 0.054), 'honey')
    for i in range(15):
        for y in (-0.455, 0.455):
            frame.box(((i - 7) * 0.154, y, 0.655), (0.150, 0.022, 0.303), 'paint')
    for s in (-1, 1):
        frame.box((s * 1.174, 0, 0.665), (0.034, 0.87, 0.314), 'jade')
        for y in (-0.43, 0.43):
            frame.box((s * 1.169, y, 0.641), (0.072, 0.077, 0.339), 'brass')
            for z in (0.546, 0.766):
                detail.fruit((s * 1.17, y * 1.094, z), (0.013, 0.012, 0.013), 'night', 8, 5)
            frame.box((s * 1.188, y, 1.598), (0.063, 0.066, 1.38), 'honey')
            for z in (0.98, 2.132):
                frame.box((s * 1.188, y, z), (0.081, 0.085, 0.106), 'paint')
                frame.box((s * 1.188, y, z + 0.055), (0.083, 0.089, 0.018), 'brass')
        frame.beam((s * 1.187, -0.61, 2.232), (s * 1.187, 0.61, 2.232), 0.064, 0.064, 'honey', X)
        for d in (-1, 1):
            frame.beam((s * 1.188, d * 0.43, 1.958), (s * 0.876, d * 0.43, 2.239), 0.055, 0.042, 'honey')
            frame.beam((s * 1.188, d * 0.43, 2.232), (s * 1.188, 0, 2.609), 0.055, 0.052, 'oak', X)
        # Portable cart handle and brackets.
        for yy in (-0.284, 0.284):
            frame.beam((s * 1.164, yy, 0.721), (s * 1.482, yy, 0.806), 0.046, 0.047, 'paint')
        detail.tube([(s * 1.475, -0.325, 0.805), (s * 1.475, 0.325, 0.805)], 0.033, 'oak', 12)
        for yy in (-0.307, 0.307):
            detail.tube([(s * 1.475, yy - 0.022, 0.805), (s * 1.475, yy + 0.022, 0.805)], 0.037, 'brass', 12)
    # Inlaid blossoms visible between the wheels.
    for side in (-1, 1):
        for i in range(-2, 3):
            p = Vector((i * 0.212, 0.473 * side, 0.656))
            for a, b in _circle(8):
                petal = p + 0.059 * (a * X + b * Z)
                detail.fruit(
                    petal,
                    (0.019, 0.010, 0.038),
                    'linen' if i % 2 == 0 else 'gold',
                    8,
                    5,
                    tilt=pi / 2 - atan2(b, a),
                    taper=0.17,
                )
            detail.fruit(p + 0.012 * side * Y, (0.034, 0.014, 0.034), accent, 10, 6)
        for z in (0.537, 0.778):
            detail.tube([(-1.13, side * 0.473, z), (1.13, side * 0.473, z)], 0.007, 'gold', 6)
            for i in range(8):
                detail.fruit(((i - 3.5) * 0.283, side * 0.476, z), (0.018, 0.010, 0.018), 'linen', 7, 4)
    frame.box((0, 0.297, 1.047), (2.248, 0.416, 0.254), 'oak')
    frame.box((0, 0.297, 1.178), (2.262, 0.448, 0.032), 'sap')
    for i in range(4):
        x = (i - 1.5) * 0.553
        frame.box((x, 0.515, 1.047), (0.527, 0.028, 0.192), 'honey')
        frame.box((x, 0.535, 1.047), (0.464, 0.016, 0.142), 'wood')
        detail.tube([(x, 0.54, 1.047), (x, 0.558, 1.047)], 0.019, 'umber', 8)
        detail.fruit((x, 0.561, 1.047), (0.031, 0.022, 0.031), 'brass', 12, 8)
    frame.box((0, 0, 2.596), (2.917, 0.069, 0.074), 'honey')
    for y in (-0.44, 0.44):
        frame.box((0, y, 2.227), (2.737, 0.064, 0.071), 'paint')
    for x in (-1.349, 0, 1.349):
        for d in (-1, 1):
            frame.beam((x, 0, 2.61), (x, d * 0.832, 2.244), 0.049, 0.057, 'oak', X)
        frame.box((x, 0, 2.235), (0.047, 1.673, 0.052), 'honey')


def _canopy(parent, bits, accent):
    cloth = _Batch(parent, 'Striped canvas')
    # Sewn gores rising over the ridge. Each valance has one deep scallop
    # along its lower edge and a contrasting bound hem.
    w, depth, count = 1.474, 0.862, 11

    def drape(i, t, k):
        bulge = sin(pi * t)
        return Vector(
            (
                -w + 2 * w * (i + t) / count,
                depth * k,
                2.686 - 0.391 * abs(k) - 0.035 * sin(pi * abs(k)) + 0.019 * bulge,
            )
        )

    for i in range(count):
        color = accent if i % 2 == 0 else 'linen'
        us = [j / 12 for j in range(13)]
        prev = None
        for kk in range(-8, 9):
            row = cloth.points(drape(i, t, kk / 8) for t in us)
            if prev:
                cloth.bridge(prev, row, color, True, False)
            prev = row
        for side in (-1, 1):

            def scallop(t, h, i=i, side=side):
                p = drape(i, t, side)
                return p + Vector(
                    (
                        0,
                        side * h * (0.017 + 0.021 * sin(pi * t)),
                        -h * (0.103 + 0.090 * sqrt(max(0.0, 1 - (2 * t - 1) ** 2))),
                    )
                )

            prev = None
            for h in (0, 0.73, 0.87, 1):
                row = cloth.points(scallop(t, h) for t in (us if side == 1 else reversed(us)))
                if prev:
                    cloth.bridge(
                        prev, row, color if h != 0.87 else ('linen' if color == accent else 'gold'), True, False
                    )
                prev = row
            bits.tube([scallop(t, 1) for t in us], 0.007, 'gold', 6)
        if i:
            bits.tube([drape(i, 0, k / 8) + 0.006 * Z for k in range(-8, 9)], 0.005, 'sap', 5)
    for side in (-1, 1):
        bits.tube(
            [drape(i if i < count else count - 1, 0 if i < count else 1, side) for i in range(count + 1)],
            0.013,
            'linen',
            8,
        )
        for x in (-1.447, 1.447):
            bits.tube([(x, side * 0.89, 2.198), (x, side * 0.89, 2.097)], 0.007, 'rope', 6)
            bits.fruit((x, side * 0.89, 2.099), (0.028, 0.028, 0.029), 'jade', 9, 5)
            bits.tube(
                [(x, side * 0.89, 2.081), (x, side * 0.89, 2.052), (x, side * 0.89, 1.984)],
                [0.014, 0.027, 0.046],
                'gold',
                10,
            )
            bits.ring(Vector((x, side * 0.89, 2.055)), 0.024, 0.006, accent, Z, 12)
        # Painted end boards inset from the fabric.
        edge = cloth.points([(side * 1.446, -0.84, 2.252), (side * 1.446, 0.84, 2.252), (side * 1.446, 0, 2.651)])
        cloth.face(edge if side == 1 else edge[::-1], 'linen')
        bits.tube([(side * 1.454, -0.84, 2.248), (side * 1.454, 0.84, 2.248)], 0.021, accent, 8)
        bits.tube(
            [(side * 1.457, -0.812, 2.288), (side * 1.457, 0, 2.669), (side * 1.457, 0.812, 2.288)], 0.017, 'gold'
        )
    cloth.flush(thick=0.008)
    # Scalloped enamel seal: a cut citrus with two real, folded leaves.
    c = Vector((0, -0.922, 2.265))
    bits.tube([c, c + 0.099 * Y], 0.058, 'oak', 14)
    bits.tube([c + 0.037 * Y, c - 0.016 * Y], 0.217, 'paint', 44)
    bits.ring(c - 0.015 * Y, 0.211, 0.011, 'brass', n=42)
    bits.tube([c - 0.016 * Y, c - 0.027 * Y], 0.166, 'linen', 40)
    for i in range(8):
        alpha = tau * i / 8 + 0.040
        pts = [c - 0.029 * Y + 0.018 * Vector((cos(alpha + 0.352), 0, sin(alpha + 0.352)))]
        pts.extend(
            c - 0.029 * Y + 0.145 * Vector((cos(alpha + t * 0.176), 0, sin(alpha + t * 0.176))) for t in range(5)
        )
        bits.face(bits.points(pts), 'orange' if i % 2 else 'gold')
    bits.leaf(
        c - 0.032 * Y + 0.14 * Z,
        c - 0.022 * Y + 0.168 * X + 0.304 * Z,
        0.058,
        (0.032, -0.015, 0.005),
        'jade',
        'paint',
    )
    bits.leaf(
        c - 0.034 * Y + 0.134 * Z,
        c - 0.02 * Y - 0.109 * X + 0.27 * Z,
        0.041,
        (-0.014, -0.011, 0.028),
        'mint',
        'leaf',
    )


def _crate(frame, bits, rng, x, y, z, w, d):
    frame.box((x, y, z + 0.017), (w - 0.03, d - 0.03, 0.034), 'oak')
    for side in (-1, 1):
        for end in (-1, 1):
            frame.box(
                (x + side * (w / 2 - 0.038), y + end * (d / 2 - 0.038), z + 0.094), (0.039, 0.043, 0.181), 'wood'
            )
        for h in (0.046, 0.128):
            frame.box(
                (x, y + side * (d / 2 - 0.012), z + h), (w, 0.024, 0.066), rng.choice(('wood', 'honey', 'wood'))
            )
            frame.box((x + side * (w / 2 - 0.012), y, z + h), (0.024, d - 0.044, 0.066), 'honey')
            for sign in (-1, 1):
                bits.fruit(
                    (x + sign * (w / 2 - 0.039), y + side * d / 2, z + h), (0.009, 0.005, 0.009), 'umber', 7, 4
                )
        frame.box((x, y + side * d / 2, z + 0.172), (w + 0.007, 0.027, 0.022), 'sap')


def _wedge(bits, origin, radius, angle=0):
    # Watery red flesh, a curved white pith and a three-dimensional rind.
    origin = Vector(origin)
    u, v = X * cos(angle) + Y * sin(angle), -X * sin(angle) + Y * cos(angle)

    def p(r, a, y=0.0):
        return origin + r * radius * (u * sin(a) - Z * cos(a)) + v * y

    for side in (-1, 1):
        center = bits.points([origin + 0.046 * side * v])[0]
        prev = None
        for rad, key in ((0.834, 'flesh'), (0.927, 'linen'), (1.0, 'peel')):
            row = bits.points(p(rad, (i - 8) * 0.153, 0.046 * side) for i in range(17))
            if not prev:
                for j in range(16):
                    face = (center, row[j], row[j + 1])
                    bits.face(face if side < 0 else face[::-1], key)
            else:
                bits.bridge(prev, row, key, False, False)
            prev = row
    a = bits.points(p(1.0, (i - 8) * 0.153, -0.046) for i in range(17))
    b = bits.points(p(1.0, (i - 8) * 0.153, 0.046) for i in range(17))
    bits.bridge(b, a, 'peel', True, False)
    for s in (-1, 1):
        a = bits.points((origin - 0.046 * v, origin + 0.046 * v, p(1, s * 1.224, 0.046), p(1, s * 1.224, -0.046)))
        bits.face(a, 'flesh')
    for i in range(-3, 4):
        bits.fruit(p(0.61 if i % 2 else 0.49, i * 0.274, -0.048), (0.005, 0.004, 0.010), 'umber', 7, 4, -i * 0.274)


def _pineapple(bits, p):
    bits.fruit(p, (0.098, 0.094, 0.151), 'gold', 12, 9, taper=-0.14)
    # The rough hide is a staggered series of six-sided scales.
    for i in range(-2, 3):
        h = i * 0.045
        for j in range(10):
            a = (j + 0.5 * (i % 2)) * tau / 10
            mid = p + Vector((cos(a), sin(a), 0)) * 0.094 * (1 - h * 0.9) * sqrt(1 - (h / 0.157) ** 2) + h * Z
            tang = Vector((-sin(a), cos(a), 0))
            v = bits.points(
                (
                    mid - 0.028 * Z,
                    mid + 0.022 * tang,
                    mid + 0.026 * Z,
                    mid - 0.022 * tang,
                    mid + 0.012 * Vector((cos(a), sin(a), 0)),
                )
            )
            for k in range(4):
                bits.face((v[k], v[(k + 1) % 4], v[4]), 'honey' if k < 2 else 'corn')
    top = p + 0.121 * Z
    for i in range(13):
        a = i * 2.4
        radial = cos(a) * X + sin(a) * Y
        bits.leaf(
            top,
            top + (0.147 - i * 0.009) * radial + (0.064 + i * 0.016) * Z,
            0.028,
            0.042 * Z,
            'leaf',
            'fern' if i % 3 else 'mint',
            Z.cross(radial),
        )


def _bunch(bits, p, scale=1.0):
    for j in range(7):
        a = (j - 3) * 0.442
        lateral = X * sin(a) - Y * cos(a)
        path = []
        for t in (0, 0.17, 0.38, 0.58, 0.78, 0.94, 1.0):
            path.append(
                p + scale * (lateral * (0.15 * sin(2.65 * t) + 0.042 * t) - (0.25 * t + 0.047 * sin(pi * t)) * Z)
            )
        bits.tube(
            path,
            [scale * r for r in (0.013, 0.022, 0.034, 0.037, 0.029, 0.014, 0.009)],
            ['pear', 'gold', 'corn', 'corn', 'gold', 'umber'],
            8,
        )


def _fruit_counter(frame, bits, rng):
    # Four front bays, with a stepped shelf of tropical fruit behind them.
    for i in range(3):
        _crate(frame, bits, rng, -0.846 + 0.566 * i, -0.220, 0.92, 0.547, 0.544)
    for i in range(4):
        _crate(frame, bits, rng, -0.846 + 0.566 * i, 0.302, 1.194, 0.546, 0.384)
    mottled = ['peel', 'peel', 'fern'] * 7
    for i in range(2):
        p = Vector((-0.983 + i * 0.272, -0.092, 1.094))
        bits.fruit(p, (0.131, 0.131, 0.164), mottled, 21, 12, tilt=(-0.25 if i else 0.14))
        bits.tube([p + 0.159 * Z, p + 0.187 * Z - 0.02 * X], 0.008, 'olive')
    _wedge(bits, (-0.849, -0.368, 1.284), 0.208, -0.03)
    for index in range(2):
        x = -0.28 + index * 0.566
        for h in range(3):
            n = 4 - h
            r = 0.064
            for ix in range(n):
                for iy in range(n):
                    pos = Vector(
                        (x + (ix - (n - 1) / 2) * 0.124, -0.216 + (iy - (n - 1) / 2) * 0.124, 1.029 + h * 0.095)
                    )
                    pos += Vector([rng.uniform(-0.007, 0.007) for _ in range(3)])
                    if not index:
                        color = rng.choice(('orange', 'citrus', 'orange', 'gold'))
                        bits.fruit(pos, (r, r, 0.064), color)
                    else:
                        color = rng.choice(('lime', 'fern', 'pear', 'lime'))
                        bits.fruit(pos, (0.061, 0.059, 0.067), color, 10, 7, rng.uniform(-0.4, 0.36), -0.085)
                    if iy == 0 or h == 2:
                        top = pos + Z * 0.064
                        bits.fruit(top, (0.010, 0.010, 0.005), 'olive', 7, 4)
                        if rng.random() > 0.40:
                            bits.leaf(
                                top,
                                top + Vector((rng.choice((-0.045, 0.064)), -0.041, 0.026)),
                                0.019,
                                0.024 * Z,
                                'leaf',
                                'peel',
                                Y,
                            )
    # Three pineapple crowns break the horizontal line of the back row.
    for i, (x, y) in enumerate(((-1.019, 0.377), (-0.840, 0.251), (-0.690, 0.390))):
        _pineapple(bits, Vector((x, y, 1.401 + i * 0.017)))
    for i in (0, 1):
        for j in (0, 1):
            p = Vector((-0.410 + j * 0.237, 0.222 + i * 0.156, 1.33))
            bits.fruit(p, (0.101, 0.083, 0.133), 'gold', 13, 8, tilt=0.66 - j * 1.15, taper=0.18, skew=0.12)
    for j in (-1, 1):
        p = Vector((-0.292 + j * 0.113, 0.242, 1.506))
        bits.fruit(p, (0.091, 0.078, 0.126), 'orange', 14, 9, j * 0.29)
        bits.fruit(p - 0.04 * Y, (0.084, 0.045, 0.119), 'corn', 14, 9, j * 0.29)
        bits.fruit(p - 0.079 * Y, (0.036, 0.011, 0.067), 'ripe', 12, 7, j * 0.29)
        for i in range(12):
            t = i * 2.4
            bits.fruit(
                p - 0.089 * Y + Vector((0.026 * cos(t), 0, 0.051 * sin(t))), (0.007, 0.005, 0.008), 'umber', 6, 4
            )
    for i in range(2):
        for j in range(4):
            for k in range(3):
                mid = Vector((0.096 + j * 0.125 + i * 0.565, 0.195 + 0.116 * k, 1.343 + rng.uniform(-0.023, 0.031)))
                if i:
                    bits.fruit(mid, (0.056, 0.053, 0.114), 'leaf', 10, 8, rng.uniform(-0.4, 0.4), -0.28)
                else:
                    bits.fruit(
                        mid,
                        (0.065, 0.065, 0.103),
                        rng.choice(('ripe', 'flesh', 'red')),
                        10,
                        7,
                        rng.uniform(-0.3, 0.3),
                        -0.10,
                    )
                bits.leaf(
                    mid + Z * 0.083, mid + Vector((0.041, -0.056, 0.176)), 0.028, 0.025 * Z, 'fern', 'peel', Y
                )
    _bunch(bits, Vector((0.272, 0.341, 1.681)), 1.04)


def _scale(frame, bits, fixed_needle):
    c = Vector((0.845, -0.227, 0.92))
    frame.box(c + 0.039 * Z, (0.393, 0.38, 0.078), 'paint')
    frame.box(c + 0.083 * Z, (0.344, 0.315, 0.024), 'brass')
    body = c + 0.258 * Z
    bits.tube([body + 0.135 * Y, body - 0.129 * Y], 0.175, 'red', 36)
    bits.tube([body - 0.128 * Y, body - 0.153 * Y], 0.153, 'linen', 36)
    bits.ring(body - 0.15 * Y, 0.153, 0.012, 'brass')
    dial = body - 0.156 * Y
    for i in range(-10, 11):
        vec = sin(i * 0.228) * X + cos(i * 0.228) * Z
        bits.tube(
            [dial + vec * (0.088 if not i % 5 else 0.108), dial + vec * 0.128],
            0.0045 if i % 5 == 0 else 0.0028,
            'night',
            6,
        )
    if fixed_needle:
        bits.tube([dial - 0.029 * Z, dial + 0.076 * X + 0.082 * Z], [0.012, 0.003], 'red', 7)
    bits.tube([dial - 0.021 * Y, dial], 0.021, 'brass', 14)
    for x in (-1, 1):
        bits.tube([body + x * 0.082 * X, body + 0.186 * Z + x * 0.082 * X], 0.017, 'steel', 9)
    t = body + 0.187 * Z
    bits.tube(
        [t, t + 0.012 * Z, t + 0.073 * Z, t + 0.084 * Z, t + 0.085 * Z, t + 0.024 * Z],
        [0.108, 0.137, 0.228, 0.225, 0.219, 0.123],
        'steel',
        36,
    )
    bits.ring(t + 0.081 * Z, 0.226, 0.009, 'brass', Z)
    for a, b in ((-0.08, 0.019), (0.073, 0.019), (0.004, -0.063)):
        pt = t + Vector((a, b, 0.104))
        bits.fruit(pt, (0.072, 0.066, 0.084), 'gold' if a < 0 else 'ripe', 12, 9, 0.43, 0.2)
        bits.leaf(pt + 0.081 * Z, pt + 0.083 * X + 0.114 * Z, 0.029, 0.032 * Z, 'leaf', 'peel', Y)


def _chalkboard(frame, bits):
    at = Vector((1.130, -0.827, 0.40136))
    # Eased A-frame. Let both pairs of feet rest on the street.
    up = Vector((0, 0.231, sqrt(1 - 0.231**2)))
    back = up.cross(X)
    axes = (X, back, up)

    def loc(x, h, depth=-0.025):
        return at + x * X + h * up + depth * back

    frame.box(at, (0.465, 0.040, 0.534), 'board', axes)
    for s in (-1, 1):
        frame.box(loc(0.249 * s, -0.030, 0), (0.046, 0.050, 0.756), 'honey', axes)
        frame.box(loc(0, 0.269 * s, 0), (0.47, 0.058, 0.049), 'wood', axes)
        frame.beam((1.130 + 0.249 * s, -0.619, 0.00315), loc(0.249 * s, 0.277, 0.04), 0.040, 0.041, 'oak', X)
        bits.tube([loc(s * 0.249, 0.273, -0.037), loc(s * 0.249, 0.273, 0.082)], 0.014, 'brass')
        bits.fruit(loc(s * 0.249, -0.267, -0.030), (0.012, 0.011, 0.012), 'umber', 7, 4)
    # Hand-lettered "FRUTA" and a peso price. Avoid any font dependencies.
    alphabet = {
        'F': [[(0, 0), (0, 1), (0.65, 1)], [(0, 0.56), (0.5, 0.56)]],
        'R': [
            [(0, 0), (0, 1), (0.45, 1), (0.62, 0.85), (0.62, 0.58), (0.4, 0.48), (0, 0.48)],
            [(0.28, 0.48), (0.65, 0)],
        ],
        'U': [[(0, 1), (0, 0.17), (0.15, 0), (0.46, 0), (0.63, 0.18), (0.63, 1)]],
        'T': [[(0, 1), (0.68, 1)], [(0.34, 1), (0.34, 0)]],
        'A': [[(0, 0), (0.30, 1), (0.40, 1), (0.7, 0)], [(0.14, 0.38), (0.56, 0.38)]],
        '$': [
            [(0.59, 0.85), (0.44, 1), (0.1, 0.9), (0, 0.66), (0.57, 0.42), (0.62, 0.19), (0.29, 0), (0.02, 0.14)],
            [(0.27, 1.22), (0.27, -0.18)],
        ],
        '1': [[(0, 0.77), (0.31, 1), (0.31, 0)], [(0, 0), (0.6, 0)]],
        '8': [
            [
                (0.14, 0.5),
                (0, 0.69),
                (0.04, 0.90),
                (0.23, 1),
                (0.48, 0.96),
                (0.65, 0.77),
                (0.52, 0.56),
                (0.14, 0.5),
                (0, 0.28),
                (0.02, 0.11),
                (0.20, 0),
                (0.52, 0.02),
                (0.66, 0.28),
                (0.52, 0.56),
            ]
        ],
    }
    for text, start, z, h, spacing, r, key in (
        ('FRUTA', -0.19, 0.102, 0.083, 0.081, 0.006, 'linen'),
        ('$18', -0.170, -0.098, 0.129, 0.116, 0.0075, 'gold'),
    ):
        for j, c in enumerate(text):
            for stroke in alphabet[c]:
                pts = [
                    loc(start + j * spacing + h * (a + 0.038 * b), z + b * h + 0.005 * sin(j * 1.5))
                    for a, b in stroke
                ]
                bits.tube(pts, r, key, 6)
    for h, col in ((0.069, 'mint'), (-0.155, 'linen')):
        bits.tube([loc(-0.185, h), loc(0.183, h + 0.017)], 0.004, col, 6)
    for x in (-0.111, 0, 0.111):
        bits.fruit(loc(x, -0.202), (0.023, 0.010, 0.020), 'orange', 10, 7)
        bits.leaf(loc(x, -0.184), loc(x + 0.031, -0.166), 0.013, -0.004 * Y, 'fern', 'pear', Z)


def _street(frame, bits, rng):
    _chalkboard(frame, bits)
    # A small ribbed terracotta pot, with a rosette of folded agave leaves.
    c = Vector((-1.313, -0.648, 0))
    bits.tube(
        [c, c + 0.018 * Z, c + 0.252 * Z, c + 0.268 * Z, c + 0.320 * Z],
        [0.127, 0.126, 0.188, 0.202, 0.204],
        'clay',
        28,
    )
    for z, r, key in (
        (0.067, 0.139, 'gold'),
        (0.182, 0.172, 'linen'),
        (0.197, 0.174, 'linen'),
        (0.315, 0.20, 'orange'),
    ):
        bits.ring(c + z * Z, r, 0.008, key, Z, 26)
    bits.tube([c + 0.316 * Z, c + 0.325 * Z], 0.181, 'soil', 24)
    p = c + 0.324 * Z
    for j in range(24):
        a = j * 2.40
        u = cos(a) * X + sin(a) * Y
        d = 0.266 - j * 0.010
        bits.leaf(
            p + 0.033 * u,
            p + u * d + Z * (0.047 + j * 0.021),
            0.047,
            0.068 * Z - 0.024 * u,
            'paint' if j % 2 else 'leaf',
            'jade' if j % 3 else 'fern',
            Z.cross(u),
        )
    # Woven citrus basket tucked under the counter.
    c = Vector((-0.286, -0.709, 0))
    bits.tube([c, c + 0.207 * Z], [0.146, 0.228], 'oak', 26)
    for j in range(10):
        bits.ring(c + Z * (0.012 + 0.022 * j), 0.146 + j * 0.009, 0.012, 'wood' if j % 2 else 'honey', Z, 26)
    for a, b in _circle(20):
        v = a * X + b * Y
        bits.tube([c + 0.157 * v + 0.009 * Z, c + 0.209 * Z + 0.238 * v], 0.006, 'sap', 5)
    bits.ring(c + 0.220 * Z, 0.228, 0.017, 'honey', Z, 30)
    for n, r, h in ((10, 0.164, 0.218), (6, 0.094, 0.291), (1, 0, 0.336)):
        for a, b in _circle(n):
            loc = c + Vector((a * r, b * r, h + rng.uniform(-0.009, 0.009)))
            bits.fruit(loc, (0.055, 0.055, 0.053), rng.choice(('orange', 'citrus', 'gold')), 10, 7)
            bits.leaf(loc + 0.051 * Z, loc + 0.052 * Z + 0.049 * X, 0.014, 0.016 * Z, 'leaf', 'peel', Y)
    for x, y in ((-0.015, -0.85), (0.095, -0.811), (0.162, -0.897)):
        bits.fruit((x, y, 0.053), (0.053, 0.053, 0.053), 'orange', 10, 8)
    # Swagged bananas and punched-tin pendant.
    p = Vector((-0.834, -0.506, 1.954))
    bits.tube([p - 0.024 * Z, p + 0.313 * Z], 0.009, 'rope', 6)
    bits.tube([p, p + 0.092 * Z], 0.023, 'olive', 9)
    _bunch(bits, p, 1.125)
    _bunch(bits, p - 0.109 * Z, 0.872)
    c = Vector((0.897, -0.356, 1.843))
    bits.tube([c, c + 0.434 * Z], 0.009, 'night', 6)
    bits.fruit(c - 0.029 * Z, (0.054, 0.054, 0.072), 'corn', 12, 9)
    bits.tube(
        [c - 0.018 * Z, c + 0.025 * Z, c + 0.092 * Z, c + 0.130 * Z], [0.155, 0.126, 0.053, 0.046], 'paint', 20
    )
    bits.ring(c - 0.018 * Z, 0.158, 0.009, 'brass', Z)
    for a, b in _circle(20):
        bits.fruit(c + Vector((0.138 * a, 0.138 * b, 0.009)), (0.008, 0.008, 0.009), 'corn', 7, 4)


def make_market(name, seed=0, fixed_needle=True):
    """Build a self-contained market cart at street level, front facing -Y."""
    root = _root(name)
    rng = Random(seed)
    frame = _Batch(root, 'Joinery')
    parts = _Batch(root, 'Hardware')
    produce = _Batch(root, 'Harvest')
    trim = _Batch(root, 'Sidewalk')
    accent = 'red' if seed % 3 == 0 else ('jade' if seed % 3 == 1 else 'rose')
    _cart(frame, parts, accent)
    _canopy(root, parts, accent)
    _fruit_counter(frame, produce, rng)
    _scale(frame, parts, fixed_needle)
    _street(frame, trim, rng)
    frame.flush(bevel=0.006)
    parts.flush()
    produce.flush()
    trim.flush()
    return root


def _punches(pattern):
    """Build a stencil in unit-width paper coordinates, from top to bottom."""
    count = (8, 7, 9)[pattern]
    outer = [(-0.5, 0.0), (0.5, 0.0)]
    for i in range(count * 8 + 1):
        x = 0.5 - i / (count * 8)
        v = (i % 8) / 4 - 1
        lower = 0.761 + 0.059 * sqrt(1 - v * v)
        outer.append((x, lower))
    holes = []

    def oval(x, y, a, b, tilt=0, sides=10):
        holes.append(
            [
                (x + a * u * cos(tilt) - b * v * sin(tilt), y + a * u * sin(tilt) + b * v * cos(tilt))
                for u, v in _circle(sides)
            ]
        )

    # Large flower, with an uncut ring around the core. Alternating large
    # openings read as a rosette even in a wide shot.
    mid = 0.397
    petals = (10, 8, 12)[pattern]
    oval(0, mid, 0.053, 0.053, pi / 8, 8)
    for i in range(petals):
        t = (i + 0.5 * pattern) * tau / petals
        a, b = cos(t), sin(t)
        radius = 0.164 if pattern != 2 or i % 2 == 0 else 0.135
        span = 0.077 if pattern != 2 or i % 2 == 0 else 0.044
        oval(radius * a, mid + radius * b, span, (0.034, 0.046, 0.030)[pattern], t, 4 if pattern == 1 else 8)
        t += pi / petals
        oval(0.229 * cos(t), mid + 0.229 * sin(t), 0.024, 0.019, t, 4)
    # The edge is perforated right down to the hand-cut scallops.
    for i in range(13):
        oval((i - 6) * 0.074, 0.069, 0.025, 0.022, 0, 4 if i % 2 else 8)
    for i in range(count):
        x = (i + 0.5) / count - 0.5
        oval(x, 0.740, 0.038, 0.044, 0, 8 if pattern == 0 else 4)
    for side in (-1, 1):
        for i in range(7):
            oval(0.458 * side, mid + (i - 3) * 0.080, 0.022, 0.028, 0, 4)
        for j in (-1, 1):
            # Fans spread out from each corner. Gaps between die cuts keep
            # all their surrounding paper connected.
            oval(side * 0.355, mid + j * 0.193, 0.056, 0.037, -0.58 * side * j, 8)
            oval(side * 0.259, mid + j * 0.245, 0.042, 0.025, -0.27 * side * j, 4)
            oval(side * 0.370, mid + j * 0.100, 0.033, 0.021, -1.05 * side * j, 4)
            oval(side * 0.167, mid + j * 0.258, 0.023, 0.026, 0, 8)
            oval(side * 0.390, mid + j * 0.255, 0.024, 0.023, 0, 4)
        oval(side * 0.342, mid, 0.066, 0.041, 0, 8 if pattern == 1 else 4)
    return outer, holes


def _inside(x, y, poly):
    odd = False
    x0, y0 = poly[-1]
    for x1, y1 in poly:
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            odd = not odd
        x0, y0 = x1, y1
    return odd


def _stencil(index):
    """Constrained triangles with open holes, suitable for casting shadows."""
    outline, holes = _punches(index)
    vertices, edges, bounds = [], [], []
    for polygon in [outline] + holes:
        start = len(vertices)
        vertices.extend([Vector(v) for v in polygon])
        edges.extend((start + i, start + (i + 1) % len(polygon)) for i in range(len(polygon)))
        xs, ys = zip(*polygon)
        bounds.append((min(xs), min(ys), max(xs), max(ys), polygon))
    # These guide points make the top edge follow the cord, and give
    # enough subdivisions in the solid areas to curl the paper.
    vertices.extend(Vector((i / 16, 0)) for i in range(-7, 8))
    vertices.extend(Vector((s * 0.5, k * 0.065)) for s in (-1, 1) for k in range(1, 12))
    vertices.extend(Vector((x * 0.076, y * 0.070)) for x in range(-6, 7) for y in range(1, 11))
    verts, _, faces, *_ = delaunay_2d_cdt(vertices, edges, [], 1, 0.00001, False)
    keep = []
    for tri in faces:
        a, b, c = [verts[i] for i in tri]
        x, y = (a + b + c) / 3
        if not _inside(x, y, outline):
            continue
        if any(_inside(x, y, loop) for x0, y0, x1, y1, loop in bounds[1:] if x0 <= x <= x1 and y0 <= y <= y1):
            continue
        # Stencil y increases downward. Reverse winding to face local -Y.
        keep.append(tri[::-1])
    indices = sorted({i for tri in keep for i in tri})
    lookup = {i: j for j, i in enumerate(indices)}
    return [verts[i] for i in indices], [tuple(lookup[i] for i in tri) for tri in keep]


def make_garland(name, width=10.0, seed=0):
    """A freely hanging paper banner. The two suspension points are at
    (±width/2, 0, 0); the central drop of the rope is 0.6 m for street spans.
    """
    if width <= 0:
        raise ValueError('The garland needs a positive span')
    rng = Random(seed)
    root = _root(name)
    fabric = _Batch(root, 'Papel picado')
    string = _Batch(root, 'Braided cotton')
    sag = min(0.6, 0.13 * width)

    def cord(x):
        return Vector((x, 0.0, -sag * (1 - (2 * x / width) ** 2)))

    n = max(16, ceil(width * 16))
    string.tube([cord((i / n - 0.5) * width) for i in range(n + 1)], 0.010, 'rope', 9)
    # Two contrasting strands wound around the main rope.
    n = max(48, ceil(width * 53))
    for sign in (-1, 1):
        string.tube(
            [
                cord((i / n - 0.5) * width) + sign * 0.009 * (Y * cos(i * 1.01) + Z * sin(i * 1.01))
                for i in range(n + 1)
            ],
            0.003,
            'sap',
            5,
        )
    num = max(1, round(width / 0.815))
    pitch = width / num
    span = min(0.796, 0.855 * pitch)
    dies = [_stencil(i) for i in range(3)]
    for i in range(num):
        center = (i + 0.5 - num / 2) * pitch
        key = PAPER[(seed + i) % len(PAPER)]
        verts, faces = dies[(seed + i) % len(dies)]
        billow, swing, twist = rng.uniform(0.025, 0.057), rng.uniform(-0.070, 0.070), rng.uniform(-0.22, 0.22)
        phase = rng.uniform(0, tau)

        def fold(u, v, center=center, twist=twist, swing=swing, billow=billow, phase=phase):
            x = center + u * span
            shift = v * (twist * u + swing + billow * sin(3 * pi * u + phase))
            lift = 0.06 * v * sin(3 * pi * u + phase) ** 2 + 0.11 * v * v
            return cord(x) + span * (Y * shift - Z * v * (1 - lift))

        ids = fabric.points(fold(u, v) for u, v in verts)
        for face in faces:
            fabric.face([ids[k] for k in face], key, True)
        # Folded edge wraps the support line. Two small knots per flag.
        string.tube([fold(k / 16, 0) for k in range(-8, 9)], 0.014, key, 8)
        for side in (-1, 1):
            x = center + side * 0.476 * span
            string.ring(cord(x), 0.016, 0.005, 'linen', X, 10)
    string.flush()
    fabric.flush(thick=0.002)
    return root


# Paper frills are individual folded strips, not an alpha mask. Their paper
# backing and gilt creases keep a readable silhouette in both near and far shots.
_THEMES = (
    ('cherry', 'red', 'rose', 'gold', 'nectar', 'jade', 'paint'),
    ('paint', 'pacific', 'jade', 'gold', 'linen', 'rose', 'cherry'),
    ('rose', 'rose', 'cherry', 'jade', 'gold', 'orange', 'red'),
    ('orange', 'gold', 'corn', 'red', 'cherry', 'pacific', 'jade'),
)
_FOILS = ('sunfoil', 'rosefoil', 'seafoil')


def _ruffle(paper, center, w, normal, a, b, reach, flare, count, color, rng):
    """Fluted fringe: continuous folded base, split and slightly curled ends."""
    v = normal.cross(w)
    start, height = a
    end, rim = b
    phase = rng.uniform(-0.15, 0.15)
    # A continuous under-band shadows the hand-cut seams between the strips.
    rows = []
    for x, r in (a, b):
        rows.append(paper.points(center + normal * x + r * (u * w + y * v) for u, y in _circle(count)))
    paper.bridge(rows[0], rows[1], color)
    for j in range(count):
        angle = phase + tau * j / count
        width = 0.51 * tau / count
        delta = rng.uniform(0.85, 1.1)
        curl = rng.uniform(-0.24, 0.24) * width
        # Each strip spans one ridge with sloping faces on either side.
        previous = None
        for i, (axial, radius, spread) in enumerate(
            ((start, height, 1.0), (end, rim + flare * 0.12, 1.0), (end + reach * delta, rim + flare * delta, 0.90))
        ):
            verts = []
            for col in (-1, 0, 1):
                t = angle + col * width * spread + curl * (i == 2)
                crease = (1 - abs(col)) * flare * (0.08, 0.37, 0.73)[i]
                verts.append(
                    center + normal * (axial + crease * 0.36) + (radius + crease) * (cos(t) * w + sin(t) * v)
                )
            row = paper.points(verts)
            if previous:
                paper.bridge(previous, row, color, False, False)
            previous = row


def _flower(bits, center, normal, seed, rng):
    # A pleated corona of unglazed tissue surrounds the foil rosette on
    # both faces, so the back of a swinging prop is also camera-ready.
    colors = _THEMES[seed % len(_THEMES)]
    for i, (height, radius, h, r, n) in enumerate(
        (
            (0.018, 0.239, 0.048, 0.239, 58),
            (0.054, 0.235, 0.091, 0.226, 54),
            (0.099, 0.218, 0.133, 0.200, 50),
            (0.141, 0.196, 0.166, 0.175, 43),
            (0.176, 0.169, 0.198, 0.142, 36),
            (0.202, 0.137, 0.223, 0.105, 28),
            (0.224, 0.101, 0.240, 0.067, 22),
        )
    ):
        _ruffle(bits, center, X, normal, (height, radius), (h, r), 0.013, 0.020, n, colors[i], rng)
    # Starburst of gilt foil with a contrasting button in the middle.
    c = center + normal * 0.244
    colors = ('sunfoil', 'gold', 'rosefoil') if seed % 3 != 2 else ('seafoil', 'mint', 'sunfoil')
    points = []
    for i, (a, b) in enumerate(_circle(28)):
        points.append(
            c + (0.088 if not i % 2 else 0.055) * (a * X + b * normal.cross(X)) + 0.009 * (i % 2) * normal
        )
    ring = bits.points(points)
    tip = bits.points([c + normal * 0.033])[0]
    for i in range(28):
        bits.face((ring[i], ring[(i + 1) % 28], tip), colors[i % 2])
    bits.fruit(c + normal * 0.024, (0.040, 0.019, 0.040), colors[2], 14, 8)


def _streamers(trim, tip, out, ray, seed, rng):
    # A short outward flick gives way to gravity. Twist individual ribbon
    # facets so the coloured metallic foils catch moving reflections.
    up = ray == 0
    side_tip = ray in (2, 5)
    lower = ray in (3, 4)
    direction = 1 if ray in (1, 2, 3) else -1
    for j in range(7):
        side = (1 if j % 2 else -1) if up else direction
        spread = j / 6 - 0.5
        extent = (0.197 + 0.051 * rng.random()) if lower else (0.125 + 0.089 * rng.random())
        amplitude = (0.075 + 0.108 * rng.random()) if up else (0.016 + 0.048 * rng.random())
        if side_tip:
            amplitude *= 0.56
        thickness = rng.uniform(0.007, 0.011)
        phase = rng.random() * tau
        twist = rng.uniform(1.9, 4.1) * side
        color = _FOILS[(ray + seed + j) % 3] if j % 3 else PAPER[(seed + j + ray) % 7]
        prev = None
        for k in range(11):
            t = k * 0.1
            rise = sin(pi * t)
            p = tip + (0.027 if lower or side_tip else 0.045) * rise * out
            p += side * (t * amplitude + 0.009 * sin(8 * t + phase) * t) * X
            p += t * (0.159 * spread + 0.015 * sin(t * 7 + phase)) * Y
            p -= Z * t * extent
            if up:
                p += X * side * 0.056 * rise
            angle = phase + twist * t
            ribbon = thickness * (X * cos(angle) + Y * sin(angle))
            row = trim.points((p - ribbon, p + ribbon))
            if prev:
                trim.bridge(prev, row, color, False, False)
            prev = row


def make_pinata(name, seed=0):
    """Seven-point paper piñata. Pivot is the knot above the top foil cone.

    Local front is -Y, with the centre at Z = -0.695 m. All geometry hangs
    below the pivot so the empty can be animated directly as a pendulum.
    """
    root = _root(name)
    core = _Batch(root, 'Star and cord')
    tissue = _Batch(root, 'Folded paper')
    streamers = _Batch(root, 'Twisted ribbons')
    rng = Random(seed)
    c = Vector((0, 0, -0.695))
    core.fruit(c, (0.239, 0.242, 0.239), 'cherry', 28, 18)
    _flower(tissue, c, -Y, seed, rng)
    _flower(tissue, c, Y, seed, rng)
    for i in range(7):
        t = tau * i / 7
        out = sin(t) * X + cos(t) * Z
        left = Y.cross(out)
        # Diminishing cone bands, two sliced collars then a long foil point.
        band = _THEMES[(seed + i) % len(_THEMES)]
        foil = _FOILS[(seed + i) % len(_FOILS)]
        profile = [
            (0.195, 0.099),
            (0.267, 0.081),
            (0.305, 0.069),
            (0.344, 0.058),
            (0.359, 0.055),
            (0.408, 0.037),
            (0.420, 0.036),
            (0.480, 0.016),
            (0.509, 0.010),
        ]
        core.tube(
            [c + u * out for u, r in profile],
            [r for u, r in profile],
            [band[1], band[2], band[2], 'sunfoil', band[5], foil, band[4], foil],
            18,
            ref=left,
        )
        for j, ((x, r), (y, s)) in enumerate(pairwise(profile[:4])):
            _ruffle(
                tissue, c, left, out, (x, r + 0.002), (y, s + 0.004), 0.015, 0.016, 19 - j * 2, band[j + 1], rng
            )
        tip = c + 0.509 * out
        core.tube([tip - 0.014 * out, tip + 0.007 * out], [0.018, 0.011], foil, 12)
        _streamers(streamers, tip, out, i, seed, rng)
    core.tube([(0, 0, -0.189), (0, 0, 0)], 0.006, 'rope', 8)
    for z in (-0.174, -0.020):
        core.ring(Vector((0, 0, z)), 0.008, 0.004, 'sunfoil', Z, 10)
    core.flush()
    tissue.flush()
    streamers.flush(thick=0.0012)
    return root
