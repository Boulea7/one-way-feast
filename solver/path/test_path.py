"""Independent brute force and permutation checks. All inputs here are synthetic."""

import argparse
import csv
from itertools import permutations
from math import asin, cos, radians, sin
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from solve import load, solve


def haversine(a, b):
    if a is None or b is None:
        return 0.
    la, lo = map(radians, a)
    lb, lp = map(radians, b)
    return 2 * 6371.0088 * asin(min(1., (sin((la-lb)/2)**2 +
                                        cos(la)*cos(lb)*sin((lo-lp)/2)**2)**.5))


def length(points):
    return sum(haversine(a, b) for a, b in zip(points, points[1:]))


class TestPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.tmp.name)
        cls.engine = cls.folder / "search"
        subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "-O2",
                        Path(__file__).with_name("search.cpp"), "-o", cls.engine], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def route(self, points, start=None, brand="both", rounds=2, starts=1,
              refine=0, resume=None):
        source, target = self.folder / "input.csv", self.folder / "out.csv"
        with source.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["id", "brand", "lat", "lon"])
            for i, (x, y) in enumerate(points):
                writer.writerow([f"ID,{i}", "mcd" if i%2 else "kfc", x, y])
        solve(argparse.Namespace(input=source, output=target, brand=brand,
                                 route=resume, refine=refine,
                                 engine=self.engine, seed=17, rounds=rounds, starts=starts, neighbors=24,
                                 start=None if start is None else f"ID,{start}"))
        with target.open() as stream:
            rows = list(csv.DictReader(stream))
        ids = [int(row["id"].split(",")[1]) for row in rows]
        expected = [i for i in range(len(points))
                    if brand == "both" or brand == ("mcd" if i%2 else "kfc")]
        self.assertEqual(sorted(ids), expected)
        if start is not None:
            self.assertEqual(ids[0], start)
        result = [points[i] for i in ids]
        total = 0.
        last = None
        for i, (point, row) in enumerate(zip(result, rows), 1):
            leg = haversine(last, point)
            total += leg
            self.assertEqual(i, int(row["seq"]))
            self.assertAlmostEqual(leg, float(row["leg_km"]), delta=2e-7)
            self.assertAlmostEqual(total, float(row["total_km"]), delta=2e-7)
            last = point
        return result

    def test_exact(self):
        points = [(35, -179), (30, 179), (-10, 158), (47, 2), (0, 0), (20, 35), (56, 119)]
        for start in (None, 2):
            route = self.route(points, start)
            optimum = min(length(p) for p in permutations(points)
                          if start is None or p[0] == points[start])
            self.assertAlmostEqual(length(route), optimum, places=7)
        self.route(points, 1, brand="mcd")
        self.route(points, 0, brand="kfc")

    def test_special_positions(self):
        self.route([(90, 10)])
        self.route([(0, 0), (0, 180), (0, -180), (0, 0)], 3)
        self.route([(90, 10), (90, 30), (-90, -80)], 1)
        self.route([(0, 0)] * 30, 17)
        self.route([(i/100, 0) for i in range(17)], 4)
        self.route([(i/100, 0) for i in range(18)], 4)

    def test_complete_two_opt(self):
        rng = random.Random(42)
        points = [(rng.uniform(-88, 88), rng.uniform(-180, 180)) for _ in range(333)]
        for start in (None, 87):
            route = self.route(points, start)
            self.assertEqual(route, self.route(points, start))
            merged = self.route(points, start, starts=3)
            self.assertLessEqual(length(merged), length(route) + 1e-7)
            p = [None] + merged + [None]
            for i in range(1 if start is None else 2, len(p)-2):
                for j in range(i+1, len(p)-1):
                    a, b, c, d = p[i-1], p[i], p[j], p[j+1]
                    saving = haversine(a, b)+haversine(c, d)-haversine(a, c)-haversine(b, d)
                    self.assertLessEqual(saving, 1.1e-8)

    def test_refine(self):
        rng = random.Random(63)
        points = [(rng.uniform(-89, 89), rng.uniform(-180, 180)) for _ in range(153)]
        points += [(90, 12), (90, 42), (-30, 180), (-30, -180)]
        saved = self.folder / "old.csv"
        for start in (None, 154):
            base = self.route(points, start, starts=2)
            saved.write_bytes((self.folder / "out.csv").read_bytes())
            refined = self.route(points, start, starts=2, refine=2)
            self.assertLessEqual(length(refined), length(base) + 1e-7)
            resumed = self.route(points, start, refine=2, resume=saved)
            self.assertLessEqual(length(resumed), length(base) + 1e-7)
            self.assertEqual(resumed, self.route(points, start, refine=2, resume=saved))
            seq = [None] + resumed + [None]
            for i in range(1 if start is None else 2, len(seq)-2):
                for j in range(i+1, len(seq)-1):
                    a, b, c, d = seq[i-1], seq[i], seq[j], seq[j+1]
                    saving = haversine(a, b)+haversine(c, d)-haversine(a, c)-haversine(b, d)
                    self.assertLessEqual(saving, 1.1e-8)
        with self.assertRaises(ValueError):
            self.route(points[:-1], refine=1, resume=saved)
        with self.assertRaises(ValueError):
            self.route(points, 3, refine=1, resume=saved)
        saved.write_text('id\n"ID,0"\n"ID,0"\n')
        with self.assertRaises(ValueError):
            self.route(points[:2], refine=1, resume=saved)
        self.route([(i, i) for i in range(18)], 4, refine=2)
        self.route([(0, 0), (0, 180), (0, -180), (0, 0)], 3, refine=1)

    def test_reject(self):
        source = self.folder / "invalid.csv"
        for body in ("", "1,mcd,nan,0", "1,kfc,0,-181", "1,kfc,5,0\n1,kfc,5,0",
                     "1,kfc,91,0", ",kfc,0,0", "1,invalid,0,0"):
            source.write_text("id,brand,lat,lon\n" + body)
            with self.assertRaises(ValueError):
                load(source, "both", None)
        with self.assertRaises(ValueError):
            self.route([(0, 0)], 0, brand="mcd")
        with self.assertRaises(ValueError):
            self.route([(0, 0)], 5)


if __name__ == "__main__":
    unittest.main()
