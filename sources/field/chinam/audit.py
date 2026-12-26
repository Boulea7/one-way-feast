"""Offline provenance, separation and geometry checks. Optional source comparisons use local files."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys

from scipy.spatial import cKDTree
from shapely import LineString, from_wkt

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("FEAST_ROOT", HERE.parents[2]))
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT))
from sources.cn import audit as gift, disclosures as public
from sources.cnroad.audit import accepted_name_hashes, check, km, local, norm, point, read, xyz

CAMPAIGN = "2beb033f151140c2eb3f88be957756ea463fb4433d58484b6cac0110937cf1d0"
NEIGHBOUR = "fe5c9745c484597898cfa4914540d288f235deb17ebd2607b4b95698a0ce0330"


def digest(data):
    return public.sha(json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def table(path, expected, count):
    parsed = gift.Table()
    parsed.feed(path.read_text(encoding="utf-8-sig"))
    rows = parsed.rows
    check(len(rows) == count + 1 and digest(rows[1:]) == expected, str(path))
    return rows


def has_key(r, prefix, text):
    n = int(r[prefix + "_key_length"])
    target = r[prefix + "_key_digest"]
    if n == 0:
        return prefix == "raw" and not target and r["campaign_row"] in {"1811", "995"}
    s = norm(text)
    return n >= 3 and any(public.sha(s[i:i+n]) == target for i in range(len(s)-n+1))


def notices(path, cityrows):
    pages, counts = {}, Counter()
    cache = public.Directory(path, False)
    check(set(cache.get()["cities"]) == cityrows.keys(), "Notice cities")
    for city, item in cityrows.items():
        rows = []
        for pg in range(1, int(item["pages"]) + 1):
            page = cache.get(city, pg)
            check(page["last"] == int(item["pages"]), city)
            pages[city, pg] = page["rows"]
            rows.extend(page["rows"])
            counts.update(row[0] for row in page["rows"])
        check(digest(rows) == item["digest"], city)
    check((len(pages), len(counts), sum(counts.values())) == (1039, 8619, 8620), "Directory size")
    check(pages["深圳市", 1][9][0] == NEIGHBOUR, "Honghu")
    return pages, counts


def verify_source(r, cities, cache, first, second):
    city, pg, no = r["city"], int(r["notice_page"]), int(r["notice_row"])
    code, j = r["notice_name_sha256"], int(r["campaign_row"])
    check(re.fullmatch("[a-f0-9]{64}", code) and 1 <= no <= 10 and pg >= 1
          and (pg-1)*10 + no <= int(cities[city]["rows"])
          and public.url(city, pg) == r["url"], city)
    if cache:
        pages, counts = cache
        check(pages[city, pg][no-1][0] == code and counts[code] == 1, r["review_id"])
    i = int(r["gift_row"] or 0)
    check(1 <= j <= 5084 and 0 <= i <= 4736, city)
    check((not i) == (j in {3198, 3457, 4074}), city)
    aligned = False
    for rows, index in ((first, i), (second, j)):
        if not rows or not index:
            continue
        title, address = rows[index]
        check(has_key(r, "history", title + " " + address), f"Address fragment {j}")
        aligned |= code in accepted_name_hashes(title)
        if j == 1557:
            check([k for k, row in enumerate(rows) if "天润广场" in "".join(row)] == [index], city)
        if j == 953:
            check("人民大道南34号湛江大厦" in address and code == public.sha("麦当劳湛江市湛江大厦餐厅"), city)
    if second and j != 953:
        check(code in accepted_name_hashes(second[j][0]), f"Campaign name {j}")
    if first and second and j != 953:
        check(aligned, city)
    if j == 932 and second:
        title, addr = second[936]
        check(NEIGHBOUR in accepted_name_hashes(title) and "洪湖花园" in addr and code != NEIGHBOUR, city)


def verify_osm(path, features):
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    items = {item["type"] + "/" + str(item["id"]): item for item in snapshot["elements"]}
    for key, row in features.items():
        item = items[key]
        shape = LineString([(p["lon"], p["lat"]) for p in item["geometry"]])
        want = from_wkt(row["wkt"])
        outline = want.exterior if want.geom_type == "Polygon" else want
        check(item["tags"]["name"] == row["name"] and outline.hausdorff_distance(shape) < 2e-7, key)


def audit():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("gift", "campaign", "notices", "overpass"):
        cli.add_argument("--" + arg, type=Path)
    args = cli.parse_args()
    rows = list(read(HERE / "review.csv"))
    chosen = [r for r in rows if r["decision"] == "propose"]
    check(Counter(r["decision"] for r in rows) == {"propose": 29, "hold": 5}, "Counts")
    for key in ("review_id", "source_id", "notice_name_sha256", "campaign_row", "gift_row"):
        values = [r[key] for r in rows if r[key]]
        check(len(set(values)) == len(values), key)
    ids = {r["review_id"] for r in rows}
    sources = {(r["source"], r["source_id"]) for r in rows}
    for r in read(ROOT / "sources/cnroad/review.csv"):
        if r["brand"] == "mcd":
            check(r["review_id"] not in ids and not any(
                r["notice_name_sha256"] == x["notice_name_sha256"]
                or (r["gift_row"] and r["gift_row"] == x["gift_row"]) for x in rows), r["review_id"])
    old = {r["id"]: r for r in read(DATA / "review.csv.gz") if r["id"] in ids}
    # Freeze the four-market seed even after merging later admissions.
    prior = [r for r in read(DATA/"records/review.csv")
             if r["directory"] in ("cnroad","india","vietnam","colombia")]
    first = {r["id"] for r in prior}
    check(len(first)==140, "Prior package")
    baseline = []
    for name in ("stores.csv", "updates/extra.csv", "records/extra.csv"):
        for r in read(DATA / name):
            if name == "records/extra.csv" and r["id"] not in first:
                continue
            if r["brand"] == "mcd":
                check((r.get("source"), r.get("source_id")) not in sources, r["id"])
                baseline.append(r)
    check(len(baseline) == 41789, "Expected the 65843+35+140 baseline")
    check(not ids.intersection(r["review_id"] for r in prior), "Prior additions")
    tree = cKDTree(xyz(baseline))
    source_key = lambda r: (r["source"], r["source_id"])
    raw = {source_key(r): r for r in read(DATA / "inputs/world.csv.gz") if source_key(r) in sources}
    links = {source_key(r): r for r in read(DATA / "lineage.csv.gz") if source_key(r) in sources}
    features = {r["osm"]: r for r in read(HERE / "geometry.csv")}
    check(len(features) == 53, "Map features")
    if args.overpass:
        verify_osm(args.overpass, features)
    cities = {r["city"]: r for r in read(ROOT / "sources/cn/disclosures.csv")}
    cache = notices(args.notices, cities) if args.notices else None
    first = second = None
    if args.gift:
        expected = json.loads((ROOT / "sources/cn/summary.json").read_text(encoding="utf-8"))[0]
        first = table(args.gift, expected["table_sha256"], 4736)
    if args.campaign:
        second = table(args.campaign, CAMPAIGN, 5084)
    for r in rows:
        ident = r["review_id"]
        original, link = raw[source_key(r)], links[source_key(r)]
        check(r["brand"] == "mcd" and r["source"] == "fsq" and r["country"] == "CN", ident)
        check(link["id"] == ident and float(link["offset_m"]) == 0
              and r["reason"] == old[ident]["reason"] == link["disposition"], ident)
        check(all(r[k] == original[k] == old[ident][k] for k in ("brand", "country", "lat", "lon")), ident)
        check(has_key(r, "raw", " ".join(original[k] for k in ("name", "address", "city"))), ident)
        chord, ix = tree.query(xyz([r])[0])
        near = baseline[ix]
        check(near["id"] == r["nearest_id"] and f"{km(chord):.4f}" == r["nearest_km"], ident)
        if km(chord) < 1:
            check(r["campaign_row"] == "932" and km(chord) > .995 and "洪湖花园" in near["address"]
                  and from_wkt(features["way/1271100707"]["wkt"]).covers(point(near)), "Neighbour")
        if not r["osm"]:
            check(r["campaign_row"] == "1557" and original["city"] == "湛江市", ident)
        pt = point(r)
        for key in ("osm", "osm2"):
            if r[key]:
                shape = from_wkt(features[r[key]]["wkt"])
                gap = local(shape, pt).distance(pt)
                check(round(gap, 1) == float(r[key+"_m"]) and gap < (125 if key == "osm" else 190), ident)
        verify_source(r, cities, cache, first, second)
    coords = xyz(chosen)
    minimum = km(cKDTree(coords).query(coords, 2)[0][:, 1].min())
    check(minimum > 3.77, "Review pairs")
    print(f"29 proposals, 5 holds, 53 features, minimum peer gap {minimum:.4f} km")
    print("Extra local source checks:", ", ".join(k for k, v in vars(args).items() if v) or "none")


if __name__ == "__main__":
    audit()
