"""Rebuild 28 McDonald's additions and one deferral against the fixed v1.9.1 register."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from subprocess import check_output
import sys
import unicodedata

from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.cn.disclosures import url
from sources.cnroad.audit import point
from sources.field.base191 import stops
from sources.field.dec_coffee.audit import INDEX_SHA, LOOKUP_SHA, PDFS, digest
from sources.field.dec_recheck.audit import GIFT, LIST, STORE, Nearby, geometry_gap, meters, rows
from sources.field.dec_shanghai.audit import INDEX, PAGES, PDF, grids, read_cells
from sources.field.dec_shvenues.audit import SWW
from sources.field.dec_sites.mapcheck import read_map
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import expect

HOME = 'sources/field/dec_counter/'
COFFEE = 'sources/field/dec_coffee/index.csv'
CARDS = 'sources/field/dec_shanghai/index.csv'
NOTICES = 'sources/cn/notice-lookup.csv'
HOSTS = 'sources/field/dec_host/checks.csv'
ATTACHMENT = 'https://officiaweb-afd.mcdonalds.com.cn/public/upload/attachment/2025/12/'
INPUTS = {
    'review.csv': 'bd25acf9d5121e6a9b22064c9dad25f39d6daa7d4c20955b7203d6d6eb81c6a7',
    'places.geojson': '959b02732de4b4c63ba959c3fbbf4f2f96040bacf09c71addedde667a6096d6b',
    'documents.csv': '52b21665c9e487c379e2e4382baf68be2393d4557ab02a50566bc6568b3c7282',
}
SNAPSHOTS = {
    'shBk23': '4ecf5b5041416fa4b1006d8321efbc0b3f32beeb201d9d5362049ce82d689c32',
    'shBk': '114dc16558ac7574deb9b52180b39299184582a72ed52fefa7af32861aea7deb',
    'mh09': 'ec40ab9bfdd94994c12074e98c328660b9d5e14ae9e56b026ebdbeadcb3f564c',
    'mhJul': '98451c332680a70468e4d737ad6d0da8dce73864d584c1110c288f4237c59615',
}
# Extra shapes for explicit containment, trade names and nearby old points.
CONTEXT = {
    '899': ['way/1425709991', 'node/11422547369'],
    '1077': ['node/4531252079', 'way/792969111'],
    '1196': ['node/1993253316'],
    '438': ['node/14039100756', 'way/1362280352'],
    '1285': ['way/792401427'],
    '1136': ['way/639324920'],
    '411': ['way/1578399641', 'way/1578399642'],
    '1055': ['way/533115394'],
    '1181': ['way/1427894011'],
}


def public_rows(folder):
    """Optional raw HTML comparison. Skip all individual contact/identity fields."""
    from bs4 import BeautifulSoup

    result = {}
    for name, checksum in SNAPSHOTS.items():
        data = (folder / (name + '.html')).read_bytes()
        expect(sha256(data).hexdigest() == checksum, name)
        for tr in BeautifulSoup(data.decode(), 'html.parser').select('tr'):
            cells = [c.get_text(strip=True) for c in tr.select('td')]
            if name.startswith('mh'):
                if len(cells) > 9 and cells[9] in ('JY23501010023387', 'JY23501010022431'):
                    key = 'permit', cells[9]
                    shop = '1F1029' if name == 'mh09' else '1015'
                    expect('乌龙江南大道69号' in cells[8] and shop in cells[8], 'Minhou premises')
                    result[key] = digest('|'.join(cells[i] for i in (0, 1, 6, 8, 9)))
            elif cells and '麦当劳' in tr.get_text():
                values = [re.sub(r'\s+', '', unicodedata.normalize('NFKC', s)) for s in cells]
                key = ('2023' if name == 'shBk23' else '2024'), values[0]
                expect(key not in result, 'Breakfast row')
                result[key] = digest('|'.join(values))
    return result


def card_rows(path):
    data = path.read_bytes()
    expect(sha256(data).hexdigest() == PDF, 'Shanghai card register')
    pages = check_output(['pdftotext', '-enc', 'UTF-8', '-bbox', str(path.resolve()), '-'])
    html, grid = pages.decode().split('<page'), grids(data)
    return {number: (str(pg), title, address) for pg in (43, 116, 117, 260, 344, 346)
            for number, _, title, _, address, _ in read_cells(html[pg], grid[pg-1])}


def documents(cases, html, history, sww):
    snapshot = public_rows(html) if html else {}
    original = card_rows(sww) if sww else {}
    cards = {r['no']: r for r in rows(ROOT / CARDS)}
    tables = {}
    if history:
        from sources.field.chinam.audit import table
        for year, (file, signature) in PAGES.items():
            tables[year] = table(history / file, signature, 4736 if year == '22' else 5084)
    refs = defaultdict(dict)
    for doc in rows(HERE / 'documents.csv'):
        key, source, n = doc['case'], doc['register'], doc['ordinal']
        r, fp = cases[key], doc['row_sha256']
        expect(doc['url'].startswith('https://') and doc['note'] and (source, n) not in refs[key],
               'Document ' + key)
        if source in ('22', '23'):
            expect(doc['url'] == (GIFT if source == '22' else LIST), 'Campaign URL')
            if key != 'mh':
                expect(fp == digest(r['branch'] + '\n' + r['address']), 'Historical address ' + key)
            if history:
                title, street = tables[source][int(n)]
                expect(fp == digest(title + '\n' + street), 'Historical name and address ' + n)
                if key == 'mh':
                    expect(('79号' in street and '得来速' in title) if n == '776' else
                           ('69号' in street and '1029' in street and '高新区万达广场' in title),
                           'Minhou campaign ' + n)
        elif source in ('card', 'tenant'):
            expect(doc['url'] == SWW + doc['page'], 'Shanghai PDF page')
            if source == 'card':
                p = cards[n]
                expect(p['brand'] == 'mcd' and p['page'] == doc['page'] and p['address_sha256'] == fp,
                       'Card entry ' + n)
                if n == '15784':
                    expect(p['notice_name_sha256'] == r['notice_name_sha256'], 'Jinhui notice')
            if sww:
                page, title, address = original[n]
                expect(page == doc['page'], 'Merchant page')
                if source == 'card':
                    term = r['address'].removesuffix('麦当劳餐厅')
                    expect(digest(title) == p['name_sha256'] and digest(address) == fp
                           and term in address, 'Merchant address ' + n)
                else:
                    expect(doc['note'].split('，')[1] in address, 'Other tenant ' + n)
        elif source in ('2023', '2024', 'permit'):
            expect(re.fullmatch('[0-9a-f]{64}', fp) and (not html or snapshot[source, n] == fp),
                   'Government list ' + n)
        else:
            expect(source == 'site' and not fp, 'Unknown document')
        refs[key][source, n] = doc['url']
    expect(sum(map(len, refs.values())) == 29, 'Documents')
    return refs


def crosswalk(cases, refs):
    notices = {(s['city'], s['page'], s['row']): s for s in rows(ROOT / NOTICES)}
    names = {(r['city'], r['name_sha256']) for r in notices.values()}
    groups = defaultdict(list)
    for row in rows(ROOT / COFFEE):
        groups[row['group']].append(row)
    peers = [
        ('24.61', '1183', '上海汉中路隆宇餐厅', '恒丰路299号隆宇国际商务广场101室的L101和L102号、201室L201和202号'),
        ('1285', '1246', '上海徐汇绿地缤纷城餐厅', '东安路562号绿地缤纷城B1-W126(靠近龙华中路地铁7号口)'),
        ('1301', '1390', '上海浦东张江凯瑞大厦餐厅', '环科路669号，荣科路118号一层，105室加106室'),
        ('1238', '1232', '上海天潼路地铁站餐厅', '天潼路567号B1-13'),
        ('438', '435', '佛山乐从裕和路金海文化创意中心餐厅', '乐从镇裕和路142号金海文化创意中心麦当劳餐厅'),
    ]
    for key, other, title, address in peers:
        peer = groups[other][0]
        expect(peer['city'] == cases[key]['city'] and peer['status'] == 'linked'
               and peer['query_sha256'] != cases[key]['notice_name_sha256']
               and peer['name_sha256'] == digest(title) and peer['address_sha256'] == digest(address),
               'Separate listing ' + other)
    for k, r in cases.items():
        city, branch = r['city'], r['branch']
        h = digest('麦当劳' + branch)
        if r['notice_kind'] != 'exact':
            expect((city, h) not in names, 'Unexpected notice ' + k)
            if k == 'mh':
                expect(r['notice_kind'] == 'none' and not r['notice_name_sha256'], 'Minhou gap')
                continue
            expect(k == '24.61' and r['notice_kind'] == 'alias', 'Alias')
            h = digest('麦当劳上海静安国际中心餐厅')
        record = notices[city, r['notice_page'], r['notice_row']]
        expect(h == r['notice_name_sha256'] == record['name_sha256'] and record['link_codes'] == '1',
               'Notice ' + k)
        if k.isdecimal():
            sites = groups[k]
            locations = ['.'.join(s[f] for f in ('batch', 'page', 'row')) for s in sites]
            expect(locations and '|'.join(locations) == r['coffee_refs'], 'McCafé pages ' + k)
            for s in sites:
                expect(s['status'] == 'linked' and s['city'] == city and s['query_sha256'] == h
                       and s['name_sha256'] == digest(branch)
                       and s['address_sha256'] == digest(r['address'])
                       and all(s[j] == r[j] for j in ('notice_page', 'notice_row')), 'McCafé ' + k)
                link = ATTACHMENT + PDFS[int(s['batch'])][0] + '#page=' + s['page']
                refs[k]['coffee', s['batch']] = link
        refs[k]['notice', k] = url(city, int(r['notice_page']))


def context(cases, shapes, tags, previous, times):
    def host(key):
        return shapes[cases[key]['site']]

    for uid, labels in [('m-e77536311127b', ('恒丰路', '299')), ('add-f4285170fd3f2', ('东安路562号',)),
                        ('m-7c3e231cb0796', ('凯瑞大厦',)), ('m-f7f66e19be440', ('天潼路地铁站',))]:
        expect(all(word in previous[uid]['address'] for word in labels), 'Old address ' + uid)
    for key, area in [('899', 'way/1425709991'), ('1285', 'way/792401427'), ('1136', 'way/639324920')]:
        expect(shapes[area].contains(host(key)), 'Nested building ' + key)
    expect(tags['way/1425709991']['addr:street'] == '东坡街'
           and tags['way/1425709991']['addr:housenumber'] == '3'
           and tags[cases['1285']['site']]['addr:street'] == '中山南二路'
           and tags[cases['1285']['site']]['addr:housenumber'] == '699', 'Alternate street labels')
    for key in ('1295', '1196', '1347', '1181'):
        t = tags[cases[key]['site']]
        door = t['addr:street'] + t['addr:housenumber'].removesuffix('号') + '号'
        expect(door in cases[key]['address'], 'Exact door ' + key)
    for i, house in zip(CONTEXT['411'], ['20栋', '19栋'], strict=True):
        expect(host('411').contains(shapes[i]) and tags[i]['name'] == house
               and tags[i]['addr:housename'] == cases['411']['host'], 'Foshan buildings')
    park = shapes['way/533115394']
    expect(park.touches(host('1055')) and park.centroid.x < host('1055').centroid.x
           < shapes['way/792112551'].centroid.x
           and host('1055').centroid.y < shapes['way/449066374'].centroid.y, 'Suzhou directions')
    for key, station in [('899', 'm-6cd889aac4457'), ('1077', 'm-d60bee8a5e7c6'),
                         ('1196', 'm-60aaf4eb78341'), ('438', 'm-468a26603f611')]:
        node = next(i for i in CONTEXT[key] if i.startswith('node/'))
        pin = shapes[node]
        expect(tags[node]['name'] == '麦当劳' and meters(pin, point(previous[station])) < .03
               and geometry_gap(host(key), pin) > 310, 'Prior McDonald’s ' + key)
        if key in ('899', '1077'):
            expect(times[node] < '2024', 'Prior point date ' + key)
        if key == '438':
            expect(shapes['way/1362280352'].contains(pin), 'Xinrui Plaza')
        if key == '1077':
            expect(geometry_gap(shapes['way/792969111'], pin) < 7, 'Gupeng Shopping Centre')
    other = previous['m-7920a78e541ed']
    expect(other['address'] == '浦东南路' and geometry_gap(shapes['way/1427894011'], point(other)) < 8
           and 325 < meters(host('1181').centroid, point(other)) < 327, 'Unresolved Shanghai point')


def addition(r, center, radius, precision, refs, objects):
    key = r['case']
    files = [HOME + name for name in (*INPUTS, 'checks.csv')]
    if key == 'mh':
        primary, basis = ('permit', 'JY23501010023387'), '闽侯食品经营许可、两份品牌名单和商场更名资料'
    elif key == '24.61':
        primary, basis = ('2024', '61'), '上海早餐项目、同址商户和地图'
    else:
        primary = 'notice', key
        basis = ('品牌公示、上海早餐项目、外卡和地图' if key == '23.107'
                 else '品牌公示、麦咖啡活动表和地图')
        files.append(HOME + 'evidence.csv')
    if r['notice_kind'] != 'none':
        files.append(NOTICES)
    if r['coffee_refs']:
        files.append(COFFEE)
    if any(source == 'card' for source, _ in refs):
        files.append(CARDS)
    if key in ('mh', '899'):
        files.append(HOSTS)
    links = [STORE + i for i in objects] + [u for n, u in refs.items() if n != primary]
    entry = dict(brand='mcd', country='CN', city=r['city'], address=r['address'], **center,
                 name='麦当劳 · ' + r['branch'].removesuffix('餐厅'), source='osm', source_id=r['site'],
                 url=refs[primary], precision=precision, reason=r['reason'], basis=basis, action='add',
                 flags='fieldcheck|' + precision + ('|check' if r['decision'] == 'check' else ''),
                 radius_m=str(radius), review_id='counter-' + key, review_file='|'.join(files),
                 second_url='|'.join(dict.fromkeys(links)))
    entry['id'] = addition_id(entry)
    validate(entry)
    return entry


def audit(write=False, html=None, history=None, sww=None, pbf=None):
    for path, checksum in {**{HOME + k: v for k, v in INPUTS.items()},
                           COFFEE: INDEX_SHA, CARDS: INDEX, NOTICES: LOOKUP_SHA}.items():
        expect(sha256((ROOT / path).read_bytes()).hexdigest() == checksum, 'Changed ' + path)
    raw = list(rows(HERE / 'review.csv'))
    cases = {r['case']: r for r in raw}
    expect(len(cases) == len(raw) == len({r['site'] for r in raw}) == 29
           and Counter(r['decision'] for r in raw) == dict(add=3, check=25, hold=1)
           and cases['1181']['decision'] == 'hold', 'Review inventory')
    refs = documents(cases, html, history, sww)
    crosswalk(cases, refs)
    shapes, tags = read_map(HERE / 'places.geojson', pbf)
    times = {f['id']: f['properties']['time'] for f in json.loads(
        (HERE / 'places.geojson').read_text())['features']}
    previous = {p['id']: p for p in stops()}
    nearby = Nearby(previous)
    context(cases, shapes, tags, previous, times)
    hosts = {p['code']: p for p in rows(ROOT / HOSTS)}
    checks, evidence, output, used = [], [], [], set()
    for key, r in cases.items():
        site = r['site']
        poly, t = shapes[site], tags[site]
        expect(poly.geom_type == 'Polygon' and t['name'] == r['host'], 'Site ' + key)
        precision = 'building' if t.get('building') not in (None, 'no') else 'block'
        center = dict(lat=f'{poly.centroid.y:.7f}', lon=f'{poly.centroid.x:.7f}')
        pin = point(center)
        expect(poly.contains(pin), 'Centroid ' + key)
        radius = math.ceil(max(meters(pin, Point(xy)) for xy in poly.exterior.coords))
        peer, gap = nearby.nearest('mcd', center)
        same, distance = nearby.nearest('kfc', center)
        shared = same if distance == 0 else ''
        if key in ('899', 'mh'):
            record = hosts['SZ2040' if key == '899' else 'FZ1003']
            expect(record['id'] == shared and record['site'] == site, 'Same host ' + key)
        else:
            expect(not shared, 'Unexpected shared host ' + key)
        objects = [site, *CONTEXT.get(key, [])]
        gaps = []
        roads = r['roads'].split('|') if r['roads'] else []
        names = r['road_names'].split('|') if r['road_names'] else []
        for road, name in zip(roads, names, strict=True):
            expect(shapes[road].geom_type == 'LineString' and tags[road]['name'] == name
                   and tags[road].get('highway'), 'Road ' + key)
            objects.append(road)
            gaps.append(geometry_gap(poly, shapes[road]))
        used.update(objects)
        expect((gaps and min(gaps) < 75) or key == 'mh', 'Road gap ' + key)
        if radius > 240:
            expect(key in ('635', '921', '1075') and r['decision'] == 'check' and gap > 1700
                   and any(src == '23' for src, _ in refs[key]), 'Large footprint ' + key)
        uid = ''
        if r['decision'] != 'hold':
            entry = addition(r, center, radius, precision, refs[key], objects)
            uid = entry['id']
            expect(uid not in previous and gap > 420 and 0 < radius <= 260, 'Prior station ' + key)
            output.append(entry)
            if r['notice_kind'] == 'exact':
                evidence.append(dict(id=uid, **{f: r[f] for f in (
                    'case', 'city', 'notice_page', 'notice_row', 'notice_name_sha256')}))
        checks.append(dict(case=key, decision=r['decision'], id=uid, site=site, **center,
                           precision=precision, radius_m=radius, nearest_mcd=peer,
                           nearest_mcd_m=f'{gap:.2f}', same_site_kfc=shared,
                           road_gap_m='|'.join(f'{g:.2f}' for g in gaps)))
    expect(used == shapes.keys() and len(used) == 77, 'Map inventory')
    expect(len(output) == len({r['id'] for r in output}) == len({point(r).wkb for r in output}) == 28
           and Counter(r['precision'] for r in output) == dict(building=11, block=17)
           and len(evidence) == len({r['notice_name_sha256'] for r in evidence}) == 26, 'Output')
    for name, records in [('checks.csv', checks), ('evidence.csv', evidence)]:
        deliver(HERE / name, csv_bytes(list(records[0]), records), write)
    deliver(HERE / 'extra.csv', csv_bytes(EXTRA, sorted(output, key=lambda r: r['id'])), write)
    print('McDonald’s China: 28 additions (25 flagged), 1 held, 26 exact disclosure links.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    for option in ('html', 'history', 'sww', 'pbf'):
        parser.add_argument('--' + option, type=Path)
    audit(**vars(parser.parse_args()))
