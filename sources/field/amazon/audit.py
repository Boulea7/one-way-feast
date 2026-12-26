"""Check six restaurant points in northern Brazil and Venezuela, offline."""
import argparse
from itertools import combinations
from pathlib import Path
import sys

from pyproj import Transformer
from shapely import Point, from_wkt, transform

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.extra import BASE, csv_bytes, deliver
from tools.verify import distance, expect, rows

HOLD = "k-59e4dcb759da5"
HEADER = ("decision review_id brand lat lon country city address name url note source "
          "source_id basis nearest_id nearest_km reason secondary_url osm_urls "
          "boundary_m mcd_id mcd_m").split()


def source_key(row):
    return row["source"], row["source_id"]


def boundary(row, polygon):
    p = Point(float(row["lon"]), float(row["lat"]))
    expect(polygon.is_valid and polygon.contains(p), row["review_id"])
    local = f"+proj=aeqd +lat_0={p.y} +lon_0={p.x} +datum=WGS84 +units=m"
    project = Transformer.from_crs(4326, local, always_xy=True)
    shape = transform(polygon, project.transform, interleaved=False)
    return f"{shape.boundary.distance(Point(0, 0)):.2f}"


def verify_origin(row, link, raw):
    expect(link["id"] == row["review_id"] and link["disposition"] == row["reason"]
           and float(link["offset_m"]) == 0, row["review_id"])
    expect(source_key(row) == source_key(raw) == source_key(link)
           and all(row[k] == raw[k] for k in ("brand", "country", "lat", "lon")), row["review_id"])


def audit():
    facts = list(rows(HERE / "evidence.csv"))
    ids = {r["review_id"] for r in facts}
    keys = {source_key(r) for r in facts}
    expect(len(facts) == len(ids) == len(keys) == 6 and HOLD in ids, "Sample changed")
    groups = {r["id"]: r for r in rows(BASE / "review.csv.gz") if r["id"] in ids}
    links = {source_key(r): r for r in rows(BASE / "lineage.csv.gz") if source_key(r) in keys}
    raw = {source_key(r): r for r in rows(BASE / "inputs/world.csv.gz") if source_key(r) in keys}
    shapes = {r["osm_url"]: from_wkt(r["wkt"]) for r in rows(HERE / "geometry.csv")}
    expect(len(shapes) == 3 and set(shapes) == {r["osm_urls"] for r in facts if r["osm_urls"]},
           "Mall coverage")
    master = list(rows(BASE / "stores.csv")) + list(rows(BASE / "updates/extra.csv"))
    old = [r for r in master if r["brand"] == "kfc"]
    anchors = {r["id"]: r for r in master if r["brand"] == "mcd"}
    expect(not keys.intersection(map(source_key, rows(BASE / "updates/extra.csv"))), "Reused source")
    report = []
    for item in facts:
        rid = item["review_id"]
        group = groups[rid]
        r = {k: group[k] for k in ("brand", "country", "lat", "lon", "city", "reason")}
        r.update(item, name="KFC · " + item["address"], decision="hold" if rid == HOLD else "propose")
        key = source_key(r)
        verify_origin(r, links[key], raw[key])
        expect(r["brand"] == "kfc" and r["country"] in {"BR", "VE"}
               and r["url"].startswith("https://") and r["note"] and r["basis"], rid)
        nearest = min(old, key=lambda q: distance(r, q))
        anchor = anchors[r["mcd_id"]]
        expect(anchor["country"] == r["country"] and anchor["city"].casefold() == r["city"].casefold(), rid)
        r.update(nearest_id=nearest["id"], nearest_km=f"{distance(r, nearest):.6f}",
                 mcd_m=f"{1000 * distance(r, anchor):.2f}", boundary_m="")
        if r["decision"] == "propose":
            expect(distance(r, nearest) > 1, rid)
            if r["country"] == "BR":
                r["boundary_m"] = boundary(r, shapes[r["osm_urls"]])
            else:
                expect("Sambil" in group["address"] and "Sambil" in anchor["name"]
                       and distance(r, anchor) < .070, rid)
        report.append(r)
    new = [r for r in report if r["decision"] == "propose"]
    expect(sum(r["country"] == "BR" for r in new) == 3, "Country mix")
    expect(all(distance(a, b) > 1 for a, b in combinations(new, 2)), "Recheck close pairs")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate only this directory's review.csv")
    args = parser.parse_args()
    deliver(HERE / "review.csv", csv_bytes(HEADER, audit()), args.write)
    print("5 proposed points, 1 held. Checked 3 mall polygons and 2 Sambil addresses.")
