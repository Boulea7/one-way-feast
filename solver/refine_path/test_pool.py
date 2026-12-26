"""Small independent checks for the revised-path donor search."""

from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import tempfile
import unittest

import numpy as np

from solver.refine_path.pool import compress, crossover, rebuild
from solver.path.solve import distances, sphere


class PoolTests(unittest.TestCase):
    def test_seed_validation_and_duplicate_sites(self):
        rows = {'a': {'lat': '3', 'lon': '180'}, 'b': {'lat': '3.0', 'lon': '-180'},
                'c': {'lat': '4', 'lon': '10'}}
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / 'seed.csv'
            path.write_text('id\nb\na\nc\n')
            vectors, groups = compress(path, rows)
            self.assertEqual(groups, [[], ['a', 'b'], ['c']])
            self.assertEqual(vectors.shape, (3, 3))
            path.write_text('id\nb\na\na\n')
            with self.assertRaisesRegex(ValueError, 'Seed'):
                compress(path, rows)

    def test_rebuild_is_a_permutation(self):
        rng = np.random.default_rng(88)
        coords = rng.uniform((-60., -180.), (60., 180.), size=(120, 2))
        xyz = np.vstack([np.zeros(3), sphere(coords)])
        mapping = dict(enumerate(coords, 1))
        order = list(mapping)
        samples = []
        for index in range(8):
            result = rebuild(order, xyz, mapping, index)
            self.assertCountEqual(result, order)
            self.assertEqual(result, rebuild(order, xyz, mapping, index))
            samples.append(tuple(result))
        self.assertGreater(len(set(samples)), 4)

    def test_bound_and_common_edges(self):
        rng = np.random.default_rng(309)
        for n in (6, 12, 20):
            xyz = np.vstack([np.zeros(3), sphere(rng.uniform((-50., -180.), (50., 180.), (n, 2)))])
            parents = [[0] + rng.permutation(np.arange(1, n + 1)).tolist() for _ in range(4)]

            def length(row):
                return distances(xyz[row[1:]]).sum()

            def edges(row):
                return {tuple(sorted(e)) for e in zip(row, row[1:] + [0])}

            with redirect_stderr(StringIO()):
                child = crossover(xyz, parents[0], parents[1:])
            self.assertEqual(child[0], 0)
            self.assertCountEqual(child, parents[0])
            self.assertLessEqual(length(child), min(map(length, parents)) + 1e-7)
            self.assertTrue(edges(child) <= set.union(*map(edges, parents)))
            self.assertTrue(set.intersection(*map(edges, parents)) <= edges(child))

    def test_mismatched_parent(self):
        with self.assertRaisesRegex(ValueError, 'Invalid parent'):
            crossover(np.zeros((4, 3)), [0, 1, 2, 3], [[0, 1, 2, 2]])


if __name__ == '__main__':
    unittest.main()
