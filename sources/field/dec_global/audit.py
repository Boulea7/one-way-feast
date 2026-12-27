"""Reconstruct the individually sourced venues and recheck conflicting identities offline."""
import argparse
from collections import Counter
import csv
import gzip
from itertools import combinations
import json
from math import ceil, cos, radians
from pathlib import Path
import sys

from shapely.affinity import scale
from shapely.geometry import Point, LineString, Polygon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, REMOVE, addition_id, read, validate, evidence
from tools.revised_summary import COLUMNS, REV
from tools.verify import distance, expect

BASE = ROOT / "data"
EVIDENCE = ("id review_id country source source_id prior_id prior_decision offset_km "
            "nearby_id nearby_km features versions distances_m").split()
REVISITS = {
    "way/328901308": "66069cf8bf365e1b29668693",  # FSQ Kalanki
    "way/1132625007": "c467883f-68ec-487f-ae85-457d1930ead6",  # old Havelock candidate
}
SELWAY = "m-1b5f2955fc63d"
MAHARAJ = "9020086b-3889-4cd1-b5fb-c48098d7ce51"


def point(p):
    return Point(float(p["lon"]), float(p["lat"]))


def gap(p, g):
    """Short planar offset in metres, only for checking local context."""
    o = point(p)
    s = 111195 * cos(radians(o.y))
    return scale(g, s, 111195, origin=o).distance(o)


def shape(k, obj):
    coords = obj["coordinates"]
    if k.startswith("node/"):
        return Point(coords)
    if "highway" in obj["tags"]:
        return LineString(coords)
    expect(coords[0] == coords[-1], k)
    return Polygon(coords)


def archive(path, wanted):
    with gzip.open(BASE / path, "rt", encoding="utf-8-sig", newline="") as src:
        rows = [p for p in csv.DictReader(src) if p["source_id"] in wanted]
    expect(len(rows) == len(wanted) == len({p["source_id"] for p in rows}), path)
    return {p["source_id"]: p for p in rows}


def references(row, keys):
    return "|".join([row["second_url"]] * bool(row["second_url"]) +
                    ["https://www.openstreetmap.org/" + k for k in keys])


def check_changes(old, raw, lineage, actions, objects, shapes):
    expect(Counter(r["decision"] for r in actions) ==
           dict(unverified=3, cafe=2, brand=3, duplicate=2, edit=1), "Classifications")
    expect(len({r["id"] for r in actions}) == len(actions), "Conflicting actions")
    cluster = [r for r in actions if r["decision"] == "unverified"]
    roads = {k: g for k, g in shapes.items() if g.bounds[0] > 90 and isinstance(g, LineString)
             and g.distance(Point(93.9103949, 26.3184985)) < .04}
    expect(len(roads) == 7, "Assam road query")
    for r in cluster:
        k = r["related"].split("|")[0]
        obj, p = objects[k], old[r["id"]]
        expect(obj["changeset"] == 176050650 and obj["timestamp"] == "2025-12-17T13:24:41Z"
               and obj["tags"]["brand"] == "McDonald's"
               and not any(t.startswith(("ref", "addr:")) for t in obj["tags"]), k)
        expect(lineage[k]["id"] == p["id"] and p["sources"] == "osm" and not p["address"]
               and gap(p, shapes[k].centroid) < .02, p["id"])
        closest = min((gap(p, g), key) for key, g in roads.items())
        expect(1570 < closest[0] < 1700 and closest[1] == "way/650544345", k)
    for x, y in combinations(cluster, 2):
        expect(.045 < distance(old[x["id"]], old[y["id"]]) < .125, "Assam spacing")
    plaza = old["k-19af0012667cc"]
    expect(plaza["name"] == objects["node/9529722284"]["tags"]["name"] == "KKFC"
           and objects["way/205183171"]["tags"]["name"] == "People's Plaza"
           and gap(plaza, shapes["way/205183171"]) < 10
           and gap(plaza, shapes["node/9529722284"]) < 13, "Local chain")
    expect("Kreo Fried Chicken" in old["k-26e8b2ea905a1"]["name"], "Kreo")
    kambal = old["k-cfa351080c047"]
    expect("Krispy Fried Chicken" in kambal["name"] and "Kambal" in kambal["address"]
           and gap(kambal, shapes["way/30177168"]) < 8, "Kambal")
    expect(old["m-22825de7ed088"]["ref"] == "40887"
           and "McCafé" in old["m-22825de7ed088"]["name"], "YUL airport")
    cafe, main = old["m-6c304f95e9ff6"], old["m-7e44df274996f"]
    expect(cafe["ref"] == "40568" and main["ref"] == "40569"
           and "224" in cafe["address"] and "472" in main["address"]
           and .027 < distance(cafe, main) < .028, "Union station")
    for row in actions:
        if row["decision"] != "duplicate":
            expect(not row["same_as"], row["id"])
            continue
        p, q = old[row["id"]], old[row["same_as"]]
        if p["country"] == "PH":
            streets = [shapes[k] for k in row["related"].split("|")
                       if "Luna" in objects[k]["tags"]["name"]]
            expect(len(streets) == 3 and all("229" in x["address"] and "Luna" in x["address"]
                  for x in [p, q]) and .616 < distance(p, q) < .617, "San Mateo")
            expect(575 < min(gap(p, g) for g in streets) < 577
                   and 15 < min(gap(q, g) for g in streets) < 17, "General Luna")
        else:
            poly = shapes["way/208843923"]
            expect(p["country"] == q["country"] == "NP" and .026 < distance(p, q) < .027
                   and lineage[MAHARAJ]["id"] == q["id"] and "Maharajgunj" in raw[MAHARAJ]["name"]
                   and all(poly.contains(point(x)) for x in [p, q, raw[MAHARAJ]]), "Maharajgunj")


def run(write):
    cases = list(read(HERE / "cases.csv", ["source_id", "name", "basis", "related", "url"]))
    actions = list(read(HERE / "actions.csv", ["id", "reason", "decision", "same_as"]))
    old = {p["id"]: p for p in read(REV / "stops.csv", COLUMNS)}
    objects = json.loads((HERE / "geometry.json").read_text())["objects"]
    shapes = {k: shape(k, obj) for k, obj in objects.items()}
    expect(len(objects) == 43 and all(g.is_valid for g in shapes.values()), "Map geometry")
    for k, obj in objects.items():
        expect(obj["version"] > 0 and (HERE / obj["query"]).is_file(), k)
    wanted = {r["source_id"] for r in cases if r["source"] != "osm"} | set(REVISITS.values())
    wanted.update(r["source_id"] for r in actions if r["source_id"])
    wanted.update(r["related"].split("|")[0] for r in actions if r["decision"] == "unverified")
    wanted.add(MAHARAJ)
    raw = archive("inputs/world.csv.gz", wanted)
    lineage = archive("lineage.csv.gz", wanted)
    check_changes(old, raw, lineage, actions, objects, shapes)

    extra, proof, drops = [], [], []
    for r in cases:
        k = r["source_id"]
        keys = list(filter(None, r["related"].split("|")))
        p = {field: r.get(field, "") for field in EXTRA}
        p.update(id=addition_id(p), action="add", review_id="global-" + k,
                 review_file="sources/field/dec_global/cases.csv",
                 flags="|".join(filter(None, ["fieldcheck", r["precision"], r["flags"]])))
        if r["source"] == "osm":
            keys.insert(0, k)
            tags, g = objects[k]["tags"], shapes[k]
            expect(r["landmark"] in (tags.get("name") or tags.get("addr:street", "")), k)
            c = g.centroid
            p.update(lat=f"{c.y:.7f}", lon=f"{c.x:.7f}")
            if isinstance(g, Polygon):
                expect(g.contains(point(p)) and (r["precision"] == "block" or tags.get("building")), k)
                p["radius_m"] = str(ceil(max(distance(p, dict(lat=y, lon=x))*1000
                                             for x, y in g.exterior.coords)))
            else:
                expect(r["precision"] == "block" and tags["addr:city"] == r["city"]
                       and tags["addr:housenumber"] == "5", k)
        else:
            q = raw[k]
            expect(r["precision"] == "poi" and q["source"] == r["source"] and
                   r["landmark"] in str([q["address"]] + [objects[i]["tags"] for i in keys]), k)
            p.update(lat=q["lat"], lon=q["lon"])
            expect(all(gap(p, shapes[i]) < 40 for i in keys), k)
        p["second_url"] = references(r, keys)
        validate(p)
        prior = lineage.get(REVISITS.get(k, k), {})
        offset = ""
        if prior:
            src = raw[prior["source_id"]]
            expect(prior["id"] not in old and prior["disposition"] in
                   ("weak_address", "low_confidence", "stale_or_undated")
                   and (src["brand"], src["country"]) == (p["brand"], p["country"]), k)
            offset = f"{distance(p, src):.6f}"
            if k == "way/1132625007":
                expect(.771 < float(offset) < .772 and gap(src, shapes[k]) > 680, k)
            else:
                expect(float(offset) < .06 and (k in REVISITS or float(offset) == 0), k)
        nearest = min((q for q in old.values() if q["brand"] == p["brand"]), key=lambda q: distance(p, q))
        km = distance(p, nearest)
        expect(km > .5 or (k == "way/1132625007" and nearest["id"] == "k-36b81a7b08f6c"
                           and .494 < km < .495 and "137" in nearest["address"]), k)
        if k == "way/1388683980":
            expect(nearest["id"] == "m-40d8b749df4e4" and .9 < km < .94, k)
        proof.append(dict(id=p["id"], review_id=p["review_id"], country=p["country"],
                          source=p["source"], source_id=k, prior_id=prior.get("id", ""),
                          prior_decision=prior.get("disposition", ""), offset_km=offset,
                          nearby_id=nearest["id"], nearby_km=f"{km:.6f}", features="|".join(keys),
                          versions="|".join(str(objects[i]["version"]) for i in keys),
                          distances_m="|".join(f"{gap(p, shapes[i]):.1f}" for i in keys)))
        extra.append(p)
    expect(Counter(p["brand"] for p in extra) == dict(kfc=15, mcd=1), "Missing venue")

    for r in actions:
        action = "edit" if r["decision"] == "edit" else "omit"
        q = dict(id=r["id"], action=action, same_as=r["same_as"], url=r["url"], reason=r["reason"],
                 second_url=references(r, filter(None, r["related"].split("|"))),
                 review_file="sources/field/dec_global/actions.csv")
        evidence(q)
        drops.append(q)
        if action == "edit":
            src = raw[r["source_id"]]
            expect(q["id"] == SELWAY == lineage[r["source_id"]]["id"] and src["ref"] == "715"
                   and old[SELWAY]["ref"] == "707" and distance(src, old[SELWAY]) == 0, "Selway")
            p = {field: src.get(field, "") for field in EXTRA}
            p.update({k: q[k] for k in REMOVE if k != "same_as"})
            p.update(city="İzmir", review_id=SELWAY, flags="fieldcheck|poi|corrected",
                     basis="麦当劳土耳其分店名单与 ATP 餐厅号 715", precision="poi")
            validate(p)
            extra.append(p)
    for output, columns, records in [("extra", EXTRA, extra), ("evidence", EVIDENCE, proof),
                                       ("remove", REMOVE, drops)]:
        deliver(HERE / (output + ".csv"), csv_bytes(columns, records), write)
    print("16 additions · 1 edit · 2 duplicates · 8 exclusions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    run(parser.parse_args().write)
