"""One Way Feast paper aeroplane. Import make_plane in a Blender script.

One sheet, four pairs of circular-arc bends. Coordinates in the flat pattern
are run (distance aft from the nose), span (distance from the centre crease).
The same mesh is used by the static model and the folding shot.
"""
from math import cos, pi, radians, sin, sqrt

import numpy as np

WIDTH = sqrt(2.) - 1.
NOTCH = 1. - .5 * WIDTH
KEEL = .132
HEEL = .062
STOCK = .00082
TAPER = .123
TIP = .006
# Bend half widths along the paper, for the two 180° folds. Even the doubled
# stock fits between the compression surfaces of the second bend.
FIRST = pi * .00072 / 2
SECOND = pi * .00228 / 2
SPINE = radians(76)
DIHEDRAL = radians(66)
ROOT = SPINE * .00595
WING = DIHEDRAL * .00155 / 2
STEPS = (1., 1., 1., 1.)
BAND = (.609, .613, .620, .647, .676, .692, .721, .737, .766)
BEAD = (.006, .0095, .0135)
COLORS = (
    ('Cotton', 'fff7e4', .62, 0.),
    ('Vermilion', 'dc0016', .45, 0.),
    ('Butterscotch', 'ffba05', .43, .04),
    ('Post red', 'e30027', .44, .015),
    ('Porcelain white', 'fff8e8', .57, 0.),
    ('Cut edge', 'fff6dc', .67, 0.),
    ('Gilt rule', 'f1ae28', .34, .42),
    ('Champagne', 'ffda7b', .38, .29),
    ('Oxide', 'ad001b', .46, .035),
)


def _cut(cells, measure, levels, tapered=False):
    """Subdivide convex polygons at prescribed distances in paper space."""
    out = []
    for cell in cells:
        pending = cell
        for value in levels:
            level = 0.
            poly = [(p, measure(*p)-value*(min(1., max(p)/TAPER) if tapered else 1.))
                    for p in pending]
            if not poly:
                break
            lo, hi = [], []
            a, u = poly[-1]
            for b, v in poly:
                if (u < level-1e-11 and v > level+1e-11 or
                        v < level-1e-11 and u > level+1e-11):
                    k = (level-u)/(v-u)
                    p = (a[0]+k*(b[0]-a[0]), a[1]+k*(b[1]-a[1]))
                    lo.append((p, level))
                    hi.append((p, level))
                if v <= level+1e-11:
                    lo.append((b, v))
                if v >= level-1e-11:
                    hi.append((b, v))
                a, u = b, v
            if len(lo) >= 3:
                out.append([p for p, value in lo])
            pending = [p for p, v in hi]
        if len(pending) >= 3:
            out.append(pending)
    return out


def _folded(d, v):
    a, b = max(d, v), min(d, v)
    if b <= WIDTH*a:
        return a, b
    return (a+b)*sqrt(.5), (a-b)*sqrt(.5)


def _stock(net):
    d, v = net
    a, b = max(d, v), min(d, v)
    run, span = _folded(d, v)
    lap = b > WIDTH*a
    under = 2 if lap and span > KEEL*run else 1
    if lap and 0 < WIDTH*run-span < BEAD[-1]:
        under = 6 if WIDTH*run-span < BEAD[0] else (
            7 if WIDTH*run-span < BEAD[1] else 2)
    stripe = run-.5*span
    if stripe > BAND[0]:
        paint = (6, 0, 3, 4, 3, 4, 3, 4, 3)
        slot = paint[sum(stripe > t for t in BAND)-1]
        return slot, slot if slot else 4
    return 0, under


def _flat_pattern(divisions):
    def crease(radius, steps):
        return [-radius*1.18] + [radius*i/steps for i in range(-steps, steps+1)] + [radius*1.18]

    # All cuts are made on the *unfolded* pattern. The preimage of each new
    # crease is piecewise linear across the previous creases.
    cells = [[(TIP, 0.), (0., TIP), (0., WIDTH), (1., WIDTH), (NOTCH, 0.)]]
    cells = _cut(cells, lambda d, v: v-d, [0.])
    cells = _cut(cells, max, [TAPER])
    cells = _cut(cells, lambda d, v: (v-d)*sqrt(.5), crease(FIRST, divisions), True)
    cells = _cut(cells, lambda d, v: (min(d,v)-WIDTH*max(d,v))*cos(pi/8),
                 crease(SECOND, divisions), True)
    cells = _cut(cells, lambda d, v: _folded(d,v)[1],
                 [ROOT*i/divisions for i in range(1, divisions+1)]+[ROOT*1.15], True)
    cells = _cut(cells, lambda d, v: (_folded(d,v)[1]-KEEL*_folded(d,v)[0])/sqrt(1+KEEL**2),
                 crease(WING, divisions), True)
    cells = _cut(cells, lambda d, v: WIDTH*_folded(d,v)[0]-_folded(d,v)[1], BEAD)
    return _cut(cells, lambda d, v: _folded(d,v)[0]-.5*_folded(d,v)[1], BAND)


def _bend(d, v, z, slope, width, turn, one_sided=False):
    """Roll the neutral axis into a true circular bend of fixed arc length.

    Here v is positive on either side of the symmetry plane. Beyond the radius
    the transform is a rigid hinge. Already folded layers retain their offsets.
    """
    if abs(turn) < 1e-7:
        return d, v, z
    c = 1/sqrt(1 + slope*slope)
    u = (v-slope*d)*c
    foot = 0 if one_sided else -width
    length = width-foot
    radius = length/turn
    arc = np.clip(u-foot, 0., length)
    alpha = arc*(turn/length)
    sn, cs = np.sin(alpha), np.cos(alpha)
    over = np.maximum(u-width, 0.)
    shift = ((radius-z)*sn + over*cs - arc - over)*c
    return d-slope*shift, v+shift, z*cs + radius*(1.-cs) + over*sn


class Paper:
    """Closed, UV-mapped sheet. Only vertex positions change during a fold."""
    def __init__(self, divisions=3):
        cells = _flat_pattern(divisions)
        raw, index, edges = [], {}, set()
        self.faces, self.slots = [], []

        def number(d, v):
            key = (round(d, 10), round(v, 10))
            if key not in index:
                index[key] = len(raw)
                raw.extend(((d, v, STOCK/2), (d, v, -STOCK/2)))
            return index[key]

        for cell in cells:
            paint = _stock(tuple(sum(row)/len(row) for row in zip(*cell)))
            for sign in (1, -1):
                face = [number(d, v*sign) for d, v in cell][::sign]
                assert len(set(face)) == len(face)
                self.faces.extend((face, [j+1 for j in reversed(face)]))
                self.slots.extend(paint)
                for j, k in zip(face, face[1:]+face[:1]):
                    if (k,j) in edges:
                        edges.remove((k,j))
                    else:
                        edges.add((j,k))
        self.sides = len(edges)
        for j, k in sorted(edges):
            self.faces.append((j, j+1, k+1, k))
            self.slots.append(5)
        self.raw = np.asarray(raw, dtype=float)
        self.uv = np.column_stack((1-self.raw[:,0], .5+self.raw[:,1]/(2*WIDTH)))
        self.groups = [np.nonzero(self.raw[:,1] >= 0)[0], np.nonzero(self.raw[:,1] < 0)[0]]
        self.scale = 1.
        self.offset = np.zeros(3)
        folded = self.vertices()
        self.scale = 1/np.ptp(folded[:,0])
        self.offset = np.array([-.5*(folded[:,0].min()+folded[:,0].max())*self.scale,
                                0., -HEEL-folded[:,2].min()*self.scale])

    def vertices(self, left=STEPS, right=STEPS):
        pos = np.empty_like(self.raw)
        for side, idx, (corner, edge, centre, wing) in zip((1,-1), self.groups, (left,right)):
            d, y, z = self.raw[idx].T
            gauge = np.minimum(1., np.maximum(d, abs(y))/TAPER)
            u, v, h = _bend(d, y*side, z*gauge, 1., FIRST*gauge, pi*corner)
            u, v, h = _bend(u, v, h, WIDTH, SECOND*gauge, pi*edge)
            u, v, h = _bend(u, v, h, KEEL, WING*gauge, -DIHEDRAL*wing)
            u, v, h = _bend(u, v, h, 0., ROOT*gauge, SPINE*centre, one_sided=True)
            pos[idx] = np.column_stack((-u, side*v, h))
        return pos*self.scale + self.offset


def pigment(code):
    return tuple(x/3294.6 if x <= 10 else ((x/255+.055)/1.055)**2.4
                 for x in bytes.fromhex(code))+(1.,)


def _finishes():
    import bpy
    for label, tint, rough, metallic in COLORS:
        name = 'OWF · Dart · '+label
        mat = bpy.data.materials.get(name)
        if mat is None:
            mat = bpy.data.materials.new(name)
            if bpy.app.version < (5, 0, 0):
                mat.use_nodes = True
            mat.diffuse_color = pigment(tint)
            pin = mat.node_tree.nodes['Principled BSDF'].inputs
            pin['Base Color'].default_value = pigment(tint)
            pin['Roughness'].default_value = rough
            pin['Metallic'].default_value = metallic
            pin['Specular IOR Level'].default_value = .29
        yield mat


def assemble(paper, collection, parent, name):
    import bpy
    if collection is None:
        collection = bpy.context.scene.collection
    root = bpy.data.objects.new(name, None)
    collection.objects.link(root)
    root.parent = parent
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = .16
    geom = bpy.data.meshes.new(name+' · folded stock')
    geom.from_pydata(paper.vertices().tolist(), [], paper.faces)
    for mat in _finishes():
        geom.materials.append(mat)
    geo = geom.polygons
    geo.foreach_set('material_index', np.asarray(paper.slots, dtype=np.int32))
    smooth = np.ones(len(geo), dtype=np.bool_)
    smooth[-paper.sides:] = False
    geo.foreach_set('use_smooth', smooth)
    uvs = geom.uv_layers.new(name='Unfolded')
    corners = np.empty(len(geom.loops), dtype=np.int32)
    geom.loops.foreach_get('vertex_index', corners)
    uvs.data.foreach_set('uv', paper.uv[corners].astype('f').ravel())
    geom.update()
    shell = bpy.data.objects.new(name+' · one sheet', geom)
    collection.objects.link(shell)
    shell.parent = root
    return root, shell


def make_plane(collection=None, parent=None, name='Paper dart'):
    """Static, unit length. Nose +X, up +Z. Place at z=.062 on a level table."""
    return assemble(Paper(), collection, parent, name)[0]
