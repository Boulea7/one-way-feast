"""Exercise the frozen public rows and the optional aggregate comparison."""
import csv
import gzip
import json
import unittest
from collections import Counter
from importlib.util import find_spec

from sources.regional import directory as d


class DirectoryTest(unittest.TestCase):
    def test_files(self):
        summary = json.loads((d.HERE / "summary.json").read_text(encoding="utf-8"))
        for brand in d.FILES:
            name = d.basename(brand)
            info = summary["files"][name]
            archive = (d.HERE / (name + ".gz")).read_bytes()
            data = gzip.decompress(archive)
            self.assertEqual(d.digest(archive), info["gzip_sha256"])
            self.assertEqual(d.digest(data), info["published_csv_sha256"])
            self.assertEqual(d.digest(data), d.KFC_REDACTED if brand == "kfc" else d.FILES[brand][3])
            self.assertEqual(archive[4:8], bytes(4))
            rebuilt = d.pack(data)
            self.assertEqual(rebuilt[3:8], bytes(5))
            self.assertEqual(gzip.decompress(rebuilt), data)
            rows = d.rows_of(data, brand)
            self.assertEqual(len(rows), info["rows"])
            for key, pattern in d.WARNINGS.items():
                matches = Counter(r["country_code"] for r in rows if pattern.search(r["name"]))
                self.assertEqual(matches, info["name_warnings"][key])
            self.assertEqual({r["id"] for r in rows if "[已遮盖]" in r["name"]}, set(info["redacted_names"]))
            if brand == "mcd":
                self.assertFalse(any(r["country_code"] == "CN" for r in rows))
                continue
            cn, totals, stats = d.cn_directory(rows)
            self.assertEqual(summary["cn_kfc"], stats)
            self.assertEqual(len(cn), 15725)
            self.assertEqual(len(totals), 31)
            self.assertEqual(set(d.REDACT), set(info["redacted_names"]))
            original = {r["id"]: r for r in rows if r["country_code"] == "CN"}
            self.assertEqual({r["id"] for r in cn}, original.keys())
            for row in cn:
                self.assertEqual(original[row["id"]]["coordinates"], f"[{row['lat']},{row['lon']}]")
                self.assertIn("coarse", row["flags"])
                self.assertEqual(row["license"], d.LICENSE)
            for row in totals:
                self.assertEqual(row["rows"], sum(row[k] for k in d.DECISIONS))
            for path, result in (("cn-kfc.csv", cn), ("cn-kfc-regions.csv", totals)):
                file = d.HERE / path
                self.assertEqual(d.digest(file.read_bytes()), summary["derived_sha256"][path])
                with file.open(encoding="utf-8", newline="") as f:
                    self.assertEqual(list(csv.DictReader(f)), [{k: str(v) for k, v in r.items()} for r in result])

    def test_decisions(self):
        with (d.HERE / "cn-kfc.csv").open(encoding="utf-8", newline="") as f:
            decisions = {r["id"]: r["decision"] for r in csv.DictReader(f)}
        for key in ["SY1102", "OBM001", "SHA361"]:
            self.assertEqual(decisions[key], "restaurant_name")
        for key in ["QG1158", "BJN310", "QG1164_T1"]:
            self.assertEqual(decisions[key], "review")
        for key in ["CHS976", "QG4843", "SZ9900", "DG3982", "GZ5970", "FZ1090",
                    "NJ1889", "WXI039_T3", "SKE001_T1", "XA9903", *d.REDACT]:
            self.assertEqual(decisions[key], "excluded")

    def test_guardrails(self):
        for value in ["=1", " \ufeff-2", " ＋3", "＠SUM", "\tname", "a\nb", "a@b.example"]:
            with self.assertRaises(ValueError):
                d.validate_cell(value)
        with self.assertRaises(ValueError):
            d.sanitize(b"", "mcd")


@unittest.skipUnless(find_spec("numpy") and find_spec("scipy"), "optional numerical dependencies")
class ComparisonTest(unittest.TestCase):
    def test_grid(self):
        from sources.regional import compare as c

        values = c.np.array([[19.995, -19.995], [-1.15, 1.15]])
        self.assertEqual(c.hypotheses(values)["rounded"].tolist(), [[2000, -2000], [-115, 115]])
        self.assertEqual(c.hypotheses(values)["truncated"].tolist(), [[1999, -1999], [-115, 115]])
        self.assertEqual(c.unique(["a1", "a1", "b2", ""], str), {"b2": 2})
        self.assertEqual(c.nearest(values, values)["median_m"], 0)

    @unittest.skipUnless(find_spec("coord_convert"), "optional coordinate hypotheses")
    def test_aggregate(self):
        from sources.regional import compare as c

        report = c.compare(c.ROOT / "data/stores.csv")
        self.assertEqual(report, json.loads((d.HERE / "comparison.json").read_text(encoding="utf-8")))
        for row in report["same_country_nearest"] + report["same_ref"]:
            self.assertTrue({"id", "ref", "name", "lat", "lon"}.isdisjoint(row))
        for market in report["same_country_nearest"]:
            if "without_name_warnings" in market:
                filtered = market["without_name_warnings"]
                self.assertLess(filtered["rows"], market["free_rows"])
                self.assertLessEqual(filtered["over_1200_m"], market["over_1200_m"])


if __name__ == "__main__":
    unittest.main()
