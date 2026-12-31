"""Verify the Shanghai card-list venue decisions and reproduce the 17 route additions."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import math
from pathlib import Path
import re
import sys

from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.cn.disclosures import url
from sources.cnroad.audit import point
from sources.field.base190 import stops
from sources.field.dec_recheck.audit import GIFT, LIST, Nearby, STORE, geometry_gap, meters, rows
from sources.field.dec_shanghai.audit import INDEX, PAGES, digest, extract, grids, read_cells
from sources.field.dec_sites.mapcheck import read_map
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import expect

HOME = 'sources/field/dec_shvenues/'
CARD = 'sources/field/dec_shanghai/index.csv'
BANK = 'sources/field/dec_bank/screen.csv'
REGIONAL = 'sources/regional/cn-kfc.csv'
NOTICES = 'sources/cn/notice-lookup.csv'
HOST = 'sources/field/dec_host/extra.csv'
CITY = '上海市'
SWW = ('https://sww.sh.gov.cn/cmsres/ae/ae6658e3f1e646d5b6b5ac8c248309cc/'
       '6c5492862a5bd2d562a54410489fd0f2.pdf#page=')
LINKS = {'22': GIFT, '23': LIST, 'shops': 'https://ccc.spdb.com.cn/miniSite/2248/358d22a/list.shtml'}
INPUTS = {
    'review.csv': 'de3f3b37f892a04da334d2a0d45f15cbe8983e3ab43832018b70684fbf1579a2',
    'documents.csv': '72cf69f564848959a2fc3d2211251f4b9188c9543c251401adbe25e91e2840d8',
    'places.geojson': 'b1e02f444083d6f7da97c8eda2f152a9c7c11c14c92c541a84aa4827b9ccec06',
}


def secondary_entries(file):
    """Verify other tenants on the same list without publishing their records."""
    from subprocess import check_output
    expected = {
        5836: ('金杨第一商城', '枣庄路'),
        8872: ('畹町坊', '畹町路399号'),
        13155: ('罗宾森', '城中路138号'),
        16256: ('大华时光里', '场中路4098弄'),
        16278: ('大华第一坊', '真华路950号'),
    }
    grid = grids(file.read_bytes())
    pages = check_output(['pdftotext', '-enc', 'UTF-8', '-bbox', str(file.resolve()), '-']).decode()
    for page in (124, 193, 288, 353, 354):
        cells = read_cells(pages.split('<page')[page], grid[page-1])
        next(cells)
        for number, _, title, _, address, _ in cells:
            if int(number) in expected:
                token, door = expected.pop(int(number))
                expect(token in title and door in address, 'Other tenant ' + number)
    expect(not expected, 'Missing other tenants')


def documents(cases, sww, history):
    expect(sha256((ROOT / CARD).read_bytes()).hexdigest() == INDEX, 'Shanghai crosswalk')
    index = {p['no']: p for p in rows(ROOT / CARD)}
    notices = {(p['page'], p['row']): p for p in rows(ROOT / NOTICES) if p['city'] == CITY}
    regional = {p['id']: p for p in rows(ROOT / REGIONAL)}
    bank = {p['ordinal']: p for p in rows(ROOT / BANK) if p['page'] == 'shops'}
    snapshot = {p['no']: p for p in extract(sww)} if sww else {}
    if sww:
        secondary_entries(sww)
    tables = {}
    if history:
        from sources.field.chinam.audit import table
        for year, (file, receipt) in PAGES.items():
            tables[year] = table(history / file, receipt, 4736 if year == '22' else 5084)
    refs = defaultdict(list)
    for doc in rows(HERE / 'documents.csv'):
        key, source, number = doc['no'], doc['register'], doc['ordinal']
        r = cases[key]
        if source == 'shops':
            p = bank[number]
            expect(p['regional_id'] == r['code'] and p['street_no'].removeprefix(CITY) in r['address'],
                   'Shanghai bank entry ' + key)
        else:
            expect(r['brand'] == 'mcd' and re.fullmatch('[a-f0-9]{64}', doc['row_sha256']),
                   'Historical list ' + key)
            if history:
                title, addr = tables[source][int(number)]
                expect(digest(title + '\n' + addr) == doc['row_sha256'], 'Historical record ' + key)
                if key in ('3332', '13084', '16232'):
                    terms = {'3332': ('广富林1788弄1号', 'L331'),
                             '13084': ('陈翔公路2299号', '负一层B1-07C'),
                             '16232': ('沪太路1933号', '日月光')}
                    expect(all(t in addr for t in terms[key]), 'Joint site ' + key)
        refs[key].append(LINKS[source])
    expect(sum(map(len, refs.values())) == 24, 'Document inventory')
    for key, r in cases.items():
        p = index[key]
        fields = ('brand', 'page', 'code', 'notice_name_sha256', 'notice_page', 'notice_row')
        expect(p['status'] == 'linked' and all(r[k] == p[k] for k in fields), 'Identity ' + key)
        if sww:
            src = snapshot[key]
            expect(str(src['page']) == p['page'] and digest(src['name']) == p['name_sha256']
                   and digest(src['address']) == p['address_sha256'] and r['source_term'] in src['address']
                   and all(a in src['address'] for a in r['road_names'].split('|')), 'Card source ' + key)
        if r['brand'] == 'mcd':
            n = notices[r['notice_page'], r['notice_row']]
            expect(n['name_sha256'] == r['notice_name_sha256'] == digest('麦当劳上海' + r['branch'] + '餐厅')
                   and n['link_codes'] == '1', 'Official notice ' + key)
            expect(refs[key] in ([], [GIFT, LIST]), 'Brand lists ' + key)
        else:
            reg = regional[r['code']]
            expect(reg['region_zh'] == '上海' and reg['decision'] == 'restaurant_name'
                   and reg['name'] == r['branch'] + '餐厅' and refs[key] == [LINKS['shops']],
                   'Regional record ' + key)
    if history:
        expect(list(tables['23'][2017]) == ['剑川路（零号湾）', '上海市闵行区剑川路955号'],
               'Campaign alias at Jianchuan Road')
    refs['9357'].append(LIST)
    refs['13093'].append('https://news.xinmin.cn/2024/04/29/32639336.html')
    return refs, regional


def second_pass(shapes, tags, refs, previous, pages):
    # The old OSM point has no door number. Its street and mall distances are
    # evidence of ambiguity. Do not assign either directory ID to that point.
    from sources.field.dec_sites.receipts import branch_page
    node, road = 'node/11770696668', 'way/1302798133'
    pin, shop = shapes[node], shapes['way/654904795']
    old = previous['k-75c1f814ecb63']
    expect(tags[road]['name'] == '海江路' and tags[node]['brand:en'] == 'KFC'
           and not tags[node].get('addr:housenumber') and meters(point(old), pin) < .02,
           'Unassigned KFC point')
    expect(round(geometry_gap(shop, pin), 2) == 547.25
           and round(geometry_gap(shapes[road], pin), 2) == 96.40, 'Baolehui distances')
    base = 'https://drivethruindex.com/restaurants/cn/sh/%E4%B8%8A%E6%B5%B7/kfc-'
    digests = {
        'SH1113': 'fede7a78980c3fb1985c9d1b85be19f04d1de88fa412d4a6579f2ad9048c92da',
        'SH2009': 'dbec750260e942920f68972dc4315446ac21ce5173111db22e0a2df3a23dfaa8',
    }
    for code, addr in digests.items():
        if pages:
            expect(branch_page(pages / (code + '.html')) == (base + code, addr), 'Peer ' + code)
        refs['16686'].append(base + code)
    refs['16686'].extend((STORE + node, STORE + road))
    if pages:
        report = (pages / 'shreport.html').read_text(encoding='utf-8')
        expect(sha256(report.encode()).hexdigest() ==
               '61edcf71eb963a179b3b3c510db395c4c145a99d4a96566760a91d95dc73d65e'
               and all(term in report for term in ('麦当劳', '脉悦时光', '金园一路', '已开业')),
               'Jiading opening account')
    return {node, road}


def addition(r, center, radius, precision, refs):
    code = r['code']
    main = SWW + r['page']
    files = [HOME + f for f in (*INPUTS, 'checks.csv')] + [CARD]
    links = [STORE + f for f in [r['site'], *r['roads'].split('|')]] + refs[r['no']]
    if code:
        files.extend((REGIONAL, BANK))
        basis = '区域编号 ' + code + '、上海外卡表、浦发名单和地图'
        name = '肯德基 · ' + r['branch']
    else:
        files.extend((NOTICES, HOME + 'evidence.csv'))
        links.insert(0, main)
        main = url(CITY, int(r['notice_page']))
        basis = '品牌公示、上海外卡表和地图'
        name = '麦当劳 · ' + r['branch']
    if r['no'] == '5421':
        links.append(STORE + 'way/1213091944')
    entry = dict(brand=r['brand'], country='CN', city=CITY, name=name, address=r['address'],
                 source='osm', source_id=r['site'], url=main, **center, precision=precision,
                 reason=r['reason'], basis=basis, action='add', flags='fieldcheck|' + precision +
                 ('|check' if r['decision'] == 'check' else ''), radius_m=str(radius),
                 review_id='shvenue-' + r['no'], review_file='|'.join(files),
                 second_url='|'.join(dict.fromkeys(links)))
    entry['id'] = addition_id(entry)
    validate(entry)
    return entry


def audit(write=False, sww=None, history=None, boundaries=None, pbf=None, pages=None):
    for name, fingerprint in INPUTS.items():
        expect(sha256((HERE / name).read_bytes()).hexdigest() == fingerprint, 'Changed ' + name)
    review = list(rows(HERE / 'review.csv'))
    cases = {r['no']: r for r in review}
    expect(len(cases) == len(review) == len({r['code'] or r['notice_name_sha256'] for r in review}) == 19
           and Counter(r['decision'] for r in review) == dict(add=7, check=10, hold=2), 'Review count')
    refs, regional = documents(cases, sww, history)
    shapes, tags = read_map(HERE / 'places.geojson', pbf)
    if boundaries:
        from sources.field.dec_city.audit import divisions
        cities = {r['city']: r for r in rows(ROOT / 'sources/cn/disclosures.csv')}
        area = divisions(cities, boundaries, False)[CITY][0]
    previous = {r['id']: r for r in stops()}
    old = Nearby(previous)
    raw = {str(i): dict(r, country='CN', id=str(i)) for i, r in enumerate(rows(ROOT / 'data/inputs/world.csv.gz'))
           if r['country'] == 'CN' or r['geo_country'] == 'CN'}
    original = Nearby(raw)
    hosts = {p['id']: p for p in rows(ROOT / HOST)}
    host_index = {p['source_id']: p for p in hosts.values()}
    pending = {r['code'] for r in rows(ROOT / 'sources/field/dec_host/review.csv')
               if r['decision'] != 'hold'}
    expect(not pending.intersection(r['code'] for r in review), 'Repeated regional ID')
    seen = second_pass(shapes, tags, refs, previous, pages)
    checks, outputs, evidence = [], [], []
    for key, r in cases.items():
        site, b = r['site'], r['brand']
        poly = shapes[site]
        t = tags[site]
        expect(poly.geom_type == 'Polygon' and t['name'] == r['site_name']
               and any(r['site_token'] in v for v in t.values()), 'Host ' + key)
        if boundaries:
            expect(area.contains(poly), 'Shanghai boundary ' + key)
        if r['exact_door']:
            addr = t['addr:street'] + t['addr:housenumber'].removesuffix('号') + '号'
            expect(addr == r['exact_door'] and addr in r['address'], 'Door ' + key)
        seen.add(site)
        streets, names = r['roads'].split('|'), r['road_names'].split('|')
        gaps = []
        for road, name in zip(streets, names, strict=True):
            seen.add(road)
            gap = geometry_gap(poly, shapes[road])
            expect('highway' in tags[road] and name in tags[road].values()
                   and name in r['address'] and gap < 45, 'Street ' + key)
            gaps.append(f'{gap:.2f}')
        if key == '5421':
            side = 'way/1213091944'
            seen.add(side)
            expect(tags[side]['name'] == '枣庄路' and geometry_gap(poly, shapes[side]) < 18, 'Jinyang')
        center = dict(lat=f'{poly.centroid.y:.7f}', lon=f'{poly.centroid.x:.7f}')
        anchor = point(center)
        expect(poly.contains(anchor), 'Centroid ' + key)
        radius = math.ceil(max(meters(anchor, Point(v)) for v in poly.exterior.coords))
        precision = 'building' if t.get('building') not in (None, 'no') else 'block'
        peer, distance = old.nearest(b, center)
        prior, distance_raw = original.nearest(b, center)
        shared, host_gap, grid, uid = '', '', '', ''
        if b == 'kfc':
            near = min(meters(point(p), anchor) for p in hosts.values())
            grid_gap = meters(point(regional[r['code']]), anchor)
            expect(near > 600 and grid_gap < 1211, 'New KFC neighbour ' + key)
            host_gap, grid = f'{near:.2f}', f'{grid_gap:.2f}'
        elif site in host_index:
            k = host_index[site]
            expect(point(k).equals(anchor), 'Shared location ' + key)
            shared = k['id']
        if r['decision'] != 'hold':
            expect(0 < radius <= 240 and distance > 600 and distance_raw > 600
                   and all(meters(point(p), anchor) > 600 for p in outputs if p['brand'] == b),
                   'Location quality ' + key)
            item = addition(r, center, radius, precision, refs)
            uid = item['id']
            expect(uid not in previous and uid not in hosts, 'Duplicate ID ' + key)
            outputs.append(item)
            if b == 'mcd':
                evidence.append(dict(id=uid, case=key, city=CITY, notice_page=r['notice_page'],
                                     notice_row=r['notice_row'], notice_name_sha256=r['notice_name_sha256']))
        checks.append(dict(no=key, decision=r['decision'], brand=b, id=uid, site=site, **center,
                           precision=precision, radius_m=radius, road_gap_m='|'.join(gaps),
                           nearest_id=peer, nearest_m=f'{distance:.2f}', raw_source=raw[prior]['source'],
                           raw_id=raw[prior]['source_id'], raw_m=f'{distance_raw:.2f}',
                           host_kfc_gap_m=host_gap, grid_m=grid, same_site_kfc=shared))
    expect(seen == shapes.keys() and len(seen) == 42, 'Map inventory')
    expect(len({r['id'] for r in outputs}) == len({r['source_id'] for r in outputs}) == 17,
           'Duplicate new Shanghai ID or footprint')
    expect(Counter(r['brand'] for r in outputs) == dict(mcd=12, kfc=5)
           and {r['no'] for r in checks if r['same_site_kfc']} == {'3332', '13084', '16232'},
           'Shanghai additions')
    for name, data in [('checks', checks), ('evidence', evidence), ('extra', sorted(outputs, key=lambda p: p['id']))]:
        deliver(HERE / (name + '.csv'), csv_bytes(EXTRA if name == 'extra' else list(data[0]), data), write)
    print('Shanghai: 19 cases, 17 additions, 3 shared with the commercial site batch.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    for name in ('sww', 'history', 'boundaries', 'pbf', 'pages'):
        parser.add_argument('--' + name, type=Path)
    audit(**vars(parser.parse_args()))
