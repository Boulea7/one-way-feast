"""Check the mainland field review offline, with optional verification of the brand pages."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import math
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
from scipy.spatial import cKDTree
from shapely import Point, from_wkt
from shapely.affinity import scale

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT))
from sources.cn import audit as gift, disclosures as public

R = 6371.0088
CHOICES = {"propose", "neighbour", "mall_building", "service_building", "hold"}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8", newline="") as f:
        for rec in csv.DictReader(f):
            check(None not in rec and None not in rec.values(), str(path))
            yield rec


def norm(x):
    return re.sub(r"[^A-Za-z0-9一-龥]", "", unicodedata.normalize("NFKC", x)).lower()


def point(r):
    return Point(float(r["lon"]), float(r["lat"]))


def xyz(rows):
    y, x = np.radians([[float(s["lat"]), float(s["lon"])] for s in rows]).T
    return R * np.column_stack((np.cos(y)*np.cos(x), np.cos(y)*np.sin(x), np.sin(y)))


def km(chord):
    return 2 * R * math.asin(chord / (2 * R))


def local(geometry, pt):
    return scale(geometry, xfact=111195 * math.cos(math.radians(pt.y)),
                 yfact=111195, origin=pt.coords[0])


def accepted_name_hashes(name):
    # These are exact normalisations of published gift-card names. No fuzzy ranking.
    for stem in (name, re.sub(r"[(（][^()（）]*[)）]", "", name)):
        for version in (stem, stem.replace("分店", "餐厅")):
            yield public.sha("麦当劳" + version.replace("麦当劳", ""))


def verify_map(records):
    # This reads the public OSM index once. It does not need an Overpass account.
    ids = {r["osm"]: r for r in records}
    for key in ids:
        check(re.fullmatch(r"(way|relation)/[0-9]+", key), key)
    values = " ".join("<https://www.openstreetmap.org/" + key + ">" for key in ids)
    query = """PREFIX geo: <http://www.opengis.net/ont/geosparql#>
PREFIX osmkey: <https://www.openstreetmap.org/wiki/Key:>
SELECT ?place ?name ?coord WHERE {
  VALUES ?place { """ + values + """ }
  ?place geo:hasGeometry/geo:asWKT ?coord .
  OPTIONAL { ?place osmkey:name ?name }
}"""
    req = Request("https://qlever.dev/api/osm-planet", data=urlencode({"query": query}).encode(),
                  headers={"User-Agent": public.AGENT, "Accept": "text/csv"})
    with urlopen(req, timeout=90) as response:
        rows = csv.DictReader(io.StringIO(response.read().decode("utf-8")))
    for row in rows:
        key = row["place"].removeprefix("https://www.openstreetmap.org/")
        expect = ids.pop(key)
        geom = from_wkt(row["coord"])
        original = from_wkt(expect["wkt"])
        check(expect["name"] == row["name"] and geom.geom_type == original.geom_type
              and geom.hausdorff_distance(original) < 2e-7, "Changed map feature " + key)
    check(not ids, "OSM features missing from index " + str(list(ids)))
    print("Matched all saved features against QLever OSM")


def gift_table():
    url, header = gift.PAGES[0]
    req = Request(url, headers={"User-Agent": public.AGENT})
    with urlopen(req, timeout=30) as response:
        body = response.read().decode("utf-8")
    expected = json.loads((HERE.parent / "cn/summary.json").read_text(encoding="utf-8"))[0]
    check(gift.summarize(body, url, header) == expected, "The gift-card source changed")
    table = gift.Table()
    table.feed(body)
    return table.rows


def verify_mcd(r, names, table, directory, cities):
    city, pg, i = r["city"], int(r["notice_page"]), int(r["notice_row"])
    code = r["notice_name_sha256"]
    bounds = cities[city]
    check(r["url"] == public.url(city, pg) and 1 <= pg <= int(bounds["pages"])
          and 1 <= i <= 10 and (pg - 1)*10 + i <= int(bounds["rows"])
          and re.fullmatch("[a-f0-9]{64}", code), r["address"])
    if directory is not None:
        page = directory.get(city, pg)
        check(page["rows"][i-1][0] == code, "Check changed notice " + r["url"])
    if not r["gift_row"]:
        check(r["address"] == "南湖服务区西区" and code == public.sha("麦当劳嘉兴南湖服务区西餐厅"),
              "Unexpected notice-only match")
        return
    if table is None:
        return
    title, address = table[int(r["gift_row"])]
    check(code in accepted_name_hashes(title), "Brand name " + r["address"])
    if r["road"]:
        check(norm(names[r["road"]]) in norm(address), "Brand road " + r["address"])
    if r["decision"] == "mall_building":
        check(norm(r["address"]) in norm(title + address), "Brand building " + r["address"])
    elif r["road"]:
        check(norm(r["address"]) in norm(address), "Brand street number " + r["address"])
    else:
        # Alias fragments are compared on these previously selected rows only.
        alias = {22: "百货大楼", 461: "延庆万达广场", 1346: "好宜多", 4206: "万达广场",
                 866: "华南摩尔", 313: "印象城", 2746: "万达广场"}
        check(norm(alias.get(int(r["gift_row"]), r["address"])) in norm(title + address),
              "Brand shopping centre " + r["address"])


def verify_geo(r, geo, names, kinds):
    key, p = r["address"], point(r)
    site, road, building = r["site"], r["road"], r["building"]
    check(site or road, key)
    if site:
        check(kinds[site] in {"service", "mall"} and geo[site].contains(p), key)
    if road:
        check(kinds[road] == "road" and names[road], key)
        d = local(geo[road], p).distance(p)
        check(r["road_m"] == f"{d:.1f}" and d <= (180 if r["source"] == "osm" else 70), key)
        if r["source"] != "osm":
            check(norm(names[road]) in norm(key), key)
    if r["source"] == "osm":
        src = r["source_id"]
        check(src == (building or site) and p.distance(geo[src].centroid) < 8e-8, key)
        check(geo[src].contains(p), key)
        radius = max(p.distance(Point(xy)) for xy in local(geo[src], p).convex_hull.exterior.coords)
        check(r["radius_m"] == f"{radius:.1f}" and radius <= (70 if building else 210), key)
        if building:
            check(kinds[building] == "building" and kinds[site] == "service"
                  and geo[site].contains(geo[building]) and r["decision"] == "service_building", key)
        else:
            check(kinds[site] == "mall" and names[site] == key and road
                  and r["decision"] == "mall_building", key)
    else:
        check(r["source"] in {"fsq", "overture"} and not building and not r["radius_m"], key)


def nearest(rows, geo, names, adjacent):
    pairs = {r["review_id"]: r for r in adjacent}
    check(set(pairs) == {r["review_id"] for r in rows if r["decision"] == "neighbour"},
          "Near cases without review")

    base = list(read(DATA / "stores.csv"))
    for brand in ("mcd", "kfc"):
        existing = [r for r in base if r["brand"] == brand]
        batch = [r for r in rows if r["brand"] == brand]
        ds, indices = cKDTree(xyz(existing)).query(xyz(batch))
        for r, d, j in zip(batch, ds, indices):
            old = existing[j]
            check(old["id"] == r["nearest_id"] and r["nearest_km"] == f"{km(d):.4f}", r["address"])
            if r["decision"] == "neighbour":
                detail = pairs[r["review_id"]]
                field, token, osm = detail["field"], detail["token"], detail["osm"]
                check(old["id"] == detail["nearest_id"], r["address"])
                if field in {"name", "address"}:
                    check(token in old[field], r["address"])
                else:
                    p = point(old)
                    check(names[osm] == token and not geo[r["site"]].contains(p), r["address"])
                    if field == "road":
                        check(local(geo[osm], p).distance(p) < 30
                              and local(geo[r["site"]], p).distance(p) > 500, r["address"])
                    else:
                        check(field == "mall" and geo[osm].contains(p)
                              and geo[osm].disjoint(geo[r["site"]]), r["address"])
                check(.25 < km(d) <= 1 and r["road"] and norm(r["address"]) not in norm(old["address"]),
                      r["address"])
            else:
                check(km(d) > 1, r["address"])
        eligible = [r for r in batch if r["decision"] != "hold"]
        found = set()
        for i, j in cKDTree(xyz(eligible)).query_pairs(1.001):
            a, b = eligible[i], eligible[j]
            check(km(math.dist(*xyz([a, b]))) > .24, a["address"])
            found.add(frozenset((a["address"], b["address"])))
            if a["site"] and b["site"] and a["site"] == b["site"]:
                check(a["building"] != b["building"], a["address"])
        expected = [("西安路99A号", "西安路139号")] if brand == "mcd" else [
            ("瓦溪服务区东侧", "瓦溪服务区西侧"), ("雅瑶服务区东区", "雅瑶服务区西区"),
            ("沙田服务区北区", "沙田服务区南区")]
        check(found == set(map(frozenset, expected)), "Changed neighbouring pairs " + brand)


def relocation_budget(rows, geo):
    # The straight coordinate segment to a point of the polygon never drops below
    # its minimum latitude. Its spherical length bounds the geodesic from above.
    budget = Counter()
    for r in rows:
        if r["source"] != "osm":
            continue
        g, p = geo[r["source_id"]], point(r)
        minimum = min(p.y, g.bounds[1])
        check(minimum > 0 and g.bounds[2] - g.bounds[0] < 1, "Expected small northern footprint")
        east = math.cos(math.radians(minimum))
        radius = max(math.hypot(east * (x - p.x), y - p.y)
                     for x, y in g.convex_hull.exterior.coords)
        # One spare metre per footprint on top of upward metre rounding.
        budget[r["brand"]] += math.ceil(1000 * R * math.radians(radius)) + 1
    check(budget == {"mcd": 2411, "kfc": 289}, "Changed geometric sensitivity budget")
    print("If each proxy stays in its footprint, route-length changes in metres are bounded by",
          {brand: 2 * radius for brand, radius in budget.items()}, "both", 2 * sum(budget.values()))


def run(table, directory):
    entries = list(read(HERE / "review.csv"))
    geometry = list(read(HERE / "geometry.csv"))
    geo = {g["osm"]: from_wkt(g["wkt"]) for g in geometry}
    names = {g["osm"]: g["name"] for g in geometry}
    kinds = {g["osm"]: g["kind"] for g in geometry}
    check(len(geometry) == len(geo) and all(g.is_valid and not g.is_empty for g in geo.values()),
          "Duplicated or invalid OSM geometry")
    adjacent = list(read(HERE / "neighbours.csv"))
    used = {r[k] for r in entries for k in ("site", "building", "road") if r[k]}
    check(set(geo) == used | {r["osm"] for r in adjacent if r["osm"]},
          "OSM reference set")
    source_keys = {(r["source"], r["source_id"]) for r in entries}
    check(len(source_keys) == len(entries), "Repeated source")
    selected = {r["review_id"] for r in entries if r["review_id"]}
    previous = {r["id"]: r for r in read(DATA / "review.csv.gz") if r["id"] in selected}
    lineage = {(r["source"], r["source_id"]): r for r in read(DATA / "lineage.csv.gz")
               if (r["source"], r["source_id"]) in source_keys}
    raw = {(r["source"], r["source_id"]): r for r in read(DATA / "inputs/world.csv.gz")
           if (r["source"], r["source_id"]) in source_keys}
    regional = {s["id"]: s for s in read(HERE.parent / "regional/cn-kfc.csv")}
    cities = {r["city"]: r for r in read(HERE.parent / "cn/disclosures.csv")}
    for col in ("review_id", "gift_row", "notice_name_sha256", "regional_id"):
        values = [r[col] for r in entries if r[col]]
        check(len(values) == len(set(values)), "Duplicate " + col)
    for r in entries:
        msg = r["address"]
        check(r["country"] == "CN" and r["brand"] in {"mcd", "kfc"}
              and r["url"].startswith("https://") and r["decision"] in CHOICES, msg)
        verify_geo(r, geo, names, kinds)
        if r["source"] != "osm":
            key = (r["source"], r["source_id"])
            old = previous[r["review_id"]]
            check(old["country"] == "CN" and old["reason"] == r["reason"]
                  and lineage[key]["id"] == old["id"]
                  and all(r[k] == old[k] == raw[key][k] for k in ("brand", "lat", "lon")), msg)
            if r["road"]:
                check(norm(msg) in norm(old["address"]), msg)
        if r["brand"] == "mcd":
            verify_mcd(r, names, table, directory, cities)
        elif r["regional_id"]:
            cell = regional[r["regional_id"]]
            limit = km(math.dist(*xyz([r, cell])))
            check(limit < 1.5 and cell["decision"] in {"restaurant_name", "review"}, msg)
            if r["match"]:
                check(r["match"] in cell["name"] and r["match"] in names[r["site"]], msg)
            else:
                check(r["decision"] == "service_building" and
                      cell["name"].split("服务区")[0] in msg, msg)
        else:
            check(r["address"].startswith(("瓦溪服务区", "嵊州服务区")), msg)
    nearest(entries, geo, names, adjacent)
    relocation_budget(entries, geo)
    print("Checked", len(entries), "reviews and", len(geometry), "OSM features")
    for choice, n in sorted(Counter((r["decision"], r["brand"]) for r in entries).items()):
        print(*choice, n)
    print("Brand source checks:", "gift table" if table else "no gift fetch",
          "and notice pages" if directory else "without notice cache")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--notice-cache", type=Path, help="Read the SHA-256 page cache from sources/cn/disclosures.py")
    cli.add_argument("--gift", action="store_true", help="Recheck the historical brand table online")
    cli.add_argument("--osm", action="store_true", help="Compare stored OSM features with QLever online")
    args = cli.parse_args()
    if args.osm:
        verify_map(read(HERE / "geometry.csv"))
    run(gift_table() if args.gift else None, public.Directory(args.notice_cache, False) if args.notice_cache else None)
