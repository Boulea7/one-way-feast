"""Two rewires that break the tour separately but work together."""
import argparse
import csv
from itertools import pairwise, product
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Consecutive pairs give old undirected legs. Rotate by one for the replacements.
GROUPS = {
    'OK': [1942, 1943, 1950, 1949, 2174, 2173, 1963, 1962],
    'WI_MI': [1377, 1378, 1383, 1384, 2096, 2095, 2097, 2098, 1378, 1379],
}


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def split(seq):
    return {tuple(sorted(pair)) for pair in zip(seq[::2], seq[1::2])}


def check(data):
    stores = {r['id']: r for f in ('stores.csv', 'updates/extra.csv') for r in read(data/f)
              if r['brand'] == 'kfc'}
    points = {int(r['seq']): stores[r['id']] for r in read(data/'updates/kfc.csv')}
    n = len(points)
    if n != 24159 or set(points) != set(range(1, n+1)) or {r['id'] for r in points.values()} != set(stores):
        raise ValueError('This example uses the 24,159-stop KFC supplement')
    coords = {k: tuple(math.radians(float(v[t])) for t in ('lat', 'lon')) for k, v in points.items()}

    def distance(i, j):
        x, y = coords[i]
        u, v = coords[j]
        h = math.sin((x-u)/2)**2 + math.cos(x)*math.cos(u)*math.sin((y-v)/2)**2
        return 12742.0176 * math.asin(math.sqrt(h))

    def km(edges):
        return round(math.fsum(distance(i, j) for i, j in edges), 6)

    legs = set(pairwise(range(1, n+1)))
    separation = min(distance(i, j) for i, j in product(*GROUPS.values()))
    result = {'stations': [], 'changes': {}, 'min_between_km': round(separation, 6), 'states': []}
    for i in sorted(set().union(*GROUPS.values())):
        result['stations'].append(dict(seq=i, **{k: points[i][k] for k in ('id','city','region','lat','lon')}))
    for name, seq in GROUPS.items():
        old, new = split(seq), split(seq[1:]+seq[:1])
        if len(old) != len(new) or not old <= legs or new & legs:
            raise ValueError('Invalid exchange')
        result['changes'][name] = dict(remove=sorted(old), add=sorted(new),
                                       old_km=km(old), new_km=km(new))
    cuts = sorted(i for part in result['changes'].values() for i, _ in part['remove'])
    blocks = {chr(65+j): (a+1, b) for j, (a, b) in enumerate(pairwise(cuts))}
    result['blocks'] = blocks
    for mask in range(4):
        edges = legs.copy()
        for bit, changes in enumerate(result['changes'].values()):
            if mask & (1 << bit):
                edges.difference_update(changes['remove'])
                edges.update(changes['add'])
        adj = {i: [] for i in points}
        for i, j in edges:
            adj[i].append(j)
            adj[j].append(i)
        if any(len(v) != (1 if i in (1, n) else 2) for i, v in adj.items()):
            raise ValueError('Wrong degree')
        # The first component runs from the original first to last stop.
        # All later components must be cycles since they have no endpoints.
        seen, sizes, words = set(), [], []
        for i in range(1, n+1):
            if i in seen:
                continue
            current, chain = i, []
            while current is not None:
                seen.add(current)
                chain.append(current)
                current = min((j for j in adj[current] if j not in seen), default=None)
            sizes.append(len(chain))
            order = {x: k for k, x in enumerate(chain)}
            parts = []
            for letter, (left, right) in blocks.items():
                if left not in order:
                    continue
                if abs(order[left]-order[right]) != right-left:
                    raise ValueError('Block is no longer intact')
                sign = letter if order[left] <= order[right] else letter.lower()
                parts.append((min(order[left], order[right]), sign))
            words.append(''.join(ch for _, ch in sorted(parts)))
        if sorted(''.join(words).upper()) != sorted(blocks):
            raise ValueError('Missing a block')
        if len(sizes) != (1 if mask in (0, 3) else 2):
            raise ValueError('Unexpected cycle count')
        result['states'].append(dict(mask=mask, open_stops=sizes[0], detached_cycles=sizes[1:],
                                     edge_sum_km=km(edges), valid=len(sizes)==1, paths=words))
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--data', type=Path, default=ROOT/'data')
    print(json.dumps(check(cli.parse_args().data), ensure_ascii=False, indent=2))
