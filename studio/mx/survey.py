"""Freeze the two short geodesics and the street fragments used by the model."""
import argparse
import csv
import json
import math
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT/'sources/field/dec_mexico'
BOOK = HERE/'survey.json'
R = 6371008.8
M = ('k-9e349e20ce418', 'add-a2fa8a247793f')
V = ('11786131', '12296890')


def extract():
    with (ROOT/'data/fieldcheck/stops.csv').open(encoding='utf-8-sig') as f:
        route = {r['id']: r for r in csv.DictReader(f) if r['id'] in (*M, 'add-9a83db287d504')}
    with (STUDY/'observations.csv').open() as f:
        denue = {r['id']: r for r in csv.DictReader(f) if r['id'] in V}
    assert denue[V[0]]['operator_check'] == denue[V[1]]['operator_check'] == 'Grupo Xalapa'
    assert denue[V[0]]['num_local'] == 'SN' and denue[V[1]]['num_local'] == 'A15 Y A16'
    assert route['add-9a83db287d504']['ref']==V[1]
    assert abs(float(route['add-9a83db287d504']['lat'])-float(denue[V[1]]['latitud']))<5.1e-8
    assert abs(float(route['add-9a83db287d504']['lon'])-float(denue[V[1]]['longitud']))<5.1e-8
    assert int(route[M[1]]['both_seq']) == int(route[M[0]]['both_seq'])+1
    return [
        [dict(id=k, lat=float(route[k]['lat']), lon=float(route[k]['lon']),
              visit=int(route[k]['both_seq'])) for k in M],
        [dict(id=k, lat=float(denue[k]['latitud']), lon=float(denue[k]['longitud']),
              visit=None if i == 0 else int(route['add-9a83db287d504']['both_seq']))
         for i, k in enumerate(V)]
    ]


def axes(pair):
    """Centre an east/north tangent plane on the midpoint of the short arc."""
    a, b = [math.radians(p['lat']) for p in pair]
    c, d = [math.radians(p['lon']) for p in pair]
    h = math.sin((a-b)/2)**2 + math.cos(a)*math.cos(b)*math.sin((c-d)/2)**2
    metres = R*2*math.atan2(math.sqrt(h), math.sqrt(1-h))
    xscale = R*math.cos(.5*(a+b))
    yscale = R

    def xy(p):
        return ((math.radians(p['lon'])-.5*(c+d))*xscale,
                (math.radians(p['lat'])-.5*(a+b))*yscale)
    assert abs(math.dist(*map(xy, pair))-metres) < .000001
    return metres, xy


def build(archive):
    atlas = json.loads((STUDY/'map/atlas.json').read_text())
    meta = atlas['files'][0]
    data = archive.read_bytes()
    assert sha256(data).hexdigest() == meta['sha256']
    ways = json.loads(data)['elements']
    result = {'source': atlas['source'], 'credit': atlas['credit'], 'archive': meta}
    for city, pair, w, span in zip(('merida', 'veracruz'), extract(), (430, 242), (316.34, 99.04)):
        metres, xy = axes(pair)
        assert round(metres, 2) == span
        roads, places = [], []
        for row in ways:
            t = row.get('tags', {})
            r = t.get('highway')
            coords = [[round(v, 3) for v in xy(p)] for p in row.get('geometry', [])]
            if not coords or not any(abs(x)<w+90 and abs(y)<w*.7+80 for x, y in coords):
                continue
            if r in ('primary', 'secondary', 'secondary_link', 'tertiary', 'residential',
                     'unclassified', 'service', 'pedestrian', 'living_street'):
                roads.append([row['id'], r, coords])
            elif 'building' in t and len(coords) >= 4 and coords[0] == coords[-1]:
                places.append([row['id'], coords])
        assert len(roads) > 18
        result[city] = dict(metres=metres, points=pair, xy=[list(xy(p)) for p in pair],
                            roads=roads, buildings=places)
    return result


def check(record, current=False):
    for i, (city, keys, span) in enumerate(zip(('merida','veracruz'), (M,V), (316.34,99.04))):
        entry = record[city]
        assert tuple(p['id'] for p in entry['points']) == keys
        if current:
            assert entry['points'] == extract()[i]
        dist, xy = axes(entry['points'])
        assert abs(dist-entry['metres']) < 1.e-8 and round(dist, 2) == span
        assert all(math.dist(p, xy(q)) < 1.e-6 for p, q in zip(entry['xy'], entry['points']))
        print(city, round(dist, 6), 'm', [p['visit'] for p in entry['points']],
              len(entry['roads']), 'ways', len(entry['buildings']), 'buildings')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--archive', type=Path, help='December 2026 response to map/0.ql')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--current', action='store_true')
    args = ap.parse_args()
    if args.archive:
        actual = build(args.archive)
        if args.write:
            BOOK.write_text(json.dumps(actual, ensure_ascii=False, separators=(',',':'))+'\n')
        assert actual == json.loads(BOOK.read_text())
    check(json.loads(BOOK.read_text()), args.current)
