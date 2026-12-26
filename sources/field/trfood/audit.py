"""Read-only check of frozen Turkish KFC candidates, geometry and close pairs."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys

from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from tools.revised_points import BASE, candidates, check_sources, master, validate
from tools.verify import distance, expect, rows


def audit():
    old = master()
    tr = {key: p for key, p in old.items() if p["country"] == "TR" and p["brand"] == "kfc"}
    deferred = {p["id"]: p for p in rows(BASE / "review.csv.gz")
                if p["country"] == "TR" and p["brand"] == "kfc"}
    expect((len(tr), len(deferred)) == (11, 393), "unexpected base")
    raw = list(rows(HERE / "review.csv"))
    points = list(candidates(old, [HERE / "review.csv"], []))
    expect(len(points) == len(raw) == len({p["review_id"] for p in points}) == 42, "row count")
    expect(Counter(p["source"] for p in points) == {"osm": 4, "fsq": 17, "overture": 21}, "sources")
    check_sources(old, points)
    shapes = {p["source_id"]: from_wkt(p["wkt"]) for p in rows(HERE / "geometry.csv")}
    expect(len(shapes) == 11 and shapes.keys() == {r["polygon"] for r in raw if r["polygon"]},
           "unpaired geometry")
    for r, p in zip(raw, points, strict=True):
        validate(p)
        key = p["review_id"]
        expect(p["country"] == "TR" and p["brand"] == "kfc" and p["id"] not in old
               and p["url"] == "https://www.kfcturkiye.com/restoranlar", key)
        if p["source"] != "osm":
            expect(deferred[key]["reason"] == "market_restructuring", key)
        km, near = min((distance(p, q), k) for k, q in old.items() if q["brand"] == "kfc")
        expect(near == r["nearest_id"] and r["nearest_km"] == f"{km:.6f}", key)
        if r["polygon"]:
            shape = shapes[r["polygon"]]
            point = Point(float(p["lon"]), float(p["lat"]))
            expect(shape.is_valid and shape.contains(point), key)
        if p["source"] == "osm":
            expect(p["source_id"] == r["polygon"] and key == "tr-" + p["source_id"].split("/")[1]
                   and shape.centroid.distance(point) < 8e-8, key)
            radius = max(1000 * distance(p, dict(lat=y, lon=x)) for x, y in shape.exterior.coords)
            expect(p["radius_m"] == f"{radius:.1f}", key)
    close = {frozenset((a["id"], b["id"])) for a, b in combinations(points + list(tr.values()), 2)
             if distance(a, b) < 1 and (a["id"] not in tr or b["id"] not in tr)}
    expect(close == {frozenset(("add-908ac5e19300c", "add-b338a20974ef6")),
                     frozenset(("add-feaaac1731790", "k-08c9403871846"))}, "check close pairs")
    print("TR KFC: 38 deferred points + 4 OSM centroids, 11 polygons, 2 close pairs verified")


if __name__ == "__main__":
    audit()
