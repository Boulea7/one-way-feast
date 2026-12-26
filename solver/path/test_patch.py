"""End-to-end checks for the geographic patch search."""
import argparse
import csv
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from patch import PASSES, run
from test_path import haversine, length


class TestPatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.tmp.name)
        cls.engine = cls.folder / "search"
        subprocess.run([os.environ.get("CXX", "c++"), "-O3", "-std=c++17",
                        Path(__file__).with_name("search.cpp"), "-o", cls.engine], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def inputs(self, coords, start=None):
        src, route = self.folder / "points.csv", self.folder / "given.csv"
        with src.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "brand", "lat", "lon"])
            for i, point in enumerate(coords):
                writer.writerow([i, ("kfc", "mcd")[i % 2], *point])
        order = list(range(len(coords)))
        if start is not None:
            order.remove(start)
            order.insert(0, start)
        with route.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "leg_km"])
            writer.writerows((i, "ignore") for i in order)
        return argparse.Namespace(input=src, route=route, output=self.folder / "result.csv",
                                  brand="both", seed=42, engine=self.engine, first=1,
                                  last=len(PASSES), start=None if start is None else str(start))

    def check(self, args, coords):
        with args.route.open() as f:
            before = [coords[int(r["id"])] for r in csv.DictReader(f)]
        run(args)
        with args.output.open() as f:
            rows = list(csv.DictReader(f))
        ids = [int(r["id"]) for r in rows]
        self.assertEqual(sorted(ids), list(range(len(coords))))
        if args.start is not None:
            self.assertEqual(ids[0], int(args.start))
        points = [coords[i] for i in ids]
        self.assertLessEqual(length(points), length(before) + 1e-7)
        total = 0.
        prev = None
        for i, (point, row) in enumerate(zip(points, rows), 1):
            leg = haversine(prev, point)
            total += leg
            self.assertEqual(int(row["seq"]), i)
            self.assertAlmostEqual(float(row["leg_km"]), leg, delta=2e-7)
            self.assertAlmostEqual(float(row["total_km"]), total, delta=2e-7)
            prev = point
        return ids

    def test_replay(self):
        rng = random.Random(7)
        coords = [(rng.uniform(-82, 82), rng.uniform(-180, 180)) for _ in range(20)]
        coords.extend([(90, 5), (90, 75), (40, -180), (40, 180)])
        args = self.inputs(coords, 21)
        full = self.check(args, coords)
        args.last = 3
        self.check(args, coords)
        args.route = args.output
        args.output = self.folder / "resumed.csv"
        args.first, args.last = 4, len(PASSES)
        self.assertEqual(full, self.check(args, coords))

    def test_free_and_degenerate(self):
        for coords in ([(0, 0)], [(0, 0), (0, 180), (0, -180)],
                       [(j % 7, (j * 47) % 360 - 180) for j in range(18)]):
            args = self.inputs(coords)
            args.last = 1
            self.check(args, coords)

    def test_rejections(self):
        args = self.inputs([(0, 0), (1, 1)])
        args.first = 0
        with self.assertRaises(ValueError):
            run(args)
        args.first = 1
        args.output = args.route
        with self.assertRaises(ValueError):
            run(args)
        args.output = self.folder / "out.csv"
        args.route.write_text("id\n0\n0\n")
        with self.assertRaises(ValueError):
            run(args)


if __name__ == "__main__":
    unittest.main()
