"""Replay the 60 m same-brand screen and the ten linked investigations."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

from scipy.spatial import cKDTree
from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.base181 import fingerprint, stops
from tools.extra import csv_bytes, deliver
from tools.field_sources import xyz
from tools.revised_points import EXTRA, REMOVE, addition_id, evidence
from tools.verify import R, distance, expect, rows

DATA = ROOT / 'data'
REFERENCE = '4072aae22c8810e3499b9d4482d068417649f9924b74f1c374754d75fff7ff57'


def baseline():
    """Replay only the seven first increments to 1.8.1. No new route file needed."""
    old = {r['id']: r for r in stops()}
    for name in ('planet', 'szm', 'mexico_id', 'cross', 'binjiang', 'sites', 'direct'):
        folder = HERE.parent / ('dec_' + name)
        if name in ('planet', 'szm', 'mexico_id', 'cross'):
            for r in rows(folder / 'remove.csv'):
                del old[r['id']]
        if name != 'mexico_id':
            for r in rows(folder / 'extra.csv'):
                expect(r['id'] not in old, 'Duplicate ' + r['id'])
                old[r['id']] = r
    expect(len(old) == 67166 and fingerprint(old.values()) == REFERENCE, 'Before 60 m review')
    return old


def close_pairs(register):
    ps = list(register.values())
    tree = cKDTree(xyz(ps))
    pairs = []
    for i, j in tree.query_pairs(60 / (R * 1000)):
        p, q = ps[i], ps[j]
        if p['brand'] == q['brand']:
            d = 1000 * distance(p, q)
            if d <= 60:
                pairs.append((d, *sorted((p['id'], q['id']))))
    return sorted(pairs)


def raw_records():
    """Join records by source and ID, checking positional alignment too."""
    source, mapping = DATA/'inputs/world.csv.gz', DATA/'lineage.csv.gz'
    for i, (a, b) in enumerate(zip(rows(source), rows(mapping), strict=True), 2):
        expect(all(a[k] == b[k] for k in ('source', 'source_id')), f'Input line {i}')
        yield dict(world=str(i), **a, id=b['id'], disposition=b['disposition'])


def screen(old, review):
    pairs = close_pairs(old)
    expect(len(pairs) == 108 and len({i for _, a, b in pairs for i in (a, b)}) == 215, '60 m pairs')
    expect(Counter(old[a]['brand'] for _, a, _ in pairs) == {'kfc': 66, 'mcd': 42}, 'Pair brands')
    expect(len({old[a]['country'] for _, a, _ in pairs}) == 41, 'Markets')
    for i, (d, a, b) in enumerate(pairs, 1):
        r = review[str(i)]
        expect((a, b, f'{d:.4f}') == (r['first'], r['second'], r['distance_m']), f'Pair {i}')
    expect(set(review) == set(map(str, range(1,109))) | {'7b','18b'} |
           {f'I{i}' for i in range(1,9)}, 'Linked cases')
    expect(Counter(p['decision'] for p in review.values()) ==
           {'separate': 44, 'hold': 44, 'move': 20, 'omit': 9, 'add': 1}, 'Adjudications')


def point(r):
    return Point(float(r['lon']), float(r['lat']))


def geography(old, review):
    features = json.loads((HERE/'places.geojson').read_text())['features']
    objects = {p['id']: p for p in features}
    expect(len(objects) == len(features) == 162, 'OSM selection')
    for k in objects:
        expect(k.split('/')[1] in (HERE/'places.ql').read_text(), k)

    def inside(record, way, want=True):
        geom = shape(objects[f'way/{way}']['geometry'])
        expect(geom.is_valid and geom.contains(point(record)) == want, f'Inside {way}')
    for case, way in [('2',348234206), ('7',230494134), ('7b',537714290), ('12',359501868),
                      ('89',646826664), ('I8',574673965)]:
        inside(review[case], way)
    for case, way in [('12',359320545), ('89',202656013), ('51',42010371)]:
        for key in ('first', 'second'):
            inside(old[review[case][key]], way)
    inside(old[review['I8']['first']], 574673965)
    inside(old[review['42']['first']], 155339977)
    expect('车速取餐点' in objects['node/13987875611']['properties']['name'], 'Zongyang')
    for key, number in [(2579526942, 'KSA882'), (12306783574, 'KSA883')]:
        expect(objects[f'node/{key}']['properties']['ref'] == number, 'South Africa')
    for key in ('node/14488814516', 'node/10914392542'):
        expect(objects[key]['properties']['level'] == '0', key)


def changes(old, review, bank):
    extra, gone = [], []
    link = 'sources/field/dec_near/'
    for case, r in review.items():
        before, other = r['first'], r['second']
        brand, country = r['brand'], r['country']
        for k in filter(None, (before, other)):
            expect((old[k]['brand'], old[k]['country']) == (brand, country), f'{case} {k}')
        action, uid, peer = r['decision'], r['id'], r['same_as']
        evidence(r)
        if action in ('separate','hold'):
            expect(not (uid or peer or r['point']), 'Unchanged ' + case)
            continue
        origin = r['point']
        files = ['review.csv', 'inputs.csv', 'places.geojson']
        if origin and origin.isdigit() and bank[origin]['id'] not in old:
            files.append('alternatives.csv')
        why = dict(id=uid, action=action, reason=r['reason'], url=r['url'],
                   review_file='|'.join(link+f for f in files), second_url=r['second_url'])
        if action != 'add':
            expect(uid in (before, other), uid)
            gone.append(dict(**why, same_as=peer))
        if action == 'omit':
            expect(peer and peer != uid and old[peer]['brand'] == brand and not origin, uid)
            continue
        ref = r['ref']
        number = [p for p in bank.values() if p['source'] == 'atp' and p['ref'] == ref
                  and p['id'] == (before if action == 'add' else uid)]
        expect(len(number) == 1 and not peer, f'Brand number {ref}')
        if origin == 'gudivada':
            expect((ref, r['lat'], r['lon']) == ('489001', '16.4376500', '80.9923500')
                   and '087tv1bxnc' in r['second_url'], 'Door 11-238')
        else:
            loc = bank[origin]
            expect(all(r[k] == loc[k] for k in ('brand','lat','lon')), f'Position {case}')
            expect(loc['id'] not in old or loc['id'] in (before,other), 'Already counted ' + case)
        if action == 'move':
            expect(distance(old[uid],r) > 0, uid)
        precision = 'building' if case in ('12','89','I8') else 'poi'
        flags = f'fieldcheck|{precision}|check' + ('|inferred' if origin == 'gudivada' else '')
        incoming = dict(**why, brand=brand, country=country, city=r['city'], name=r['name'],
                        address=r['address'], lat=r['lat'], lon=r['lon'], source='locator',
                        source_id=f'{brand}-{country}-{ref}' if action == 'add' else ref,
                        basis=r['basis'], flags=flags, precision=precision, radius_m='',
                        review_id='near-' + case)
        expect(action != 'add' or uid == addition_id(incoming), 'Stable add ID')
        extra.append(incoming)
    return extra, gone


def audit(full=False, write=False):
    old = baseline()
    rs = list(rows(HERE/'review.csv'))
    review = {r['case']: r for r in rs}
    expect(len(rs) == len(review), 'Duplicate case')
    screen(old, review)
    geography(old, review)
    bank = {p['world']: p for p in rows(HERE/'inputs.csv')}
    candidates = {p['id']: p for p in rows(HERE/'alternatives.csv')}
    expect(len(bank) == 579 and len(candidates) == 21, 'Trace inputs')
    if full:
        involved = {p['id'] for p in bank.values()}
        expect([r for r in raw_records() if r['id'] in involved] == list(bank.values()), 'Source snapshot')
        expect([r for r in rows(DATA/'review.csv.gz') if r['id'] in involved] == list(candidates.values()),
               'Alternative points')
    extra, gone = changes(old, review, bank)
    after = old.copy()
    for p in gone:
        del after[p['id']]
    expect(all(p['same_as'] in after for p in gone if p['same_as']), 'Retired successor')
    for p in extra:
        expect(p['id'] not in after, 'Duplicate ' + p['id'])
        after[p['id']] = p
    created = set(close_pairs(after)) - set(close_pairs(old))
    expect(len(created) == 1 and {i for _, a, b in created for i in (a,b)} ==
           {review['I8']['id'],review['I8']['first']}, f'New pairs: {created}')
    for filename, fields, data in [('extra.csv', EXTRA, extra), ('remove.csv', REMOVE, gone)]:
        deliver(HERE/filename, csv_bytes(fields, sorted(data,key=lambda r:r['id'])), write)
    print(f'108 pairs, 10 follow-ups, {len(after)} intermediate stops, {len(close_pairs(after))} pairs remain')
    return after


if __name__ == '__main__':
    ap = ArgumentParser(description=__doc__)
    ap.add_argument('--archive', action='store_true', help='Also rejoin all original compressed source tables')
    ap.add_argument('--write', action='store_true')
    args = ap.parse_args()
    audit(args.archive, args.write)
