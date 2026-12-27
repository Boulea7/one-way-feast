"""Replay the small-market decisions offline. Use --write to refresh extra.csv."""
import argparse
import csv
import gzip
import math
import sys
from pathlib import Path

from pyproj import Transformer
from shapely import Point, from_wkt
from shapely import transform as project

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.revised_points import addition_id, csv_bytes, distance, validate, expect, check_sources

DATA = ROOT / 'data'
REVIEW = (HERE / 'review.csv').relative_to(ROOT).as_posix()
HEADER = ('id brand lat lon country city address name source source_id url precision '
          'reason basis action flags radius_m review_id review_file second_url').split()


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def local(p):
    proj = f"+proj=aeqd +lat_0={p['lat']} +lon_0={p['lon']} +ellps=WGS84"
    return Transformer.from_crs(4326, proj, always_xy=True).transform


def transform(fn, geom):
    return project(geom, fn, interleaved=False)


def main(write):
    osm = {r['id'].split('/')[1]: r for r in read(HERE/'osm.csv')}
    shapes = {k: from_wkt(r['wkt']) for k, r in osm.items()}
    choices = list(read(HERE/'review.csv'))
    ids = {r['source_id'] for r in choices}
    pool = {r['source_id']: r for r in read(DATA/'inputs/world.csv.gz') if r['source_id'] in ids}
    pending = {r['id']: r for r in read(DATA/'review.csv.gz')}
    base = {r['id']: r for r in read(DATA/'revised/stops.csv') if r['brand'] == 'kfc'}
    for r in read(DATA/'fieldcheck/extra.csv'):
        if r['brand'] == 'kfc' and r['review_file'] != REVIEW:
            base[r['id']] = r
    pjc = base['k-4c3d139cfe13f']
    expect(shapes['737433041'].contains(Point(float(pjc['lon']), float(pjc['lat']))), 'PJC overlap')
    expect(shapes['688979785'].disjoint(shapes['29288033']), 'Sol overlap')
    cde = base['k-4e9bfbce8251a']
    expect(transform(local(cde), shapes['921155442']).distance(Point(0, 0)) < 150, 'Alejo García')
    out = []
    for row in choices:
        branch = row.pop('branch')
        ctx = list(filter(None, row.pop('context').split('|')))
        sid = row['source_id']
        p = dict(row, brand='kfc', name='KFC · '+branch, action='add', review_file=REVIEW,
                 radius_m='', precision='poi')
        p['id'] = addition_id(p)
        if p['source'] == 'osm':
            i = sid.split('/')[1]
            g = shapes[i]
            expect(osm[i]['building'] and osm[i]['id'] == sid and g.is_valid, sid)
            pt = g.representative_point() if i == '410645537' else g.centroid
            p.update(lat=f'{pt.y:.7f}', lon=f'{pt.x:.7f}', precision='building',
                     basis='公开门店名录与 OSM 建筑轮廓', reason=p['reason']+'取建筑内代表点，柜台位置未核。')
            expect(g.contains(Point(float(p['lon']), float(p['lat']))), sid)
            exterior = transform(local(p), g).exterior.coords
            p['radius_m'] = math.ceil(max(math.hypot(x, y) for x, y in exterior))
            p['second_url'] = p['second_url'] or 'https://www.openstreetmap.org/'+sid
        else:
            raw, held = pool[sid], pending[p['review_id']]
            for key in ['source', 'brand', 'country']:
                expect(p[key] == raw[key], sid)
            for key in ['lat', 'lon']:
                expect(raw[key] == held[key], sid)
                p[key] = raw[key]
            p['basis'] = p['source']+' 原始点、公开地名与 OSM 空间核对'
            p['second_url'] = p['second_url'] or 'https://www.openstreetmap.org/'+osm[ctx[0]]['id']
        for i in ctx:
            g = transform(local(p), shapes[i])
            ok = g.contains(Point(0, 0)) if g.geom_type == 'Polygon' else g.distance(Point(0, 0)) < 50
            expect(ok, sid+' context '+i)
        p['flags'] = 'fieldcheck|'+p['precision']
        validate(p)
        km, peer = min((distance(p, q), q['id']) for q in base.values())
        print(branch, peer, round(km*1000), 'm', p['radius_m'])
        expect(km >= .3 and p['id'] not in base, branch+' duplicate')
        out.append(p)
        base[p['id']] = p
    check_sources({key: p for key, p in base.items() if p.get("review_file") != REVIEW}, out)
    body = csv_bytes(HEADER, sorted(out, key=lambda r: r['id']))
    target = HERE/'extra.csv'
    if write:
        target.write_bytes(body)
    expect(target.read_bytes() == body, 'extra.csv mismatch')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    main(parser.parse_args().write)
