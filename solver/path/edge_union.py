"""Try a new open path on the union of two paths, preserving shared arcs."""
from collections import defaultdict
import csv
import math
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

from portfolio import cycles, rows
from solve import sphere


def contract(graph):
    """Assign every non-interior vertex to the start of its shared run."""
    index = {}
    for start, links in enumerate(graph):
        if len(links) == 2 or start in index:
            continue
        x, previous = start, -1
        while True:
            index[x] = start
            following = [y for y in graph[x] if y != previous]
            if not following:
                break
            previous, x = x, following[0]
    return index


def components(endpoints, selected):
    graph = defaultdict(list)
    for k in selected:
        a, b = endpoints[k]
        graph[a].append(b)
        graph[b].append(a)
    labels, count = {}, 0
    for i in sorted(graph):
        if i in labels:
            continue
        stack = [i]
        while stack:
            x = stack.pop()
            if x not in labels:
                labels[x] = count
                stack.extend(graph[x])
        count += 1
    return labels, count


def walk(graph):
    if any(len(row) != 2 for row in graph):
        raise RuntimeError('Invalid degree')
    out = [0]
    previous, x = 0, min(graph[0])
    while x and len(out) < len(graph):
        out.append(x)
        a, b = graph[x]
        previous, x = x, (a if b == previous else b)
    if x or len(out) != len(graph) or len(set(out)) != len(graph):
        raise RuntimeError('Invalid path')
    return out


def reassemble(a, b, arc, rounds=32, nodes=80):
    """A zero-cost dummy vertex 0 keeps either endpoint free to move."""
    if len(a) != len(b) or sorted(a) != list(range(len(a))) or sorted(a) != sorted(b):
        raise ValueError('Orders must permute the same integer labels')
    old, new = set(cycles(a)), set(cycles(b))
    edges = sorted(old ^ new)
    if not edges:
        return a
    weights = np.array([arc(i, j) for i, j in edges])
    graph = [[] for _ in a]
    for i, j in old & new:
        graph[i].append(j)
        graph[j].append(i)
    index = contract(graph)
    # One binary choice per non-shared edge. Each touched site needs
    # either one or two more links, depending on its retained degree.
    incident = defaultdict(list)
    endpoints = []
    for k, (i, j) in enumerate(edges):
        incident[i].append(k)
        incident[j].append(k)
        endpoints.append((index[i], index[j]))
    matrix = list(incident.values())
    left = [2 - len(graph[i]) for i in incident]
    right = left.copy()
    cuts = set()
    for step in range(rounds):
        counts = np.array([len(row) for row in matrix])
        ii = np.repeat(np.arange(len(matrix)), counts)
        jj = np.array([j for row in matrix for j in row])
        A = csc_matrix((np.ones(len(ii)), (ii, jj)), shape=(len(matrix), len(edges)))
        # scipy forwards the native thread option to HiGHS.
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', message='Unrecognized options.*threads.*')
            result = milp(weights, integrality=1, bounds=Bounds(0., 1.),
                          constraints=LinearConstraint(A, left, right),
                          options={'threads': 1, 'mip_rel_gap': 1e-10, 'node_limit': nodes})
        if result.x is None:
            print('Reassembly stopped:', result.message, flush=True)
            break
        selected = [k for k, value in enumerate(result.x) if value > .5]
        labels, count = components(endpoints, selected)
        print('Reassembly', step, 'components', count, 'cuts', len(cuts), flush=True)
        if count == 1:
            for k in selected:
                i, j = edges[k]
                graph[i].append(j)
                graph[j].append(i)
            return walk(graph)
        # Every separated component must connect to the rest twice.
        crossing = defaultdict(list)
        for k, (u, v) in enumerate(endpoints):
            i, j = labels[u], labels[v]
            if i != j:
                crossing[i].append(k)
                crossing[j].append(k)
        for cut in crossing.values():
            if tuple(cut) not in cuts:
                cuts.add(tuple(cut))
                matrix.append(cut)
                left.append(2)
                right.append(math.inf)
    return a


def optimize(coords, parents, output):
    def order(p):
        return [r['id'] for r in rows(p)]

    names = ['', *order(parents[0])]
    ix = {k: i for i, k in enumerate(names)}
    if len(ix) != len(names) or set(names[1:]) != coords.keys():
        raise ValueError('Incorrect site set')
    points = [None] + sphere([coords[k] for k in names[1:]]).tolist()

    def arc(i, j):
        if not i or not j:
            return 0.
        return 12742.0176 * math.asin(min(1, math.dist(points[i], points[j]) * .5))

    def length(path):
        return math.fsum(arc(i, j) for i, j in cycles(path))

    current = list(range(len(names)))
    for donor in parents[1:]:
        # Relabel the working route before each pairing. This also fixes
        # tie-breaking if the same region admits several equal choices.
        old = current
        other = [0] + [ix[k] for k in order(donor)]
        indices = {k: i for i, k in enumerate(old)}
        choice = reassemble(list(range(len(names))), [indices[k] for k in other],
                            lambda i, j: arc(old[i], old[j]))
        candidate = [old[i] for i in choice]
        current = min((candidate, old, other), key=length)
        print(donor, f'saved {length(old)-length(current):.6f} km', flush=True)
    with output.open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['id'])
        writer.writerows([names[k]] for k in current[1:])
