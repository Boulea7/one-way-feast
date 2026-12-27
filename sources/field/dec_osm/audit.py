"""Recreate the December OSM shortlist and validate the manual evidence register."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
from collections import Counter

import numpy as np
from scipy.spatial import cKDTree
from shapely import from_wkt, Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT))
from sources.osm import collect
from sources.cn import disclosures
from tools.revised_points import addition_id, validate, EXTRA


def read(path):
    with (gzip.open if path.suffix == '.gz' else open)(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def vectors(rows):
    a, b = np.radians([(float(r['lat']), float(r['lon'])) for r in rows]).T
    return np.column_stack([np.cos(a)*np.cos(b), np.cos(a)*np.sin(b), np.sin(a)])


def nearest(points, brand, sample, key):
    rows = [r for r in sample if r['brand'] == brand]
    chord, indices = cKDTree(vectors(rows)).query(vectors(points))
    distances = 12742017.6*np.arcsin(np.clip(chord/2, 0, 1))
    return [(rows[j][key], round(dist)) for j, dist in zip(indices, distances)]


def shortlist():
    snapshot = json.loads((HERE/'snapshot.json').read_text())
    for filename, sha in snapshot['saved_sha256'].items():
        assert hashlib.sha256((HERE/filename).read_bytes()).hexdigest() == sha
    rows = list(read(HERE/'delta.csv.gz'))
    assert len(rows) == len({r['place'] for r in rows}) == 550
    assert Counter(r['qid'] for r in rows) == {'Q38076': 383, 'Q524757': 143, '': 24}
    old = list(read(DATA/'inputs/world.csv.gz'))
    ids = {r['source_id'] for r in old if r['source'] == 'osm'}
    assert len(ids) == 54573
    assert ids <= {r['source_id'] for r in read(DATA/'lineage.csv.gz') if r['source'] == 'osm'}
    stops = list(read(DATA/'revised/stops.csv'))
    assert len(stops) == 66415
    grouped = {'mcd': [], 'kfc': []}
    counts = Counter()
    for r in rows:
        assert '2026-12-18T23:00:00' < r['updated'] <= '2026-12-26T23:00:00'
        candidate = collect.candidate(dict(r, region='', ref=''), set())
        if isinstance(candidate, str):
            counts[candidate] += 1
            continue
        p = dict(zip(collect.FIELDS, candidate))
        if p['source_id'] in ids:
            counts['prior_osm'] += 1
            continue
        grouped[p['brand']].append(p)
    points = {}
    for brand, batch in grouped.items():
        route = nearest(batch, brand, stops, 'id')
        all_sources = nearest(batch, brand, old, 'source_id')
        for p, (rid, dist), (sid, gap) in zip(batch, route, all_sources):
            if dist <= 350:
                counts['near'] += 1
                continue
            p.update(nearest_id=rid, nearest_m=str(dist), input_id=sid, input_m=str(gap))
            points[p['source_id']] = p
    assert len(points) == 46 and not list(read(HERE/'status.csv'))
    assert set(collect.OSM+k for k in points) == {l.strip()[1:-1] for l in
            (HERE/'status.rq').read_text().splitlines() if l.strip().startswith('<https:')}
    assert counts == {'prior_osm':433, 'near':67, 'changed_or_unrelated_brand':4}
    print(dict(counts), 'review', len(points))
    return points, stops


def emit(path, fields, rows, write):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    data = buf.getvalue().encode()
    if write:
        path.write_bytes(data)
    assert path.read_bytes() == data, path


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true', help='Recreate extra.csv only')
    cli.add_argument('--notices', type=Path, help='Optional local source cache for two MCD China names')
    args = cli.parse_args()
    points, stops = shortlist()
    existing = {r["id"] for r in stops}
    review = list(read(HERE/'review.csv'))
    assert len(review) == len(points) and set(points) == {r['source_id'] for r in review}
    malls = {r['place'].split('.org/')[-1]: from_wkt(r['coord']) for r in read(HERE/'malls.csv')}
    directory = {r['id']: r for r in read(ROOT/'sources/regional/cn-kfc.csv')}
    if args.notices:
        from sources.field.chinam.audit import notices
        pages, counts = notices(args.notices, {r['city']: r for r in read(ROOT/'sources/cn/disclosures.csv')})
    linked = [directory[r['regional_id']] for r in review if r['regional_id']]
    prior_kfc = nearest(linked, 'kfc', stops, 'id')
    assert len(linked) == len({r['id'] for r in linked}) == 8
    assert all(m > 1300 for _, m in prior_kfc)
    additions = []
    for row in review:
        p = points[row['source_id']]
        assert all(row[k] == p[k] for k in ('brand','lat','lon','nearest_id','nearest_m','input_id','input_m'))
        assert row['reason'] and row['decision'] in ('hold', 'duplicate', 'add')
        if row['decision'] != 'add':
            continue
        if row['mall']:
            assert malls[row['mall']].covers(Point(float(p['lon']), float(p['lat'])))
        if row['regional_id']:
            item = directory[row['regional_id']]
            assert item['decision'] == 'restaurant_name'
            gap = np.linalg.norm(np.diff(vectors([p, item]), axis=0))*6371008.8
            assert gap < 850
        if row['notice_row']:
            city = row['city']
            assert row['url'] == disclosures.url(city, 2)
            # The two source pages use a shortened name for one mall.
            expected = '麦当劳' + city.removesuffix('市') + row['address'].removeprefix('银地') + '餐厅'
            assert disclosures.sha(expected) == row['notice_name_sha256']
            if args.notices:
                h = row['notice_name_sha256']
                assert pages[city, 2][int(row['notice_row'])-1][0] == h and counts[h] == 1
        key = addition_id(p)
        assert key not in existing
        existing.add(key)
        item = {k:row[k] for k in ('brand','lat','lon','country','city','address','name','source_id',
                                 'url','reason','basis')}
        item.update(id=key, source='osm', precision='poi', action='add', flags='fieldcheck|poi',
                    radius_m='', review_id=row['source_id'], review_file='sources/field/dec_osm/review.csv',
                    second_url=collect.OSM+row['source_id'])
        validate(item)
        additions.append(item)
    assert Counter(r['decision'] for r in review) == {'add':21, 'hold':24, 'duplicate':1}
    assert Counter(r['brand'] for r in additions) == {'kfc':13, 'mcd':8}
    assert sum(r['country'] == 'CN' for r in additions) == 10
    for brand in ('kfc','mcd'):
        batch = [p for p in additions if p['brand'] == brand]
        assert not cKDTree(vectors(batch)).query_pairs(350/6371008.8)
    emit(HERE/'extra.csv', EXTRA, sorted(additions,key=lambda x:x['id']), args.write)
    print('OSM additions', dict(Counter(p['brand'] for p in additions)), 'CN',
          sum(p['country']=='CN' for p in additions))


if __name__ == '__main__':
    main()
