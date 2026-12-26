"""Replay a dispersed-insertion proof independently from the search.

Scan every old-gap/new-stop pair. No range tree, adaptive pricing, Dijkstra,
frontier pruning, or insertion solver is called. Share only the integer metric.
"""
from math import isqrt

from solver.insert.plan import audit, distance, point


def require(test, msg):
    if not test:
        raise ValueError(msg)


def chord_row(p, new):
    if p is None:
        return [0] * len(new)
    return [max(0, isqrt(audit.squared(p[1], q[1])) - 4) for q in new]


def screened(old, new, prices, pad, removed):
    """Independent all-pairs sweep, retaining just two chord rows."""
    budget = sum(prices) + pad
    before = [0] * len(new)
    for i, after_point in enumerate([*old, None]):
        after = chord_row(after_point, new)
        rough = [a + b - removed[i] for a, b in zip(before, after)]
        before = after
        if min(rough) > budget:
            continue
        # Delete the largest cost until every remaining vertex is affordable.
        order = sorted(range(len(new)), key=rough.__getitem__)
        limit = budget
        while order and rough[order[-1]] > limit:
            limit -= prices[order.pop()]
        if not order:
            continue
        left = {j: distance(old[i - 1], new[j], False) if i else 0 for j in order}
        right = {j: distance(new[j], after_point, False) if after_point else 0 for j in order}
        order.sort(key=lambda j: left[j] + right[j])
        while order and left[order[-1]] + right[order[-1]] - removed[i] > limit:
            limit -= prices[order.pop()]
        if order:
            yield i, order, left, right


def enumerate_blocks(vertices, left, right, prices, pad, removed, link):
    """Enumerate simple paths by prefix; only prune with a certified suffix bound."""
    # Double all reduced edge weights to avoid fractions. Distinct from
    # the search, only suffixes are relaxed, via Bellman inequalities.
    budget = 2 * (pad + removed)
    suffix = {v: 2 * right[v] - prices[v] for v in vertices}
    weights = {v: {w: 2 * link(v, w) - prices[v] - prices[w] for w in vertices if w != v}
               for v in vertices}
    credit = sum(sum(sorted(min(0, x) for x in row.values())[:2]) for row in weights.values())
    for _ in vertices:
        changed = False
        for u in vertices:
            for v, w in weights[u].items():
                value = max(0, w) + suffix[v]
                if value < suffix[u]:
                    suffix[u] = value
                    changed = True
        if not changed:
            break
    require(all(suffix[u] <= max(0, w) + suffix[v] for u, row in weights.items()
                for v, w in row.items()), 'invalid suffix relaxation')

    # Any prefix with its negative edges clamped to zero has at most
    # this much credit available in the entire path (including its past).
    limit = budget - credit // 2
    checked = 0

    def visit(order, mask, paid, zeroed):
        nonlocal checked
        j = order[-1]
        if zeroed + suffix[j] > limit:
            return
        checked += 1
        require(checked <= 1000000, 'too many viable prefixes')
        total = paid + 2 * right[j] - prices[j] - 2 * removed
        if total <= 2 * pad:
            require(total % 2 == 0, 'fractional block')
            yield mask, total // 2, order
        for v, w in weights[j].items():
            if not mask & (1 << v):
                yield from visit(order + (v,), mask | (1 << v), paid + w, zeroed + max(0, w))

    for v in vertices:
        value = 2 * left[v] - prices[v]
        yield from visit((v,), 1 << v, value, value)


def group_costs(options, k):
    """Group by shared vertices, then evaluate all subsets with no forgetting."""
    parent = list(range(k))

    def root(i):
        while i != parent[i]:
            i = parent[i]
        return i

    for choices in options.values():
        first = choices[0][2][0]
        for _, _, block in choices:
            for j in block:
                parent[root(j)] = root(first)
    groups = {}
    for i in range(k):
        groups.setdefault(root(i), []).append(i)
    lower, relaxed = 0, 0
    margins = []
    for origin, vertices in groups.items():
        target = sum(1 << j for j in vertices)
        states = {0: [0]}
        for choices in options.values():
            if root(choices[0][2][0]) != origin:
                continue
            nxt = {used: costs.copy() for used, costs in states.items()}
            for mask, value, _ in choices:
                for used, costs in states.items():
                    if used & mask:
                        continue
                    values = nxt.setdefault(used | mask, [])
                    values.extend(v + value for v in costs)
                    values.sort()
                    del values[2:]
                    require(len(nxt) <= 200000, 'verification state limit')
            states = nxt
        require(target in states, 'incomplete proof')
        lower += states[target][0]
        relaxed += min(costs[0] for costs in states.values())
        if len(states[target]) > 1:
            margins.append(states[target][1] - states[target][0])
    return lower, relaxed, margins


def verify(existing, extra, certificate):
    """Return a freshly checked answer, irrespective of claimed result fields."""
    old, new = list(map(point, existing)), list(map(point, extra))
    n, k = len(old), len(new)
    prices, pad, moves = (certificate[key] for key in ('prices', 'pad', 'moves'))
    require(n and k and len(prices) == k and type(pad) is int and pad > 0, 'dimensions')
    require(all(type(p) is int and p >= 0 for p in prices), 'price')
    require(all(len(m) >= 2 and all(type(j) is int for j in m) for m in moves), 'move syntax')
    trace = {i: tuple(block) for i, *block in moves}
    require(len(trace) == len(moves) and all(0 <= i <= n for i in trace), 'gap index')
    require(sorted(j for block in trace.values() for j in block) == list(range(k)), 'new indices')

    removed = [0] + [distance(a, b, True) for a, b in zip(old, old[1:])] + [0]
    cache = {}

    def link(i, j):
        key = (i, j)
        if key not in cache:
            cache[key] = distance(new[i], new[j], False)
        return cache[key]

    options = {}
    for i, vertices, left, right in screened(old, new, prices, pad, removed):
        entries = list(enumerate_blocks(vertices, left, right, prices, pad, removed[i], link))
        if entries:
            options[i] = entries
    first, partial, margins = group_costs(options, k)
    require(first <= partial + pad, 'omitted block not excluded')
    second = min([partial + pad] + [first + m for m in margins])
    path, upper, lower = [], 0, 0
    for i in range(n + 1):
        if i in trace:
            require(any(block == trace[i] for _, _, block in options.get(i, ())), 'absent block')
            path.extend(n + j for j in trace[i])
            if 0 < i < n:
                upper -= distance(old[i - 1], old[i], False)
                lower -= removed[i]
        if i < n:
            path.append(i)
    all_points = old + new
    for u, v in zip(path, path[1:]):
        if max(u, v) >= n:
            lower += distance(all_points[u], all_points[v], False)
            upper += distance(all_points[u], all_points[v], True)
    require(lower == first + sum(prices) and upper >= max(0, lower), 'wrong primal order')
    other = second + sum(prices)
    return dict(path=path, lower_added_km=audit.km(max(0, lower)), upper_added_km=audit.km(upper),
                second_lower_added_km=audit.km(max(0, other)),
                unique_optimum_certified=other > upper,
                retained_gaps=len(options), used_gaps=len(trace))
