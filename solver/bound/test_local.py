"""Cross-check path cuts with direct boundary counts and enumeration."""

import itertools as it
import random
import tempfile
import unittest

try:
    from .local import bound, replay
    from .test_bound import arc, points
except ImportError:
    from local import bound, replay
    from test_bound import arc, points


def explicit(n, groups, edges):
    ids = sorted({u for a, b, _ in edges for u in (a, b)})
    weights = {(min(a, b), max(a, b)): z for a, b, z in edges}
    limit = {a: max(z for x, y, z in edges if a in (x, y)) for a in ids}

    def reward(a, b):
        return weights.get((min(a, b), max(a, b)), 0)

    maximum = max(sum(reward(a, b) for a, b in it.pairwise(path)) for path in it.permutations(ids))
    label = {v: a for a in ids for v in groups[a]}

    def coefficient(i, j):
        crossing = sum(limit[a] for a in ids if (i in groups[a]) != (j in groups[a]))
        return crossing - reward(label.get(i, -1), label.get(j, -1))

    co = {(i, j): coefficient(i, j) for i, j in it.combinations(range(n + 1), 2)}
    return maximum, 2 * sum(limit.values()) - maximum, co


def dense(pts, doc):
    n = len(pts)
    p = doc["prices_cm"] + [0]
    w = {
        (i, j): p[i] + p[j] + (arc(pts[i], pts[j]) if j < n else 0)
        for i, j in it.combinations(range(n + 1), 2)
    }
    constant = -2 * sum(p)
    for q, *sets in doc["combs"]:
        constant += q * (len(sets) * 3 - 2)
        for i, j in w:
            w[i, j] -= q * sum((i in s) != (j in s) for s in sets)
    for q, z, edges in doc["path_cuts"]:
        optimum, lower, coeff = explicit(n, doc["groups"], edges)
        assert optimum == z
        for edge in w:
            w[edge] -= q * coeff[edge]
        constant += q * lower
        # Check the inequality on every order, including revisits to the same group.
        for order in it.permutations(range(n)):
            v = sum(coeff[tuple(sorted(e))] for e in it.pairwise((n, *order, n)))
            assert v >= lower
    parent = list(range(n))
    tree = []
    total = constant + sum(sorted(w[i, n] for i in range(n))[:2])
    for (a, b), value in sorted(w.items(), key=lambda item: item[1]):
        if b == n or parent[a] == parent[b]:
            continue
        u, v = parent[a], parent[b]
        parent = [u if k == v else k for k in parent]
        tree.extend((a, b))
        total += value
    doc["tree_edges"] = tree
    return total


class TestLocal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.binary = bound.build(cls.folder.name, "check")

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_exhaustive(self):
        rng = random.Random(34143)
        for k in range(16):
            n = 6 + k % 2
            pts = points([(rng.randint(-90, 90), rng.randint(-180, 180)) for _ in range(n)])
            if k % 3 == 0:
                pts[0] = pts[1]
            groups = [[i] for i in range(n)] + [[0, 2], [1, 3], [2, 4, 5]]
            doc = {
                "combs": [[525123, [0, 1, 2], [0, 3], [1, 4], [2, 5]]],
                "groups": groups,
                "prices_cm": [rng.randrange(-20000000, 20000000) for _ in range(n)],
                "path_cuts": [],
            }
            for sub in [[n, n + 1, 4, 5], [0, 1, 3, n + 2], list(range(n))]:
                es = [[a, b, rng.randint(1, 20)] for a, b in it.combinations(sub, 2)]
                z = explicit(n, groups, es)[0]
                doc["path_cuts"].append([rng.randint(1, 2000000), z, es])
            result = dense(pts, doc)
            self.assertEqual(replay(self.binary, pts, doc), result)
            true = min(
                sum(arc(pts[i], pts[j]) for i, j in it.pairwise(order))
                for order in it.permutations(range(n))
            )
            self.assertLessEqual(result, true)
            if k == 0:
                for field, value in [
                    ("groups", [[1], *groups[1:]]),
                    ("groups", [[0, 0], *groups[1:]]),
                    ("groups", [[], *groups[1:]]),
                    ("groups", [[-1], *groups[1:]]),
                    ("tree_edges", [0, 0] * (n - 1)),
                ]:
                    with self.assertRaises(ValueError):
                        replay(self.binary, pts, {**doc, field: value})
                for q, z, es in [
                    (-1, 1, [[0, 1, 1]]),
                    (1, 0, [[0, 1, 1]]),
                    (1, 1, [[0, 1, 1], [1, 0, 1]]),
                    (1, 1, [[0, 0, 1]]),
                    (1, 1, [[0, n, 1]]),
                    (1, 1, [[0, n + 20, 1]]),
                    (1, 1, [[0, 1, -1]]),
                    (1, 0, []),
                    (1, 1001, [[0, 1, 1001]]),
                    (2 * bound.R, 2, [[0, 1, 2]]),
                ]:
                    with self.assertRaises(ValueError):
                        replay(self.binary, pts, {**doc, "path_cuts": [[q, z, es]]})


if __name__ == "__main__":
    unittest.main()
