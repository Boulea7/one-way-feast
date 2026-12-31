"""Replay administrative search hints using the pinned Overture slices already used by dec_city."""
import argparse
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import sys

import numpy as np
import pyarrow.parquet as pq
import shapely as sh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.dec_city.audit import CACHE, PARTS, require, rows, verified_file

LEVELS = ("region", "county", "localadmin", "locality")
TOWNS = ("街道", "镇", "乡", "办事处", "苏木")


def candidates(page):
    for r in page.to_pylist():
        level = r["subtype"]
        if r["country"] != "CN" or r["class"] != "land" or level not in LEVELS:
            continue
        names = dict(r["names"]["common"] or [])
        zh, en = names.get("zh"), names.get("en") or ""
        # "locality" also contains overlapping zones and communities.
        if not zh or (level == "locality" and not zh.endswith(TOWNS)):
            continue
        for src in r["sources"]:
            key = src["property"] or ""
            if not key.startswith("/properties/names/") or key in {
                    "/properties/names/common/zh", "/properties/names/common/en"}:
                require((src["dataset"], src["license"]) == ("OpenStreetMap", "ODbL-1.0"), src)
        origin, = [s for s in r["sources"] if not s["property"]]
        g = sh.from_wkb(r["geometry"])
        if g.is_valid and not g.is_empty and g.area > 0:
            yield g, (origin["record_id"], level, zh, en, r["id"])


def table(header, data):
    fp = io.StringIO(newline="")
    writer = csv.writer(fp, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(data)
    return fp.getvalue().encode("utf-8")


def screen(cache):
    stations = [r for r in rows(ROOT / "data/fieldcheck/stops.csv") if r["country"] == "CN"]
    pts = sh.points(np.asarray([(float(s["lon"]), float(s["lat"])) for s in stations]))
    cols = ["id", "country", "class", "subtype", "names.common", "sources", "geometry"]
    hits = defaultdict(list)
    for part in json.loads(PARTS.read_text()):
        pf = pq.ParquetFile(verified_file(cache, part, False))
        for g, *_ in part["rows"]:
            items = list(candidates(pf.read_row_group(g, columns=cols, use_threads=False)))
            if not items:
                continue
            polys = np.asarray([p for p, _ in items])
            sh.prepare(polys)
            i, j = sh.STRtree(polys).query(pts, predicate="intersects")
            inside = sh.contains(polys[j], pts[i])
            for p, a, ok in zip(i, j, inside):
                key = stations[p]["id"], items[a][1][1]
                hits[key].append(items[a][1] if ok else None)

    # Across all selected row groups. A boundary touch or overlap blocks that level only.
    areas, assignments, omitted = {}, [], Counter()
    for s in stations:
        codes = []
        for level in LEVELS:
            found = hits[s["id"], level]
            if len(found) == 1 and found[0]:
                row, = found
                code = row[0]
                require(areas.setdefault(code, row) == row, "Conflicting relation " + code)
                codes.append(code)
            else:
                codes.append("")
                if found:
                    omitted[level] += 1
        assignments.append((s["id"], *codes))
    print("Ambiguous levels skipped", dict(omitted))
    print("Unambiguous levels", {k: sum(bool(a[i+1]) for a in assignments) for i,k in enumerate(LEVELS)})
    return {
        "areas.csv": table(("osm_version", "level", "zh", "en", "division_area_id"), sorted(areas.values())),
        "membership.csv": table(("id", *LEVELS), sorted(assignments)),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    for name, data in screen(args.cache).items():
        path = HERE / name
        if args.write:
            path.write_bytes(data)
        require(path.read_bytes() == data, f"Mismatch in {name}")
