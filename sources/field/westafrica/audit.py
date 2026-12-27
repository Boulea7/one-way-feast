"""Offline checks for West African branch evidence and source geometry."""
from collections import Counter
import json
from pathlib import Path
import sys

from shapely.geometry import LineString, Point, Polygon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from sources.field.peers import review_files
from tools import revised_points as rev


def audit():
    old = rev.master()
    omitted = rev.omissions(old, [HERE / "conflicts.csv"], rev.QUESTIONS)
    sites = list(rev.candidates(old, [HERE / "review.csv"], []))
    rev.reconcile(old, omitted, sites)
    rev.check_sources(old, sites)
    assert Counter(s["country"] for s in sites) == {"NG": 8, "SN": 2, "GH": 1}
    raw = {s["id"]: s for s in rev.rows(rev.BASE / "review.csv.gz")
           if s["country"] in ("GH", "NG", "SN", "CI")}
    assert len(raw) == 45
    linked = {(r["source"], r["source_id"]): r["id"]
              for r in rev.rows(rev.BASE / "lineage.csv.gz") if r["id"] in raw}
    shapes = json.loads((HERE / "osm.json").read_text())

    def xy(key):
        return shapes[key]["xy"]

    def node(key):
        return Point(xy(f"node/{key}")[0])

    checks = {"KFC Akowonjo": (134417167, 21), "KFC Ikeja Head Bridge": (540869115, 5),
              "KFC Isaac John": (4904959, 14), "KFC Patasi": (304685697, 85),
              "KFC Almadies Vibes": (361852073, 5)}
    # Check every other field review that has used the same normalized schema.
    peers = [r for r in old.values() if r["brand"] == "kfc"]
    for path in review_files():
        if path.parent == HERE:
            continue
        for t in rev.rows(path):
            if t.get("brand") == "kfc" and t.get("decision") in rev.DECISIONS:
                assert all(rev.feature(t) != rev.feature(s) for s in sites)
                peers.append(t)
    for s in sites:
        point = Point(float(s["lon"]), float(s["lat"]))
        ref, key = s["review_id"], s["source_id"]
        if s["source"] != "osm":
            assert linked[rev.feature(s)] == ref
            assert all(s[f] == raw[ref][f] for f in ("lat", "lon", "country", "brand"))
            if s["name"] in checks:
                street, meters = checks[s["name"]]
                assert LineString(xy(f"way/{street}")).distance(point) * 111500 < meters
            elif s["name"] == "KFC Asokoro":
                assert point.distance(node(4549849150)) * 111500 < 56
            else:
                assert Polygon(xy("way/671991294")).contains(point)
        elif key == "node/6579591576":
            assert point == node(6579591576) and s["precision"] == "block"
        else:
            poly = Polygon(xy(key))
            assert shapes[key]["type"] and poly.is_valid and poly.contains(point)
            assert poly.centroid.distance(point) < 8e-8
            assert max(point.distance(Point(v)) * 111500 for v in xy(key)) < float(s["radius_m"])
            if key == "way/530891138":
                assert poly.contains(node(5154214231))
                assert Polygon(xy("way/570559587")).contains(point)
        km = min(rev.distance(s, p) for p in peers)
        assert km > 1, s["name"]
        peers.append(s)
        print(s["name"], round(km, 3), "km")
    for num, key in [(6259954066, "k-1c4fbb18edac5"), (6333352087, "k-e2036921afeef")]:
        assert node(num).distance(Point(float(old[key]["lon"]), float(old[key]["lat"]))) * 111500 < .05
        assert node(num).distance(node(31066306)) * 111500 < 25
    assert omitted["k-1c4fbb18edac5"]["same_as"] == "k-e2036921afeef"
    print("OK: 11 additions and 1 duplicate")


if __name__ == "__main__":
    audit()
