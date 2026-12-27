"""Check the contiguous Mauritius segment with all local edge choices.

All other IDs keep their position. A free terminal, if any, is represented by
a dummy endpoint with zero-cost edges. Only this local test uses mm costs.
"""
import argparse
from itertools import combinations, pairwise
import math
from pathlib import Path
import sys
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.fieldcheck import DEST, merge
from tools.revised_points import read
from tools.verify import distance, expect


def path_cost(a, b):
    return round(distance(a, b) * 1_000_000) if a and b else 0


def optimize(points, *, exclude_published=False):
    """Solve a finite complete path by iteratively excluding disconnected cycles."""
    n = len(points)
    edges = list(combinations(range(n), 2))
    weights = np.array([path_cost(points[i], points[j]) for i, j in edges], dtype=float)
    degree = [1] + [2] * (n - 2) + [1]
    rows = [[k for k, e in enumerate(edges) if i in e] for i in range(n)]
    low, high = list(degree), list(degree)
    if exclude_published:
        # The input order is the published path. Every feasible path has n-1
        # edges and the first anchor fixes its orientation. Forbid exactly
        # that edge set, including the dummy edge when the terminal is free.
        rows.append([k for k, (i, j) in enumerate(edges) if j == i + 1])
        low.append(-math.inf)
        high.append(n - 2)
    for step in range(100):
        cols = np.array([k for row in rows for k in row])
        index = np.repeat(np.arange(len(rows)), list(map(len, rows)))
        matrix = csr_matrix((np.ones(len(cols)), (index, cols)), shape=(len(rows), len(edges)))
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', message='Unrecognized options.*threads.*')
            result = milp(weights, integrality=1, bounds=Bounds(0, 1),
                          constraints=LinearConstraint(matrix, low, high),
                          options={'threads': 1, 'mip_rel_gap': 0.0})
        expect(result.success and result.mip_gap < 1e-10, result.message)
        adj = [[] for _ in points]
        for (i, j), x in zip(edges, result.x, strict=True):
            expect(abs(x - round(x)) < 1.e-6, 'Non-integer edge')
            if round(x):
                adj[i].append(j)
                adj[j].append(i)
        expect(list(map(len, adj)) == degree, 'Unexpected degree')
        path = [0]
        while path[-1] != n - 1:
            path.append(next(j for j in adj[path[-1]] if j not in path))
        if len(path) == n:
            best = sum(path_cost(points[i], points[j]) for i, j in pairwise(path))
            expect(0 <= best - result.mip_dual_bound + 1e-4 < .5, 'Unclosed local objective')
            return path, best, step + 1
        unseen = set(range(n)) - set(path)
        while unseen:
            loop = {unseen.pop()}
            frontier = list(loop)
            while frontier:
                for j in adj[frontier.pop()]:
                    if j in unseen:
                        unseen.remove(j)
                        loop.add(j)
                        frontier.append(j)
            # A connected Hamiltonian path cannot contain a proper cycle.
            rows.append([k for k, (i, j) in enumerate(edges) if i in loop and j in loop])
            low.append(-math.inf)
            high.append(len(loop) - 1)
    raise RuntimeError('Local cuts did not converge')


def audit(folder, brand, active, *, runner_up=False):
    route = [p['id'] for p in read(folder / (brand + '.csv'), ['id'])]
    ids = [i for i, key in enumerate(route) if active[key]['country'] == 'MU']
    lo, hi = min(ids), max(ids)
    expect(0 < lo and ids == list(range(lo, hi + 1)), 'Expected one contiguous block')
    anchors = [active[k] for k in route[lo-1:hi+2]]
    if hi == len(route) - 1:
        anchors.append(None)
    incumbent = sum(path_cost(p, q) for p, q in pairwise(anchors))
    perm, optimum, solves = optimize(anchors)
    result = [anchors[k]['id'] for k in perm[1:-1]]
    expect(sorted(result) == sorted(route[lo:hi+1]), 'Changed store membership')
    print(brand, f'{lo+1}–{hi+1}', 'free end' if not anchors[-1] else 'fixed neighbours',
          incumbent, optimum, 'saving (mm)', incumbent - optimum, 'solves', solves, flush=True)
    if runner_up and incumbent == optimum:
        alt, cost, rounds = optimize(anchors, exclude_published=True)
        alternate = [anchors[k]['id'] for k in alt[1:-1]]
        expect(sorted(alternate) == sorted(result) and alternate != route[lo:hi+1],
               'Expected a different order of the same island stops')
        expect(cost >= optimum, 'Alternative is shorter than the computed optimum')
        # Equal-cost alternatives count as ties. When the onward neighbour
        # is fixed the last island stop need not be the trip's terminal.
        print(brand, 'runner-up (mm)', cost, 'gap (mm)', cost - optimum,
              'last MU (published, alternative)', route[hi], alternate[-1],
              'route end (published, alternative)', route[-1],
              alternate[-1] if anchors[-1] is None else route[-1], 'solves', rounds, flush=True)
    return route[:lo] + result + route[hi+1:], incumbent - optimum


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=DEST)
    parser.add_argument('--runner-up', action='store_true',
                        help='Find the shortest different island order, including possible ties')
    args = parser.parse_args()
    active, _ = merge(args.folder)
    for name in ('kfc', 'mcd', 'both'):
        _, saved = audit(args.folder, name, active, runner_up=args.runner_up)
        expect(saved == 0, 'A shorter local path exists')
