"""Rebuild candidate pairs from the pre-review lineage. No network is used."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import sys
import json
import math

from shapely.geometry import Point, Polygon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, REMOVE, read, evidence
from tools.revised_summary import COLUMNS, REV
from tools.verify import distance, expect, rows

LINK = 'sources/field/dec_pairs/'
TABLE = 'meta_id first second decision reason url second_url'.split()
REPORT = ('meta_id country brand first first_address first_sources second second_address '
          'second_sources same_address distance_m decision reason url second_url').split()


def baseline():
    result = {p['id']: p for p in read(REV/'stops.csv', COLUMNS)}
    # The initial review has already resolved some pairs, including Colombia.
    # Do not build from the final stops, where a merged pair has disappeared.
    for f in ('duplicates/review', 'uk/review', 'us/remove', 'co/remove'):
        for r in read(HERE.parent/('dec_' + f + '.csv'), REMOVE):
            if r['action'] == 'omit':
                del result[r['id']]
    for f in ('co', 'border'):
        for r in read(HERE.parent/('dec_' + f)/'extra.csv', EXTRA):
            result[r['id']].update(country=r['country'], address=r['address'])
    return result


def pair_key(row):
    return (row['meta_id'], *sorted([row['first'], row['second']]))


def collect(stops, anchors):
    source, matched = {}, set()
    for p in rows(ROOT/'data/lineage.csv.gz'):
        if p['id'] not in stops:
            continue
        if p['source'] == 'overture':
            source[p['source_id']] = p['id']
        if (p['id'], p['source'], p['source_id']) in anchors:
            expect(float(p['offset_m']) < 1, 'Recheck original coordinate '+p['id'])
            matched.add((p['id'], p['source'], p['source_id']))
    expect(matched == anchors, 'Unlinked edit source')
    grouped = defaultdict(set)
    for p in rows(ROOT/'sources/overture/upstream.csv.gz'):
        if p['dataset'] == 'meta' and p['record_id'] and p['source_id'] in source:
            grouped[p['record_id']].add(source[p['source_id']])
    return sorted((meta, a, b) for meta, group in grouped.items()
                  for a, b in combinations(sorted(group), 2)
                  if stops[a]['brand'] == stops[b]['brand'])


def nearest(p, geom):
    # Local tangent approximation, used for building checks only.
    x = math.pi * 6371008.8 / 180
    y, lon = float(p['lat']), float(p['lon'])
    k = x * math.cos(math.radians(y))
    return Polygon([((a-lon)*k, (b-y)*x) for a, b in geom]).distance(Point(0, 0))


def geometry(stops):
    shapes = json.loads((HERE/'buildings.json').read_text())['ways']
    check = lambda key, wid: nearest(stops[key], shapes[wid]['coordinates'])
    expect(check('m-a4a82032a1e9f', '271093626') < .01
           and 334 < check('m-8484ed084c698', '271093626') < 339, 'Changsha shopping centre')
    expect(check('k-b734cf8ac0262', '627178600') == 0
           and 1 < check('k-25586a4bec8c5', '396795967') < 3, 'Antigua restaurant buildings')


def audit(write):
    stops = baseline()
    geometry(stops)
    actions = {}
    for p in read(HERE/'actions.csv', TABLE):
        expect(pair_key(p) not in actions, 'Repeated determination')
        evidence(dict(p, id=p['first']))
        actions[pair_key(p)] = p
    edits = list(read(HERE/'addresses.csv', 'id source source_id city address name reason url second_url'.split()))
    anchors = {(p['id'], p['source'], p['source_id']) for p in edits}
    pairs = collect(stops, anchors)
    expect(len(set(pairs)) == len(pairs) == 108, 'Review the upstream match set')
    report, changes, removed = [], [], []
    for meta, a, b in pairs:
        data = actions.pop((meta, a, b), None)
        if data is None:
            data = dict(meta_id=meta, first=a, second=b, decision='unresolved',
                        reason='', url='', second_url='')
        k, z = data['first'], data['second']
        one, two = stops[k], stops[z]
        x, y = [p['address'].casefold().strip() for p in (one, two)]
        expect(one['country'] == two['country'], 'Review cross-border pair')
        item = dict(data, country=one['country'], brand=one['brand'], first_address=one['address'],
                    second_address=two['address'], first_sources=one['sources'], second_sources=two['sources'],
                    same_address=int(bool(x) and x == y), distance_m=round(distance(one, two)*1000))
        report.append(item)
        if item['decision'] == 'merge':
            removed.append(dict(id=k, reason=item['reason'], url=item['url'], same_as=z,
                                action='omit', review_file=LINK+'review.csv', second_url=item['second_url']))
    expect(not actions and sum(p['same_address'] for p in report) == 50, 'Unmatched decision or changed address')
    expect(Counter(r['decision'] for r in report) ==
           dict(merge=35, distinct=5, hold=6, unresolved=61, closed=1), 'Review changed outcome')
    ids = {k for _, a, b in pairs for k in (a, b)}
    for p in edits:
        evidence(p)
        old = stops[p['id']]
        expect(p['id'] in ids and p['address'] != old['address'], 'Edited address '+p['id'])
        link = LINK+'addresses.csv'
        changes.append(dict(p, brand=old['brand'], country=old['country'], lat=old['lat'], lon=old['lon'],
                            action='edit', radius_m='', precision='poi', review_id=p['id'], review_file=link,
                            flags='fieldcheck|poi|check', basis='品牌目录、分店地址与原始地图记录'))
        removed.append(dict(id=p['id'], reason=p['reason'], url=p['url'], same_as='', action='edit',
                            review_file=link, second_url=p['second_url']))
    expect(len({r['id'] for r in removed}) == len(removed) == 40, 'Repeated change')
    expect(not {r['same_as'] for r in removed} & {r['id'] for r in removed if r['action']=='omit'},
           'Retired successor')
    for name, fields, records in [('review', REPORT, report), ('remove', REMOVE, removed), ('extra', EXTRA, changes)]:
        deliver(HERE/(name+'.csv'), csv_bytes(fields, records), write)
    print('Linked upstream records:', len({m for m, _, _ in pairs}), 'pairs:', len(pairs),
          'merged:', len(removed)-len(changes), 'edited:', len(changes))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    audit(parser.parse_args().write)
