"""Check the direct mainland OSM candidates against v1.8.1 and adjacent batches."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import math
from pathlib import Path
import re
import sys

from scipy.spatial import cKDTree
from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.cn.disclosures import Directory, url
from sources.cnroad.audit import accepted_name_hashes, point
from sources.field.base181 import stops
from sources.field.dec_gallery_m.audit import centre
from sources.field.dec_recheck.audit import STORE, geometry_gap, meters, rows
from sources.field.dec_sites.mapcheck import read_map
from sources.field.dec_sites.receipts import HISTORY, branch_page, digest, kfc_history, mcd_history
from tools.extra import csv_bytes, deliver
from tools.field_sources import xyz
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import distance, expect

INPUTS = {
    'review.csv': '08eeab0fcac298c1a7dfbbf47e7c093cc381a95867bfa8b86c1d63b3199de778',
    'documents.csv': '484c2b34e61726ce33d407c642ea0cd5a8193a57b0d0b35aaceba21999870bbb',
    'places.geojson': 'f3ab7415d358d9aef25407735bda41e8729b550ab2f9c8e6b1f88d3a074a33a3',
}
REGIONAL = 'sources/regional/cn-kfc.csv'
NOTICES = 'sources/cn/notice-lookup.csv'
EVIDENCE = 'id case city notice_page notice_row notice_name_sha256'.split()
ADDS = {'1', '2', '5', '6', '9', '16'}
TITLES = {'2': '北京马驹桥得来速餐厅', '4': '广州增城恒展江山时代得来速餐厅',
          '6': '长春重庆路活力城餐厅', '38': '北京善缘街(中关村5号)餐厅'}
TOKENS = {'2': '马驹桥镇新桥豪润广场北侧', '4': '朱村大道西88号', '5': '新乐从家具城西区一座',
          '6': '重庆路活力城', '9': '北五道街北方市场', '16': '大经路96号', '38': '海淀大街5号'}
# Rounded separations only. Coordinates in the route always come from OpenStreetMap.
BRANCH_M = {'SYA054': 30, 'GZH462': 24, 'GZ4182': 658, 'GAF003': 515,
            'GZ1195': 1088, 'GZ3243': 724, 'SHY180': 87, 'SY1113': 687}
LANDMARKS = {
    '1': [('天涯小镇游客服务中心', 130), ('三亚市天涯区天涯小学', 15)],
    '2': [('马驹桥新桥', 207), ('漷马路', 51)],
    '5': [('河滨南路', 8), ('乐从大道', 62)],
    '6': [('重庆路·活力城Mall', 0), ('重庆路', 28)],
    '9': [('北方市场', 33), ('五道街', 25), ('北方市场', 108)],
    '16': [('长春华联', 0), ('大经路', 13), ('亚泰富苑购物中心', 656)],
}


def registers(cases, notices):
    index = list(rows(ROOT / NOTICES))
    locations = {(r['city'], r['page'], r['row']): r for r in index}
    counts = Counter(r['name_sha256'] for r in index)
    cache = Directory(notices, False) if notices else None
    for k, title in TITLES.items():
        r = cases[k]
        pos = (r['city'], r['notice_page'], r['notice_row'])
        fingerprint = digest('麦当劳' + title)
        expect(locations[pos]['name_sha256'] == r['notice_name_sha256'] == fingerprint
               and locations[pos]['link_codes'] == '1' and counts[fingerprint] == 1,
               'Restaurant disclosure ' + k)
        if cache:
            record = cache.get(pos[0], int(pos[1]))['rows'][int(pos[2])-1]
            expect(record[0] == fingerprint and record[2] == 1, 'Directory row ' + k)
    regional = {r['id']: r for r in rows(ROOT / REGIONAL)}
    for k, city in [('1', 'Sanya'), ('5', 'Foshan'), ('9', 'Hulunbuir'), ('16', 'Changchun')]:
        r = cases[k]
        venue = regional[r['code']]
        stem = r['branch'].removeprefix('满洲里')
        expect(venue['city'] == city and venue['name'].endswith(stem + '餐厅')
               and venue['decision'] == 'restaurant_name', 'Regional restaurant ' + k)
        coffee = {p['id'] for p in regional.values() if p['city'] == city and
                  p['reason'] == 'coffee' and stem in p['name']}
        expect(coffee == {'5': {'GZ6827'}, '9': {'SY5809'}}.get(k, set())
               and coffee <= set(r['peer_codes'].split('|')), 'Coffee overlap ' + k)
    return regional


def documents(cases, shapes, archive, cmpay, yidian, pages):
    expect(bool(cmpay) == bool(yidian), 'Supply both merchant tables')
    history = mcd_history(archive) if archive else {}
    if cmpay:
        history.update(kfc_history(cmpay, yidian))
    docs = defaultdict(dict)
    for row in rows(HERE / 'documents.csv'):
        k, ref, link, fingerprint = (row[v] for v in ('case', 'ref', 'url', 'sha256'))
        r = cases[k]
        provider, _, code = ref.partition(':')
        expect(ref not in docs[k] and re.fullmatch('[0-9a-f]{64}', fingerprint), 'Receipt ' + ref)
        if provider == 'branch':
            expect(code in {r['code'], *r['peer_codes'].split('|')} and link.endswith('/kfc-' + code)
                   and (code == r['code']) == (BRANCH_M[code] < 100), 'Branch identity ' + code)
            if pages:
                path = pages / (code + '.html')
                expect(branch_page(path) == (link, fingerprint), 'Branch address ' + code)
                xy = re.findall(r'"latitude": ([.0-9]+), "longitude": ([.0-9]+)', path.read_text())
                expect(len(xy) == 1 and round(meters(shapes[r['source_id']],
                       Point(float(xy[0][1]), float(xy[0][0])))) == BRANCH_M[code],
                       'Branch location ' + code)
        else:
            expect(link == HISTORY[provider] and (provider == '23') == (k in TITLES),
                   'Register ' + ref)
            if archive and provider == '23' or cmpay and provider in ('cm', 'yd'):
                title, address, checksum = history[ref]
                expect(checksum == fingerprint and TOKENS[k] in address, 'History ' + ref)
                if provider == '23':
                    expect(r['notice_name_sha256'] in accepted_name_hashes(title), 'Name ' + k)
                else:
                    expect(title.removesuffix('餐厅') == r['branch'].removeprefix('满洲里'),
                           'Merchant name ' + k)
        docs[k][ref] = link
    expect(sum(map(len, docs.values())) == 17 and ADDS <= docs.keys(), 'Receipts')
    return docs


def peers(cases):
    """Compare accepted identities only. A held nomination is not a second restaurant."""
    others, names, codes = [], set(), set()
    for suffix in ('cross', 'szm', 'sites', 'planet', 'binjiang'):
        folder = HERE.parent / ('dec_' + suffix)
        batch = list(rows(folder / 'extra.csv'))
        others.extend(batch)
        if suffix != 'planet':
            names.update(r['notice_name_sha256'] for r in rows(folder / 'evidence.csv'))
        for r in batch:
            codes.update(re.findall(r'/kfc-([A-Z0-9]+)', r['url']))
        if suffix == 'sites':
            selected = {r['review_id'].removeprefix('site-') for r in batch}
            for r in rows(folder / 'review.csv'):
                if r['case'] in selected and r['code']:
                    codes.add(r['code'])
                if r['notice_name_sha256'] == cases['6']['notice_name_sha256']:
                    expect(r['decision'] == 'hold', 'Changchun was already counted')
        if suffix == 'cross':
            codes.update(r['document'] for r in rows(folder / 'review.csv') if r['action'] != 'hold')
            expect(sum(r['source_id'] == cases['48']['source_id'] for r in batch) == 1,
                   'Shenzhen handoff')
        if suffix == 'binjiang':
            codes.update(r['case'] for r in rows(folder / 'review.csv') if r['brand'] == 'kfc')
    entries = [cases[k] for k in ADDS]
    keys = {r['code'] or r['notice_name_sha256'] for r in entries}
    expect(len(keys) == len(ADDS) and '' not in keys and keys.isdisjoint(names | codes),
           'Duplicated merchant code or disclosure')
    return others


def addition(r, pos, geom, docs, regional):
    k, src, code = r['case'], r['source_id'], r['code']
    links = [STORE + v for v in [src, *r['sites'].split('|')]]
    links.extend(docs.values())
    if code:
        main = docs.get('branch:' + code, regional[code]['source'])
        basis = '区域编号 ' + code + '、' + r['basis']
    else:
        main = url(r['city'], int(r['notice_page']))
        basis = r['basis']
    files = ['sources/field/dec_direct/' + name for name in (*INPUTS, 'checks.csv')]
    files.append(REGIONAL if code else NOTICES)
    precision, radius = 'poi', ''
    if k == '2':
        precision = 'building'
        radius = str(math.ceil(max(meters(point(pos), Point(v)) for v in geom.exterior.coords)))
    p = dict(brand=r['brand'], country='CN', city=r['city'], address=r['address'], **pos,
             name=('肯德基' if code else '麦当劳') + ' · ' + r['branch'], source='osm', source_id=src,
             url=main, precision=precision, reason=r['reason'], basis=basis, action='add',
             flags=f'fieldcheck|{precision}|check', radius_m=radius, review_id='direct-' + k,
             review_file='|'.join(files), second_url='|'.join(v for v in links if v != main))
    p['id'] = addition_id(p)
    validate(p)
    return p


def audit(write=False, pbf=None, archive=None, cmpay=None, yidian=None, pages=None, notices=None):
    for name, fingerprint in INPUTS.items():
        expect(sha256((HERE / name).read_bytes()).hexdigest() == fingerprint, 'Changed ' + name)
    cases = {r['case']: r for r in rows(HERE / 'review.csv')}
    expect(len(cases) == len({r['source_id'] for r in cases.values()}) == 23 and
           all(r['decision'] == ('check' if k in ADDS else 'cross' if k == '48' else 'hold')
               for k, r in cases.items()), 'Decisions')
    shapes, tags = read_map(HERE / 'places.geojson', pbf)
    used = {i for r in cases.values() for i in [r['source_id'], *r['sites'].split('|')] if i}
    expect(used == shapes.keys(), 'Geographic coverage')
    regional = registers(cases, notices)
    docs = documents(cases, shapes, archive, cmpay, yidian, pages)
    others = peers(cases)
    old = stops()
    ids = {r['id'] for r in old}
    world = {b: [r for r in old if r['brand'] == b] for b in ('mcd', 'kfc')}
    trees = {b: cKDTree(xyz(group)) for b, group in world.items()}
    deferred = {r['ref'] for r in cases.values() if r['ref']}
    history = {r['id']: r for r in rows(ROOT / 'data/review.csv.gz') if r['id'] in deferred}
    expect(history.keys() == deferred and deferred.isdisjoint(ids), 'Prior deferrals')
    additions, evidence, checks = [], [], []
    for k, r in cases.items():
        src, b = r['source_id'], r['brand']
        g, t = shapes[src], tags[src]
        pos = centre(g) if src.startswith('way/') else dict(lat=f'{g.y:.7f}', lon=f'{g.x:.7f}')
        sites = [i for i in r['sites'].split('|') if i]
        gaps = [geometry_gap(point(pos), shapes[i]) for i in sites]
        _, indices = trees[b].query(xyz([pos])[0], k=2)
        near, second = (world[b][i] for i in indices)
        offset = ''
        if r['ref']:
            prior = history[r['ref']]
            gap = distance(pos, prior)*1000
            expect(prior['brand'] == b and round(gap) == {'2': 41, '5': 54, '10': 105}[k],
                   'Old coordinates ' + k)
            if k == '2':
                expect(prior['address'] == '马驹桥', 'Old address')
            offset = f'{gap:.2f}'
        ident = ''
        if k in ADDS:
            expect([(tags[i]['name'], round(v)) for i, v in zip(sites, gaps)] == LANDMARKS[k],
                   'Landmark identity or distance ' + k)
            if k == '2':
                expect(t['name'] == '麦当劳' and t['building'] == 'yes' and g.contains(point(pos)),
                       'Drive-through building')
            else:
                expect(t['name:en'] == ('KFC' if b == 'kfc' else "McDonald's")
                       and t['amenity'] == 'cafe' and 'check' == r['decision'], 'Brand point ' + k)
            if k in ('6', '16'):
                expect(shapes[sites[0]].contains(g) and 'building' in tags[sites[0]],
                       'Venue containment ' + k)
            if k == '6':
                expect(t['addr:street'] == tags[sites[1]]['name'], 'Chongqing Road')
            p = addition(r, pos, g, docs[k], regional)
            ident = p['id']
            expect(ident not in ids and distance(pos, near) > .8, 'Nearby station ' + k)
            expect(all(a['source_id'] != src and a['id'] != ident and
                       (a['brand'] != b or distance(a, p) > .5) for a in others + additions),
                   'Nearby batch addition ' + k)
            token = r['branch'].replace('满洲里', '').replace('得来速', '')
            expect(not any(token in a['address'] + a['name'] and distance(a, pos) < 20
                           for a in world[b]), 'Nearby branch name ' + k)
            additions.append(p)
            if b == 'mcd':
                evidence.append({v: ident if v == 'id' else r[v] for v in EVIDENCE})
        elif k == '11':
            expect(t['access'] == 'private' and all(shapes[j].contains(g) for j in sites),
                   'Restricted campus')
        elif k == '13':
            expect(shapes[sites[0]].contains(g) and tags[sites[1]]['branch'] == '亚运商业街餐厅'
                   and meters(shapes[sites[1]], point(near)) < .1, 'Existing Guangzhou branch')
        elif k == '38':
            expect(near['id'] == 'm-986cf3ccb02ec' and TOKENS[k] in near['address'],
                   'Haidian discrepancy')
        checks.append(dict(case=k, decision=r['decision'], id=ident, source_id=src, ref=r['ref'],
                           offset_m=offset, sites_m='|'.join(f'{v:.2f}' for v in gaps),
                           nearest=near['id'], nearest_m=f'{distance(pos, near)*1000:.2f}',
                           second=second['id'], second_m=f'{distance(pos, second)*1000:.2f}'))
    expect(len(additions) == 6 and len(evidence) == 2, 'Output counts')
    additions.sort(key=lambda r: r['id'])
    for file, values, columns in [('extra.csv', additions, EXTRA), ('evidence.csv', evidence, EVIDENCE),
                                  ('checks.csv', checks, list(checks[0]))]:
        deliver(HERE / file, csv_bytes(columns, values), write)
    print('23 mainland candidates, 6 additions (4 KFC, 2 McDonald’s), 16 holds, 1 cross-reference.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    for option in ('pbf', 'archive', 'cmpay', 'yidian', 'pages', 'notices'):
        parser.add_argument('--' + option, type=Path)
    audit(**vars(parser.parse_args()))
