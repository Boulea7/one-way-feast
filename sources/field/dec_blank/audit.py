"""Replay mall, address, name and chain checks in previously empty McDonald's areas."""
import argparse
from collections import Counter
import json
from math import ceil, cos, radians
from pathlib import Path
import sys

from shapely.affinity import scale
from shapely.geometry import Point, LineString, Polygon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.cn.disclosures import url
from sources.cnroad.audit import accepted_name_hashes
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, read, validate
from tools.revised_summary import COLUMNS, REV
from tools.verify import distance, expect

COLUMNS_OUT = ("id review_id city source_id version boundary regional_id grid_km "
               "notice_page notice_row notice_name_sha256 roads road_m nearest_id nearest_km").split()


def planar(shape, origin):
    return scale(shape, 111195*cos(radians(origin.y)), 111195, origin=(0, 0))


def feature(key, obj):
    points = obj["coordinates"]
    if key.startswith("node/"):
        return Point(points)
    if obj["tags"].get("highway"):
        return LineString(points)
    expect(points[0] == points[-1], "Unclosed ring " + key)
    return Polygon(points)


def run(args):
    rows = list(read(HERE/"cases.csv", ["name", "brand", "source_id", "city", "basis_key", "roads"]))
    entries = json.loads((HERE/"geometry.json").read_text())["objects"]
    shapes = {k:feature(k, obj) for k, obj in entries.items()}
    expect(len(shapes) == 42 and all(s.is_valid for s in shapes.values()), "Map features")
    areas = {p["city"]:p for p in read(HERE.parent/"dec_city/revised.csv", ["city", "mcd", "osm_version"])}
    boundaries = None
    if args.boundaries:
        from sources.field.dec_city.audit import divisions
        boundaries = divisions(areas, args.boundaries, False)
    notices = {(r["city"], r["page"], r["row"]):r
               for r in read(ROOT/"sources/cn/notice-lookup.csv", ["city", "page", "row", "name_sha256"])}
    grid = {p["id"]:p for p in read(ROOT/"sources/regional/cn-kfc.csv", ["id", "decision", "name"])}
    older = [p for p in read(REV/"stops.csv", COLUMNS) if p["country"] == "CN"]
    points, proofs = [], []
    for row in rows:
        brand, city, key, handle = (row[c] for c in ("brand", "city", "source_id", "basis_key"))
        obj, g = entries[key], shapes[key]
        tags = obj["tags"]
        if isinstance(g, Point):
            expect(tags["shop"] == "supermarket" and tags["name"] in ("华润万家", "友好时尚购物中心"), key)
            precision, label = "block", "只采用商场内的超市参考点"
        elif tags.get("building"):
            expect(tags.get("landuse") != "residential", key)
            precision, label = "building", "只采用建筑参考点"
        else:
            expect(tags.get("landuse") in ("retail", "commercial"), key)
            precision, label = "block", "只采用商业地块参考点"
        c = g.centroid
        p = dict(action="add", brand=brand, source="osm", source_id=key, country="CN", city=city,
                 name=("麦当劳" if brand == "mcd" else "肯德基")+" · "+row["name"],
                 lat=f"{c.y:.7f}", lon=f"{c.x:.7f}", address=row["address"], url=row["url"],
                 flags=f"fieldcheck|{precision}|check", precision=precision,
                 reason=row["reason"]+label+"，入口及营业状态待核。",
                 review_id=f"blank-{brand}-{key}", review_file="sources/field/dec_blank/evidence.csv")
        p["id"] = addition_id(p)
        p["radius_m"] = ""
        if isinstance(g, Polygon):
            expect(g.contains(Point(float(p["lon"]),float(p["lat"]))), key)
            meters = max(1000*distance(p, dict(lat=y, lon=x)) for x, y in g.exterior.coords)
            expect(35 < meters < 420, key)
            p["radius_m"] = str(ceil(meters))
        region = areas[city]
        expect(region["mcd"] == "0" and obj["version"] > 0, city)
        if boundaries:
            expect([k for k,(shape,*_) in boundaries.items() if shape.intersects(g)] == [city]
                   and boundaries[city][0].contains(g), city)
        roads = list(filter(None, row["roads"].split("|")))
        lengths = []
        for code in roads:
            expect(entries[code]["tags"].get("highway") and isinstance(shapes[code], LineString), code)
            gap = planar(g,c).distance(planar(shapes[code],c))
            expect(gap < 140, (key, code, gap))
            lengths.append(f"{gap:.1f}")
        related = []
        if key == "way/929038110":
            # Suzhou has two Wandas. Roads meet to the SW of this footprint.
            crossing = shapes[roads[0]].intersection(shapes[roads[1]]).centroid
            stop = "node/8616402062"
            expect(not tags.get("name") and crossing.x < g.bounds[0] and crossing.y < g.bounds[1]
                   and entries[stop]["tags"]["name"] == "万达广场"
                   and planar(shapes[stop], c).distance(planar(g,c)) < 60, key)
            related.append(stop)
        elif key == "way/1231266307":
            other = "way/1231907294"
            expect(entries[other]["tags"]["name"] == tags["name"]
                   and entries[other]["tags"]["landuse"] == "residential", key)
            related.append(other)
        p["second_url"] = "|".join([row["extra_urls"]]+["https://www.openstreetmap.org/"+k
                                                       for k in [key]+roads+related])
        ref, digest, offset = "", "", ""
        if brand == "mcd":
            record = notices[city, row["page"], row["row"]]
            digest = record["name_sha256"]
            expect(record["link_codes"] == "1" and digest in set(accepted_name_hashes(handle)), handle)
            expect(p["url"] == url(city, int(row["page"])), digest)
            p["basis"] = "麦当劳中国公示、商场地址与 OSM 地图"
        else:
            ref = handle
            source = grid[ref]
            expect(brand == "kfc" and source["decision"] == "restaurant_name"
                   and "咖啡" not in source["name"] and distance(p,source) < 1.2, ref)
            expect(p["url"].endswith("/kfc-"+ref) or (
                ref == "KHN054" and p["url"].endswith("/17110692.html")), ref)
            offset = f"{distance(p,source):.3f}"
            p["basis"] = "BizLocationDB "+ref+"、"+("独立商户资料" if ref == "KHN054"
                                                        else "Drive Thru Index 同号价目页")+"与 OSM 地图"
        old = min((q for q in older if q["brand"] == brand),key=lambda q:distance(p,q))
        expect(distance(p, old) > 1.5, p["name"])
        validate(p)
        points.append(p)
        proofs.append(dict(id=p["id"], review_id=p["review_id"], city=city, source_id=key,
                           version=obj["version"], boundary=region["osm_version"], regional_id=ref,
                           grid_km=offset, notice_page=row["page"], notice_row=row["row"],
                           notice_name_sha256=digest, roads=row["roads"], road_m="|".join(lengths),
                           nearest_id=old["id"], nearest_km=f"{distance(p, old):.6f}"))
    expect(Counter(p["brand"] for p in points) == dict(mcd=20,kfc=7), "Brand count")
    expect(len({p["city"] for p in points}) == 18 and len({p["id"] for p in points}) == 27, "Totals")
    expect(len({p["source_id"] for p in points}) == 20, "Shared reference locations")
    for field, count in (("notice_name_sha256", 20), ("regional_id", 7)):
        expect(len({r[field] for r in proofs if r[field]}) == count, field)
    for filename, fields, content in (("extra", EXTRA, points), ("evidence", COLUMNS_OUT, proofs)):
        deliver(HERE/(filename+".csv"), csv_bytes(fields, content), args.write)
    print("18 areas · 20 McDonald's · 7 KFC", dict(Counter(p["precision"] for p in points)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--boundaries", type=Path, help="Existing dec_city boundary cache")
    run(parser.parse_args())
