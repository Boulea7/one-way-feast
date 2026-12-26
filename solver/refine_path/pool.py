"""Mix independent open-path searches on precisely the same revised station set."""

import argparse
from contextlib import redirect_stdout
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from solver.refine_path.run import compress
from solver.revised_path.run import BRANDS, compile_engine, initial, load_changes, read, search, verify
from solver.path.solve import distances
from solver.path.transfer import insert
from solver.path.portfolio import combine
from solver.path.edge_union import reassemble


def rebuild(order, xyz, coords, index):
    """Retain one anchor per block and vary the order of the other insertions."""
    width = (43, 159, 17, 73, 269, 11, 103, 29)[index % 8]
    rng = np.random.default_rng(4813 + index)
    sites = np.array(order[::-1] if index % 2 else order)
    anchors = [rng.choice(sites[i:i+width]) for i in range(0, len(sites), width)]
    selected = set(anchors)
    rest = [v for v in sites if v not in selected]
    if rest:
        rng.shuffle(rest)
        if index % 3:
            # Distinct perturbations of the same remoteness measure.
            gap = cKDTree(xyz[anchors]).query(xyz[rest], workers=1)[0]
            if index % 3 == 2:
                gap *= rng.uniform(.3, 1.7, len(rest))
            rest = [rest[i] for i in np.argsort(-gap, kind='stable')]
    return insert(list(map(int, anchors)), list(map(int, rest)), coords)


def crossover(xyz, current, donors, union=True):
    """Compare the grouped and individual-edge variants of a crossover."""
    def arc(i, j):
        if not i or not j:
            return 0.
        return 12742.0176 * math.asin(min(1., math.dist(xyz[i], xyz[j]) * .5))

    def length(order):
        return math.fsum(distances(xyz[order[1:]]))

    for step, other in enumerate(donors):
        if (not current or current[0] or other[0] or sorted(other) != list(range(len(xyz)))
                or sorted(current) != list(range(len(xyz)))):
            raise ValueError('Invalid parent tours')
        before = length(current)
        group, _ = combine(current, other, arc)
        choices = [current, other, group]
        if union and step == 0:
            # Reindex at the incumbent; the first row is the free depot.
            pos = {v: i for i, v in enumerate(current)}
            with redirect_stdout(sys.stderr):
                merged = reassemble(list(range(len(xyz))), [pos[v] for v in other],
                                    lambda i, j: arc(current[i], current[j]))
            mixed = [current[i] for i in merged]
            choices.extend([mixed, combine(group, mixed, arc)[0]])
        current = min(choices, key=length)
        print(f'  donor {step + 1} saved {before - length(current):.6f} km',
              file=sys.stderr, flush=True)
    return current


def refine(args, tmp, engine, edition, brand):
    points, seed = initial(args.data, brand, *edition)
    vectors, groups = compress(args.source / f'{brand}.csv', points)
    lookup = {key: i for i, group in enumerate(groups) for key in group}
    coords = {i: (float(points[g[0]]['lat']), float(points[g[0]]['lon']))
              for i, g in enumerate(groups) if i}

    def expand(path):
        return [key for i in path for key in groups[i]]

    def order(path):
        rows = read(path, ['id'])
        return [0, *dict.fromkeys(lookup[r['id']] for r in rows)]

    baseline = math.fsum(distances(vectors[1:]))
    best = list(range(len(vectors)))
    progress = []
    for index in args.trials:
        print(f'{brand} trial {index}', file=sys.stderr, flush=True)
        trial = rebuild(best[1:], vectors, coords, index)
        root = 397 + index * 3
        plan = [('resume', root, 2), ('braid', root + 1, 1), ('wide', root + 2, 2)]
        search(tmp, engine, brand, points, expand(trial), plan)
        donors = [order(tmp / f'step-{i}.csv') for i in reversed(range(len(plan)))]
        best = crossover(vectors, best, donors)
        km = math.fsum(distances(vectors[best[1:]]))
        progress.append({'trial': index, 'km': km})
        print(f'{brand} trial {index} finished {km:.6f} km, saved {baseline - km:.6f} km',
              file=sys.stderr, flush=True)
    polish = [('braid', 1129 + args.trials[-1], 1)]
    route = search(tmp, engine, brand, points, expand(best), polish)
    report = verify(route, points, seed)
    km = float(report['route_interval_km'][1])
    if km > baseline + 1e-6:
        raise ValueError('Result is longer than the starting order')
    with (args.output / f'{brand}.csv').open('xb') as dst, route.open('rb') as src:
        shutil.copyfileobj(src, dst)
    print(json.dumps({brand: {'progress': progress, 'baseline_km': baseline,
                              'saved_km': baseline - km, 'verified': report}}), flush=True)


def run(args):
    brands = (args.brand,) if args.brand else BRANDS
    args.output.mkdir(parents=True, exist_ok=True)
    if any((args.output / f'{b}.csv').exists() for b in brands):
        raise ValueError('Choose a fresh output directory')
    edition = load_changes(args.data, args.changes)
    with tempfile.TemporaryDirectory(prefix='pool-', dir=args.output) as name:
        tmp = Path(name)
        engine = args.engine or tmp / 'search'
        if not args.engine:
            compile_engine(engine)
        for brand in brands:
            refine(args, tmp, engine, edition, brand)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--data', type=Path, default=ROOT / 'data')
    cli.add_argument('--changes', required=True, type=Path)
    cli.add_argument('--source', required=True, type=Path)
    cli.add_argument('--output', required=True, type=Path)
    cli.add_argument('--brand', choices=BRANDS)
    cli.add_argument('--engine', type=Path)
    cli.add_argument('--trials', type=int, nargs='+', default=[0, 1, 2])
    args = cli.parse_args()
    if min(args.trials) < 0 or max(args.trials) > 100000:
        cli.error('Choose trial indices between 0 and 100000')
    run(args)
