"""Small exhaustive cross-checks and proof tampering tests."""
import itertools
import random
import unittest
from decimal import Decimal

from solver.insert.plan import audit, distance, point
if __package__:
    from .scalable import solve
    from .verify_scaled import verify
else:
    from scalable import solve
    from verify_scaled import verify


def enumerate_orders(n, k):
    for positions in itertools.combinations(range(n + k), k):
        for order in itertools.permutations(range(n, n + k)):
            slots = dict(zip(positions, order))
            old = iter(range(n))
            yield [slots[j] if j in slots else next(old) for j in range(n + k)]


class TestScaled(unittest.TestCase):
    def cross_check(self, old, new, *, unique=None):
        cert = {}
        answer = solve(old, new, certificate=cert)
        self.assertEqual(answer, verify(old, new, cert))
        n = len(old)
        pts = list(map(point, old + new))
        # For a complete interleaving the old-edge upper bounds on the
        # unchanged legs cancel the same terms in the original path sum.
        weight = [[distance(u, v, i < n and j < n) for j, v in enumerate(pts)]
                  for i, u in enumerate(pts)]
        base = sum(weight[i][i + 1] for i in range(n - 1))

        def lower(route):
            return sum(weight[i][j] for i, j in itertools.pairwise(route)) - base

        values = sorted(lower(path) for path in enumerate_orders(n, len(new)))
        self.assertEqual(lower(answer['path']), values[0])
        self.assertEqual(answer['lower_added_km'], audit.km(max(0, values[0])))
        # Reverse the rounding directions for the chosen path's upper bound.
        upper = sum(distance(pts[i], pts[j], i >= n or j >= n)
                    for i, j in itertools.pairwise(answer['path']))
        upper -= sum(distance(pts[i], pts[i + 1], False) for i in range(n - 1))
        self.assertEqual(answer['upper_added_km'], audit.km(upper))
        # The certificate may give a conservative bound on all alternatives.
        second = Decimal(answer['second_lower_added_km']) * audit.UNIT
        self.assertLessEqual(second, max(0, values[1]))
        self.assertEqual(answer['unique_optimum_certified'], second > upper)
        if unique is not None:
            self.assertIs(answer['unique_optimum_certified'], unique)
        return cert

    def test_both_ends(self):
        old = [('0', '0'), ('0', '20')]
        new = [('0', '22'), ('0', '-1')]
        cert = self.cross_check(old, new, unique=True)
        self.assertEqual(cert['moves'], [[0, 1], [2, 0]])
        with self.assertRaisesRegex(ValueError, 'incomplete proof'):
            verify(old, new, dict(cert, prices=[0, 0]))

    def test_random(self):
        rng = random.Random(9128)
        for n, k in [(1, 3), (3, 5), (5, 3), (12, 2)]:
            for _ in range(3):
                points = [(str(rng.randrange(-80, 80)), str(rng.randrange(-180, 180))) for i in range(n+k)]
                self.cross_check(points[:n], points[n:])

    def test_ties(self):
        zero = ('0', '0')
        self.cross_check([zero] * 5, [zero] * 5, unique=False)
        self.cross_check([zero, ('0', '180'), ('90', '0')],
                         [('0', '-180'), ('-90', '30'), ('0', '80')])

    def test_tamper(self):
        old = [('0','20'), ('0','50')]
        new = [('0','25'), ('0','30'), ('0','45')]
        cert = self.cross_check(old, new)
        for change, error in [
            (dict(moves=[[1, 2, 1, 0]]), 'absent block|wrong primal order'),
            (dict(moves=[[1, 0], [1, 1, 2]]), 'gap index'),
            (dict(moves=[[3, 0, 1, 2]]), 'gap index'),
            (dict(moves=[[1, 0, 0, 2]]), 'new indices'),
            (dict(moves=[[1, 0, 1, 3]]), 'new indices'),
            (dict(prices=[-1, 0, 0]), 'price'),
            (dict(prices=[True, 0, 0]), 'price'),
            (dict(pad=0), 'dimensions'),
        ]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, error):
                verify(old, new, {**cert, **change})


if __name__ == '__main__':
    unittest.main()
