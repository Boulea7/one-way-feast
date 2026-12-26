"""Compare sparse penalized trees to complete graphs and enumerate all paths."""
import itertools
import random
import tempfile
import unittest

import switches as sw
import segments
import supports
import test_bound as reference


class TestSwitches(unittest.TestCase):
    def test_repriced(self):
        rng = random.Random(382)
        with tempfile.TemporaryDirectory(dir=sw.HERE) as folder:
            binary = supports.build(folder)
            for n in [6, 12, 43, 91]:
                pts = reference.points([(0, 0), (0, 0), (0, 180)] + [
                    (rng.randrange(-90, 91), rng.randrange(-180, 181)) for _ in range(n - 3)])
                labels = [0, 1] + [rng.randrange(2) for _ in range(n - 2)]
                prices = [rng.randrange(-200000, 200000) for _ in pts]
                combs = [[271, [0, 1, 2], [0, 3], [1, 4], [2, 5]]]
                header = supports.request(pts, labels, prices, combs)
                trials = [(p, 11, [0] * n) for p in [-1000000000, -55555, 0, 40000, 800000000]]
                for p, value, delta in supports.evaluate(binary, header, trials):
                    pi = [a + b for a, b in zip(prices, delta)]
                    total = -2 * sum(pi) + 10 * 271
                    total += sum(sorted(pi[i] - 271 * sum(i in s for s in combs[0][1:])
                                        for i in range(n))[:2])
                    weights = {(i, j): reference.arc(pts[i], pts[j]) + pi[i] + pi[j]
                               + p * (labels[i] != labels[j])
                               - 271 * sum((i in s) != (j in s) for s in combs[0][1:])
                               for i, j in itertools.combinations(range(n), 2)}
                    self.assertEqual(value, total + reference.complete_mst(n, weights)[0])

    def test_segments(self):
        pts = reference.points([(0, 0), (0, 0), (0, 180), (-20, 10), (35, 12), (17, 7),
                                (80, -170), (0, -1)])
        changes = []
        start = 0
        for own, combs in [(pts[:6], [[314, [0, 1, 2], [0, 3], [1, 4], [2, 5]]]), (pts[6:], [])]:
            total, proof = reference.dense_comb(own, [4321 * (i - 2) for i in range(len(own))], combs)
            first, slopes = segments.forest_curve(own, dict(proof, lower_cm=total))
            start += first
            changes.extend(slopes)
        lines = list(segments.support_lines(start, changes))
        self.assertTrue(lines)
        d = [[reference.arc(a, b) for b in pts] for a in pts]
        for path in itertools.permutations(range(len(pts))):
            k = sum((a < 6) != (b < 6) for a, b in itertools.pairwise(path))
            length = sum(d[a][b] for a, b in itertools.pairwise(path))
            self.assertTrue(all(length + k * p >= b for _, p, b in lines))

    def test_dense(self):
        rng = random.Random(914)
        with tempfile.TemporaryDirectory(dir=sw.HERE) as folder:
            binary = sw.build(folder)
            for n in range(2, 8):
                for case in range(4):
                    coords = [(0, 0)] * n if case == 0 else [
                        (rng.randrange(-90, 91), rng.randrange(-180, 181)) for _ in range(n)]
                    if case == 1:
                        coords[:2] = [(0, 0), (0, 180)]
                    colours = [0, 1] + [rng.randrange(2) for _ in range(n - 2)]
                    prices = [rng.randrange(-100000, 100000) if case else 0 for _ in coords]
                    combs = [] if n < 6 else [
                        [111, [0, 1, 2], [0, 3], [1, 4], [2, 5]],
                        [77, [2, 3, 4], [2, 1], [3, 0], [4, 5]]]
                    points = reference.points(coords)
                    const, folded, extra = sw.fold(prices, combs)
                    edges = sw.forest(binary, points, colours, folded, extra)
                    cuts = [(q, s) for q, *groups in combs for s in groups]
                    lengths = {(i, j): reference.arc(points[i], points[j])
                               for i, j in itertools.combinations(range(n), 2)}
                    plain = {(i, j): d + prices[i] + prices[j]
                             - sum(q for q, s in cuts if (i in s) != (j in s))
                             for (i, j), d in lengths.items()}
                    base = reference.dense_comb(points, prices, combs)[0]
                    base -= reference.complete_mst(n, plain)[0]
                    cheapest = {}
                    for path in itertools.permutations(range(n)):
                        pairs = [tuple(sorted(pair)) for pair in itertools.pairwise(path)]
                        length = sum(lengths[pair] for pair in pairs)
                        k = sum(colours[i] != colours[j] for i, j in pairs)
                        cheapest[k] = min(length, cheapest.get(k, length))
                    for p in [-10**10, -33333, -1, 0, 1, 23456, 10**10]:
                        full = {(i, j): w + p * (colours[i] != colours[j]) for (i, j), w in plain.items()}
                        value, _ = sw.kruskal(edges, colours, const, p)
                        self.assertEqual(value, reference.complete_mst(n, full)[0] + base)
                        self.assertTrue(all(value <= d + p * k for k, d in cheapest.items()))
                    cap = min(cheapest.values())
                    for sign in [-1, 1]:
                        result = sw.search(edges, colours, const, cap, sign)
                        self.assertTrue(all(sign * (k - result['switches']) >= 0
                                            for k, d in cheapest.items() if d <= cap))

    def test_upper(self):
        origin = sw.fine({'lat': '0', 'lon': '0'})
        for lon in [0, 0.000001, 0.1, 5, 27, 59.9]:
            point = sw.fine({'lat': '0', 'lon': str(lon)})
            upper = sw.arc_upper(origin, point) / sw.SCALE
            exact = reference.great_circle((0, 0), (0, lon))
            self.assertGreaterEqual(upper, exact)
            self.assertLess(upper - exact, 0.0001)


if __name__ == '__main__':
    unittest.main()
