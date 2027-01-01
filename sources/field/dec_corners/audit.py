"""Make a local, metrically projected drawing of each street survey and check its evidence."""
import argparse
import csv
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import orient

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.field.base191 import stops
from tools.verify import expect

SOURCE = HERE.parent / 'dec_locator26'
DRAWING = HERE / 'blocks.json'
DIGEST = '38aae8fe8f09cf2ce2b304af9e3e7b8023c998c0d214117eb62f8b277a4209e5'
# Review id, optional existing co-tenant, radius in metres, objects associated with A and B.
# Negative numbers refer to OSM relations. Missing values have no asserted building.
SCENES = (
    ('L256', 'k-b4d8bed5853a7', 125, 1266688690, 1266688690),
    ('L243', '', 146, -299635, -1523401),
    ('L4029', 'm-b9162ea85bf04', 183, 1090324196, 1086226030),
    ('L225', '', 242, 1556549487, None),
    ('R004', '', 488, None, None),
)
RAD = 6371008.8 * math.pi / 180


def index(name, field):
    with (SOURCE / (name + '.csv')).open(newline='', encoding='utf-8') as f:
        return {q[field]: q for q in csv.DictReader(f)}


def layer(tags):
    if tags.get('building') not in (None, 'no', 'roof'):
        return 'b'
    if tags.get('shop') == 'mall':
        return 'm'
    if 'waterway' in tags or tags.get('natural') == 'water':
        return 'w' if tags.get('waterway') in ('river', 'stream', 'ditch', 'canal', 'drain') else 'p'
    road = tags.get('highway')
    if not road:
        return 'g' if tags.get('landuse') or tags.get('leisure') else ''
    if tags.get('area') == 'yes':
        return 'a'
    if road in ('steps', 'footway', 'cycleway', 'pedestrian', 'path', 'track'):
        return 'f'
    if road in ('primary', 'secondary', 'tertiary', 'trunk'):
        return 'r'
    if road in ('unclassified', 'residential', 'living_street') or road.endswith('_link'):
        return 's'
    return 't' if road == 'service' else ''


def projected(origin):
    lat, lon = origin
    dx = math.cos(math.radians(lat)) * RAD
    return lambda x, y: ((x - lon) * dx, (y - lat) * RAD)


def line(points):
    return [round(val * 100) for pair in points for val in pair]


def rings(geom):
    if geom.geom_type == 'LineString':
        return [line(geom.coords)]
    # Normalize winding after projection. The outlines include courtyard holes.
    poly = orient(geom, sign=1)
    return [line(ring.coords[:-1]) for ring in (poly.exterior, *poly.interiors)]


def neighbourhood(elements, centre, radius):
    xy = projected(centre)
    result = []
    for item in elements:
        if abs(item['bounds']['minlat'] - centre[0]) > 0.06:
            continue
        tags = item.get('tags', {})
        kind = layer(tags)
        if not kind or tags.get('tunnel') == 'yes' or tags.get('covered') == 'yes':
            continue
        ref = item['id']
        if item['type'] == 'relation':
            if tags.get('type') != 'multipolygon':
                continue
            ref = -ref
            pieces = sorted(item['members'], key=lambda x: x['role'] != 'outer')
            expect([part['role'] for part in pieces] == ['outer'] + ['inner'] * (len(pieces)-1),
                   'Unexpected relation structure')
        else:
            pieces = [item]
        paths = [[xy(q['lon'], q['lat']) for q in piece['geometry']] for piece in pieces]
        if kind in 'rfstw':
            geo = LineString(paths[0])
        else:
            expect(all(r[0] == r[-1] for r in paths), 'Open polygon ' + str(ref))
            geo = Polygon(paths[0], paths[1:])
        if geo.distance(Point(0, 0)) > radius:
            continue
        expect(geo.is_valid, 'Invalid drawing ' + str(ref))
        floors = tags.get('building:levels', '')
        count = int(floors) if kind == 'b' and floors.isdecimal() else 0
        result.append([ref, kind, count, rings(geo)])
    return sorted(result)


def parcels(xy):
    # 420, 421 and unchanged 151 are the December parcels. The old 276
    # footprint is never equated to a building or counted as a second lot.
    items = json.loads((SOURCE / 'parcels.geojson').read_bytes())['features']
    by_id = {q['properties']['numero']: q for q in items if q['properties']['commune'] == '29117'}
    result = []
    for no in ('420', '421', '151'):
        geo = by_id[no]['geometry']
        expect(geo['type'] == 'Polygon' and len(geo['coordinates']) == 1, 'Parcel holes')
        result.append([int(no), 'l', 0, rings(Polygon([xy(*p) for p in geo['coordinates'][0]]))])
    return result


def position(s):
    return [float(s['lat']), float(s['lon'])]


def polygon(paths):
    a, *rest = [list(zip(p[::2], p[1::2])) for p in paths]
    return Polygon(a, rest)


def build(raw, saved):
    old = {v['id']: v for v in stops()}
    extra, checks = index('extra', 'review_id'), index('checks', 'case')
    result = []
    for code, previous, radius, site_a, site_b in SCENES:
        b, q = extra[code], checks[code]
        if code == 'R004':
            with gzip.open(SOURCE / 'stable.csv.gz', 'rt', encoding='utf-8', newline='') as fp:
                a, = (r for r in csv.DictReader(fp) if r['source_id'] == q['source_id'])
            expect(b['radius_m'] == '107' and 'check' in b['flags'], 'Parcel interpretation')
        else:
            a = old[previous or b['id']]
            expect(bool(previous) == (q['decision'] == 'add'), 'Move/add mix-up')
            expect(a['id'] == q['nearest'] and a['brand'] == b['brand'], 'Wrong neighbour')
        centre = [(x + y) / 2 for x, y in zip(position(a), position(b))]
        xy = projected(centre)
        pins = [xy(*position(p)[::-1]) for p in (a, b)]
        metres = float(q['raw_to_point_m'] if code == 'R004' else q['raw_gap_m'])
        expect(abs(math.dist(*pins) - metres) < .01, 'Pin distance ' + code)
        if raw:
            features = neighbourhood(raw, centre, radius)
        else:
            features = saved[code]['blocks']
        shapes = {ref: polygon(paths) for ref, kind, _, paths in features if kind in 'bm'}
        expect(len({item[0] for item in features}) == len(features), 'Repeated map feature')
        expect(all(g.is_valid for g in shapes.values()), 'Centimetre precision ' + code)
        locs = [Point(line([p])) for p in pins]
        for point, ref in zip(locs, [site_a, site_b]):
            if ref == -299635:
                # Via Fiume is very close to the facade but just outside the footprint.
                expect(3 < shapes[ref].distance(point) < 6, 'Genova edge (cm)')
            elif ref is not None:
                expect(shapes[ref].covers(point), 'Off-site pin ' + code)
        if code == 'L4029':
            expect(all(shapes[81796454].covers(p) for p in locs), 'Mall boundary')
        if code == 'L225':
            gap = min(g.distance(locs[1]) for g in shapes.values()) / 100
            expect(5.9 < gap < 6.1, 'Do not snap the Tokyo pin')
        result.append(dict(key=code, ids=[previous, b['id']], latlon=[position(a), position(b)],
                           pins=line(pins), metres=metres, roofs=[site_a, site_b], blocks=features,
                           parcels=parcels(xy) if code == 'R004' else []))
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source', type=Path, help='Local Overpass out geom response to streets.ql')
    cli.add_argument('--write', action='store_true')
    args = cli.parse_args()
    if args.write and not args.source:
        cli.error('--write requires --source')
    raw = None
    if args.source:
        osm = json.loads(args.source.read_bytes())
        expect('remark' not in osm and len(osm['elements']) == 2213, 'Unexpected Overpass data')
        raw = osm['elements']
    saved = {} if raw else {s['key']: s for s in json.loads(DRAWING.read_bytes())}
    results = build(raw, saved)
    data = (json.dumps(results, separators=(',', ':')) + '\n').encode()
    print('Corners:', [(s['key'], len(s['blocks'])) for s in results], len(data), sha256(data).hexdigest())
    expect(DIGEST == sha256(data).hexdigest(), 'Drawing digest')
    if args.write:
        DRAWING.write_bytes(data)
    else:
        expect(data == DRAWING.read_bytes(), 'Drawing differs')


if __name__ == '__main__':
    main()
