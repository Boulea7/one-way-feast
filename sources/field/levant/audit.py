"""Replay point selection, lineage, geometry and same-brand distances offline."""
import argparse
from collections import Counter
import csv
import gzip
import io
import math
from pathlib import Path

import numpy as np
from shapely import Point, from_wkt
from shapely.affinity import scale

HERE = Path(__file__).resolve().parent
EARTH_KM = 6371.0088
LABELS = {"inside": "设施面内", "near": "邻近地标", "street": "街段",
          "code": "品牌位置码", "conflict": "未解冲突"}
MARKETS = {("JO", "kfc"), ("JO", "mcd"), ("MA", "kfc"), ("MA", "mcd"), ("EG", "kfc")}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def key(row):
    return row["source"], row["source_id"]


def market(row):
    return row["country"], row["brand"]


def coords(row):
    return float(row["lat"]), float(row["lon"])


def km(a, b):
    lat, lon = map(math.radians, coords(a))
    y, x = map(math.radians, coords(b))
    h = math.sin((lat-y)/2)**2 + math.cos(lat)*math.cos(y)*math.sin((lon-x)/2)**2
    return 2 * EARTH_KM * math.asin(min(1, math.sqrt(h)))


def nearest_fn(stores):
    lat, lon = np.radians([coords(s) for s in stores]).T
    coslat = np.cos(lat)

    def nearest(p):
        y, x = map(math.radians, coords(p))
        h = np.sin((lat-y)/2)**2 + math.cos(y)*coslat*np.sin((lon-x)/2)**2
        s = stores[int(h.argmin())]
        return km(p, s), s["id"]
    return nearest


def short_gap(code, pt):
    # These short OLCs omit the two high-order pairs. Test neighbouring degree cells.
    alphabet = "23456789CFGHJMPQRVWX"
    check(len(code) in (7, 8) and code[4] == "+", code)
    digits = [alphabet.index(c) for c in code.replace("+", "")]
    y = x = 0.0
    for j in range(3):
        y += digits[2*j]/20**(j+1)
        x += digits[2*j+1]/20**(j+1)
    if len(digits) == 7:
        y += (digits[-1]//4 + .5)/40000
        x += (digits[-1]%4 + .5)/32000
    else:
        y += .5/8000
        x += .5/8000
    lat, lon = map(math.floor, coords(pt))
    return 1000*min(km(pt, {"lat": lat+y+dy, "lon": lon+x+dx})
                    for dx in (-1, 0, 1) for dy in (-1, 0, 1))


def spatial(case, pt, shapes):
    lat, lon = coords(pt)
    point = Point(lon, lat)
    factor = EARTH_KM*1000*math.pi/180
    refs = case["osm_refs"].split("|") if case["osm_refs"] else []
    gaps = [scale(shapes[r], xfact=factor*math.cos(math.radians(lat)),
                  yfact=factor, origin=(lon, lat)).distance(point) for r in refs]
    code = case["short_code"]
    cg = short_gap(code, pt) if code else None
    b, rid = case["basis"], case["review_id"]
    if case["decision"] == "propose":
        check(refs and b != "conflict", rid)
        first = shapes[refs[0]]
        if b == "inside":
            check(first.geom_type == "Polygon" and first.covers(point), rid)
        if b == "street":
            check(first.geom_type == "LineString" and gaps[0] <= 36, rid)
        if b == "near":
            check(max(gaps) <= 55, rid)
        if b == "code":
            check(cg is not None and cg <= 30 and gaps[0] <= 25, rid)
        check(max(gaps) <= 200, rid)
    else:
        check(case["decision"] == "hold" and b == "conflict", rid)
        check(cg is None or cg > 150, rid)
    return "|".join(f"{d:.1f}" for d in gaps), "" if cg is None else f"{cg:.1f}"


def replay(data):
    cases = list(read(HERE/"cases.csv"))
    keys = {key(c) for c in cases}
    ids = {c["review_id"] for c in cases}
    check(len(cases) == len(keys) == len(ids), "Repeated source or group")
    groups = {r["id"]: r for r in read(data/"review.csv.gz") if market(r) in MARKETS}
    check(ids <= groups.keys(), "Missing review groups")
    raw = [r for r in read(data/"inputs/world.csv.gz") if key(r) in keys]
    links = [r for r in read(data/"lineage.csv.gz") if key(r) in keys]
    check(len(raw) == len(links) == len(keys), "Source multiplicity")
    points = {key(r): r for r in raw}
    trace = {key(r): r for r in links}
    geo = list(read(HERE/"geometry.csv"))
    shapes = {g["ref"]: from_wkt(g["wkt"]) for g in geo}
    check(len(geo) == len(shapes) and all(s.is_valid and not s.is_empty for s in shapes.values()),
          "Invalid landmark")
    check(set(shapes) == {ref for c in cases for ref in c["osm_refs"].split("|") if ref}, "Unused geometry")
    old = list(read(data/"stores.csv"))
    check(not ids.intersection(r["id"] for r in old), "Already in film")
    nearest = {b: nearest_fn([p for p in old if p["brand"] == b]) for b in ("mcd", "kfc")}
    far = Counter(market(r) for r in groups.values() if nearest[r["brand"]](r)[0] > 1)
    out = []
    for c in cases:
        rid = c["review_id"]
        g, pt, link = groups[rid], points[key(c)], trace[key(c)]
        cc, brand = market(g)
        check(c["source"] in {"overture", "fsq"} and market(pt) == market(g), rid)
        check(link["id"] == rid and link["disposition"] == g["reason"], rid)
        check(c["url"].startswith("https://") and c["note"] and c["address"], rid)
        check(abs(1000*km(g, pt)-float(link["offset_m"])) <= .051, rid)
        if rid == "k-6d002d123fee8":
            check(key(pt) == ("fsq", "513b6f9ee4b0b7f3d9872b95") and link["offset_m"] == "108.2", rid)
        else:
            check(all(pt[k] == g[k] for k in ("lat", "lon")), rid)
        distances, code_gap = spatial(c, pt, shapes)
        distance, near_id = nearest[brand](pt)
        name = "KFC" if brand == "kfc" else "McDonald's"
        basis = {"EG": "埃及", "MA": "摩洛哥", "JO": "约旦"}[cc] + LABELS[c["basis"]]
        out.append(dict(decision=c["decision"], review_id=rid, brand=brand, lat=pt["lat"], lon=pt["lon"],
                        country=cc, city=c["city"], address=c["address"], name=name+" · "+c["address"],
                        url=c["url"], note=c["note"], source=c["source"], source_id=c["source_id"],
                        basis=basis, nearest_id=near_id, nearest_km=f"{distance:.6f}", reason=g["reason"],
                        updated=pt["updated"], offset_m=link["offset_m"], corroboration_url=c["corroboration_url"],
                        spatial=c["basis"], osm_refs=c["osm_refs"], distances_m=distances,
                        short_code=c["short_code"], code_gap_m=code_gap, checked="2026-12-26"))
    accepted = [p for p in out if p["decision"] == "propose"]
    check(len(accepted) == 33 and len(out) == 46, "Check totals")
    for p in accepted:
        if float(p["nearest_km"]) < 1:
            check((p["review_id"], p["nearest_id"]) == ("m-ec4b0932856fd", "m-907d0187fbc9d"), p)
        for q in accepted:
            if q["brand"] == p["brand"] and q != p and km(q,p) < 1:
                check({p["address"], q["address"]} == {"161 Ain Shams Street", "115 Selim Al Awal"}, p)
    for m in sorted(MARKETS):
        print(*m, "groups, >1km, propose, hold:", sum(market(r) == m for r in groups.values()), far[m],
              sum(market(r) == m for r in accepted), sum(market(r) == m and r["decision"] == "hold" for r in out))
    print(Counter(p["source"] for p in accepted), Counter(p["spatial"] for p in accepted))
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(out[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(out)
    return buf.getvalue().encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE.parents[2]/"data")
    parser.add_argument("--write", action="store_true", help="Rebuild review.csv")
    args = parser.parse_args()
    contents = replay(args.data)
    path = HERE/"review.csv"
    if args.write:
        path.write_bytes(contents)
    check(contents == path.read_bytes(), "review.csv differs from replay")
    print("OK", path.name)
