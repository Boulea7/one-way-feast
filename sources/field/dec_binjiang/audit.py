"""Replay 16 mainland cases and three additions against v1.8.1, entirely offline."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess
import sys

from scipy.spatial import cKDTree
from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn.disclosures import Directory, url
from sources.cnroad.audit import accepted_name_hashes, point
from sources.field.base181 import stops
from sources.field.dec_recheck.audit import GIFT, LIST, PAY, STORE, geometry_gap, meters, rows
from tools.extra import csv_bytes, deliver
from tools.field_sources import xyz
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import distance, expect

FOLDER = 'sources/field/dec_binjiang/'
KEYS = ('id', 'case', 'city', 'notice_page', 'notice_row', 'notice_name_sha256')
INPUTS = {
    'citations.csv': '6d827d32e9338d39c6548e9c5f7297666a2d6afbde38e6feae06958ea06ae8d5',
    'documents.csv': '1d111bf6b5fdfec12d8338718c52bcbf5f81d2dc6143b1e93051f8a061927e36',
    'exclusions.csv': '946f3b7789979b0697f989a36ad2a8e8f56e842c30903831427d049ee9497eca',
    'government-files.csv': 'bf00c13d8db1831334b968a0e0d9de555d3c06b8ff3eae4743725cf9ed38fc16',
    'places.geojson': '80820e512ede6347d1ce383358396c386585f1b1621bbc712ba4c280e8fb03dd',
    'review.csv': 'd10857c963b3d8f00ae0b6d6e2c79a985827a4f2c18dbc748116c2af8b501437',
    'sites.ql': 'da802136a30e8c3925f73ad5dea9833eb41ee8404cb4221a3fb4fec50de2fe35',
}
BOUNDARY = {'杭州市': 'r3221112@112', '重庆市': 'r913069@217', '南京市': 'r2131524@123'}
# Scanned rows: page and serial, address fragments, host, streets, local aliases.
SELECTED = {
    'MCD-XINDUHUI': ('16:121', '江陵路336号 鑫都汇 2幢101-1室', '鑫都汇大厦',
                     '江陵路 滨康路', '鑫都汇 鑫都匯 Xinduhui 江陵路336'),
    'MCD-JINSHENG': ('30:374', '东冠路611号 9幢一层102号', '金盛嘉悦广场',
                     '东冠路', '金盛嘉悦 金盛嘉悅 Jinsheng 美博 东冠路611 DongguanRoad611'),
    'HZ1120': ('31:395', '滨盛路3867号 宝龙城3幢201-7/201-46室', 'Powerlong滨江宝龙城',
               '火炬大道 滨盛路', '宝龙 寶龍 Baolong Powerlong 3867'),
}
TOKENS = {'MCD-XINGYAO': '江陵路1916号 三号楼', 'MCD-XINDUHUI': '滨康路 江陵路 鑫都汇 101-1',
          'MCD-JINSHENG': '东冠路611号 金盛嘉悦广场', 'MCD-TIANYU': '东信大道1226号'}


def digest(text):
    return sha256(text.encode()).hexdigest()


def government(cases, refs, pdf):
    manifest = {r['file']: r for r in rows(HERE / 'government-files.csv')}
    for key, r in refs.items():
        if r['document']:
            item = manifest[r['document']]
            page = cases[key]['source_location'].split(':')[0]
            expect(item['sha256'] == r['sha256'] and r['url'] == item['url'] + '#page=' + page,
                   'PDF reference ' + key)
        else:
            expect(key in ('CHQ275', 'CHQ294') and r['url'].startswith('https://scjgj.cq.gov.cn/'),
                   'Permit reference ' + key)
    for key, (serial, tokens, *_) in SELECTED.items():
        c = cases[key]
        expect(refs[key]['document'] == 'hangzhou-bj-2024.pdf' and c['source_location'] == serial
               and all(v in c['address'] for v in tokens.split()), 'Scanned record ' + key)
    if not pdf:
        return
    for name, item in manifest.items():
        blob = (pdf / name).read_bytes()
        expect(len(blob) == int(item['bytes']) and sha256(blob).hexdigest() == item['sha256'], name)
    # Binjiang is a scan. Validate the original bytes above and read its rows visually.
    for name, page, tokens in [
        ('nanjing-wanhui', '2', '8-L112-113 2026-05-28 14 15 万汇城'),
        ('nanjing-wanhui', '21', '8-L112-113 237 万汇城'),
        ('nanjing-819', '165', '侨悦路 819 820 2025/9/5'),
        ('nanjing-511', '104', '侨悦路 511 2025/9/5'),
        ('hangzhou-312', '27', '东信大道1188号 领界大厦分店 312'),
    ]:
        data = subprocess.check_output(['pdftotext', '-f', page, '-l', page, '-layout',
                                        str(pdf / (name + '.pdf')), '-'])
        text = ''.join(data.decode().split())
        expect(all(v in text for v in tokens.split()), name + ' page ' + page)


def mcd_records(cases, refs, notices, mcd):
    index = list(rows(ROOT / 'sources/cn/notice-lookup.csv'))
    positions = {(r['city'], r['page'], r['row']): r for r in index}
    counts = Counter(r['name_sha256'] for r in index)
    cache = Directory(notices, False) if notices else None
    for key, c in cases.items():
        if c['brand'] != 'mcd':
            continue
        r = refs[key]
        page, row, name = r['notice_page'], r['notice_row'], digest(r['notice_name'])
        item = positions[c['city'], page, row]
        expect(name == r['notice_name_sha256'] == item['name_sha256'] and counts[name] == 1
               and item['link_codes'] == '1' and url(c['city'], int(page)) == r['secondary'],
               'Brand notice ' + key)
        if cache:
            found = cache.get(c['city'], int(page))['rows'][int(row)-1]
            expect(found[0] == name and found[2] == 1, 'Directory snapshot ' + key)
    docs = list(rows(HERE / 'documents.csv'))
    expect(len(docs) == len({(r['year'], r['row']) for r in docs}) == 8 and
           {(r['case'], r['year']) for r in docs} == {(k, y) for k in TOKENS for y in ('2022', '2023')},
           'Historical row coverage')
    if mcd:
        from sources.field.chinam.audit import table, CAMPAIGN
        sheets = {
            '2022': table(mcd / 'cn/card.html',
                          'b8b4b48d1e78c82d7232382fe90d38cc908f8d293c996f76e63d35de5f5e5baa', 4736),
            '2023': table(mcd / 'fields/chinam/campaign.html', CAMPAIGN, 5084),
        }
    for r in docs:
        key = r['case']
        match = not (key in SELECTED and r['year'] == '2022')
        expect(r['name_matches'] == str(int(match)) and refs[key]['other_urls'] == LIST + '|' + GIFT, key)
        if mcd:
            name, addr = sheets[r['year']][int(r['row'])]
            expect(digest(name + '\n' + addr) == r['sha256']
                   and (refs[key]['notice_name_sha256'] in accepted_name_hashes(name)) == match
                   and all(v in addr for v in TOKENS[key].split()), 'Historical row ' + key)


def kfc_records(cases, refs, bank, branches):
    regional = {r['id']: r for r in rows(ROOT / 'sources/regional/cn-kfc.csv')}
    for key, r in refs.items():
        if cases[key]['brand'] == 'kfc':
            item = regional[key]
            expect(key == r['code'] and item['decision'] == 'restaurant_name'
                   and item['name'] == r['regional_name'] and 'crs_unknown' in item['flags']
                   and r['secondary'].endswith('/kfc-' + key + '?lang=zh-hans'), 'Regional entry ' + key)
    mall = refs['HZ1120']
    expect(digest(mall['branch_address']) == mall['address_sha256']
           and '滨盛路3867号' in mall['branch_address'] and '二楼' in mall['regional_name']
           and mall['merchant_row'] == '246:73', 'Powerlong branch')
    twins = {k: v['decision'] for k, v in regional.items() if '滨江宝龙' in v['name']}
    expect(twins == {'HZ1120': 'restaurant_name', 'HZ8816': 'excluded'}
           and regional['HZ8816']['reason'] == 'coffee'
           and all(regional['HZ1120'][f] == regional['HZ8816'][f] for f in ('lat', 'lon')),
           'Shared cell includes a coffee outlet')
    if bank:
        data = (bank / 'address.js').read_bytes()
        expect(sha256(data).hexdigest() == 'fc21640f6323619cf4774a3d6c4c54ba7cc807bb6a721b0d179ede61798eec00',
               'Merchant archive')
        line = data.decode().splitlines()[245].strip()
        match = re.fullmatch(r'mendianMap\["杭州市"\] = (.*);', line)
        expect(match, 'Hangzhou merchant line')
        merchants = json.loads(match[1].replace(r'\B', 'B'))
        hits = [i for i, entry in enumerate(merchants, 1) if '滨江宝龙' in entry or '滨盛路3867' in entry]
        expect(hits == [73], 'Ambiguous Powerlong street or name')
        record = merchants[72]
        expect(digest(record) == mall['merchant_sha256'] and '滨江宝龙店' in record
               and '滨盛路3867号' in record, 'Merchant address')
    if branches:
        data = branches.read_bytes()
        expect(sha256(data).hexdigest() == 'cc449739b6b472f0b8a583fb06b2eb2791ccb3c3d6f74a862349268c2e04a376',
               'Branch archive')
        pages = json.loads(data)
        expect(set(pages) == {r['code'] for r in refs.values() if r['code']} | {'NJ2155', 'HZ1217'},
               'Branch coverage')
        for key, page in pages.items():
            text = page['streetAddress']
            expect(digest(text) == page['sha256'] and page['url'].endswith('/kfc-' + key), key)
            if key in refs:
                r = refs[key]
                expect(r['address_sha256'] == page['sha256'] and text.startswith(r['branch_address'])
                       and r['secondary'].split('?')[0] == page['url'], 'Branch street ' + key)
        expect('江畔都会上城' in pages['NJ2155']['streetAddress']
               and '世茂之西湖' in pages['HZ1217']['streetAddress'], 'Distinct neighbours')
    return regional


def geometry(cases, locations, boundaries):
    features = json.loads((HERE / 'places.geojson').read_bytes())['features']
    used = {key for r in cases.values() for key in [r['site'], *r['landmarks'].split('|')]}
    shapes = {f['id']: shape(f['geometry']) for f in features}
    meta = {f['id']: f['properties'] for f in features}
    expect(set(shapes) == used and len(features) == len(used) == 66
           and all(g.is_valid and not g.is_empty for g in shapes.values()), 'Map coverage')
    if locations:
        for name in {t['archive'] for t in meta.values()}:
            archive = json.loads((locations / name).read_bytes())
            items = {'way/' + str(e['id']): e for e in archive['elements']}
            for key, t in meta.items():
                if t['archive'] != name:
                    continue
                e = items[key]
                coords = [(p['lon'], p['lat']) for p in e['geometry']]
                g = shapes[key]
                expect(t == dict(as_of=archive['osm3s']['timestamp_osm_base'], archive=name, **e['tags'])
                       and coords == list(g.exterior.coords if g.geom_type == 'Polygon' else g.coords),
                       'Map snapshot ' + key)
    if boundaries:
        from sources.field.dec_city.audit import divisions
        cities = {r['city'] for r in rows(ROOT / 'sources/cn/disclosures.csv')}
        areas = divisions(cities, boundaries, False)
        expect(len(areas) == 314, 'Boundary count')
        for c in cases.values():
            matches = [(city, v[3]) for city, v in areas.items() if v[0].covers(shapes[c['site']])]
            expect(matches == [(c['city'], BOUNDARY[c['city']])], 'Boundary ' + c['case'])
    expect(shapes['way/171897005'].covers(shapes['way/539975335'])
           and meta['way/171897005']['name'] == '宝龙城市广场', 'Powerlong mall footprint')
    expect(shapes['way/535621389'].covers(shapes['way/626541581'])
           and '二期' in meta['way/626541581']['name'], 'Xingyao phase II')
    return shapes, meta


def change(c, r, ref, precision, radius):
    key = c['case']
    kfc = c['brand'] == 'kfc'
    sources = [FOLDER + f for f in ('review.csv', 'citations.csv', 'checks.csv', 'places.geojson')]
    links = [r['url'], STORE + c['site']] + [STORE + k for k in c['landmarks'].split('|')]
    if kfc:
        sources.append('sources/regional/cn-kfc.csv')
        links.append(PAY)
    else:
        sources.extend([FOLDER + 'documents.csv', 'sources/cn/notice-lookup.csv'])
        links.extend([LIST, GIFT])
    p = dict(brand=c['brand'], **ref, country='CN', city=c['city'], address=c['address'],
             name=('肯德基' if kfc else '麦当劳') + ' · ' + c['label'], source='osm', source_id=c['site'],
             url=r['secondary'], precision=precision,
             reason=c['reason'] + ('仅定位到建筑。' if precision == 'building' else '仅定位到地块。'),
             basis='区域编号 HZ1120、商户表、分店页、政府公示和地图' if kfc else '品牌公示、历史地址、政府公示和地图',
             action='add', flags='fieldcheck|' + precision + '|check', radius_m=str(radius),
             review_id='binjiang-' + key.lower(), review_file='|'.join(sources), second_url='|'.join(links))
    p['id'] = addition_id(p)
    validate(p)
    return p


def audit(write=False, mcd=None, notices=None, locations=None, boundaries=None, pdf=None,
          branches=None, bank=None):
    for name, expected in INPUTS.items():
        expect(sha256((HERE / name).read_bytes()).hexdigest() == expected, 'Changed input ' + name)
    cases = {r['case']: r for r in rows(HERE / 'review.csv')}
    refs = {r['case']: r for r in rows(HERE / 'citations.csv')}
    expect(cases.keys() == refs.keys() and len({c['site'] for c in cases.values()}) == 16
           and Counter(c['status'] for c in cases.values()) == dict(check=3, manual=6, hold=6, covered=1)
           and {k for k, c in cases.items() if c['status'] == 'check'} == SELECTED.keys(), 'Cases')
    government(cases, refs, pdf)
    mcd_records(cases, refs, notices, mcd)
    regional = kfc_records(cases, refs, bank, branches)
    shapes, meta = geometry(cases, locations, boundaries)
    centers = {}
    for key, c in cases.items():
        mid = shapes[c['site']].centroid
        centers[key] = dict(lat=f'{mid.y:.7f}', lon=f'{mid.x:.7f}')
    previous = stops()
    live = {p['id'] for p in previous}
    history = list(rows(ROOT / 'data/review.csv.gz'))
    indices = {}
    for source, records in [('live', previous), ('history', history)]:
        for b in ('mcd', 'kfc'):
            roster = [r for r in records if r['brand'] == b]
            indices[source, b] = roster, cKDTree(xyz(roster))
    checks, evidence, additions = [], [], []
    for key, c in cases.items():
        b, site, ref = c['brand'], c['site'], centers[key]
        g, t, center = shapes[site], meta[site], point(ref)
        is_area = g.geom_type == 'Polygon'
        radius = math.ceil(max(meters(center, Point(v)) for v in g.exterior.coords)) if is_area else ''
        precision = ('road' if not is_area else 'building' if 'building' in t else
                     'block' if t.get('landuse') in ('retail', 'commercial') else 'residential')
        roads = [k for k in c['landmarks'].split('|') if 'highway' in meta[k]
                 and geometry_gap(g, shapes[k]) < 90]
        streets = [meta[k]['name'] for k in roads]
        world, tree = indices['live', b]
        old, old_tree = indices['history', b]
        pos = xyz([ref])[0]
        nearest, second = [world[i] for i in tree.query(pos, k=2)[1]]
        past = old[old_tree.query(pos)[1]]
        orig = world[tree.query(xyz([past])[0])[1]]
        gap, offset = distance(ref, nearest)*1000, distance(ref, past)*1000
        expect(nearest['id'] == c['nearest'] and past['id'] == c['history'] and past['id'] not in live,
               'Nearest records ' + key)
        regional_m = distance(ref, regional[key])*1000 if b == 'kfc' else None
        batch, other = min((1000*distance(ref, centers[k]), k) for k, a in cases.items()
                           if k != key and a['brand'] == b)
        if c['status'] == 'covered':
            expect(nearest['id'] == 'm-aef559d677ecb' and g.covers(point(nearest)), 'Already present')
        if key in ('HZ2318', 'NJ2075'):
            parcel = 'way/606110913' if key == 'HZ2318' else 'way/1056380683'
            expect(shapes[parcel].covers(point(nearest)), 'Neighbour site ' + key)
        if key == 'HZ2271':
            expect('中贏國際' in past['address'], 'Different old branch')
        if key == 'MCD-XINDUHUI':
            expect('336' in past['address'] and 'Xinduhui' in past['address'], 'Historical English address')
        host = shapes['way/171897005'] if key == 'HZ1120' else g
        if key == 'HZ1120':
            expect(not past['address'] and '复兴路103号' in nearest['address']
                   and geometry_gap(point(past), host) > 280 and regional_m < 950, 'Powerlong duplicates')
        ident = ''
        if c['status'] in ('check', 'manual'):
            expect(precision in ('building', 'block') and g.contains(center) and 0 < radius <= 190
                   and roads and gap > (500 if b == 'mcd' else 600), 'Site threshold ' + key)
        if c['status'] == 'check':
            _, _, place, required, aliases = SELECTED[key]
            expect(place == t['name'] and set(required.split()) == set(streets)
                   and offset < 800 and past['country'] == 'CN' and past['reason'] == 'stale_or_undated',
                   'Site and historical evidence ' + key)
            for i in tree.query_ball_point(pos, 20 / 6371.0088):
                peer = world[i]
                text = ''.join((peer['name'] + peer['address']).casefold().split())
                expect(not any(v.casefold() in text for v in aliases.split()), 'Alias conflict ' + peer['id'])
            p = change(c, refs[key], ref, precision, radius)
            ident = p['id']
            expect(ident not in live and all(a['brand'] != b or distance(p, a) > .5 for a in additions),
                   'Repeated addition ' + key)
            additions.append(p)
            if b == 'mcd':
                item = {**c, **refs[key], 'id': ident}
                evidence.append({col: item[col] for col in KEYS})
        checks.append(dict(
            case=key, id=ident, site=site, site_name=t.get('name', ''), boundary=BOUNDARY[c['city']],
            precision=precision, **ref, radius_m=radius, nearest=nearest['id'], nearest_m=f'{gap:.2f}',
            nearest_address=nearest['address'], nearest_to_site_m=f'{geometry_gap(point(nearest), g):.2f}',
            second=second['id'], second_m=f'{distance(second, ref)*1000:.2f}',
            history=past['id'], history_address=past['address'], history_reason=past['reason'],
            history_m=f'{offset:.2f}', history_to_host_m=f'{geometry_gap(point(past), host):.2f}',
            old_nearest=orig['id'], old_gap_m=f'{distance(orig, past)*1000:.2f}',
            regional_m=f'{regional_m:.2f}' if b == 'kfc' else '', batch_peer=other, batch_m=f'{batch:.2f}',
            streets='|'.join(streets), road_ids='|'.join(roads),
            road_gaps_m='|'.join(f'{geometry_gap(g, shapes[k]):.2f}' for k in roads)))
    expect(len({p['id'] for p in additions}) == 3 and len(evidence) == 2, 'Output coverage')
    additions.sort(key=lambda p: p['id'])
    for name, keys, records in [('extra.csv', EXTRA, additions), ('evidence.csv', KEYS, evidence),
                                ('checks.csv', list(checks[0]), checks)]:
        deliver(HERE / name, csv_bytes(keys, records), write)
    print('16 cases, 3 additions, 6 manual, 6 held, 1 covered. Separate cancellation excluded.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    for key in ('mcd', 'notices', 'locations', 'boundaries', 'pdf', 'branches', 'bank'):
        parser.add_argument('--' + key, type=Path)
    audit(**vars(parser.parse_args()))
