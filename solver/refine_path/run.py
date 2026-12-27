"""Optimize overlapping sets of spherical links in a verified revised path."""

import argparse
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
from time import monotonic

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from solver.path.solve import distances, sphere
from solver.refine_path.region import chains, optimize
from solver.revised_path.audit import normalized, verify
from solver.revised_path.run import BRANDS, compile_engine, initial, load_changes, read, search


def compress(route, points):
    ids = [r['id'] for r in read(route, ['id'])]
    if len(ids) != len(points) or set(ids) != points.keys():
        raise ValueError('Seed path must visit the selected IDs once each')
    groups = {}
    for key in ids:
        groups.setdefault(normalized(points[key]), []).append(key)
    vectors = sphere([(float(x), float(y)) for x, y in groups])
    return np.vstack((np.zeros(3), vectors)), [[], *map(sorted, groups.values())]


def windows(xyz, length, count, width, rng, jitter, cover):
    """Prefer long links and grow overlapping windows around their midpoints."""
    n = len(xyz)
    score = length * (1. + rng.uniform(-jitter, jitter, n))
    rank = np.argsort(-score, kind='stable')[:count]
    if count <= width:
        yield np.r_[0, 1, rank]
        return
    halfway = xyz[rank] + xyz[rank - 1]
    halfway /= np.maximum(np.linalg.norm(halfway, axis=1), 1e-20)[:, None]
    tree = cKDTree(halfway)
    seen = np.zeros(count, dtype=bool)
    for origin in range(count):
        if seen[origin]:
            continue
        _, idx = tree.query(halfway[origin], k=width)
        seen[idx[:max(1, int(width * cover))]] = True
        yield rank[idx]


def sweep(path, vectors, count, args, rng):
    xyz = vectors[path]
    length = np.r_[0., 0., distances(xyz[1:])]
    start = path.copy()
    inverse = np.argsort(path)
    saved, wins, attempts = 0., 0, 0
    for ids in windows(xyz, length, count, args.width, rng, args.jitter, args.cover):
        # Earlier windows can reverse or replace some of the intended edges.
        # For a replaced edge expose both of its old endpoint neighborhoods.
        x, y = inverse[start[ids - 1]], inverse[start[ids]]
        cuts = np.where((y + 1) % len(path) == x, x, y)
        changed = ((x + 1) % len(path) != y) & (cuts != x)
        cuts = np.unique(np.r_[cuts, x[changed]])
        if len(cuts) < 3:
            continue
        trial, gain = optimize(chains(path, cuts), vectors, args.neighbors, args.rounds, args.nodes)
        attempts += 1
        if trial is not None:
            path = trial
            inverse[path] = np.arange(len(path))
            saved += gain
            wins += 1
            print(f'  {attempts}  +{gain:.6f} km', file=sys.stderr, flush=True)
    if not np.array_equal(np.sort(path), np.arange(len(path))) or path[0] != 0:
        raise RuntimeError('Lost a stop')
    actual = math.fsum(length) - math.fsum(distances(vectors[path[1:]]))
    if abs(actual - saved) > 1e-5:
        raise RuntimeError(f'Inconsistent gain, expected {saved}, got {actual}')
    return path, actual, wins, attempts


def refine(args, tmp, engine, edition, brand):
    if getattr(args, "fieldcheck", False):
        from solver.followup import run as follow
        rows, old, gone = follow.edition(edition, brand)
        seed = follow.initial(args.data, brand, rows, old, gone)
        points = {p["id"]: p for p in rows}
    else:
        points, seed = initial(args.data, brand, *edition)
    source = args.source / f'{brand}.csv'
    vectors, groups = compress(source, points)
    path = np.arange(len(vectors))
    baseline = math.fsum(distances(vectors[1:]))
    rng = np.random.default_rng(args.seed)
    progress = []
    for level in args.scales:
        count = len(vectors) - 2 if level == 0 else min(len(vectors) - 2, level)
        if count < 3:
            continue
        t = monotonic()
        path, gain, wins, attempts = sweep(path, vectors, count, args, rng)
        print(f'{brand} top {count}  {wins}/{attempts}  saved {gain:.6f} km  '
              f'{monotonic() - t:.1f}s', file=sys.stderr, flush=True)
        progress.append(dict(count=count, wins=wins, attempts=attempts, gain=gain))
    ids = [k for i in path for k in groups[i]]
    route = search(tmp, engine, brand, points, ids, [('resume', args.seed, 1)])
    report = verify(route, points, seed)
    if float(report['route_interval_km'][1]) > baseline + 1e-6:
        raise ValueError('Result is longer than input')
    target = args.output / f'{brand}.csv'
    with target.open('xb') as f, route.open('rb') as src:
        shutil.copyfileobj(src, f)
    print(json.dumps({brand: {'progress': progress, 'baseline_km': baseline,
                              'saved_km': baseline - float(report['route_interval_km'][1]),
                              'verified': report}}), flush=True)


def run(args):
    brands = (args.brand,) if args.brand else BRANDS
    args.output.mkdir(parents=True, exist_ok=True)
    if any((args.output / f'{b}.csv').exists() for b in brands):
        raise ValueError('Choose a fresh output directory')
    if getattr(args, "fieldcheck", False):
        from solver.followup.run import inputs
        edition = inputs(args.data, args.changes)
    else:
        edition = load_changes(args.data, args.changes)
    with tempfile.TemporaryDirectory(prefix='region-', dir=args.output) as name:
        tmp = Path(name)
        engine = args.engine or tmp / 'search'
        if not args.engine:
            compile_engine(engine)
        for brand in brands:
            refine(args, tmp, engine, edition, brand)


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT / 'data')
    parser.add_argument('--changes', required=True, type=Path)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--brand', choices=BRANDS)
    parser.add_argument('--engine', type=Path)
    parser.add_argument('--fieldcheck', action='store_true',
                        help='Apply the changes on top of the revised edition')
    parser.add_argument('--seed', type=int, default=231)
    parser.add_argument('--width', type=int, default=92)
    parser.add_argument('--neighbors', type=int, default=9)
    parser.add_argument('--rounds', type=int, default=12)
    parser.add_argument('--nodes', type=int, default=20)
    parser.add_argument('--jitter', type=float, default=0.)
    parser.add_argument('--cover', type=float, default=.8)
    parser.add_argument('--scales', type=int, nargs='+', default=[92, 360, 1400, 5600, 0])
    args = parser.parse_args(argv)
    if (args.width < 3 or min(args.scales) < 0 or args.neighbors < 0 or args.rounds < 1
            or args.nodes < 1 or not 0 < args.cover <= 1 or not 0 <= args.jitter < 1
            or not 0 <= args.seed < 2**31):
        parser.error('Invalid search settings')
    return args


if __name__ == '__main__':
    run(parse())
