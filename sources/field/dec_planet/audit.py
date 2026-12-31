"""Offline check of the 29 December Planet follow-up, against v1.8.1."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from math import cos, radians
from pathlib import Path
import re
import sys

from shapely import Point, from_wkt
from shapely.affinity import scale

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures
from sources.field.base181 import stops
from sources.field.dec_osm.audit import emit, nearest, read
from sources.osm import collect
from tools.revised_points import EXTRA, REMOVE, addition_id, validate
from tools.verify import distance

OLD = 'm-d59e8b2ea1f53'
CARL = 'node/6136462268'
REVIEW = 'sources/field/dec_planet/review.csv'


def check_sources(review, html, snapshot):
    cn = {(r['city'], r['page'], r['row']): r for r in read(ROOT/'sources/cn/notice-lookup.csv')}
    matches = {}
    for sid, city, page, row, name in [
            ('node/14525895701', '泰州市', '1', '8', '麦当劳泰州天虹购物中心餐厅'),
            ('way/1598091439', '北京市', '43', '10', '麦当劳北京王佐路得来速餐厅')]:
        record = cn[city, page, row]
        assert record['name_sha256'] == disclosures.sha(name) and record['link_codes'] == '1'
        assert review[sid]['url'] == disclosures.url(city, int(page))
        matches[sid] = dict(case=sid, city=city, notice_page=page, notice_row=row,
                            notice_name_sha256=record['name_sha256'])
    br = [r for r in read(ROOT/'sources/br/candidates.csv')
          if r['brand_list'] == 'tuesday19' and r['item'] == '146']
    assert len(br) == 1 and br[0]['city'] == 'Campinas' and br[0]['evidence'] == 'brand_only'
    assert br[0]['osm_url'] == collect.OSM + review['node/14527028207']['sites']
    if html:
        assert hashlib.sha256(html.read_bytes()).hexdigest() == snapshot['norway_restaurants_html_sha256']
        block = re.search(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
                          html.read_text(), re.S)
        stores = json.loads(block[1])
        assert len(stores) == 5
        assert {(p['name'].strip(), p['address']['streetAddress']) for p in stores} == {
            (r['name'], r['address']) for r in review.values() if r['country'] == 'NO'}
    return matches


def landmarks():
    shapes, tags = {}, defaultdict(dict)
    for filename in ('sites.csv', 'changed.csv'):
        for row in read(HERE/filename):
            sid = row['place'].removeprefix(collect.OSM)
            geo = from_wkt(row['coord'])
            assert shapes.setdefault(sid, geo) == geo
            tags[sid][row['key'].split('/Key:')[-1]] = row['value']
    previous = tags['way/44172000']
    assert (previous['disused:amenity'], previous['disused:brand'], previous['addr:housenumber']) == (
        'fast_food', "McDonald's", '45')
    assert tags['node/14531134877']['amenity'] == 'fast_food'
    assert tags['node/12647263603']['name'] == 'Fly Chicken'
    assert (tags[CARL]['addr:street'], tags[CARL]['addr:housenumber']) == ('Trondheimsveien', '133')
    return shapes


def shortlist(baseline, shapes):
    old = list(read(ROOT/'data/inputs/world.csv.gz'))
    osm = {r['source_id']: r for r in old if r['source'] == 'osm'}
    assert len(old) == 265246 and len(osm) == 54573
    mapping = {r['source_id']: r for r in read(ROOT/'data/lineage.csv.gz') if r['source'] == 'osm'}
    assert osm.keys() <= mapping.keys() and mapping['way/44172000']['id'] == OLD
    assert not any(r['brand'] == 'kfc' and r['country'] == 'NO' for r in baseline)
    rows = list(read(HERE/'delta.csv.gz'))
    assert len(rows) == len({r['place'] for r in rows}) == 142
    assert sum(bool(r['qid']) for r in rows) == 131
    points, prior, skipped = {}, {}, {}
    for r in rows:
        assert '2026-12-26T23:00:00' < r['updated'] <= '2026-12-29T13:00:00'
        result = collect.candidate(r, set())
        if isinstance(result, str):
            skipped[r['place']] = result
            continue
        p = dict(zip(collect.FIELDS, result))
        sid = p['source_id']
        if sid in osm:
            prior[sid] = distance(p, osm[sid])*1000
        else:
            points[sid] = p
    assert skipped == {collect.OSM+'node/4488554706': 'changed_or_unrelated_brand'}
    assert len(prior) == 87 and round(max(prior.values()), 2) == 108.13
    assert {collect.OSM+k for k in prior.keys() | points.keys()} == {
        l.strip()[1:-1] for l in (HERE/'flags.rq').read_text().splitlines() if l.strip().startswith('<https:')}
    assert [(r['place'], r['val']) for r in read(HERE/'flags.csv')] == [
        (collect.OSM+'node/14528396156', '2026-12-29')]
    no = {}
    for row in read(HERE/'norway.csv'):
        p = dict(zip(collect.FIELDS, collect.candidate(row, set())))
        assert p['brand'] == 'kfc'
        no[p['source_id']] = p
    unmatched = no.keys() - points.keys()
    assert len(no) == 4 and unmatched == {'node/10711495313', 'node/14480809710'}
    for sid in unmatched:
        assert mapping[sid]['disposition'] == 'unmatched_market' and not mapping[sid]['id']
    assert all(no[k] == points[k] for k in no.keys() & points.keys())
    points.update(no)
    pt = shapes[CARL]
    points[CARL] = dict(brand='kfc', lat=f'{pt.y:.7f}', lon=f'{pt.x:.7f}', source_id=CARL)
    selected = {}
    for brand in ('kfc', 'mcd'):
        batch = [p for p in points.values() if p['brand'] == brand]
        live = nearest(batch, brand, baseline, 'id')
        raw = nearest(batch, brand, old, 'source_id')
        for p, (rid, m), (sid, gap) in zip(batch, live, raw):
            if m > 350:
                p.update(nearest_id=rid, nearest_m=m, input_id=sid, input_m=gap)
                selected[p['source_id']] = p
    assert len(points)-len(selected) == 38 and len(selected) == 19
    assert no.keys() <= selected.keys()
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Rebuild checks, extra and remove CSV')
    parser.add_argument('--norway-html', type=Path, help='Optional cached Norwegian locator HTML')
    parser.add_argument('--campaign', type=Path, help='Optional cached MCD China campaign HTML')
    args = parser.parse_args()
    if args.campaign:
        from sources.field.chinam.audit import CAMPAIGN, table
        assert table(args.campaign, CAMPAIGN, 5084)[3335] == [
            '泰州天虹购物中心餐厅', '医药高新技术产业开发区药城大道797号一层L101号商铺']
    snapshot = json.loads((HERE/'snapshot.json').read_text())
    for filename, sha in snapshot['saved_sha256'].items():
        assert hashlib.sha256((HERE/filename).read_bytes()).hexdigest() == sha
    baseline = sorted(stops(), key=lambda p: p['id'])
    existing = {p['id']: p for p in baseline}
    assert len(existing) == len(baseline) == 66718
    shapes = landmarks()
    points = shortlist(baseline, shapes)
    rows = list(read(HERE/'review.csv'))
    review = {r['source_id']: r for r in rows}
    assert len(rows) == len(points) and review.keys() == points.keys()
    assert Counter(r['action'] for r in rows) == {'hold': 7, 'move': 1, 'add': 11}
    linked = check_sources(review, args.norway_html, snapshot)
    checks, extra, remove = [], [], []
    fields = 'source_id brand lat lon nearest_id nearest_m input_id input_m'.split()
    for sid, r in review.items():
        p = points[sid]
        x, y = float(p['lon']), float(p['lat'])
        distances = [scale(shapes[k], 111195*cos(radians(y)), 111195, origin=(x, y))
                     .distance(Point(x, y)) for k in r['sites'].split()]
        checks.append(dict({k: p[k] for k in fields}, site_m='|'.join(f'{m:.1f}' for m in distances)))
        if r['action'] == 'hold':
            continue
        assert distances and min(distances) < 60 and max(distances) < 150
        if r['country'] == 'BR' or sid in ('node/14525178921', 'node/14527864029'):
            assert distances[0] == 0
        precision = 'building' if sid == CARL else 'poi'
        item = {k: r.get(k, '') for k in EXTRA}
        item.update(brand=p['brand'], lat=p['lat'], lon=p['lon'], source='osm',
                    precision=precision, flags='fieldcheck|'+precision,
                    review_id=sid, review_file=REVIEW,
                    second_url='|'.join(filter(None, [collect.OSM+sid, r['second_url']])))
        if r['action'] == 'move':
            assert sid == 'node/14531134877' and p['nearest_id'] == OLD
            assert round(distance(p, existing[OLD])*1000, 2) == 2445.08
            item['id'] = OLD
            remove.append({k: item.get(k, '') for k in REMOVE})
        else:
            item['id'] = addition_id(item)
            assert item['id'] not in existing
        validate(item)
        assert all(distance(p, q) > .350 for q in extra if p['brand'] == q['brand'])
        extra.append(item)
    assert len({p['id'] for p in extra}) == 12
    assert Counter(p['brand'] for p in extra if p['action'] == 'add') == {'kfc': 6, 'mcd': 5}
    emit(HERE/'checks.csv', fields+['site_m'], checks, args.write)
    emit(HERE/'extra.csv', EXTRA, sorted(extra, key=lambda p: p['id']), args.write)
    evidence = [dict(id=r['id'], **linked[r['source_id']]) for r in extra if r['country'] == 'CN']
    assert len(evidence) == 2
    emit(HERE/'evidence.csv', list(evidence[0]), evidence, args.write)
    emit(HERE/'remove.csv', REMOVE, remove, args.write)
    print('Planet: 142 edits, 1 rejected, 87 prior, 38 nearby, 16 reviewed + 3 Oslo. '
          '11 additions, 1 move, 7 held.')


if __name__ == '__main__':
    main()
