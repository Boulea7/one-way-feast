"""Rebuild selected Hong Kong and Macao evidence tables without network access."""
import argparse
import csv
import gzip
import io
import math
from pathlib import Path

import shapely

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
OSM = "https://www.openstreetmap.org/"
FEHD = "https://www.fehd.gov.hk/tc_chi/licensing/license/text/LP_Restaurants_TC.XML"
DINING = "https://www.hongkongdisneyland.com/en-hk/dining/"
FESTIVAL = "https://www.festivalwalk.com.hk/en/shop/kfc"
RESORT = "way/775870120"
REVIEW = ("decision review_id brand lat lon country city address name url note source source_id "
          "basis nearest_id nearest_km precision radius_m second_url origin_review_id fsq_id "
          "origin_gap_m reason").split()
CONFLICT = ("id decision same_as reason url second_url ref building gap_m peer_m "
            "licence witness_source witness_id").split()


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def coords(row):
    return float(row["lon"]), float(row["lat"])


def metres(a, b):
    x, y = map(math.radians, a)
    u, v = map(math.radians, b)
    h = math.sin((y-v)/2)**2 + math.cos(y)*math.cos(v)*math.sin((x-u)/2)**2
    return 12742017.6 * math.asin(math.sqrt(min(h, 1)))


def gap(point, polygon):
    # Distance to the filled polygon, estimated in a tangent plane at the query point.
    x, y = point
    def project(lon, lat):
        scale = math.pi * 6371008.8 / 180
        return (lon-x)*scale*math.cos(math.radians(y)), (lat-y)*scale
    local = shapely.transform(polygon, project, interleaved=False)
    return shapely.Point(0, 0).distance(local)


def audit(data):
    cases = list(read(HERE / "evidence.csv"))
    pairs = list(read(HERE / "pairs.csv"))
    shapes = {x["source_id"]: shapely.from_wkt(x["wkt"]) for x in read(HERE / "geometry.csv")}
    assert all(g.is_valid and g.geom_type == "Polygon" for g in shapes.values())
    old = {x["id"]: x for f in ["stores.csv", "updates/extra.csv", "records/extra.csv"]
           for x in read(data / f)}
    assert len(old) == 66203
    candidates = {x["origin_review_id"] for x in cases if x["origin_review_id"]}
    groups = {x["id"]: x for x in read(data / "review.csv.gz") if x["id"] in candidates}
    hk = {k: r for k, r in old.items() if r["brand"] == "kfc" and r["country"] == "HK"}
    links = {(x["source"], x["source_id"]): x for x in read(data / "lineage.csv.gz")
             if x["id"] in candidates or x["id"] in hk}
    raw = {(x["source"], x["source_id"]): x for x in read(data / "inputs/world.csv.gz")
           if (x["source"], x["source_id"]) in links}
    anchors = {x["id"]: raw[k] for k, x in links.items() if x["disposition"] == "anchor"}
    for key, row in hk.items():
        assert coords(row) == coords(anchors[key])
    for c in cases:
        if c["origin_review_id"]:
            origin = groups[c["origin_review_id"]]
            key = ("fsq", c["fsq_id"])
            assert links[key]["id"] == origin["id"] and links[key]["disposition"] == origin["reason"]
            assert c["brand"] == raw[key]["brand"] == origin["brand"]
            assert c["country"] == origin["country"] == raw[key]["geo_country"]
            assert coords(origin) == coords(raw[key]) and not float(links[key]["offset_m"])
            c["reason"] = origin["reason"]
        if c["decision"] == "propose":
            assert c["source"] == "osm" and c["brand"] == "mcd"
            g = shapes[c["source_id"]]
            c.update(lat=f"{g.centroid.y:.7f}", lon=f"{g.centroid.x:.7f}", precision="building")
            assert g.contains(shapely.Point(*coords(c)))
            radius = max(metres(coords(c), pt) for pt in g.exterior.coords)
            assert radius < 70
            c["radius_m"] = f"{radius:.1f}"
            if c["origin_review_id"]:
                assert 0 < gap(coords(origin), g) < 20
                c["origin_gap_m"] = f"{metres(coords(c), coords(origin)):.1f}"
        else:
            assert c["decision"] == "hold" and c["review_id"] == c["origin_review_id"]
            assert c["source_id"] == c["fsq_id"] and c["source"] == "fsq"
            c.update(lat=origin["lat"], lon=origin["lon"], precision="poi")
        near, idx = min((metres(coords(c), coords(x)), k) for k, x in old.items()
                        if x["brand"] == c["brand"])
        assert near > 390
        c.update(nearest_id=idx, nearest_km=f"{near / 1000:.6f}")

    conflicts = []
    for key, r in hk.items():
        name = r["name"]
        if not any(marker in name for marker in ("prepro", "特殊門店", "測試")):
            continue
        assert r["sources"] == "atp" and r["evidence"] == "1" and anchors[key]["ref"] == r["ref"]
        distance = gap(coords(r), shapes[RESORT])
        assert distance < 420
        if "特殊門店" in name:
            assert r["address"] == name.split(" · ")[1] and distance == 0
            reason = "地址只重复特殊门店代号，落在迪士尼度假区内，与测试点聚集。未见可区分的店址或园内餐饮目录记录。"
        elif r["ref"] in {"594", "258"}:
            reason = "带测试标记，地址写" + ("荔枝角曼克顿山" if r["ref"] == "594" else "葵涌石篱商场")
            reason += "，坐标却在大屿山迪士尼度假区内。"
        else:
            assert 6486 <= int(r["ref"]) <= 6491
            reason = "T0、T1、T2 各有两个 prepro 编号，集中在迪士尼度假区附近，无独立铺号。"
        conflicts.append(dict(id=key, decision="omit", reason=reason, url=DINING,
                              second_url=OSM+"relation/11806660", ref=r["ref"], building=RESORT,
                              gap_m=f"{distance:.1f}"))
    assert len(conflicts) == 15
    for p in pairs:
        a, b = hk[p["omit_id"]], hk[p["keep_id"]]
        i, j = a["id"], b["id"]
        witness = p["witness_source"], p["witness_id"]
        assert links[witness]["id"] == j and raw[witness]["address"]
        assert anchors[i]["source"] == "atp" and anchors[j]["source"] == "osm"
        assert anchors[i]["ref"] == a["ref"] == p["ref"]
        g = shapes[p["building"]]
        da, db = gap(coords(a), g), gap(coords(b), g)
        peer = metres(coords(a), coords(b))
        assert da > 400 and db < 5 and 500 < peer < 670
        assert coords(a)[0] > coords(b)[0] and coords(a)[1] < coords(b)[1]
        evidence = dict(url=FEHD if p["licence"] else FESTIVAL, second_url=OSM+p["building"],
                        peer_m=f"{peer:.1f}", **{k: p[k] for k in
                        ("ref", "building", "licence", "witness_source", "witness_id")})
        conflicts.append(dict(id=i, decision="omit", same_as=j, gap_m=f"{da:.1f}",
                              reason=f'{p["place"]} 与保留点同店，本点在建筑外约 {da:.0f} 米。', **evidence))
        conflicts.append(dict(id=j, decision="retain", gap_m=f"{db:.1f}",
                              reason=p["place"]+"。"+p["note"], **evidence))
    assert len({x["id"] for x in conflicts}) == len(conflicts) == 33
    return cases, conflicts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    reviews, conflicts = audit(args.data)
    for filename, fields, rows in [("review.csv", REVIEW, reviews), ("conflicts.csv", CONFLICT, conflicts)]:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        expected = buffer.getvalue().encode("utf-8")
        file = HERE / filename
        if args.write:
            file.write_bytes(expected)
        if expected != file.read_bytes():
            raise ValueError(filename)
        print(f"{filename}: {len(rows)} rows verified")


if __name__ == "__main__":
    main()
