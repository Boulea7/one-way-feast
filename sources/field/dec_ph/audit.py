"""Offline Philippine locator reconciliation. No route edits, no network or external modules."""
import argparse
from collections import Counter
import csv
import io
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
STORES = HERE.parent / 'dec_stores'
SOURCES = HERE.parents[1]
DATA = SOURCES.parent / 'data/fieldcheck'
RADII = (150, 250, 500, 1000)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def point(row):
    return float(row['lat']), float(row['lon'])


def metres(p, q):
    a, b = map(math.radians, p)
    c, d = map(math.radians, q)
    h = math.sin((a-c)/2)**2 + math.cos(a)*math.cos(c)*math.sin((b-d)/2)**2
    return 12742017.6 * math.asin(math.sqrt(h))


def boracay(stops, markers):
    keys = ('mcd-PH353', 'mcd-PH34', 'PH316')
    refs = ('mcdph_535', 'mcdph_1031', 'ce55c5bc-818e-dbd0-5f55-48477b8484ca')
    reviews = {r['key']: r for r in rows(STORES/'review.csv') if r['key'] in keys}
    result, legs = [], []
    previous = None
    for key, ref in zip(keys, refs):
        marker, review = markers[key], reviews[key]
        brand = 'kfc' if key == 'PH316' else 'mcd'
        url = ('https://www.kfc.com.ph/stores/kfc-boracay' if brand == 'kfc'
               else 'https://www.mcdonalds.com.ph/store-locator')
        stop, = [s for s in stops if s['brand'] == brand and point(s) == point(marker)]
        seq = int(stop['both_seq'])
        check(marker['ref'] == ref and marker['status'] == 'listed' and
              review['source_id'] == stop['ref'] == marker['market']+'-'+ref and
              review['decision'] == stop['action'] == 'add' and
              review['name'] == stop['name'] and review['url'] == stop['url'] == url and
              (not result or seq == result[-1]['seq'] + 1), 'Changed island stop '+key)
        if previous:
            leg = metres(point(previous), point(stop))
            check(abs(leg - float(stop['both_leg_km'])*1000) < .000001, 'Island leg')
            legs.append(round(leg, 6))
        result.append(dict(seq=seq, key=key, ref=ref, url=url,
                           **{f: stop[f] for f in ('id', 'lat', 'lon', 'name')}))
        previous = stop
    first = result[0]['seq']
    visits = [(int(r['seq']), r['id']) for r in rows(DATA/'both.csv')
              if first <= int(r['seq']) < first + len(keys)]
    check(visits == [(r['seq'], r['id']) for r in result] and
          [round(x) for x in legs] == [347, 100], 'Changed island itinerary')
    return dict(stops=result, legs_m=legs, total_m=round(sum(legs), 6))


def audit():
    q, = [r for r in rows(SOURCES/'brand/quarter/fieldcheck.csv')
          if r['brand'] == 'kfc' and r['country'] == 'PH' and r['scope'] == 'market']
    page, = [r for r in rows(STORES/'directories.csv') if r['market'] == 'PH']
    markers = [r for r in rows(STORES/'markers.csv') if r['market'] in ('PH', 'mcd-PH')]
    official = {point(r): r for r in markers if r['market'] == 'PH' and r['status'] == 'listed'}
    stops = [r for r in rows(DATA/'stops.csv') if r['country'] == 'PH']
    kfc = [s for s in stops if s['brand'] == 'kfc']
    by_point = {point(s): s for s in kfc}
    check(len(kfc) == len(by_point) == len({s['id'] for s in kfc}) == int(q['snapshot']) == 637
          and int(q['benchmark']) == 475 and int(q['difference']) == len(kfc)-475
          and q['as_of'] == '2026-09-30', 'Check quarter or route revision')
    check(len(official) == int(page['listed']) == int(page['rows']) == 366 and
          page['date_utc'] == '2026-12-27' and
          len({r['ref'] for r in official.values()}) == 366 and
          len({r['key'] for r in markers}) == len(markers) and official.keys() <= by_point.keys(),
          'Expected one exact route coordinate per listed KFC')
    exact = Counter('atp' if 'atp' in by_point[p]['sources'].split('|')
                    else by_point[p]['sources'] for p in official)
    check(exact == {'atp': 364, 'locator': 2}, 'Exact matches changed')
    # Remove all exact coordinate matches on the route side only. A candidate
    # near a marker could duplicate its existing stop or be a distinct outlet.
    rest = [s for s in kfc if point(s) not in official]
    check(len(rest) == 271 and all(s['action'] == 'carry' for s in rest), 'Residual cohort')
    check(all(('osm' not in s['sources'].split('|')) == ('check' in s['flags'].split('|'))
              for s in rest), 'Residual flags changed')
    degrees = {radius: Counter() for radius in RADII}
    pairs = []
    for s in rest:
        distances = [(metres(point(s), p), p) for p in official]
        nearest, p = min(distances)
        counts = {}
        for radius in RADII:
            links = [t for d, t in distances if d <= radius]
            degrees[radius].update(links)
            counts[radius] = len(links)
        pairs.append((nearest, s['id'], p, counts, s))
    results = []
    for d, ident, p, counts, s in sorted(pairs):
        row = dict(id=ident, sources=s['sources'], flags=s['flags'], key=official[p]['key'],
                   slug=official[p]['slug'], matched_id=by_point[p]['id'], distance_m=f'{d:.3f}')
        for r in RADII:
            row[f'links_{r}m'] = counts[r]
            row[f'unique_{r}m'] = int(counts[r] == 1 and degrees[r][p] == 1)
        results.append(row)
    counts = [dict(radius_m=r, residual=sum(t[f'links_{r}m'] > 0 for t in results),
                   markers=len(degrees[r]), pairs=sum(degrees[r].values()),
                   unique_pairs=sum(t[f'unique_{r}m'] for t in results)) for r in RADII]
    summary = dict(brand='kfc', market='PH', quarter=q['as_of'], disclosed=int(q['benchmark']),
                   route=len(kfc), difference=int(q['difference']), locator_date=page['date_utc'],
                   listed=len(official), exact_by_source=exact, residual=len(rest),
                   residual_sources=Counter(s['sources'] for s in rest),
                   residual_check=sum('check' in s['flags'].split('|') for s in rest),
                   min_residual_to_locator_m=float(results[0]['distance_m']), thresholds=counts,
                   boracay=boracay(stops, {r['key']: r for r in markers}))
    return results, summary


def main(write):
    table, summary = audit()
    buffer = io.StringIO(newline='')
    writer = csv.DictWriter(buffer, list(table[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(table)
    outputs = {'neighbors.csv': buffer.getvalue(),
               'summary.json': json.dumps(summary, indent=2, ensure_ascii=False, sort_keys=True)+'\n'}
    for name, content in outputs.items():
        if write:
            (HERE/name).write_bytes(content.encode('utf-8'))
        else:
            check((HERE/name).read_bytes() == content.encode('utf-8'), 'Stale '+name)
    print('PH: 366 direct coordinate matches, 271 residual stops, 3 island visits checked.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Regenerate the two local outputs')
    main(parser.parse_args().write)
