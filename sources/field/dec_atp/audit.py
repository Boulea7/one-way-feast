"""Recompute the ATP delta from pinned members or replay the small evidence table."""

import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
from pathlib import Path
import sys
from unicodedata import normalize

import numpy as np
from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely import from_wkt, Point, transform

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.atp.collect import COLUMNS, extract, read_features

R = 6371.0088
EVIDENCE = ['spider', 'brand', 'source_id', 'lat', 'lon', 'country', 'city', 'address',
            'name', 'updated', 'ref', 'has_hours', 'nearest_km']


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def get_delta(previous):
    """Only output the small positive ID difference, never raw member responses."""
    for line in (HERE / 'members.txt').read_text().splitlines():
        spider, _, _, size, digest = line.split()
        data = HERE / '.local' / f'{spider}.geojson'
        assert data.stat().st_size == int(size) and sha256(data.read_bytes()).hexdigest() == digest
        with data.open('rb') as f:
            for date, feature in read_features(f, True):
                values = extract(feature, spider, date, Counter())
                if not values or values[3] == '':
                    continue
                row = dict(zip(COLUMNS, values, strict=True))
                row['source_id'] = 'atp:' + row['source_id']
                if row['source_id'] in previous:
                    continue
                row['spider'] = spider
                row['has_hours'] = str(int(bool(feature['properties'].get('opening_hours'))))
                for field in ['lat', 'lon']:
                    row[field] = f'{row[field]:.7f}'
                yield {k: row.get(k, '') for k in EVIDENCE}


def xyz(rows):
    a, b = np.radians([[float(row['lat']), float(row['lon'])] for row in rows]).T
    return np.stack((np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)), axis=1)


def km(chord):
    return 2 * R * np.arcsin(chord / 2)


def clean(s):
    return ''.join(c for c in normalize('NFKC', s).casefold() if c.isalnum())


def local(geom, lat, lon):
    crs = f'+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84'
    tr = Transformer.from_crs('EPSG:4326', crs, always_xy=True)
    return transform(geom, tr.transform, interleaved=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--members', action='store_true', help='Verify extraction from the selected ZIP members')
    args = parser.parse_args()
    previous = {r['source_id'] for p in ('world', 'unlocated')
                for r in read(ROOT / f'data/inputs/{p}.csv.gz') if r['source'] == 'atp'}
    baseline = list(read(ROOT / 'data/revised/stops.csv'))
    stations = {b: [r for r in baseline if r['brand'] == b] for b in ('mcd', 'kfc')}
    trees = {b: cKDTree(xyz(s)) for b, s in stations.items()}
    delta = list(get_delta(previous)) if args.members else list(read(HERE / 'delta.csv'))
    for row in delta:
        assert row['source_id'] not in previous
        chord, _ = trees[row['brand']].query(xyz([row])[0])
        measured = f'{km(chord):.6f}'
        if args.members:
            row['nearest_km'] = measured
        else:
            assert measured == row['nearest_km']
    if args.members:
        assert delta == list(read(HERE / 'delta.csv'))
    inputs = {d['source_id']: d for d in delta}
    assert len(inputs) == len(delta)
    geometries = {r['osm_url'].split('/')[-1]: from_wkt(r['wkt']) for r in read(HERE / 'geometry.csv')}
    review = list(read(HERE / 'review.csv'))
    assert len(review) == len({r['atp_id'] for r in review}) == len({r['review_id'] for r in review})
    addrs = {(r['brand'], r['country'], clean(r['address'])) for r in baseline if r['address']}
    refs = {(r['brand'], r['country'], r['ref']) for r in baseline if r['ref']}
    for row in review:
        key, b, c = row['atp_id'], row['brand'], row['country']
        src = inputs[key]
        assert row['review_id'] == b[0] + '-' + sha256(key.encode()).hexdigest()[:13]
        assert (src['brand'], src['spider'], src['updated'], src['ref'], src['has_hours']) == (
            b, row['spider'], row['atp_date'], row['ref'], '1')
        assert (src['lat'], src['lon'], src['country']) == (row['raw_lat'], row['raw_lon'], row['raw_country'])
        assert c == src['country'] or (c, src['country'], row['ref']) == ('AD', 'ES', '34K370')
        assert row['decision'] == 'propose' and row['address'] and row['url'].startswith('https://')
        lat, lon = float(row['lat']), float(row['lon'])
        if row['osm_way']:
            g = geometries[row['osm_way']]
            distance = local(g, lat, lon).distance(Point(0, 0))
            assert f'{distance:.2f}' == row['gap_m'] and distance < 15
        if row['precision'] == 'building':
            assert row['source'] == 'osm' and row['source_id'] == 'way/412778544'
            assert row['osm_way'] == '412778544' and g.contains(Point(lon, lat))
            assert g.centroid.distance(Point(lon, lat)) < 1e-7
            print('Original distance to mall (m)', local(g, src['lat'], src['lon']).distance(Point(0, 0)))
            print('Farthest outline vertex (m)', np.linalg.norm(local(g, lat, lon).exterior.coords, axis=1).max())
        else:
            assert row['precision'] == 'poi' and row['source_id'] == key and row['source'] == 'atp'
            if row['osm_way'] == '1003998955':
                assert g.contains(Point(lon, lat)) and (row['lat'], row['lon']) == (src['lon'], src['lat'])
            else:
                assert (row['lat'], row['lon']) == (src['lat'], src['lon'])
        chord, idx = trees[b].query(xyz([row])[0])
        assert km(chord) > .9 and stations[b][idx]['id'] == row['nearest_id']
        assert abs(km(chord) - float(row['nearest_km'])) < 1e-5
        for seen, field in [(addrs, clean(row['address'])), (refs, row['ref'])]:
            if field:
                assert (b, c, field) not in seen, (row['review_id'], field)
                seen.add((b, c, field))
    for b in trees:
        batch = [r for r in review if r['brand'] == b]
        points = xyz(batch)
        pairs = cKDTree(points).query_pairs(.9 / R)
        for i, j in pairs:
            assert {batch[i]['name'], batch[j]['name']} == {'KFC · THE REST VILLAGE OB', 'KFC · THE REST VILLAGE IB'}
            print('Rest area pair (m)', km(np.linalg.norm(points[i] - points[j])) * 1000)
    print('Positive delta', Counter(r['brand'] for r in delta))
    print('Over 500 m', Counter(r['brand'] for r in delta if float(r['nearest_km']) > .5))
    print('Proposals', Counter(r['brand'] for r in review), len({r['country'] for r in review}), 'country codes')


if __name__ == '__main__':
    main()
