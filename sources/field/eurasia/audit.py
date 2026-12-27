"""Offline verification of the Eurasian KFC review against the v1.2.0 inputs."""
from collections import Counter
from math import ceil
from pathlib import Path
import sys

from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from sources.field.peers import review_files
from tools import revised_points as rev


def audit():
    old = rev.master()
    path = HERE / "review.csv"
    sites = [dict(p, review_file=rev.label(path)) for p in rev.from_review(path, old)]
    rev.reconcile(old, {}, sites)
    rev.check_sources(old, sites)
    assert Counter(s["country"] for s in sites) == {"KZ": 22, "MN": 4, "AZ": 5}
    assert len({s["branch_id"] for s in sites}) == len(sites)
    assert Counter(s["precision"] for s in sites) == {"poi": 8, "building": 22, "block": 1}
    shapes = {g["source_id"]: from_wkt(g["wkt"]) for g in rev.rows(HERE / "geometry.csv")
              if int(g["version"]) > 0}
    inside = {"eurasia-kz-160": "way/497357991", "eurasia-az-elmler": "way/219973455",
              "eurasia-az-zefir-mall": "way/776043670", "eurasia-mn-kfc-bayankhoshuu": "way/1335027994"}
    assert set(shapes) == {s["source_id"] for s in sites if s["source"] == "osm"} | set(inside.values())
    assert all(g.is_valid for g in shapes.values())
    deferred = {r["id"]: r for r in rev.rows(rev.BASE / "review.csv.gz")
                if r["country"] in ("KZ", "MN", "AZ") and r["brand"] == "kfc"}
    assert len(deferred) == 25
    peers = []
    for other in review_files():
        if other != path:
            peers.extend(t for t in rev.rows(other) if t.get("brand") == "kfc"
                         and t.get("decision") in rev.DECISIONS)
    base = [p for p in old.values() if p["brand"] == "kfc"]
    for s in sites:
        key = s["branch_id"]
        assert s["brand"] == "kfc" and key.startswith("eurasia-" + s["country"].lower() + "-")
        pt = Point(float(s["lon"]), float(s["lat"]))
        if s["source"] == "fsq":
            assert all(deferred[s["review_id"]][f] == s[f] for f in ("lat", "lon", "country"))
            if key in inside:
                assert shapes[inside[key]].contains(pt)
        else:
            shape = shapes[s["source_id"]]
            if s["precision"] == "block":
                assert shape == pt and not s["radius_m"]
            else:
                center = shape.centroid if shape.contains(shape.centroid) else shape.representative_point()
                assert shape.contains(pt) and center.distance(pt) < 8e-8
                radius = max(1000 * rev.distance(s, dict(lon=x, lat=y)) for x, y in shape.exterior.coords)
                assert int(s["radius_m"]) == ceil(radius)
        km, nearest = min((rev.distance(s, p), p["id"]) for p in base)
        assert nearest == s["nearest_id"] and km > .5, key
        assert all(rev.feature(s) != rev.feature(p) and rev.distance(s, p) > .5 for p in peers), key
        peers.append(s)
        print(key, nearest, round(km, 3), "km")
    print("OK: 31 additions")


if __name__ == "__main__":
    audit()
