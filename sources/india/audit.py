"""Reproduce the India review from the film database and a manual evidence sheet."""
import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
import html
import io
from itertools import combinations
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from shapely import Point, from_wkt
from shapely.affinity import scale

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
R = 6371.0088
HEADER = (
    "decision review_id brand lat lon country city address name url note source source_id "
    "nearest_id nearest_km reason updated operator ref brand_url extra_url jobs_url osm_url "
    "geometry landmark_gap_m inside"
).split()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def rows(path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def point(r):
    return Point(float(r["lon"]), float(r["lat"]))


def distance(a, b):
    x, y, u, v = map(math.radians, (a.x, a.y, b.x, b.y))
    h = math.sin((v-y)/2)**2 + math.cos(v)*math.cos(y)*math.sin((u-x)/2)**2
    return 2*R*math.asin(math.sqrt(min(1, h)))


def scope(r):
    return r["brand"] == "mcd" and r["country"] == "IN"


def scan(cases):
    base = {r["id"]: point(r) for r in rows(DATA/"stores.csv") if scope(r)}
    review = {r["id"]: r for r in rows(DATA/"review.csv.gz") if scope(r)}
    market, = (r for r in rows(DATA/"markets.csv") if scope(r))
    check(len(base) == int(market["snapshot"]) == 648 and len(review) == 505, "snapshot")
    check(market["benchmark"] == "757" and market["as_of"] == "2025-12-31", "benchmark")
    records = {(r["source"], r["source_id"]): r for r in rows(DATA/"inputs/world.csv.gz")
               if r["brand"] == "mcd" and "IN" in (r["country"], r["geo_country"])}
    check(Counter(k[0] for k in records) == {"fsq": 835, "overture": 792, "osm": 384}, "input")
    anchors = {}
    for link in rows(DATA/"lineage.csv.gz"):
        key = link["source"], link["source_id"]
        record = records.get(key)
        uid = link["id"]
        if uid in review and record and float(link["offset_m"]) == 0:
            if all(record[k] == review[uid][k] for k in ("lat", "lon")):
                anchors[uid] = min(key, anchors.get(uid, key))
    check(len(anchors) == len(review), "missing coordinates")
    coords = {uid: (p.x, p.y, math.cos(math.radians(p.y))) for uid, p in base.items()}
    nearest = {}
    for uid, r in review.items():
        x, y = float(r["lon"]), float(r["lat"])
        c = math.cos(math.radians(y))
        h, nid = min((math.sin(math.radians(v-y)/2)**2 +
                      c*d*math.sin(math.radians(u-x)/2)**2, k)
                     for k, (u, v, d) in coords.items())
        nearest[uid] = (2*R*math.asin(math.sqrt(h)), nid)
    far = sum(d > 1 for d, _ in nearest.values())
    check(far == 340, "distance distribution")
    print(f"{len(records)} geolocated records, {len(base)} route points, "
          f"{len(review)} review groups, {far} over 1 km from the route")
    landmarks = {r["osm_url"]: r for r in rows(HERE/"landmarks.csv")}
    check(set(landmarks) == {r["osm_url"] for r in cases if r["osm_url"]}, "landmark keys")
    proposed = {}
    output = []
    check(len({r["review_id"] for r in cases}) == len(cases), "duplicate candidates")
    for item in cases:
        uid = item["review_id"]
        orig = review[uid]
        record = records[anchors[uid]]
        p = point(orig)
        d, nid = nearest[uid]
        check(abs(distance(p, base[nid]) - d) < 1e-8, "distance")
        label = item["decision"]
        check(label in ("hold", "propose") and item["url"].startswith("https://"), uid)
        if item["operator"] == "CPRL":
            check(item["brand_url"] == "https://mcdindia.com/#post-" + item["ref"], uid)
        elif item["operator"] == "HRPL":
            check(re.match(r"https://mcdelivery\.co\.in/restaurants/[^/]+/" +
                           re.escape(item["ref"]) + "/", item["brand_url"]), uid)
        else:
            check(not any(item[k] for k in ("operator", "brand_url", "ref")), uid)
        kind = inside = gap = ""
        if item["osm_url"]:
            obj = landmarks[item["osm_url"]]
            geom = from_wkt(obj["wkt"])
            check(geom.is_valid and not geom.is_empty, obj["osm_url"])
            kind = geom.geom_type
            # Metres in the local tangent plane, for short point-to-landmark gaps only.
            metres = R*1000*math.pi/180
            shape = scale(geom, metres*math.cos(math.radians(p.y)), metres, origin=p)
            separation = shape.distance(p)
            gap = f"{separation:.1f}"
            if kind == "Polygon":
                inside = str(int(geom.covers(p)))
        if label == "propose":
            check(d > 1 and kind and record["source"] in ("fsq", "overture"), uid)
            check(separation < 50, uid)
            # A restaurant just beyond a mall outline needs a separate, explicit review.
            if kind == "Polygon" and inside != "1":
                check(uid in ("m-8ff3abd3f469c", "m-fcb065cc185f6"), uid)
            check(record["source_id"] not in proposed, uid)
            proposed[record["source_id"]] = p
        output.append({
            **item,
            **{k: orig[k] for k in ("brand", "lat", "lon", "country", "reason")},
            **{k: record[k] for k in ("source", "source_id", "updated")},
            "name": "McDonald's · " + item["address"],
            "nearest_id": nid, "nearest_km": f"{d:.3f}",
            "geometry": kind, "landmark_gap_m": gap, "inside": inside,
        })
    smallest = min(distance(a, b) for a, b in combinations(proposed.values(), 2))
    check(smallest > 1, "nearby additions")
    print(f"{len(proposed)} propose, {len(cases) - len(proposed)} hold. "
          f"Closest proposed pair {smallest:.3f} km.")
    buf = io.StringIO(newline="")
    out = csv.DictWriter(buf, HEADER, lineterminator="\n")
    out.writeheader()
    out.writerows(output)
    return buf.getvalue().encode()


def confirm(path, ids, reference):
    key = sha256("".join(k+"\n" for k in sorted(ids)).encode()).hexdigest()
    print(path.name, "document", sha256(path.read_bytes()).hexdigest(), "ID set", key)
    check(key == reference, "index has changed")


def directory(cases, north, south):
    # Only optional local files are read. Never fetch websites or retain phone numbers.
    if north:
        text = north.read_text(encoding="utf-8")
        items = re.findall(r'<div class="store-item [^"]+" id="post-([0-9]+)".*?'
                           r'data-city="([^"]+)".*?<p>(.*?)</p>', text, flags=re.S)
        keys = {i for i, _, _ in items}
        addresses = [html.unescape(s).strip() for _, _, s in items]
        print("CPRL", len(items), "rows,", len(set(addresses) - {""}), "distinct nonempty addresses")
        check(len(items) == len(keys) == 319 and len(set(addresses) - {""}) == 315, "north")
        check(("3434", "Test City", "") in items, "test row")
        check(all(r["ref"] in keys for r in cases if r["operator"] == "CPRL"), "north matches")
        confirm(north, keys, "d70552f84b8edee4ac0973e51be7b4a0da5457e8afc29c4d92816bd477fb45b0")
    if south:
        urls = [x.text.strip() for x in ET.parse(south).findall(".//{*}loc")]
        items = [u for u in urls if u.startswith("https://mcdelivery.co.in/restaurants/")]
        keys = {u.split("/")[5] for u in items}
        print("HRPL", len(urls), "URLs,", len(items), "restaurant links")
        check(len(urls) == 461 and len(items) == len(keys) == 441, "south")
        check(all(r["brand_url"] in items for r in cases if r["operator"] == "HRPL"), "south matches")
        confirm(south, keys, "3a3b4d89241e7b0d3df40791f906017e7f81356c6bddaefae4776dbf90c9c6bf")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--north", type=Path, help="Optional local copy of the CPRL homepage")
    cli.add_argument("--south", type=Path, help="Optional local McDelivery sitemap.xml")
    cli.add_argument("--output", type=Path, help="Write a new review instead of comparing")
    args = cli.parse_args()
    cases = list(rows(HERE/"cases.csv"))
    directory(cases, args.north, args.south)
    data = scan(cases)
    if args.output:
        args.output.write_bytes(data)
    else:
        check(data == (HERE/"review.csv").read_bytes(), "review.csv mismatch")
