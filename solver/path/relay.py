"""Improve a supplied order while allowing existing stops to change order."""

import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from solve import load, solve, sphere


def compile_engine(target):
    subprocess.run([os.environ.get('CXX', 'c++'), '-O3', '-std=c++17', '-DFEAST_RELAY',
                    Path(__file__).with_name('search.cpp'), '-o', target], check=True)


def place(order, missing, points):
    """Greedy, unpinned insertion of missing supplement stops, only as a seed."""
    if not missing:
        return
    keys = list(points)
    vectors = dict(zip(keys, sphere([points[k] for k in keys]), strict=True))
    track = np.empty((len(keys), 3))
    track[:len(order)] = [vectors[k] for k in order]

    def arc(a, b):
        return np.arctan2(np.linalg.norm(np.cross(a, b), axis=-1), np.sum(a*b, axis=-1))

    for key in missing:
        current = track[:len(order)]
        d = arc(current, vectors[key])
        old = arc(current[:-1], current[1:])
        costs = np.r_[d[0], d[:-1] + d[1:] - old, d[-1]]
        i = int(np.argmin(costs))
        track[i + 1:len(order) + 1] = current[i:].copy()
        track[i] = vectors[key]
        order.insert(i, key)


def instance(args, folder):
    stores, route = folder / 'stores.csv', folder / 'initial.csv'
    known, extras = {}, []
    with stores.open('w', encoding='utf-8', newline='') as stream:
        keys = ['id', 'brand', 'lat', 'lon']
        writer = csv.DictWriter(stream, keys, extrasaction='ignore')
        writer.writeheader()
        for index, source in enumerate([args.input, *args.extra]):
            with source.open(encoding='utf-8-sig', newline='') as f:
                for row in csv.DictReader(f):
                    if args.brand != 'both' and row['brand'] != args.brand:
                        continue
                    key = row['id']
                    if key in known:
                        raise ValueError(f'Duplicate ID {key!r}')
                    writer.writerow(row)
                    known[key] = float(row['lat']), float(row['lon'])
                    if index:
                        extras.append(key)
    load(stores, args.brand, args.start)  # Validate the entire selected point set first.
    with args.route.open(encoding='utf-8-sig', newline='') as f:
        order = [r['id'] for r in csv.DictReader(f)]
    ids = set(order)
    if not order or len(order) != len(ids) or not ids <= known.keys() or known.keys() - ids - set(extras):
        raise ValueError('Need a permutation of all original IDs and optionally any new IDs')
    if args.start is not None and args.start != order[0]:
        raise ValueError('A pinned start must be first in the incoming route')
    missing = [k for k in extras if k not in ids]
    if missing and args.start is not None:
        raise ValueError('Supply a complete starting order to pin its first stop')
    place(order, missing, known)
    with route.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['id'])
        writer.writerows([key] for key in order)
    return stores, route


# mode, seed, number of rounds. Restarting from the previous CSV after
# each item makes every stage independently reproducible.
RECORD = [
    *(('resume', seed, 5) for seed in range(42, 47)),
    ('braid', 42, 6),
    ('wide', 42, 5),
    ('wide', 43, 6),
]


def run(args):
    if not (1 <= args.rounds <= 1000 and 1 <= args.passes <= 1000 and
            0 <= args.seed <= 2**31 - args.passes):
        raise ValueError('Invalid pass count, round count or seed')
    if args.output.resolve() in {f.resolve() for f in (args.input, *args.extra, args.route)}:
        raise ValueError('Refusing to overwrite an input')
    with tempfile.TemporaryDirectory(prefix='feast-relay-') as name:
        folder = Path(name)
        stores, route = instance(args, folder)
        engine = args.engine
        if engine is None:
            engine = folder / 'relay'
            compile_engine(engine)
        schedule = (RECORD if args.mode == 'record' else [
            (args.mode, args.seed + step, args.rounds) for step in range(args.passes)
        ])
        for step, (profile, seed, steps) in enumerate(schedule):
            target = args.output if step + 1 == len(schedule) else folder / f'{step}.csv'
            print(f'{profile} seed {seed} rounds {steps}', flush=True)
            solve(argparse.Namespace(input=stores, route=route, output=target, start=args.start,
                                     seed=seed, starts=1, neighbors=36, engine=engine,
                                     brand=args.brand, rounds=0, refine=steps,
                                     resume_mode=profile))
            route = target


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input', type=Path, required=True)
    cli.add_argument('--extra', type=Path, action='append', default=[])
    cli.add_argument('--route', type=Path, required=True)
    cli.add_argument('--brand', choices=('both', 'kfc', 'mcd'), required=True)
    cli.add_argument('--output', type=Path, required=True)
    cli.add_argument('--start')
    cli.add_argument('--mode', choices=['resume', 'braid', 'wide', 'record'], default='resume',
                     help='record uses the complete fixed schedule instead of seed/rounds/passes')
    cli.add_argument('--seed', type=int, default=42)
    cli.add_argument('--rounds', type=int, default=5)
    cli.add_argument('--passes', type=int, default=1)
    cli.add_argument('--engine', type=Path, help='Precompiled search.cpp with -DFEAST_RELAY')
    args = cli.parse_args()
    if args.mode == 'record' and (args.seed, args.rounds, args.passes) != (42, 5, 1):
        cli.error('The record schedule fixes its own seeds, rounds and pass count')
    run(args)


if __name__ == '__main__':
    main()
