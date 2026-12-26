"""Search only. The verifier needs none of this code, NumPy, or SciPy."""

import os
import subprocess
import sys
import warnings
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.optimize import OptimizeWarning, linprog
from scipy.spatial import cKDTree

from solver.bound import bound
from solver.revised_dual.revise import links, read

DIAMETER = 2 * bound.R / 100000


def arc(delta):
    return DIAMETER * np.arcsin(np.minimum(1, np.linalg.norm(delta, axis=-1) / DIAMETER))


def costs(proof):
    """Reproduce effective prices and nonnegative pair corrections for search."""
    p = proof["prices_cm"].copy()
    incidence = [[] for _ in p]

    def boundary(group, w):
        for i in group:
            p[i] -= w
            incidence[i].append((group, 2 * w / 100000))

    for q, *comb in proof["combs"]:
        for group in comb:
            boundary(group, q)
    groups = proof["groups"]
    for q, _, edges in proof["path_cuts"]:
        peak = defaultdict(int)
        for u, v, w in edges:
            for a, b in ((u, v), (v, u)):
                peak[a] = max(peak[a], q * w)
                for i in groups[a]:
                    incidence[i].append((groups[b], q * w / 100000))
        for a, w in peak.items():
            boundary(groups[a], w)
    return np.array(p) / 100000, incidence


def kruskal(xyz, p, incidence, pool):
    """A sparse tree suggests a laminar family. Only price.cpp uses the full graph."""
    n = len(p)
    a, b = np.asarray(sorted(pool)).T
    weight = arc(xyz[a] - xyz[b]) + p[a] + p[b]
    for k, (u, v) in enumerate(zip(a.tolist(), b.tolist())):
        weight[k] += sum(w for g, w in incidence[u] if v in g)
    root = list(range(n))
    groups = [[i] for i in root]
    label = root.copy()
    children = [None] * n
    parent = [-1] * (2 * n - 1)
    h = np.full(2 * n - 1, -np.inf)
    for k in np.argsort(weight, kind="stable"):
        u, v = root[a[k]], root[b[k]]
        if u == v:
            continue
        if len(groups[u]) < len(groups[v]):
            u, v = v, u
        t = len(children)
        children.append((label[u], label[v]))
        parent[label[u]] = parent[label[v]] = label[u] = t
        h[t] = weight[k]
        for i in groups[v]:
            root[i] = u
        groups[u].extend(groups[v])
        groups[v] = []
    if len(children) != 2 * n - 1:
        raise ValueError("Disconnected seed graph")
    # Leaves of every subtree occupy one interval.
    order = []
    stack = [2 * n - 2]
    span = [None] * (2 * n - 1)
    while stack:
        t = stack.pop()
        if t < n:
            span[t] = slice(len(order), len(order) + 1)
            order.append(t)
        else:
            stack.extend(reversed(children[t]))
    for t in range(n, 2 * n - 1):
        u, v = children[t]
        span[t] = slice(span[u].start, span[v].stop)
    order = np.array(order)

    def merges(i):
        row = np.zeros(n, dtype=int)
        while parent[i] != -1:
            t = parent[i]
            u, v = children[t]
            row[order[span[v if u == i else u]]] = t
            i = t
        return row

    return h, children, merges


def tune(points, added, proof, pool, nearby, count):
    """Jointly price a small neighborhood of withdrawals and remote additions."""
    xyz = np.array(points) / 100000
    n = len(points)
    p, incidence = costs(proof)
    index = cKDTree(xyz)
    # Focus on additions outside existing dense clusters. Limit the restricted LP.
    extra = np.array(added).reshape(-1, 3) / 100000
    nearest = index.query(extra)[0]
    picks = [extra[k] for k in np.argsort(-nearest)[:16] if nearest[k] >= 15]
    anchors = picks + [xyz[v] for v in sorted(nearby)]
    if not anchors:
        return []
    neighbors = index.query(anchors, k=min(count, n))[1].reshape(len(anchors), -1)
    active = sorted(set(int(i) for i in neighbors.T.flat[:1000]))
    for v in active:
        for u in np.atleast_1d(index.query(xyz[v], k=min(n, 20))[1]):
            if u != v:
                pool.add(tuple(sorted((v, int(u)))))
    h, children, merges = kruskal(xyz, p, incidence, pool)
    var = {i: j for j, i in enumerate(active)}
    m = len(active) + len(picks)
    cap = 150.0
    # Positive x reduces a point price, positive y reduces a merge height.
    # lambda is an estimated singleton allowance for one remote addition.
    xbounds = [(-cap, min(cap, max(0, p[i] - p.min()))) for i in active]
    bounds = xbounds + [(None, None)] * len(picks)
    row, col, val, rhs = [], [], [], []

    def add(terms, limit):
        for j, c in terms:
            row.append(len(rhs))
            col.append(j)
            val.append(c)
        rhs.append(limit)

    def height(t):
        return m + t - n

    # A merge can rise above its old height only when all pairs across it
    # touch an active vertex. The constraints preserve the order of heights.
    full = set(active)
    for t in range(n, 2 * n - 1):
        u, v = children[t]
        if u in full and v in full:
            full.add(t)
        bounds.append((-2 * cap if u in full or v in full else 0, 2 * cap))
        for k in (u, v):
            if k >= n:
                add([(height(t), 1), (height(k), -1)], h[t] - h[k])

    def correction(i):
        shift = np.zeros(n)
        for group, weight in incidence[i]:
            shift[group] += weight
        return shift

    for i in active:
        t = merges(i)
        slack = arc(xyz - xyz[i]) + p + p[i] + correction(i) - h[t]
        # One row per merge for edges to stationary points. The LP estimates
        # a candidate only, so discard expensive pairs and cap large windows.
        best = {}
        possible = np.flatnonzero(slack <= 2 * cap)
        if len(possible) > 1024:
            possible = possible[np.argsort(slack[possible])[:1024]]
        for j in possible:
            if j < i and j in var:
                continue
            key = (t[j], var.get(j, -1))
            best[key] = min(best.get(key, np.inf), slack[j])
        for (k, j), z in best.items():
            terms = [(var[i], 1), (height(k), -1)]
            if j != -1:
                terms.append((j, 1))
            add(terms, max(0, z))
            # Inexpensive active pairs are useful seeds for exact pricing.
        for j in possible[np.argsort(slack[possible])[:36]]:
            pool.add(tuple(sorted((i, int(j)))))

    # Sample low-cost old endpoint pairs for each extra stop. A cheap pair
    # missed here only weakens the search. All endpoints, all old pairs and
    # all inter-addition chains are checked independently by the verifier.
    for k, point in enumerate(picks):
        score = arc(xyz - point) + p
        ids = np.argsort(score)[:64]
        for j, u in enumerate(ids):
            t = merges(u)
            costs_u = score[u] + score + correction(u) - h[t]
            for v in ids[:j]:
                terms = [(len(active) + k, 1), (height(t[v]), -1)]
                terms.extend((var[i], 1) for i in (u, v) if i in var)
                add(terms, costs_u[v])

    mat = sparse.coo_matrix((val, (row, col)), shape=(len(rhs), len(bounds)))
    print(f"Search: {len(active)} prices, {len(picks)} isolated stops", file=sys.stderr)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", "Unrecognized options.*threads", OptimizeWarning)
        lp = linprog([-2] * len(active) + [-1] * len(picks) + [1] * (n - 1),
                     A_ub=mat, b_ub=rhs, bounds=bounds, method="highs-ds",
                     options={"threads": 1, "time_limit": 45})
    if not lp.success:
        print(f"Retaining projected prices: {lp.message}", file=sys.stderr)
        return []
    return [[i, z] for i, x in zip(active, lp.x) if (z := -round(float(x) * 100000))]


def hierarchy(n, groups):
    """Repack compact v3 groups as binary merge indices for find/price.cpp."""
    owner = list(range(n))
    sizes = [1] * n
    joins, labels = [], [None] * len(groups)
    for k in sorted(range(len(groups)), key=lambda i: len(groups[i])) + [None]:
        group = range(n) if k is None else groups[k]
        a, *rest = sorted({owner[i] for i in group})
        for b in rest:
            joins.append((a, b))
            sizes.append(sizes[a] + sizes[b])
            a = len(sizes) - 1
        if sizes[a] != len(group):
            raise ValueError("Regional path groups do not form a laminar family")
        for v in group:
            owner[v] = a
        if k is not None:
            labels[k] = a
    return joins, labels


def price_tree(binary, points, proof, shifts, pool):
    n = len(points)
    joins, labels = hierarchy(n, proof["groups"])
    prices = proof["prices_cm"].copy()
    for i, delta in shifts:
        prices[i] += delta
    combs, cuts = proof["combs"], proof["path_cuts"]
    lines = [f"{n} {len(combs)} {len(cuts)}"]
    lines.extend(f"{x} {y} {z}" for x, y, z in points)
    lines.append(bound.integers(prices))
    lines.extend(f"{a} {b} 0" for a, b in joins)
    bound.append_combs(lines, combs)
    for q, mx, edges in cuts:
        lines.append(f"{q} {mx} {len(edges)}")
        lines.extend(f"{labels[u]} {labels[v]} {w}" for u, v, w in edges)
    lines.append(str(len(pool)))
    lines.extend(f"{i} {j}" for i, j in sorted(pool))
    result = subprocess.run([binary, "--mst"], input="\n".join(lines) + "\n", text=True,
                            stdout=subprocess.PIPE, check=True)
    _, *tree = map(int, result.stdout.split())
    return links(tree)


def build(tmp, data, count):
    if not 0 <= count <= 256:
        raise ValueError("Expected 0 to 256 neighbors")
    source = Path(bound.__file__).parent
    binary = tmp / "price"
    subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "-O3", "-I", source,
                    source / "find/price.cpp", "-o", binary], check=True)

    def search(brand, points, added, rows, old, gone, proof, seed):
        idx = {r["id"]: i for i, r in enumerate(rows)}
        order = [idx[r["id"]] for r in read(data / "records" / f"{brand}.csv", ["id"])
                 if r["id"] in idx]
        if sorted(order) != list(range(len(points))):
            raise ValueError("Invalid v1.2.0 route")
        pool = seed | {tuple(sorted(e)) for e in pairwise(order)}
        survivors = {i: j for j, i in enumerate(i for i in range(old["n"]) if i not in gone)}
        adjacent = {survivors[v] for a, b in links(old["tree_edges"]) for u, v in ((a, b), (b, a))
                    if u in gone and v in survivors}
        shifts = tune(points, added, proof, pool, adjacent, count) if count else []
        tree = price_tree(binary, points, proof, shifts, pool) if shifts or gone else seed
        return dict(price_changes_cm=shifts, remove_edges=sorted(map(list, seed - tree)),
                    add_edges=sorted(map(list, tree - seed)))

    return search
