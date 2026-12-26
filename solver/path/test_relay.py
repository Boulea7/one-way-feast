"""End-to-end tests for the opt-in matching crossover."""
import argparse
import csv
from pathlib import Path
import random
import tempfile
import unittest

from relay import compile_engine, run
from test_path import haversine, length


class TestRelay(unittest.TestCase):
    mode = 'resume'

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.tmp.name)
        cls.engine = cls.folder / 'relay'
        compile_engine(cls.engine)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def case(self, points, n=None, fixed=False):
        n = len(points) if n is None else n
        data, extra, route = (self.folder / f'{x}.csv' for x in ('stores', 'extra', 'seed'))
        for path, indices in [(data, range(n)), (extra, range(n, len(points)))]:
            with path.open('w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['id', 'brand', 'lat', 'lon'])
                writer.writerows([str(i), ('kfc', 'mcd')[i % 2], *points[i]] for i in indices)
        route.write_text('id\n' + ''.join(f'{i}\n' for i in range(n)), encoding='utf-8')
        return argparse.Namespace(input=data, extra=[extra], route=route,
                                  output=self.folder / 'answer.csv', rounds=1, passes=1,
                                  seed=11, mode=self.mode, engine=self.engine, brand='both',
                                  start='0' if fixed else None)

    def verify(self, args, points):
        run(args)
        with args.output.open(newline='') as f:
            rows = list(csv.DictReader(f))
        ids = [int(r['id']) for r in rows]
        self.assertEqual(sorted(ids), list(range(len(points))))
        if args.start is not None:
            self.assertEqual(str(ids[0]), args.start)
        tour = [points[i] for i in ids]
        before = length(points)
        self.assertLessEqual(length(tour), before + 1e-7)
        total, last = 0., None
        for i, (p, row) in enumerate(zip(tour, rows), 1):
            self.assertEqual(int(row['seq']), i)
            leg = haversine(last, p)
            total += leg
            last = p
            self.assertAlmostEqual(float(row['leg_km']), leg, delta=2e-7)
            self.assertAlmostEqual(float(row['total_km']), total, delta=2e-7)
        if len(points) > 22:
            self.assertLess(total, before)
        return args.output.read_bytes()

    def test_update_and_replay(self):
        rng = random.Random(47)
        points = [(rng.uniform(-80, 80), rng.uniform(-180, 180)) for _ in range(158)]
        points += [(90, -70), (90, 35), (22, -180), (22, 180), points[23]]
        args = self.case(points, 148)
        args.passes = 2
        full = self.verify(args, points)
        args.passes = 1
        self.verify(args, points)
        args.route = args.output
        args.output = self.folder / 'resumed.csv'
        args.seed += 1
        self.assertEqual(self.verify(args, points), full)

    def test_fixed_and_degenerate(self):
        for coords in [[(0, 0)], [(4, 9)] * 26,
                       [(j % 7, (j * 47) % 360 - 180) for j in range(18)],
                       [(j % 35, (j * 177) % 360 - 180) for j in range(257)]]:
            args = self.case(coords, fixed=True)
            if len(set(coords)) == 1 and len(coords) > 1:
                run(args)
                with args.output.open() as f:
                    out = list(csv.DictReader(f))
                self.assertEqual(out[0]['id'], '0')
                self.assertEqual(len(out), len(coords))
                self.assertEqual(float(out[-1]['total_km']), 0.)
            else:
                self.verify(args, coords)

    def test_rejections(self):
        args = self.case([(0, 0), (1, 3), (2, 3)], 2, fixed=True)
        with self.assertRaises(ValueError):
            run(args)
        args.start = None
        args.route.write_text('id\n0\n')
        with self.assertRaises(ValueError):
            run(args)
        args.output = args.input
        with self.assertRaises(ValueError):
            run(args)


class TestSchedule(unittest.TestCase):
    def test_record(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            stores = tmp/'base.csv'
            route = tmp/'order.csv'
            result = tmp/'result.csv'
            stores.write_text('id,brand,lat,lon\n' +
                              ''.join(f'{j},mcd,0,{j}\n' for j in range(32)))
            route.write_text('id\n' + ''.join(f'{j * 11 % 32}\n' for j in range(32)))
            options = argparse.Namespace(input=stores, extra=[], route=route, mode='record',
                                         output=result, rounds=5, passes=1, seed=42, engine=None,
                                         brand='mcd', start='0')
            run(options)
            with result.open() as f:
                ids = [int(r['id']) for r in csv.DictReader(f)]
            self.assertEqual(ids, list(range(32)))


class TestBraid(TestRelay):
    mode = 'braid'


class TestWide(TestRelay):
    mode = 'wide'


if __name__ == '__main__':
    unittest.main()
