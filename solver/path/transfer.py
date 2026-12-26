"""Reuse route orderings across brands and independently rebuild sparse variants."""
import argparse
import csv
import math
import shutil
from pathlib import Path
import tempfile

from scipy.spatial import cKDTree
from solve import sphere
from portfolio import rows, crossover
import relay


def ids(filename):
    return [r['id'] for r in rows(filename)]


def insert(anchor, additions, coords):
    """Insert one store at a time near the original route or an earlier insertion."""
    keys = anchor + additions
    n, m = len(keys), len(anchor)
    if not m or n != len(set(keys)) or set(keys) != coords.keys():
        raise ValueError('The two lists must partition the selected store IDs')
    if not additions:
        return anchor.copy()
    values = sphere([coords[k] for k in keys]).tolist()

    def neighbors(size, count):
        # A 2-D result also for one neighbor.
        ranks = list(range(1, min(size, count) + 1))
        return cKDTree(values[:size]).query(values[m:], ranks)[1].tolist()

    prior, local = neighbors(m, 8), neighbors(n, 20)
    # Maintain a doubly linked open path. -1 represents a free endpoint.
    nxt, prev = list(range(1, n + 1)), list(range(-1, n - 1))
    nxt[m-1] = -1

    def cost(a, b):
        if a < 0 or b < 0:
            return 0.
        return 2 * math.asin(min(1, math.dist(values[a], values[b]) * .5))

    first = 0
    for i in range(m, n):
        candidates = [a for a in local[i-m] if a < i] + prior[i-m]
        links = {(x, nxt[x]) for x in candidates}
        links.update((prev[x], x) for x in candidates)
        _, a, b = min((cost(x, i) + cost(i, y) - cost(x, y), x, y) for x, y in links)
        prev[i], nxt[i] = a, b
        if a >= 0:
            nxt[a] = i
        else:
            first = i
        if b >= 0:
            prev[b] = i
    out = []
    while first >= 0:
        out.append(keys[first])
        first = nxt[first]
    if len(out) != n or len(set(out)) != n:
        raise RuntimeError('Broken insertion order')
    return out


def project(brand, folder, coords, reverse=False, backward=False):
    if brand != 'both':
        keep = set(ids(folder / f'{brand}.csv'))
        return [k for k in ids(folder / 'both.csv') if k in keep]
    left, right = ('kfc', 'mcd') if reverse else ('mcd', 'kfc')
    additions = ids(folder / f'{right}.csv')
    if backward:
        additions.reverse()
    return insert(ids(folder / f'{left}.csv'), additions, coords)


def scatter(brand, folder, coords, stride, step=1, backward=False):
    order = ids(folder / f'{brand}.csv')
    if backward:
        order.reverse()
    anchor = order[::stride]
    keep = set(anchor)
    additions = [k for j in range(step) for k in order[j::step] if k not in keep]
    return insert(anchor, additions, coords)


def remote(brand, folder, coords, stride=47, backward=False):
    order = ids(folder / f'{brand}.csv')
    if backward:
        order.reverse()
    anchor = order[::stride]
    keep = set(anchor)
    rest = [k for k in order if k not in keep]

    def points(keys):
        return sphere([coords[k] for k in keys])

    distance = cKDTree(points(anchor)).query(points(rest))[0]
    additions = [k for _, k in sorted(zip(distance, rest), reverse=True)]
    return insert(anchor, additions, coords)


def mirrors(brand, folder, coords):
    order = ids(folder / f'{brand}.csv')
    if brand == 'both':
        anchor = ids(folder / 'kfc.csv')[::2]
    else:
        other = 'mcd' if brand == 'kfc' else 'kfc'
        alternate = ids(folder / f'{other}.csv')[::7]
        points = sphere([coords[k] for k in order])
        query = sphere([coords[k] for k in alternate])
        nearest = cKDTree(points).query(query)[1]
        anchor = list(dict.fromkeys(order[i] for i in nearest))
    keep = set(anchor)
    additions = [k for j in range(13) for k in order[j::13] if k not in keep]
    return insert(anchor, additions, {k: coords[k] for k in order})


SEED = [('resume', 76, 2), ('braid', 77, 3), ('wide', 78, 4)]
PROJECT = [('resume', 87, 3), ('braid', 88, 3), ('wide', 89, 4)]
REVERSE = [('wide', 91, 4), ('resume', 92, 2), ('wide', 93, 4)]
SPARSE = [('resume', 94, 3), ('braid', 95, 2), ('wide', 96, 4)]


FAR = [('resume', 97, 4), ('braid', 98, 3), ('wide', 99, 4)]
REPEAT = [('resume', 101, 4), ('braid', 102, 3), ('wide', 103, 4)]
COARSE = [('resume', 104, 3), ('braid', 105, 3), ('wide', 106, 4)]
SHIFT = [('resume', 107, 3), ('braid', 108, 2), ('wide', 109, 4)]
REMOTE = [('resume', 110, 3), ('braid', 111, 3), ('wide', 112, 4)]
MIRROR = [('resume', 113, 3), ('braid', 114, 3), ('wide', 115, 4)]
DISTANT = [('resume', 116, 3), ('braid', 117, 3), ('wide', 118, 4)]
GAPS = [('resume', 119, 3), ('braid', 120, 3), ('wide', 121, 4)]
SWEEP = [('resume', 122, 3), ('braid', 123, 3), ('wide', 124, 4)]
FINISH = [('resume', 125, 2), ('braid', 126, 3), ('wide', 127, 4)]
STAGES = ('seed', 'project', 'reverse', 'sparse', 'far', 'repeat', 'coarse', 'shift',
          'remote', 'mirror', 'distant', 'gaps', 'sweep', 'assemble', 'final')


def run(args):
    filename = args.brand + '.csv'
    folder = args.folder
    target = folder / args.stage / filename
    if target.resolve() in {p.resolve() for p in (
            args.input, *args.extra, args.control / filename, args.baseline / filename)}:
        raise ValueError('Refusing to overwrite an input')
    target.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix='feast-transfer-') as temp:
        tmp = Path(temp)
        engine = args.engine
        if engine is None:
            engine = tmp / 'relay'
            relay.compile_engine(engine)

        def search(source, plan, final=None):
            chain = []
            for step, (mode, seed, count) in enumerate(plan):
                output = final if step + 1 == len(plan) and final else tmp / f'{seed}.csv'
                relay.run(argparse.Namespace(input=args.input, extra=args.extra, route=source,
                                             output=output, brand=args.brand, mode=mode, seed=seed,
                                             rounds=count, passes=1, start=None, engine=engine))
                chain.append(output)
                source = output
            return chain[::-1]

        if args.stage == 'seed':
            donors = search(args.control / filename, SEED)
            joined = tmp / 'crossover.csv'
            crossover(args, [args.baseline / filename, *donors], joined)
            search(joined, [('wide', 79, 4)], target)
            return

        if args.stage == 'final':
            search(folder / 'assemble' / filename, FINISH, target)
            return

        coords = {}
        for path in [args.input, *args.extra]:
            for r in rows(path):
                if args.brand == 'both' or r['brand'] == args.brand:
                    coords[r['id']] = float(r['lat']), float(r['lon'])
        if args.stage == 'assemble':
            from edge_union import optimize
            parents = [folder / 'sweep' / filename, folder / 'seed' / filename]
            parents.extend(folder / 'donors' / stage / filename for stage in STAGES[1:-2])
            # Revisit every donor with two different rules for a site at
            # which neither adjacent edge is shared. The last crossover
            # also allows material from both children to survive.
            common = tmp / 'common.csv'
            mixed = tmp / 'mixed.csv'
            crossover(args, parents, common)
            optimize(coords, parents, mixed)
            crossover(args, [mixed, common, parents[0], *parents[:0:-1]], target)
            return

        if args.stage == 'project':
            order = project(args.brand, folder / 'seed', coords)
            parent, plan = 'seed', PROJECT
        elif args.stage == 'reverse':
            order = project(args.brand, args.baseline, coords, reverse=True)
            parent, plan = 'project', REVERSE
        elif args.stage == 'sparse':
            order = scatter(args.brand, folder / 'seed', coords, 6)
            parent, plan = 'reverse', SPARSE
        elif args.stage == 'far':
            order = scatter(args.brand, folder / 'seed', coords, 31, 17)
            parent, plan = 'sparse', FAR
        elif args.stage == 'repeat':
            order = project(args.brand, folder / 'sparse', coords, backward=True)
            parent, plan = 'far', REPEAT
        elif args.stage == 'coarse':
            order = scatter(args.brand, folder / 'seed', coords, 113, 43)
            parent, plan = 'repeat', COARSE
        elif args.stage == 'shift':
            order = scatter(args.brand, folder / 'sparse', coords, 19, 11, backward=True)
            parent, plan = 'coarse', SHIFT
        elif args.stage == 'remote':
            order = remote(args.brand, folder / 'sparse', coords)
            parent, plan = 'shift', REMOTE
        elif args.stage == 'mirror':
            complete = {r['id']: (float(r['lat']), float(r['lon']))
                        for p in [args.input, *args.extra] for r in rows(p)}
            order = mirrors(args.brand, folder / 'far', complete)
            parent, plan = 'remote', MIRROR
        elif args.stage == 'distant':
            order = scatter(args.brand, folder / 'sparse', coords, 243, 71, backward=True)
            parent, plan = 'mirror', DISTANT
        elif args.stage == 'gaps':
            order = remote(args.brand, folder / 'far', coords, 157, backward=True)
            parent, plan = 'distant', GAPS
        elif args.stage == 'sweep':
            order = scatter(args.brand, folder / 'far', coords, 61, 23)
            parent, plan = 'gaps', SWEEP
        else:
            raise ValueError('Unknown stage')
        if len(order) != len(coords) or set(order) != coords.keys():
            raise ValueError('Missing or repeated store')
        source = tmp / 'order.csv'
        with source.open('w', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(['id'])
            writer.writerows([k] for k in order)
        donors = search(source, plan)
        donor_dir = folder / 'donors' / args.stage
        donor_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(donors[0], donor_dir / filename)
        if args.stage == 'project':
            donors = donors[:2]
        crossover(args, [folder / parent / filename, *donors], target)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input', type=Path, required=True)
    cli.add_argument('--extra', type=Path, action='append', default=[])
    cli.add_argument('--control', type=Path, required=True)
    cli.add_argument('--baseline', type=Path, required=True)
    cli.add_argument('--folder', type=Path, required=True)
    cli.add_argument('--engine', type=Path)
    cli.add_argument('--stage', choices=STAGES, required=True)
    cli.add_argument('--brand', choices=('kfc', 'mcd', 'both'), required=True)
    run(cli.parse_args())
