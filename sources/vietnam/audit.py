"""Verify Vietnam KFC review decisions, geometry and frozen restaurant records."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
import gzip
import io
from itertools import combinations
import math
from pathlib import Path

from shapely import Point, from_wkt
from shapely.affinity import scale

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
R = 6371.0088
JOBS = "https://tuyendung.kfcvietnam.com.vn/danh-sach-tuyen-dung/"
FIELDS = ("decision review_id brand lat lon country city address name url note source source_id "
          "job_code published also evidence osm_url osm_name osm_gap_m nearest_id nearest_km reason").split()


def rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf8", newline="") as f:
        yield from csv.DictReader(f)


def check(test, message):
    if not test:
        raise ValueError(message)


def km(a, b):
    y, z = math.radians(float(a["lat"])), math.radians(float(b["lat"]))
    x = math.radians(float(a["lon"]) - float(b["lon"]))
    h = math.sin((y-z)/2)**2 + math.cos(y)*math.cos(z)*math.sin(x/2)**2
    return 2*R*math.asin(math.sqrt(min(h, 1.)))


def geometry(m, r):
    k = m["evidence"]
    key = r["id"]
    if not m["shape"]:
        check(k == "hold" and not (m["osm_url"] or m["osm_name"]), key)
        return "", m["note"]
    check(m["osm_url"].startswith("https://www.openstreetmap.org/way/") and m["osm_name"], key)
    p = Point(float(r["lon"]), float(r["lat"]))
    g = from_wkt(m["shape"])
    check(g.is_valid and not g.is_empty, key)
    # Local equirectangular coordinates at the reference point's latitude.
    gap = 1000*R*math.pi/180 * p.distance(scale(g, xfact=math.cos(math.radians(p.y)), origin=p))
    if k == "street":
        check(g.geom_type == "LineString" and gap <= 50, key)
        site = f"原餐厅点距同名街道中心线约 {round(gap)} 米"
    elif k == "inside":
        check(g.geom_type == "Polygon" and g.contains(p), key)
        site = "原餐厅点在对应商场面内"
    elif k == "near":
        check(g.geom_type == "Polygon" and 0 < gap <= 10, key)
        site = f"原餐厅点在对应商场面外约 {round(gap)} 米"
    else:
        check(k == "hold" and m["note"], key)
        return f"{gap:.1f}", m["note"]
    extra = "及同奈省食品安全许可" if "syt.dongnai.gov.vn/" in m["also"] else ""
    return f"{gap:.1f}", f"肯德基越南招聘{extra}与店址相符，{site}，未核实入口。"


def generate():
    base = [r for r in rows(DATA / "stores.csv") if r["brand"] == "kfc"]
    review = {r["id"]: r for r in rows(DATA / "review.csv.gz")
              if r["country"] == "VN" and r["brand"] == "kfc"}
    market, = (r for r in rows(DATA / "markets.csv") if r["country"] == "VN" and r["brand"] == "kfc")
    check(sum(r["country"] == "VN" for r in base) == int(market["snapshot"]) == 193, "Base count")
    check(market["benchmark"] == "260" and len(review) == 181, "Review population")
    anchors = defaultdict(list)
    for item in rows(DATA / "lineage.csv.gz"):
        if item["id"] in review and float(item["offset_m"]) == 0:
            anchors[item["id"]].append((item["source"], item["source_id"]))
    results = []
    for m in rows(HERE / "evidence.csv"):
        key = m["review_id"]
        r = review[key]
        check(m["url"].startswith(JOBS + m["job_code"]), key)
        check(date(2026, 1, 1) <= date.fromisoformat(m["published"]) <= date(2026, 12, 26), key)
        gap, note = geometry(m, r)
        nearest, neighbor = min((km(r, b), b["id"]) for b in base)
        status = "hold" if m["evidence"] == "hold" else ("propose" if nearest > 1 else "close")
        check(note and nearest > .75, key)
        source, source_id = min(anchors[key])
        check(source in ("fsq", "overture"), key)
        results.append(dict(decision=status, source=source, source_id=source_id,
                            nearest_id=neighbor, nearest_km=f"{nearest:.3f}", osm_gap_m=gap, note=note,
                            **{k: r[k] for k in ("lat", "lon", "country", "brand", "reason")},
                            **{k: m[k] for k in ("review_id", "city", "address", "name", "url", "job_code",
                                                 "published", "also", "evidence", "osm_url", "osm_name")}))
    check(Counter(r["decision"] for r in results) == {"propose": 25, "close": 6, "hold": 9}, "Counts")
    for field in ("review_id", "url", "job_code"):
        check(len({r[field] for r in results}) == len(results), "Duplicate " + field)
    eligible = [r for r in results if r["decision"] != "hold"]
    check(all(km(a, b) > 2.5 for a, b in combinations(eligible, 2)), "Possible duplicate")
    pending = {(r["source"], r["source_id"]): r for r in results}
    check(len(pending) == len(results), "Non-unique source IDs")
    for point in rows(DATA / "inputs/world.csv.gz"):
        entry = pending.pop((point["source"], point["source_id"]), None)
        if entry:
            check(all(entry[k] == point[k] for k in ("lat", "lon", "country", "brand")), entry["review_id"])
    check(not pending, "Missing raw point")
    return sorted(results, key=lambda r: (r["decision"] == "hold", -float(r["nearest_km"])))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, help="Write a new review CSV instead of comparing")
    args = ap.parse_args()
    result = generate()
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(result)
    payload = buf.getvalue().encode("utf-8")
    if args.output:
        args.output.write_bytes(payload)
    else:
        check((HERE / "review.csv").read_bytes() == payload, "review.csv differs")
    print("Vietnam KFC", dict(Counter(r["decision"] for r in result)))
