"""Try further insertion variants starting from the verified transfer routes."""
import argparse
import csv
from pathlib import Path
import tempfile

from edge_union import optimize
from portfolio import rows, crossover
from transfer import scatter, remote, project
import relay


def run(args):
    name = args.brand + '.csv'
    coords = {r['id']: (float(r['lat']), float(r['lon']))
              for p in [args.input, *args.extra] for r in rows(p)
              if args.brand == 'both' or r['brand'] == args.brand}
    inputs = [args.input, *args.extra, *(args.folder / f'{b}.csv' for b in ('kfc', 'mcd', 'both'))]
    if args.output.resolve() in {p.resolve() for p in inputs}:
        raise ValueError('Refusing to overwrite an input')
    with tempfile.TemporaryDirectory(prefix='feast-variation-') as work:
        tmp = Path(work)
        engine = args.engine
        if engine is None:
            engine = tmp / 'relay'
            relay.compile_engine(engine)

        def search(source, mode, seed, count, target=None):
            output = target or tmp / f'{seed}.csv'
            relay.run(argparse.Namespace(input=args.input, extra=args.extra, route=source,
                                         output=output, brand=args.brand, mode=mode, seed=seed,
                                         rounds=count, passes=1, start=None, engine=engine))
            return output

        incumbent = args.folder / name
        variants = [
            lambda: scatter(args.brand, args.folder, coords, 43, 29, backward=True),
            lambda: remote(args.brand, args.folder, coords, 23),
            lambda: scatter(args.brand, args.folder, coords, 83, 37),
            lambda: project(args.brand, args.folder, coords, reverse=True, backward=True),
        ]
        for j in range(args.iterations):
            order = variants[j]()
            seed = 129 + j * 3
            source = tmp / f'order-{j}.csv'
            with source.open('w', newline='') as f:
                writer = csv.writer(f, lineterminator='\n')
                writer.writerow(['id'])
                writer.writerows([k] for k in order)
            a = search(source, 'resume', seed, 3)
            b = search(a, 'braid', seed + 1, 2)
            c = search(b, 'wide', seed + 2, 4)
            common, mixed = tmp / f'common-{j}.csv', tmp / f'mixed-{j}.csv'
            crossover(args, [incumbent, c, b, a], common)
            optimize(coords, [incumbent, c, b, a], mixed)
            out = tmp / f'best-{j}.csv'
            crossover(args, [mixed, common, incumbent], out)
            incumbent = out
        search(incumbent, 'braid', 141, 2, args.output)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input', type=Path, required=True)
    cli.add_argument('--extra', type=Path, action='append', default=[])
    cli.add_argument('--engine', type=Path)
    cli.add_argument('--folder', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    cli.add_argument('--iterations', type=int, choices=range(1, 5), default=2)
    cli.add_argument('--brand', choices=('kfc', 'mcd', 'both'), required=True)
    run(cli.parse_args())
