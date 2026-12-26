"""Reconnect open-path segments by adding new edges and separating subtours."""

import math
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.spatial.distance import cdist
from scipy.sparse import csc_matrix


RADIUS = 6371.0088
EPS = 1e-7  # kilometres


def costs(vectors, ends):
    """Index 0 is the artificial depot. Every incident arc has cost zero."""
    xyz = vectors[ends]
    chord = cdist(xyz, xyz)
    arc = 2 * RADIUS * np.arcsin(np.minimum(1., chord / 2))
    arc[ends == 0] = 0.
    arc[:, ends == 0] = 0.
    return arc


def chains(path, cuts):
    """Cut before each marked position, including before position 0 if chosen."""
    cuts = np.unique(cuts)
    if len(cuts) < 3 or cuts[0] < 0 or cuts[-1] >= len(path):
        raise ValueError('Choose at least three distinct positions in the cycle')
    pieces = np.split(path, cuts)
    return pieces[1:-1] + [np.concatenate((pieces[-1], pieces[0]))]


def ports(parts):
    """A singleton needs two edges. Other chains need one at each end."""
    ends, owner, degree, first, last = [], [], [], [], []
    for i, part in enumerate(parts):
        first.append(len(ends))
        ends.append(part[0])
        owner.append(i)
        if len(part) == 1:
            degree.append(2)
        else:
            ends.append(part[-1])
            owner.append(i)
            degree.extend((1, 1))
        last.append(len(ends) - 1)
    return tuple(np.asarray(a) for a in (ends, owner, degree, first, last))


def stitch(parts, owner, first, last, edges):
    """Traverse a connected degree-two solution, choosing each chain's direction."""
    graph = [[] for _ in owner]
    for u, v in edges:
        graph[u].append(v)
        graph[v].append(u)
    out, used = [], set()
    start = x = first[0]
    while True:
        i = owner[x]
        if i in used:
            raise ValueError('Repeated chain')
        used.add(i)
        out.append(parts[i] if x == first[i] else parts[i][::-1])
        y = first[i] + last[i] - x
        x = graph[y].pop()
        graph[x].remove(y)
        if x == start:
            break
    if len(used) != len(parts):
        raise ValueError('Disconnected solution')
    result = np.concatenate(out)
    return np.roll(result, -np.flatnonzero(result == 0)[0])


def candidates(dist, ends, owner, first, last, neighbors):
    """Include the current matching even when it has very long edges."""
    size = len(ends)
    allowed = owner[:, None] != owner
    if 0 < neighbors < size:
        score = np.where(allowed, dist, np.inf)
        free = ends == 0
        score[:, free] = np.inf
        idx = np.argpartition(score, neighbors - 1, axis=1)[:, :neighbors]
        keep = np.zeros_like(allowed)
        keep[np.arange(size)[:, None], idx] = True
        keep[free] = True
        keep[last, np.roll(first, -1)] = True
        allowed &= keep | keep.T
    return np.nonzero(np.triu(allowed, 1))


def clusters(n, u, v, order):
    """Yield nested components of a partial edge set by decreasing affinity."""
    label = list(range(n))
    members = [[i] for i in range(n)]
    for k in order:
        a, b = label[u[k]], label[v[k]]
        if a == b:
            continue
        if len(members[a]) < len(members[b]):
            a, b = b, a
        for i in members[b]:
            label[i] = a
        members[a].extend(members[b])
        if len(members[a]) == n:
            return
        if len(members[a]) < n - 1:
            yield members[a]


def blossoms(n, u, v, x):
    """Separate odd boundary sets around components of fractional edges."""
    fraction = np.minimum(x, 1. - x)
    active = np.flatnonzero(fraction > 1e-6)
    if not len(active):
        return
    order = active[np.argsort(-fraction[active], kind='stable')]
    for group in clusters(n, u, v, order):
        inside = np.zeros(n, dtype=bool)
        inside[group] = True
        if inside.sum() > n // 2:
            inside = ~inside
        crossing = inside[u] != inside[v]
        if fraction[crossing].sum() >= 1. - 1e-6:
            continue
        heavy = crossing & (x > .5)
        k = int(heavy.sum())
        if k % 2:
            # For any integral tour: 2*x(E(S)) + x(boundary(S)) = 2*|S|.
            # Add x(F) <= |F| and x(F) <= x(boundary(S)), then round down.
            columns = np.flatnonzero((inside[u] & inside[v]) | heavy)
            yield columns.tolist(), int(inside.sum()) + k // 2


def optimize(parts, vectors, neighbors=10, rounds=14, nodes=36):
    """Find a shorter cycle. Never accept a fractional or disconnected result."""
    ends, owner, degree, first, last = ports(parts)
    dist = costs(vectors, ends)
    old = math.fsum(dist[last, np.roll(first, -1)])
    a, b = candidates(dist, ends, owner, first, last, neighbors)
    weight = dist[a, b]
    u, v = owner[a], owner[b]
    size, n = len(ends), len(parts)
    # Contract every retained chain to a supervertex for connectivity only.
    # Crossing bounds use sum(x_internal) <= |S|-1 since degrees total 2|S|.
    rows = [[] for _ in ends]
    for k, (x, y) in enumerate(zip(a, b)):
        rows[x].append(k)
        rows[y].append(k)
    lower, upper = degree.tolist(), degree.tolist()
    known = set()

    def separate(group, solution=None):
        inside = np.zeros(n, dtype=bool)
        inside[group] = True
        if inside[0]:
            inside = ~inside
        key = inside.tobytes()
        if key in known:
            return False
        if inside.sum() > n // 2:
            inside = ~inside
        limit = int(inside.sum()) - 1
        columns = np.flatnonzero(inside[u] & inside[v])
        if len(columns) <= limit:
            return False
        if solution is not None and solution[columns].sum() <= limit + 1e-6:
            return False
        known.add(key)
        rows.append(columns.tolist())
        lower.append(-np.inf)
        upper.append(limit)
        return True

    # Preload some likely subtour cuts from the spherical minimum spanning tree.
    real = np.flatnonzero((ends[a] != 0) & (ends[b] != 0))
    for group in clusters(n, u, v, real[np.argsort(weight[real], kind='stable')]):
        separate(group)

    binary = False
    for _ in range(rounds):
        ii = np.repeat(np.arange(len(rows)), [len(row) for row in rows])
        jj = np.fromiter((j for row in rows for j in row), dtype=np.int32, count=len(ii))
        A = csc_matrix((np.ones(len(ii)), (ii, jj)), shape=(len(rows), len(weight)))
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', message='Unrecognized options.*threads.*')
            result = milp(weight, integrality=int(binary), bounds=Bounds(0., 1.),
                          constraints=LinearConstraint(A, lower, upper),
                          options={'threads': 1, 'mip_rel_gap': 1e-10, 'node_limit': nodes})
        if result.x is None or result.fun + EPS >= old:
            break
        x = result.x
        active = np.flatnonzero(x > 1e-6)
        order = active[np.argsort(-x[active], kind='stable')]
        before = len(rows)
        for group in clusters(n, u, v, order):
            separate(group, x)
        if not binary:
            for columns, bound in blossoms(n, u, v, x):
                rows.append(columns)
                lower.append(-np.inf)
                upper.append(bound)
        if len(rows) != before:
            continue
        if np.any(np.abs(x - np.rint(x)) > 1e-6):
            if binary:
                break
            binary = True
            continue
        take = x > .5
        gain = old - math.fsum(weight[take])
        if gain > EPS:
            route = stitch(parts, owner, first, last, zip(a[take], b[take]))
            return route, gain
        break
    return None, 0.
