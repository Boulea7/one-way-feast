"""Small instances, adversarial edits and an exhaustive check of the revised bound."""

import copy
import itertools
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from solver.bound import bound, local
from solver.revised_dual import revise, search


def record(key, y, x=0):
    return dict(id=key, brand="kfc", lat=str(y), lon=str(x))


def optimum(rows):
    # Independent reference for a tiny open path, allowing repeated coordinates.
    points = [(math.radians(float(r["lat"])), math.radians(float(r["lon"]))) for r in rows]

    def cost(a, b):
        y, x = points[a]
        v, u = points[b]
        h = math.sin((y - v) / 2) ** 2 + math.cos(y) * math.cos(v) * math.sin((x - u) / 2) ** 2
        return 2 * bound.R * math.asin(math.sqrt(h))

    g = [[cost(i, j) for i in range(len(rows))] for j in range(len(rows))]
    return min(sum(g[i][j] for i, j in itertools.pairwise(p))
               for p in itertools.permutations(range(len(rows))))


class TestRevised(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.check = bound.build(cls.tmp.name, "check")
        cls.search = staticmethod(search.build(cls.root, cls.root, 3))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.changes = self.root / "changes"
        for name in ("changes", "updates", "records", "bounds/regions"):
            (self.root / name).mkdir(parents=True, exist_ok=True)
        rows = [record(str(i), y, x) for i, (y, x) in enumerate(
            [(0, 0), (1, 0), (1, 1), (0, 1), (3, 1), (3, 3), (3, 4), (3, 6)])]
        self.blob = revise.canonical(rows)
        (self.root / "stores.csv").write_bytes(self.blob)
        for name, row in (("records", record("r", 3, 5)), ("updates", record("u", 8))):
            (self.root / name / "extra.csv").write_bytes(revise.canonical([row]))
        (self.root / "records/kfc.csv").write_text("id\n0\n1\n2\n3\n4\n5\n6\n7\nr\nu\n")
        (self.changes / "remove.csv").write_text("id,reason\n1,test\n5,test\nu,test\n")
        (self.changes / "extra.csv").write_bytes(revise.canonical([record("1", 0, 1)]))
        self.old = dict(method=local.METHOD, n=8, input_sha256=revise.digest(self.blob),
                        brand="kfc", prices_cm=[0] * 8,
                        combs=[[7, [0, 1, 2], [0, 3], [1, 4], [2, 5]]],
                        groups=[[0], [1], [2], [3, 4], [3, 4, 5]],
                        path_cuts=[[10, 6, [[0, 1, 3], [1, 2, 2], [2, 3, 1]]]],
                        tree_edges=[v for i in range(7) for v in (i, i+1)])
        (self.root / "bounds/regions/kfc.json").write_text(json.dumps(self.old))

    def test_project(self):
        d, seed = revise.project(self.old, {1, 5})
        self.assertEqual(d["combs"], [])
        self.assertEqual(d["groups"], [[0], [1], [2, 3], [2, 3]])
        self.assertEqual(d["path_cuts"], [[10, 1, [[1, 2, 1]]]])
        self.assertEqual(seed, {(1, 2), (2, 3), (4, 5)})
        self.assertEqual(revise.maximum([[0, 1, 3], [1, 2, 2], [2, 3, 1]]), 6)
        with self.assertRaises(ValueError):
            search.hierarchy(4, [[0, 1], [1, 2]])

    def test_comb_parity_and_order(self):
        self.old["n"] = 10
        self.old["prices_cm"] = [0] * 10
        self.old["combs"] = [[3, [0, 1, 2, 3, 4], *[[i, i+5] for i in range(5)]]]
        for deleted in ({8}, {4, 9}, {8, 9}):
            d, _ = revise.project(self.old, deleted)
            self.assertEqual(len(d["combs"][0]), 5)
            self.assertTrue(all(g == sorted(set(g)) for g in d["combs"][0][1:]))

    def test_replay(self):
        tables = revise.inputs(self.root, self.changes)
        args = self.root, tables, "kfc", self.check
        doc, rows = revise.certify(*args, search=self.search)
        self.assertEqual([r["id"] for r in rows], ["0", "2", "3", "4", "6", "7", "r", "1"])
        self.assertEqual(doc["n"], 8)
        self.assertTrue(0 < doc["lower_cm"] <= optimum(rows))
        self.assertEqual(revise.certify(*args, saved=doc)[0], doc)
        for field, value in (("lower_cm", doc["lower_cm"] + 1), ("regions_sha256", "old"),
                             ("add_edges", []), ("price_changes_cm", [[0, 2], [0, -2]]),
                             ("remove_edges", [[0, 0]]), ("n", 8.0), ("credits_cm", {}),
                             ("credits_cm", {"r": 0, "1": 10**12})):
            with self.subTest(field=field), self.assertRaises(ValueError):
                revise.certify(*args, saved={**doc, field: value})
        shifted = copy.deepcopy(tables)
        shifted[2][-1]["lat"] = "4"
        with self.assertRaises(ValueError):
            revise.certify(self.root, shifted, "kfc", self.check, saved=doc)

    def test_reject_invalid_changes(self):
        for payload in ("id\nx\n", "id\n1\n1\n", "id,id\n1,1\n", "id\n 1\n"):
            (self.changes / "remove.csv").write_text(payload)
            with self.assertRaises(ValueError):
                revise.inputs(self.root, self.changes)
        (self.changes / "remove.csv").write_text("id\n")
        with self.assertRaises(ValueError):
            revise.inputs(self.root, self.changes)

    def test_empty_supplement(self):
        data, lost, _ = revise.inputs(self.root, self.changes)
        doc, rows = revise.certify(self.root, (data, lost, []), "kfc", self.check, self.search)
        self.assertEqual(doc["extra_cm"], 0)
        self.assertTrue(doc["lower_cm"] <= optimum(rows))


if __name__ == "__main__":
    unittest.main()
