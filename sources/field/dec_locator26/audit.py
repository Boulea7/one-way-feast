"""Replay 302 decisions, including the new-ID, move and stable-coordinate checks."""
import argparse
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from scipy.spatial import cKDTree
from sources.field.dec_atp.audit import km, read, xyz
from sources.field.dec_locator26.geometry import resolve, SITES
from sources.field.dec_locator26.snapshot import replay
from tools.extra import csv_bytes, deliver
from tools.revised_points import addition_id, EXTRA, REMOVE, validate
from tools.verify import distance, expect

NEAR = {'L234', 'L243', 'L245', 'L253', 'L256', 'L289', 'L653'}
ACTIONS = dict(add=125, move=11, check=52, hold=71, alias=43)
CHECKS = ('case decision id source_id previous_country raw_gap_m nearest other_m '
          'nearest_from_point closest_m raw_to_point_m from_replaced_m').split()


def point_for(case, decision, row, baseline, places):
    ref = row['source_id']
    if row['old_country'] and row['old_country'] != row['country']:
        # The upstream key can be based on a local restaurant number.
        expect(decision['decision'] != 'move', case)
        ref = 'atp:' + row['country'] + ':' + ref[4:]
    evidence = ['review.csv', 'stable.csv.gz' if case[0] == 'R' else 'delta.csv.gz',
                'checks.csv']
    if case in SITES:
        evidence.append('map.geojson')
    if case == 'R004':
        evidence.extend(['parcels.geojson', 'parcels.txt'])
    links = '|'.join('sources/field/dec_locator26/' + name for name in evidence)
    attrs = {k: decision[k] or row[k] for k in ('name', 'address', 'city')}
    if attrs['name'] in ("McDonald's", 'KFC'):
        attrs['name'] += ' · ' + attrs['city']
    mover = decision['decision'] == 'move'
    item = dict(**attrs, brand=row['brand'], lat=row['lat'], lon=row['lon'],
                country=row['country'], source='atp', source_id=ref, precision='poi',
                radius_m='', action='move' if mover else 'add', review_id=case,
                review_file=links, reason=decision['note'], url=decision['url'],
                second_url=decision['second_url'], basis='定位器与分店资料交叉核对 · ' + case)
    item.update(places.get(case, {}))
    tags = ['fieldcheck', item['precision']]
    if decision['decision'] == 'check':
        tags.append('check')
    if decision['flags']:
        tags.extend(decision['flags'].split('|'))
    item['flags'] = '|'.join(tags)
    if mover:
        key = decision['old_id']
        old = baseline[key]
        expect(all(old[k] == item[k] for k in ('country', 'brand')) and
               0 < distance(old, item) < 20, case)
        expected = 'k-8b9995c2ca033' if case == 'L4010' else row['nearest']
        expect(key == expected, case)
    else:
        key = addition_id(item)
        expect(key not in baseline and not decision['old_id'], case)
    item['id'] = key
    validate(item)
    return item


def verify(members=None, registry=None, write=False):
    delta, stable, wanted, baseline = replay(members, write)
    data = {q['case']: q for q in delta + stable}
    cases = {r['case'] for r in delta if r['status'] != 'new' or float(r['gap_m']) >= 100}
    expect(len(cases) == 277 and not cases & NEAR, 'Review selection')
    cases |= NEAR | wanted
    places = resolve(data, baseline, registry)
    review = list(read(HERE / 'review.csv'))
    expect(len(review) == len(cases) == 302 and {d['case'] for d in review} == cases
           and Counter(d['decision'] for d in review) == ACTIONS, 'Review count')
    live = {brand: [r for r in baseline.values() if r['brand'] == brand]
            for brand in ('kfc', 'mcd')}
    trees = {b: cKDTree(xyz(v)) for b, v in live.items()}
    added, dropped, checks = [], [], []
    for d in review:
        code, decision = d['case'], d['decision']
        row = data[code]
        expect(d['note'] and d['country'] == row['country'] and
               d['source_id'] == row['source_id'], code)
        expect(bool(d['old_id']) == (decision == 'move'), code)
        check = dict.fromkeys(CHECKS, '')
        check.update(case=code, decision=decision, source_id=row['source_id'],
                     previous_country=row['old_country'], raw_gap_m=row['gap_m'],
                     nearest=row['nearest'], other_m=row['next_gap_m'])
        checks.append(check)
        if decision in ('alias', 'hold'):
            continue
        item = point_for(code, d, row, baseline, places)
        added.append(item)
        gap, j = trees[row['brand']].query(xyz([item])[0])
        check.update(id=item['id'], nearest_from_point=live[row['brand']][j]['id'],
                     closest_m=f'{km(gap) * 1000:.2f}',
                     raw_to_point_m=f'{distance(item, row) * 1000:.2f}')
        if decision == 'move':
            check['from_replaced_m'] = f"{distance(baseline[item['id']], item) * 1000:.2f}"
            dropped.append({k: item.get(k, '') for k in REMOVE})
        elif float(check['closest_m']) < 100:
            expect(code in ('L256', 'L4029'), code)
    expect(len({p['id'] for p in added}) == len(added) == 188 and len(dropped) == 11,
           'Amendment identities')
    for name, header, values in (('checks', CHECKS, checks), ('extra', EXTRA, added),
                                 ('remove', REMOVE, dropped)):
        deliver(HERE / f'{name}.csv', csv_bytes(header, values), write)
    print('Reviewed', len(review), 'changes', dict(Counter((p['action'], p['brand'])
                                                          for p in added)))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    cli.add_argument('--members', type=Path, help='Recompute from 62 ATP members')
    cli.add_argument('--cadastre', type=Path, help='Verify against the three original surveys')
    args = cli.parse_args()
    verify(args.members, args.cadastre, args.write)
