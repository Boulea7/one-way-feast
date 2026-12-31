"""Replay the Shenzhen restaurant review against the frozen v1.8.1 register."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from scipy.spatial import cKDTree
from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn.disclosures import Directory, url
from sources.cnroad.audit import point
from sources.field.base181 import stops
from sources.field.dec_gallery_m.audit import centre, verify_osm
from sources.field.dec_recheck.audit import GIFT, LIST, STORE, geometry_gap, meters, rows
from tools.extra import csv_bytes, deliver
from tools.field_sources import xyz
from tools.revised_points import EXTRA, REMOVE, addition_id, validate
from tools.verify import distance, expect

FOLDER = 'sources/field/dec_szm/'
KEYS = ('id', 'case', 'city', 'notice_page', 'notice_row', 'notice_name_sha256')
RELOCATE = 'm-2ffd9025172c7'
INPUTS = {
    'review.csv': '5291c94070965c71ebeb0b8cebedfe68813a2deeee68614bd5e5a50489b9c380',
    'documents.csv': '2068d77aed4d1ab9c3524abee8b19cfb9577b50ba2b7407d532825c5a20da67a',
    'places.geojson': 'f3df81658957205c4f9df43c28771f3f5c4a244f97e2316480209bf17b128643',
    'SZ.ql': '705827c97c00a289b3bd19c864b231153291d7d86c84d001c3424ada59a056bf',
}
# Ordered as in review.csv. The last six cases are unresolved, even when
# the historical address matches a named parcel.
PLACES = ('鸿翔花园', '海尚国际', '福景大厦', '名都大厦', '天鹅湖花园三期',
          '天健商务大厦（裙楼）', '深圳湾创新科技中心', '瀚海东岸', '嘉意台',
          '凯旋天玺名庭', '天然居', '城龙花园', '特发天鹅湖畔花园')
ROADS = ('松园路', '公园南路', '福中路', '文锦中路', '侨香路', '红荔路',
         '科苑南路', '沙盐路', '金田路', '金鹏路', '香梅路', '龙福路', '天鹅路')
TOKENS = ('鸿翔花园 二栋 103', '海尚国际 118', '福景大厦 1F0018', '文锦中路 名都大厦',
          '天鹅湖花园 三期', '天健商务大厦 1S05', '创新科技中心 B座', '瀚海东岸 122',
          '嘉意台', '凯旋天玺名庭', '天然居', '', '天鹅湖畔花园 2栋')
SUPPORT = {
    '2': 'https://ae.trip.com/restaurant/china/shenzhen/detail/restaurant-20698579/',
    '7': 'https://www.trip.com/restaurant/china/shenzhen/detail/restaurant-131077782/',
}


def documents(cases, mcd, notices):
    records = list(rows(HERE / 'documents.csv'))
    gift = set(cases) - {'6', '12', '13'}
    expected = {(k, '2022') for k in gift} | {(k, '2023') for k in cases if k != '12'}
    expect(len(records) == len({(r['year'], r['row']) for r in records}) == 22 and
           {(r['case'], r['year']) for r in records} == expected, 'Address coverage')
    if mcd:
        from sources.cnroad.audit import accepted_name_hashes
        from sources.field.chinam.audit import table, CAMPAIGN
        sheets = {
            '2022': table(mcd / 'cn/card.html',
                          'b8b4b48d1e78c82d7232382fe90d38cc908f8d293c996f76e63d35de5f5e5baa', 4736),
            '2023': table(mcd / 'fields/chinam/campaign.html', CAMPAIGN, 5084),
        }
        for r in records:
            k = r['case']
            name, location = sheets[r['year']][int(r['row'])]
            expect(sha256((name + '\n' + location).encode()).hexdigest() == r['sha256']
                   and cases[k]['notice_name_sha256'] in accepted_name_hashes(name)
                   and all(v in location for v in TOKENS[int(k) - 1].split()), 'Archive row ' + k)
    index = list(rows(ROOT / 'sources/cn/notice-lookup.csv'))
    positions = {(r['city'], r['page'], r['row']): r for r in index}
    count = Counter(r['name_sha256'] for r in index)
    cache = Directory(notices, False) if notices else None
    for k, r in cases.items():
        name = sha256(('麦当劳深圳' + r['branch'] + '餐厅').encode()).hexdigest()
        page, row = r['notice_page'], r['notice_row']
        item = positions[r['city'], page, row]
        expect(r['city'] == '深圳市' and item['name_sha256'] == name == r['notice_name_sha256']
               and count[name] == 1 and item['link_codes'] == '1', 'Public notice ' + k)
        if cache:
            found = cache.get(r['city'], int(page))['rows'][int(row)-1]
            expect(found[0] == name and found[2] == 1, 'Directory snapshot ' + k)
    return gift


def geometry(cases, locations):
    data = json.loads((HERE / 'places.geojson').read_bytes())['features']
    features = {v['id']: v for v in data}
    used = {key for c in cases.values()
            for key in [c['site'], c['target'], *c['landmarks'].split('|')]}
    expect(len(features) == len(data) and set(features) == used, 'Geometry coverage')
    if locations:
        verify_osm(features, locations)
    shapes = {k: shape(v['geometry']) for k, v in features.items()}
    meta = {k: v['properties'] for k, v in features.items()}
    expect(all(g.is_valid and not g.is_empty for g in shapes.values()), 'Invalid shapes')
    for k, c in cases.items():
        site, target, roads = c['site'], c['target'], c['landmarks'].split('|')
        area, building, road = shapes[site], shapes[target], shapes[roads[0]]
        i = int(k)-1
        expect(meta[site]['name'] == PLACES[i] and meta[roads[0]]['name'] == ROADS[i]
               and 'highway' in meta[roads[0]] and geometry_gap(road, building) < 120,
               'Name or road conflict ' + k)
        expect(area.contains(building.centroid) and area.intersection(building).area >
               .9999 * building.area, 'Target outside complex ' + k)
        if c['status'] == 'hold':
            expect(site == target and meta[site]['landuse'] == 'residential', 'Held parcel ' + k)
        else:
            expect(meta[target].get('building') == (
                'apartments', 'commercial', 'retail', 'retail', 'commercial', 'yes', 'commercial'
            )[i], 'Building type ' + k)
            if k in ('1', '5', '7'):
                expect(meta[target]['name'] == {'1': '2栋', '5': '欢乐时光 Oct Park', '7': 'B座'}[k],
                       'Named building ' + k)
        if k == '4':
            expect(meta[roads[1]]['name'] == 'C座' and shapes[roads[1]].intersects(building),
                   'Mingdu podium')
        if k == '10':
            expect(meta[roads[1]]['name'] == '中兴路' and geometry_gap(shapes[roads[1]], area) < 20,
                   'Jinpeng crossing')
        if k == '13':
            expect(site != roads[1] and meta[roads[1]]['name'] == meta[site]['name'],
                   'Two similarly named parcels')
    return shapes



def change(case, shapes, gift):
    k, target = case['case'], case['target']
    g = shapes[target]
    centre_xy = centre(g)
    c = point(centre_xy)
    radius = math.ceil(max(meters(c, Point(v)) for v in g.exterior.coords))
    expect(g.contains(c) and 0 < radius <= 190, 'Extent ' + k)
    keys = dict.fromkeys([target, case['site'], *case['landmarks'].split('|')])
    support = [STORE + key for key in keys] + [LIST]
    if k in gift:
        support.append(GIFT)
    if k in SUPPORT:
        support.append(SUPPORT[k])
    sources = [FOLDER + f for f in ('review.csv', 'documents.csv', 'places.geojson')]
    sources.append('sources/cn/notice-lookup.csv')
    p = dict(brand='mcd', country='CN', city=case['city'], address=case['address'],
             name='麦当劳 · ' + case['branch'], source='osm', source_id=target, **centre_xy,
             url=url(case['city'], int(case['notice_page'])), precision='building',
             reason=case['reason'] + '仅定位到建筑。', basis='品牌公示、历史地址与楼栋轮廓',
             action='move' if k == '7' else 'add', flags='fieldcheck|building|check',
             radius_m=str(radius), review_id='szm-' + k, review_file='|'.join(sources),
             second_url='|'.join(support))
    p['id'] = RELOCATE if k == '7' else addition_id(p)
    validate(p)
    return p


def audit(write=False, mcd=None, locations=None, boundaries=None, notices=None):
    for name, fingerprint in INPUTS.items():
        expect(sha256((HERE / name).read_bytes()).hexdigest() == fingerprint, 'Changed input ' + name)
    reviews = list(rows(HERE / 'review.csv'))
    cases = {r['case']: r for r in reviews}
    expect(list(cases) == [str(i) for i in range(1, 14)] and len(reviews) == 13
           and all(len({r[key] for r in reviews}) == 13
                   for key in ('ref', 'site', 'target', 'notice_name_sha256'))
           and [r['status'] for r in reviews] == ['check'] * 6 + ['move'] + ['hold'] * 6,
           'Review records')
    history = {r['id']: r for r in rows(ROOT / 'data/review.csv.gz')
               if r['brand'] == 'mcd'}
    gift = documents(cases, mcd, notices)
    shapes = geometry(cases, locations)
    previous = {r['id']: r for r in stops()}
    world = [p for p in previous.values() if p['brand'] == 'mcd']
    expect(len(previous) == 66718 and len(world) == 42033, 'v1.8.1 baseline')
    expect('深圳湾创新科技中心' in previous[RELOCATE]['address']
           and '科苑地铁站C出口' in previous[RELOCATE]['address'], 'Keyuan identity')
    spatial = cKDTree(xyz(world))
    if boundaries:
        from sources.field.dec_city.audit import divisions
        cities = {r['city'] for r in rows(ROOT / 'sources/cn/disclosures.csv')}
        areas = divisions(cities, boundaries, False)
    additions, removed, checks, evidence = [], [], [], []
    for k, case in cases.items():
        old = (previous if k == '7' else history)[case['ref']]
        expect((old['id'] in previous) == (k == '7') and (old['id'] == RELOCATE) == (k == '7'),
               'Reference membership ' + k)
        host, target = shapes[case['site']], shapes[case['target']]
        reference = centre(target)
        ident = ''
        if case['status'] != 'hold':
            p = change(case, shapes, gift)
            ident, reference = p['id'], p
            expect(all(distance(p, a) > .5 for a in additions), 'Nearby case ' + k)
            if p['action'] == 'move':
                removed.append({col: p[col] if col != 'same_as' else '' for col in REMOVE})
            else:
                expect(ident not in previous, 'Repeated ID ' + k)
            additions.append(p)
            evidence.append({key: ident if key == 'id' else case[key] for key in KEYS})
        if boundaries:
            expect([city for city, (g, *_) in areas.items() if g.covers(point(reference))] == [case['city']],
                   'Wrong city ' + k)
        token = PLACES[int(k)-1].replace('（裙楼）', '').replace('三期', '')
        matched = {r['id'] for r in world if token in r['address'] and distance(reference, r) < 20}
        expect(matched == ({RELOCATE} if k == '7' else set()), 'Address conflict ' + k)
        _, indices = spatial.query(xyz([reference])[0], k=2)
        nearest, second = [world[i] for i in indices]
        near_m = distance(nearest, reference)*1000
        second_m = distance(second, reference)*1000
        expect(near_m > 500, 'Nearby previous entry ' + k)
        if k == '7':
            expect(nearest['id'] == 'm-115d93d41a0d0' and second['id'] == RELOCATE
                   and 728.74 < second_m < 728.76, 'Keyuan displacement')
        _, index = spatial.query(xyz([old])[0])
        old_near = world[index]
        gaps = [geometry_gap(target, shapes[key]) for key in case['landmarks'].split('|')]
        checks.append(dict(case=k, ref=old['id'], old_nearest=old_near['id'],
                           old_gap_m=f'{distance(old_near, old)*1000:.3f}', id=ident,
                           offset_m=f'{distance(old, reference)*1000:.3f}',
                           site_gap_m=f'{geometry_gap(point(old), host):.3f}',
                           landmarks_m='|'.join(f'{d:.3f}' for d in gaps),
                           nearest=nearest['id'], nearest_m=f'{near_m:.3f}',
                           second=second['id'], second_m=f'{second_m:.3f}'))
    expect(len(additions) == len({p['id'] for p in additions}) == 7
           and len(removed) == 1 and removed[0]['id'] == RELOCATE, 'Paired correction')
    deliver(HERE / 'remove.csv', csv_bytes(REMOVE, removed), write)
    additions.sort(key=lambda p: p['id'])
    for file, records, columns in [('extra.csv', additions, EXTRA), ('evidence.csv', evidence, KEYS),
                                   ('checks.csv', checks, list(checks[0]))]:
        deliver(HERE / file, csv_bytes(columns, records), write)
    print('13 Shenzhen cases, 22 historical rows, 6 additions, 1 relocation, 6 held.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    for key in ('mcd', 'locations', 'boundaries', 'notices'):
        parser.add_argument('--' + key, type=Path)
    audit(**vars(parser.parse_args()))
