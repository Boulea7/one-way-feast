"""Reconcile Japanese market exceptions and December's KFC openings against v1.9.1."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys
from unicodedata import normalize
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.field.base191 import stops
from tools.extra import csv_bytes, deliver
from tools.field_sources import links
from tools.revised_points import EXTRA, REMOVE, addition_id, evidence, reconcile
from tools.verify import distance, expect, rows

HOME = 'sources/field/dec_japan/'
KFC = 'ケンタッキーフライドチキン · '
RELEASE = 'https://japan.kfc.co.jp/news_release/8211'
MLIT = 'https://nlftp.mlit.go.jp/isj/dls/data/24.0a/28201-24.0a.zip'
BLOCK = '28201-別所町別所二丁目-66'
L110 = 'atp:qVcYH0OJICxbRS3ZEuEyPBAj6Ds='
SHA = {
    'himeji.zip': '7d5f0c45c2ac564c7ed04b8e171143913ec8aabcecd55a1a806f24adb6031c18',
    'kfc_jp.geojson': 'd7ae5b398b7c01dda7779dbb65ea1a2ceae71acae587eb6e65bd78697df772e1',
    'mcdonalds_jp.geojson': '3947707245bbba6baa2a3456d154fab08fd0c445a62858dd620b2976f134c522',
}
MALLS = {'J21': (36.31942, 140.32886), 'J22': (26.42130, 127.82359)}
DECISIONS = {2: 'pause', 10: 'restricted', 11: 'check', 17: 'duplicate', 18: 'move',
             19: 'check', 21: 'merge', 22: 'merge', 23: 'merge', 24: 'identify', 25: 'identify'}


def replay(folder, review):
    def checked(path):
        expect(hashlib.sha256(path.read_bytes()).hexdigest() == SHA[path.name], path.name)
        return path

    with ZipFile(checked(folder / 'himeji.zip')) as archive:
        data = archive.read('28201-24.0a/28201_2025.csv').decode('cp932')
        block, = [r for r in csv.reader(data.splitlines())
                  if r[:5] == ['兵庫県', '姫路市', '別所町別所二丁目', '', '66']]
        expect(block[8:10] == ['34.809592', '134.749483'], BLOCK)
    for brand, filename in [('m', 'mcdonalds_jp.geojson'), ('k', 'kfc_jp.geojson')]:
        features = json.loads(checked(folder / 'atp26' / filename).read_bytes())['features']
        points = [dict(id=f['id'], lat=f['geometry']['coordinates'][1],
                       lon=f['geometry']['coordinates'][0], props=f['properties']) for f in features]
        for r in review:
            if not r['old_id'].startswith(brand + '-'):
                continue
            old = r['before']
            point = min(points, key=lambda p: distance(old, p))
            props = point['props']
            expect(point['id'] == r['nearest_atp'] and props['branch'] == r['branch']
                   and props['website'] == r['nearest_url'] and props['addr:full'] == r['atp_address']
                   and all(point[k] == float(r['atp_' + k]) for k in ('lat', 'lon')), r['case'])
        if brand == 'k':
            p, = [p for p in points if 'atp:' + p['id'] == L110]
            expect(p['props']['branch'] == 'エコール・ロゼ店' and p['props']['ref'] == '5139'
                   and p['props']['addr:full'] == '大阪府富田林市向陽台3-1-1'
                   and (p['lat'], p['lon']) == (34.501064, 135.579796), 'L110')


def historic_links(review):
    selected = {r['old_id']: r for r in review}
    linked = {p['source_id']: p for p in rows(ROOT / 'data/lineage.csv.gz')
              if p['source'] == 'fsq' and p['id'] in selected}
    table = []
    for p in rows(ROOT / 'data/inputs/world.csv.gz'):
        if p['source'] != 'fsq' or p['source_id'] not in linked:
            continue
        link = linked[p['source_id']]
        r = selected[link['id']]
        metres = distance(r['before'], p) * 1000
        expect(r['before']['brand'] == p['brand'] and abs(metres - float(link['offset_m'])) < .1,
               r['case'])
        if r['case'] in MALLS:
            expect(metres < 11, r['case'])
        table.append(dict(case=r['case'], old_id=link['id'], fsq=p['source_id'], name=p['name'],
                          address=p['address'], gap_m=f'{metres:.1f}'))
    expect(len(table) == len({p['case'] for p in table}) == 25, 'Historical links')
    return sorted(table, key=lambda p: p['case'])


def compare(old, review):
    extra, remove = [], []
    expect(len(review) == 25, 'Japanese reviews')
    selected = {r['old_id'] for r in review}
    anchors = {p['id']: p['source_id'] for p in rows(ROOT / 'data/lineage.csv.gz')
               if p['id'] in selected and p['source'] == 'osm' and p['disposition'] == 'anchor'}
    for i, r in enumerate(review, 1):
        case, decision = r['case'], r['decision']
        before = r['before'] = old[r['old_id']]
        peer = old.get(r['peer'])
        expect(case == f'J{i:02}' and decision == DECISIONS.get(i, 'omit')
               and before['country'] == 'JP' and before['brand'] == ('mcd' if i <= 18 else 'kfc')
               and before['address'] == r['old_address'] and r['osm'] == anchors.get(before['id'], ''), case)
        atp = dict(lat=r['atp_lat'], lon=r['atp_lon'])
        expect(round(distance(before, atp) * 1000, 2) == float(r['gap_m']), case)
        if i not in (18, 24, 25):
            expect(peer['brand'] == before['brand'] and peer['name'].endswith(' · ' + r['branch'])
                   and distance(peer, atp) < .001, case)
        else:
            expect(not r['peer'], case)
        if case in MALLS:
            lat, lon = MALLS[case]
            centre = dict(lat=lat, lon=lon)
            expect(distance(before, centre) < .1 and distance(peer, centre) > .4, case)

        osm = 'https://www.openstreetmap.org/' + r['osm'] if r['osm'] else ''
        proof = dict(reason=r['reason'], url=r['proof'], review_file=HOME + 'review.csv',
                     second_url=links(r['other'], r['more'], osm))
        if decision in ('omit', 'pause', 'duplicate'):
            remove.append(dict(id=before['id'], action='omit', **proof,
                               same_as=r['peer'] if decision == 'duplicate' else ''))
            continue
        if decision == 'merge':
            remove.append(dict(id=peer['id'], action='omit', same_as=before['id'], **proof))
        item = dict(before, **proof, action='edit', review_id=case, radius_m='', source='osm',
                    source_id=r['osm'], precision='poi', flags='fieldcheck|poi', basis='品牌店页与原商铺点')
        if decision == 'restricted':
            item.update(name='マクドナルド · 横須賀基地店', address='本町１－１ 米海軍横須賀基地内',
                        flags='fieldcheck|poi|restricted', basis='品牌招聘页列明基地入门管制')
        elif decision == 'check':
            item.update(address=('千葉県大網白里市' if i == 11 else '青森県むつ市') + before['address'],
                        flags='fieldcheck|poi|check', basis='不同名录的同址记录，营业状态待核')
        elif decision == 'move':
            expect(r['nearest_atp'] == '45jVITKJJU0mxkiwWhd2XNySv2M=' and r['nearest_url'].endswith('/28708'), case)
            item.update(name='マクドナルド · ' + r['branch'], address=r['atp_address'], action='move',
                        lat=f"{float(atp['lat']):.7f}", lon=f"{float(atp['lon']):.7f}",
                        source='atp', source_id='atp:' + r['nearest_atp'], url=r['nearest_url'],
                        second_url=links(r['proof'], r['more']), basis='品牌店页、招聘公告和 ATP 新址')
        else:
            expect(r['proof'] == r['nearest_url'], case)
            item.update(name=KFC + r['branch'], address=r['atp_address'].replace('泉南市泉南市', '泉南市'))
        extra.append(item)
    return extra, remove


def openings(old):
    path = HERE / 'announcement.csv'
    expect(hashlib.sha256(path.read_bytes()).hexdigest() ==
           'fc03d94d282b81ddc6ea4df9399a0bd1d624c33107653100cb833356ae7e5cde', 'KFC release')
    candidates = [p for p in old.values() if p['brand'] == 'kfc' and p['country'] == 'JP']
    crosswalk = []
    for r in rows(path):
        name = KFC + r['store']
        matches = [p for p in candidates if p['name'] == name]
        expect(r['url'] == RELEASE, name)
        if matches:
            point, = matches
            origin = 'v1.9.1'
        elif r['store'] == 'エコール・ロゼ店':
            origin = 'dec_locator26/L110'
            point = dict(brand='kfc', source='atp', source_id=L110, city='富田林市',
                         address='向陽台3-1-1', lat='34.5010640', lon='135.5797960')
            point['id'] = addition_id(point)
        else:
            expect(r['store'] == 'イオンタウン姫路別所店' and r['address'] == '兵庫県姫路市別所町別所2-66', name)
            origin = 'dec_japan'
            point = addition = dict(brand='kfc', source='mlit', source_id=BLOCK, city='姫路市', country='JP',
                                    address='別所町別所2-66', name=name, lat='34.8095920', lon='134.7494830',
                                    url='https://search.kfc.co.jp/points/5149', second_url=links(RELEASE, MLIT),
                                    precision='block', action='add', flags='fieldcheck|block|check', radius_m='',
                                    basis='日本肯德基公告与分店页、国土交通省街区代表点',
                                    reason='公告列12月29日开业，官网5149门牌一致。仅定位到街区，柜台位置待核。',
                                    review_id='5149', review_file=HOME + 'announcement.csv')
            point['id'] = addition_id(point)
        address = normalize('NFKC', point['city'] + point['address']).replace('丁目', '-')
        expect(address in normalize('NFKC', r['address']), name)
        nearest = min(candidates, key=lambda p: distance(point, p))
        gap = distance(point, nearest)
        expect(origin == 'v1.9.1' or (gap > 3 and point['id'] not in old), name)
        crosswalk.append(dict(date=f"2026-12-{int(r['day']):02}", store=r['store'], address=r['address'],
                              origin=origin, id=point['id'], city=point['city'], route_address=point['address'],
                              nearest_191=nearest['id'], gap_m=f'{gap * 1000:.2f}'))
    expect(Counter(r['origin'] for r in crosswalk) == {'v1.9.1': 16, 'dec_locator26/L110': 1, 'dec_japan': 1}
           and len({p['id'] for p in crosswalk}) == 18, 'KFC coverage')
    return addition, crosswalk


def run(write=False, source=None):
    old = {p['id']: p for p in stops()}
    review = list(rows(HERE / 'review.csv'))
    extra, remove = compare(old, review)
    if source:
        replay(source, review)
    history = historic_links(review)
    addition, crosswalk = openings(old)
    extra.append(addition)
    removed = {p['id']: p for p in remove}
    for p in remove:
        evidence(p)
    live = reconcile(old, removed, extra)
    expect(Counter(p['action'] for p in removed.values()) == dict(omit=19, edit=8, move=1)
           and sum(bool(p['same_as']) for p in removed.values()) == 4
           and len(live) == len(old) - 18, 'Japan decisions')
    deliver(HERE / 'historic.csv', csv_bytes(list(history[0]), history), write)
    deliver(HERE / 'crosswalk.csv', csv_bytes(list(crosswalk[0]), crosswalk), write)
    deliver(HERE / 'extra.csv', csv_bytes(EXTRA, sorted(extra, key=lambda p: p['id'])), write)
    deliver(HERE / 'remove.csv', csv_bytes(REMOVE, [removed[k] for k in sorted(removed)]), write)
    print('Japan: 25 reviews, 19 omissions, 8 edits, 1 move, 1 addition. KFC release: 16 existing + 2 new.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--source', type=Path, help='Local folder containing atp26/ and himeji.zip')
    args = parser.parse_args()
    run(args.write, args.source)
