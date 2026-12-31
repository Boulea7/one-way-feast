"""Audit the 82 comparisons with the v1.9.0 roster, then rebuild their route changes."""
from collections import Counter
from pathlib import Path
import argparse
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.field.base190 import stops
from sources.field.dec_centres.ae import verify as ae
from sources.field.dec_centres.india import verify as india
from sources.field.dec_centres.vn import verify as vn
from sources.field.dec_recheck.audit import rows
from tools.extra import csv_bytes, deliver
from tools.field_sources import links
from tools.revised_points import EXTRA, REMOVE, addition_id, evidence, validate
from tools.verify import expect

HOME = 'sources/field/dec_centres/'
MAP = 'https://www.openstreetmap.org/'
DALMA = 'm-a6ed83b6d1f6f'
SMART = ('https://tuyendung.kfcvietnam.com.vn/danh-sach-tuyen-dung?pagenumber=2&province=376',
         'https://shopeefood.vn/ha-noi/ga-ran-kfc-vincom-smart-city')


def inventory():
    # Rebuild before applying this batch so inserting a row cannot shift its own baseline.
    baseline = stops()
    ae.verify(ROOT, baseline)
    vn.run(ROOT, baseline)
    indian = india.verify()
    india.compare(indian, current=baseline)
    extra, removed = [], []

    def add(folder, case, r, brand, country, name, basis, url, urls, source, ref, precision, reason, check):
        point = dict(brand=brand, country=country, name=name, action='add', source=source,
                     source_id=ref, precision=precision, url=url, second_url=links(*urls),
                     reason=reason, basis=basis, review_id=f'centres-{folder}-{case}',
                     flags='fieldcheck|' + precision + ('|check' if check else ''),
                     review_file='|'.join(HOME + folder + '/' + s for s in ('review.csv', 'places.geojson')),
                     **{k: r[k] for k in ('city', 'address', 'lat', 'lon', 'radius_m')})
        point['id'] = addition_id(point)
        validate(point)
        extra.append(point)
        return point['id']

    buildings = {f['id'] for f in json.loads((HERE / 'india/places.geojson').read_text())['features']
                 if f['properties'].get('building')}
    for r in indian:
        if r['decision'] != 'check':
            continue
        key = r['key']
        ref = r['osm']
        add('india', key, r, 'mcd', 'IN', "McDonald’s · " + r['branch'],
            f"运营方 {r['operator']} 的门店资料 {key}、商场地址和地图",
            r['brand_url'], [r['evidence'], r['additional'], MAP + ref], 'osm', ref,
            'building' if ref in buildings else 'block', r['basis'], True)

    for r in rows(HERE / 'ae/review.csv'):
        if r['decision'] == 'suspect':
            expect(r['old_case'] == DALMA and float(r['edge_m']) > 12000, 'Dalma Mall')
            omission = dict(id=DALMA, reason=r['reason'], url=r['operator'], same_as='', action='omit',
                            review_file=HOME + 'ae/review.csv|' + HOME + 'ae/places.geojson',
                            second_url=links(r['other'], r['osm']))
            evidence(omission)
            removed.append(omission)
        if r['decision'] != 'add':
            continue
        mall = {'Wahat Hili Mall u/c': 'Hili Mall', 'Mall of Al Ain': 'Al Ain Mall'}.get(r['mall'], r['mall'])
        add('ae', r['site'].split('/')[1], r, 'kfc', 'AE', 'KFC · ' + mall, '商场餐饮目录、分店地址和地图',
            r['operator'], [r[k] for k in ('directory', 'other', 'more', 'osm')],
            'osm', r['site'], r['precision'], r['reason'], r['precision'] == 'block')

    for r in rows(HERE / 'vn/review.csv'):
        key = r['case']
        note = r['reason']
        urls = [r['second_url'], MAP + r['osm']]
        if key == '5':
            # Supplement the initial review. A recruitment advert alone cannot show opening.
            urls.extend(SMART)
            note = '品牌招聘与外送菜单均列三楼 L3-26，Vincom 也列出该店。品牌汇总页缺此店，按商场范围待核。'
        basis = '肯德基招聘地点、商场名录和地图' if r['second_url'] else '肯德基招聘地点与地图'
        code = add('vn', key, r, 'kfc', 'VN', r['name'], basis, r['url'], urls, r['source'],
                   r['source_id'], r['precision'], note, key in {'1', '5', '7', '8', '9'})
        expect(code == r['id'], 'Unexpected Vietnam ID ' + key)
    expect([r['id'] for r in removed] == [DALMA], 'Unexpected withdrawals')
    expect(Counter(r['country'] for r in extra) == {'IN': 7, 'AE': 5, 'VN': 9}, 'Country totals')
    ids = {r['id'] for r in extra}
    expect(len(ids) == 21 and not ids.intersection(r['id'] for r in baseline), 'Repeated station')
    return sorted(extra, key=lambda r: r['id']), removed


def run(write=False):
    extra, removed = inventory()
    deliver(HERE / 'extra.csv', csv_bytes(EXTRA, extra), write)
    deliver(HERE / 'remove.csv', csv_bytes(REMOVE, removed), write)
    print('Three markets: 82 cases, 21 additions and one unassigned old address set aside.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    run(parser.parse_args().write)
