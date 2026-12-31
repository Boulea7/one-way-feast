"""Replay eight market-label exceptions against v1.8.1, without network access."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

from shapely.geometry import box, shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn.disclosures import Directory, sha, url
from sources.cnroad.audit import accepted_name_hashes, point
from sources.field.base181 import stops
from sources.field.dec_recheck.audit import GIFT, LIST, STORE, geometry_gap, rows
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, REMOVE, addition_id, reconcile
from tools.verify import distance, expect

INPUTS = {
    'review.csv': '6bc44f32330fb5e1cca6e178d9ea92168c358bd1c93c990ca92e06d038dea3fc',
    'documents.csv': 'f5180373519edde572624e72afa750b02a190522427f3b33f8fabb6780004803',
    'places.geojson': '252d1c22f943f4945ba09ba6fde68de987f84848f8710e28815be84363ac5633',
}
EVIDENCE = 'id case city notice_page notice_row notice_name_sha256'.split()
FOLDER = 'sources/field/dec_cross/'
INDEX = 'sources/cn/notice-lookup.csv'
REGIONAL = 'sources/regional/cn-kfc.csv'
BRANCH = 'https://drivethruindex.com/restaurants/cn/gd/' + quote('深圳') + '/kfc-'
NEIGHBOR = 'k-e4edcf744f35a'
OTHER_NODE = 'node/12468189193'
MALL = 'way/1011455769'
ESTATE = 'way/1242738007'
SITES = ('口岸天地·B区', '口岸天地·A区', '十字门华发商都二期|四季广场17栋',
         '横琴口岸|琴鸣广场', '名骏豪庭|罗沙路辅路', '瀚海东岸|沙盐路',
         '口岸天地·A区', '横琴中央汇')


def verify_documents(cases, notices, mcd, locations):
    index = list(rows(ROOT / INDEX))
    lookup = {(r['city'], r['page'], r['row']): r for r in index}
    counts = Counter(r['name_sha256'] for r in index)
    cache = Directory(notices, False) if notices else None
    for k in '12468':
        c = cases[k]
        city, page, line = c['city'], c['notice_page'], c['notice_row']
        entry = lookup[city, page, line]
        digest = sha(c['document'])
        expect(digest == entry['name_sha256'] == c['notice_name_sha256'] and counts[digest] == 1
               and entry['link_codes'] == '1', 'Notice ' + k)
        if cache:
            saved = cache.get(city, int(page))['rows'][int(line)-1]
            expect(saved[0] == digest and saved[2] == 1, 'Notice snapshot ' + k)
    regional = {r['id']: r for r in rows(ROOT / REGIONAL)}
    for key, name in [('FAE001', '华发十字门'), ('SZ1298', '名骏豪庭'), ('SZ1075', '新莲塘')]:
        r = regional[key]
        expect(r['name'] == name + '餐厅' and r['decision'] == 'restaurant_name'
               and r['city'] == ('Shenzhen' if key.startswith('SZ') else 'Zhuhai'), key)
    expect(all(regional['SZ1298'][col] == regional['SZ1075'][col] for col in ('lat', 'lon'))
           and regional['FAE801']['reason'] == 'coffee', 'KFC comparisons')
    # The earlier review did not use the restaurant node as a location.
    prior, = [r for r in rows(HERE.parent / 'dec_szm/review.csv') if r['case'] == '8']
    expect(prior['status'] == 'hold' and prior['site'] == cases['6']['sites'].split('|')[0]
           and all(prior[col] == cases['6'][col] for col in ('ref', 'notice_name_sha256')),
           'Shayan predecessor')
    if mcd:
        from sources.field.chinam.audit import table, CAMPAIGN
        sheets = {
            '2022': table(mcd / 'cn/card.html',
                          'b8b4b48d1e78c82d7232382fe90d38cc908f8d293c996f76e63d35de5f5e5baa', 4736),
            '2023': table(mcd / 'fields/chinam/campaign.html', CAMPAIGN, 5084),
        }
    for doc in rows(HERE / 'documents.csv'):
        k, source, key = doc['case'], doc['source'], doc['row']
        if source == 'branch':
            if locations:
                html = (locations / 'branch' / (key + '.html')).read_text(encoding='utf-8')
                addr = json.loads(re.search(r'"streetAddress"\s*:\s*("(?:\\.|[^"\\])*")', html)[1])
                expect(f'rel="canonical" href="{BRANCH}{key}"' in html and sha(addr) == doc['sha256']
                       and ('名骏豪庭五号楼裙楼105' if key == 'SZ1298' else '聚福路金色年华家园') in addr,
                       'Branch page ' + key)
        elif mcd:
            name, addr = sheets[source][int(key)]
            tokens = {'4': '横琴口岸 AB105-106', '6': '沙盐路 瀚海东岸 122 201', '8': '横琴 宝兴路67号'}
            expect(sha(name + '\n' + addr) == doc['sha256'] and all(t in addr for t in tokens[k].split())
                   and cases[k]['notice_name_sha256'] in accepted_name_hashes(name), 'Address ' + key)


def geography(cases, refs, boundaries, locations):
    features = json.loads((HERE / 'places.geojson').read_bytes())['features']
    osm = {f['id']: f for f in features if '/' in f['id']}
    cities = {f['properties']['name']: f for f in features if '/' not in f['id']}
    expected = {OTHER_NODE, MALL, ESTATE}
    for c in cases.values():
        expected.update(c['sites'].split('|'))
        if c['source_id']:
            expected.add(c['source_id'])
    expect(set(osm) == expected and len(features) == len(osm) + 2
           and set(cities) == {'珠海市', '深圳市'}, 'Map inventory')
    if locations:
        archive = json.loads((locations / 'border-map.json').read_bytes())
        expect(all(v == archive[k] for k, v in osm.items()), 'Changed OSM extraction')
    land = {k: shape(v['geometry']) for k, v in cities.items()}
    geom = {k: shape(v['geometry']) for k, v in osm.items()}
    expect(all(g.is_valid and not g.is_empty for g in [*land.values(), *geom.values()]), 'Geometry')
    if boundaries:
        import pyarrow as pa
        from sources.field.dec_city.audit import divisions
        pa.set_cpu_count(1)
        pa.set_io_thread_count(1)
        areas = divisions({r['city'] for r in rows(ROOT / 'sources/cn/disclosures.csv')}, boundaries, False)
        for city, f in cities.items():
            full, key, subtype, record = areas[city]
            windows = []
            for k, c in cases.items():
                if c['city'] != city:
                    continue
                p = point(refs[k])
                expect([s for s, (a, *_) in areas.items() if a.contains(p)] == [city], 'Full boundary ' + k)
                windows.append(box(p.x-.01, p.y-.01, p.x+.01, p.y+.01))
            expect(key == f['id'] and record == f['properties']['osm'] and subtype == f['properties']['subtype']
                   and full.intersection(unary_union(windows)).equals(land[city]), 'Clipped city ' + city)
    return land, geom, {k: v['properties'] for k, v in osm.items()}


def change(c, old, geom):
    k, node = c['case'], c['source_id']
    files = [FOLDER + 'review.csv', FOLDER + 'places.geojson']
    links = [STORE + item for item in [node, *c['sites'].split('|')]]
    if k in '456':
        files.append(FOLDER + 'documents.csv')
    if old['brand'] == 'mcd':
        main = url(c['city'], int(c['notice_page']))
        files.append(INDEX)
        if k in '46':
            links.extend([GIFT, LIST])
    else:
        files.append(REGIONAL)
        if k == '5':
            main = BRANCH + 'SZ1298'
            links.extend([BRANCH + 'SZ1075', STORE + OTHER_NODE, STORE + MALL, STORE + ESTATE])
        else:
            main = next(r['source'] for r in rows(ROOT / REGIONAL) if r['id'] == c['document'])
    p = dict(brand=old['brand'], country='CN', city=c['city'], address=c['address'],
             name=old['name'] + ' · ' + c['branch'], source='osm', source_id=node,
             url=main, second_url='|'.join(links), precision='poi', flags='fieldcheck|poi|check',
             action=c['action'], reason=c['reason'], basis=c['basis'], radius_m='',
             review_id=c['ref'], review_file='|'.join(files))
    if c['action'] == 'edit':
        p.update(id=old['id'], lat=old['lat'], lon=old['lon'])
    else:
        p.update(id=addition_id(p), lat=f'{geom[node].y:.7f}', lon=f'{geom[node].x:.7f}')
    return p


def audit(write=False, notices=None, mcd=None, locations=None, boundaries=None):
    for file, digest in INPUTS.items():
        expect(sha256((HERE / file).read_bytes()).hexdigest() == digest, 'Input changed ' + file)
    cases = {c['case']: c for c in rows(HERE / 'review.csv')}
    expect(list(cases) == list('12345678') and len({r['ref'] for r in cases.values()}) == 8
           and [c['action'] for c in cases.values()] == ['edit'] * 4 + ['add'] * 2 + ['hold'] * 2,
           'Expected eight distinct cases')
    verify_documents(cases, notices, mcd, locations)
    previous = {r['id']: r for r in stops()}
    pending = {c['ref'] for c in cases.values() if c['action'] != 'edit'}
    historical = {r['id']: r for r in rows(ROOT / 'data/review.csv.gz') if r['id'] in pending}
    expect(set(historical) == pending and pending.isdisjoint(previous), 'Deferred candidates')
    refs = {k: (previous if c['action'] == 'edit' else historical)[c['ref']] for k, c in cases.items()}
    land, geom, meta = geography(cases, refs, boundaries, locations)
    expect(geom[MALL].contains(geom[OTHER_NODE]) and meta[MALL]['name'] == '盒马里·岁宝(莲塘店)'
           and meta[ESTATE]['name'] == '金色年华家园' and 56 < geometry_gap(geom[OTHER_NODE], geom[ESTATE]) < 57
           and geometry_gap(geom[OTHER_NODE], point(previous[NEIGHBOR])) < .02
           and meta[OTHER_NODE]['brand:wikidata'] == 'Q524757', 'Liantang neighbor')
    expect(7 < geometry_gap(point(refs['7']), geom[cases['2']['source_id']]) < 8
           and 239 < 1000 * distance(refs['1'], refs['2']) < 240, 'Port comparisons')
    updates, checks, evidence = [], [], []
    for k, c in cases.items():
        old, node, city = refs[k], c['source_id'], c['city']
        expect(old['country'] == ('HK' if k in '56' else 'MO') and
               old['brand'] == ('kfc' if k in '357' else 'mcd'), 'Market label ' + k)
        if k in '5678':
            expect(old['sources'] == ('osm' if node else 'fsq') and old['reason'] == {
                '5': 'outside_locator', '6': 'outside_locator', '7': 'stale_or_undated',
                '8': 'weak_address'}[k], 'Deferral ' + k)
        ref = point(old)
        spot = geom[node] if node else ref
        expect([s for s, area in land.items() if area.contains(spot) and area.contains(ref)] == [city],
               'Market boundary ' + k)
        sites = c['sites'].split('|')
        expect('|'.join(meta[s]['name'] for s in sites) == SITES[int(k)-1], 'Site names ' + k)
        for s in sites:
            if 'highway' in meta[s]:
                expect(geometry_gap(spot, geom[s]) < 51, 'Street ' + k)
            else:
                expect(geom[s].contains(spot) and geom[s].contains(ref), 'Site containment ' + k)
        ident, target = '', old
        if node:
            expect(meta[node]['amenity'] == 'fast_food' and geometry_gap(spot, ref) < .02
                   and meta[node]['brand:wikidata'] == ('Q524757' if old['brand'] == 'kfc' else 'Q38076'),
                   'Restaurant identity ' + k)
            p = change(c, old, geom)
            updates.append(p)
            ident, target = p['id'], p
            if old['brand'] == 'mcd':
                evidence.append({key: ident if key == 'id' else c[key] for key in EVIDENCE})
        gap, near = min((distance(target, r) * 1000, r['id']) for r in previous.values()
                        if r['brand'] == old['brand'] and r['id'] != old['id'])
        if k == '5':
            expect(near == NEIGHBOR and 312 < gap < 313 and not geom[sites[0]].covers(geom[OTHER_NODE]),
                   'Distinct KFC points')
        if k == '6':
            expect(near == 'm-4e170a3b7d399' and 955 < gap < 956, 'Shayan distance')
        checks.append(dict(case=k, ref=c['ref'], market=old['country'], id=ident,
                           boundary_m=f'{geometry_gap(ref, land[city].boundary):.2f}',
                           node_offset_m=f'{geometry_gap(ref, spot):.3f}' if node else '',
                           nearest=near, nearest_m=f'{gap:.2f}'))
    removed = {}
    updates.sort(key=lambda p: p['id'])
    live = reconcile(previous, removed, updates)
    expect(len(live) == 66720 and len(evidence) == len(removed) == 4 and len(updates) == 6
           and all(live[key][col] == previous[key][col] for key in removed for col in ('lat', 'lon')),
           'Paired edits and additions')
    for name, columns, data in [('extra', EXTRA, updates), ('remove', REMOVE, removed.values()),
                                ('evidence', EVIDENCE, evidence), ('checks', list(checks[0]), checks)]:
        deliver(HERE / (name + '.csv'), csv_bytes(columns, data), write)
    print('8 border cases: 4 edits in Zhuhai, 2 additions in Shenzhen, 2 held.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    for name in ('notices', 'mcd', 'locations', 'boundaries'):
        parser.add_argument('--' + name, type=Path)
    audit(**vars(parser.parse_args()))
