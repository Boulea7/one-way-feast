"""Build or independently verify the fixed-order benchmark for three routes."""
import argparse
import csv
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path

from solver.insert.plan import audit, distance, point
if __package__:
    from .scalable import solve
    from .verify_scaled import verify
else:
    from scalable import solve
    from verify_scaled import verify


def read(data, name, fingerprints):
    raw = (data / name).read_bytes()
    fingerprints[name] = hashlib.sha256(raw).hexdigest()
    return csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))


def compute(data, witness=None):
    fingerprints = {}
    lookup, seed, extra = {}, {}, {}
    for filename in ['stores.csv', 'updates/extra.csv', 'records/extra.csv']:
        for row in read(data, filename, fingerprints):
            key = row['id']
            if not key or key in lookup or row['brand'] not in ('mcd', 'kfc'):
                raise ValueError('invalid store identities')
            lookup[key] = row['lat'], row['lon']
            target = extra if filename == 'records/extra.csv' else seed
            target[key] = row['brand']
    routes = {}
    for brand in ['both', 'kfc', 'mcd']:
        ids = [r['id'] for r in read(data, f'updates/{brand}.csv', fingerprints)]
        expected = {key for key, b in seed.items() if brand in ('both', b)}
        if len(ids) != len(expected) or set(ids) != expected:
            raise ValueError('seed membership mismatch')
        add = [key for key, b in extra.items() if brand in ('both', b)]
        a, b = [lookup[key] for key in ids], [lookup[key] for key in add]
        if witness is None:
            certificate = {}
            result = solve(a, b, certificate=certificate)
        else:
            certificate = witness['routes'][brand]['certificate']
            result = verify(a, b, certificate)
        path = result.pop('path')
        if [j for j in path if j < len(a)] != list(range(len(a))) or sorted(path) != list(range(len(path))):
            raise ValueError('invalid expanded order')
        if len(path) != len(ids) + len(add):
            raise ValueError('missing stores')
        keys = ids + add
        ordered = ''.join(keys[j] + '\n' for j in path)
        routes[brand] = dict(seed_count=len(ids), added_count=len(add),
                             path_sha256=hashlib.sha256(ordered.encode()).hexdigest(),
                             **result, certificate=certificate)
    return dict(version=1, unit_per_km=audit.UNIT, inputs=fingerprints, routes=routes)


def arc_sum(ids, lookup):
    lo = hi = 0
    last = None
    for key in ids:
        current = point(lookup[key])
        if last is not None:
            lo += distance(last, current, False)
            hi += distance(last, current, True)
        last = current
    return lo, hi


def signed_km(units):
    return ('-' if units < 0 else '') + audit.km(abs(units))


def compare(data, result):
    """Optional interval comparison; record routes are not inputs to the proof."""
    digests = {}
    lookup = {r['id']: (r['lat'], r['lon'])
              for source in ['stores.csv', 'updates/extra.csv', 'records/extra.csv']
              for r in read(data, source, digests)}
    summary = {}
    for name, item in result['routes'].items():
        seed = [r['id'] for r in read(data, f'updates/{name}.csv', digests)]
        new = [r['id'] for r in read(data, 'records/extra.csv', digests)
               if name in ('both', r['brand'])]
        record = [r['id'] for r in read(data, f'records/{name}.csv', digests)]
        if sorted(seed + new) != sorted(record):
            raise ValueError('record comparison requires identical membership')
        lo, hi = arc_sum(seed, lookup)
        lo += int(Decimal(item['lower_added_km']) * audit.UNIT)
        hi += int(Decimal(item['upper_added_km']) * audit.UNIT)
        low, high = arc_sum(record, lookup)
        summary[name] = dict(fixed_lower_km=audit.km(lo), fixed_upper_km=audit.km(hi),
                             record_lower_km=audit.km(low), record_upper_km=audit.km(high),
                             saved_lower_km=signed_km(lo - high), saved_upper_km=signed_km(hi - low))
    for key, value in result['inputs'].items():
        if digests[key] != value:
            raise ValueError('inputs changed during comparison')
    return dict(inputs=digests, comparison=summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('data'))
    parser.add_argument('--verify', type=Path)
    parser.add_argument('--compare', action='store_true')
    args = parser.parse_args()
    if args.verify:
        original = args.verify.read_text()
        result = compute(args.data, json.loads(original))
        if json.dumps(result, separators=(',', ':')) + '\n' != original:
            raise ValueError('proof or input mismatch')
        if args.compare:
            print(json.dumps(compare(args.data, result), indent=2))
        else:
            for name, route in result['routes'].items():
                print(name, {k: v for k, v in route.items() if k != 'certificate'})
    else:
        if args.compare:
            parser.error('--compare requires --verify')
        print(json.dumps(compute(args.data), separators=(',', ':')))


if __name__ == '__main__':
    main()
