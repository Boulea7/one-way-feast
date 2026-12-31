"""Guangzhou South. Locate registered points within the station, not at invented ticket gates."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import sys

from shapely.geometry import Point
from shapely import contains_xy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from sources.cn.disclosures import sha, url
from sources.field.dec_sites.mapcheck import read_map
from sources.field.dec_models.audit import local, METRES
from tools.verify import expect, distance

ROOF = "way/189677396"
CITY = "广州市"
NODES = {"M1": 5873558885, "M3": 7847943901, "K1": 7847943898, "K2": 7847943902, "K3": 9485051365}
# Drawing labels are local to this diagram. They are not official store numbers.
POINTS = {"M1": "m-899f6af2d94b3", "M2": "m-9cb00632c895a", "M3": "m-a033168d010d0",
          "K1": "k-c20a128cc2bca", "K2": "k-a7f8a9e400eaf", "K3": "k-9f6b2dd1caeb0"}


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def notices():
    rows = read(ROOT / "sources/cn/notice-lookup.csv")
    gz = {(int(r["page"]), int(r["row"])): r for r in rows if r["city"] == CITY}
    cues = json.loads((HERE / "notices.json").read_text())
    expect(len(gz) == 538 and [e["key"] for e in cues] ==
           ["A9", "A23", "B11", "B26", "一层", "D出口"], "Station notice cases")
    for cue in cues:
        tag = cue["key"]
        name = {"一层": "广州南站一层快捷小站", "D出口": "广州南站地铁D出口快捷小站"}.get(
            tag, f"麦当劳广州南站三楼{tag}检票口上方餐厅")
        r = gz[cue["page"], cue["row"]]
        expect(r["name_sha256"] == sha(name) and cue["url"] == url(CITY, cue["page"])
               and r["link_codes"] == "1", f"Station notice {tag}")
    return cues


def build(archive=None):
    shapes, tags = read_map(HERE / "south.geojson", archive)
    roof = shapes[ROOF]
    expect(tags[ROOF]["name"] == "广州南站" and tags[ROOF]["building"] == "train_station", ROOF)
    stops = [r for r in read(ROOT / "data/fieldcheck/stops.csv") if r["country"] == "CN"]
    inside = contains_xy(roof, [float(r["lon"]) for r in stops], [float(r["lat"]) for r in stops])
    roster = {s["id"]: s for s, keep in zip(stops, inside) if keep}
    expect(set(POINTS.values()) == roster.keys(), "Registered points in the station footprint")
    expect(Counter(r["brand"] for r in roster.values()) == {"mcd": 3, "kfc": 3}, "Point counts")
    origin = roof.centroid
    outline, gap = local(roof, origin)
    expect(gap == 0, "Drawing centre")

    def project(lon, lat):
        return [round((lon-origin.x)*100*METRES*math.cos(math.radians(origin.y))),
                round((lat-origin.y)*100*METRES)]

    pins = []
    for key, ident in POINTS.items():
        row = roster[ident]
        xy = project(float(row["lon"]), float(row["lat"]))
        if key in NODES:
            src = "node/" + str(NODES[key])
            node = shapes[src]
            expect(tags[src]["name"] == ("麦当劳" if key.startswith("M") else "肯德基")
                   and distance(dict(lon=node.x, lat=node.y), row) <= .0001, "Station map pin " + key)
        else:
            expect(row["sources"] == "overture|fsq" and "配送站" in row["address"], "Unresolved middle pin")
        pins.append(dict(key=key, id=ident, xy=xy))
    entries = []
    for side, ref in [("西", "node/3677037151"), ("东", "node/3677037157")]:
        expect(tags[ref]["name"] == side + "进站口", ref)
        entries.append(dict(side=side, xy=project(shapes[ref].x, shapes[ref].y)))
    span = round(1000*distance(roster[POINTS["M1"]], roster[POINTS["M3"]]), 2)
    expect(span == 221.25, "Distance between the two same-name pins")
    return dict(ref=ROOF, points=outline, pins=pins, entrances=entries, separation_m=span)


def check(archive=None, write=False):
    cues = notices()
    source = build(archive)
    path = HERE / "south.json"
    data = (json.dumps(source, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    if write:
        path.write_bytes(data)
    expect(path.read_bytes() == data, "Rebuild station diagram")
    print(f"Guangzhou South: {len(cues)} disclosures, {len(source['pins'])} map pins across two brands. No assignments.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--pbf", type=Path)
    args = parser.parse_args()
    check(args.pbf, args.write)
