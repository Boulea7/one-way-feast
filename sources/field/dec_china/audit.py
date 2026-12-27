"""Check the candidate IDs, original coordinates, streets and optionally brand snapshots."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import sys
from urllib.parse import quote

from shapely import LineString, Point, from_wkt

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("FEAST_ROOT", HERE.parents[2]))
sys.path.insert(0, str(ROOT))
from sources.cn import disclosures
from sources.cnroad.audit import accepted_name_hashes, check, local, norm, point, read
from sources.field.chinam.audit import CAMPAIGN, notices, table
from tools.verify import distance

OSM = "https://www.openstreetmap.org/"
CASES = [
    # Disposition, review ID, city, label, shared raw key, primary/secondary map features,
    # gift row, campaign row, notice page, notice index, local branch ref, province, judgment
    ("add", "m-9dac18ee972b7", "佛山市", "大良盈建", "清晖路1-3号盈建酒店",
     "way/675743908", "way/195061280", 979, 19, 1, 4, "", "",
     "原记录与两期地址同写清晖路和盈建酒店，地图标为盈建大厦。另有一个约150米外无门牌候选，未重复计入。"),
    ("add", "m-8d1368d04c93d", "天津市", "双街", "双街新家园55号楼",
     "way/475596065", "way/187504311", 4129, 2895, 3, 9, "", "",
     "原地址与两期资料都写双街新家园55号楼。地物为住宅区，附近双新大道也与历史地址相符。"),
    ("add", "m-e80cddf2a0c93", "南京市", "龙华路地铁站", "龙华路地铁站",
     "node/8044345398", "node/8044345418", 2804, 3263, 5, 6, "", "",
     "原地址和两期活动均指龙华路地铁站02商铺，原点靠近2号口。铺号与出口号分开核对，未确认是否在付费区。"),
    ("hold", "m-5aab61168297f", "杭州市", "四季青", "杭海路96号",
     "way/1249881376", "", 4417, 3763, 1, 7, "", "",
     "街道与门牌相符，但只核到道路，附近另有两处无门牌旧点，暂不采纳。"),
    ("add", "k-4402ff8e5fc27", "重庆市", "南坪上海城", "南坪西路58号",
     "way/412488888", "", "", "", "", "", "CHQ370", "cq",
     "原址和价目页均写南坪西路58号上海城，原点在购物中心内。近邻旧站在江南大道。未核实商场改造后的实际铺位。"),
    ("add", "k-1ff2a561ffdfe", "上海市", "仲盛世界商城", "都市路5001号",
     "way/163702018", "", "", "", "", "", "SHA282", "sh",
     "原址和价目页都指都市路5001号仲盛地下商铺，点在商场轮廓外十余米。最近旧站另在莘东路。"),
    ("add", "k-99da4714956f3", "沈阳市", "星摩尔", "北二中路6号",
     "way/368465535", "", "", "", "", "", "SHY053", "ln",
     "原址和价目页门牌均为北二中路6号。价目页列星摩尔，坐标在该购物中心内。近邻旧站在建筑外。"),
    ("hold", "k-807455ffeba4c", "杭州市", "西溪印象城", "西溪印象城",
     "way/551445623", "", "", "", "", "", "HZ1013", "zj",
     "同一商场还有无门牌候选，目录名称可能指超市内柜台。未能确认餐厅形式，暂不采纳。")
]


def geometry():
    malls = {r["place"][len(OSM):]: from_wkt(r["coord"]) for r in read(HERE/"malls.csv")}
    for e in json.loads((HERE/"osm.json").read_text())["elements"]:
        key = e["type"] + "/" + str(e["id"])
        if e["type"] == "node":
            malls[key] = Point(e["lon"], e["lat"])
        else:
            malls[key] = LineString([(v["lon"], v["lat"]) for v in e["geometry"]])
    return malls


def verify_notices(args, records):
    cities = {r["city"]: r for r in read(ROOT/"sources/cn/disclosures.csv")}
    expected = json.loads((ROOT/"sources/cn/summary.json").read_text())[0]["table_sha256"]
    first = table(args.gift, expected, 4736)
    second = table(args.campaign, CAMPAIGN, 5084)
    pages, counts = notices(args.notices, cities)
    for r in records:
        if r["brand"] != "mcd":
            continue
        h = pages[r["city"], r["notice_page"]][r["notice_row"]-1][0]
        check(h == r["notice_name_sha256"] and counts[h] == 1, r["review_id"])
        for data, index in [(first, r["gift_row"]), (second, r["campaign_row"])]:
            name, address = data[index]
            check(h in accepted_name_hashes(name), r["review_id"])
            check(sum(h in accepted_name_hashes(title) for title, _ in data[1:]) == 1, name)
            check(norm(r["address"]) in norm(address), r["review_id"])
            if r["city"] == "南京市":
                check("02商铺" in address, r["review_id"])


def build():
    geo = geometry()
    ids = {t[1] for t in CASES}
    data = ROOT / "data"
    held = {r["id"]: r for r in read(data/"review.csv.gz") if r["id"] in ids}
    links = {r["source_id"]: r for r in read(data/"lineage.csv.gz")
             if r["id"] in ids and r["source"] == "fsq"}
    raw = {links[r["source_id"]]["id"]: r for r in read(data/"inputs/world.csv.gz")
           if r["source"] == "fsq" and r["source_id"] in links}
    check(len(ids) == len(CASES) == len(raw) == len(links) == len(held), "Missing or repeated ID")
    film = list(read(data/"stores.csv"))
    with (data/"revised/stops.csv").open(encoding="utf-8-sig", newline="") as f:
        revised = [r for r in csv.DictReader(f) if r["country"] == "CN"]
    regional = {r["id"]: r for r in read(ROOT/"sources/regional/cn-kfc.csv")}
    rows = []
    for status, key, city, label, addr, obj, other, i, j, pg, no, branch, province, note in CASES:
        x = raw[key]
        b = x["brand"]
        check(all(x[k] == held[key][k] for k in ("brand", "lat", "lon")), key)
        check(held[key]["country"] == x["country"] == "CN" and addr in x["address"], key)
        check(float(links[x["source_id"]]["offset_m"]) == 0, key)
        pt = point(x)
        metres = lambda k: round(local(geo[k], pt).distance(pt), 2)
        check(metres(obj) <= 35 and (not other or metres(other) <= 120), key)
        near = lambda items: min((distance(x, r), r["id"]) for r in items if r["brand"] == b)
        d, nearest = near(film)
        prior_dist, prior = near([r for r in revised if r["id"] != key])
        if b == "mcd":
            url = disclosures.url(city, pg)
            basis = "麦当劳公示、两期品牌门牌与地图"
            digest = disclosures.sha("麦当劳" + city[:-1] + label + "餐厅")
        else:
            url = f"https://drivethruindex.com/restaurants/cn/{province}/{quote(city[:-1])}/kfc-{branch}"
            basis = "Drive Thru Index · " + branch + " 与商场轮廓"
            digest = ""
            check(distance(x, regional[branch]) < 1.5, key)
        check(min(d, prior_dist) > (1 if b == "mcd" else .55), key)
        if status == "add":
            previous = point(next(r for r in revised if r["id"] == prior))
            check(local(geo[obj], previous).distance(previous) > 500, key)
            check(all(distance(x, r) > .55 for r in rows if r["brand"] == b), key)
        rows.append(dict(decision=status, review_id=key, brand=b, lat=x["lat"], lon=x["lon"],
                         country="CN", city=city, address=addr,
                         name=("麦当劳" if b == "mcd" else "肯德基") + " · " + label,
                         url=url, note=note, source="fsq", source_id=x["source_id"], basis=basis,
                         nearest_id=nearest, nearest_km=f"{d:.6f}", secondary_url=OSM+obj, ref=branch,
                         review_date="2026-12-27", precision="poi", prior_id=prior, prior_km=f"{prior_dist:.6f}",
                         updated=x["updated"], gap_m=metres(obj), other_url=OSM+other if other else "",
                         other_gap_m=metres(other) if other else "", gift_row=i, campaign_row=j,
                         notice_page=pg, notice_row=no, notice_name_sha256=digest))
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("gift", "campaign", "notices", "output"):
        cli.add_argument("--"+name, type=Path)
    args = cli.parse_args()
    rows = build()
    if args.gift or args.campaign or args.notices:
        if not (args.gift and args.campaign and args.notices):
            cli.error("Supply all three offline snapshots")
        verify_notices(args, rows)
        print("2022, 2023 and disclosure evidence matched")
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    body = buf.getvalue().encode()
    if args.output:
        with args.output.open("xb") as f:
            f.write(body)
    else:
        check(body == (HERE/"review.csv").read_bytes(), "Review differs")
    print(len(rows), "cases", sum(x["decision"]=="add" for x in rows), "additions")
