"""Cross-check the public Mauritius restaurant markers without live requests."""
import argparse
from collections import Counter
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree

from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, evidence, read
from tools.verify import distance, expect

MCD = 'https://www.mcdonalds.mu/our-location/'
KFC = 'https://order.kfc.mu/en/store-locator'
COLUMNS = 'brand key locator name lat lon'.split()
FIELDS = 'brand key city address reason support'.split()
CHECK = COLUMNS + 'nearest gap_m next_id next_m decision id'.split()
WAYS = {1000761079: (11, 'tri'), 1186517385: (1, 'tri'),
        1331378991: (4, 'pt4'), 1149973598: (2, 'pt18'),
        468494273: (6, 'pt20'), 1008796609: (3, 'pt7')}


def branch(brand, name, lat, lon, locator=''):
    prefix = r"^McDonald['’]s\s+" if brand == 'mcd' else r'^KFC\s+'
    name = re.sub(prefix, '', name.strip())
    key = re.sub('[^a-z0-9]+', '-', name.lower()).strip('-')
    return dict(brand=brand, key=key, locator=locator or 'mu-mcd-' + key, name=name,
                lat=f'{float(lat):.7f}', lon=f'{float(lon):.7f}')


def extract(mcd, kfc):
    menu = unescape(mcd.read_text(encoding='utf-8'))
    markers = re.findall(r'aria-label="([^"]+)" aria-role="button" aria-roledescription="[^"]+Map Item"'
                         r'.*?"marker_latitude": "([^"]+)".*?"marker_longitude": "([^"]+)"', menu, re.S)
    rows = [branch('mcd', *p) for p in markers]
    data = kfc.read_text(encoding='utf-8')
    prefix = '"chainStores":{"error":false,"msg":'
    items, _ = json.JSONDecoder().raw_decode(data[data.index(prefix) + len(prefix):])
    for s in items:
        expect(s['status'] == 'Active', 'Recheck store status')
        pos = s['address']['latLng']
        rows.append(branch('kfc', s['title']['en_US'], pos['lat'], pos['lng'], s['id']))
    return sorted(rows, key=lambda p: (p['brand'], p['key']))


def footprints(folder):
    features = []
    for key, (version, name) in WAYS.items():
        doc = ElementTree.parse(folder / (name + '.xml'))
        nodes = {p.get('id'): [float(p.get('lon')), float(p.get('lat'))] for p in doc.iter('node')}
        way = doc.find(f"way[@id='{key}']")
        expect(way is not None and way.get('version') == str(version), f'OSM way {key} version')
        coords = [nodes[child.get('ref')] for child in way.iter('nd')]
        expect(coords[0] == coords[-1], f'Open footprint {key}')
        features.append(dict(type='Feature', properties=dict(id=f'way/{key}', version=version),
                             geometry=dict(type='Polygon', coordinates=[coords])))
    doc = dict(type='FeatureCollection', features=features)
    return (json.dumps(doc, separators=(',', ':')) + '\n').encode()


def verify_sites(markers, old):
    def xy(r):
        return Point(float(r['lon']), float(r['lat']))

    shapes = json.loads((HERE / 'sites.geojson').read_bytes())['features']
    areas = {int(f['properties']['id'].split('/')[1]): shape(f['geometry']) for f in shapes}
    expect(areas.keys() == WAYS.keys() and all(v.is_valid for v in areas.values()), 'Site geometry')
    for key, site in [('tribeca', 1186517385), ('tribeca-food-court', 1000761079),
                      ('goodlands', 1331378991), ('rose-belle', 1149973598), ('bagatelle', 468494273)]:
        p = xy(markers['mcd', key])
        expect([k for k, polygon in areas.items() if p.within(polygon)] == [site], f'Check {key}')
    expect(areas[1186517385].disjoint(areas[1000761079]) and
           xy(old['m-e0f1c1b6cd180']).within(areas[1186517385]), 'Tribeca building and mall')
    expect(areas[468494273].disjoint(areas[1008796609]) and
           xy(old['m-a5686712e4474']).within(areas[1008796609]), 'Moka and Bagatelle')


def make_stop(p, case):
    brand, key = p['brand'], p['key']
    url = MCD if brand == 'mcd' else KFC + '/kfc_' + key.replace('-', '_')
    name = ("McDonald's " if brand == 'mcd' else 'KFC ') + p['name']
    stop = dict(brand=brand, lat=p['lat'], lon=p['lon'], country='MU', city=case['city'],
                address=case['address'], name=name, source='locator', source_id=p['locator'],
                url=url, precision='poi', reason=case['reason'], basis='毛里求斯品牌定位器和分店资料',
                action='add', flags='fieldcheck|poi|check', radius_m='', review_id=f'mu-{brand}-{key}',
                review_file='sources/field/dec_mu/review.csv|sources/field/dec_mu/additions.csv',
                second_url=case['support'])
    stop['id'] = addition_id(stop)
    expect(stop['second_url'] and stop['city'] and stop['address'], f'Incomplete check for {key}')
    evidence(stop)
    return stop



def kfc_checks(markers):
    from math import cos, pi
    from shapely import from_wkt
    from shapely.affinity import scale

    aliases = {}
    radius = pi * 6371008.8 / 180
    for item in read(HERE / 'kfc-sites.csv', ['key', 'osm', 'version', 'geometry']):
        key = item['key']
        geom = from_wkt(item['geometry'])
        p = markers['kfc', key]
        mark = Point(float(p['lon']), float(p['lat']))
        metres = scale(geom, xfact=radius * cos(mark.y * pi / 180),
                       yfact=radius, origin=mark).distance(mark)
        estimate = {'beau-vallon': 432.831, 'montebello': 285.296, 'roche-bois': 3.912,
                    'victoria-urban-terminal': 5.321}.get(key, 0)
        expect(geom.is_valid and abs(estimate - metres) < .001, 'Check locator distance for ' + key)
        aliases[key] = (item, geom, metres)
    expect(len(aliases) == 8, 'KFC location checks')
    return aliases


def place(stop, item, geom, metres):
    """Use a mapped building only when the branch is corroborated and the marker misses it."""
    from math import ceil
    key = item['key']
    stop['second_url'] += '|https://www.openstreetmap.org/' + item['osm'] + '/history/' + item['version']
    if key in ('beau-vallon', 'montebello'):
        expect(geom.geom_type == 'Polygon' and 280 < metres < 435, 'Confirm large offset')
        anchor = geom.representative_point()
        stop.update(lat=f'{anchor.y:.7f}', lon=f'{anchor.x:.7f}', source='osm', source_id=item['osm'],
                    flags='fieldcheck|building|check|corrected', precision='building',
                    basis='品牌定位器、商场资料与 OpenStreetMap 建筑轮廓')
        expect(geom.contains(Point(float(stop['lon']), float(stop['lat']))), 'Interior reference')
        stop['id'] = addition_id(stop)
        stop['radius_m'] = str(ceil(max(distance(stop, dict(lon=x, lat=y)) * 1000
                                        for x, y in geom.exterior.coords)))
        stop['reason'] += f' 官网标记在商场轮廓外约 {round(metres)} 米，改用建筑内参考点。'
    if key == 'victoria-urban-terminal':
        stop['reason'] += ' 品牌点距建筑轮廓约 5 米，沿用原标记。'
    if key == 'roche-bois':
        stop['reason'] += ' 附近的加油站只作方位参考。'
    return stop


def atlas(reviews, kfc):
    """Pack the same checked polygons and branch labels used in the research notes."""
    features = json.loads((HERE / 'sites.geojson').read_bytes())['features']
    geometry = {p['properties']['id']: p['geometry']['coordinates'][0] for p in features}
    single = {'bagatelle': ('way/468494273', 'Bagatelle 商业地块'),
              'rose-belle': ('way/1149973598', 'Plaisance 商业地块'),
              'goodlands': ('way/1331378991', 'Cœur de Ville 商场')}
    maps, matches = {}, {}
    for row in reviews:
        sid, key, brand = row['id'], row['key'], row['brand']
        if row['decision'] == 'match':
            label = row['name']
            if label.isupper():
                label = label.title()
            matches[sid] = dict(label=label, metres=float(row['gap_m']))
        if row['decision'] != 'add':
            continue
        if key == 'tribeca-food-court':
            shapes = ['way/1186517385', 'way/1000761079']
            mode, labels = 'pair', ['独栋餐厅', '美食广场']
        elif brand == 'mcd' and key in single:
            oid, label = single[key]
            shapes, labels, mode = [oid], [label], 'inside'
        elif brand == 'kfc' and key not in ('roche-bois', 'victoria-urban-terminal'):
            spec, geom, gap = kfc[key]
            oid = spec['osm']
            geometry[oid] = list(geom.exterior.coords)
            label = {'beau-vallon': 'Bo’Valon 商场', 'montebello': 'Montebello 商场',
                     'trianon': 'La City Trianon', 'beau-plan': 'Mahogany 商场',
                     'floreal': 'Soflo 商场', 'bel-air': '建筑轮廓'}[key]
            shapes, labels = [oid], [label]
            mode = 'shift' if gap > 0 else 'inside'
        else:
            continue
        maps[sid] = dict(mode=mode, shapes=shapes, labels=labels,
                         marker=[float(row['lon']), float(row['lat'])])
    expect(len(maps) == 10 and len(matches) == 35, 'Web study inputs')
    shapes = {oid: geometry[oid] for oid in sorted({k for m in maps.values() for k in m['shapes']})}
    payload = dict(maps=maps, shapes=shapes, matches=matches)
    return (json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def audit(write=False):
    for name, sha in [('kfc-sites.csv', 'ff21333d6726690a8b854805e8d163a3385b22e36db1888d3dde310ea19b52f9'),
                      ('markers.csv', '139c7e2389b6a8a1b2c0c6e36c865cc0ef43ef8ddccf47349daa346a153e13f4'),
                      ('sites.geojson', '1fb9744e36b9c7274966f5e657c6e013fde1b421d8277c09f08eee0ec167e9dd')]:
        expect(hashlib.sha256((HERE / name).read_bytes()).hexdigest() == sha, f'Check frozen {name}')
    data = list(read(HERE / 'markers.csv', COLUMNS))
    markers = {(r['brand'], r['key']): r for r in data}
    expect(len(markers) == len({p['locator'] for p in data}) == 49 and
           Counter(p['brand'] for p in data) == dict(mcd=20, kfc=29), 'Restaurant directory')
    proposals = list(read(HERE / 'additions.csv', FIELDS))
    chosen = {(r['brand'], r['key']): r for r in proposals}
    expect(len(chosen) == len(proposals) == 13 and chosen.keys() <= markers.keys() and
           Counter(r['brand'] for r in proposals) == dict(mcd=5, kfc=8), 'Review counts')
    old = {r['id']: r for r in read(ROOT / 'data/revised/stops.csv', 'id brand country lat lon'.split())
           if r['country'] == 'MU'}
    # Grand Baie has one Super U. The earlier pair review kept the OSM-backed ID.
    retired = old.pop('k-34df3a43c0025')
    expect(retired['address'] == 'Super U' and old['k-ba83f7ebbfad2']['brand'] == 'kfc'
           and Counter(r['brand'] for r in old.values()) == dict(mcd=16, kfc=22), 'Pre-screen register')
    verify_sites(markers, old)
    kfc = kfc_checks(markers)
    extras, reviews, assigned = [], [], set()
    for (brand, key), p in sorted(markers.items()):
        (gap, a), (next_gap, b) = sorted((distance(p, q) * 1000, sid)
                                        for sid, q in old.items() if q['brand'] == brand)[:2]
        if (brand, key) in chosen:
            if key == 'tribeca-food-court':
                expect(a == 'm-e0f1c1b6cd180' and 231 < gap < 233, 'Food court offset')
            else:
                expect(gap > (1000 if brand == 'mcd' else 818), f'Review {p["name"]}')
            stop = make_stop(p, chosen[brand, key])
            if brand == 'kfc':
                place(stop, *kfc[key])
            extras.append(stop)
            action, sid = 'add', stop['id']
        elif (brand, key) == ('kfc', 'goodlands'):
            expect((a, b) == ('k-5e4b044c7cb19', 'k-0cf4fc1ec51b5') and
                   327 < gap < 328 and 498 < next_gap < 499, 'Two Goodlands sites')
            action, sid = 'unresolved', ''
        else:
            expect(gap < (40 if brand == 'mcd' else 800) and a not in assigned, f'Check {brand} {key}')
            assigned.add(a)
            action, sid = 'match', a
        reviews.append(dict(p, nearest=a, gap_m=f'{gap:.3f}', next_id=b, next_m=f'{next_gap:.3f}',
                            decision=action, id=sid))
    expect(old.keys() - assigned == {'m-4f7fe58172703', 'k-5e4b044c7cb19', 'k-0cf4fc1ec51b5'},
           'Pending sites are Highlands and two Goodlands references')
    expect(Counter(r['decision'] for r in reviews) == dict(add=13, match=35, unresolved=1),
           'Directory screening')
    deliver(HERE / 'review.csv', csv_bytes(CHECK, reviews), write)
    deliver(HERE / 'atlas.json', atlas(reviews, kfc), write)
    deliver(HERE / 'extra.csv', csv_bytes(EXTRA, extras), write)
    print('Mauritius: 49 locator markers, 35 matches, 13 additions, 1 unresolved marker, 14 mapped features')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Update review.csv and extra.csv')
    parser.add_argument('--html', nargs=2, type=Path, metavar=('MCD', 'KFC'))
    parser.add_argument('--osm', type=Path, help='Directory of OSM XML extracts, as in README.md')
    args = parser.parse_args()
    if args.html:
        deliver(HERE / 'markers.csv', csv_bytes(COLUMNS, extract(*args.html)), False)
    if args.osm:
        deliver(HERE / 'sites.geojson', footprints(args.osm), False)
    audit(args.write)
