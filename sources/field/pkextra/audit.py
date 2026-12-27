"""Offline replay of three Pakistani sites from OSM and manually checked venue names."""
import argparse
from pathlib import Path
import sys

from shapely import Point, from_wkt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.peers import review_files
from tools.extra import csv_bytes
from tools.verify import rows, expect, distance

BANK = "https://soneri-bank.nyc3.cdn.digitaloceanspaces.com/wp-content/uploads/2026/12/18090004/Active-Merchants.pdf"
SOUTH = "add-56aee6ebf243e"


def motorway(site, road, north):
    p = site.centroid
    d = road.project(p)
    a, b = (road.interpolate(d + offset) for offset in (-.0001, .0001))
    # Pakistan drives on the left. Positive determinant means left of travel.
    cross = (b.x-a.x)*(p.y-a.y) - (b.y-a.y)*(p.x-a.x)
    expect((b.y > a.y) == north and (b.x < a.x) == north and cross > 0
           and road.distance(p) < .002 and road.disjoint(site), "M-1 direction")


def rebuild():
    old = [p for f in ("stores.csv", "updates/extra.csv", "records/extra.csv")
           for p in rows(ROOT / "data" / f) if p["brand"] == "kfc"]
    expect(len(old) == 24375, "v1.2.0 KFC count")
    pending = [p for file in review_files("*.csv") if file.parent != HERE and file.name != "evidence.csv"
               for p in rows(file) if p.get("brand") == "kfc"
               and p.get("decision") in {"propose", "mall_building", "move", "edit"}]
    raw = [p for p in rows(ROOT / "data/inputs/world.csv.gz") if p["brand"] == "kfc"
           and 32 < float(p["lat"]) < 35 and 71 < float(p["lon"]) < 75]
    geo = {p["source_id"]: p for p in rows(HERE / "geometry.csv")}
    shapes = {k: from_wkt(v["wkt"]) for k, v in geo.items()}
    for area, road, north in (("way/235097451", "way/23007038", True),
                              ("way/235097445", "way/23017944", False)):
        expect(geo[area]["feature"] == "services" and geo[road]["oneway"] == "yes"
               and geo[road]["name"] == "M-1 Motorway", area)
        motorway(shapes[area], shapes[road], north)
    south = next(p for p in old if p["id"] == SOUTH)
    expect(shapes["way/235097445"].contains(Point(float(south["lon"]), float(south["lat"]))),
           "South stop outside service area")
    out = []
    for r in rows(HERE / "evidence.csv"):
        key = r["source_id"]
        g = shapes[key]
        kind = "block" if key == "way/235097451" else "building"
        if kind == "building":
            expect(geo[key]["feature"] == "mall" and geo[key]["name"].lower().startswith(
                r["address"].split(" · ")[0].lower()), key)
        x, y = f"{g.centroid.x:.7f}", f"{g.centroid.y:.7f}"
        expect(g.is_valid and g.contains(Point(float(x), float(y))), key)
        p = dict(lat=y, lon=x)
        radius = max(distance(p, dict(lat=v, lon=u)) for u, v in g.exterior.coords) * 1000
        km, near = min((distance(p, q), q["id"]) for q in old)
        expect((near == SOUTH and .65 < km < .85) if kind == "block" else km > 1, key)
        expect(all(q.get("source_id") != key and distance(p, q) > .5
                   for q in pending + raw + out), "Check nearby feature: " + key)
        out.append(dict(decision="propose", review_id="pk-" + key.split("/")[1],
                        brand="kfc", **p, country="PK", city=r["city"], address=r["address"],
                        name="KFC · " + r["address"], url=BANK + "#page=" + r["page"],
                        note=r["note"], source="osm", source_id=key,
                        basis="Soneri 商户表与品牌目录", precision=kind, radius_m=f"{radius:.1f}",
                        nearest_id=near, nearest_km=f"{km:.5f}", bank_row=r["bank_row"],
                        other_url=r["other_url"], checked="2026-12-26"))
    expect(len(out) == 3, "expected three venues")
    return csv_bytes(list(out[0]), out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    dest = HERE / "review.csv"
    data = rebuild()
    if cli.parse_args().write:
        dest.write_bytes(data)
    expect(dest.read_bytes() == data, "review.csv mismatch")
    print("Verified Hakla North, Giga Mall and Mall of Pindi.")
