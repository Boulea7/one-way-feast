"""Local regression checks for donor construction and restricted reassembly."""
import csv
import itertools
from pathlib import Path
import random
import tempfile
import unittest

from edge_union import reassemble
from portfolio import cycles
from transfer import insert, project, scatter, mirrors, remote


class TransferTests(unittest.TestCase):
    def test_donors(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            keys = [f's{i}' for i in range(22)]
            points = {k: (i / 5., 179.9 if i % 2 else -179.9) for i, k in enumerate(keys)}
            points['s0'] = points['s1']
            orders = {'kfc': keys[::2], 'mcd': keys[1::2], 'both': keys[::-1]}
            for brand, order in orders.items():
                with (root / f'{brand}.csv').open('w') as f:
                    writer = csv.writer(f)
                    writer.writerow(['id'])
                    writer.writerows([key] for key in order)
            for brand, order in orders.items():
                coords = {k: points[k] for k in order}
                for donor in [project(brand, root, coords), project(brand, root, coords, True),
                              scatter(brand, root, coords, 20, 9), mirrors(brand, root, points),
                              remote(brand, root, coords)]:
                    self.assertCountEqual(donor, order)
            self.assertEqual(project('kfc', root, points), orders['kfc'][::-1])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            insert(['s'], ['s'], {'s': (0., 0.)})
        with self.assertRaises(ValueError):
            insert(['s'], [], {'s': (0., 0.), 't': (1., 1.)})
        with self.assertRaises(ValueError):
            reassemble([0, 1, 2], [0, 2, 2], lambda i, j: 0)

    def test_exhaustive_small_unions(self):
        rng = random.Random(52)
        for n in range(4, 9):
            for _ in range(7):
                costs = {(u, v): rng.randint(1, 9999) if u else 0
                         for u, v in itertools.combinations(range(n), 2)}
                a = list(range(n))
                b = [0, *rng.sample(a[1:], n-1)]
                ea, eb = set(cycles(a)), set(cycles(b))

                def length(path):
                    return sum(costs[e] for e in cycles(path))

                def valid(path):
                    return ea & eb <= set(cycles(path)) <= ea | eb

                child = reassemble(a, b, lambda i, j: costs[i, j])
                self.assertCountEqual(child, a)
                self.assertTrue(valid(child))
                best = min(length(order) for rest in itertools.permutations(a[1:])
                           if valid(order := [0, *rest]))
                self.assertEqual(length(child), best)


if __name__ == '__main__':
    unittest.main()
