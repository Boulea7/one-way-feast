"""Count dispersed KFC field-check areas, without publishing cross-source matches."""
import argparse
import csv
import gzip
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


R = 6371.0088


def cells(path, key, value):
    with (gzip.open if path.suffix == '.gz' else open)(path, 'rt', encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            if r[key] == value:
                yield (float(r['lat']), float(r['lon'])), r


def vectors(coords):
    a, b = np.radians(coords).T
    return R * np.column_stack([np.cos(a)*np.cos(b), np.cos(a)*np.sin(b), np.sin(a)])


def distances(cells_xyz, ref):
    chord, _ = cKDTree(vectors(ref)).query(cells_xyz)
    return 2 * R * np.arcsin(np.minimum(1, chord / (2 * R)))


def sample(xyz, distance, margin):
    # Coordinates already sorted by (latitude, longitude); stable tie-break on distance.
    tree = cKDTree(xyz)
    chord = 2 * R * math.sin((10 + 2 * margin)/(2 * R))
    unavailable = set()
    for i in np.argsort(-distance, kind='stable'):
        if distance[i] <= 10 + margin:
            break
        if i not in unavailable:
            yield i
            unavailable.update(tree.query_ball_point(xyz[i], chord))


def main(root):
    index = defaultdict(list)
    for key, row in cells(root/'sources/regional/cn-kfc.csv','decision','restaurant_name'):
        index[key].append(row['region_zh'])
    coords = sorted(index)
    regions = [labels[0] if len(set(labels)) == 1 else '多省' for labels in map(index.get, coords)]
    xyz = vectors(coords)
    route = distances(xyz, [p for p,_ in cells(root/'data/stores.csv','brand','kfc')])
    all_sources = distances(xyz, [p for p,_ in cells(root/'data/inputs/world.csv.gz','brand','kfc')])
    columns = {'grids': Counter(regions)}
    for label, distances_km in [('route', route), ('source', all_sources)]:
        columns[label + '_gt15'] = Counter(regions[i] for i in np.flatnonzero(distances_km > 15))
        for margin in (0,5,10):
            columns[f'{label}_sample_{margin}'] = Counter(regions[i] for i in sample(xyz, distances_km, margin))
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['region_zh', *columns])
    out.writerow(['合计', *(c.total() for c in columns.values())])
    for name in sorted(set(regions), key=lambda r: (-columns['source_sample_5'][r],r)):
        out.writerow([name, *(c[name] for c in columns.values())])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    main(parser.parse_args().root)
