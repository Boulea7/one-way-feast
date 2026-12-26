"""Rebuild the two-market audit from public, local evidence. No network needed."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import math
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
from shapely import Point, from_wkt
from shapely.affinity import scale
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
R = 6371.0088
FIELDS = ("decision review_id brand lat lon country city address name url note source source_id basis "
          "nearest_id nearest_km also soneri_row osm_url gap_m reason checked").split()
BANK = ("https://soneri-bank.nyc3.cdn.digitaloceanspaces.com/wp-content/uploads/"
        "2026/12/18090004/Active-Merchants.pdf")
BANK_ROWS = {45:4, 46:4, 50:4, 53:4, 58:4, 67:5, 71:5, 91:7, 121:8, 133:9, 141:10}
PDF_SHA = "50795c0e75d9750dbcd96bb568a4ad8cc37a7ebce39b6bc911fd1c7001084225"


def check(ok, error):
    if not ok:
        raise ValueError(error)


def rows(path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def distance(p, q):
    a, b = (math.radians(float(v["lat"])) for v in (p, q))
    c = math.radians(float(p["lon"])-float(q["lon"]))
    d = math.sin((a-b)/2)**2 + math.cos(a)*math.cos(b)*math.sin(c/2)**2
    return 2*R*math.asin(min(1, math.sqrt(d)))


def vector(p):
    a, b = math.radians(float(p["lat"])), math.radians(float(p["lon"]))
    return math.cos(a)*math.cos(b), math.cos(a)*math.sin(b), math.sin(a)


def raw_points(data, held):
    lineage = {(r["source"],r["source_id"]):r for r in rows(data/"lineage.csv.gz")
               if r["id"] in held}
    result = {}
    for p in rows(data/"inputs/world.csv.gz"):
        entry = lineage.get((p["source"],p["source_id"]))
        if not entry:
            continue
        key = entry["id"]
        if all(p[k] == held[key][k] for k in ("lat","lon")):
            check(float(entry["offset_m"]) == 0, key)
            check(p["source"] in {"overture","fsq"} and p["brand"] == "kfc", key)
            result[key] = min((result.get(key,p),p),key=lambda v:(v["source"],v["source_id"]))
    check(result.keys() == held.keys(), "Missing raw point")
    return result


def rebuild(data):
    cases = list(rows(HERE/"cases.csv"))
    held = {r["id"]:r for r in rows(data/"review.csv.gz")
            if r["country"] in ("PK","LK") and r["brand"] == "kfc"}
    check(len(cases) == len(held) == len({r["review_id"] for r in cases}) == 74, "Review changed")
    check(Counter(p["country"] for p in held.values()) == {"LK":37,"PK":37}, "Markets changed")
    raw = raw_points(data,held)
    base = [p for p in rows(data/"stores.csv") if p["brand"] == "kfc"]
    check(not held.keys() & {p["id"] for p in base}, "Old ID reused")
    check(len(base)==24126, "Check film snapshot")
    tree = cKDTree(np.asarray([vector(p) for p in base]))
    shapes = {}
    for r in rows(HERE/"geometry.csv"):
        u,g = r["osm_url"],from_wkt(r["geometry"])
        check(u.startswith("https://www.openstreetmap.org/"), u)
        check(u not in shapes and g.is_valid and not g.is_empty, u)
        check(r["as_of"].startswith("2026-12-26T"), u)
        shapes[u] = g
    out, used = [], set()
    for r in cases:
        key = r["review_id"]
        c, p = held[key], raw[key]
        check(r["decision"] in ("propose","hold") and r["note"], key)
        _, i = tree.query(vector(p))
        near = base[i]
        gap = distance(p, near)
        point = Point(float(p["lon"]),float(p["lat"]))
        features = r["osm_url"].split("|") if r["osm_url"] else []
        used.update(features)
        planar = [scale(shapes[u],xfact=math.cos(math.radians(point.y)),origin=point)
                  .distance(point)*111195 for u in features]
        urls = [s for s in [r["url"],*r["also"].split("|")] if s]
        for u in urls:
            link = urlsplit(u)
            check(link.scheme=="https" and link.hostname and not link.username and not link.query,u)
        if r["soneri_row"]:
            page = BANK_ROWS[int(r["soneri_row"])]
            check(BANK+"#page="+str(page) in urls, key)
        if r["decision"] == "propose":
            check(gap>1 and r["city"] and r["address"] and r["url"] and min(planar)<50, key)
            if c["country"] == "PK":
                check(r["soneri_row"] and len(urls)>=2, key)
        out.append({**r,"country":c["country"],"brand":"kfc","lat":p["lat"],"lon":p["lon"],
                    "source":p["source"],"source_id":p["source_id"],"nearest_id":near["id"],
                    "nearest_km":f"{gap:.5f}","gap_m":"|".join(f"{v:.1f}" for v in planar),
                    "reason":c["reason"],"checked":"2026-12-26"})
    check(used == shapes.keys(), "Unused landmark")
    check(out == sorted(out,key=lambda p:-float(p["nearest_km"])), "Sort by nearest old point")
    chosen = [r for r in out if r["decision"]=="propose"]
    check(Counter(r["country"] for r in chosen)=={"PK":8,"LK":13}, "Unexpected case mix")
    nearest = min(distance(q,p) for i,p in enumerate(chosen) for q in chosen[:i])
    check(nearest>1, "Close proposed pair")
    print(len(out),"reviewed,",len(shapes),"landmarks,",Counter(r["source"] for r in chosen))
    print("Minimum old distance",min(float(p["nearest_km"]) for p in chosen),
          "km. Minimum pair",round(nearest,5),"km")
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream,FIELDS,lineterminator="\n")
    writer.writeheader()
    writer.writerows(out)
    return stream.getvalue().encode("utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data",type=Path,default=HERE.parents[2]/"data")
    cli.add_argument("--output",type=Path,help="Write to a new CSV instead of comparing")
    cli.add_argument("--bank",type=Path,help="Optionally verify the local Soneri source PDF")
    args = cli.parse_args()
    if args.bank:
        check(hashlib.sha256(args.bank.read_bytes()).hexdigest()==PDF_SHA,"Bank PDF changed")
    result = rebuild(args.data)
    if args.output:
        args.output.write_bytes(result)
    else:
        check((HERE/"review.csv").read_bytes()==result,"Review differs")
        print("review.csv matches")
