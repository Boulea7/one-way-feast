"""Replay stored price changes on the full graph and rebuild the chart summary."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

from switches import DATA, HERE, bound, fold
from segments import add_sparse

BUNDLE = HERE / 'prices.bin.z'
SUMMARY = HERE / 'summary.json'


def graph():
    stores = (DATA / 'stores.csv').read_bytes()
    proof = json.loads((DATA / 'bounds/both.json').read_text())
    result = json.loads((HERE / 'result.json').read_text())
    digest = hashlib.sha256(stores).hexdigest()
    if digest != proof['input_sha256'] or digest != result['stores_sha256']:
        raise ValueError('different store snapshot')
    for name, field in [('bounds/both.json', 'certificate_sha256'), ('routes/both.csv', 'route_sha256')]:
        if hashlib.sha256((DATA / name).read_bytes()).hexdigest() != result[field]:
            raise ValueError('changed certificate or route')
    points = bound.read_points(stores, 'both')
    labels = [int(row['brand'] == 'kfc')
              for row in csv.DictReader(io.StringIO(stores.decode('utf-8-sig'), newline=''))]
    return result, points, labels, proof['prices_cm'], proof['combs']


def request(points, labels, prices, combs):
    const, folded, extra = fold(prices, combs)
    # The optimizer adds both dummy edges and subtracts twice the folded
    # prices. Keep only the remaining, invariant comb constant here.
    offset = const - sum(sorted(folded)[:2]) + 2 * sum(folded)
    rows = [f'{len(points)} {len(extra)} {offset}']
    rows.extend(f'{x} {y} {z} {w} {c}'
                for (x, y, z), c, w in zip(points, labels, folded, strict=True))
    rows.extend(f'{u} {v} {q}' for (u, v), q in extra.items())
    return '\n'.join(rows) + '\n'


def build(folder):
    binary = Path(folder) / 'support'
    subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++17', '-O3', str(HERE / 'support.cpp'),
                    '-o', str(binary)], check=True)
    return binary


def evaluate(binary, header, trials):
    with subprocess.Popen([binary], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        proc.stdin.write(header)
        for penalty, rounds, changes in trials:
            print(penalty, rounds, *changes, file=proc.stdin, flush=True)
            value, *witness = map(int, proc.stdout.readline().split())
            if len(witness) != (len(changes) if rounds else 0):
                raise ValueError('invalid output length')
            yield penalty, value, witness
        proc.stdin.close()
        if proc.wait():
            raise ValueError('invalid full-graph input')


def encode(witnesses, n):
    record = struct.Struct(f'<i{n}i')
    raw = b''.join(record.pack(p, *delta) for p, delta in sorted(witnesses.items()))
    return zlib.compress(raw, level=9)


def decode(blob, n):
    rows = {}
    for p, *delta in struct.iter_unpack(f'<i{n}i', zlib.decompress(blob)):
        if p in rows:
            raise ValueError('duplicate penalty')
        rows[p] = delta
    return rows


def summary(result, labels, values):
    cap = result['route_upper_cm']
    n = len(labels)
    limit = min(n - 1, 2 * min(sum(labels), n - sum(labels)))
    lower, upper = 1, limit
    lines = []
    for p, b in sorted(values.items()):
        lines.append(dict(penalty_cm=p, lower_cm=b))
        if p > 0:
            lower = max(lower, -((cap - b) // p))
        elif p < 0:
            upper = min(upper, (cap - b) // (-p))
        if b - p * result['route_switches'] > cap:
            raise ValueError('line contradicts feasible route')
    single = 0
    for brand in ['mcd', 'kfc']:
        proof = json.loads((DATA / f'bounds/{brand}.json').read_text())
        if proof['brand'] != brand or proof['input_sha256'] != result['stores_sha256']:
            raise ValueError('unmatched single-brand bound')
        single += proof['lower_cm']
    if single > cap:
        lower = max(lower, 2)
    output = {key: result[key] for key in ['n', 'stores_sha256', 'route_upper_cm', 'route_switches']}
    return dict(output, count_upper=limit, minimum_switches=lower, maximum_switches=upper,
                one_switch_lower_cm=single, lines=lines)


def replay(bundle=BUNDLE):
    result, points, labels, prices, combs = graph()
    n = len(points)
    witnesses = decode(bundle.read_bytes(), n)
    fixed = {0: result['zero_cm']}
    for key in ['minimum_bound', 'maximum_bound']:
        item = result[key]
        fixed[item['penalty_cm']] = item['lower_cm']
    trials = [(p, 0, [0] * n) for p in fixed]
    trials.extend((p, 0, delta) for p, delta in witnesses.items())
    values = {}
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        for p, b, _ in evaluate(build(folder), request(points, labels, prices, combs), trials):
            if p not in values and p in fixed and b != fixed[p]:
                raise ValueError('mismatch against dense Prim')
            values[p] = max(values.get(p, b), b)
    add_sparse(values, points, labels)
    return summary(result, labels, values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--bundle', type=Path, default=BUNDLE)
    args = parser.parse_args()
    body = json.dumps(replay(args.bundle), indent=2) + '\n'
    if args.check:
        if SUMMARY.read_text() != body:
            raise ValueError('support lines or summary do not match')
        print('Verified complete-graph support lines and switch bounds.')
    else:
        print(body, end='')
