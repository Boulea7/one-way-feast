"""Rebuild the highway review from local evidence, without network requests."""
import argparse
import csv
import io
import json
import math
from pathlib import Path
import sys

from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cnroad.audit import accepted_name_hashes, check, point, read
from sources.field.chinam.audit import CAMPAIGN, notices, table

COLUMNS = ("decision review_id brand lat lon country city address name url note source source_id "
           "basis nearest_id nearest_km precision radius_m reason site_id building_id road_id "
           "second_url directory_id licence coarse_km input_id input_km gift_row campaign_row "
           "notice_page notice_row notice_name_sha256").split()


def distance(a, b):
    x, y = map(math.radians, a)
    u, v = map(math.radians, b)
    h = math.sin((y-v)/2)**2 + math.cos(y)*math.cos(v)*math.sin((x-u)/2)**2
    return 12742.0176 * math.asin(math.sqrt(min(h, 1)))


def coordinates(r):
    return float(r["lon"]), float(r["lat"])


def near(row, others):
    pt = coordinates(row)
    return min((distance(pt, coordinates(q)), q.get("id") or q["source"]+"/"+q["source_id"])
               for q in others if q["brand"] == row["brand"])


def matches_side(site, road):
    # A point to the right of the directed carriageway has negative cross product.
    p = site.centroid
    s = road.project(p)
    a = road.interpolate(max(0, s-.00005))
    b = road.interpolate(s+.00005)
    return (b.x-a.x)*(p.y-a.y) < (b.y-a.y)*(p.x-a.x) and p.distance(road) < .002


def check_notices(rows, options):
    cities = {r["city"]: r for r in read(ROOT/"sources/cn/disclosures.csv")}
    pages = notices(options.notices, cities) if options.notices else None
    history = []
    if options.gift:
        expected = json.loads((ROOT/"sources/cn/summary.json").read_text(encoding="utf-8"))[0]
        history.append(("gift_row", table(options.gift, expected["table_sha256"], 4736)))
    if options.campaign:
        history.append(("campaign_row", table(options.campaign, CAMPAIGN, 5084)))
    for r in rows:
        if r["brand"] != "mcd":
            continue
        city, pg, no = r["city"], int(r["notice_page"]), int(r["notice_row"])
        key = r["notice_name_sha256"]
        check(r["url"] == cities[city]["url"] + f"&page={pg}" and len(key) == 64, city)
        if pages:
            check(pages[0][city, pg][no-1][0] == key and pages[1][key] == 1, city)
        for col, material in history:
            name, address = material[int(r[col])]
            landmark = "黄江服务区往深" if city == "东莞市" else "新桥服务区北"
            check(landmark in name and landmark[:5] in address and key in accepted_name_hashes(name), city)


def rebuild(options):
    rows = list(read(HERE/"evidence.csv"))
    check_notices(rows, options)
    geo = {r["source_id"]: r for r in read(HERE/"geometry.csv")}
    shapes = {k: from_wkt(r["wkt"]) for k, r in geo.items()}
    check(all(g.is_valid for g in shapes.values()), "invalid geometry")
    regional = {r["id"]: r for r in read(ROOT/"sources/regional/cn-kfc.csv")}
    old = [r for f in ("stores.csv", "updates/extra.csv", "records/extra.csv")
           for r in read(options.data/f)]
    check(len(old) == len({r["id"] for r in old}) == 66203, "expected v1.2.0")
    raw = [r for r in read(options.data/"inputs/world.csv.gz")
           if 15 < float(r["lat"]) < 56 and 71 < float(r["lon"]) < 139]
    malls = list(read(ROOT/"sources/cnmalls/review.csv"))
    if options.study:
        study = list(read(options.study))
        check(len(study) == 8, "second mall study")
        malls.extend(study)
    for r in rows:
        site, bid, road = r["site_id"], r["building_id"], r["road_id"]
        area = shapes[site]
        address = r["address"].replace("大足石刻", "大足")
        check(geo[site]["kind"] == "site" and geo[site]["name"] in address, site)
        if road:
            check(geo[road]["kind"] == "road" and matches_side(area, shapes[road]), road)
        if bid:
            check(geo[bid]["kind"] == "building", bid)
            section = shapes[bid].intersection(area)
            check(section.area > (.40 if r["licence"] else .95) * shapes[bid].area, bid)
            shape = section if r["licence"] else shapes[bid]
        else:
            shape = area
        brand = "肯德基" if r["brand"] == "kfc" else "麦当劳"
        r.update(source="osm", source_id=site if r["licence"] else bid or site, country="CN",
                 precision="building" if bid else "block", name=brand+" · "+r["address"],
                 lon=f"{shape.centroid.x:.7f}", lat=f"{shape.centroid.y:.7f}")
        check(shape.contains(point(r)) and area.contains(point(r)), site)
        radius = max(distance(coordinates(r), p) for p in shape.exterior.coords)*1000
        check(radius < 200, site)
        r["radius_m"] = f"{radius:.1f}"
        code = r["directory_id"]
        if code:
            check("kfc-"+code+"?" in r["url"]+r["second_url"], code)
        if code == "JYM008":
            check(site == "way/961231617", "east side")
        elif code:
            ref = regional[code]
            coarse = distance(coordinates(r), coordinates(ref))
            check(geo[site]["name"] in ref["name"] and ref["decision"] != "excluded"
                  and coarse < 1.5, code)
            r["coarse_km"] = f"{coarse:.6f}"
        km, key = near(r, old)
        raw_km, raw_key = near(r, raw)
        check(km > 1 and near(r, malls)[0] > 1, site)
        if raw_km <= 1:
            # The two known McDonald's candidates are outside the respective selected side.
            check(r["brand"] == "mcd", site)
            for q in raw:
                if q["brand"] == "mcd" and distance(coordinates(r), coordinates(q)) <= 1:
                    check(not area.covers(point(q)), site)
        r.update(nearest_id=key, nearest_km=f"{km:.6f}", input_id=raw_key, input_km=f"{raw_km:.6f}")
    camera = Point(116.120511, 26.175858)
    check(shapes["way/961231617"].contains(camera) and not shapes["way/961231618"].covers(camera),
          "Ningdu photo")
    check([r["site_id"] for r in rows if r["decision"] == "hold"] == ["way/961231618"], "west")
    proposed = [r for r in rows if r["decision"] == "propose"]
    check(len(rows) == len({r["review_id"] for r in rows}) == 16 and len(proposed) == 15, "count")
    check(len({r["source_id"] for r in rows}) == len(rows), "source IDs")
    codes = [r["directory_id"] for r in proposed if r["brand"] == "kfc"]
    check(len(codes) == len(set(codes)) == 13 and all(codes), "KFC IDs")
    check(sum(r["precision"] == "building" for r in proposed) == 10, "buildings")
    check(all(r["url"].startswith("https://") and r["second_url"].startswith("https://")
              for r in proposed), "source links")
    for i, r in enumerate(proposed):
        for q in proposed[:i]:
            d = distance(coordinates(r), coordinates(q))
            if d < 1:
                check(r["directory_id"] != q["directory_id"] and r["road_id"] != q["road_id"]
                      and shapes[r["site_id"]].intersection(shapes[q["site_id"]]).area == 0,
                      "ambiguous pair")
                if d < .1:
                    check(r["licence"] and q["licence"] and r["licence"] != q["licence"], "Puli")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT/"data")
    for name in ("study", "notices", "gift", "campaign"):
        parser.add_argument("--"+name, type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    output = io.StringIO()
    writer = csv.DictWriter(output, COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rebuild(args))
    result = output.getvalue().encode("utf-8")
    path = HERE/"review.csv"
    if args.write:
        path.write_bytes(result)
    check(path.read_bytes() == result, "review.csv mismatch")
    print("Highway review OK: 13 KFC, 2 McDonald's, 1 hold")


if __name__ == "__main__":
    main()
