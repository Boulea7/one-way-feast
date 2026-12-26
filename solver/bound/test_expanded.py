"""Compare the cluster scan to direct enumeration of gaps and full paths."""

import itertools as it
import random
import tempfile
import unittest

try:
    from . import bound, endpoints, expanded
    from .test_bound import arc, great_circle, points
    from .test_local import dense, explicit
except ImportError:
    import bound
    import endpoints
    import expanded
    from test_bound import arc, great_circle, points
    from test_local import dense, explicit


def dense_margins(old, new, proof):
    n = len(old)
    prices = proof["prices_cm"] + [0]
    weights = {
        (i, j): prices[i] + prices[j] + (arc(old[i], old[j]) if j < n else 0)
        for i, j in it.combinations(range(n + 1), 2)
    }
    for q, *sets in proof["combs"]:
        for i, j in weights:
            weights[i, j] -= q * sum((i in s) != (j in s) for s in sets)
    for q, _, edges in proof["path_cuts"]:
        _, _, coeff = explicit(n, proof["groups"], edges)
        for key in weights:
            weights[key] -= q * coeff[key]
    # A minimax Floyd-Warshall calculation uses neither the claimed tree
    # nor any of the fast cluster scan's internal bounds.
    bottleneck = [[-(10**20)] * n for _ in old]
    for i, j in it.combinations(range(n), 2):
        bottleneck[i][j] = bottleneck[j][i] = weights[i, j]
    for k, i, j in it.product(range(n), repeat=3):
        bottleneck[i][j] = min(bottleneck[i][j], max(bottleneck[i][k], bottleneck[k][j]))
    second = sorted(weights[i, n] for i in range(n))[1]

    def find(a, b):
        ends = min(
            arc(old[i], c) + max(0, weights[i, n] - second) for i in range(n) for c in (a, b)
        )
        internal = min(
            arc(old[i], a)
            + arc(old[j], b)
            + weights[min(i, j), max(i, j)]
            - arc(old[i], old[j])
            - bottleneck[i][j]
            for i, j in it.permutations(range(n), 2)
        )
        return min(ends, internal)

    return [[find(a, b) for b in new] for a in new]


class TestExpanded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.binary = bound.build(cls.folder.name, "check")

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_all_orders(self):
        rng = random.Random(319)
        for t in range(12):
            n = 6 if t < 5 else 5
            m = 8 - n
            coords = [(rng.randint(-89, 89), rng.randint(-180, 180)) for _ in range(n + m)]
            if t == 0:
                coords[-1] = coords[-2]
            if t == 1:
                coords[-1] = coords[3]
            if t == 2:
                coords[0], coords[1] = (90, 180), (90, -180)
            if t == 3:
                coords[0], coords[-1] = (0, 0), (0, 180)
            old, new = points(coords[:n]), points(coords[n:])
            groups = [[0, 3], [1, 4], [2]]
            edges = [[0, 1, 7], [0, 2, 5], [1, 2, 4]]
            proof = {
                "prices_cm": [rng.randint(-5000000, 5000000) for _ in old],
                "combs": [[1250000, [0, 1, 2], [0, 3], [1, 4], [2, 5]]] if n == 6 else [],
                "groups": groups,
                "path_cuts": [[1000000, 12, edges]],
            }
            base = dense(old, proof)
            values = endpoints.effective_prices(proof)
            every = endpoints.increases(values)
            for i, row in enumerate(every):
                self.assertEqual(row, endpoints.increases(values, i))
                self.assertEqual(
                    row, min(endpoints.increases(values, i, j) for j in range(n) if i != j)
                )
            with self.assertRaises(ValueError):
                endpoints.increases(values, 0, 0)
            old_d = [[arc(a, b) for b in old] for a in old]
            for order in it.permutations(range(n)):
                cost = sum(old_d[i][j] for i, j in it.pairwise(order))
                penalty = endpoints.increases(values, order[0], order[-1])
                self.assertLessEqual(base + penalty, cost)
            value, gap, dist = expanded.matrices(self.binary, old, proof, new)
            self.assertEqual(base, value)
            self.assertEqual(dist, [[arc(a, b) for b in new] for a in new])
            self.assertEqual(gap, dense_margins(old, new, proof))
            credits = expanded.price(gap, dist)
            self.assertIsNone(expanded.violation(gap, dist, credits))
            self.assertGreaterEqual(min(credits), 0)
            d = [[great_circle(a, b) for b in coords] for a in coords]
            exact = min(
                sum(d[i][j] for i, j in it.pairwise(p)) for p in it.permutations(range(len(d)))
            )
            self.assertLessEqual(base + sum(credits), exact)
            # Every possible chain of active points must pass, including
            # ones with interior stops not named in the matrix entry.
            use = [a for a, x in enumerate(credits) if x]
            for k in range(1, len(use) + 1):
                for p in it.permutations(use, k):
                    cost = gap[p[0]][p[-1]] + sum(dist[i][j] for i, j in it.pairwise(p))
                    self.assertLessEqual(sum(credits[i] for i in p), cost)

    def test_cross_block(self):
        old = points([(15, -70), (-55, 76), (-70, 160), (0, 0), (45, -32)])
        proof = {
            "prices_cm": [-1100, -300, 6500, -4000, 23],
            "combs": [],
            "groups": [[0, 3], [1, 4], [2]],
            "path_cuts": [[10000, 12, [[0, 1, 7], [0, 2, 5], [1, 2, 4]]]],
        }
        dense(old, proof)
        samples = points([(0, 0), (0, 180), (-90, 180), (90, 0), (3, 8), (0, -63), (-15, -58)])
        # 513 reaches the second row cache block. Every pair has a
        # counterpart in a tiny graph with independently enumerated gaps.
        new = [samples[k % len(samples)] for k in range(513)]
        expected = dense_margins(old, samples, proof)
        _, gap, dist = expanded.matrices(self.binary, old, proof, new)
        for k, row in enumerate(gap):
            ref = expected[k % len(samples)]
            self.assertEqual(row, [ref[j % len(samples)] for j in range(len(new))])
        credits = expanded.batch_price(self.binary, gap, dist, True)
        self.assertIsNone(expanded.violation(gap, dist, credits))
        with self.assertRaises(ValueError):
            expanded.matrices(self.binary, old, proof, [samples[0]] * 2049)

    def test_closure(self):
        # Check ALL failing pairs and their deficits against independent
        # shortest paths from each active vertex (dense Dijkstra).
        rng = random.Random(413)
        for n in (1, 3, 10, 33, 79):
            cap = [rng.randrange(0, 8) for _ in range(n)]
            dist = [[0] * n for _ in range(n)]
            gap = [[-500] * n for _ in range(n)]
            for a in range(n):
                gap[a][a] = cap[a]
                for b in range(a):
                    dist[a][b] = dist[b][a] = rng.randint(7, 90)
            active = {k for k, x in enumerate(cap) if x > 0}
            expect = {}
            for a in active:
                todo = active.copy()
                costs = [10**20] * n
                costs[a] = 0
                while todo:
                    v = min(todo, key=costs.__getitem__)
                    todo.remove(v)
                    for j in todo:
                        cost = costs[v] + 2 * dist[v][j] - cap[v] - cap[j]
                        costs[j] = min(costs[j], cost)
                for b in active:
                    if b < a:
                        expect[b, a] = cap[a] + cap[b] - 2 * gap[a][b] - costs[b]
            bad = expanded.deficits(self.binary, gap, dist, cap)
            self.assertEqual(expect, {(a, b): z for z, a, b, _ in bad})

    def test_batched_csv(self):
        head = b"id,brand,lat,lon\n"
        first = b"a,mcd,12,34\n"
        second = b"b,kfc,56,78\n"
        self.assertEqual(expanded.combine(head + first, head + second), head + first + second)
        with self.assertRaises(ValueError):
            expanded.combine(head + first, b"id,lon,lat,brand\n" + second)

    def test_credit_cap(self):
        rng = random.Random(933)
        for n in (2, 3, 4, 6):
            for _ in range(8):
                gap = [[0] * n for _ in range(n)]
                dist = [[0] * n for _ in range(n)]
                for a in range(n):
                    gap[a][a] = rng.randrange(5)
                    for b in range(a):
                        gap[a][b] = gap[b][a] = rng.randrange(-3, 4)
                        dist[a][b] = dist[b][a] = rng.randrange(6)
                tightened = expanded.tightened(gap, dist)
                self.assertIsNone(expanded.violation(gap, dist, tightened))
                for flag in (False, True):
                    batch = expanded.batch_price(self.binary, gap, dist, flag)
                    self.assertIsNone(expanded.violation(gap, dist, batch))
                    self.assertGreaterEqual(min(batch), 0)
                feasible = max(
                    sum(y)
                    for y in it.product(*(range(gap[a][a] + 1) for a in range(n)))
                    if expanded.violation(gap, dist, y) is None
                )
                self.assertGreaterEqual(sum(tightened), sum(expanded.price(gap, dist)))
                self.assertLessEqual(sum(tightened), feasible)
                self.assertLessEqual(feasible, expanded.allowance_cap(gap, dist))

    def test_shortcut_needed(self):
        # Singletons and adjacent pairs pass. The chain 0,1,2 fails.
        gap = [[60, 10, -55], [10, 60, 10], [-55, 10, 60]]
        dist = [[0, 70, 140], [70, 0, 70], [140, 70, 0]]
        self.assertIsNotNone(expanded.violation(gap, dist, [40, 40, 40]))
        self.assertEqual(expanded.deficits(self.binary, gap, dist, [40, 40, 40]), [(70, 0, 2, 45)])
        batch = expanded.batch_price(self.binary, gap, dist, True)
        self.assertIsNone(expanded.violation(gap, dist, batch))
        with self.assertRaises(ValueError):
            expanded.deficits(self.binary, gap, [[0] * 3 for _ in range(3)], [40, 40, 40])
        credits = expanded.price(gap, dist)
        self.assertIsNone(expanded.violation(gap, dist, credits))


if __name__ == "__main__":
    unittest.main()
