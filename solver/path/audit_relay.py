"""Audit open-path orders containing all original records and supplemental points."""
import argparse
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import audit
from tools.verify import expect, geometry, rows


def check(folder, mode, stores, seed, lower, quick):
    path = folder / f'{mode}.csv'
    order = list(rows(path))
    ids = [r['id'] for r in order]
    n = len(ids)
    expected = {k for k, row in stores.items() if mode == 'both' or row['brand'] == mode}
    expect(n == len(expected) and set(ids) == expected, 'Stop mismatch')
    points = [stores[k] for k in ids]
    pairs = {tuple(sorted(x)) for x in zip(ids, ids[1:])}
    expect(len(pairs) == n-1 and ids[0] != ids[-1], 'Not a simple path')
    old = [r['id'] for r in rows(seed / f'{mode}.csv')]
    old_pairs = {tuple(sorted(x)) for x in zip(old, old[1:])}
    expect(len(old) == len(set(old)) and set(old) <= expected, 'Invalid reference order')
    shape = geometry(points)
    expect(not shape['crossing_pairs'] and not shape['overlap_pairs'], 'Unsuitable geometry')
    coords = [(Decimal(r['lat']), Decimal(r['lon'])) for r in points]
    vectors = [audit.project(c) for c in coords]
    chords = [math.isqrt(audit.squared(a, b)) for a, b in zip(vectors, vectors[1:])]
    upper = [audit.arc(c, upper=True) for c in chords]
    lo = hi = 0
    for i, r in enumerate(order):
        expect(int(r['seq']) == i + 1, 'Position mismatch')
        left = audit.arc(chords[i-1]) if i else 0
        right = upper[i-1] if i else 0
        lo += left
        hi += right
        expect(audit.within(r['leg_km'], left, right, 10**5), f'Bad leg {i+1}')
        expect(audit.within(r['total_km'], lo, hi, 10**7), f'Bad running total {i+1}')
    gap = ((hi - lower) * 10000 + lower - 1) // lower
    expect(0 < lower <= hi, 'Invalid reference lower bound')
    result = dict(brand=mode, stops=n, first=ids[0], last=ids[-1],
                  route_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  route_interval_km=[audit.km(lo), audit.km(hi)], geometry=shape,
                  new_pairs=len(pairs-old_pairs), removed_pairs=len(old_pairs-pairs),
                  inherited_lower_km=audit.km(lower), gap_ceiling_pct=f'{gap//100}.{gap%100:02d}')
    if not quick:
        result.update(audit.reversals(coords, vectors, chords, upper))
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--data', type=Path, default=ROOT / 'data')
    cli.add_argument('--extra', type=Path, action='append', default=[])
    cli.add_argument('--seed-folder', type=Path)
    cli.add_argument('--folder', type=Path, required=True)
    cli.add_argument('--brand', choices=['kfc', 'mcd', 'both'])
    cli.add_argument('--quick', action='store_true', help='Skip reversal proof')
    args = cli.parse_args()
    seed = args.seed_folder or args.data / 'updates'
    base = args.data / 'stores.csv'
    digest = hashlib.sha256(base.read_bytes()).hexdigest()
    stores = {}
    for path in [base, *(args.extra or [args.data / 'updates' / 'extra.csv'])]:
        for row in rows(path):
            key = row['id']
            expect(key and key not in stores and row['brand'] in ('mcd', 'kfc'), 'Invalid store ID')
            stores[key] = row
    for mode in [args.brand] if args.brand else ['kfc', 'mcd', 'both']:
        # The original certificate is checked by tools/verify.py. Shortcutting any
        # added stops in an open path cannot increase spherical distance.
        cert = json.loads((args.data / 'bounds' / f'{mode}.json').read_bytes())
        expect(cert['input_sha256'] == digest and mode == cert['brand'] and
               cert['radius_km'] == 6371.0088, 'Wrong reference certificate')
        lower = cert['lower_cm'] * (audit.UNIT // 100000)
        print(json.dumps(check(args.folder, mode, stores, seed, lower, args.quick)), flush=True)


if __name__ == '__main__':
    main()
