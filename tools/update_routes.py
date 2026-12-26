"""Produce the fixed-order supplement and independently check its distances and geometry."""
import argparse
from decimal import Decimal
import hashlib
from itertools import pairwise
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from solver.insert.plan import solve
from tools.extra import BASE, DEST, FIELDS, materialize, csv_bytes, deliver
from tools.journey import xyz, distance
from tools.verify import rows, geometry, expect

HEADER = 'seq id leg_km total_km'.split()


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def latitude_longitude(items):
    return [(item['lat'],item['lon']) for item in items]


def build(mode, stores, places, write):
    route = BASE/'routes'/f'{mode}.csv'
    before = [r['id'] for r in rows(route)]
    match = lambda row: mode == 'both' or row['brand'] == mode
    expect(len(before) == len(set(before)) and set(before)=={s for s,r in stores.items() if match(r)},
           'Invalid base route')
    old = [stores[i] for i in before]
    added = [q for q in places if match(q)]
    n = len(old)
    result = solve(latitude_longitude(old), latitude_longitude(added))
    path = result.pop('path')
    source = old + added
    expect(sorted(path) == list(range(len(source))) and [i for i in path if i<n]==list(range(n)),
           'Wrong permutation or old order changed')
    final = [source[t] for t in path]
    expect(len({s['id'] for s in final}) == len(source), 'Duplicate ID')
    pts = [xyz(r) for r in final]
    legs = [0.,*(distance(a,b) for a,b in pairwise(pts))]
    total = math.fsum(legs)
    extra = total - math.fsum(distance(x,y) for x,y in pairwise(map(xyz,old)))
    lo,hi = [Decimal(result[k+'_added_km']) for k in ('lower','upper')]
    expect(0<=lo<=hi and float(lo)-2e-8<=extra<=float(hi)+2e-8,'Length mismatch')
    expect(result['unique_optimum_certified'] and hi<Decimal(result['second_lower_added_km']),
           'Cannot certify uniqueness in this release')
    shape = geometry(final)
    expect(shape['overlap_pairs']==0,'Overlapping arcs')
    out,insertions = [],[]
    cumulative = 0.
    for i,(r,leg) in enumerate(zip(final,legs,strict=True),1):
        cumulative += leg
        out.append(dict(seq=i,id=r['id'],leg_km=f'{leg:.6f}',total_km=f'{cumulative:.6f}'))
        if path[i-1]>=n:
            insertions.append(dict(seq=i,id=r['id']))
    expect(len(insertions)==len(added) and abs(total-cumulative)<5e-7,'Cumulative length mismatch')
    target = DEST/f'{mode}.csv'
    if write:
        deliver(target,csv_bytes(HEADER,out),True)
    else:
        for a,b in zip(out,rows(target),strict=True):
            expect(list(b)==HEADER and str(a['seq'])==b['seq'] and a['id']==b['id']
                   and all(abs(float(a[k])-float(b[k]))<1.1e-6 for k in HEADER[-2:]),
                   'Unexpected route contents')
    print(f'{mode}: {len(final):,} IDs, {total:,.6f} km (+{extra:.6f}), '
          f"{shape['crossing_pairs']} crossing(s), {shape['overlap_pairs']} overlap(s).",flush=True)
    return dict(base_sha256=checksum(route), sha256=checksum(target), count=len(final),
                distance_km=round(total,6), insertions=insertions, geometry=shape, **result)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args = cli.parse_args()
    fresh = list(materialize())
    deliver(DEST/'extra.csv',csv_bytes(FIELDS,fresh),args.write)
    stores = {s['id']:s for s in rows(BASE/'stores.csv')}
    review = dict(stores_sha256=checksum(BASE/'stores.csv'),extra_sha256=checksum(DEST/'extra.csv'),
                  extra=fresh, routes={mode:build(mode,stores,fresh,args.write) for mode in ('kfc','mcd','both')})
    data = (json.dumps(review,ensure_ascii=False,indent=2)+'\n').encode()
    deliver(DEST/'plan.json',data,args.write)


if __name__=='__main__':
    main()
