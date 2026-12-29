"""Rebuild the KFC shopping-centre amendments against the v1.7.1 register."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import unquote

from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.cnroad.audit import point
from sources.field.dec_recheck.audit import Nearby, PAY, STORE, geometry_gap, meters, prior, rows
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import distance, expect

DIR = 'sources/field/dec_gallery_k/'
REGIONAL = 'sources/regional/cn-kfc.csv'
FILES = [DIR + s for s in ('review.csv', 'citations.csv', 'places.geojson', 'checks.csv')] + [REGIONAL]
POI = {'WHN273': '4f9a20f9e4b08fafac299365', 'HZ1092': '586f68fd0aac7528e91c3fd9'}
HELD = {'HZH177', 'HZ1206', 'HZ1078', 'HZH374', 'TJN081', 'SZN013', 'NJG184'}
PEERS = {'FZH031': ['FZH141'], 'TJN198': ['TJ2181'], 'WHN273': ['WH1013', 'WHN114'],
         'HZ1360': ['HZ2413', 'HZ2426'], 'SZN067': ['SZ1107']}


def register():
    items = prior()
    for item in rows(HERE.parent / 'dec_recheck/extra.csv'):
        expect(item['id'] not in items, 'Repeated baseline stop')
        items[item['id']] = item
    expect(len(items) == 66640, 'Wrong comparison edition')
    return items


def citations(cases, regional, merchant, branches):
    lines = merchant.read_text().splitlines() if merchant else []
    urls = defaultdict(list)
    for doc in rows(HERE / 'citations.csv'):
        item = cases[doc['case']]
        k, code = item['code'], doc['code']
        expect(regional[k]['city'] == regional[code]['city'], 'Directory city ' + code)
        expect(regional[code]['decision'] == 'restaurant_name', 'Service type ' + code)
        url = doc['url']
        expect(url.startswith('https://drivethruindex.com/restaurants/cn/') and
               unquote(url).endswith('/' + item['city'].removesuffix('市') + '/kfc-' + code),
               'Wrong branch ' + code)
        urls[k].append(url)
        expect(re.fullmatch('[0-9a-f]{64}', doc['address_sha256']), 'Address hash ' + code)
        if branches:
            page = (branches / (code + '.html')).read_text()
            match = re.search(r'"streetAddress"\s*:\s*("(?:\\.|[^"\\])*")', page)
            expect(match and f'rel="canonical" href="{url}"' in page and
                   sha256(json.loads(match[1]).encode()).hexdigest() == doc['address_sha256'],
                   'Changed branch ' + code)
        if code != k:
            expect(not doc['merchant_row'] and not doc['merchant_sha256'], 'Peer row ' + code)
            continue
        expect(re.fullmatch('[0-9a-f]{64}', doc['merchant_sha256']), 'Merchant hash ' + k)
        line, index = map(int, doc['merchant_row'].split(':'))
        expect(line > 0 and index > 0, 'Merchant row ' + k)
        if merchant:
            city, raw = re.fullmatch(r'mendianMap\["([^"]+)"\] = (.*);', lines[line-1].strip()).groups()
            record = json.loads(raw.replace(r'\B', 'B'))[index-1]
            expect(city == item['city'] and sha256(record.encode()).hexdigest() == doc['merchant_sha256'],
                   'Changed merchant ' + k)
    for item in cases.values():
        k = item['code']
        expect([u.split('/kfc-')[-1] for u in urls[k]] == [k] + PEERS.get(k, []), 'Sources ' + k)
    return urls


def places(cases, archive):
    stored = json.loads((HERE / 'places.geojson').read_text())
    by_id = {p['id']: p for p in stored['features']}
    used = {i for r in cases.values() for i in [r['host'], *r['streets'].split('|')]}
    expect(used == set(by_id) and len(used) == len(stored['features']) == 59
           and 'ODbL' in stored['attribution'], 'Map inventory')
    if archive:
        for name in ('CNk', 'CNk2'):
            raw = json.loads((archive / (name + '.json')).read_text())
            ways = {'way/' + str(e['id']): e for e in raw['elements'] if e['type'] == 'way'}
            for key, feature in by_id.items():
                meta = feature['properties'].copy()
                if meta.pop('file') != name:
                    continue
                way = ways[key]
                expect(meta.pop('as_of') == raw['osm3s']['timestamp_osm_base']
                       and meta.pop('version') == way['version']
                       and meta.items() <= way['tags'].items(), 'Map tags ' + key)
                xy = [[p['lon'], p['lat']] for p in way['geometry']]
                expect(feature['geometry']['coordinates'] == ([xy] if xy[0] == xy[-1] else xy),
                       'Map shape ' + key)
    shapes = {k: shape(p['geometry']) for k, p in by_id.items()}
    expect(all(g.is_valid and not g.is_empty for g in shapes.values()), 'Invalid map feature')
    return shapes, {k: p['properties'] for k, p in by_id.items()}


def review(item, urls, regional, old, shapes, props, nearby):
    k = item['code']
    decision = item['decision']
    host, roads = item['host'], item['streets'].split('|')
    g = shapes[host]
    expect(g.geom_type == 'Polygon' and g.contains(g.centroid), 'Polygon ' + k)
    expect(all(shapes[s].geom_type == 'LineString' and 'highway' in props[s] for s in roads), k)
    gaps = [geometry_gap(g, shapes[s]) for s in roads]
    expect(max(gaps) < 90, 'Road too far ' + k)
    center = dict(lat=f'{g.centroid.y:.7f}', lon=f'{g.centroid.x:.7f}')
    radius = math.ceil(max(meters(point(center), Point(*xy)) for xy in g.exterior.coords))
    reg = regional[k]
    expect(old['country'] == 'CN' and old['brand'] == 'kfc' and distance(center, old) < .8, k)
    expect(distance(center, reg) < 1.1 and item['reason'], 'Regional anchor ' + k)
    expect(decision in {'add', 'check', 'hold', 'poi'} and (decision == 'hold') == (k in HELD)
           and (decision == 'poi') == (k in POI) and bool(item['address']) == (k not in HELD), k)
    if k in POI:
        expect(old['sources'] == 'fsq' and g.covers(point(old)) and radius > 190, 'Historical POI ' + k)
        coords = dict(lat=old['lat'], lon=old['lon'])
        precision, source, ref, extent = 'poi', 'fsq', POI[k], ''
    else:
        coords = center
        precision = 'building' if 'building' in props[host] else 'block'
        source, ref, extent = 'osm', host, str(radius)
    nearest, gap = nearby.nearest('kfc', coords)
    report = dict(case=item['case'], code=k, site=props[host]['name'], radius_m=radius,
                  streets='|'.join(props[s]['name'] for s in roads),
                  road_gaps_m='|'.join(f'{v:.2f}' for v in gaps),
                  history_to_center_m=f'{distance(old, center)*1000:.2f}',
                  inside=int(g.covers(point(old))), nearest=nearest, nearest_m=f'{gap:.2f}', id='')
    if k in HELD:
        return report, None
    expect(gap > 600 and distance(center, reg) < .95 and g.contains(point(coords)), 'Position ' + k)
    expect(k in POI or radius <= 190, 'Large site ' + k)
    links = [STORE + host] + [STORE + s for s in roads] + [PAY] + urls[1:]
    label = reg['name'].split('（')[0].removesuffix('餐厅')
    city = '天津市' if item['city'] == '天津' else item['city']
    result = dict(brand='kfc', country='CN', city=city, address=item['address'],
                  name='肯德基 · ' + label, source=source, source_id=ref, url=urls[0], **coords,
                  precision=precision, reason=item['reason'], basis=f'区域编号 {k}、商户与分店地址、历史点及地图轮廓',
                  action='add', flags='fieldcheck|' + precision + ('|check' if decision != 'add' else ''),
                  radius_m=extent, review_id='galleryk-' + item['case'], review_file='|'.join(FILES),
                  second_url='|'.join(links))
    result['id'] = report['id'] = addition_id(result)
    validate(result)
    return report, result


def audit(write=False, merchant=None, branches=None, archive=None):
    records = list(rows(HERE / 'review.csv'))
    cases = {r['case']: r for r in records}
    expect(len(records) == 26 and list(cases) == list(map(str, range(1, 27))), 'Review cases')
    for field in ('code', 'history', 'host'):
        expect(len({r[field] for r in records}) == len(records), 'Repeated ' + field)
    regional = {r['id']: r for r in rows(ROOT / REGIONAL)}
    history = {r['id']: r for r in rows(ROOT / 'data/review.csv.gz') if r['country'] == 'CN'}
    poi_groups = {r['id']: r['source_id'] for r in rows(ROOT / 'data/lineage.csv.gz')
                  if r['source'] == 'fsq' and r['source_id'] in POI.values()}
    expect(poi_groups == {r['history']: POI[r['code']] for r in records if r['code'] in POI}, 'POI lineage')
    urls = citations(cases, regional, merchant, branches)
    shapes, props = places(cases, archive)
    previous = register()
    nearby = Nearby(previous)
    checks, extra = [], []
    for r in records:
        check, result = review(r, urls[r['code']], regional, history[r['history']], shapes, props, nearby)
        checks.append(check)
        if result:
            expect(result['id'] not in previous, 'Existing stop ' + result['id'])
            extra.append(result)
    expect(len(extra) == 19 and min(distance(p, q) for p, q in combinations(extra, 2)) > 1.5,
           'New locations overlap')
    deliver(HERE / 'checks.csv', csv_bytes(list(checks[0]), checks), write)
    deliver(HERE / 'extra.csv', csv_bytes(EXTRA, sorted(extra, key=lambda r: r['id'])), write)
    print('KFC CN: 26 reviews, 19 additions, 7 held.', dict(Counter(p['precision'] for p in extra)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--merchant', type=Path, help='Original address.js')
    parser.add_argument('--branches', type=Path, help='Directory with <code>.html pages')
    parser.add_argument('--archive', type=Path, help='Directory with CNk.json and CNk2.json')
    audit(**vars(parser.parse_args()))
