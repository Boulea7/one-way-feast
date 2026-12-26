"""Rebuild the 43 selected building cases offline. Source checks only read supplied files."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re
import sys

from scipy.spatial import cKDTree
from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures as public
from sources.cnroad.audit import accepted_name_hashes, check, km, local, norm, point, read, xyz
from sources.field.chinam.audit import CAMPAIGN, notices, table

SOURCES = HERE.parent
NOTICE_FIELDS = "gift_row campaign_row notice_page notice_row notice_name_sha256".split()
HOLD = {"JHC001", "QG1268", "ZG1148", "STU021"}


def unique(rows, field):
    index = {}
    for r in rows:
        key = r[field]
        check(key and key not in index, "Duplicate or empty " + field + ": " + key)
        index[key] = r
    return index


def branch(name):
    return re.sub(r"肯德基|kfc|餐厅", "", norm(name)).removesuffix("店")


def kfc(r, name, regional, pt):
    key = r["regional_id"]
    item = regional[key]
    check(r["match"] == "branch" and not any(r[f] for f in NOTICE_FIELDS), key)
    check(item["decision"] == "restaurant_name" and branch(item["name"]) == norm(name), key)
    check("crs_unknown" in item["flags"] and "coarse" in item["flags"], key)
    # This is only a numerical discrepancy, not a geodetic conversion.
    a, b = xyz([pt, item])
    delta = km(float(((a-b)**2).sum()**0.5))
    check(delta <= 1.2, key)
    check((r["decision"] == "hold") == (delta > 1 or key in HOLD), key)
    check(not r["extra_url"] or r["extra_url"].startswith("https://"), key)
    return {
        "basis": "BizLocationDB · " + key,
        "evidence": "目录分店名与地图地标同名，粗格仅供筛查。" + r["detail"],
        "url": r["extra_url"] or item["source"],
        "coarse_km": f"{delta:.6f}", "directory_city": item["city"],
    }


def mcd(r, name, cities, pages, tables):
    city, pg, i = r["city"], int(r["notice_page"]), int(r["notice_row"])
    code = r["notice_name_sha256"]
    check(not r["extra_url"] and re.fullmatch("[a-f0-9]{64}", code), name)
    check(1 <= pg <= int(cities[city]["pages"]) and 1 <= i <= 10
          and (pg-1)*10+i <= int(cities[city]["rows"]), city)
    if pages:
        by_page, counts = pages
        check(by_page[city, pg][i-1][0] == code and counts[code] == 1, city)
    labels = {"title": "店名", "address": "地址", "both": "店名及地址"}
    match = r["match"]
    check((r["decision"] == "hold") == (match == "title" or name == "阳光盛源"), name)
    for field, bound in [("gift_row", 4736), ("campaign_row", 5084)]:
        j = int(r[field])
        check(1 <= j <= bound, field)
        if field in tables:
            title, address = tables[field][j]
            check(code in accepted_name_hashes(title), name)
            actual = norm(name) in norm(title), norm(name) in norm(address)
            check(actual == (match in ("title", "both"), match in ("address", "both")), name)
    return {
        "basis": f"麦当劳公示 · {city} {pg}-{i}",
        "evidence": "两期历史" + labels[match] + "均含地标，店名对应公示。" + r["detail"],
        "url": public.url(city, pg), "coarse_km": "", "directory_city": "",
    }


def build(r, feature, regional, cities, pages, tables):
    osm, name = r["osm"], feature["name"]
    check(re.fullmatch("way/[0-9]+", osm) and len(norm(name)) >= 4, osm)
    check(r["decision"] in {"mall_building", "hold"} and r["city"].endswith("市"), osm)
    check(feature["kind"] in {"retail", "mall"}, osm)
    geom = from_wkt(feature["wkt"])
    check(geom.geom_type in {"Polygon", "MultiPolygon"} and geom.is_valid, osm)
    pt = dict(lat=f"{geom.centroid.y:.7f}", lon=f"{geom.centroid.x:.7f}")
    p = point(pt)
    radius = max(p.distance(Point(xy)) for xy in local(geom, p).convex_hull.exterior.coords)
    check(geom.contains(p) and radius <= 200, osm)
    if r["regional_id"]:
        brand, label = "kfc", "肯德基"
        info = kfc(r, name, regional, pt)
    else:
        brand, label = "mcd", "麦当劳"
        info = mcd(r, name, cities, pages, tables)
    info["evidence"] += "仅取商场面质心，未核实铺位。" if r["decision"] != "hold" else "暂缓。"
    return dict(decision=r["decision"], grade="C", id="add-" + public.sha(f"{brand}/osm/{osm}")[:13],
                review_id=f"cnmalls-{brand}-{osm.split('/')[1]}", brand=brand, **pt,
                country="CN", city=r["city"], address=name, name=label + " · " + name,
                source="osm", source_id=osm, precision="building", radius_m=f"{radius:.1f}",
                **info, note=info["evidence"], osm_url="https://www.openstreetmap.org/" + osm,
                **{f: r[f] for f in ["regional_id", *NOTICE_FIELDS, "match", "extra_url"]})


def distances(rows):
    ids = set(unique(rows, "id"))
    # Exclude this batch if it is subsequently incorporated in the record table.
    base = [s for path in ["stores.csv", "updates/extra.csv", "records/extra.csv"]
            for s in read(DATA / path) if s["country"] == "CN" and s["id"] not in ids]
    check(len(unique(base, "id")) == 6189, "Review baseline changed")
    raw = [s for s in read(DATA / "inputs/world.csv.gz")
           if 15 < float(s["lat"]) < 56 and 71 < float(s["lon"]) < 139]
    for brand in ("kfc", "mcd"):
        batch = [r for r in rows if r["brand"] == brand]
        pts = xyz(batch)
        gaps = cKDTree(pts).query(pts, k=2)[0][:, 1]
        check(min(gaps) > 1, "Close candidates")
        for src, prefix in [(base, "nearest"), (raw, "input")]:
            ref = [s for s in src if s["brand"] == brand]
            tree = cKDTree(xyz(ref))
            ds = tree.query(pts)[0]
            for r, pt, d in zip(batch, pts, ds):
                tied = tree.query_ball_point(pt, d + 1e-10)
                j = min(tied, key=lambda i: (ref[i]["id"] if prefix == "nearest"
                                              else ref[i]["source"] + "/" + ref[i]["source_id"]))
                s = ref[j]
                check(km(d) > 1, r["id"])
                r[prefix + "_id"] = s["id"] if prefix == "nearest" else s["source"] + "/" + s["source_id"]
                r[prefix + "_km"] = f"{km(d):.6f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("output", "gift", "campaign", "notices", "maps"):
        parser.add_argument("--" + opt, type=Path)
    args = parser.parse_args()
    tables = {}
    if args.gift:
        summary = json.loads((SOURCES / "cn/summary.json").read_text(encoding="utf-8"))[0]
        tables["gift_row"] = table(args.gift, summary["table_sha256"], 4736)
    if args.campaign:
        tables["campaign_row"] = table(args.campaign, CAMPAIGN, 5084)
    cities = unique(read(SOURCES / "cn/disclosures.csv"), "city")
    pages = notices(args.notices, cities) if args.notices else None
    regional = unique(read(SOURCES / "regional/cn-kfc.csv"), "id")
    cases = unique(read(HERE / "cases.csv"), "osm")
    features = unique(read(HERE / "geometry.csv"), "osm")
    if args.maps:
        for kind in ("mall", "retail"):
            found = set()
            names = Counter()
            for obj in read(args.maps / (kind + ".csv")):
                if not obj["coord"].startswith(("POLYGON", "MULTIPOLYGON")):
                    continue
                g = from_wkt(obj["coord"])
                if not g.contains(g.centroid):
                    continue
                names[norm(obj["name"])] += 1
                osm = obj["place"].removeprefix("https://www.openstreetmap.org/")
                if osm in features and features[osm]["kind"] == kind:
                    f = features[osm]
                    check(obj["name"] == f["name"] and g.equals_exact(from_wkt(f["wkt"]), 1e-9), osm)
                    found.add(osm)
            check(found == {k for k, f in features.items() if f["kind"] == kind}, kind)
            if kind == "mall":
                all_names = names
            else:
                all_names.update(names)
        check(all(all_names[norm(f["name"])] == 1 for f in features.values()), "Ambiguous map name")
    check(len(cases) == 43 and cases.keys() == features.keys(), "Geometry")
    check(len({norm(f["name"]) for f in features.values()}) == 43, "Repeated building")
    prior = {s["regional_id"] for path in ("cnroad", "field/chinak")
             for s in read(SOURCES / path / "review.csv") if s["regional_id"]}
    keys = unique((r for r in cases.values() if r["regional_id"]), "regional_id")
    check(len(keys) == 34 and not prior.intersection(keys), "Repeated regional ID")
    prev = {s["notice_name_sha256"] for path in ("cnroad", "field/chinam")
            for s in read(SOURCES / path / "review.csv") if s["notice_name_sha256"]}
    hashes = unique((r for r in cases.values() if not r["regional_id"]), "notice_name_sha256")
    check(len(hashes) == 9 and not prev.intersection(hashes), "Repeated disclosure")
    rows = [build(r, features[k], regional, cities, pages, tables) for k, r in cases.items()]
    unique(rows, "review_id")
    distances(rows)
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data = out.getvalue().encode("utf-8")
    if args.output:
        args.output.write_bytes(data)
    else:
        check(data == (HERE / "review.csv").read_bytes(), "Review differs")
    print(Counter((r["decision"], r["brand"]) for r in rows))


if __name__ == "__main__":
    main()
