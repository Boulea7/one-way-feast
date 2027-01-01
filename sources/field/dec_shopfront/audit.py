"""Replay the 26 KFC address decisions against the frozen v1.9.1 stops."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.cnroad.audit import point
from sources.field.base191 import stops
from sources.field.dec_host.audit import check_page
from sources.field.dec_recheck.audit import Nearby, STORE, geometry_gap, meters, rows
from sources.field.dec_sites.mapcheck import read_map
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import expect

INPUTS = {
    'review.csv': '059ab5ea3e88e79679683ad6f0c753f11219125e8313c0bf45229f2c53dd93bc',
    'evidence.csv': 'f816921dfedd3941fc72ec76157cb6f38fd9b050fb1d342bb1a8183fbd443b85',
    'places.geojson': '4b53258aa00e0b1f9bb31c2874e5173cf823a8f03ef2a7ef45570e3c0ff53170',
}
REGIONAL = 'sources/regional/cn-kfc.csv'
BANK = 'sources/field/dec_bank/screen.csv'
CARDS = 'sources/field/dec_shanghai/index.csv'
HISTORY = 'data/review.csv.gz'
PAST = {'SHA237': 'k-8aa1c201bcdf4', 'HZ1017': 'k-e1370729c145a'}
CITIES = {'Shanghai': '上海市', 'Guangzhou': '广州市', 'Zhongshan': '中山市',
          'Shenzhen': '深圳市', 'Hangzhou': '杭州市', 'Fuzhou': '福州市'}
# Neighbour checks only. No automatic deductions from proximity.
NEIGHBOURS = {
    'SH1180': '银城路66号', 'SHA497': '共和新路1968号', 'SHA128': '清河路6-8号',
    'SZ1106': '9028号益田假日广场', 'HZ2003': '环站东路与鸿泰路', 'HZ1218': '晴川街',
}


def evidence(cases):
    bank = {(r['page'] + ':' + r['ordinal']): r for r in rows(ROOT / BANK)
            if r['city'] == 'Shanghai'}
    cards = {r['no']: r for r in rows(ROOT / CARDS)}
    links = defaultdict(list)
    docs = list(rows(HERE / 'evidence.csv'))
    expect(Counter(d['source'] for d in docs) == dict(sww=14, spdb=15, venue=2, breakfast=3,
                                                     context=24, missing=1), 'Supporting sources')
    seen = set()
    for d in docs:
        k, code, src, ref = (d[key] for key in ('case', 'code', 'source', 'ref'))
        r = cases[k]
        url = urlsplit(d['url'])
        expect(r['code'] == code and url.scheme == 'https' and url.hostname and d['note']
               and (k, src, ref) not in seen, 'Evidence ' + code)
        seen.add((k, src, ref))
        if src == 'spdb':
            b = bank[ref]
            expect(url.hostname == 'ccc.spdb.com.cn' and b['regional_id'] == code
                   and b['street_no'] in r['address'] and (b['street_no'] or code == 'SH1196'),
                   'Bank entry ' + code)
        elif src == 'sww':
            merchant = cards[ref]
            expect(url.hostname == 'sww.sh.gov.cn' and url.fragment == 'page=' + merchant['page']
                   and merchant['brand'] == ('mcd' if ref == '15784' else 'kfc')
                   and (merchant['code'] == code or (code, ref) in {
                       ('SHA128', '13493'), ('SHA128', '13489'),
                       ('SH1173', '15903'), ('SH1173', '15784')}), 'Shanghai entry ' + ref)
        elif src == 'venue':
            expect(url.hostname == 'sww.sh.gov.cn' and ref not in cards
                   and (code, ref, url.fragment) in {('SH1196', '11526', 'page=251'),
                                                     ('SH1173', '15875', 'page=346')},
                   'Venue entry ' + code)
        elif src == 'breakfast':
            expect(url.hostname == 'sww.sh.gov.cn' and ref[:4] in url.path
                   and re.fullmatch('[0-9a-f]{64}', d['row_sha256']), 'Breakfast list ' + code)
        elif src == 'missing':
            expect(code == 'GZ3121' and ref == '404' and url.path.endswith('/kfc-' + code),
                   'Unavailable page')
        links[k].append(d['url'])
    expect(links.keys() == cases.keys(), 'Missing evidence')
    return links


def address_tokens(text):
    """Door, unit and floor identifiers, preserving suffixes such as 102b."""
    return Counter(re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*', text.lower()))


def check_address(r, pages, poly):
    # check_page replays dec_sites.receipts.branch_page, including its unmodified
    # streetAddress hash. Only publish the reviewed address, never contact fields.
    check_page(r, pages, poly)
    code = r['code']
    expect(unquote(r['url']).endswith('/' + r['city'][:-1] + '/kfc-' + code),
           'City in URL ' + code)
    if pages:
        page = (pages / (code + '.html')).read_text()
        street = re.search(r'"streetAddress"\s*:\s*("(?:\\.|[^"\\])*")', page)
        expect(street and address_tokens(r['address']) <= address_tokens(json.loads(street[1])),
               'Address identifiers ' + code)


def addition(r, center, radius, precision, links):
    code = r['code']
    files = ['sources/field/dec_shopfront/' + key for key in (*INPUTS, 'checks.csv')] + [REGIONAL]
    if r['city'] == '上海市':
        files.extend([CARDS, BANK])
    if code in PAST:
        files.append(HISTORY)
    flags = ['fieldcheck', precision]
    if r['decision'] == 'check':
        flags.append('check')
    if r['flags']:
        flags.append(r['flags'])
    entry = dict(brand='kfc', country='CN', city=r['city'], name='肯德基 · ' + r['branch'],
                 address=r['address'], source='osm', source_id=r['site'], url=r['url'], **center,
                 precision=precision, reason=r['reason'], basis=f'区域编号 {code}、分店地址和地图',
                 action='add', flags='|'.join(flags), radius_m=str(radius),
                 review_id='shopfront-' + r['case'], review_file='|'.join(files),
                 second_url='|'.join(dict.fromkeys(links)))
    entry['id'] = addition_id(entry)
    validate(entry)
    return entry


def audit(write=False, pages=None, pbf=None):
    for name, fingerprint in INPUTS.items():
        expect(sha256((HERE / name).read_bytes()).hexdigest() == fingerprint, 'Changed ' + name)
    raw = list(rows(HERE / 'review.csv'))
    cases = {r['case']: r for r in raw}
    expect(len(raw) == len({r['code'] for r in raw}) == len({r['site'] for r in raw}) == 26
           and list(cases) == list(map(str, range(1, 27))) and Counter(
               r['decision'] for r in raw) == dict(add=7, check=14, hold=5), 'KFC decisions')
    links = evidence(cases)
    shapes, tags = read_map(HERE / 'places.geojson', pbf)
    regional = {r['id']: r for r in rows(ROOT / REGIONAL)}
    previous = {r['id']: r for r in stops()}
    nearby = Nearby(previous)
    history = {r['id']: r for r in rows(ROOT / HISTORY) if r['id'] in PAST.values()}
    expect(history.keys() == set(PAST.values()) and history.keys().isdisjoint(previous)
           and all(h['brand'] == 'kfc' and h['reason'] == 'stale_or_undated'
                   for h in history.values()), 'Historical points')
    checks, outputs, used = [], [], set()
    for k, r in cases.items():
        code, site = r['code'], r['site']
        reg, poly, meta = regional[code], shapes[site], tags[site]
        used.add(site)
        expect(poly.geom_type == 'Polygon' and r['host'] == meta.get('name', '')
               and (r['host'] or code == 'SH1062') and reg['decision'] == 'restaurant_name'
               and reg['name'].startswith(r['branch']) and r['city'] == CITIES[reg['city']]
               and r['reason'], 'Site ' + code)
        if 'addr:housenumber' in meta:
            expect(meta['addr:street'] + meta['addr:housenumber'] in r['address'], 'Door ' + code)
        if code != 'GZ3121':
            check_address(r, pages, poly)
        else:
            expect(not any(r[key] for key in ('url', 'street_sha256', 'file_sha256', 'hint_gap_m'))
                   and r['decision'] == 'hold', 'Missing detail page')
        roads = r['roads'].split('|') if r['roads'] else []
        names = r['road_names'].split('|') if r['road_names'] else []
        gaps = []
        for road, name in zip(roads, names, strict=True):
            used.add(road)
            expect(shapes[road].geom_type == 'LineString' and tags[road]['name'] == name
                   and 'highway' in tags[road] and name in r['address'], 'Street ' + code)
            gaps.append(f'{geometry_gap(poly, shapes[road]):.2f}')
        outside = not poly.contains(poly.centroid)
        expect(outside == (code == 'GZ4259'), 'Unexpected exterior centroid ' + code)
        pin = poly.representative_point() if outside else poly.centroid
        center = dict(lat=f'{pin.y:.7f}', lon=f'{pin.x:.7f}')
        anchor = point(center)
        expect(poly.contains(anchor), 'Anchor ' + code)
        radius = math.ceil(max(meters(anchor, Point(v)) for v in poly.exterior.coords))
        precision = 'building' if meta.get('building') not in (None, 'no') else 'block'
        peer, gap = nearby.nearest('kfc', center)
        if code in NEIGHBOURS:
            expect(NEIGHBOURS[code] in previous[peer]['address'], 'Old neighbour ' + code)
        if code == 'HZ2003':
            expect(all(reg[key] == regional['HZ1286'][key] for key in ('lat', 'lon'))
                   and '杭州之翼' in previous[peer]['name'], 'Hangzhou East malls')
        expect(r['same_as'] == (peer if code == 'SH1180' else '')
               and r['flags'] == ('access_unknown' if code == 'SH1294' else ''), 'Status ' + code)
        past = PAST.get(code, '')
        past_gap = f'{meters(anchor, point(history[past])):.2f}' if past else ''
        grid = meters(anchor, point(reg))
        uid = ''
        if r['decision'] != 'hold':
            expect(r['address'] and r['url'] and 0 < radius <= 450 and gap > 0
                   and (gap > 500 or code in NEIGHBOURS) and grid < 1200
                   and float(r['hint_gap_m']) < 60, 'Unresolved site ' + code)
            if r['decision'] == 'add':
                expect(radius < 200 and gap > 400 and float(r['hint_gap_m']) <= 30,
                       'Review flag missing ' + code)
            refs = [STORE + x for x in [site, *roads]] + links[k]
            entry = addition(r, center, radius, precision, refs)
            uid = entry['id']
            expect(uid not in previous and uid not in history, 'Conflicting addition ' + code)
            outputs.append(entry)
        checks.append(dict(case=k, code=code, decision=r['decision'], id=uid, site=site,
                           method='representative_point' if outside else 'centroid', **center,
                           precision=precision, radius_m=radius, nearest_kfc=peer,
                           nearest_kfc_m=f'{gap:.2f}', grid_gap_m=f'{grid:.2f}',
                           street_gap_m='|'.join(gaps), history_id=past, history_m=past_gap))
    expect(used == shapes.keys() and len(used) == 45, 'Map inventory')
    expect(len(outputs) == len({r['id'] for r in outputs}) == len({point(r).wkb for r in outputs})
           == 21, 'Distinct additions')
    deliver(HERE / 'checks.csv', csv_bytes(list(checks[0]), checks), write)
    deliver(HERE / 'extra.csv', csv_bytes(EXTRA, sorted(outputs, key=lambda r: r['id'])), write)
    print('KFC shopfronts: 26 cases, 21 accepted (14 flagged), 5 held including 1 alias.')


if __name__ == '__main__':
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--write', action='store_true')
    cmd.add_argument('--pages', type=Path)
    cmd.add_argument('--pbf', type=Path)
    audit(**vars(cmd.parse_args()))
