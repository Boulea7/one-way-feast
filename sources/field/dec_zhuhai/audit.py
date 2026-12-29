"""Replay two city-label edits using the source lineage and a clipped OSM boundary."""
import argparse
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

from shapely.geometry import Point, box, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from tools.fieldcheck import merge
from tools.revised_points import EXTRA, REMOVE, csv_bytes, expect, validate

DATA = ROOT / 'data'
CASES = {
    'm-b4a3080c99578': ('82c80210-f67a-426c-98f3-782f86e5a1b1', '4ed78e1329c216b5c8b4e57c', '拱北迎宾广场'),
    'm-bfbf6d288a40b': ('8cd41243-dbe3-4f5f-8b76-214b2e36617a', '4e037ac1ae6099b226e2ecee', '中国广东省珠海市香州区明珠南路1389号'),
}
FILES = '|'.join('sources/field/dec_zhuhai/' + f for f in ('review.csv', 'area.geojson'))


def rows(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def boundary(cache):
    raw = (HERE / 'area.geojson').read_bytes()
    expect(sha256(raw).hexdigest() == 'df8ec62a504726e3768797fcc368ed57417f5d9d33b42450a4ffa4cbf15b5f34',
           'Changed Zhuhai landmark')
    feature = json.loads(raw)
    area = shape(feature['geometry'])
    expect(area.is_valid and not area.is_empty, 'Invalid city boundary')
    if cache:
        from sources.field.dec_city.audit import DISCLOSURES, divisions
        cities = {r['city'] for r in rows(DISCLOSURES)}
        g, ident, subtype, osm = divisions(cities, cache, False)['珠海市']
        expect((ident, subtype, osm) == (feature['id'], 'county', 'r3464829@103'), 'Changed source')
        expect(area.equals(g.intersection(box(*feature['properties']['clip']))), 'Changed clip')
    return area


def audit(write, cache):
    area = boundary(cache)
    previous = {r['id']: r for r in rows(DATA / 'revised/stops.csv')
                if r['country'] == 'CN' and r['region'] == 'Guangdong' and r['city'] == 'Macau'}
    expect(previous.keys() == CASES.keys(), 'Unexpected city conflict')
    sources = {(src, sid) for anchor, peer, _ in CASES.values() for src, sid in
               [('overture', anchor), ('fsq', peer)]}
    links = {(r['source'], r['source_id']): (r['id'], r['disposition'], float(r['offset_m']))
             for r in rows(DATA / 'lineage.csv.gz') if r['id'] in CASES}
    expect(links.keys() == sources, 'Different source membership')
    raw = {(r['source'], r['source_id']): r for r in rows(DATA / 'inputs/world.csv.gz')
           if (r['source'], r['source_id']) in sources}
    expect(raw.keys() == sources, 'Incomplete sources')
    extra, remove, review = [], [], []
    for key, (anchor, peer, address) in CASES.items():
        p = previous[key]
        expect((p['brand'], p['address'], p['flags'], p['sources']) ==
               ('mcd', address, 'check', 'overture|fsq'), key)
        expect(area.contains(Point(float(p['lon']), float(p['lat']))), key + ' outside Zhuhai')
        for source, sid, disposition in [('overture', anchor, 'anchor'), ('fsq', peer, 'linked')]:
            r = raw[source, sid]
            expect(links[source, sid] == (key, disposition, 0.), key + ' lineage')
            expect(all(r[k] == p[k] for k in ['brand', 'country', 'address', 'lat', 'lon'])
                   and r['geo_country'] == 'CN', key + ' input')
        a, b = raw['overture', anchor], raw['fsq', peer]
        expect(a['city'] == 'Macau' and b['city'].casefold() == 'zhuhai', key + ' city')
        review.append(dict(id=key, address=address, lat=p['lat'], lon=p['lon'],
                           overture_id=anchor, overture_city=a['city'], fsq_id=peer,
                           fsq_city=b['city'], boundary='r3464829@103', city='珠海市'))
        change = {k: p[k] for k in ['id', 'brand', 'lat', 'lon', 'country', 'name', 'address']}
        change.update(city='珠海市', action='edit', source='overture', source_id=anchor,
                      precision='poi', flags='fieldcheck|poi|corrected|check', radius_m='',
                      review_id=key, review_file=FILES,
                      reason=f"{address}的原城市栏写作 Macau。Foursquare 同址记录写作 {b['city']}，参考点位于珠海市界内。仅更正城市，保留原坐标。",
                      basis='两条原始记录的地址、坐标一致。用珠海市陆地边界核对城市归属。',
                      url=f"https://www.openstreetmap.org/?mlat={p['lat']}&mlon={p['lon']}#map=17/{p['lat']}/{p['lon']}",
                      second_url='https://www.openstreetmap.org/relation/3464829')
        validate(change)
        extra.append(change)
        remove.append({k: change.get(k, '') for k in REMOVE})
    for file, fields, batch in [('review.csv', list(review[0]), review),
                                ('extra.csv', EXTRA, extra), ('remove.csv', REMOVE, remove)]:
        target = HERE / file
        body = csv_bytes(fields, batch)
        if write:
            target.write_bytes(body)
        expect(target.read_bytes() == body, file + ' mismatch')
    live, report = merge(HERE)
    expect(report['actions'] == {'edit': 2}, 'Unpaired edits')
    for key, p in previous.items():
        keep = ['id', 'brand', 'lat', 'lon', 'sources', 'name', 'country', 'region', 'address']
        expect(live[key]['city'] == '珠海市' and all(live[key][k] == p[k] for k in keep), key)
    print('Zhuhai: 2 city corrections, 4 matching input records, no added or moved stops.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    cli.add_argument('--boundaries', type=Path, help='Optional local dec_city Parquet cache')
    args = cli.parse_args()
    audit(args.write, args.boundaries)
