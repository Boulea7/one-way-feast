"""Check the Vietnam research batch offline against One Way Feast v1.9.0."""
import argparse
import csv
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = 6371008.8
SHA = {
    "review.csv": "0d9e248a94dd4f6e93ef067450267adfce68de3eff26f050a37b4d3d0e2c7635",
    "places.geojson": "a82b88d1109f6d080450d8c343872bf4b4f3cb8822611fe61cfc2fb5bafff0f0",
    "stops.csv": "7306dd37b444f27f8476c899e7f69d97ef2da1e26ee7cdf4aa304c769cdee832",
}


def check(ok, label):
    if not ok:
        raise ValueError(label)


def rows(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def xy(r):
    return float(r["lon"]), float(r["lat"])


def distance(a, b):
    x, y, u, v = map(math.radians, (*a, *b))
    h = math.sin((y-v)/2)**2 + math.cos(y)*math.cos(v)*math.sin((x-u)/2)**2
    return 2*R*math.asin(math.sqrt(min(h, 1)))


def centroid(ring):
    """Area-weighted triangle fan translated to the first vertex."""
    x0, y0 = ring[0]
    a = x = y = 0.
    for (u, v), (s, t) in zip(ring, ring[1:]):
        u, v, s, t = u-x0, v-y0, s-x0, t-y0
        w = u*t - v*s
        a += w
        x += w*(u+s)
        y += w*(v+t)
    check(ring[0] == ring[-1] and a > 0, "Invalid exterior ring")
    return x0+x/(3*a), y0+y/(3*a)


def inside(p, ring):
    x, y = p
    return bool(sum((v > y) != (t > y) and x < u+(s-u)*(y-v)/(t-v)
                    for (u, v), (s, t) in zip(ring, ring[1:])) % 2)


def gap(p, line):
    """Minimum point-to-segment distance in local equirectangular metres."""
    k = R*math.pi/180
    points = [((x-p[0])*k*math.cos(math.radians(p[1])), (y-p[1])*k) for x, y in line]
    best = math.inf
    for (x, y), (u, v) in zip(points, points[1:]):
        a, b = u-x, v-y
        f = min(1, max(0, -(x*a+y*b)/(a*a+b*b))) if a or b else 0
        best = min(best, math.hypot(x+f*a, y+f*b))
    return best


def run(root, baseline=None):
    data = root/"data"
    stops = data/"fieldcheck/stops.csv"
    if baseline is None:
        check(hashlib.sha256(stops.read_bytes()).hexdigest() == SHA[stops.name], "Expected v1.9.0")
        baseline = rows(stops)
    for p in (HERE/"review.csv", HERE/"places.geojson"):
        check(hashlib.sha256(p.read_bytes()).hexdigest() == SHA[p.name], f"Unexpected bytes: {p}")
    cases = list(rows(HERE/"review.csv"))
    features = json.loads((HERE/"places.geojson").read_text(encoding="utf-8"))["features"]
    geo = {f["id"]: f["geometry"] for f in features}
    check(len(features) == len(geo) == 10, "Expected 10 map objects")
    check(len(cases) == len({r["id"] for r in cases}) == 9, "Duplicate case")
    check([r["case"] for r in cases if r["decision"] != "add"] == ["5"], "Pending cases")
    ids, kfc = set(), {}
    for r in baseline:
        ids.add(r["id"])
        if r["brand"] == "kfc":
            kfc[r["id"]] = r
    check(len(ids) == 67197 and len(kfc) == 24898, "Unexpected global totals")
    check(sum(r["country"] == "VN" for r in kfc.values()) == 223, "Unexpected VN total")
    pending = {r["id"]: r for r in rows(data/"review.csv.gz")
               if r["country"] == "VN" and r["brand"] == "kfc"}
    check(len(pending) == 181, "Unexpected review count")
    old = {r["review_id"] for r in cases if r["review_id"]}
    check(len(old) == 4 and old <= pending.keys(), "Missing candidates")
    links = {(r["source"], r["source_id"]): r["id"] for r in rows(data/"lineage.csv.gz")
             if r["id"] in old}
    raw = {}
    for r in rows(data/"inputs/world.csv.gz"):
        key = r["source"], r["source_id"]
        if key in links:
            raw[links[key], r["source"]] = r
    for r in cases:
        i, p, prior = r["case"], xy(r), r["review_id"]
        key = "/".join(r[k] for k in ("brand", "source", "source_id"))
        uid = "add-" + hashlib.sha256(key.encode()).hexdigest()[:13]
        check(r["id"] == uid and uid not in ids, "Stable ID " + i)
        obj = geo[r["osm"]]
        coords = obj["coordinates"]
        if obj["type"] == "Polygon":
            ring, = coords
            check(distance(p, centroid(ring)) < .01 and inside(p, ring), "Interior " + i)
            check(math.ceil(max(distance(p, q) for q in ring)) == int(r["radius_m"]), "Radius " + i)
        elif obj["type"] == "Point":
            check(i == "6" and distance(p, coords) < .01, "Reference " + i)
            check(distance(p, xy(raw[prior, "fsq"])) < 7, "FSQ cross-check")
        else:
            check(i == "9" and obj["type"] == "LineString" and 12 < gap(p, coords) < 13, "Road")
            check(69 < distance(p, geo["node/12728076693"]["coordinates"]) < 71, "Lotte")
            check(r["source_id"] == raw[prior, "overture"]["source_id"] and
                  distance(p, xy(raw[prior, "overture"])) < .01, "Restaurant point")
        if i != "9":
            check(r["source"] == "osm" and r["source_id"] == r["osm"], "OSM source " + i)
        near, ref = min((distance(p, xy(t)), j) for j, t in pending.items())
        if prior:
            q = xy(pending[prior])
            check(ref == prior and distance(q, xy(raw[prior, "overture"])) < .05, "Prior " + i)
            if i == "7":
                check(not inside(q, coords[0]) and 8 < gap(q, coords[0]) < 9, "Cộng Hòa")
            if i == "8":
                check(inside(q, coords[0]), "Ba Tháng Hai")
        else:
            check(near > 1000, "Other candidate " + i)
        d, nearest = min((distance(p, xy(t)), j) for j, t in kfc.items())
        check(d > 1000 and f"{d:.2f}" == r["nearest_route_m"] and nearest == r["nearest_route"]
              and kfc[nearest]["address"] == r["nearest_address"], "Nearest KFC " + i)
    match = min(distance(xy(a), xy(b)) for a, b in itertools.combinations(cases, 2))
    check(match > 1300, "Nearby pair")
    print(f"Verified 8 proposed, 1 pending, 10 OSM objects. Closest pair: {match:.2f} m.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path.cwd(), help="Root of the v1.9.0 source tree")
    run(cli.parse_args().root)
