"""Cross-check a manually reviewed Brazilian KFC shortlist against frozen inputs."""

import argparse
import csv
import gzip
import io
import math
from collections import Counter, defaultdict
from pathlib import Path

from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
BRAND = "https://www.infokfc.com/regulamento"
SIZES = {"digital1": 68, "digital2": 145, "tuesday29": 14, "tuesday19": 220, "coupons": 253}
JOCKEY = "k-33b9cf80de84b"
CONFLICT = "k-53f5981401e47"
FIELDS = (
    "decision review_id brand lat lon country city address name url note source source_id "
    "mall floor_or_unit state brand_url brand_list item osm_url inside mall_distance_m "
    "nearest_id nearest_km reason evidence"
).split()


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def distance(a, b):
    x1, y1, x2, y2 = map(math.radians, (a.x, a.y, b.x, b.y))
    h = math.sin((y2 - y1) / 2) ** 2
    h += math.cos(y1) * math.cos(y2) * math.sin((x2 - x1) / 2) ** 2
    return 12742.0176 * math.asin(math.sqrt(h))


def pt(r):
    return Point(float(r["lon"]), float(r["lat"]))


def checked(condition, message):
    if not condition:
        raise ValueError(message)


def shortlist(stores):
    malls = {m["osm_url"]: m for m in read(HERE / "malls.csv")}
    seen = set()
    for r in read(HERE / "candidates.csv"):
        key = r["osm_url"]
        checked(key not in seen and malls[key]["name"] == r["mall"], key)
        seen.add(key)
        checked(1 <= int(r["item"]) <= SIZES[r["brand_list"]], key)
        checked((r["evidence"] == "brand_only" and not r["mall_url"])
                or r["mall_url"].startswith("https://"), key)
        g = from_wkt(malls[key]["wkt"])
        checked(g.is_valid and g.geom_type == "Polygon", key)
        p = g.centroid if g.covers(g.centroid) else g.representative_point()
        center = Point(float(r["mall_lon"]), float(r["mall_lat"]))
        checked(distance(p, center) < 0.0001 and g.covers(center), key)
        gap = min(distance(center, x) for x in stores.values())
        checked(gap > 2 and f"{gap:.2f}" == r["nearest_br_kfc_km"], key)
        yield r, g, center
    checked(seen == set(malls), "Missing mall")


def generate():
    stores = {}
    totals = Counter()
    for r in read(DATA / "stores.csv"):
        if r["country"] == "BR":
            totals[r["brand"]] += 1
            if r["brand"] == "kfc":
                stores[r["id"]] = pt(r)
    for market in read(DATA / "markets.csv"):
        if market["country"] == "BR":
            n = totals[market["brand"]]
            checked(n == int(market["snapshot"]), market)
            checked(n - int(market["benchmark"]) == int(market["difference"]), market)
    review = {r["id"]: r for r in read(DATA / "review.csv.gz")
              if r["country"] == "BR" and r["brand"] == "kfc"}
    anchors = defaultdict(list)
    for r in read(DATA / "lineage.csv.gz"):
        if r["id"] in review and float(r["offset_m"]) == 0:
            anchors[r["id"]].append((r["source"], r["source_id"]))
    results = []
    approved = {}
    points = {key: pt(r) for key, r in review.items()}
    for m, g, center in shortlist(stores):
        hits = {key for key, p in points.items() if g.covers(p)}
        for key, point in points.items():
            offset = distance(center, point)
            if offset > 0.5 and key not in hits:
                continue
            r = review[key]
            nearest, store_id = min((distance(point, x), i) for i, x in stores.items())
            source, source_id = min(anchors[key])
            verified = m["evidence"] == "directory"
            if key not in hits:
                note = "原点在商场边界外，暂不采用。"
            elif not verified:
                note = "品牌有记录，尚缺商场门店目录佐证。"
            elif len(hits) > 1 and not (
                hits == {JOCKEY, CONFLICT} and key == JOCKEY
                and r["address"] == "Rua Konrad Adenauer 370"
            ):
                note = "同一商场有多点，门牌未获核实。"
            elif nearest <= 2:
                note = "距底表最近肯德基不足或等于 2 公里，暂不采用。"
            else:
                checked(key not in approved and key not in stores, key)
                checked(all(distance(point, p) > 0.5 for p in approved.values()), key)
                approved[key] = point
                detail = "，原门牌 370 吻合，商场列 L2，同场只取一条" if key == JOCKEY else ""
                note = f"肯德基活动名单与商场目录相符{detail}，原餐厅点在商场内，未核到店门。"
            results.append(dict(
                decision="propose" if key in approved else "hold",
                review_id=key, brand="kfc", country="BR", lat=r["lat"], lon=r["lon"],
                city=m["city"], address=r["address"] or m["mall"],
                name="KFC · " + m["mall"], url=m["mall_url"] or BRAND, note=note,
                source=source, source_id=source_id, brand_url=BRAND,
                inside=int(key in hits), mall_distance_m=round(offset * 1000),
                nearest_id=store_id, nearest_km=f"{nearest:.3f}", reason=r["reason"],
                **{k: m[k] for k in ("mall", "floor_or_unit", "state", "brand_list",
                                      "item", "osm_url", "evidence")},
            ))
    checked(len(results) == len({x["review_id"] for x in results}), "Repeated review row")
    checked(len(approved) == 23, f"Unexpected proposals: {len(approved)}")
    pending = {(r["source"], r["source_id"]): r for r in results}
    checked(len(pending) == len(results), "Repeated raw source ID")
    for raw in read(DATA / "inputs" / "world.csv.gz"):
        row = pending.pop((raw["source"], raw["source_id"]), None)
        if row:
            checked(all(row[k] == raw[k] for k in ("lat", "lon", "brand")), row)
    checked(not pending, "Missing raw source IDs")
    return sorted(results, key=lambda x: (x["decision"] != "propose", -float(x["nearest_km"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write a new CSV instead of comparing")
    args = parser.parse_args()
    rows = generate()
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    payload = buf.getvalue().encode()
    if args.output:
        with args.output.open("xb") as dest:
            dest.write(payload)
    else:
        checked(payload == (HERE / "review.csv").read_bytes(), "review.csv mismatch")
    print(dict(Counter(x["decision"] for x in rows)))
