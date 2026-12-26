"""Regression checks for wider combs. No optimization packages required."""

import tempfile
import unittest

try:
    from . import bound, local
    from .test_bound import dense_comb, points
except ImportError:
    import bound
    import local
    from test_bound import dense_comb, points


class TestRegions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.checker = bound.build(cls.folder.name, "check")

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_wide_comb(self):
        pts = points([((i * 11) % 179 - 89, i * 23 % 359 - 179) for i in range(240)])
        handle = list(range(115))
        tooth = [0, *range(115, 220)]
        comb = [4000, handle, tooth, [1, 220], [2, 221]]
        lower, proof = dense_comb(pts, [k * 10 - 150 for k in range(len(pts))], [comb])
        proof.update(groups=[], path_cuts=[])
        self.assertEqual(lower, local.replay(self.checker, pts, proof))
        # Preserve the previous disjointness and crossing checks.
        for other in ([1, 115], [1, 2], [220, 222]):
            proof["combs"] = [[4000, handle, tooth, other, [2, 221]]]
            with self.assertRaises(ValueError):
                local.replay(self.checker, pts, proof)

    def test_handle_limit(self):
        # All distances vanish. Among six vertices in teeth, the
        # cheapest edges (-3) form a six-cycle. Use five of them, then
        # attach remaining handle vertices at -2 apiece. The virtual
        # edges contribute -4 altogether and the comb constant is +10.
        for size in (2048, 2049):
            pts = points([(0, 0)]) * (size + 3)
            tooth = [[k, size + k] for k in range(3)]
            tree = [0, size + 1, size + 1, 2, 2, size, size, 1, 1, size + 2]
            tree.extend(j for i in range(3, size) for j in (i, size))
            proof = {
                "prices_cm": [0] * len(pts),
                "combs": [[1, list(range(size)), *tooth]],
                "groups": [],
                "path_cuts": [],
                "tree_edges": tree,
            }
            if size == 2048:
                self.assertEqual(-2 * size - 3, local.replay(self.checker, pts, proof))
            else:
                with self.assertRaises(ValueError):
                    local.replay(self.checker, pts, proof)


if __name__ == "__main__":
    unittest.main()
