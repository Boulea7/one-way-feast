"""How much does a nearby KFC tell us if a stop can only be used once?"""
import argparse
from collections import deque
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.extra import deliver
from tools.field_sources import xyz
from tools.verify import distance, expect, R

RADII = (.5, 1, 2, 5, 20)
PLACES = ROOT / 'sources/regional/cn-kfc.csv'
STOPS = ROOT / 'data/fieldcheck/stops.csv'


def select(source, key, value):
    with source.open(encoding='utf-8-sig', newline='') as fp:
        rows = sorted((r for r in csv.DictReader(fp) if r[key] == value), key=lambda r: r['id'])
    expect(len({r['id'] for r in rows}) == len(rows) and rows, 'Need distinct, populated IDs')
    return rows


def digest(points):
    # Ignore route order. Bind the actual vertices, categories and coordinates.
    data = ''.join(','.join([r['id'], r.get('country', 'CN'), r['lat'], r['lon']])+'\n' for r in points)
    return hashlib.sha256(data.encode()).hexdigest()


def certify(adj, mate):
    """Prove maximal cardinality by constructing a vertex cover of the same size."""
    expect(len(mate) == len(adj), 'Assignment shape')
    owner = {}
    for i, j in enumerate(mate):
        if j == -1:
            continue
        expect(j in adj[i] and j not in owner, 'Reused or out-of-range KFC')
        owner[j] = i
    queue = deque(i for i, j in enumerate(mate) if j == -1)
    reached = set(queue)
    right = set()
    while queue:
        i = queue.popleft()
        for j in adj[i]:
            if j == mate[i] or j in right:
                continue
            expect(j in owner, 'Augmenting path in proposed assignment')
            right.add(j)
            if owner[j] not in reached:
                reached.add(owner[j])
                queue.append(owner[j])
    # Every edge touches an unreached directory row or a reached route vertex.
    expect(all(j in right for i in reached for j in adj[i]), 'Uncovered edge')
    expect(len(adj) - len(reached) + len(right) == len(owner), 'Cover/assignment discrepancy')
    return len(owner)


def count(adj, n):
    offsets, targets = [0], []
    for group in adj:
        targets.extend(group)
        offsets.append(len(targets))
    graph = csr_matrix(([1]*len(targets), targets, offsets), shape=(len(adj), n), dtype='int8')
    mate = maximum_bipartite_matching(graph, perm_type='column').tolist()
    return certify(adj, mate)


def scenarios(places, stops):
    # Chord search retrieves a superset. Use the actual arc for every cutoff.
    chord = 2*math.sin(max(RADII)/(2*R))
    hits = cKDTree(xyz(stops)).query_ball_point(xyz(places), chord+1e-12)
    edges = [[(j, distance(p, stops[j])) for j in group] for p, group in zip(places, hits)]
    mainland = {j for j, stop in enumerate(stops) if stop['country'] == 'CN'}
    results = []
    for km in RADII:
        adj = [[j for j, d in group if d <= km] for group in edges]
        near = sum(bool(group) for group in adj)
        size = count(adj, len(stops))
        local = count([[j for j in group if j in mainland] for group in adj], len(stops))
        expect(local <= size <= near and local <= len(mainland), 'Invalid bounds')
        results.append(dict(km=km, isolated=len(adj)-near, competing=near-size,
                            paired=size, mainland_only=local))
    return dict(rows=len(places), stops=len(stops), mainland=len(mainland), radii=results,
                directory_sha256=digest(places), stops_sha256=digest(stops))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    args = cli.parse_args()
    data = scenarios(select(PLACES, 'decision', 'restaurant_name'), select(STOPS, 'brand', 'kfc'))
    deliver(HERE/'assignment.json', (json.dumps(data, indent=2)+'\n').encode(), args.write)
    print('Verified one-to-one capacities at', RADII, 'km:', [r['paired'] for r in data['radii']])


if __name__ == '__main__':
    main()
