"""Reconcile Hong Kong McDonald's references and verify suggested moves offline."""
import argparse
import csv
import gzip
import io
import math
import re
import xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path

import shapely

HERE = Path(__file__).resolve().parent
R = 6371008.8
FIELDS = ("decision review_id brand lat lon country city address name url note source source_id "
          "basis nearest_id nearest_km precision radius_m second_url origin_review_id fsq_id "
          "origin_gap_m reason ref licence building old_gap_m fsq_gap_m version").split()


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def xy(row):
    return float(row["lon"]), float(row["lat"])


def metres(a, b):
    x, y = map(math.radians, xy(a))
    u, v = map(math.radians, xy(b))
    h = math.sin((y-v)/2)**2 + math.cos(y)*math.cos(v)*math.sin((x-u)/2)**2
    return 2 * R * math.asin(math.sqrt(min(h, 1)))


def gap(row, polygon):
    x, y = xy(row)
    scale = R * math.pi / 180

    def project(lon, lat):
        return (lon-x)*scale*math.cos(math.radians(y)), (lat-y)*scale

    return shapely.Point(0, 0).distance(shapely.transform(polygon, project, interleaved=False))


def spatial(directory, entries, stores):
    """Check the original assignment cost. Equal-location licence numbers can swap."""
    import json
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    from scipy.spatial.distance import cdist

    points = {}
    for file in directory.glob("public_*.json"):
        for feature in json.loads(file.read_bytes())["features"]:
            props = feature["properties"]
            key = props["SEARCH02_TC"]
            title = (props["NSEARCH03_TC"] or "") + (props["NSEARCH03_EN"] or "")
            if re.search(r"麥當勞|MCDONALD|MCCAF[EÉ]|麥咖啡", title.upper().replace(" ", "")):
                points[key] = float(props["LONGITUDE"]), float(props["LATITUDE"])
    assert set(points) == {r["licence"] for r in entries.values() if r["licence"]} | {"3163802582"}
    assert points["2251268444"] == points["2251281898"]
    assert points["3163802582"] == points["2263807765"]

    def vector(p):
        x, y = map(math.radians, p)
        return R*math.cos(x)*math.cos(y), R*math.sin(x)*math.cos(y), R*math.sin(y)

    old = [r for r in entries.values() if r["store"] != "387"]
    distances = cdist([vector(xy(stores[r["id"]])) for r in old], [vector(p) for p in points.values()])
    costs = np.minimum(430, distances)
    rows, cols = linear_sum_assignment(costs)
    used = [(i, list(points).index(r["spatial_licence"])) for i, r in enumerate(old) if r["spatial_licence"]]
    assert all(distances[i, j] < 430 for i, j in used)
    total = sum(distances[i, j] for i, j in used) + (len(cols)-len(used))*430
    assert abs(total - costs[rows, cols].sum()) < 1e-6


def directory(args, old):
    rows = list(read(HERE / "directory.csv"))
    entries = {r["store"]: r for r in rows}
    assert len(entries) == len(rows) == 270
    hk = {str(int(r["ref"])-900000): r["id"] for r in old.values() if r["country"] == "HK"}
    assert len(hk) == 269 and "387" not in hk
    assert {k: r["id"] for k, r in entries.items()} == dict(hk, **{"387": "harbour-hk-387"})
    initial = {r["spatial_licence"] for r in rows if r["spatial_licence"]}
    matched = {r["licence"] for r in rows if r["licence"]}
    assert len(initial) == sum(bool(r["spatial_licence"]) for r in rows) == 258
    assert len(matched) == sum(bool(r["licence"]) for r in rows) == 264
    assert {k for k, r in entries.items() if not r["licence"]} == {"98","129","144","145","188","365"}
    assert initial - matched == {"3163802582"}
    assert matched - initial == {"2293001126","2294000102","2251281898","2251268444",
                                 "2263802742","2263807765","3852815783"}
    if args.index:
        pattern = r'href="/en/find-a-restaurant/(\d+)/">[^<]+</a><p [^>]*>([^<]*)</p>'
        cards = re.findall(pattern, args.index.read_text(encoding="utf-8"))
        assert len(cards) == 270 and {k for k, _ in cards} == set(entries)
        def clean(address):
            return re.sub(r"[\s,]", "", unescape(address))
        for store, address in cards:
            if store in hk:
                assert clean(address) == clean(old[hk[store]]["address"]), store
            else:
                assert "M3-003" in address
    if args.fehd:
        xml = ET.parse(args.fehd)
        assert xml.findtext("GENERATION_DATE") == "2026-12-26"
        licences = {p.findtext("LICNO") for p in xml.findall(".//LP")
                    if re.search(r"麥當勞|MCDONALD|MCCAF[EÉ]|麥咖啡", p.findtext("SS","").upper().replace(" ", ""))}
        assert licences == matched | {"3163802582"}
    if args.other:
        xml = ET.parse(args.other)
        assert xml.findtext("GENERATION_DATE") == "2026-12-26"
        other = {p.findtext("LICNO"): p.findtext("TYPE") for p in xml.findall(".//LP")
                 if re.search(r"麥當勞|MCDONALD", p.findtext("SS","").upper().replace(" ", ""))}
        assert len(other) == 12 and other["2915094839"] == "FF"
        assert other["3215125049"] == other["3261198194"] == "FG"
    if args.csdi:
        spatial(args.csdi, entries, old)
    return entries


def audit(args):
    old = {r["id"]: r for f in ("stores.csv","updates/extra.csv","records/extra.csv")
           for r in read(args.data / f) if r["brand"] == "mcd"}
    assert len(old) == 41828
    entries = directory(args, old)
    cases = list(read(HERE / "evidence.csv"))
    shapes = {r["source_id"]: shapely.from_wkt(r["wkt"]) for r in read(HERE / "geometry.csv")}
    assert all(g.is_valid and g.geom_type == "Polygon" for g in shapes.values())
    wanted = {("osm", c["source_id"]) for c in cases}
    wanted.update(("fsq", c["fsq_id"]) for c in cases if c["fsq_id"])
    links = {(r["source"],r["source_id"]): r for r in read(args.data / "lineage.csv.gz")
             if (r["source"],r["source_id"]) in wanted}
    raw = {(r["source"],r["source_id"]): r for r in read(args.data / "inputs/world.csv.gz")
           if (r["source"],r["source_id"]) in wanted}
    ids = {r["id"] for r in links.values()}
    pending = {r["id"]: r for r in read(args.data / "review.csv.gz") if r["id"] in ids}
    assert len(pending) == len(ids) == len(cases) == 5
    out = io.StringIO()
    writer = csv.DictWriter(out, FIELDS, lineterminator="\n")
    writer.writeheader()
    for c in cases:
        store = c["store"]
        entry = entries[store]
        original = old[entry["id"]]
        key = ("osm", c["source_id"])
        row = raw[key]
        candidate = pending[links[key]["id"]]
        assert row["brand"] == candidate["brand"] == "mcd" and row["geo_country"] == "HK"
        assert links[key]["disposition"] == candidate["reason"] == "outside_locator"
        assert xy(row) == xy(candidate) and not float(links[key]["offset_m"])
        g = shapes[c["building"]]
        assert g.contains(shapely.Point(*xy(row)))
        outside = gap(original, g)
        assert outside > 15
        if c["old_building"]:
            assert shapes[c["old_building"]].contains(shapely.Point(*xy(original)))
        witness = ""
        if c["fsq_id"]:
            fsq = ("fsq", c["fsq_id"])
            assert links[fsq]["id"] == candidate["id"] and c["unit"] in raw[fsq]["address"]
            distance = metres(raw[fsq], row)
            assert distance < 40
            witness = f"{distance:.1f}"
        near, idx = min((metres(row, r), i) for i, r in old.items())
        assert idx == original["id"] and 100 < near < 220
        assert c["decision"] == ("hold" if store == "95" else "move")
        item = {k: original[k] for k in ("name","address","brand","country","city","ref")}
        item.update({k: c[k] for k in ("decision","source_id","basis","note","second_url",
                                       "fsq_id","building","version")})
        if store == "275":
            item["address"] = "G40-G42, G/F, Olympian City 2, Kowloon"
        item.update(source="osm", review_id=idx if c["decision"] == "move" else candidate["id"],
                    url=f"https://www.mcdonalds.com.hk/en/find-a-restaurant/{store}/",
                    lat=row["lat"], lon=row["lon"], nearest_id=idx, nearest_km=f"{near/1000:.6f}",
                    precision="poi" if key[1].startswith("node/") else "building",
                    origin_review_id=candidate["id"], origin_gap_m="0.0", reason=candidate["reason"],
                    licence=entry["licence"], old_gap_m=f"{outside:.1f}", fsq_gap_m=witness)
        writer.writerow(item)
    return out.getvalue().encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE.parents[2] / "data")
    parser.add_argument("--index", type=Path, help="Optional local English restaurant index HTML")
    parser.add_argument("--fehd", type=Path, help="Optional FEHD 2026-12-26 traditional Chinese restaurant XML")
    parser.add_argument("--other", type=Path, help="Optional Chinese FEHD non-restaurant XML")
    parser.add_argument("--csdi", type=Path, help="Optional folder containing FEHD_RL public_*.json pages")
    parser.add_argument("--write", action="store_true", help="Rebuild review.csv")
    args = parser.parse_args()
    result = audit(args)
    path = HERE / "review.csv"
    if args.write:
        path.write_bytes(result)
    assert result == path.read_bytes()
    print("270 store numbers, 264 restaurant licence matches, 4 moves, 1 held candidate")
