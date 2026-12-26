"""Explain a batch insertion, counting every replaced arc just once."""
import argparse
from collections import Counter, defaultdict
from itertools import pairwise
from math import fsum
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.extra import BASE, DEST, csv_bytes, deliver
from tools.journey import xyz, distance
from tools.verify import rows, expect
from solver.insert.plan import solve


FIELDS = 'mode country first_seq last_seq previous_id added_ids next_id before_km after_km extra_km'.split()
MODES = ('kfc','mcd','both')
STORY = 'add-4c420435bb36e'


def split_gaps(way, new):
    """Return zero-based half-open ranges of consecutive new stops, including ends."""
    start = None
    for i,key in enumerate(way):
        if key in new:
            if start is None:
                start = i
        elif start is not None:
            yield start,i
            start = None
    if start is not None:
        yield start,len(way)


def check_brazil(start, way, old, new, total):
    """Solve the isolated 23-stop experiment before claiming a regional saving."""
    keys = [k for k,v in new.items() if v['country']=='BR']
    def coordinates(table, order):
        return [(table[k]['lat'],table[k]['lon']) for k in order]
    result = solve(coordinates(old,start), coordinates(new,keys))
    points = start+keys
    keep = set(points)
    expect(result['unique_optimum_certified'] and
           [points[i] for i in result['path']]==[s for s in way if s in keep],
           'Brazilian stops have moved when considered separately')
    expect(float(result['lower_added_km'])-1e-8 <= total <= float(result['upper_added_km'])+1e-8,
           'Brazil-only objective does not reconcile')
    print(f"      Brazil-only unique optimum: +[{result['lower_added_km']}, {result['upper_added_km']}] km")


def analyze(mode, old, new):
    stores = old | new
    start = [s['id'] for s in rows(BASE/'routes'/f'{mode}.csv')]
    way = [s['id'] for s in rows(DEST/f'{mode}.csv')]
    intended = {k for k,s in new.items() if mode=='both' or s['brand']==mode}
    expect(len(way)==len(set(way)) and set(way)-set(start)==intended
           and [s for s in way if s not in new]==start, 'Wrong route or changed base order')
    points = {k:xyz(stores[k]) for k in way}
    def length(keys):
        return fsum(distance(points[a],points[b]) for a,b in pairwise(keys))
    groups = defaultdict(list)
    details = []
    for i,j in split_gaps(way,new):
        codes = {new[k]['country'] for k in way[i:j]}
        # A multi-country gap cannot be assigned to any one country without an extra rule.
        expect(len(codes)==1,'New mixed-market detour. Revisit the country interpretation.')
        country, = codes
        previous,following = way[i-1] if i else '',way[j] if j<len(way) else ''
        before = length([previous,following]) if previous and following else 0.
        after = length(way[max(0,i-1):j+1])
        expect(after>=before-1e-10,'Triangle inequality failed')
        groups[country].append(after-before)
        details.append(dict(mode=mode,country=country,first_seq=i+1,last_seq=j,previous_id=previous,
                            added_ids='|'.join(way[i:j]),next_id=following,before_km=f'{before:.6f}',
                            after_km=f'{after:.6f}',extra_km=f'{after-before:.6f}'))
    expect(abs(fsum(map(fsum,groups.values()))-(length(way)-length(start)))<5e-8,'Detours do not add up')
    for cc,costs in sorted(groups.items()):
        count = sum(new[k]['country']==cc for k in intended)
        print(f'{mode:>4}  {cc}  {count:2d} stops / {len(costs):2d} gaps    +{fsum(costs):11.6f} km')
    if STORY in intended:
        check_brazil(start,way,old,new,fsum(groups['BR']))
        i = way.index(STORY)
        left,right = way[i-1],way[i+1]
        a,b,c = length([left,STORY]),length([STORY,right]),length([left,right])
        print(f'      Iguatemi #{i+1}: {left} → {right}  {a:.9f} + {b:.9f} − {c:.9f} = {a+b-c:.9f} km')
    return details


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args = cli.parse_args()
    old = {s['id']:s for s in rows(BASE/'stores.csv')}
    new = {s['id']:s for s in rows(DEST/'extra.csv')}
    details = [row for b in MODES for row in analyze(b,old,new)]
    pairs = Counter(old[row['previous_id']]['brand']+' → '+old[row['next_id']]['brand']
                    for row in details if row['mode']=='both' and row['country']=='BR')
    print('Brazil, combined route, brands on both sides of the gap:',dict(pairs))
    target = DEST/'detours.csv'
    if args.write:
        deliver(target,csv_bytes(FIELDS,details),True)
    else:
        for got,stored in zip(details,rows(target),strict=True):
            expect(list(stored)==FIELDS and all(str(got[k])==stored[k] for k in FIELDS[:-3])
                   and all(abs(float(got[k])-float(stored[k]))<1.1e-6 for k in FIELDS[-3:]),
                   'Stale split by gap')


if __name__=='__main__':
    main()
