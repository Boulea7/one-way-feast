"""Rebuild or check revised orders from the v1.2.0 routes and a change directory."""

import argparse
from contextlib import redirect_stdout
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'solver/path'))
from relay import compile_engine
from solve import solve
from transfer import insert
from solver.revised_path.audit import verify

BRANDS = ('kfc', 'mcd', 'both')
FIELDS = ('id', 'brand', 'lat', 'lon')
SCHEDULE = [('resume', 113, 1), ('wide', 142, 2)]


def read(path, fields):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        if not set(fields) <= set(columns) or len(set(columns)) != len(columns):
            raise ValueError(f'Bad headers in {path}')
        for row in reader:
            if None in row or not all(row[k] and row[k].strip() == row[k] for k in fields):
                raise ValueError(f'Bad row in {path} at line {reader.line_num}')
            yield {k: row[k] for k in fields}


def load_changes(data, changes):
    remove, extra = changes / 'remove.csv', changes / 'extra.csv'
    if not (remove.is_file() or extra.is_file()):
        raise ValueError('Expected remove.csv or extra.csv in the changes directory')

    def extend(points, path):
        for row in read(path, FIELDS):
            k = row['id']
            lat, lon = float(row['lat']), float(row['lon'])
            if (k in points or row['brand'] not in BRANDS[:2] or
                    not -90 <= lat <= 90 or not -180 <= lon <= 180):
                raise ValueError(f'Invalid or duplicate record {k!r} in {path}')
            points[k] = row

    original = {}
    for path in ('stores.csv', 'updates/extra.csv', 'records/extra.csv'):
        extend(original, data / path)
    revised = original.copy()
    if remove.exists():
        for row in read(remove, ['id']):
            k = row['id']
            if revised.pop(k, None) is None:
                raise ValueError(f'Unknown or repeated removal {k!r}')
    kept = set(revised)
    if extra.exists():
        extend(revised, extra)
    return original, revised, kept


def initial(data, brand, original, revised, kept):
    def selected(points):
        return {k: r for k, r in points.items() if brand == 'both' or r['brand'] == brand}

    old = [r['id'] for r in read(data / 'records' / f'{brand}.csv', ['id'])]
    if len(old) != len(set(old)) or set(old) != selected(original).keys():
        raise ValueError(f'Invalid v1.2.0 order for {brand}')
    points = selected(revised)
    anchor = [k for k in old if k in kept]
    additions = [k for k in points if k not in kept]
    coords = {k: (float(r['lat']), float(r['lon'])) for k, r in points.items()}
    return points, insert(anchor, additions, coords)


def search(tmp, engine, brand, points, order, schedule):
    stores, route = tmp / 'stores.csv', tmp / 'seed.csv'
    with stores.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(points.values())
    with route.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['id'])
        writer.writerows([k] for k in order)
    for step, (mode, seed, rounds) in enumerate(schedule):
        target = tmp / f'step-{step}.csv'
        with redirect_stdout(sys.stderr):  # Keep one JSON object per line on stdout.
            solve(argparse.Namespace(input=stores, route=route, engine=engine, output=target,
                                     brand=brand, seed=seed, starts=1, neighbors=36, start=None,
                                     rounds=0, resume_mode=mode, refine=rounds))
        route = target
    return route


def run(args):
    original, revised, kept = load_changes(args.data, args.changes)
    brands = (args.brand,) if args.brand else BRANDS
    report = {}
    with tempfile.TemporaryDirectory(prefix='revised-') as name:
        tmp = Path(name)
        engine = args.engine or tmp / 'search'
        if not args.verify:
            args.output.mkdir(parents=True, exist_ok=True)
            if any((args.output / f'{b}.csv').exists() for b in brands):
                raise ValueError('Choose a fresh output directory or use --verify')
            if not args.engine:
                compile_engine(engine)
        for brand in brands:
            points, seed = initial(args.data, brand, original, revised, kept)
            target = args.output / f'{brand}.csv'
            path = target if args.verify else search(
                tmp, engine, brand, points, seed, SCHEDULE[:args.steps])
            report[brand] = verify(path, points, seed)
            if not args.verify:
                with target.open('xb') as f, path.open('rb') as src:
                    shutil.copyfileobj(src, f)
            print(json.dumps({brand: report[brand]}), flush=True)
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--changes', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    cli.add_argument('--data', type=Path, default=ROOT / 'data')
    cli.add_argument('--brand', choices=BRANDS)
    cli.add_argument('--steps', type=int, choices=range(1, len(SCHEDULE)+1), default=len(SCHEDULE))
    cli.add_argument('--engine', type=Path, help='search.cpp compiled with -DFEAST_RELAY')
    cli.add_argument('--verify', action='store_true', help='Check existing results only')
    run(cli.parse_args())
