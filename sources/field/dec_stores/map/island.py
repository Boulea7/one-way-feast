"""Check the published Boracay map offline. Optionally replay an Overpass response."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re

from shapely import LineString, Point, Polygon, box, make_valid
from shapely.ops import polygonize

HERE = Path(__file__).resolve().parent
CENTRE = (11.9612, 121.92548)
REGION = (1024, 592)
FRAME = box(-3, -3, REGION[0] + 3, REGION[1] + 3)
ISLAND = (180, 234)
KEYS = ('mcd-PH353', 'mcd-PH34', 'PH316')
CREDIT = '© OpenStreetMap contributors, ODbL 1.0'
LAYERS = {'land', 'sand', 'green', 'buildings', 'water', 'path', 'road', 'main', 'waves'}


def project(p):
    # One local unit per metre. Spherical equirectangular projection.
    size = math.pi / 180 * 6371008.8
    return (REGION[0]/2 + (float(p['lon'])-CENTRE[1]) * size * math.cos(math.radians(CENTRE[0])),
            REGION[1]/2 - (float(p['lat'])-CENTRE[0]) * size)


def paths(g, scale=1, shift=(0, 0)):
    if g.is_empty:
        return ''
    if g.geom_type in ('LineString', 'LinearRing'):
        pairs = [f'{round(x*scale+shift[0])},{round(y*scale+shift[1])}' for x, y in g.coords]
        keep = [p for i, p in enumerate(pairs) if not i or p != pairs[i-1]]
        if len(keep) < 2:
            return ''
        return 'M' + ' '.join(keep[:-1]) + 'Z' if keep[-1] == keep[0] else 'M' + ' '.join(keep)
    if g.geom_type == 'Polygon':
        return paths(g.exterior, scale, shift) + ''.join(paths(r, scale, shift) for r in g.interiors)
    return ''.join(paths(p, scale, shift) for p in getattr(g, 'geoms', ()))


def read(name):
    with (HERE.parent/name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def render(blob):
    doc = json.loads(blob)
    entries = [(r['tags'], [project(p) for p in r['geometry']]) for r in doc['elements']]
    coast = [LineString(c) for t, c in entries if t.get('natural') == 'coastline']
    island, = [p for p in polygonize(coast) if p.contains(Point(REGION[0]/2, REGION[1]/2))]
    layers = defaultdict(list)

    def paint(name, geometry, tolerance=1.35):
        if not geometry.intersects(FRAME):
            return
        part = geometry.intersection(FRAME).simplify(tolerance)
        d = paths(part)
        if d:
            layers[name].append(d)

    paint('land', island)
    # Draw a few decorative contours parallel to the actual
    # coast. They do not depict depths, tides, currents or surveyed bathymetry.
    for offset in (17, 39, 67, 101, 143, 195, 259, 337, 430, 540):
        paint('waves', island.buffer(offset).exterior, 2.1)
    for t, c in entries:
        if 'highway' in t:
            kind = t['highway']
            role = ('main' if kind in ('secondary', 'tertiary') else
                    'road' if kind in ('service', 'residential', 'pedestrian', 'unclassified') else 'path')
            paint(role, LineString(c), 1.15)
            continue
        if c[0] != c[-1] or len(c) < 4 or t.get('natural') == 'coastline':
            continue
        head = Polygon(c)
        p = head if head.is_valid else make_valid(head)
        if p.area < 16:
            continue
        if 'building' in t:
            paint('buildings', p, .95)
        elif t.get('natural') == 'water' or t.get('leisure') == 'swimming_pool':
            paint('water', p)
        elif t.get('natural') in ('beach', 'sand'):
            paint('sand', p)
        else:
            paint('green', p)
    left, top, right, bottom = island.bounds
    k = min((ISLAND[0]-10)/(right-left), (ISLAND[1]-10)/(bottom-top))
    shift = ((ISLAND[0] - (left+right)*k)/2, (ISLAND[1] - (top+bottom)*k)/2)
    small = paths(island.simplify(19), k, shift)
    inset = [round(shift[0]), round(shift[1]), *(round(v*k) for v in REGION)]
    result = dict(attribution=CREDIT,
                  timestamp=doc['osm3s']['timestamp_osm_base'], sha256=hashlib.sha256(blob).hexdigest(),
                  size=REGION, centre=CENTRE, layers={k: ''.join(v) for k, v in sorted(layers.items())},
                  island=dict(size=ISLAND, outline=small, frame=inset), points=stores(island))
    return (json.dumps(result, ensure_ascii=False, separators=(',', ':'))+'\n').encode()


def stores(land):
    markers = read('markers.csv')
    changes = read('extra.csv')
    directories = {r['market']: r['url'] for r in read('directories.csv')}
    points = []
    positions = []
    for key in KEYS:
        p, = (r for r in markers if r['key'] == key)
        r, = (r for r in changes if r['review_id'] == 'stores-'+key)
        market = p['market']
        url = directories[market] + ('/'+p['slug'] if p['slug'] else '')
        if (market not in ('PH', 'mcd-PH') or p['status'] != 'listed' or r['country'] != 'PH'
                or r['brand'] != ('kfc' if market == 'PH' else 'mcd') or r['action'] != 'add'
                or r['source_id'] != market+'-'+p['ref'] or r['url'] != url
                or any(r[f] != p[f] for f in ('lat', 'lon'))):
            raise ValueError('Recheck directory entry for ' + key)
        x, y = project(r)
        if not (land.contains(Point(x, y)) and 0 < x < REGION[0] and 0 < y < REGION[1]):
            raise ValueError('Store outside local shoreline or map ' + key)
        points.append(dict(id=r['id'], x=round(x, 2), y=round(y, 2), url=url,
                           source=r['second_url'].split('|')[0]))
        positions.append((math.radians(float(r['lat'])), math.radians(float(r['lon']))))
    # Compare the rounded drawing to independent great-circle measurements in metres.
    for i, ((a, b), (c, d)) in enumerate(zip(positions, positions[1:])):
        h = math.sin((a-c)/2)**2 + math.cos(a)*math.cos(c)*math.sin((b-d)/2)**2
        metres = 2 * 6371008.8 * math.asin(math.sqrt(h))
        segment = [(p['x'], p['y']) for p in points[i:i+2]]
        if abs(math.dist(*segment) - metres) > .02:
            raise ValueError('Incorrect scale on leg ' + str(i+1))
    return points


def check_path(name, path, size=REGION, pad=3):
    # The renderer only emits absolute M commands with implicit line segments and optional Z.
    if not path.startswith('M'):
        raise ValueError('Empty or malformed layer ' + name)
    for part in path[1:].split('M'):
        if not re.fullmatch(r'-?\d+,-?\d+( -?\d+,-?\d+)+Z?', part):
            raise ValueError('Malformed path in ' + name)
        coords = [tuple(map(int, p.split(','))) for p in part.removesuffix('Z').split()]
        if any(not (-pad <= x <= size[0]+pad and -pad <= y <= size[1]+pad) for x, y in coords):
            raise ValueError('Out-of-frame path in ' + name)
    if name in ('land', 'outline'):
        if path.count('M') != 1 or not path.endswith('Z') or not Polygon(coords).is_valid:
            raise ValueError('Invalid coastline in ' + name)
        return Polygon(coords)


def verify(data):
    doc = json.loads(data)
    if (doc['size'] != list(REGION) or doc['centre'] != list(CENTRE) or doc['attribution'] != CREDIT
            or set(doc['layers']) != LAYERS or not re.fullmatch('[0-9a-f]{64}', doc['sha256'])):
        raise ValueError('Changed map metadata or layers')
    for name, path in doc['layers'].items():
        region = check_path(name, path)
        if name == 'land' and doc['points'] != stores(region):
            raise ValueError('Published store IDs, positions or sources changed')
    inset = doc['island']
    coast = check_path('outline', inset['outline'], ISLAND, 0)
    x, y, w, h = inset['frame']
    if (inset['size'] != list(ISLAND) or not (0 <= x < x+w <= ISLAND[0] and 0 <= y < y+h <= ISLAND[1])
            or abs(w*REGION[1]/REGION[0]-h) > 1):
        raise ValueError('Invalid overview frame')
    for p in doc['points']:
        if not coast.contains(Point(x+w*p['x']/REGION[0], y+h*p['y']/REGION[1])):
            raise ValueError('Store outside island overview ' + p['id'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input', nargs='?', type=Path, help='Original Overpass JSON')
    cli.add_argument('--write', action='store_true', help='Rebuild the vector map from input')
    args = cli.parse_args()
    if args.write and not args.input:
        cli.error('--write requires an Overpass response')
    target = HERE/'boracay.json'
    data = render(args.input.read_bytes()) if args.input else target.read_bytes()
    verify(data)
    if args.write:
        target.write_bytes(data)
    elif args.input and data != target.read_bytes():
        raise ValueError('Changed map or store data')
    doc = json.loads(data)
    digest = hashlib.sha256(data).hexdigest()
    notes = (HERE/'README.md').read_text(encoding='utf-8')
    if any(value not in notes for value in (doc['timestamp'], doc['sha256'], digest)):
        message = 'Check README.md against '+doc['timestamp']+' '+doc['sha256']+' '+digest
        if not args.write:
            raise ValueError(message)
        print(message)
    print('Verified Boracay coast, three map markers and vector layers', len(data))
