"""Verify selected McDonald's candidates and their independent insertion costs offline."""
import argparse
import csv
import gzip
import io
import math
from pathlib import Path

import numpy as np
from pyproj import Transformer
import shapely

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
HEADER = ("decision review_id brand lat lon country city address name url note source source_id "
          "basis nearest_id nearest_km reason secondary_url osm_urls distances_m first_polygon "
          "short_code code_gap_m after_seq insertion_km").split()


def rows(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf8", newline="") as stream:
        yield from csv.DictReader(stream)


def angles(points):
    return np.radians([(float(r["lat"]), float(r["lon"])) for r in points]).T


def distance(a, b):
    y, x = a
    lat, lon = b
    h = np.sin((lat-y)/2)**2 + np.cos(y)*np.cos(lat)*np.sin((lon-x)/2)**2
    return 12742.0176 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def code_centre(code, lat, lon):
    """Resolve a 4+3 short Open Location Code to the nearest one-degree tile."""
    if len(code) != 8 or code[4] != "+":
        raise ValueError(code)
    digits = ["23456789CFGHJMPQRVWX".index(c) for c in code[:4] + code[5:]]
    point = []
    for i, (ref, n, size) in enumerate([(lat, digits[6]//4, 5), (lon, digits[6]%4, 4)]):
        frac = (digits[i]*400 + digits[i+2]*20 + digits[i+4] + (n+.5)/size)/8000
        point.append(round(ref-frac) + frac)
    return point


def verify_origin(row, link, raw):
    key = row["source"], row["source_id"]
    if (any((x["source"], x["source_id"]) != key for x in (raw, link))
            or row["review_id"] != link["id"] or row["reason"] != link["disposition"]
            or float(link["offset_m"]) != 0 or row["country"] not in (raw["country"], raw["geo_country"])
            or any(row[k] != raw[k] for k in ("brand", "lat", "lon"))):
        raise ValueError(row["review_id"])


def check_geometry(row, features):
    lat, lon = float(row["lat"]), float(row["lon"])
    crs = f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m"
    project = Transformer.from_crs(4326, crs, always_xy=True)
    shapes = [features[k] for k in row["osm_urls"].split("|")]
    xy = shapely.transform(shapes, project.transform, interleaved=False)
    centre = shapely.Point(0, 0)
    gaps = shapely.distance(centre, xy)
    row["distances_m"] = "|".join(f"{d:.2f}" for d in gaps)
    if xy[0].geom_type == "Polygon":
        row["first_polygon"] = "inside" if xy[0].contains(centre) else "outside"
    if row["short_code"]:
        y, x = code_centre(row["short_code"], lat, lon)
        gap = math.hypot(*project.transform(x, y))
        assert gap < 15
        row["code_gap_m"] = f"{gap:.2f}"
    if row["decision"] == "propose":
        assert max(gaps) < 80
        assert all(g.contains(centre) for g in xy if g.geom_type == "Polygon")
        assert gaps[0] < 10 or row["short_code"]


def audit(data=DATA):
    cases = list(rows(HERE / "evidence.csv"))
    ids = {r["review_id"] for r in cases}
    keys = {(r["source"], r["source_id"]) for r in cases}
    assert len(keys) == len(cases) == len(ids)
    groups = {r["id"]: r for r in rows(data / "review.csv.gz") if r["id"] in ids}
    links = {(r["source"], r["source_id"]): r for r in rows(data / "lineage.csv.gz") if r["id"] in ids}
    raw = {(r["source"], r["source_id"]): r for r in rows(data / "inputs/world.csv.gz")
           if (r["source"], r["source_id"]) in keys}
    features = {r["osm_url"]: shapely.from_wkt(r["wkt"]) for r in rows(HERE / "geometry.csv")}
    assert all(g.is_valid for g in features.values())
    assert set(features) == {url for r in cases for url in r["osm_urls"].split("|")}
    old = {r["id"]: r for r in rows(data / "stores.csv") if r["brand"] == "mcd"}
    route = list(rows(data / "routes/mcd.csv"))
    order = [r["id"] for r in route]
    assert set(order) == set(old) and len(order) == len(old)
    assert all(int(r["seq"]) == i for i, r in enumerate(route, 1))
    points = angles([old[k] for k in order])
    legs = distance(points[:, :-1], points[:, 1:])
    for r in cases:
        g = groups[r["review_id"]]
        r.update({k: g[k] for k in ("brand", "country", "lat", "lon", "reason")})
        r["name"] = "McDonald's"
        assert r["decision"] in {"propose", "hold"} and r["brand"] == "mcd"
        assert r["url"].startswith("https://")
        key = r["source"], r["source_id"]
        verify_origin(r, links[key], raw[key])
        check_geometry(r, features)
        d = distance(angles([r]), points)
        r.update(nearest_id=order[d.argmin()], nearest_km=f"{min(d):.6f}")
        if r["decision"] == "propose":
            cost = d[:-1] + d[1:] - legs
            r.update(after_seq=int(cost.argmin()) + 1, insertion_km=f"{min(cost):.6f}")
            assert min(d) > 1
    proposed = [r for r in cases if r["decision"] == "propose"]
    assert len({r["after_seq"] for r in proposed}) == len(proposed)
    assert all(distance(angles([r]), angles(proposed[i+1:])).min() > 1
               for i, r in enumerate(proposed[:-1]))
    return cases


def render(report):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, HEADER, lineterminator="\n")
    writer.writeheader()
    writer.writerows(report)
    return stream.getvalue().encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--data", type=Path, default=DATA)
    args = parser.parse_args()
    report = audit(args.data)
    path = HERE / "review.csv"
    if args.write:
        path.write_bytes(render(report))
    if path.read_bytes() != render(report):
        raise SystemExit("review.csv differs")
    costs = [float(r["insertion_km"]) for r in report if r["decision"] == "propose"]
    print(f"{len(costs)} proposed, {len(report)-len(costs)} held, fixed-order addition {sum(costs):.6f} km")
