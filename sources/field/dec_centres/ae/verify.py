"""Recheck AE mall evidence against the v1.9.0 repository. Standard library only."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from math import asin, ceil, cos, fsum, radians, sin, sqrt
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
HASHES = {
    "review.csv": "cc7563c36248ebed508e0c79430acf8b5c1e05b3982b96ebd8e1935c9b9437aa",
    "places.geojson": "5d50076f7f0409863da409d4674a4a59b943f16056f88ec663eefaca6cb9d607",
}
STOPS = "7306dd37b444f27f8476c899e7f69d97ef2da1e26ee7cdf4aa304c769cdee832"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def csv_rows(file):
    with (gzip.open if file.suffix == '.gz' else open)(file, 'rt', encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def xy(r):
    return float(r['lon']), float(r['lat'])


def meters(a, b):
    x, y = a
    u, v = b
    h = sin(radians(y-v)/2)**2 + cos(radians(y))*cos(radians(v))*sin(radians(x-u)/2)**2
    return 12742017.6 * asin(sqrt(min(1, h)))


def edges(ring):
    return zip(ring, ring[1:])


def in_ring(point, ring):
    x, y = point
    return sum((b > y) != (d > y) and x < (c-a)*(y-b)/(d-b)+a
               for (a, b), (c, d) in edges(ring)) % 2 == 1


def centroid(ring):
    # Translate first to avoid cancellation in small geographic footprints.
    x0, y0 = ring[0]
    moved = [(x-x0, y-y0) for x, y in ring]
    data = [(x*v-u*y, x+u, y+v) for (x, y), (u, v) in edges(moved)]
    scale = 3*fsum(w for w, _, _ in data)
    require(scale != 0, 'zero area')
    return (x0+fsum(w*x for w, x, _ in data)/scale, y0+fsum(w*y for w, _, y in data)/scale)


def edge_gap(p, ring):
    # Project on each segment in lon/lat, then evaluate distance on the sphere.
    if in_ring(p, ring):
        return 0.
    distances = []
    for (x, y), (u, v) in edges(ring):
        dx, dy = u-x, v-y
        denom = dx*dx+dy*dy
        if denom:
            t = max(0., min(1., ((p[0]-x)*dx+(p[1]-y)*dy)/denom))
            distances.append((x+t*dx, y+t*dy))
    return meters(p, min(distances, key=lambda q: (p[0]-q[0])**2+(p[1]-q[1])**2))


def al_ain(root):
    row, = [r for r in csv_rows(root/'sources/field/dec_border/areas.csv')
            if r['relation'] == '13249272' and r['country'] == 'AE']
    # The pinned MULTIPOLYGON contains two disjoint exterior rings, no holes.
    wkt = row['wkt']
    require(wkt.startswith('MULTIPOLYGON') and wkt.count('(') == 5, 'Al Ain WKT')
    rings = [[tuple(map(float, pt.split())) for pt in chunk.split(',')]
             for chunk in re.findall(r'\(\(([^()]+)\)\)', wkt)]
    require(len(rings) == 2 and all(r[0] == r[-1] for r in rings), 'Al Ain rings')
    return rings


def verify(root, baseline=None):
    for name, digest in HASHES.items():
        require(hashlib.sha256((HERE/name).read_bytes()).hexdigest() == digest, name)
    path = root/'data/fieldcheck/stops.csv'
    if baseline is None:
        require(hashlib.sha256(path.read_bytes()).hexdigest() == STOPS, 'Expected v1.9.0 stops.csv')
        baseline = csv_rows(path)
    # The reconstructed roster deliberately omits station numbers and branch codes.
    original = {r['id']: r['ref'] for r in csv_rows(root/'data/revised/stops.csv')
                if r['country'] == 'AE' and r['brand'] == 'mcd'}
    rows = list(csv_rows(HERE/'review.csv'))
    features = json.loads((HERE/'places.geojson').read_text(encoding='utf-8'))['features']
    sites = {f['id']: f for f in features}
    require(len(features) == len(sites) == 9, 'site count')
    require(Counter((r['brand'], r['decision']) for r in rows) == {
        ('kfc', 'add'): 5, ('kfc', 'check'): 2, ('kfc', 'hold'): 1, ('kfc', 'keep'): 1,
        ('mcd', 'keep'): 2, ('mcd', 'suspect'): 1}, 'decisions')
    stops = {}
    kfc = {}
    for r in baseline:
        if r['country'] == 'AE':
            stops[r['id']] = r
        if r['brand'] == 'kfc':
            kfc[r['id']] = xy(r)
    require(len(kfc) == 24898 and len(stops) == 493 and len(stops.keys() & kfc.keys()) == 196,
            'snapshot count')
    areas = al_ain(root)
    old = {r['review_id']:r for r in csv_rows(root/'sources/field/ae/review.csv')}
    raw = [r for r in csv_rows(root/'data/inputs/world.csv.gz') if r['country'] == 'AE']
    for r in rows:
        key = r['site']
        feature = sites[key]
        props = feature['properties']
        tags = props['tags']
        require(tags['shop'] == 'mall' and tags.get('name:en',tags['name']) == r['mall'], key)
        require(r['osm'] == 'https://www.openstreetmap.org/'+key+'/history/'+str(props['version']), key)
        require(r['precision'] == ('building' if tags.get('building') else 'block'), key)
        ring, = feature['geometry']['coordinates']
        require(len(ring) >= 4 and ring[0] == ring[-1], key)
        p = tuple(round(n, 7) for n in centroid(ring))
        require(p == xy(r) and in_ring(p, ring), key)
        require(ceil(max(meters(p, v) for v in ring)) == int(r['radius_m']), key)
        if r['brand'] == 'mcd':
            station = stops[r['old_case']]
            require('dalma mall' in (station['address']+station['name']).lower(), 'Dalma name')
            d = edge_gap(xy(station), ring)
            require(round(d, 1) == float(r['edge_m']), 'Dalma distance')
            if r['decision'] == 'keep':
                require(original[station['id']] in ('1840116', '1840117') and d == 0, station['id'])
            else:
                evidence = [t for t in raw if t['brand'] == 'mcd' and t['address'] == 'Dalma Mall'
                            and xy(t) == xy(station)]
                require(not original[station['id']] and d > 12000 and {t['source'] for t in evidence}
                        == {'overture','fsq'}, 'Dalma unresolved record')
            continue
        if r['old_case']:
            require(old[r['old_case']]['decision'] == 'hold', r['old_case'])
        dist, nearest = min((meters(p, coord), sid) for sid, coord in kfc.items())
        require(nearest == r['nearest'] and round(dist, 1) == float(r['center_m']), key)
        gap = edge_gap(kfc[nearest], ring)
        require(round(gap, 1) == float(r['edge_m']), 'gap '+key)
        if r['decision'] in ('add','check'):
            require(dist > 1400 and gap > 1300, key)
        if r['same_site_mcd']:
            station = stops[r['same_site_mcd']]
            require(station['brand'] == 'mcd' and in_ring(xy(station), ring), key)
        if r['city'] == 'Al Ain':
            require(any(all(in_ring(v, a) for v in ring) for a in areas), 'Al Ain vertices')
            candidates = [t for t in raw if t['brand'] == 'kfc' and t['source'] == 'overture'
                          and t['geo_country'] == 'OM' and in_ring(xy(t), ring)]
            require(len(candidates) == 1 and any(in_ring(xy(candidates[0]), a) for a in areas), key)
        print(r['decision'], r['mall'], nearest, r['center_m'], 'm')
    print('Verified 12 assessments, 9 OSM hosts, 196 AE KFC stops and 3 Dalma McDonald’s records.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd(), help='v1.9.0 repository root')
    verify(parser.parse_args().root)
