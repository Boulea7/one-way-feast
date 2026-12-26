"""Rebuild the Colombian review table from public coordinates and manual evidence."""

import argparse
import csv
import gzip
import hashlib
import io
import math
import subprocess
from collections import Counter
from itertools import combinations
from pathlib import Path

from shapely import from_wkt, Point
from shapely.affinity import scale

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'data'
GIFT = 'https://creecer.com/wp-content/uploads/2026/11/Listado_Almacenes_Tarjeta_Regalo_Edenred.pdf'
CCB = 'https://assets.ctfassets.net/n1ptkpqt763u/5at4nVhM64kHhMiWmv7nq2/5f97e4554d0608c40105dcca31ad1b6a/_7854__09_de_Marzo_de_2026_publicado_10_de_Marzo_de_2026.pdf'
CCB_SHA = '663a857dc33474c739f1ce3bdafd2754961e99e9d6568b8a1e8f7b3d85b253d0'
R = 6_371_008.8
FIELDS = ('decision review_id brand lat lon country city address name url note source '
          'source_id basis evidence edenred_url ccb_id ccb_url osm_url spatial inside '
          'distances_m nearest_id nearest_km shift_m reason checked').split()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def rows(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8', newline='') as stream:
        yield from csv.DictReader(stream)


def distance(a, b):
    lat, lon, phi, lam = [math.radians(float(r[k])) for r in (a, b) for k in ('lat', 'lon')]
    z = math.sin((lat - phi) / 2)**2 + math.cos(lat) * math.cos(phi) * math.sin((lon - lam) / 2)**2
    return 2 * R * math.asin(math.sqrt(min(1.0, z)))


def geometry(point, shapes):
    if not shapes:
        return '', '', ''
    p = Point(float(point['lon']), float(point['lat']))
    metres = math.radians(1) * R
    # Local equirectangular distance from a point to a short street segment.
    offsets = [scale(g, metres * math.cos(math.radians(p.y)), metres, origin=p).distance(p)
               for g in shapes]
    inside = ''
    if shapes[0].geom_type == 'Polygon':
        inside = str(int(shapes[0].covers(p)))
        if len(shapes) > 1:
            require(all(g.geom_type == 'Point' and shapes[0].covers(g) for g in shapes[1:]),
                    'OSM landmark outside the mall')
            require(max(offsets) < 50, 'OSM landmarks too far from the source')
        mode = 'mall'
    else:
        require(len(shapes) == 2 and all(g.geom_type == 'LineString' for g in shapes),
                'Expected two street segments')
        mode = 'street'
    if point['decision'] == 'propose':
        require(inside == '1' if mode == 'mall' else offsets[0] < 15 and offsets[1] < 75,
                'Spatial evidence insufficient for ' + point['review_id'])
    return mode, inside, '|'.join(f'{x:.1f}' for x in offsets)


def check_registry(path, entries):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == CCB_SHA, 'Different CCB issue')
    # Read only the renewal section through the last KFC entry. Do not retain the PDF text.
    data = subprocess.check_output(['pdftotext', '-f', '14', '-l', '135', '-layout',
                                    str(path), '-'], encoding='utf-8')
    counts = Counter()
    names = {}
    for page, raw in enumerate(data.split('\f'), start=14):
        for line in raw.splitlines():
            parts = line.split()
            if 'KFC' not in parts or len(parts) < 4 or not parts[0].isdigit():
                continue
            require(parts[-2:] == ['2026', '0'] and parts[0] not in names, 'Unexpected CCB format')
            names[parts[0]] = (str(page), ' '.join(parts[1:-2]))
            counts['dessert'] += int('HELADERIA' in parts or 'POSTRES' in parts)
            counts['enterprise'] += int('EMPRESARIALES' in parts)
    require(len(names) == 87 and counts == {'dessert': 22, 'enterprise': 1}, 'CCB counts changed')
    for e in entries:
        if e['ccb_id']:
            require(names.get(e['ccb_id']) == (e['ccb_page'], 'KFC ' + e['ccb_name']),
                    'Missing register entry ' + e['ccb_id'])
    print('CCB 7854:', len(names), 'KFC names, 6 verified renewals among proposed stops')


def rebuild(entries):
    shapes = {r['osm_url']: from_wkt(r['wkt']) for r in rows(HERE / 'geometry.csv')}
    require(all(g.is_valid for g in shapes.values()), 'Invalid geometry')
    require({s for e in entries for s in e['osm_url'].split('|') if s} == set(shapes),
            'Inconsistent OSM references')
    kfc = [r for r in rows(DATA / 'stores.csv') if r['brand'] == 'kfc']
    co = {r['id']: r for r in rows(DATA / 'review.csv.gz')
          if r['brand'] == 'kfc' and r['country'] == 'CO'}
    require(len(co) == len(entries) == 41 and set(co) == {r['review_id'] for r in entries},
            'Incomplete review')
    ids = {r['source_id'] for r in entries}
    raw = {r['source_id']: r for r in rows(DATA / 'inputs/world.csv.gz') if r['source_id'] in ids}
    mapping = {(r['source'], r['source_id']): r for r in rows(DATA / 'lineage.csv.gz')
               if r['source_id'] in ids}
    require(len(raw) == len(ids) == len(entries) == len(mapping), 'Ambiguous source key')
    output = []
    for e in entries:
        key = e['review_id']
        old, point = co[key], raw[e['source_id']]
        src = point['source']
        link = mapping[src, e['source_id']]
        require(point['country'] == 'CO' and point['brand'] == 'kfc'
                and src in ('fsq', 'overture') and link['id'] == key
                and link['disposition'] == old['reason'], 'Source conflict ' + key)
        shift = distance(old, point)
        require(shift < 120 and abs(float(link['offset_m']) - shift) < .2, 'Unexpected shift ' + key)
        km, nearest = min((distance(point, r) / 1000, r['id']) for r in kfc)
        verify = {**e, 'lat': point['lat'], 'lon': point['lon']}
        mode, inside, offsets = geometry(verify, [shapes[x] for x in e['osm_url'].split('|') if x])
        registry = CCB + '#page=' + e['ccb_page'] if e['ccb_id'] else ''
        gift = GIFT + '#page=' + e['edenred_page'] if e['edenred_page'] else ''
        if e['decision'] == 'propose':
            require(km > 1 and gift and e['url'].startswith('https://') and e['evidence']
                    and mode and e['city'] and e['address'], 'Not eligible ' + key)
            basis = '哥伦比亚商场' if mode == 'mall' else '哥伦比亚街段'
        else:
            require(e['decision'] == 'hold', key)
            basis = ''
        output.append({**{k: verify[k] for k in FIELDS if k in verify},
                       'brand': 'kfc', 'country': 'CO', 'source': src, 'basis': basis,
                       'name': 'KFC · ' + e['address'] if basis else old['name'],
                       'spatial': mode, 'inside': inside, 'distances_m': offsets,
                       'nearest_id': nearest, 'nearest_km': f'{km:.3f}', 'shift_m': f'{shift:.1f}',
                       'checked': '2026-12-26', 'reason': old['reason'], 'ccb_url': registry,
                       'edenred_url': gift})
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', type=Path, help='CCB issue 7854 PDF, needs pdftotext')
    parser.add_argument('--output', type=Path, help='write a separate copy instead of comparing')
    args = parser.parse_args()
    entries = list(rows(HERE / 'evidence.csv'))
    if args.registry:
        check_registry(args.registry, entries)
    result = rebuild(entries)
    selected = [r for r in result if r['decision'] == 'propose']
    require(len(selected) == 17 and sum(bool(r['ccb_id']) for r in selected) == 6,
            'Unexpected number of proposals or registry rows')
    gap = min(distance(x, y) for x, y in combinations(selected, 2))
    require(gap > 1000, 'Proposed points too close')
    text = io.StringIO()
    out = csv.DictWriter(text, FIELDS, lineterminator='\n')
    out.writeheader()
    out.writerows(result)
    data = text.getvalue().encode()
    if args.output:
        args.output.write_bytes(data)
    else:
        require(data == (HERE / 'review.csv').read_bytes(), 'Review byte mismatch')
    print(f'{len(result)} reviewed, {len(selected)} proposed, nearest pair {gap / 1000:.3f} km')
    for field in ('spatial', 'source', 'evidence'):
        print(field, dict(Counter(r[field] for r in selected)))


if __name__ == '__main__':
    main()
