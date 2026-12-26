"""Check tiny reconnections against all tours respecting every uncut edge."""

import itertools
import math
from types import SimpleNamespace
import unittest

import numpy as np

from solver.path.solve import sphere
from solver.refine_path.region import blossoms, chains, costs, optimize, ports, stitch
from solver.refine_path.run import sweep


def edges(path):
    return {tuple(sorted((u, v))) for u, v in zip(path, np.roll(path, -1))}


class RegionTests(unittest.TestCase):
    def test_full_and_partial(self):
        rng = np.random.default_rng(401)
        for n in range(4, 8):
            path = np.arange(n + 1)
            for parts in [chains(path, where) for where in (
                    path, path[1:], path[::2] if n >= 5 else [0, 1, 3], [0, 1, 2],
                    sorted(rng.choice(path, 4, replace=False)))]:
                coords = rng.uniform((-70., -180.), (70., 180.), size=(n, 2))
                vectors = np.vstack((np.zeros(3), sphere(coords)))
                d = costs(vectors, path)

                def length(order):
                    return math.fsum(d[u, v] for u, v in edges(order))

                required = {tuple(sorted((u, v))) for part in parts
                            for u, v in zip(part, part[1:])}
                best = min(length(o) for tail in itertools.permutations(path[1:])
                           if required <= edges(o := (0, *tail)))
                result, gain = optimize(parts, vectors, neighbors=0, rounds=64, nodes=1000)
                if result is None:
                    result = path
                self.assertEqual(result[0], 0)
                self.assertCountEqual(result, path)
                self.assertTrue(required <= edges(result))
                self.assertAlmostEqual(best, length(result))
                self.assertAlmostEqual(best, length(path) - gain)

    def test_disjoint_cycles(self):
        parts = chains(np.arange(6), np.arange(6))
        _, owner, _, first, last = ports(parts)
        with self.assertRaisesRegex(ValueError, 'Disconnected'):
            stitch(parts, owner, first, last, [(0, 1), (1, 2), (2, 0),
                                               (3, 4), (4, 5), (5, 3)])
        with self.assertRaises(ValueError):
            chains(np.arange(6), [0, 0, 1])

    def test_depot_and_dateline(self):
        coords = [(0., -178.), (0., 178.), (0., -179.), (0., 179.), (0., 180.)]
        vectors = np.vstack((np.zeros(3), sphere(coords)))
        path = np.arange(6)
        result, gain = optimize(chains(path, path), vectors, neighbors=2)
        self.assertGreater(gain, 0)
        self.assertIn(result.tolist(), ([0, 1, 3, 5, 4, 2], [0, 2, 4, 5, 3, 1]))

    def test_two_fractional_triangles(self):
        # Every vertex has degree two but the three mandatory links between
        # the triangles force a fourth crossing in any integral completion.
        u, v = np.triu_indices(6, 1)
        x = np.where(u // 3 == v // 3, .5, (v - u == 3).astype(float))
        cuts = list(blossoms(6, u, v, x))
        self.assertTrue(cuts)
        for columns, bound in cuts:
            self.assertGreater(x[columns].sum(), bound)
            for tail in itertools.permutations(range(1, 6)):
                tour = edges((0, *tail))
                self.assertLessEqual(sum((u[k], v[k]) in tour for k in columns), bound)

    def test_overlapping_windows(self):
        rng = np.random.default_rng(29)
        xyz = sphere(rng.uniform((-50., 95.), (40., 130.), size=(32, 2)))
        vectors = np.vstack((np.zeros(3), xyz))
        path = np.arange(len(vectors))
        args = SimpleNamespace(width=8, jitter=.3, cover=.65, neighbors=6, rounds=16, nodes=36)
        result, gain, wins, attempts = sweep(path, vectors, len(path) - 2, args, rng)
        self.assertCountEqual(path, result)
        self.assertGreater(gain, 0.)
        self.assertGreater(wins, 1)
        self.assertGreater(attempts, 1)


if __name__ == '__main__':
    unittest.main()
