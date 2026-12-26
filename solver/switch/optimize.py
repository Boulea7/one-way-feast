"""Optional price search. Writes a new candidate bundle, never the chart."""
import argparse
from pathlib import Path
import tempfile

from supports import HERE, build, encode, evaluate, graph, request

# Penalty in cm, initial price-vector key, number of subgradient steps.
PLAN = [(p, 0, 128) for p in (140000, -150000, 280000, -300000, 60000, -60000, 700000,
                              -750000, 1500000, 4000000, 15000000)]
PLAN.extend([
    (220000, 280000, 200), (-620000, -750000, 200),
    (-1300000, -750000, 160), (-3000000, -1300000, 160),
    (430000, 280000, 160), (100000, 140000, 128), (2400000, 1500000, 160),
    (8000000, 4000000, 160), (34000000, 15000000, 192),
])
SHIFTED = [
    (-1000000, -1300000, 300), (-1700000, -1300000, 320),
    (-2400000, -1700000, 320), (-4200000, -2400000, 320), (-7000000, -4200000, 400),
]


def search():
    _, points, labels, prices, combs = graph()
    witnesses = {0: [0] * len(points)}

    def trials():
        for p, old, rounds in PLAN:
            yield p, rounds, witnesses[old]
        for p, old, rounds in SHIFTED:
            # Compensate the cross-brand price change at the KFC endpoint.
            yield p, rounds, [x + (old - p) * c for x, c in zip(witnesses[old], labels)]

    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        for p, b, delta in evaluate(build(folder), request(points, labels, prices, combs), trials()):
            witnesses[p] = delta
            print(f'{p} {b}', flush=True)
    del witnesses[0]
    return encode(witnesses, len(points))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output file must not exist')
    data = search()
    with args.output.open('xb') as f:
        f.write(data)
