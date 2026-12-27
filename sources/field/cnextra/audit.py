"""Offline checks for eight mainland McDonald's mall references."""
import argparse
from collections import defaultdict
import csv
import io
import json
from pathlib import Path
import re
import sys

from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
ROOT = SRC.parent
sys.path.insert(0, str(ROOT))
from sources.field.peers import review_files
from sources.cn import disclosures as public
from sources.cnmalls.audit import unique
from sources.cnroad.audit import accepted_name_hashes, check, local, norm, point, read
from sources.field.chinam.audit import CAMPAIGN, notices, table
from tools.verify import distance


def verify_cache(cache, cases, features, cities):
    summary = json.loads((SRC / "cn/summary.json").read_text(encoding="utf-8"))[0]
    gift = table(cache / "cn/card.html", summary["table_sha256"], 4736)
    campaign = table(cache / "fields/chinam/campaign.html", CAMPAIGN, 5084)
    pages, counts = notices(cache / "field/cn-public", cities)
    aligned = defaultdict(list)
    for i, (title, _) in enumerate(campaign[1:], 1):
        matches = {h for h in accepted_name_hashes(title) if counts[h] == 1}
        if len(matches) == 1:
            aligned[matches.pop()].append(i)
    names = defaultdict(list)
    for kind in ("mall", "retail"):
        for m in read(cache / f"zh-open/{kind}.csv"):
            if not m["coord"].startswith(("POLYGON", "MULTIPOLYGON")):
                continue
            g = from_wkt(m["coord"])
            if g.contains(g.centroid):
                osm = m["place"].removeprefix("https://www.openstreetmap.org/")
                names[norm(m["name"])].append(dict(osm=osm, kind=kind, name=m["name"], wkt=m["coord"]))
    for osm, r in cases.items():
        name = norm(features[osm]["name"])
        check(names[name] == [features[osm]], osm + ": map")
        city, pg, no = r["city"], int(r["notice_page"]), int(r["notice_row"])
        code = r["notice_name_sha256"]
        i, j = int(r["gift_row"]), int(r["campaign_row"])
        check(pages[city, pg][no-1][0] == code and aligned[code] == [j], osm + ": notice")
        address = norm(campaign[j][1])
        check(name in address and public.sha(address) == r["address_hash"], osm + ": address")
        check(city + r["district"] in norm(gift[i][1]), osm + ": district")
        for rows, index in ((gift, i), (campaign, j)):
            check([n for n, (_, text) in enumerate(rows[1:], 1) if address in norm(text)] == [index],
                  osm + ": ambiguous address")


def build(r, feature, region, city):
    osm, name = feature["osm"], feature["name"]
    check(re.fullmatch("way/[1-9][0-9]*", osm) and feature["kind"] == "mall" and len(norm(name)) >= 4, osm)
    g = from_wkt(feature["wkt"])
    check(g.geom_type == "Polygon" and g.is_valid, osm)
    pt = dict(lat=f"{g.centroid.y:.7f}", lon=f"{g.centroid.x:.7f}")
    p = point(pt)
    radius = max(p.distance(Point(xy)) for xy in local(g, p).convex_hull.exterior.coords)
    check(g.contains(p) and 0 < radius <= 200, osm)
    delta = distance(pt, region)
    check(region["city"] == r["directory_city"] and delta < 1.2
          and {"coarse", "crs_unknown"} <= set(region["flags"].split("|")), osm + ": region")
    pg, no = int(r["notice_page"]), int(r["notice_row"])
    check(1 <= pg <= int(city["pages"]) and 1 <= no <= 10 and (pg-1)*10+no <= int(city["rows"])
          and 1 <= int(r["gift_row"]) <= 4736 and 1 <= int(r["campaign_row"]) <= 5084, osm)
    for field in ("address_hash", "notice_name_sha256"):
        check(re.fullmatch("[a-f0-9]{64}", r[field]), osm)
    note = (f'{r["district"]}。2023 年活动店名对应公示，规范化地址全文在两期历史表中各出现一次。'
            '仅取商场面质心，未核实铺位及营业状态。')
    return dict(decision="mall_building", grade="C", id="add-" + public.sha("mcd/osm/" + osm)[:13],
                review_id="cnextra-mcd-" + osm.split("/")[1], brand="mcd", **pt, country="CN",
                city=r["city"], address=name, name="麦当劳 · " + name, source="osm", source_id=osm,
                precision="building", radius_m=f"{radius:.1f}", basis=f'麦当劳公示 · {r["city"]} {pg}-{no}',
                evidence=note, url=public.url(r["city"], pg), note=note,
                osm_url="https://www.openstreetmap.org/" + osm, region_check_km=f"{delta:.4f}",
                **{k: v for k, v in r.items() if k not in ("osm", "city")})


def peer_records():
    paths = [SRC / f / "review.csv" for f in ("cnmalls", "cnroad")]
    rail = SRC / "field/cnrail"
    for filename in ("review.csv", "corrections.csv", "add.csv"):
        paths.extend(p for p in review_files(filename)
                     if p.parent != HERE and p != rail / "review.csv")
    for path in paths:
        yield from read(path)

    # cnrail/add.csv supplies all adopted shop or building coordinates. Its
    # survey is a different table: one station can have several McDonald's
    # notices and some of them are still on hold. Check those identities too.
    proof = unique(read(rail / "evidence.csv"), "campaign")
    survey = unique(read(rail / "review.csv"), "campaign")
    check(set(survey) == set(proof), "Railway notice and evidence sets differ")
    for key, station in survey.items():
        item = proof[key]
        yield dict(brand="mcd", name=station["station"], lat=station["lat"], lon=station["lon"],
                   notice_name_sha256=item["sha"], campaign_row=key, gift_row=item["gift"])


def separation(rows):
    others = list(peer_records())
    for r in rows:
        for s in others + rows:
            if r is s:
                continue
            check(r["source_id"] != s.get("source_id") and r["id"] != s.get("id"), r["id"])
            if s["brand"] == "mcd":
                for field in ("notice_name_sha256", "campaign_row", "gift_row"):
                    check(r[field] != s.get(field), r["id"] + ": repeated " + field)
                check(distance(r, s) > 1, r["id"] + ": close to " + (s.get("review_id") or s.get("id") or s["name"]))
    data = ROOT / "data"
    base = [s for f in ("stores.csv", "updates/extra.csv", "records/extra.csv")
            for s in read(data / f) if s["country"] == "CN"]
    check(len(unique(base, "id")) == 6189, "Changed CN baseline")
    raw = [s for s in read(data / "inputs/world.csv.gz")
           if s["brand"] == "mcd" and 15 < float(s["lat"]) < 56 and 71 < float(s["lon"]) < 139]
    for prefix, batch in (("nearest", base), ("input", raw)):
        for r in rows:
            gap, key = min((distance(r, s), s["id"] if prefix == "nearest" else s["source"] + "/" + s["source_id"])
                           for s in batch if s["brand"] == "mcd")
            check(gap > 1, r["id"] + ": close to " + key)
            r[prefix + "_id"], r[prefix + "_km"] = key, f"{gap:.6f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Root of the original local snapshots")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    cases = unique(read(HERE / "cases.csv"), "osm")
    features = unique(read(HERE / "geometry.csv"), "osm")
    cities = unique(read(SRC / "cn/disclosures.csv"), "city")
    regional = unique(read(SRC / "regional/cn-kfc.csv"), "id")
    check(len(cases) == 8 and cases.keys() == features.keys(), "Case set")
    if args.cache:
        verify_cache(args.cache, cases, features, cities)
    rows = [build(r, features[key], regional[r["region_check_id"]], cities[r["city"]])
            for key, r in cases.items()]
    for field in ("id", "city", "address", "address_hash", "region_check_id"):
        unique(rows, field)
    separation(rows)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    output = HERE / "review.csv"
    content = buf.getvalue().encode("utf-8")
    if args.write:
        output.write_bytes(content)
    else:
        check(output.read_bytes() == content, "Review differs")
    print(f"{len(rows)} McDonald's building references checked" + (" with snapshots" if args.cache else ""))


if __name__ == "__main__":
    main()
