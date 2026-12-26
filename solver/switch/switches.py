"""Compute conditional bounds on the number of changes of brand."""
import csv
import hashlib
import io
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from collections import Counter

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'data'
sys.path.insert(0, str(HERE.parent / 'bound'))
import bound

D = 2 * bound.R


def fold(prices, combs):
    n = len(prices)
    if not all(type(p) is int and abs(p) <= D for p in prices):
        raise ValueError('price')
    const = -2 * sum(prices)
    folded = prices.copy()
    extra = Counter()
    for q, handle, *teeth in combs:
        if (type(q) is not int or not 0 < q <= D or len(teeth) < 3 or len(teeth) % 2 == 0):
            raise ValueError('comb')
        seen = set()
        for group in [handle, *teeth]:
            members = set(group)
            if (not 2 <= len(group) <= 96 or len(members) != len(group)
                    or not all(type(i) is int and 0 <= i < n for i in group)):
                raise ValueError('members')
            if group is not handle:
                if seen & members or not members.intersection(handle) or not members.difference(handle):
                    raise ValueError('tooth')
                seen.update(members)
            for i in group:
                folded[i] -= q
            for edge in itertools.combinations(sorted(group), 2):
                extra[edge] += 2 * q
        const += q * (3 * len(teeth) + 1)
    if min(folded) < -8 * D:
        raise ValueError('folded price')
    return const + sum(sorted(folded)[:2]), folded, extra


def build(folder):
    binary = Path(folder) / 'forest'
    subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++17', '-O3', str(HERE / 'forest.cpp'),
                    '-o', str(binary)], check=True)
    return binary


def forest(binary, points, colours, folded, extra):
    lines = [str(len(points))]
    lines.extend(f'{x} {y} {z} {p} {c}' for (x, y, z), p, c in zip(points, folded, colours, strict=True))
    lines.extend(f'{u} {v} {w}' for (u, v), w in extra.items())
    result = subprocess.run([binary], input='\n'.join(lines) + '\n', text=True, stdout=subprocess.PIPE,
                            check=True)
    edges = [tuple(map(int, line.split())) for line in result.stdout.splitlines()]
    if len(edges) != 2 * len(points) - 3:
        raise ValueError('incomplete forests')
    return edges


def load():
    stores = (DATA / 'stores.csv').read_bytes()
    witness = (DATA / 'bounds/both.json').read_bytes()
    proof = json.loads(witness)
    sha = hashlib.sha256(stores).hexdigest()
    if proof['input_sha256'] != sha or proof['brand'] != 'both' or proof['method'] != bound.COMB_METHOD:
        raise ValueError('certificate input')
    points = bound.read_points(stores, 'both')
    rows = list(csv.DictReader(io.StringIO(stores.decode('utf-8-sig'), newline='')))
    colours = [int(row['brand'] == 'kfc') for row in rows]
    if len(proof['prices_cm']) != len(points) or set(colours) != {0, 1}:
        raise ValueError('store count or colours')
    const, folded, extra = fold(proof['prices_cm'], proof['combs'])
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        edges = forest(build(folder), points, colours, folded, extra)
    return rows, colours, edges, const, proof['lower_cm'], sha, hashlib.sha256(witness).hexdigest()


def kruskal(edges, colours, const, penalty):
    n = len(colours)
    parent = list(range(n))

    def root(u):
        while u != parent[u]:
            parent[u] = parent[parent[u]]
            u = parent[u]
        return u

    count = 0
    total = const
    merged = 0
    for w, u, v in sorted((w + penalty * (colours[u] != colours[v]), u, v) for u, v, w in edges):
        a, b = root(u), root(v)
        if a == b:
            continue
        parent[a] = b
        count += colours[u] != colours[v]
        total += w
        merged += 1
        if merged == n - 1:
            return total, count
    raise ValueError('disconnected graph')


def search(edges, colours, const, cap, sign):
    # For t>0, maximize (B(sign*t)-cap)/t. Its derivative has
    # the sign of cap minus the selected tree's unpenalized cost.
    lo, hi = 1, 1000000
    best = None
    while lo <= hi:
        t = (lo + hi) // 2
        penalty = sign * t
        value, changes = kruskal(edges, colours, const, penalty)
        if best is None or (value - cap) * abs(best[0]) > (best[1] - cap) * t:
            best = penalty, value
        if value - penalty * changes <= cap:
            lo = t + 1
        else:
            hi = t - 1
    p, value = best
    switches = -sign * ((cap - value) // abs(p))
    return dict(penalty_cm=p, lower_cm=value, switches=switches)


SCALE = 1000000


def fine(row):
    sy, cy = bound.sincos(row['lat'].strip(), 90)
    sx, cx = bound.sincos(row['lon'].strip(), 180)
    unit = bound.S ** 2
    return tuple((v * bound.R * SCALE + unit // 2) // unit for v in (cy * cx, cy * sx, sy * bound.S))


def arc_upper(a, b):
    d = D * SCALE
    x = math.isqrt(sum((u - v) ** 2 for u, v in zip(a, b))) + 5
    if 2 * x > d:
        raise ValueError('route leg exceeds supported chord')
    term = total = x
    for k in range(1, 25):
        denominator = d * d * 2 * k * (2 * k + 1)
        term = -(-(term * x * x * (2 * k - 1) ** 2) // denominator)
        total += term
    return total + (term + 2) // 3


def report(rows, colours, edges, const, original, sha, witness):
    zero, _ = kruskal(edges, colours, const, 0)
    if zero != original:
        raise ValueError('different zero-penalty lower bound')
    blob = (DATA / 'routes/both.csv').read_bytes()
    index = {row['id']: i for i, row in enumerate(rows)}
    route = [index[row['id']] for row in csv.DictReader(io.StringIO(blob.decode()))]
    if sorted(route) != list(range(len(rows))):
        raise ValueError('route is not a permutation')
    length = sum(arc_upper(a, b) for a, b in itertools.pairwise(fine(rows[i]) for i in route))
    cap = (length + SCALE - 1) // SCALE
    actual = sum(colours[a] != colours[b] for a, b in itertools.pairwise(route))
    return dict(stores_sha256=sha, certificate_sha256=witness, route_sha256=hashlib.sha256(blob).hexdigest(),
                n=len(rows), forest_edges=len(edges), zero_cm=zero, route_upper_cm=cap,
                route_switches=actual, minimum_bound=search(edges, colours, const, cap, 1),
                maximum_bound=search(edges, colours, const, cap, -1))


if __name__ == '__main__':
    print(json.dumps(report(*load()), indent=2))
