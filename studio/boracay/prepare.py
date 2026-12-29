"""Lift the same metre-scale outlines used by the interactive Boracay map.

Run with the project Python. Distances and marker positions come from the field
edition. Heights, palms, boats, roof details and building colours are illustrative.
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import random

import shapely as sh

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT/'sources/field/dec_stores/map/boracay.json'
FRAME = (-2.95, -3.21, 2.95, 1.93)


def xy(x, y):
    # South to the right, east to the rear. One Blender unit represents 100 m.
    return round((y-296)/100, 6), round((x-512)/100, 6)


def elements(data, key):
    for s in data[key].split("M")[1:]:
        coords = [xy(*map(int, pair.split(','))) for pair in s.rstrip('Z').split()]
        if len(coords) < 2 or (s.endswith('Z') and len(coords) < 3):
            continue  # Rounding can collapse slivers at the edge of the vector viewport.
        p = sh.Polygon(coords) if s.endswith('Z') else sh.LineString(coords)
        if not p.is_valid:
            p = sh.make_valid(p)
        yield p


def vertices(coords):
    return [[round(x, 6), round(y, 6)] for x, y in coords]


def polygons(v, minimum=.00002):
    if v.is_empty or v.area < minimum:
        return
    if v.geom_type == 'Polygon':
        if v.interiors:
            for t in sh.constrained_delaunay_triangles(v).geoms:
                yield from polygons(t, 1e-9)
        else:
            yield vertices(sh.orient_polygons(v).exterior.coords[:-1])
    elif hasattr(v, 'geoms'):
        for c in v.geoms:
            yield from polygons(c, minimum)


def lines(v):
    if v.is_empty or v.length < .004:
        return
    if v.geom_type in ('LineString', 'LinearRing'):
        yield vertices(v.coords)
    elif hasattr(v, 'geoms'):
        for c in v.geoms:
            yield from lines(c)


def plan():
    rng = random.Random(35334316)
    m = json.loads(MAP.read_text())
    assert 'OpenStreetMap' in m['attribution']
    ids = [q['id'] for q in m['points']]
    with (ROOT/'data/fieldcheck/both.csv').open(encoding='utf-8-sig') as f:
        visits = [q for q in csv.DictReader(f) if q['id'] in ids]
    assert [q['id'] for q in visits] == ids
    assert int(visits[-1]['seq']) - int(visits[0]['seq']) == 2
    assert [round(float(q['leg_km'])*1000) for q in visits[1:]] == [347, 100]
    pins = [xy(q['x'], q['y']) for q in m['points']]
    frame = sh.box(*FRAME).buffer(-.159).buffer(.159, quad_segs=24)
    inner = frame.buffer(-.032)
    layers = {k: list(elements(m['layers'], k)) for k in m['layers']}
    land = layers['land'][0].intersection(inner)
    beach = layers['sand'][0].intersection(inner)
    raw_coast = layers['land'][0].exterior
    coast = raw_coast.intersection(inner)
    assert all(land.contains(sh.Point(p)) for p in pins)
    protected = sh.union_all([sh.Point(p).buffer(.133) for p in pins])
    water = sh.union_all(layers['water']).intersection(land)
    roads = [line.intersection(land) for line in layers['main']+layers['road']]
    occupied = sh.union_all([protected.buffer(.10), water, *[r.buffer(.041) for r in roads]])
    buildings = [b.intersection(land).difference(protected) for b in layers['buildings']]
    space = sh.union_all([occupied, *buildings])
    tiny = []
    for b in buildings:
        if b.area < .001:
            continue
        dist = protected.distance(b)
        levels = rng.choices([1, 2, 3, 4, 5], weights=[25, 35, 22, 12, 6])[0]
        if dist < .09 or b.area < .012:
            levels = 1
        elif b.area < .026:
            levels = min(2, levels)
        for ring in polygons(b, .0009):
            tiny.append([ring, levels])
    # Tree lines are illustrative. Leave paths, building footprints and pads open.
    palms = []
    edge = beach.intersection(land).difference(space.buffer(.015))
    for i in range(6400):
        p = sh.Point(rng.uniform(-2.88, 2.88), rng.uniform(-2.99, 1.84))
        on_beach = edge.contains(p)
        if not on_beach and (not land.contains(p) or space.distance(p) < .04):
            continue
        if coast.distance(p) < .096 or (not on_beach and rng.random() > .25):
            continue
        if min((p.distance(other) for other in palms), default=10) < (.139 if on_beach else .178):
            continue
        palms.append(p)
    sea = inner.difference(land)
    obj = dict(credit=m['attribution'], stamp=m['timestamp'], map_sha256=sha256(MAP.read_bytes()).hexdigest(),
               pins=pins, visits=visits, frame=FRAME, buildings=tiny, trees=vertices([(p.x, p.y) for p in palms]),
               plate=list(polygons(frame)), land=list(polygons(land)), sand=list(polygons(beach)),
               coast=list(lines(coast)), parks=list(polygons(sh.union_all(layers['green']).intersection(land))),
               pools=list(polygons(water)), water=list(polygons(inner)),
               shoals=[list(polygons(sea.intersection(land.buffer(r)))) for r in (2.0, 1.06, .55, .24, .09)],
               ripples=[r for f in layers['waves'] for r in lines(f.intersection(sea))])
    for k in ['main', 'road', 'path']:
        obj[k] = [v for elem in layers[k] for v in lines(elem.intersection(land))]
    return obj


if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('target', type=Path)
    item = plan()
    arg.parse_args().target.write_text(json.dumps(item, ensure_ascii=False, separators=(',', ':')))
    print({k: len(v) for k, v in item.items() if isinstance(v, list)})
