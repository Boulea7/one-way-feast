"""Rebuild scaled display outlines. No snapped positions or estimated shop doors."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from shapely.geometry import Point, Polygon, shape
from shapely.ops import orient

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from tools.extra import deliver
from tools.verify import expect

EXTERNAL = '2ba2354e7f39d462903e54315d1f7299025ba49b0226214029b18cd5f7c05d5e'
OVERSEAS = {'TH': 'way/781138575', 'PL': 'way/526922862'}
METRES = math.pi * 6371008.8 / 180


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as src:
        yield from csv.DictReader(src)


def outlines():
    field = HERE.parent
    expect(sha256((HERE / 'international.geojson').read_bytes()).hexdigest() == EXTERNAL,
           'International mall snapshot')
    ways = {}
    # Use the same snapshots as the survey papers in the order shown. If a
    # building was reviewed twice, favour the newer, 29 December China extract.
    for batch, name in [
        ('shopfront', 'places'), ('counter', 'places'),
        ('models', 'international'), ('host', 'places'), ('shvenues', 'places'),
        ('sites', 'places'), ('recheck', 'places'), ('venues', 'sites'),
        ('centres/ae', 'places'), ('centres/india', 'places'), ('centres/vn', 'places'),
    ]:
        path = field / ('dec_' + batch) / (name + '.geojson')
        for f in json.loads(path.read_bytes())['features']:
            if f['geometry']['type'] == 'Polygon':
                ways.setdefault(f['id'], shape(f['geometry']))
    old = json.loads((field / 'dec_blank/geometry.json').read_bytes())['objects']
    for ref, feature in old.items():
        pts = feature['coordinates']
        if ref.startswith('way/') and len(pts) >= 4 and pts[0] == pts[-1]:
            ways.setdefault(ref, Polygon(pts))
    return ways


def local(poly, pin):
    """Project the ring to centimetres east and north of the published pin."""
    expect(poly.is_valid and not poly.interiors, 'Expected a single simple ring')
    parallel = METRES * math.cos(math.radians(pin.y))
    points = []
    for x, y in list(orient(poly).exterior.coords)[:-1]:
        v = [round(100 * parallel * (x - pin.x)), round(100 * METRES * (y - pin.y))]
        if not points or v != points[-1]:
            points.append(v)
    check = Polygon(points)
    expect(check.is_valid and check.covers(Point(0, 0)) == poly.covers(pin), 'Display precision')
    return points, round(check.distance(Point(0, 0)))


def build():
    field = HERE.parent
    station = {r['id']: r for r in rows(ROOT / 'data/fieldcheck/stops.csv')}
    new = {r['id'] for batch in ('shvenues', 'host', 'centres', 'shopfront', 'counter')
           for r in rows(field / ('dec_' + batch) / 'extra.csv')}
    expect(len(new) == 311 and new <= station.keys(), 'Survey roster')
    group = defaultdict(list)
    for r in station.values():
        group[float(r['lon']), float(r['lat'])].append(r)
    pairs = {tuple(sorted(s['id'] for s in g)) for g in group.values() if len(g) > 1}
    catalogue = set()
    for archive in ('pair-records', 'pair-supplement'):
        for item in json.loads((ROOT / 'web/src' / (archive + '.json')).read_bytes()):
            ids = tuple(sorted(s['id'] for s in item['stops']))
            for s in item['stops']:
                r = station[s['id']]
                expect(r['brand'] == s['brand'] and
                       (float(r['lon']), float(r['lat'])) == (item['lon'], item['lat']), 'Gallery pin')
            expect(len(ids) == 2 and ids not in catalogue, 'Duplicate gallery pair')
            catalogue.add(ids)
    expect(len(pairs) == 72 and pairs == catalogue, 'Missing co-located group')
    # Both tenants were new this round. Neither occurs in the other's 1.9.1 baseline.
    jh = ('add-0b3763bbbea00', 'add-9df621ede4c9b')
    k, m = (station[i] for i in jh)
    expect(jh in pairs and k['ref'] == m['ref'] == 'way/1243362846'
           and '1F-41' in k['address'] and '21&22' in m['address'], 'Jinhui tenant evidence')
    ways = outlines()
    result, skipped, outside = [], set(), {}
    for coords, g in group.items():
        ids = sorted(r['id'] for r in g)
        if len(ids) == 1 and ids[0] not in new:
            continue
        refs = {OVERSEAS.get(r['country'], r['ref']) for r in g}
        expect(len(refs) == 1, 'Multiple host polygons')
        ref = refs.pop()
        if ref not in ways:
            skipped.update(ids)
            continue
        ring, gap = local(ways[ref], Point(coords))
        if gap:
            outside[ref] = gap
        result.append([ref, ids, gap, ring])
    result.sort()
    print('Venue diagrams:', len(result), Counter(len(x[1]) for x in result),
          'without footprints:', sorted(skipped), 'outside (cm):', outside)
    expect(skipped == {'add-44f648551e8bf', 'add-adf60ecec5fac'}, 'Unexpected missing footprint')
    expect(len(result) == len({x[0] for x in result}) == 352, 'Site count')
    expect(set(outside) == {OVERSEAS['TH']} and 380 < outside[OVERSEAS['TH']] < 500,
           'Unexpected pin outside outline')
    return (json.dumps(result, separators=(',', ':')) + '\n').encode()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    deliver(HERE / 'outlines.json', build(), cli.parse_args().write)
