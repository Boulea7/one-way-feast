"""Enumerate every order-preserving interleaving independently of gap pruning."""
import itertools
import json
import math
from pathlib import Path
import random
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from solver.insert import plan
from solver.insert import sparse


def xyz(pair):
    lat, lon = (math.radians(float(x)) for x in pair)
    return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)


def great_circle(a, b):
    x, y, z = a
    u, v, w = b
    return 6371.0088 * math.atan2(math.hypot(y*w-z*v, z*u-x*w, x*v-y*u), x*u+y*v+z*w)


def all_paths(n, k):
    for slots in itertools.combinations(range(n + k), k):
        for order in itertools.permutations(range(n, n + k)):
            old = iter(range(n))
            new = dict(zip(slots, order))
            yield [new[i] if i in new else next(old) for i in range(n + k)]


class TestInsert(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.binary = plan.build(cls.folder.name)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def check(self, old, new):
        n, k = len(old), len(new)
        answer = plan.run(self.binary, old, new)
        path = answer['path']
        self.assertEqual([j for j in path if j < n], list(range(n)))
        self.assertEqual(sorted(path), list(range(n + k)))
        vectors = list(map(xyz, old + new))
        d = [[great_circle(a, b) for b in vectors] for a in vectors]
        src = [plan.point(pair) for pair in old + new]
        lo = [[plan.distance(a, b, False) for b in src] for a in src]
        hi = [[plan.distance(a, b, True) for b in src] for a in src]
        for i, j in itertools.combinations(range(n + k), 2):
            self.assertLessEqual(lo[i][j], hi[i][j])
            self.assertAlmostEqual(d[i][j], lo[i][j] / plan.audit.UNIT, delta=1e-9)
            self.assertAlmostEqual(d[i][j], hi[i][j] / plan.audit.UNIT, delta=1e-9)

        def cost(route, matrix=d):
            return sum(matrix[i][j] for i, j in itertools.pairwise(route))

        original = cost(range(n))
        original_hi = cost(range(n), hi)
        bounds, lengths = [], []
        for route in all_paths(n, k):
            # Unchanged legs cancel exactly. Across the whole order, use
            # upper costs for these, lower costs for every inserted leg.
            bounds.append(sum((hi if i < n and j < n else lo)[i][j]
                              for i, j in itertools.pairwise(route)) - original_hi)
            lengths.append(cost(route) - original)
        bounds.sort()
        self.assertEqual(answer['lower_added_km'], plan.audit.km(max(0, bounds[0])))
        expected = plan.audit.km(max(0, bounds[1])) if len(bounds) > 1 else None
        self.assertEqual(answer['second_lower_added_km'], expected)
        self.assertAlmostEqual(cost(path) - original, min(lengths), delta=1e-8)
        self.assertAlmostEqual(float(answer['upper_added_km']), min(lengths), delta=1e-8)
        self.assertTrue(json.dumps(answer))
        if old:
            packed = sparse.solve_sparse(old, new)
            self.assertEqual(packed['lower_added_km'], answer['lower_added_km'])
            self.assertAlmostEqual(cost(packed['path']) - original, min(lengths), delta=1e-8)
            if packed['unique_optimum_certified']:
                self.assertEqual(packed['path'], path)
            if len(lengths) > 1:
                self.assertLessEqual(float(packed['second_lower_added_km']), sorted(lengths)[1] + 1e-8)
        return answer

    def test_cases(self):
        zero = ('0', '0')
        self.check([], [zero])
        self.check([], [zero, ('0', '90'), ('30', '-12')])
        self.check([zero], [zero, zero])
        self.check([zero, ('0', '180')], [('0', '-90'), ('90', '180'), ('-90', '15')])
        self.check([('90', '180'), ('-90', '135')], [('90', '-7'), ('0', '0')])
        answer = self.check([('0', '10'), ('0', '40')], [('0', '60'), zero, ('0', '30'), ('0', '20')])
        self.assertEqual(answer['path'], [3, 0, 5, 4, 1, 2])
        self.assertTrue(answer['unique_optimum_certified'])
        tied = self.check([zero] * 21, [zero, ('30.12345678901234', '179.99999999999999')])
        self.assertFalse(tied['unique_optimum_certified'])
        self.assertLess(tied['retained_gaps'], 22)

    def test_random(self):
        rng = random.Random(191)
        for n, k in [(1, 4), (3, 4), (7, 3), (11, 2), (35, 1)]:
            for _ in range(3):
                pts = [(str(rng.uniform(-90, 90)), str(rng.uniform(-180, 180))) for _ in range(n + k)]
                self.check(pts[:n], pts[n:])

    def test_disjoint(self):
        # 20 stops on a single arc. Each lies strictly inside its own old
        # leg, so the only zero-detour route visits them in longitude order.
        old = [('0', str(j)) for j in range(21)]
        new = [('0', str(j + 0.25)) for j in reversed(range(20))]
        result = plan.solve(old, new)
        self.assertTrue(result['unique_optimum_certified'])
        self.assertEqual(result['path'], [i for j in range(20) for i in (j, 40 - j)] + [20])
        self.assertEqual(result['lower_added_km'], plan.audit.km(0))
        self.assertLess(float(result['upper_added_km']), 1e-9)

    def test_sparse_against_full_dp(self):
        # Distinct local clusters and repeated preferred gaps. Check also
        # the exact integer optimum prior to any floating-point conversion.
        old = [('0', str(j)) for j in range(-30, 32, 2)]
        new = [(str(y), str(x)) for y, x in [(1, -25), (1.01, -24.9), (-.3, -16.1),
                                               (0, 4.7), (-1, 9), (1.7, 9.1), (1, 23), (1.1, 23.3)]]
        packed = sparse.solve_sparse(old, new)
        dense = plan.run(self.binary, old, new)
        self.assertTrue(packed['unique_optimum_certified'])
        self.assertEqual(packed['path'], dense['path'])
        self.assertEqual(packed['lower_added_km'], dense['lower_added_km'])

    def test_input(self):
        self.assertEqual(plan.solve([], [])['path'], [])
        with self.assertRaises(ValueError):
            plan.solve([], [('0', '0')] * 13)
        with self.assertRaises(ValueError):
            plan.point(('91', '0'))
        same = plan.run(self.binary, [('0', '0')] * 2, [('0', '0')] * 12)
        self.assertEqual(same['upper_added_km'], plan.audit.km(0))
        self.assertFalse(same['unique_optimum_certified'])


if __name__ == '__main__':
    unittest.main()
