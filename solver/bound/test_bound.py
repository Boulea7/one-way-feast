"""Compare the production oracle to dense Kruskal and exhaustive path search."""

import itertools
import math
import random
import subprocess
import tempfile
import unittest

try:
    from . import bound
except ImportError:
    import bound


def arc(a, b):
    diameter = 2 * bound.R
    x = max(0, math.isqrt(sum((i - j) ** 2 for i, j in zip(a, b))) - 4)
    x = min(diameter, x)
    result = series(x)
    if x > bound.R:
        z = diameter**2 - x**2
        ceil = math.isqrt(z) + (math.isqrt(z) ** 2 < z)
        result = max(result, 2 * series(math.isqrt(diameter * (diameter - ceil) // 2)))
    return result


def series(x):
    diameter = 2 * bound.R
    result = term = x
    for k in range(1, 25):
        term = term * x * x * (2 * k - 1) ** 2 // (diameter**2 * 2 * k * (2 * k + 1))
        result += term
    return result


def complete_mst(n, lengths):
    components = {i: frozenset([i]) for i in range(n)}
    birth = {v: 0 for v in components.values()}
    cuts = []
    total = 0
    for (i, j), length in sorted(lengths.items(), key=lambda item: item[1]):
        a, b = components[i], components[j]
        if a == b:
            continue
        for part in (a, b):
            if len(part) > 1 and 5 * length > 6 * birth[part]:
                cuts.append(part)
        both = a | b
        birth[both] = length
        for item in both:
            components[item] = both
        total += length
    return total, sorted(cuts, key=lambda cut: (min(cut), -len(cut)))


def dense_bound(points, proof):
    n = len(points)
    lengths = {(i, j): arc(points[i], points[j]) for i, j in itertools.combinations(range(n), 2)}
    mst, cuts = complete_mst(n, lengths)
    assert len(proof) == n + len(cuts)
    pi = proof[:n]
    rewards = proof[n:]
    dummy = [p - sum(w for w, c in zip(rewards, cuts) if i in c) for i, p in enumerate(pi)]
    weights = {
        (i, j): length
        + pi[i]
        + pi[j]
        - sum(w for w, c in zip(rewards, cuts) if (i in c) != (j in c))
        for (i, j), length in lengths.items()
    }
    return mst, complete_mst(n, weights)[0] + sum(sorted(dummy)[:2]) + 2 * (sum(rewards) - sum(pi))


def great_circle(a, b):
    y, x = map(math.radians, a)
    v, u = map(math.radians, b)
    s = math.sin((y - v) / 2) ** 2 + math.cos(y) * math.cos(v) * math.sin((x - u) / 2) ** 2
    return 2 * bound.R * math.asin(math.sqrt(min(1, s)))


def points(coords):
    return [bound.project(str(y), str(x)) for y, x in coords]


class TestBound(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.binary = bound.build(cls.folder.name)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_decimal(self):
        self.assertEqual(bound.project("0", "0"), (bound.R, 0, 0))
        self.assertEqual(bound.project("-90", "180"), (0, 0, -bound.R))
        self.assertEqual(bound.project("0e+1", "-180"), (-bound.R, 0, 0))
        for lat in ["NaN", "-90.01", "inf", "1e10000"]:
            with self.assertRaises(ValueError):
                bound.project(lat, "0")

    def test_pi(self):
        from fractions import Fraction

        # Machin's formula with alternating series bounds on both arctangents.
        def partial(x, n):
            return sum(Fraction((-1) ** k, (2 * k + 1) * x ** (2 * k + 1)) for k in range(n))

        lo = 16 * partial(5, 20) - 4 * partial(239, 21)
        hi = 16 * partial(5, 21) - 4 * partial(239, 20)
        self.assertLess(bound.PI_S, lo * bound.S)
        self.assertLess(hi * bound.S, bound.PI_S + 1)

    def test_brute(self):
        rng = random.Random(2289)
        cases = [
            [(0, 0)],
            [(0, 0)] * 4,
            [(90, 0), (-90, 0)],
            [(0, 0), (0, 180), (0, -180)],
            [(23, -179.99), (22, 179.99), (30, 179.98), (30, 179.98), (85, 179)],
        ]
        cases += [
            [(rng.uniform(-90, 90), rng.uniform(-180, 180)) for _ in range(n)]
            for n in range(2, 9)
            for _ in range(2)
        ]
        for coords in cases:
            p = points(coords)
            mst, lower, witness = bound.solve(self.binary, p, 35)
            self.assertEqual(bound.solve(self.binary, p, 0, witness), (mst, lower, witness))
            d = [[great_circle(a, b) for b in coords] for a in coords]
            opt = min(
                sum(d[a][b] for a, b in itertools.pairwise(order))
                for order in itertools.permutations(range(len(coords)))
            )
            self.assertLessEqual(mst, lower)
            self.assertLessEqual(lower, opt + 0.001)

    def test_sparse_search_complete_replay(self):
        rng = random.Random(571)
        coords = [(0, 0)] * 4 + [
            (rng.uniform(-1, 1), rng.choice([-160, -50, 10, 25]) + rng.uniform(-1, 1))
            for _ in range(72)
        ]
        p = points(coords)
        for iterations in [100, 600, 1000]:
            mst, lower, witness = bound.solve(self.binary, p, iterations)
            self.assertEqual(dense_bound(p, witness), (mst, lower))
            self.assertEqual(bound.solve(self.binary, p, 0, witness), (mst, lower, witness))

    def test_dense(self):
        rng = random.Random(1203)
        for n in [2, 6, 17, 43, 89, 121, 203]:
            coords = [
                (rng.gauss(0, 0.08), rng.choice([0, 10, -40]) + rng.gauss(0, 0.08))
                for _ in range(n)
            ]
            if n > 10:
                coords[0:3] = [(5, 5)] * 3
            coords[0] = (-73, 168)
            p = points(coords)
            mst, lower, witness = bound.solve(self.binary, p, 13)
            self.assertEqual(dense_bound(p, witness), (mst, lower))
            self.assertEqual(dense_bound(p, [0] * len(witness)), (mst, mst))
            for _ in range(2):
                probe = [rng.randint(-20000, 20000) for i in range(n)]
                probe.extend(rng.randint(0, 20000) for _ in witness[n:])
                expected = dense_bound(p, probe)
                request = [f"{n} 0", *(" ".join(map(str, row)) for row in p), *map(str, probe)]

                raw = subprocess.check_output([self.binary], text=True, input="\n".join(request))
                self.assertEqual(tuple(map(int, raw.split()[:2])), expected)



def dense_comb(points, prices, combs):
    """Dense Kruskal charged by literal crossings, including the dummy edges."""
    n = len(points)
    cuts = [(q, set(s)) for q, *sets in combs for s in sets]
    total = sum(q * (3 * len(teeth) + 1) for q, _, *teeth in combs) - 2 * sum(prices)

    def penalty(a, b):
        return sum(q for q, s in cuts if (a in s) != (b in s))

    total += sum(sorted(prices[i] - penalty(i, n) for i in range(n))[:2])
    edges = [
        (arc(points[i], points[j]) + prices[i] + prices[j] - penalty(i, j), i, j)
        for i, j in itertools.combinations(range(n), 2)
    ]
    component = list(range(n))
    tree = []
    for w, i, j in sorted(edges):
        a, b = component[i], component[j]
        if a == b:
            continue
        component = [a if x == b else x for x in component]
        total += w
        tree.extend((i, j))
    return total, {"tree_edges": tree, "prices_cm": prices, "combs": combs}


class TestComb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.base = bound.build(cls.folder.name)
        cls.optimizer = bound.build(cls.folder.name, "comb")
        cls.checker = bound.build(cls.folder.name, "check")

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_all_paths_comb(self):
        # Handle, three disjoint teeth, and the dummy outside every set.
        coords = [(0, 0), (0, 0), (90, 0), (-90, 0), (0, 180), (20, -179.9), (4, 55), (8, 32)]
        p = points(coords)
        comb = [4711, [0, 1, 2, 6], [0, 3, 7], [1, 4], [2, 5, 6]]
        expected, proof = dense_comb(p, [0] * len(p), [comb])
        self.assertEqual(bound.replay_combs(self.checker, p, proof), expected)
        d = [[great_circle(a, b) for b in coords] for a in coords]
        cuts = [[sum((i in s) != (j in s) for s in comb[1:]) for j in range(9)] for i in range(9)]
        minimum = math.inf
        for order in itertools.permutations(range(8)):
            pairs = itertools.pairwise((8, *order, 8))
            self.assertGreaterEqual(sum(cuts[i][j] for i, j in pairs), 10)
            minimum = min(minimum, sum(d[i][j] for i, j in itertools.pairwise(order)))
        self.assertLessEqual(expected, minimum + 0.001)

    def test_random_prices_and_overlapping_combs(self):
        rng = random.Random(5567)
        for n in (6, 9, 17, 28, 51):
            p = points([(rng.uniform(-90, 90), rng.uniform(-180, 180)) for _ in range(n)])
            for _ in range(6):
                prices = [rng.randint(-10**8, 10**8) for _ in range(n)]
                combs = []
                for k in (3, 3, 5, 7, 9):
                    if 2 * k > n:
                        continue
                    ids = rng.sample(range(n), n)
                    h = ids[:k]
                    teeth = [[ids[i], ids[i + k]] for i in range(k)]
                    for v in ids[2 * k:]:
                        if rng.choice((False, True)):
                            h.append(v)
                        if rng.choice((False, True)):
                            rng.choice(teeth).append(v)
                    combs.append([rng.randint(1, 10**8), h, *teeth])
                expected, proof = dense_comb(p, prices, combs)
                self.assertEqual(bound.replay_combs(self.checker, p, proof), expected)

    def test_batch_restart_matches_one_command(self):
        rng = random.Random(923)
        p = points([(rng.uniform(-5, 5), rng.uniform(-6, 6)) for _ in range(55)])
        _, lower, prices = bound.solve(self.base, p, 200)
        midway, proof = bound.optimize_combs(self.optimizer, p, prices, lower, 32)
        resumed = bound.comb_batch(self.optimizer, p, midway, proof, 32, 1)
        fresh = bound.optimize_combs(self.optimizer, p, prices, lower, 33)
        self.assertEqual(resumed, fresh)
        self.assertGreaterEqual(resumed[0], midway)
        self.assertEqual(bound.replay_combs(self.checker, p, resumed[1]), resumed[0])

    def test_reject_invalid_shapes_and_prices(self):
        p = points([(i, i * 2) for i in range(8)])
        valid = [42, [0, 1, 2], [0, 3], [1, 4], [2, 5]]
        expected, proof = dense_comb(p, [0] * 8, [valid])
        self.assertEqual(bound.replay_combs(self.checker, p, proof), expected)
        invalid = [
            valid[:-1], [0, *valid[1:]], [-1, *valid[1:]], [2 * bound.R + 1, *valid[1:]],
            [True, *valid[1:]], [0.5, *valid[1:]], [1, [0, 0, 1, 2], *valid[2:]],
            [*valid[:-1], [2, 4]], [*valid[:-1], [2, 3, 5]], [*valid[:-1], [2, 5, 5]],
            [*valid[:-1], [5, 6]], [*valid[:-1], [2, 8]], [*valid[:-1], [2, -1]],
            [*valid[:-1], [2, True]], [*valid[:-1], [2, 5.0]], [*valid[:-1], [2, 5, "7"]],
        ]
        for item in invalid:
            with self.subTest(item=item), self.assertRaises(ValueError):
                bound.replay_combs(self.checker, p, dict(proof, combs=[item]))
        for x in (2 * bound.R + 1, -2 * bound.R - 1, 0.0, True):
            with self.assertRaises(ValueError):
                bound.replay_combs(self.checker, p, dict(proof, prices_cm=[x, *([0] * 7)]))

    def test_reject_invalid_and_nonminimum_trees(self):
        p = points([(0, i) for i in range(4)])
        expected, proof = dense_comb(p, [0] * 4, [])
        self.assertEqual(bound.replay_combs(self.checker, p, proof), expected)
        for bad in (
            [0, 1, 1, 2], [0, 1, 1, 2, 3, 4], [0, 1, 0, 1, 2, 3],
            [0, 1, 1, 2, 2, 0], [0, 1, 1, 2, 3, 3], [0, 2, 1, 2, 2, 3],
        ):
            with self.subTest(tree=bad), self.assertRaises(ValueError):
                bound.replay_combs(self.checker, p, dict(proof, tree_edges=bad))

    def test_search_replay_and_enumeration(self):
        rng = random.Random(6621)
        for n in (2, 6, 7, 8, 71, 151):
            coords = [(rng.uniform(-30, 30), rng.uniform(-80, 80)) for _ in range(n)]
            p = points(coords)
            _, lower, pi = bound.solve(self.base, p, 150)
            result, proof = bound.optimize_combs(self.optimizer, p, pi, lower, 3)
            self.assertGreaterEqual(result, lower)
            self.assertEqual(bound.replay_combs(self.checker, p, proof), result)
            dense, _ = dense_comb(p, proof["prices_cm"], proof["combs"])
            self.assertEqual(result, dense)
            if n <= 8:
                d = [[great_circle(a, b) for b in coords] for a in coords]
                optimum = min(
                    sum(d[i][j] for i, j in itertools.pairwise(order))
                    for order in itertools.permutations(range(n))
                )
                self.assertLessEqual(result, optimum + 0.001)


if __name__ == "__main__":
    unittest.main()
