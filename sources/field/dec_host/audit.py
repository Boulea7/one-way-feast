"""Reproduce the mainland KFC review against v1.9.0, including the held cases."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import math
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit

from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.cnroad.audit import point
from sources.field.base190 import stops
from sources.field.dec_recheck.audit import Nearby, STORE, geometry_gap, meters, rows
from sources.field.dec_sites.mapcheck import read_map
from sources.field.dec_sites.receipts import branch_page
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import expect

INPUTS = {
    'review.csv': 'c3ab344128d6cdfe465872a377d45e581301672fd8bbc7d8221e459cffdb4417',
    'evidence.csv': '271fc07da81965c4d809c02682275536d170a77a89cba86bfbf5f446ec2504d3',
    'neighbours.csv': 'e545eb27a5810268fb219a62f1995b8fef0f749adda8651dc56aa23400590511',
    'places.geojson': '51a133c0ef9fb1e0a003d1fb2e500b11eb7783fbf93a7de5d9bbf1bc5a2fbf55',
}
REGIONAL = 'sources/regional/cn-kfc.csv'
BANK = 'sources/field/dec_bank/screen.csv'
HOME = 'sources/field/dec_host/'
SWW = 'bf4a674933cb72915d249bf4f370575f423fb270fc1091667213da526fd621c9'


def check_page(r, pages, poly=None):
    """A page is corroboration only. Do not import a directory coordinate."""
    code = r['code']
    parts = urlsplit(r['url'])
    expect(parts.scheme == 'https' and parts.hostname == 'drivethruindex.com'
           and parts.path.startswith('/restaurants/cn/') and parts.path.endswith('/kfc-' + code)
           and all(re.fullmatch('[0-9a-f]{64}', r[k]) for k in ('file_sha256', 'street_sha256')),
           'Page reference ' + code)
    if not pages:
        return
    file = pages / (code + '.html')
    expect(sha256(file.read_bytes()).hexdigest() == r['file_sha256']
           and branch_page(file) == (r['url'], r['street_sha256']), 'Page changed ' + code)
    body = file.read_text()
    if poly is not None:
        match = re.search(r'"latitude":\s*([\d.]+),\s*"longitude":\s*([\d.]+)', body)
        expect(match, 'No hint ' + code)
        gap = geometry_gap(poly, Point(float(match[2]), float(match[1])))
        expect(f'{gap:.1f}' == r['hint_gap_m'], 'Page gap ' + code)
    else:
        street = re.search(r'"streetAddress"\s*:\s*("(?:\\.|[^"\\])*")', body)
        expect(street and r['term'] in re.sub(r'\s', '', unicodedata.normalize('NFKC', street[1])),
               'Neighbouring branch ' + code)


def check_sources(cases, pages, sww):
    docs = defaultdict(list)
    forms = {}
    if sww:
        from subprocess import check_output
        expect(sha256(sww.read_bytes()).hexdigest() == SWW, 'Shanghai merchant list')
        forms = check_output(['pdftotext', '-layout', str(sww), '-'], text=True).split('\f')
    evidence = list(rows(HERE / 'evidence.csv'))
    expect(Counter(r['kind'] for r in evidence) == dict(store=32, site=50, context=28),
           'Evidence by type')
    for r in evidence:
        key = r['case']
        url = urlsplit(r['url'])
        expect(key in cases and url.scheme == 'https' and url.hostname and r['note']
               and r['source'], 'Reference ' + key)
        if sww and url.hostname == 'sww.sh.gov.cn':
            page, number = map(int, re.findall(r'\d+', r['source']))
            content = re.sub(r'\s', '', forms[page - 1])
            expect(url.fragment == 'page=' + str(page)
                   and all(term in content for term in [str(number), *r['note'].split()]),
                   'Shanghai merchant entry ' + key)
        docs[key].append(r['url'])
    seen = set()
    for r in rows(HERE / 'neighbours.csv'):
        key, code = r['case'], r['code']
        expect(code not in seen and key in cases and code != cases[key]['code'], 'Peer ' + code)
        check_page(r, pages)
        docs[key].append(r['url'])
        seen.add(code)
    expect(len(seen) == 11 and sum(map(len, docs.values())) == 121, 'Supporting sources')
    return docs


def addition(r, center, radius, precision, refs):
    key, code = r['case'], r['code']
    files = [HOME + name for name in (*INPUTS, 'checks.csv')] + [REGIONAL]
    if r['bank_line']:
        files.append(BANK)
    entry = dict(brand='kfc', country='CN', city=r['city'], name='肯德基 · ' + r['branch'],
                 address=r['address'], source='osm', source_id=r['site'], url=r['url'], **center,
                 precision=precision, reason=r['reason'], basis=f'区域编号 {code}、分店地址和地图',
                 action='add', flags='fieldcheck|' + precision +
                 ('|check' if r['decision'] == 'check' else ''), radius_m=str(radius),
                 review_id='host-' + key, review_file='|'.join(files),
                 second_url='|'.join(dict.fromkeys(refs)))
    entry['id'] = addition_id(entry)
    validate(entry)
    return entry


def audit(write=False, pages=None, sww=None, boundaries=None, pbf=None):
    for name, fingerprint in INPUTS.items():
        expect(sha256((HERE / name).read_bytes()).hexdigest() == fingerprint, 'Changed ' + name)
    raw = list(rows(HERE / 'review.csv'))
    cases = {r['case']: r for r in raw}
    expect(len(raw) == len({r['code'] for r in raw}) == len({r['site'] for r in raw}) == 292
           and list(cases) == list(map(str, range(1, 293))) and Counter(
               r['decision'] for r in raw) == dict(add=117, check=107, hold=68), 'KFC cases')
    docs = check_sources(cases, pages, sww)
    shapes, tags = read_map(HERE / 'places.geojson', pbf)
    bank = {(r['regional_id'], r['line']): r for r in rows(ROOT / BANK)}
    regional = {r['id']: r for r in rows(ROOT / REGIONAL)}
    if boundaries:
        from sources.field.dec_city.audit import divisions
        cities = {r['city']: r for r in rows(ROOT / 'sources/cn/disclosures.csv')}
        areas = divisions(cities, boundaries, False)
    previous = {r['id']: r for r in stops()}
    nearby = Nearby(previous)
    outputs, checks, used = [], [], set()
    for k, r in cases.items():
        code = r['code']
        site = r['site']
        used.add(site)
        poly = shapes[site]
        expect(poly.geom_type == 'Polygon' and r['host'] in tags[site].values()
               and regional[code]['decision'] == 'restaurant_name' and r['reason'], 'Host ' + k)
        if boundaries and k != '275':
            expect(areas[r['city']][0].contains(poly.centroid), 'City ' + k)
        if r['bank_line']:
            b = bank[code, r['bank_line']]
            expect(b['page'] == 'shops' and b['street_no'] in r['address'], 'Bank link ' + k)
        if r['url']:
            check_page(r, pages, poly)
        roads = r['roads'].split('|') if r['roads'] else []
        names = r['road_names'].split('|') if r['road_names'] else []
        gaps = []
        for road, name in zip(roads, names, strict=True):
            used.add(road)
            expect('highway' in tags[road] and name in tags[road].values()
                   and shapes[road].geom_type == 'LineString', 'Street ' + k)
            gaps.append(f'{geometry_gap(poly, shapes[road]):.2f}')
        center = dict(lat=f'{poly.centroid.y:.7f}', lon=f'{poly.centroid.x:.7f}')
        anchor = point(center)
        expect(poly.contains(anchor), 'Centroid ' + k)
        radius = math.ceil(max(meters(anchor, Point(v)) for v in poly.exterior.coords))
        precision = 'building' if tags[site].get('building') not in (None, 'no') else 'block'
        peer, gap = nearby.nearest('kfc', center)
        mid, _ = nearby.nearest('mcd', center)
        shared = mid if point(previous[mid]).equals(anchor) else ''
        grid = meters(anchor, point(regional[code]))
        uid = ''
        if r['decision'] != 'hold':
            expect(r['address'] and r['url'] and 0 < radius <= 240 and gap > 520
                   and grid <= 1211 and float(r['hint_gap_m']) <= 92
                   and (r['decision'] == 'check' or float(r['hint_gap_m']) <= 30),
                   'Unresolved host ' + k)
            refs = [STORE + x for x in [site, *roads]] + docs[k]
            entry = addition(r, center, radius, precision, refs)
            uid = entry['id']
            expect(uid not in previous, 'Conflicting v1.9.0 addition ' + k)
            outputs.append(entry)
        checks.append(dict(case=k, code=code, decision=r['decision'], id=uid, site=site,
                           **center, precision=precision, radius_m=radius, nearest_kfc=peer,
                           nearest_kfc_m=f'{gap:.2f}', grid_gap_m=f'{grid:.2f}',
                           street_gap_m='|'.join(gaps), same_site_mcd=shared))
    expect(used == shapes.keys() and len(used) == 516, 'Shape inventory')
    expect(sum(bool(r['url']) for r in raw) == 283 and len(outputs) == 224
           and len({r['id'] for r in outputs}) == len({point(r).wkb for r in outputs}) == 224
           and sum(bool(r['same_site_mcd']) for r in checks if r['id']) == 17,
           'Address or shared-site counts')
    deliver(HERE / 'checks.csv', csv_bytes(list(checks[0]), checks), write)
    deliver(HERE / 'extra.csv', csv_bytes(EXTRA, sorted(outputs, key=lambda r: r['id'])), write)
    print('Mainland KFC: 292 cases, 224 accepted (107 flagged), 68 held, 17 shared with McDonald’s.')


if __name__ == '__main__':
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--write', action='store_true')
    for name in ('pages', 'sww', 'boundaries', 'pbf'):
        cmd.add_argument('--' + name, type=Path)
    audit(**vars(cmd.parse_args()))
