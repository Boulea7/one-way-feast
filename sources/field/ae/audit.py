"""Reconstruct the UAE KFC review from archived restaurant points and field notes."""

import argparse
from collections import Counter
import csv
import gzip
import io
from itertools import combinations
import json
import math
from pathlib import Path
import re

from pyproj import Transformer
from shapely import Point, from_wkt
from shapely import transform

HERE = Path(__file__).resolve().parent
FIELDS = ("decision review_id brand lat lon country city address name url note source source_id "
          "basis nearest_id nearest_km reason category osm_url landmark_m inside dti_url "
          "extra_url nearby_url nearby_osm_url shift_m checked").split()
DATE = "2026-12-26"
BIZ = "bizlocationdb-kfc-free-2026-08.csv.gz"
R = 6371.0088
MALLS = {
    "www.emaarmalls.ae", "marinamall.ae", "www.reemmall.ae", "www.circlemall.ae",
    "corporate.unioncoop.ae", "www.alhamramall.com"
}
LIMIT = {"mall": 36, "street": 110, "station": 79, "district": 0, "corridor": 255}


def check(value, message):
    if not value:
        raise ValueError(message)


def rows(path):
    reader = gzip.open if path.suffix == ".gz" else open
    with reader(path, "rt", encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def km(a, b):
    phi, other = math.radians(float(a["lat"])), math.radians(float(b["lat"]))
    delta = math.radians(float(b["lon"]) - float(a["lon"]))
    d = math.sin((phi-other)/2)**2 + math.cos(phi)*math.cos(other)*math.sin(delta/2)**2
    return 2*R*math.atan2(math.sqrt(d), math.sqrt(max(0,1-d)))


def point(row):
    return Point(float(row["lon"]), float(row["lat"]))


def metric(row, shape):
    p = point(row)
    xy = Transformer.from_crs("EPSG:4326", f"+proj=aeqd +lon_0={p.x} +lat_0={p.y} "
                              "+datum=WGS84 +units=m", always_xy=True)
    return transform(shape, xy.transform, interleaved=False).distance(Point(0, 0))


def geometry():
    result = {}
    for r in rows(HERE/"geometry.csv"):
        key = r["osm"]
        kind = {"w": "way", "n": "node"}[key[0]]
        check(key not in result and r["osm_url"] == f"https://www.openstreetmap.org/{kind}/{key[1:]}", key)
        g = from_wkt(r["wkt"])
        check(g.is_valid and not g.is_empty and g.geom_type in {"Point", "Polygon", "LineString"}, key)
        result[key] = (r["osm_url"], g)
    check(len(result) == 31, "Landmark inventory")
    return result


def rebuild(root):
    data = root/"data"
    cases = list(rows(HERE/"cases.csv"))
    stores = [r for r in rows(data/"stores.csv") if r["brand"]=="kfc"]
    held = {r["id"]:r for r in rows(data/"review.csv.gz")
            if r["brand"]=="kfc" and r["country"]=="AE"}
    check(len(held)==121 and sum(r["country"]=="AE" for r in stores)==173, "Base count changed")
    keys = {(e["source"],e["source_id"]) for e in cases}
    check(len(keys)==len(cases)==len(set(e["review_id"] for e in cases))==29, "Repeated review key")
    def lookup(file):
        result = {}
        for r in rows(data/file):
            k = r["source"], r["source_id"]
            if k in keys:
                check(k not in result, f"Duplicate source {k}")
                result[k] = r
        check(keys == result.keys(), file)
        return result

    lineage = lookup("lineage.csv.gz")
    world = lookup("inputs/world.csv.gz")
    shapes = geometry()
    proposed, output = [], []
    for c in cases:
        rid = c["review_id"]
        old = held[rid]
        k = c["source"], c["source_id"]
        raw, link = world[k], lineage[k]
        check(link["id"]==rid and link["disposition"]==old["reason"], rid)
        check(k[0] in {"fsq","overture"} and raw["brand"]=="kfc" and
              raw["country"]==raw["geo_country"]=="AE", rid)
        shift = 1000*km(raw,old)
        check(abs(float(link["offset_m"])-shift) < .06, rid)
        if rid=="k-f402324c3bac3":
            check(k[0]=="fsq" and 65 < shift < 66, rid)
        else:
            check(raw["lat"]==old["lat"] and raw["lon"]==old["lon"], rid)
        check(c["decision"] in {"propose","hold"}, rid)
        check(re.fullmatch(r"https://drivethruindex.com/restaurants/ae/[a-z]{2}/[a-z-]+/kfc-\d+",
                           c["dti_url"]) and c["dti_url"].endswith("/kfc-"+c["branch"]), rid)
        if c["extra_url"]:
            check(c["extra_url"].startswith("https://") and
                  c["extra_url"].split("/")[2] in MALLS | {"restaurantguru.com"}, rid)
        nearest = min(stores, key=lambda x:km(raw,x))
        gap = km(raw,nearest)
        osm_url, shape = shapes[c["osm"]]
        lm = metric(raw,shape)
        inside = int(shape.covers(point(raw))) if shape.geom_type=="Polygon" else ""
        old_url = ""
        if c["decision"]=="propose":
            check(lm <= LIMIT[c["category"]], f"{rid} landmark distance {lm}")
            check(bool(c["nearby_osm"]) == (gap<=1), rid)
            if c["nearby_url"]:
                check(c["nearby_url"].startswith("https://drivethruindex.com/restaurants/ae/")
                      and c["nearby_url"]!=c["dti_url"], rid)
            if gap<=1:
                old_url, old_shape = shapes[c["nearby_osm"]]
                check(c["nearby_url"] and gap>.65 and metric(nearest,old_shape)<12
                      and metric(raw,old_shape)>490 and metric(nearest,shape)>2*lm, rid)
                paired = {"1349":("5265","k-73addf0420494"), "1123":("90","k-db4e9b3e04a8a")}
                number, old_id = paired[c["branch"]]
                check(c["nearby_url"].endswith("/kfc-"+number) and nearest["id"]==old_id, rid)
                if number=="90":
                    check(metric(nearest,shapes["w1088751960"][1]) < 12, "36B street")
            if shift > 0:
                check(inside and 14 < metric(old,shape) < 16, rid)
            proposed.append((raw,c))
        primary = c["extra_url"] and c["extra_url"].split("/")[2] in MALLS
        output.append(dict(
            **{x:c[x] for x in ("decision","review_id","source","source_id","city","address",
                               "note","category","dti_url","extra_url","nearby_url")},
            **{x:raw[x] for x in ("brand","lat","lon","country")},
            name="KFC · "+c["address"], url=c["extra_url"] if primary else c["dti_url"],
            basis="商场及运营方" if primary else "Drive Thru Index",
            nearest_id=nearest["id"], nearest_km=f"{gap:.6f}", reason=old["reason"],
            osm_url=osm_url, landmark_m=f"{lm:.1f}", inside=inside, nearby_osm_url=old_url,
            shift_m=f"{shift:.1f}", checked=DATE))
    check(len(proposed) == len({c["branch"] for _,c in proposed}) == 22, "Branch count")
    check(all(km(raw,other) > 1 for (raw,_),(other,_) in combinations(proposed,2)), "Adjacent additions")
    check(sum(float(r["nearest_km"]) <= 1 for r in output if r["decision"]=="propose")==2,
          "Dense-area exceptions")
    return output, proposed


def compare_catalog(root, proposed):
    # An aggregate cross-check only. This input does not supply any route location.
    records = [r for r in rows(root/"sources/regional"/BIZ) if r["country_code"]=="AE"]
    biz = {r["id"]:tuple(json.loads(r["coordinates"])) for r in records}
    counts = Counter(biz.values())
    check(len(records)==len(biz)==241, "UAE directory changed")
    matched = 0
    for p,c in proposed:
        cell = tuple(round(float(p[k]),2) for k in ("lat","lon"))
        agrees = cell == biz["AE:"+c["branch"]] and counts[cell]==1
        check(agrees == (c["review_id"]!="k-f402324c3bac3"), "Grid comparison changed")
        matched += int(agrees)
    print(f"{len(biz)} UAE catalog entries. {matched}/{len(proposed)} single-entry grid matches.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=HERE.parents[2], help="Project root")
    cli.add_argument("--output", type=Path, help="Export a fresh CSV instead of checking")
    cli.add_argument("--catalog", action="store_true", help="Also check the separate coarse catalog")
    args = cli.parse_args()
    records, proposed = rebuild(args.root)
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf,FIELDS,lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    payload = buf.getvalue().encode("utf-8")
    if args.output:
        args.output.write_bytes(payload)
    else:
        check((HERE/"review.csv").read_bytes()==payload, "AE review CSV changed")
    print("Decision",dict(Counter(r["decision"] for r in records)))
    print("Source",dict(Counter(p["source"] for p,_ in proposed)))
    print("Landmark",dict(Counter(c["category"] for _,c in proposed)))
    print("Closest two additions %.6f km" % min(km(p,q) for (p,_),(q,_) in combinations(proposed,2)))
    if args.catalog:
        compare_catalog(args.root,proposed)


if __name__ == "__main__":
    main()
