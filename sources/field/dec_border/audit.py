"""Replay paired country edits and the cross-border discrepancy search offline."""
import argparse
import csv
import gzip
import math
from pathlib import Path
import sys

from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely import Point, from_wkt, transform

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.fieldcheck import merge
from tools.revised_points import EXTRA, REMOVE, csv_bytes, distance, expect, validate

DATA = ROOT / 'data'
REVIEW = (HERE/'review.csv').relative_to(ROOT).as_posix()


def rows(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def point(r):
    return Point(float(r['lon']), float(r['lat']))


def xyz(r):
    lat, lon = map(math.radians, [float(r['lat']), float(r['lon'])])
    h = math.cos(lat)
    return [6371008.8 * x for x in (h*math.cos(lon), h*math.sin(lon), math.sin(lat))]


def check_pjc(p, district):
    ways = {r['way']: r for r in rows(HERE/'pjc.csv')}
    origin = point(p)
    local = Transformer.from_crs(4326, f'+proj=aeqd +lat_0={origin.y} +lon_0={origin.x} +ellps=WGS84',
                                 always_xy=True)
    shapes = {k: transform(from_wkt(r['wkt']), local.transform, interleaved=False)
              for k,r in ways.items()}
    expect(shapes['737433041'].contains(Point(0, 0)), 'Outside PJC food court')
    expect(shapes['737433042'].distance(Point(0, 0)) < 7, 'Not beside Shopping China')
    edges = ['680794244','690063639']
    expect(all(ways[k]['outer_relations'] == '59470|287077|6614169' for k in edges), 'Boundary')
    border = min(shapes[k].distance(Point(0, 0)) for k in edges)
    limit = transform(district, local.transform, interleaved=False).boundary.distance(Point(0, 0))
    expect(177 < border < 178 and abs(limit-border) < .1, 'PJC border')
    print(f'PJC · BR/PY boundary {border:.2f} m')


def main(write):
    old = {r['id']:r for r in rows(DATA/'revised/stops.csv')}
    anchors, conflicts = {}, set()
    for r in rows(DATA/'lineage.csv.gz'):
        if r['disposition'] == 'anchor' and r['source'] == 'osm':
            anchors[r['id']] = r['source_id']
        if r['disposition'] == 'country_conflict':
            conflicts.add((r['source'], r['source_id']))
    raw = {r['source_id']: r for r in rows(DATA/'inputs/world.csv.gz')
           if (r['source'], r['source_id']) in conflicts or r['source'] == 'osm'
           or r['source_id'] == '59e39d57e185f35517055fb9'}
    inferred = [r for r in old.values() if 'inferred' in r['flags'].split('|')]
    tree = cKDTree([xyz(r) for r in inferred])
    pairs = set()
    for source, sid in conflicts:
        r = raw[sid]
        expect(r['source'] == source, sid)
        for i in tree.query_ball_point(xyz(r), 200):
            p = inferred[i]
            if p['brand'] == r['brand'] and p['country'] != r['country']:
                pairs.add((p['id'], sid))
    print(len(inferred), 'inferred;', len(conflicts), 'conflicts;', len(pairs), 'pairs;',
          len({k for k,_ in pairs}), 'distinct stops')
    areas = {r['relation']:r for r in rows(HERE/'areas.csv')}
    changed = {r['id'] for name in ['extra.csv','remove.csv'] for r in rows(DATA/'fieldcheck'/name)
               if r['review_file'] != REVIEW}
    extra, remove = [], []
    for r in rows(HERE/'review.csv'):
        key, sid = r['id'], r['source_id']
        p, peer, area = old[key], raw[r['peer']], areas[r['relation']]
        expect(key not in changed and anchors[key] == sid, key)
        expect(all(raw[sid][k] == p[k] for k in ['brand','lat','lon']), sid)
        expect((key,r['peer']) in pairs and p['country'] == r['old'], key+' peer')
        expect(r['country'] == peer['country'] == area['country'] != p['country'], key+' country')
        g = from_wkt(area['wkt'])
        expect(g.is_valid and g.contains(point(p)) and g.contains(point(peer)), key+' geometry')
        if r['country'] == 'PY':
            check_pjc(p,g)
        if r['country'] == 'PA':
            expect(g.contains(point(raw['59e39d57e185f35517055fb9'])), 'Paso Canoas')
        meters = 1000*distance(p,peer)
        expect(meters < 75, key+' separation')
        print(key, p['country'], r['country'], f'{meters:.1f} m', peer['source'])
        row = {k:r[k] for k in ['id','country','city','name','address','source_id','url','reason']}
        row.update(brand=p['brand'], lat=p['lat'], lon=p['lon'], action='edit', source='osm',
                   flags='fieldcheck|poi|corrected', precision='poi', review_file=REVIEW,
                   radius_m='', review_id=key, second_url='https://www.openstreetmap.org/relation/'+r['relation'],
                   basis=f"OSM 行政区边界与 {peer['source']} 同品牌点相互核对（相距 {meters:.0f} 米）")
        validate(row)
        extra.append(row)
        remove.append({k:row.get(k, '') for k in REMOVE})
    expect(len(extra) == len(set(r['id'] for r in extra)) == 9, 'Unexpected edit count')
    for name, fields, batch in [('extra.csv',EXTRA,extra), ('remove.csv',REMOVE,remove)]:
        path = HERE/name
        body = csv_bytes(fields, sorted(batch,key=lambda r:r['id']))
        if write:
            path.write_bytes(body)
        expect(path.read_bytes() == body, name+' mismatch')
    live, report = merge(HERE)
    expect(live.keys() == old.keys() and report['actions'] == {'edit':len(extra)}, 'Unpaired edits')
    print(report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    main(parser.parse_args().write)
