"""Check the door-number review and rebuild additions against the frozen v1.7.0 register."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

from scipy.spatial import cKDTree
from shapely.geometry import Point, shape
from shapely.ops import nearest_points

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn.disclosures import url
from sources.cnroad.audit import point
from sources.field.dec_stores.audit import baseline
from tools.extra import csv_bytes, deliver
from tools.field_sources import xyz
from tools.revised_points import EXTRA, addition_id, validate
from tools.verify import distance, expect

DIR = 'sources/field/dec_recheck/'
STORE = 'https://www.openstreetmap.org/'
GIFT = 'https://www.mcdonalds.com.cn/page/giftcard-available-stores/'
LIST = 'https://www.mcdonalds.com.cn/news/20230629-LBS-Store'
PAY = 'https://api.jifenfu.net/cmpay/web/common_kfc_address.html'


def rows(path):
    with (gzip.open if path.suffix == '.gz' else open)(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def address(text):
    compact = re.sub(r'\s+', '', unicodedata.normalize('NFKC', text))
    return re.sub('[,、]', '、', compact).replace('—', '-')


def prior():
    result = baseline()
    for part in ('dec_stores', 'dec_venues'):
        for r in rows(HERE.parent/part/'remove.csv'):
            del result[r['id']]
        for r in rows(HERE.parent/part/'extra.csv'):
            expect(r['id'] not in result, r['id'])
            result[r['id']] = r
    expect(len(result) == 66623, 'Wrong comparison edition')
    return result


def meters(a, b):
    return 1000 * distance(dict(lon=a.x, lat=a.y), dict(lon=b.x, lat=b.y))


def geometry_gap(a, b):
    return meters(*nearest_points(a, b))


def load_map():
    file = json.loads((HERE/'places.geojson').read_text())
    features = {p['id']: p for p in file['features']}
    expect(len(features) == len(file['features']) == 56 and 'ODbL' in file['attribution'], 'Map archive')
    geometries = {k: shape(p['geometry']) for k, p in features.items()}
    expect(all(g.is_valid and not g.is_empty for g in geometries.values()), 'Map geometry')
    return {k: p['properties'] for k, p in features.items()}, geometries


class Nearby:
    def __init__(self, previous):
        self.inputs = {}
        self.index = {}
        for b in ('kfc', 'mcd'):
            subset = [p for p in previous.values() if p['brand'] == b and p['country'] == 'CN']
            self.inputs[b] = subset
            self.index[b] = cKDTree(xyz(subset))

    def nearest(self, b, p):
        _, index = self.index[b].query(xyz([p])[0])
        peer = self.inputs[b][index]
        return peer['id'], distance(peer, p)*1000


def check_review(by_case, docs, history, regional):
    expect(list(by_case) == list(map(str, range(1, 64))), 'Case keys')
    expect(len(set(r['ref'] for r in by_case.values())) == 63, 'Repeated historical group')
    expect(Counter(r['status'] for r in by_case.values()) ==
           dict(hold=39, add=17, merge=1, existing=3, reject=3), 'Decisions')
    expect(Counter(x['source'] for rr in docs.values() for x in rr) ==
           {'22': 35, '23': 41, 'spdb': 4, 'cmpay': 20}, 'Receipts')
    notices = {(p['city'], p['page'], p['row']): p for p in rows(ROOT/'sources/cn/notice-lookup.csv')}
    bank = {f"{p['page']}:{p['city']}:{p['ordinal']}": p for p in rows(HERE.parent/'dec_bank/screen.csv')}
    keys = defaultdict(list)
    expect({k: r['existing'] for k, r in by_case.items() if r['existing']} ==
           {'52': 'm-75fc6c97d6cf4', '55': 'add-dcb17c5a2b926', '59': 'm-ec32fdfeb971e'},
           'Existing table')
    for k, r in by_case.items():
        old = history[r['ref']]
        expect(old['country'] == 'CN' and r['address'] in address(old['address']), 'Old door ' + k)
        expect(bool(r['existing']) == (r['status'] == 'existing'), 'Existing ' + k)
        expect(r['reason'] and len(docs[k]) == len({x['source'] for x in docs[k]}) > 0, 'Missing source ' + k)
        mcd = old['brand'] == 'mcd'
        if mcd:
            pos = r['city'], r['notice_page'], r['notice_row']
            note = notices[pos]
            expect(note['name_sha256'] == r['notice_name_sha256'] and note['link_codes'] == '1'
                   and r['url'] == url(r['city'], int(pos[1])) and not r['code'], 'Notice ' + k)
            keys[pos].append(k)
        else:
            code = r['code']
            expect(regional[code]['decision'] == 'restaurant_name' and r['url'].endswith('/kfc-' + code)
                   and not r['notice_name_sha256'], 'Regional reference ' + k)
            expect(distance(old, regional[code]) < 1.5, 'Regional distance ' + code)
            keys[code].append(k)
        for d in docs[k]:
            expect((d['source'] in ('22', '23')) == mcd, 'Source brand ' + k)
            if d['source'] == 'spdb':
                record = bank[d['row']]
                expect(record['name_key'] == d['receipt'] and record['regional_id'] == r['code']
                       and record['street_no'].removeprefix('中国上海市') == r['address'], 'Bank record ' + k)
            else:
                expect(re.fullmatch('[0-9a-f]{64}', d['receipt']), 'Receipt format ' + k)
    expect(len(keys) == 62 and [v for v in keys.values() if len(v) > 1] == [['31', '39']],
           'Repeated source')
    expect({k for k, r in by_case.items() if r['status'] == 'reject'} == {'26', '36', '46'}
           and by_case['39']['status'] == 'merge' and by_case['31']['status'] == 'add', 'Exclusions')


def addition(r, site, docs, meta, shapes, regional):
    k, host, road = r['case'], site['site'], site['road']
    mcd = not r['code']
    g, h = shapes[host], shapes[road]
    door = address(site['address'].split(' · ')[0])
    if k == '37':
        door = door.removesuffix('院')
    if k == '27':
        door = door.removeprefix('临海')
    expect(door == r['address'] and meta[host]['name'] == site['place'], 'Place and door ' + k)
    expect(g.geom_type == 'Polygon' and h.geom_type == 'LineString'
           and 'highway' in meta[road] and g.contains(g.centroid), 'Site ' + k)
    coord = dict(lon=f'{g.centroid.x:.7f}', lat=f'{g.centroid.y:.7f}')
    center = point(coord)
    radius = math.ceil(max(meters(center, Point(*vertex)) for vertex in g.exterior.coords))
    expect(g.contains(center) and 0 < radius <= 190, 'Footprint ' + k)
    road_m = geometry_gap(g, h)
    if k == '37':
        expect(meta[host]['name'] == '珠江摩尔8号楼' and '8号楼' in address(site['address'])
               and shapes['way/1019026248'].covers(center) and road_m < 560, 'Building 8')
    else:
        expect(road_m < 60, 'Street gap ' + k)
    if k in ('41', '58'):
        expect(meta[road]['name'] == {'41': '天坛南街', '58': '海宇路'}[k], k)
    else:
        expect(r['address'].startswith(meta[road]['name']), 'Street ' + k)
    if k in ('2', '5', '31'):
        tags = meta[host]
        expect(tags['addr:street'] + tags['addr:housenumber'].removesuffix('号') + '号'
               == r['address'], 'Mapped house number ' + k)
    precision = 'building' if 'building' in meta[host] else 'block'
    support = [STORE + host, STORE + road]
    files = [DIR + p for p in ('review.csv', 'documents.csv', 'sites.csv', 'places.geojson')]
    branch = site['branch']
    prefix = '麦当劳' if mcd else '肯德基'
    if mcd:
        name = '麦当劳' + ('' if k == '27' else r['city'][:-1]) + branch.replace('（', '(').replace('）', ')') + '餐厅'
        expect(sha256(name.encode()).hexdigest() == r['notice_name_sha256'], 'Full name ' + k)
        files.append('sources/cn/notice-lookup.csv')
        support.append(LIST)
        if any(doc['source'] == '22' for doc in docs):
            support.append(GIFT)
        basis = '品牌公示、历史门牌与建筑或地块轮廓'
    else:
        reg = regional[r['code']]
        expect(reg['name'] == branch + '餐厅' and distance(coord, reg) < .9, 'KFC key ' + k)
        expect(any(doc['source'] == 'cmpay' for doc in docs), 'Merchant record ' + k)
        files.append('sources/regional/cn-kfc.csv')
        support.append(PAY)
        basis = '区域编号 ' + r['code'] + '、商户门牌与地图场所'
    support.append(site['support'])
    note = '仅定位到建筑。' if precision == 'building' else '仅定位到地块。'
    p = dict(brand='mcd' if mcd else 'kfc', country='CN', city=r['city'], address=site['address'],
             name=prefix + ' · ' + branch, source='osm', source_id=host, url=r['url'], **coord,
             precision=precision, reason=r['reason'] + note, basis=basis, action='add',
             flags='fieldcheck|' + precision + ('|check' if k in ('1', '18', '19', '20', '28', '40', '42', '45', '58', '60') else ''),
             radius_m=str(radius), review_id='door-' + k, review_file='|'.join(files),
             second_url='|'.join(support))
    p['id'] = addition_id(p)
    validate(p)
    return p, road_m


def check_neighbors(shapes, previous):
    for node, host, stop in [
        ('node/1861749922', 'way/1458470338', 'm-565a862ba9ed7'),
        ('node/9610337735', 'way/1036779014', 'm-e673b31867fab'),
        ('node/6632766676', 'way/241627576', 'm-d9117978691fb'),
        ('node/819986343', 'way/449494044', 'm-75fc6c97d6cf4'),
        ('node/7553224799', 'way/807708012', 'm-ec32fdfeb971e'),
    ]:
        # Some canonical points are a few centimetres from the OSM node.
        q = point(previous[stop])
        expect(shapes[host].covers(shapes[node]) and shapes[host].covers(q)
               and meters(q, shapes[node]) < .03, node)
    expect(shapes['way/481920172'].covers(point(previous['add-dcb17c5a2b926'])), 'Existing mall')
    expect('9 Wangjing St' in previous['m-75fc6c97d6cf4']['address']
           and '138 Dongma Rd' in previous['m-ec32fdfeb971e']['address'], 'English address')


def check_archives(cases, docs, regional, bank_path=None, mcd_path=None, locations=None):
    """Read retained downloads in place. None of the complete address lists is redistributed."""
    if bank_path:
        from sources.field.dec_bank.audit import extract
        lines = (bank_path/'address.js').read_text().splitlines()
        bank = {f"{r['page']}:{r['city']}:{r['ordinal']}": r for r in extract(bank_path)}
    if mcd_path:
        from sources.cnroad.audit import accepted_name_hashes
        from sources.field.chinam.audit import table, CAMPAIGN
        sheets = {
            '22': table(mcd_path/'cn/card.html',
                        'b8b4b48d1e78c82d7232382fe90d38cc908f8d293c996f76e63d35de5f5e5baa', 4736),
            '23': table(mcd_path/'fields/chinam/campaign.html', CAMPAIGN, 5084),
        }
    verified = Counter()
    for k, results in docs.items():
        r = cases[k]
        for d in results:
            src, seq = d['source'], d['row']
            if src in ('22', '23'):
                if not mcd_path:
                    continue
                name, text = sheets[src][int(seq)]
                fingerprint = sha256((name + '\n' + text).encode()).hexdigest()
                expect(r['notice_name_sha256'] in set(accepted_name_hashes(name)), 'Historical name ' + k)
            elif not bank_path:
                continue
            elif src == 'spdb':
                entry = bank[seq]
                fingerprint = entry['name_key']
                text = entry['raw_address']
            else:
                line, item = map(int, seq.split(':'))
                city, raw = re.fullmatch(r'mendianMap\["([^"]+)"\] = (.*);', lines[line-1].strip()).groups()
                value = json.loads(raw.replace(r'\B', 'B'))[item-1]
                name, text = value.split(',', 1)
                fingerprint = sha256(value.encode()).hexdigest()
                stem = regional[r['code']]['name'].removesuffix('餐厅')
                expect(city == r['city'] and name.removesuffix('店') == stem.removesuffix('店'),
                       'Merchant ' + k)
            expect(fingerprint == d['receipt'], 'Changed source row ' + k)
            expect((r['address'] in address(text)) == (k != '46'), 'Address disagreement ' + k)
            verified[src] += 1
    if locations:
        for r in cases.values():
            if not r['code']:
                continue
            doc = (locations/'checks'/(r['code']+'.html')).read_text()
            match = re.search(r'"streetAddress"\s*:\s*("(?:\\.|[^"\\])*")', doc)
            expect(match and r['code'] in doc, 'Restaurant reference ' + r['case'])
            text = address(json.loads(match[1]))
            expect((r['address'] in text) == (r['case'] not in ('6', '8', '17')), 'Directory ' + r['case'])
            verified['restaurant'] += 1
        archive = {}
        for p in json.loads((HERE/'places.geojson').read_text())['features']:
            key, tags = p['id'], p['properties']
            src = tags['snapshot']
            if src not in archive:
                file = json.loads((locations/(src+'.json')).read_text())
                archive[src] = file['osm3s']['timestamp_osm_base'], {
                    f"{q['type']}/{q['id']}": q for q in file['elements']}
            date, items = archive[src]
            item = items[key]
            expect(tags['as_of'] == date and item['version'] == tags['version'], 'OSM version ' + key)
            for name in tags.keys() - {'as_of', 'version', 'snapshot'}:
                expect(tags[name] == item['tags'][name], 'OSM property ' + key)
            geom = p['geometry']
            if item['type'] == 'node':
                coords = [item['lon'], item['lat']]
            else:
                coords = [[v['lon'], v['lat']] for v in item['geometry']]
                if geom['type'] == 'Polygon':
                    coords = [coords]
            expect(coords == geom['coordinates'], 'OSM geometry ' + key)
            verified['osm'] += 1
    if verified:
        print('Archive rows checked', dict(verified))


def audit(write=False, boundaries=None, bank=None, mcd=None, locations=None):
    reviews = list(rows(HERE/'review.csv'))
    cases = {r['case']: r for r in reviews}
    docs = defaultdict(list)
    for r in rows(HERE/'documents.csv'):
        docs[r['case']].append(r)
    expect(len(reviews) == len(cases) and set(docs) == set(cases), 'Coverage')
    ids = {r['ref'] for r in reviews}
    history = {r['id']: r for r in rows(ROOT/'data/review.csv.gz') if r['id'] in ids}
    reg = {r['id']: r for r in rows(ROOT/'sources/regional/cn-kfc.csv') if r['decision'] == 'restaurant_name'}
    check_review(cases, docs, history, reg)
    check_archives(cases, docs, reg, bank, mcd, locations)
    previous = prior()
    places = list(rows(HERE/'sites.csv'))
    sites = {r['case']: r for r in places}
    expect(len(places) == len(sites) and set(sites) == {k for k, r in cases.items() if r['status'] == 'add'},
           'Accepted sites')
    meta, shapes = load_map()
    check_neighbors(shapes, previous)
    index = Nearby(previous)
    if boundaries:
        from sources.field.dec_city.audit import divisions
        areas = divisions({r['city'] for r in rows(ROOT/'sources/cn/disclosures.csv')}, boundaries, False)

        def where(p):
            coord = point(p)
            return [c for c, (zone, *_) in areas.items() if zone.covers(coord)]

    out, checks, links = [], [], []
    for k, r in cases.items():
        old = history[r['ref']]
        b = old['brand']
        if boundaries:
            expect(where(old) == ['济南市' if k == '26' else r['city']], 'Old city ' + k)
        peer, distance_m = index.nearest(b, old)
        expect(round(distance_m) > 1000, 'Historical gap ' + k)
        row = dict(case=k, ref=old['id'], old_nearest=peer, old_gap_m=f'{distance_m:.3f}',
                   id=r['existing'], shift_m='', footprint_gap_m='', road_m='', nearest='', nearest_m='')
        if k in sites:
            p, road_m = addition(r, sites[k], docs[k], meta, shapes, reg)
            expect(p['id'] not in previous and p['brand'] == b, 'New ID ' + k)
            q = point(p)
            g = shapes[p['source_id']]
            nearest, gap = index.nearest(b, p)
            expect(gap > max(500, int(p['radius_m'])) and
                   not any(j['brand'] == b and distance(j, p) < .5 for j in out), 'Near duplicate ' + k)
            if boundaries:
                expect(where(p) == [r['city']], 'New city ' + k)
            row.update(id=p['id'], shift_m=f'{meters(point(old), q):.3f}',
                       footprint_gap_m=f'{geometry_gap(g, point(old)):.3f}', road_m=f'{road_m:.3f}',
                       nearest=nearest, nearest_m=f'{gap:.3f}')
            if b == 'mcd':
                link = {j: r[j] for j in ('city', 'notice_page', 'notice_row', 'notice_name_sha256')}
                links.append(dict(id=p['id'], case=k, **link))
            out.append(p)
        if k == '58':
            dinghai = previous['add-689b87a0d20b5']
            expect('定海凯虹' in dinghai['name'] and 8.99 < distance(dinghai, p) < 9.00,
                   'Second Kaihong mall')
        if k == '39':
            expect(2.52 < distance(old, history[cases['31']['ref']]) < 2.54, 'Shijiazhuang')
            row['id'] = next(x['id'] for x in checks if x['case'] == '31')
        if k == '36':
            expect(geometry_gap(shapes['way/455340658'], point(old)) < 35 and
                   meta['way/455340658']['addr:street'] == '长江中路' and
                   meta['way/241627576']['addr:housenumber'].removesuffix('号') == '74' and
                   r['address'] == '香港中路72号', 'Qingdao')
        if k == '5':
            expect(shapes['way/1551346368'].covers(point(old)) and
                   meta['way/1551346368']['addr:housenumber'] == '7', 'Opposite side of the street')
        checks.append(row)
    expect(Counter(x['brand'] for x in out) == dict(kfc=7, mcd=10)
           and len({x['id'] for x in out}) == len(out), 'New reference count')
    deliver(HERE/'extra.csv', csv_bytes(EXTRA, sorted(out, key=lambda r: r['id'])), write)
    for file, data in [('checks.csv', checks), ('evidence.csv', links)]:
        deliver(HERE/file, csv_bytes(list(data[0]), data), write)
    print('63 groups, 62 source keys, 17 sites, 3 previously listed, 3 rejected, 1 merged and 39 held.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--boundaries', type=Path)
    cli.add_argument('--bank', type=Path, help='Directory with cmpay and SPDB downloads')
    cli.add_argument('--mcd', type=Path, help='Cache root with cn/ and fields/chinam/')
    cli.add_argument('--locations', type=Path, help='Directory with Overpass responses and checks/')
    cli.add_argument('--write', action='store_true')
    args = cli.parse_args()
    audit(args.write, args.boundaries, args.bank, args.mcd, args.locations)
