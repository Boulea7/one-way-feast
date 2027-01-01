"""Validate OSM venue outlines and the two French permit sites used in the review."""
from hashlib import sha256
import json
import gzip
from pathlib import Path

import numpy as np
from shapely import get_coordinates
from shapely.geometry import shape, Point

from sources.field.dec_atp.audit import local
from tools.verify import expect

HERE = Path(__file__).resolve().parent
SITES = {'L256': 'way/1266688690', 'L4007': 'way/386566411', 'L4029': 'way/81796454',
         'R002': 'node/6174810650', 'R035': 'way/48095613'}
ACTUAL = {'L256': [1, 1], 'L4007': [1], 'L4029': [1, 1], 'R035': [0]}


def features(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    return {f['id']: f for f in data['features']}


def parcels(folder=None):
    data = features(HERE / 'parcels.geojson')
    expect(len(data) == 6, 'Parcel evidence')
    if folder:
        matched = set()
        for line in (HERE / 'parcels.txt').read_text(encoding='utf-8').splitlines():
            code, date, size, digest = line.split()
            buf = (folder / f'fr{code}-{date}.gz').read_bytes()
            expect(len(buf) == int(size) and sha256(buf).hexdigest() == digest, code)
            for q in json.loads(gzip.decompress(buf))['features']:
                key = date + '/' + q['properties']['id']
                if key not in data:
                    continue
                expect(all(q[k] == data[key][k] for k in ('properties', 'geometry')), key)
                matched.add(key)
        expect(matched == set(data), 'Missing survey records')
    return {uid: shape(q['geometry']) for uid, q in data.items()}


def resolve(data, baseline, folder=None):
    charts = features(HERE / 'map.geojson')
    expect(set(charts) == set(SITES.values()), 'Map references')
    for case, uid in SITES.items():
        record = charts[uid]
        geometry = shape(record['geometry'])
        expect(geometry.is_valid and record['properties']['version'] > 0, uid)
        if case == 'R002':
            props = record['properties']
            expect(props['addr:housenumber'] == '11126' and props['addr:street'] == 'Linha Verde',
                   'Curitiba street number')
            curitiba = geometry
            continue
        row = data[case]
        pair = [row]
        if case in ('L256', 'L4029'):
            pair.append(baseline[row['nearest']])
        inside = [int(geometry.covers(Point(float(r['lon']), float(r['lat'])))) for r in pair]
        expect(inside == ACTUAL[case], case)
        if case == 'R035':
            gap = local(geometry, float(row['lat']), float(row['lon'])).distance(Point(0, 0))
            expect(round(gap, 2) == 5.68, 'León Plaza perimeter')
    # Land registry snapshots. The permit lists 151 and 276, not 421.
    # In December only the smaller child, 421, touches 151. Use its union with 151
    # for estimation, but cover the entire parent footprint with the uncertainty radius.
    fr = parcels(folder)
    narrow = fr['2026-09-01/29117000AB0151']
    parcel = fr['2026-09-01/29117000AB0276']
    first = fr['2026-12-01/29117000AB0420']
    second = fr['2026-12-01/29117000AB0421']
    expect(narrow.equals(fr['2026-12-01/29117000AB0151']) and
           parcel.symmetric_difference(first.union(second)).area / parcel.area < 0.0001 and
           second.touches(narrow) and not first.intersects(narrow), 'Kerosven boundaries')
    possible = narrow.union(second)
    point = possible.centroid
    site = local(possible, point.y, point.x)
    expect(possible.covers(point) and abs(site.area - 3995) < 12, 'Permit extent')
    projected = local(narrow.union(parcel), point.y, point.x)
    radius = int(np.ceil(np.max(np.linalg.norm(get_coordinates(projected), axis=1))))
    expect(radius == 107, 'Parent parcels radius')
    r = data['R009']
    other = local(fr['2026-12-01/742880000A4313'], float(r['lat']), float(r['lon']))
    expect(other.distance(Point(0, 0)) < 50, 'Valleiry location')
    return {
        'R002': dict(lat=f'{curitiba.y:.7f}', lon=f'{curitiba.x:.7f}', source='osm',
                      source_id=SITES['R002'], precision='block', basis='巴西分店登记及街道门牌'),
        'R004': dict(lat=f'{point.y:.7f}', lon=f'{point.x:.7f}', precision='block',
                      radius_m=str(radius), basis='经营登记、建筑许可和法国地籍估位')
    }
