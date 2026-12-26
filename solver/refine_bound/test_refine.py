"""Small replay, route and optional search checks. No full data required."""

import copy
import importlib.util
import itertools
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from solver.bound import bound, local
from solver.refine_bound import refine
from solver.revised_dual import revise
from tools import audit as geo


def row(key, lon, brand="kfc"):
    return dict(id=key, lat="0", lon=str(lon), brand=brand)


class TestInputs(unittest.TestCase):
    def test_edition(self):
        old = [row("a", 0), row("b", 1), row("c", 2), row("d", 3, "mcd")]
        new = [row("u", 4), row("a", 5), row("c", 6, "mcd")]
        tables = (old, {"a", "b", "c"}, new)
        self.assertEqual(refine.edition(tables, "kfc"), ([new[1], new[0]], 3, {1, 2}))
        self.assertEqual(refine.edition(tables, "mcd"), ([old[3], new[2]], 1, set()))
        both, n, gone = refine.edition(tables, "both")
        self.assertEqual((both, n, gone), ([new[1], new[2], old[3], new[0]], 4, {1}))

    def test_long_route(self):
        rows = [row("a", 0), row("b", 90), row("c", -90), row("d", -90)]
        raw = b"seq,id,km\n1,a,0\n2,b,0\n3,c,0\n4,d,0\n"
        total = refine.route_ceiling(rows, raw)
        # One quarter circle, one half circle, one zero leg.
        target = 3 * geo.PI * geo.RADIUS // (2 * geo.SCALE)
        self.assertLessEqual(target, total)
        self.assertLess(total, target + 100)
        for bad in (raw.replace(b"2,b", b"2,a"), raw.replace(b"3,c", b"4,c"),
                    raw.replace(b",km", b",id"), raw.split(b"4,d")[0]):
            with self.assertRaises(ValueError):
                refine.route_ceiling(rows, bad)


class TestReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.root = Path(cls.scratch.name)
        cls.checker = bound.build(cls.root, "check")

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def test_replay_and_tampering(self):
        rows = [row(str(i), i) for i in range(6)]
        data = revise.canonical(rows)
        points = bound.read_points(data, "kfc")
        proof = dict(method=local.METHOD, prices_cm=[0] * 6, combs=[], groups=[], path_cuts=[],
                     tree_edges=[0, 1, 1, 2, 2, 3, 3, 4, 4, 5])
        low = local.replay(self.checker, points, proof)
        proof.update(n=6, lower_cm=low, lower_km=low / 1e5, radius_km=bound.R / 1e5,
                     brand="kfc", input_sha256=revise.digest(data), comb_count=0, path_cut_count=0)
        self.assertEqual(local.verify(self.checker, data, "kfc", proof)["lower_cm"], low)
        changed = copy.deepcopy(rows)
        changed[0]["lon"] = "0.0000000001"
        for blob, bad in [(revise.canonical(changed), proof),
                          (data, dict(proof, lower_cm=low + 1)),
                          (data, dict(proof, tree_edges=[0, 1] * 5))]:
            with self.assertRaises(ValueError):
                local.verify(self.checker, blob, "kfc", bad)

    @unittest.skipUnless(importlib.util.find_spec("highspy"), "optional search dependencies")
    def test_search(self):
        from solver.refine_bound import search

        search.compile_tools(self.root)
        data = self.root / "data"
        for folder in ("bounds/regions", "records", "updates", "changes"):
            (data / folder).mkdir(parents=True)
        old = [row(str(i), i) for i in range(7)]
        blob = revise.canonical(old)
        (data / "stores.csv").write_bytes(blob)
        (data / "records/extra.csv").write_bytes(revise.canonical([row("r", 3)]))
        (data / "updates/extra.csv").write_bytes(revise.canonical([]))
        (data / "records/kfc.csv").write_text("id\n0\n1\n2\n3\n4\n5\n6\nr\n")
        (data / "changes/remove.csv").write_text("id\n1\n6\n")
        (data / "changes/extra.csv").write_bytes(revise.canonical([row("1", 1.5), row("x", 8)]))
        old_doc = dict(method=local.METHOD, brand="kfc", input_sha256=revise.digest(blob),
                       n=7, prices_cm=[0] * 7, combs=[[7, [0, 1, 2], [0, 3], [1, 4], [2, 5]]],
                       groups=[[0], [1], [2]], path_cuts=[[5, 2, [[0, 1, 1], [1, 2, 1]]]],
                       tree_edges=[v for i in range(6) for v in (i, i + 1)])
        (data / "bounds/regions/kfc.json").write_text(json.dumps(old_doc))
        rows, n, gone = refine.edition(revise.inputs(data, data / "changes"), "kfc")
        args = SimpleNamespace(data=data, rounds=2, routes=None, seed=None)
        doc = search.solve(args, "kfc", rows, n, gone, self.root, self.checker)
        low = local.verify(self.checker, revise.canonical(rows), "kfc", doc)["lower_cm"]
        # These eight points lie on a short equatorial arc.
        lon = [float(r["lon"]) for r in rows]
        optimum = min(sum(abs(a - b) for a, b in itertools.pairwise(order))
                      for order in itertools.permutations(lon))
        self.assertTrue(0 < low <= math.radians(optimum) * bound.R)
        self.check_separation(search)

    def check_separation(self, search):
        # Six tight pairs. In the contracted graph, two half-weight
        # triangles plus their unit matching violate a path inequality.
        import numpy as np

        model = search.Search.__new__(search.Search)
        model.n, model.tmp, model.p = 12, self.root, [(0, 0, 0)] * 12
        model.h = [(2*i, 2*i+1, 0) for i in range(6)] + [
            (12, 13, 0), (14, 15, 0), (16, 17, 0), (18, 19, 0), (20, 21, 0)]
        model.groups, model.labels, model.seen = [], {}, set()
        model.i = np.array([0, 0, 2, 6, 6, 8, 0, 2, 4])
        model.j = np.array([2, 4, 4, 8, 10, 10, 6, 8, 10])
        model.m = 9
        model.x = np.array([0.5]*6 + [1.]*3 + [0.]*6 + [1.]*4)
        cuts = model.local_paths(0)
        self.assertTrue(cuts)
        for rhs, edges in cuts:
            self.assertEqual(rhs, revise.maximum(edges))
            used = {v for a, b, _ in edges for v in (a, b)}
            self.assertTrue(all(len(model.groups[v]) == 2 for v in used))


if __name__ == "__main__":
    unittest.main()
