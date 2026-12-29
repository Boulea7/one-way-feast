"""Replay the 28 mainland shopping centre cases against v1.7.1."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

from scipy.spatial import cKDTree
from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn.disclosures import url
from sources.cnroad.audit import point
from sources.field.dec_recheck.audit import (
    GIFT, LIST, Nearby, STORE, geometry_gap, meters, prior, rows,
)
from tools.extra import csv_bytes, deliver
from tools.field_sources import xyz
from tools.revised_points import EXTRA, REMOVE, addition_id, validate
from tools.verify import distance, expect

FOLDER = 'sources/field/dec_gallery_m/'
HU = 'https://gs.ctrip.com/html5/you/foods/fooddetail/2184377/15448894.html'
GONGBEI = 'm-3828bbfff262b'
MARKERS = ('id', 'case', 'city', 'notice_page', 'notice_row', 'notice_name_sha256')


# Protect the manual pairings and the small archived extracts even when the
# optional upstream files are unavailable. --write only rebuilds derived tables.
INPUTS = {
    'review.csv': '4187cbdc3c8f356da10ea16b2129db889d2b9fb269e3ccb6978950dfc186550e',
    'documents.csv': '4530ab95f50468464337e8538cafc18b001c28509c68409572ca1b1898bbd0ae',
    'places.geojson': '10ed85cadd1f4f54068e5c7f1dbb90d06b26ea1213105e2b1df0eb4242304e6a',
}


def register():
    previous = prior()
    for p in rows(HERE.parent / 'dec_recheck/extra.csv'):
        expect(p['id'] not in previous, 'Duplicate v1.7.1 ID')
        previous[p['id']] = p
    expect(len(previous) == 66640 and sum(
        p['brand'] == 'mcd' and p['country'] == 'CN' for p in previous.values()
    ) == 3084, 'Comparison register')
    return previous


def verify_documents(cases, archive):
    records = list(rows(HERE / 'documents.csv'))
    keys = {(r['case'], r['year']) for r in records}
    expect(len(keys) == len(records) == 52 and keys == {
        (k, year) for k in cases for year in ('2022', '2023')
        if year == '2023' or k not in ('8', '20', '21', '22')
    }, 'Historical coverage')
    expect(len({(r['year'], r['row']) for r in records}) == len(records) and all(
        re.fullmatch('[0-9a-f]{64}', r['sha256']) for r in records), 'Historical records')
    if archive:
        from sources.cnroad.audit import accepted_name_hashes
        from sources.field.chinam.audit import table, CAMPAIGN
        sheets = {
            '2022': table(archive / 'cn/card.html',
                          'b8b4b48d1e78c82d7232382fe90d38cc908f8d293c996f76e63d35de5f5e5baa', 4736),
            '2023': table(archive / 'fields/chinam/campaign.html', CAMPAIGN, 5084),
        }
        for r in records:
            k = r['case']
            name, location = sheets[r['year']][int(r['row'])]
            expect(sha256((name + '\n' + location).encode()).hexdigest() == r['sha256']
                   and cases[k]['notice_name_sha256'] in accepted_name_hashes(name), 'Archive row ' + k)
            if k == '24':
                expect(all(x in location.upper() for x in ('来魅力口岸城', 'A031/A032', '2032')),
                       'Gongbei mall and units on both floors')
    return {r['case'] for r in records if r['year'] == '2022'}


def verify_osm(features, location):
    for group in sorted({e['properties']['archive'] for e in features.values()}):
        data = json.loads((location / (group + '.json')).read_text())
        index = {e['type'] + '/' + str(e['id']): e for e in data['elements']}
        for key, feature in features.items():
            meta = feature['properties']
            if meta['archive'] != group:
                continue
            e = index[key]
            expect(meta['version'] == e['version'] and meta['as_of'] == data['osm3s']['timestamp_osm_base']
                   and all(e['tags'].get(k) == v for k, v in meta.items()
                           if k not in ('archive', 'version', 'as_of')), 'OSM metadata ' + key)
            coords = [e['lon'], e['lat']] if e['type'] == 'node' else [
                [p['lon'], p['lat']] for p in e['geometry']]
            geom = feature['geometry']
            if geom['type'] == 'Polygon':
                coords = [coords]
            expect(geom['coordinates'] == coords, 'OSM geometry ' + key)


def geometry(cases, location):
    archive = json.loads((HERE / 'places.geojson').read_text())
    features = {e['id']: e for e in archive['features']}
    used = {k for r in cases.values() for k in [r['site'], *r['landmarks'].split('|')]}
    expect(len(features) == len(archive['features']) == 73 and set(features) == used
           and 'ODbL' in archive['attribution'], 'Selected features')
    shapes = {k: shape(e['geometry']) for k, e in features.items()}
    expect(all(g.is_valid and not g.is_empty for g in shapes.values()), 'Broken geometry')
    if location:
        verify_osm(features, location)
    return {k: e['properties'] for k, e in features.items()}, shapes


def centre(g):
    expect(g.geom_type == 'Polygon' and g.contains(g.centroid), 'Invalid centre')
    return dict(lon=f'{g.centroid.x:.7f}', lat=f'{g.centroid.y:.7f}')


def verify_landmarks(case, meta, shapes, history):
    k = case['case']
    g = shapes[case['site']]
    keys = case['landmarks'].split('|')
    near = [shapes[key] for key in keys]
    tags = [meta[key] for key in keys]
    gaps = [geometry_gap(g, q) for q in near]
    expect(gaps[0] < 90 and (tags[0].get('highway') or k == '24'), 'Nearby feature ' + k)
    if k == '5':
        expect(near[1].covers(g) and tags[1]['name'] == '杭州新天地', 'Parent parcel')
    if k == '6':
        expect(all(p['name'] == '世贸中心' and p['highway'] == 'bus_stop' for p in tags[2:])
               and max(gaps) < 230 and g.covers(point(history[case['ref']])), 'Huizhou')
    if k == '9':
        expect(tags[0]['name'] == '松涛街' and gaps[1] > 50000, 'Xietang')
    if k == '13':
        expect([p['name'] for p in tags] == ['兴融二路', '民田路'] and max(gaps) < 20
               and '178 Mintian' in history['m-699b16a6fdc0e']['address'], 'Two roads')
    if k == '14':
        expect(g.covers(near[1]) and tags[1]['addr:housenumber'] == 'B'
               and 'building' in tags[1], 'Kaiping B')
    if k == '23':
        expect(near[1].covers(g) and meta[case['site']]['addr:housenumber'] == '568号'
               and '566号' in case['address'], 'Wuhan conflict')
    if k == '24':
        expect(tags[0].get('building') == 'train_station' and gaps[0] < 35, 'Zhuhai station')
    if k == '25':
        peer = history['m-cf1fcade1b503']
        expect('雪堂街8号' in peer['address'] and '17#' in peer['address']
               and geometry_gap(g, point(peer)) < 500, 'Wencui address')
    if k == '28':
        expect(tags[2]['highway'] == 'bus_stop' and tags[2]['name'] == '城南天虹'
               and gaps[2] > 3300, 'Jian conflict')
    return '|'.join(f'{d:.3f}' for d in gaps)


def change(case, meta, shapes, gift):
    k = case['case']
    keys = [case['site'], *case['landmarks'].split('|')]
    # Case 14 has a labelled B building within the selected parent parcel.
    target = keys[2] if k == '14' else keys[0]
    g = shapes[target]
    centre_xy = centre(g)
    c = point(centre_xy)
    radius = math.ceil(max(meters(c, Point(v)) for v in g.exterior.coords))
    expect(g.contains(c) and 0 < radius <= 190, 'Extent ' + k)
    if 'building' in meta[target]:
        precision, note = 'building', '仅定位到建筑。'
    else:
        expect(meta[target]['landuse'] in ('commercial', 'retail'), 'Parcel ' + k)
        precision, note = 'block', '仅定位到地块。'
    support = [STORE + key for key in keys] + [LIST]
    if k in gift:
        support.append(GIFT)
    if k == '6':
        support.append(HU)
    sources = [FOLDER + f for f in ('review.csv', 'documents.csv', 'places.geojson')]
    sources.append('sources/cn/notice-lookup.csv')
    p = dict(brand='mcd', country='CN', city=case['city'], address=case['address'],
             name='麦当劳 · ' + case['branch'], source='osm', source_id=target, **centre_xy,
             url=url(case['city'], int(case['notice_page'])), precision=precision,
             reason=case['reason'] + note, basis='品牌公示、历史地址与商场轮廓', action='move' if k == '24' else 'add',
             flags='fieldcheck|' + precision + ('|check' if case['status'] in ('move', 'check') else ''),
             radius_m=str(radius), review_id='gallerym-' + k, review_file='|'.join(sources),
             second_url='|'.join(support))
    p['id'] = GONGBEI if k == '24' else addition_id(p)
    validate(p)
    return p


def audit(write=False, mcd=None, locations=None, boundaries=None):
    for name, fingerprint in INPUTS.items():
        expect(sha256((HERE / name).read_bytes()).hexdigest() == fingerprint, 'Changed input ' + name)
    reviews = list(rows(HERE / 'review.csv'))
    cases = {r['case']: r for r in reviews}
    expect(list(cases) == [str(i) for i in range(1, 29)] and len(reviews) == 28
           and all(len({r[key] for r in reviews}) == 28 for key in ('ref', 'site', 'notice_name_sha256'))
           and Counter(r['status'] for r in reviews) == dict(add=11, check=12, move=1, hold=3, reject=1),
           'Review records')
    history = {r['id']: r for r in rows(ROOT / 'data/review.csv.gz')
               if r['brand'] == 'mcd' and r['country'] == 'CN'}
    notices = {(p['city'], p['page'], p['row']): p for p in rows(ROOT / 'sources/cn/notice-lookup.csv')}
    gift = verify_documents(cases, mcd)
    meta, shapes = geometry(cases, locations)
    previous = register()
    nearest = Nearby(previous)
    # A bad pin can put an address on the other side of a border. Do not
    # filter the register by country before matching restaurant identities.
    world = [p for p in previous.values() if p['brand'] == 'mcd']
    spatial = cKDTree(xyz(world))
    gongbei = previous[GONGBEI]
    expect(gongbei['country'] == 'MO' and gongbei['sources'] == 'overture|fsq'
           and all(t in gongbei['address'].upper() for t in ('拱北珠海站', '来魅力口岸城', 'A031/A032', '2032'))
           and [p['id'] for p in world if '来魅力口岸城' in p['address']] == [GONGBEI],
           'Original Gongbei units')
    removed = []
    if boundaries:
        from sources.field.dec_city.audit import divisions
        cities = {r['city'] for r in rows(ROOT / 'sources/cn/disclosures.csv')}
        areas = divisions(cities, boundaries, False)
    additions, checks, evidence = [], [], []
    for k, case in cases.items():
        notice = notices[case['city'], case['notice_page'], case['notice_row']]
        name = case['branch'].replace('（', '(').replace('）', ')')
        prefix = case['city'].removesuffix('市')
        if not name.startswith(prefix) and k != '4':
            name = prefix + name
        digest = sha256(('麦当劳' + name + '餐厅').encode()).hexdigest()
        expect(digest == case['notice_name_sha256'] == notice['name_sha256']
               and notice['link_codes'] == '1', 'Public notice ' + k)
        gaps = verify_landmarks(case, meta, shapes, history)
        old = history[case['ref']]
        host = shapes[case['site']]
        reference = centre(host)
        old_near, old_gap = nearest.nearest('mcd', old)
        ident = ''
        if case['status'] in ('add', 'check', 'move'):
            p = change(case, meta, shapes, gift)
            ident, reference = p['id'], p
            expect(all(distance(p, a) > .5 for a in additions), 'Nearby case ' + k)
            if p['action'] == 'move':
                expect(k == '24' and ident == GONGBEI and case['status'] == 'move',
                       'Cross-border correction')
                removed.append({col: p[col] if col != 'same_as' else '' for col in REMOVE})
            else:
                expect(ident not in previous, 'Repeated ID ' + k)
            additions.append(p)
            evidence.append({key: ident if key == 'id' else case[key] for key in MARKERS})
        if boundaries:
            expect([city for city, (g, *_) in areas.items() if g.covers(point(reference))] == [case['city']],
                   'Wrong city ' + k)
        peer, gap = nearest.nearest('mcd', reference)
        _, index = spatial.query(xyz([reference])[0])
        closest = world[index]
        global_m = distance(closest, reference)*1000
        if k == '24':
            expect(closest['id'] == GONGBEI and 527.65 < global_m < 527.66
                   and peer == 'm-b4a3080c99578' and '迎宾广场' in previous[peer]['address'],
                   'Different stores on either side of the former market filter')
        else:
            expect(global_m > 500, 'Nearby previous entry ' + k)
        checks.append(dict(case=k, ref=old['id'], old_nearest=old_near, old_gap_m=f'{old_gap:.3f}',
                           id=ident, offset_m=f'{1000 * distance(old, reference):.3f}',
                           site_gap_m=f'{geometry_gap(point(old), host):.3f}', landmarks_m=gaps,
                           nearest=peer, nearest_m=f'{gap:.3f}',
                           global_nearest=closest['id'], global_m=f'{global_m:.3f}'))
    expect(len(additions) == len({p['id'] for p in additions}) == 24
           and len({p['city'] for p in additions}) == 18
           and Counter(p['precision'] for p in additions) == dict(building=7, block=17),
           'Selected additions')
    expect(len(removed) == 1 and removed[0]['id'] == GONGBEI, 'Paired correction')
    deliver(HERE / 'remove.csv', csv_bytes(REMOVE, removed), write)
    additions.sort(key=lambda p: p['id'])
    for file, records, columns in [('extra.csv', additions, EXTRA), ('evidence.csv', evidence, MARKERS),
                                   ('checks.csv', checks, list(checks[0]))]:
        deliver(HERE / file, csv_bytes(columns, records), write)
    print('28 shopping centre cases, 52 historical rows, 23 additions, 1 relocation, 3 held and 1 rejected.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--mcd', type=Path, help='Parent directory of cn/ and fields/')
    parser.add_argument('--locations', type=Path, help='Overpass response directory')
    parser.add_argument('--boundaries', type=Path, help='Cached city boundaries')
    audit(**vars(parser.parse_args()))
