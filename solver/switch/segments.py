"""Sparse-switch bounds from minimum forests in the two single-brand proofs."""
import json
import math

from switches import DATA, D, bound, fold


def arc(a, b):
    def series(x):
        term = total = x
        for i in range(1, 25):
            term = term * x * x * (2 * i - 1) ** 2 // (D * D * 2 * i * (2 * i + 1))
            total += term
            if not term:
                break
        return total

    x = min(D, max(0, math.isqrt(sum((u - v) ** 2 for u, v in zip(a, b))) - 4))
    value = series(x)
    if x > D // 2:
        z = D * D - x * x
        c = math.isqrt(z)
        if c * c < z:
            c += 1
        value = max(value, 2 * series(math.isqrt(D * (D - c) // 2)))
    return value


def forest_curve(points, proof):
    # The two single-brand MST certificates are replayed by tools/verify.py.
    const, folded, extra = fold(proof['prices_cm'], proof['combs'])
    tree = proof['tree_edges']
    weights = []
    for u, v in zip(tree[::2], tree[1::2], strict=True):
        weights.append(arc(points[u], points[v]) + folded[u] + folded[v]
                       + extra[min(u, v), max(u, v)])
    if len(weights) != len(points) - 1 or sum(weights) + const != proof['lower_cm']:
        raise ValueError('incorrect single-brand spanning tree cost')
    prices = sorted(folded)
    initial = proof['lower_cm'] - prices[1] + prices[0]
    changes = [2 * p - w for p, w in zip(prices[1:], sorted(weights, reverse=True), strict=True)]
    return initial, changes


def support_lines(start, changes):
    # There are k+1 runs, at least one of each brand. Ignoring the alternation
    # constraint, the cheapest k-1 additions are a lower bound.
    total = start
    for k, diff in enumerate(sorted(changes), 1):
        if diff >= 0:
            break
        yield k, -diff, total - diff * k
        total += diff


def add_sparse(values, points, labels):
    start = 0
    changes = []
    for c, name in enumerate(['mcd', 'kfc']):
        proof = json.loads((DATA / f'bounds/{name}.json').read_text())
        own = [xyz for xyz, label in zip(points, labels) if label == c]
        first, slopes = forest_curve(own, proof)
        start += first
        changes.extend(slopes)
    for k, p, b in support_lines(start, changes):
        if k > 1024:
            break
        if k in {1, 2, 3, 5, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024}:
            if b - p * k > max(v - q * k for q, v in values.items()):
                values[p] = b
