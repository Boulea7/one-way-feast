"""Check 749 nominated commercial sites; rebuild accepted additions and held decisions offline."""
import argparse
from collections import Counter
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
from sources.cnroad.audit import norm, point
from sources.field.base181 import stops
from sources.field.dec_recheck.audit import Nearby, STORE, geometry_gap, meters, rows
from sources.field.dec_sites.mapcheck import read_map
from sources.field.dec_sites.receipts import links
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import expect

INPUTS = {
    'review.csv': '7ebb8fa68b736b0c885eadce9d360be29ddfe24368885badc6bb1fc2e21e80ab',
    'documents.csv': 'ae078291637caa66689a906af1ac980a1094251dede42931bf0d84da1cee3599',
    'places.geojson': '98fbd954b567ab5f81209b927448da5b3029c618dc4950e13a4e1aac37329b1e',
}
OTHER = {
    '126': ['https://www.yingshiyuan.com/yqpt'],
    '133': ['https://m.mxj.com.cn/map/zhejiang/5940.html'],
    '290': ['https://bizlocationdb.com/locations/kfc/china/c/dezhou'],
    '131': ['https://www.rugao.gov.cn/rgszxzspj/upload/f4800394-3593-47ef-8bbc-eab7054149f5.pdf#page=2'],
    '140': ['https://bizlocationdb.com/locations/kfc/china/c/hohhot'],
    '355': ['https://www.wanlitong.com/wap/event/prepaidcard_marchant/shenzhen.pdf#page=8',
            'https://wjw.sz.gov.cn/attachment/1/1708/1708617/12755943.pdf#page=10'],
    '654': ['https://sww.sh.gov.cn/cmsres/ae/ae6658e3f1e646d5b6b5ac8c248309cc/6c5492862a5bd2d562a54410489fd0f2.pdf#page=86'],
    '701': ['https://m.mxj.com.cn/map/sichuan/chengdu-5940.html',
            'https://www.amap.com/place/B0FFF4FLD2'],
    '729': ['https://bizlocationdb.com/locations/kfc/china/c/pingdingshan'],
    '669': ['https://bizlocationdb.com/locations/kfc/china/c/qinzhou'],
    '745': ['https://www.aegeangroup.com.cn/project/street_detail.aspx?ID=33'],
    '746': ['https://bizlocationdb.com/locations/kfc/china/c/shenzhen',
            'https://chat.shenchuang.com/xwrd/20191014/1509389.shtml'],
    '747': ['https://creditcard.ecitic.com/source/zh/userpage/youhui/120401/sh/huhehaote.pdf#page=6'],
    '610': ['https://tw.trip.com/restaurant/china/shaoxing/detail/mcdonald-s-11718139/'],
}
REGIONAL = 'sources/regional/cn-kfc.csv'
NOTICES = 'sources/cn/notice-lookup.csv'
EVIDENCE = 'id case city notice_page notice_row notice_name_sha256'.split()
HOME = 'sources/field/dec_sites/'


def supplemental(cache):
    files = {
        'qingpu': ('bf4a674933cb72915d249bf4f370575f423fb270fc1091667213da526fd621c9',
                   86, ('4046青浦区吾盈kfc上海肯德基有限公司上海市青浦区淀山湖大道150弄青浦吾悦广场1F-023-1',)),
        'hoh': ('e7fe99ce550df489a58aa904fca043cb845b44e87f8ad442e37113ac4ccf17ff',
                6, ('麦当劳（万达店）内蒙古呼和浩特市赛罕区新华东街26号万达广场一至二层',)),
        'rugao': ('1309bcc32be39a330e458606fa471b22de08779a36cc2b1267ee610fb5e9691d',
                  2, ('如皋益寿路店', '中山西路1')),
        'buji': ('238bddd91959f86882922f3c66f13250a36e363361772297a11d8f7a6e51cd1f',
                 8, ('KFC中兴店', '中兴路中心大道路口布吉天虹商场首层')),
        'sz': ('0eec08ad898255c81389cf824f765f4e542c01d70f6f522b0ddb96b2432630d6',
               10, ('布吉天虹商场', '中兴路万事达农贸市场')),
    }
    if cache:
        from subprocess import check_output
        for stem, (receipt, page, words) in files.items():
            file = cache / (stem + '.pdf')
            expect(sha256(file.read_bytes()).hexdigest() == receipt, 'PDF ' + stem)
            content = check_output(['pdftotext', '-layout', '-f', str(page), '-l', str(page),
                                    str(file), '-'], text=True)
            expect(all(w in re.sub(r'\s', '', content) for w in words), 'PDF entry ' + stem)


def verify_review(cases, geometries, tags, boundaries):
    expect(list(cases) == list(map(str, range(1, 750))) and Counter(
        r['decision'] for r in cases.values()) == dict(add=148, check=283, linked=2, hold=316),
        'Commercial site cases')
    used = {r[k] for r in cases.values() for k in ('site', 'road', 'context') if r[k]}
    expect(used == geometries.keys() and len(used) == 1192, 'Commercial area inventory')
    prior = {r['id']: r for r in rows(HERE.parent / 'dec_binjiang/evidence.csv')}
    notices = {(r['city'], r['page'], r['row']): r for r in rows(ROOT / NOTICES)}
    regional = {r['id']: r for r in rows(ROOT / REGIONAL)}
    if boundaries:
        from sources.field.dec_city.audit import divisions
        cities = {r['city']: r for r in rows(ROOT / 'sources/cn/disclosures.csv')}
        areas = divisions(cities, boundaries, False)
    for key, r in cases.items():
        place = r['site']
        poly = geometries[place]
        accepted = r['decision'] != 'hold'
        expect(r['branch'] and r['reason'] and accepted == bool(r['address'])
               and poly.geom_type == 'Polygon' and poly.contains(poly.centroid), 'Site ' + key)
        if boundaries and key != '14':
            expect(areas[r['city']][0].contains(poly.centroid), 'City ' + key)
        t = tags[place]
        street_no = norm(t.get('addr:street', '') + t.get('addr:housenumber', '')).removesuffix('号') + '号'
        for word in r['tokens'].split('|'):
            expect(word and (word == street_no or any(word in norm(v) for v in t.values())),
                   'Missing term on map ' + key)
        if r['road']:
            expect(r['road_name'] in tags[r['road']].values() and 'highway' in tags[r['road']]
                   and geometries[r['road']].geom_type == 'LineString', 'Road ' + key)
        code = r['code']
        if code:
            expect(r['brand'] == 'kfc' and not any(r[f] for f in EVIDENCE[3:])
                   and regional[code]['decision'] == 'restaurant_name', 'Restaurant type ' + key)
        else:
            pos = r['city'], r['notice_page'], r['notice_row']
            expect(r['brand'] == 'mcd' and notices[pos]['name_sha256'] == r['notice_name_sha256']
                   and (not accepted or notices[pos]['link_codes'] == '1'), 'Notice ' + key)
        if r['decision'] == 'linked':
            uid = addition_id(dict(brand=r['brand'], source='osm', source_id=r['site']))
            expect(prior.pop(uid)['notice_name_sha256'] == r['notice_name_sha256'],
                   'Shared Binjiang site ' + key)
    expect(not prior, 'Both Binjiang McDonald’s must be accounted for')
    return regional


def branch_positions(cases, shapes, docs, pages):
    """Cross-check archived hints only. Never route through or export directory coordinates."""
    if not pages:
        return
    covered = 0
    interior = set()
    detached = set()
    limits = {'126': 2, '299': 33}
    for case, r in cases.items():
        if r['decision'] not in ('check', 'add') or 'branch' not in docs[case]:
            continue
        page = (pages / (r['code'] + '.html')).read_text()
        match = re.search(r'"latitude":\s*([\d.]+),\s*"longitude":\s*([\d.]+)', page)
        expect(match, 'Missing corroboration ' + case)
        hint = Point(float(match[2]), float(match[1]))
        outline = shapes[r['site']]
        gap = geometry_gap(outline, hint)
        expect(gap < limits.get(case, 200), 'Recheck branch outline ' + case)
        if outline.covers(hint):
            interior.add(case)
        if gap > 100:
            detached.add(case)
        covered += 1
    expect(covered == 199 and len(interior) == 127
           and {'125', '133', '290', '293', '296'} <= interior
           and detached == {'14', '88', '90', '169'}
           and all(cases[k]['decision'] == 'check' for k in detached), 'Branch checks')
    print(f'Compared {covered} address hints, {len(interior)} inside, {len(detached)} beyond 100 m.')


def addition(r, center, radius, precision, documents):
    case = r['case']
    code = r['code']
    refs = [STORE + r[f] for f in ('site', 'road', 'context') if r[f]]
    refs += list(documents.values()) + OTHER.get(case, [])
    if code:
        name = '肯德基 · ' + r['branch']
        basis = f'区域编号 {code}、商户表' + ('、分店页' if 'branch' in documents else '、补充资料') + '和地图'
        main = documents.get('branch') or OTHER[case][0]
    else:
        name = '麦当劳 · ' + r['branch']
        basis = '品牌公示、历史名单和地图'
        main = url(r['city'], int(r['notice_page']))
    files = [HOME + s for s in (*INPUTS, 'checks.csv')] + [REGIONAL if code else NOTICES]
    links = [link for link in dict.fromkeys(refs) if link != main]
    entry = dict(brand=r['brand'], country='CN', city=r['city'], address=r['address'],
                 name=name, source='osm', source_id=r['site'], url=main, **center,
                 precision=precision, reason=r['reason'], basis=basis, action='add',
                 flags='fieldcheck|' + precision + ('|check' if r['decision'] == 'check' else ''),
                 radius_m=str(radius), review_id='site-' + case, review_file='|'.join(files),
                 second_url='|'.join(links))
    entry['id'] = addition_id(entry)
    validate(entry)
    return entry


def audit(write=False, archive=None, cmpay=None, yidian=None, pages=None, official=None,
          boundaries=None, pbf=None):
    for name, receipt in INPUTS.items():
        expect(sha256((HERE / name).read_bytes()).hexdigest() == receipt, 'Changed input ' + name)
    cases = {r['case']: r for r in rows(HERE / 'review.csv')}
    shapes, tags = read_map(HERE / 'places.geojson', pbf)
    regional = verify_review(cases, shapes, tags, boundaries)
    docs = links(HERE, cases, archive, cmpay, yidian, pages)
    supplemental(official)
    branch_positions(cases, shapes, docs, pages)
    previous = {p['id']: p for p in stops()}
    nearby = Nearby(previous)
    accepted, markers, report, keys = [], [], [], set()
    for key, row in cases.items():
        site, street, outer = row['site'], row['road'], row['context']
        poly = shapes[site]
        center = dict(lat=f'{poly.centroid.y:.7f}', lon=f'{poly.centroid.x:.7f}')
        anchor = point(center)
        expect(poly.contains(anchor), 'Centroid ' + key)
        radius = math.ceil(max(meters(anchor, Point(v)) for v in poly.exterior.coords))
        precision = 'building' if tags[site].get('building') not in (None, 'no') else 'block'
        peer, gap = nearby.nearest(row['brand'], center)
        road_gap = geometry_gap(poly, shapes[street]) if street else None
        expect(road_gap is None or road_gap < 301, 'Distant street ' + key)
        if outer:
            inside = shapes[outer]
            if key in {'236', '744', '748'}:
                expect(inside.covers(poly), 'Containing site ' + key)
            else:
                expect(inside.covers(point(previous[peer])), 'Neighbouring site ' + key)
                expect(inside.disjoint(poly), 'Separate centres ' + key)
        code = row['code']
        coarse = meters(anchor, point(regional[code])) if code else None
        uid = ''
        if row['decision'] in ('add', 'check'):
            expect(radius <= 240 and gap > 520 and
                   (coarse is None or coarse <= 1211), 'Geographical review ' + key)
            identity = code or row['notice_name_sha256']
            expect(identity not in keys, 'Repeated business identity ' + key)
            keys.add(identity)
            entry = addition(row, center, radius, precision, docs[key])
            uid = entry['id']
            expect(uid not in previous, 'Conflicts with v1.8.1 ' + uid)
            accepted.append(entry)
            if not code:
                markers.append({k: row[k] if k != 'id' else uid for k in EVIDENCE})
        elif row['decision'] == 'linked':
            uid = addition_id(dict(brand=row['brand'], source='osm', source_id=site))
        report.append(dict(case=key, decision=row['decision'], brand=row['brand'], id=uid,
                           site=site, site_name=tags[site].get('name', ''), precision=precision,
                           **center, radius_m=radius, road_name=row['road_name'],
                           road_gap_m='' if road_gap is None else f'{road_gap:.2f}',
                           regional_gap_m='' if coarse is None else f'{coarse:.2f}',
                           nearest_id=peer, nearest_m=f'{gap:.2f}',
                           extra_urls='|'.join(OTHER.get(key, []))))
    expect(len({r['id'] for r in accepted}) == len(accepted) == 431
           and len({r['source_id'] for r in accepted}) == 408
           and Counter(r['brand'] for r in accepted) == dict(kfc=207, mcd=224), 'Decisions')
    for name, items, columns in [('checks.csv', report, list(report[0])),
                                 ('extra.csv', accepted, EXTRA), ('evidence.csv', markers, EVIDENCE)]:
        deliver(HERE / name, csv_bytes(columns, items), write)
    print('749 cases, 431 additions at 408 sites, 2 already counted in Binjiang, 316 held.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    for name, help_text in {
        'archive': 'Parent of cn/ and fields/ for the two McDonald’s archives',
        'cmpay': 'The historical address.js',
        'yidian': 'The second KFC merchant table',
        'pages': 'Directory of archived branch pages',
        'official': 'Directory of supplemental PDFs (requires pdftotext)',
        'boundaries': 'Overture division files listed in dec_city',
        'pbf': 'Frozen China .osm.pbf (optional osmium 4.4.0)',
    }.items():
        cli.add_argument('--' + name, type=Path, help=help_text)
    audit(**vars(cli.parse_args()))
