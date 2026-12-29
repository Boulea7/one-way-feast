"""Check decisions, sites and v1.8.0 neighbours without any network requests."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import sys
from urllib.parse import urlsplit

from scipy.spatial import cKDTree
from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.dec_mexico.extract import CROSS, verify_states
from sources.field.dec_mexico.duplicates import review as aliases
from sources.field.dec_recheck.audit import geometry_gap, meters, prior, rows
from tools.extra import csv_bytes, deliver
from tools.field_sources import xyz
from tools.revised_points import EXTRA, REMOVE, addition_id, validate
from tools.verify import distance, expect

OSM = "https://www.openstreetmap.org/"
DIR = "sources/field/dec_mexico/"
EVIDENCE = "|".join(DIR + name for name in ("review.csv", "observations.csv", "places.geojson"))
FACILITIES = {"9472120", "8696234", "12297210", "12297262", "6814013", "11749157",
              "6864167", "6202306", "6742354"}
CHECK = {"9438205", "9407491", "8833818", "9307697", "12297210", "6814013", "12296890", "9687565",
         "6864035", "6202306", "6742354", "11729584"}
OMIT, MOVE = "m-51f9b63209785", "k-17f6a3085a1f7"
MOVES = {"9407491": MOVE, "6864035": "k-cb45644c169f3"}
PIN = "85111be639a965253c2af0da4f5b7ef5863d88bcd33d93e7a716ca9a714627f4"


def v180():
    old = prior()
    for name in ("recheck", "gallery_m", "gallery_k", "zhuhai", "satara", "brazil"):
        folder = HERE.parent/("dec_"+name)
        if name in {"gallery_m", "zhuhai"}:
            for r in rows(folder/"remove.csv"):
                del old[r["id"]]
        for r in rows(folder/"extra.csv"):
            expect(r["id"] not in old, r["id"])
            old[r["id"]] = r
    expect(len(old) == 66721 and Counter(p["brand"] for p in old.values() if p["country"] == "MX")
           == {"kfc": 734, "mcd": 395}, "Wrong baseline")
    return old


def indexed(name, key="id"):
    lines = list(rows(HERE/(name+".csv")))
    table = {p[key]: p for p in lines}
    expect(len(table) == len(lines), "Duplicate identifier in "+name)
    return table


def point(p):
    return Point(float(p["lon"]), float(p["lat"]))


def ref(key):
    return {"n": "node", "w": "way"}[key[0]]+"/"+key[1:]


def places(reviews, raw):
    obj = json.loads((HERE/"places.geojson").read_text())
    features = {f["id"]: f for f in obj["features"]}
    expect("ODbL" in obj["attribution"] and len(features) == len(obj["features"]) == 48
           and set(features) == {i for r in reviews for i in r["places"].split()}, "OSM selection")
    shapes = {k: shape(f["geometry"]) for k, f in features.items()}
    tags = {k: f["properties"] for k, f in features.items()}
    for key, g in shapes.items():
        expect(g.is_valid and not g.is_empty and tags[key]["version"] > 0, key)
    if raw:
        archived = {p["type"][0]+str(p["id"]): p for p in json.loads(raw.read_text())["elements"]}
        expect(features.keys() == archived.keys(), "OSM response")
        for k, g in shapes.items():
            e = archived[k]
            expect(all(e.get(t, e["tags"].get(t)) == v for t, v in tags[k].items()), k)
            line = g.exterior if g.geom_type == "Polygon" else g
            expect(list(line.coords) == [(p["lon"], p["lat"]) for p in e.get("geometry", [e])], k)
    for k, name in [("w1110653946", "McDonald's"), ("w484138726", "Parque Puebla"),
                    ("w353023646", "Central de Autobuses Torreón"), ("w50842160", "Galerías Laguna"),
                    ("n1609785871", "Paseo Durango"), ("n7149525424", "Town Square Metepec"),
                    ("w469548648", "Chedraui"), ("w1299167307", "Calle 65"),
                    ("w1595801209", "KFC"), ("w1366722292", "Calle 5 de Mayo"),
                    ("w311323088", "Chedraui"), ("w485900240", "Esfera City Center"),
                    ("w787860480", "Walmart"), ("w172094149", "Avenida Costera Miguel Alemán"),
                    ("w301743200", "Boulevard Atlixco"), ("w765781371", "Calle Paseo de San Carlos"),
                    ("w1307698063", "Calle 56"), ("w1420318024", "Calle 54")]:
        expect(tags[k]["name"] == name, k)
    expect(shapes["w48102116"].covers(shapes["n1609785871"]), "Durango landmark")
    return shapes


def verify_links(links):
    for url in links.split("|"):
        u = urlsplit(url)
        expect(u.scheme == "https" and u.hostname and not u.username and
               not any(c.isspace() for c in url), url)


def measure(signals, previous, reviews, other, write):
    emit = []
    for brand in ("kfc", "mcd"):
        candidates = [p for p in signals.values() if p["candidate"] == brand]
        reference = [p for p in previous.values() if p["brand"] == brand]
        nearest = cKDTree(xyz(reference)).query(xyz(candidates))[1]
        for r, idx in zip(candidates, nearest):
            id_ = r["id"]
            p = reference[idx]
            expect(p["country"] == "MX" and r["codigo_act"].startswith("72"), id_)
            gap = 1000*distance(p, r)
            result = reviews[id_]["action"] if id_ in reviews else other[id_]["outcome"] if id_ in other else ""
            expect(gap <= 1000 or result, "Missing long-distance case "+id_)
            emit.append(dict(denue=id_, candidate=brand, nearest_id=p["id"],
                             gap_m=f"{gap:.2f}", over_km=int(gap > 1000), decision=result))
    expect(len(emit) == 931 and sum(r["over_km"] for r in emit) == 46, "Distance screen")
    deliver(HERE/"screen.csv", csv_bytes(list(emit[0]), sorted(emit, key=lambda r: int(r["denue"]))), write)
    return {r["denue"]: r for r in emit}


def cross_checks(obs, signals, screen, old):
    def same(a, b, fields):
        return all(obs[a][k] and obs[a][k] == obs[b][k] for k in fields.split())

    for k, r in obs.items():
        expect((r["latitud"], r["longitud"]) == (signals[k]["lat"], signals[k]["lon"])
               and r["codigo_act"] == signals[k]["codigo_act"], k)
    expect(same("11786131", "12296890", "cve_ent municipio ageb manzana operator_check")
           and obs["11786131"]["operator_check"] == "Grupo Xalapa"
           and obs["12296890"]["num_local"] == "A15 Y A16"
           and 99 < meters(point(signals["11786131"]), point(signals["12296890"])) < 100,
           "Check Veracruz two-row decision")
    for a, b in [("6814013", "9404868"), ("12297262", "6301913")]:
        expect(same(a, b, "latitud longitud") and signals[b]["candidate"] == "mcd", a)
    for a, b, low, high, road in [("9469356", "6795425", 316, 317, "Calle 67"),
                                   ("12297210", "6256246", 728, 729, "Diagonal Reforma 2200")]:
        near = screen[a]["nearest_id"]
        expect(screen[b]["nearest_id"] == near and float(screen[b]["gap_m"]) < 20
               and low < float(screen[a]["gap_m"]) < high and old[near]["address"].startswith(road)
               and obs[a]["nom_vial"] != obs[b]["nom_vial"], a)
    expect(old[OMIT]["ref"] == "397" and "Sevilla" in old[OMIT]["address"] and
           old[MOVE]["address"] == "Henequén 610 10" and screen["9407491"]["nearest_id"] == MOVE,
           "Existing identities")
    expect(obs["9438205"]["numero_ext"] == "24022" and obs["9407491"]["numero_ext"] == "610"
           and obs["8696234"]["num_local"] == "L219219BL220L220B", "House or unit number")


def acapulco(geo, obs, signals):
    # The national register lists the address correctly but places the site
    # several kilometres west. Check two independent inputs at the building.
    evidence = {"fsq": "5627fb10498e7040cbe6a994", "overture": "1841b67f-8b83-49ba-be9c-d9bb643ee80c"}
    data = ROOT/"data"
    held = "m-2bf1e96e196ae"
    lineage = {r["source"]: r["source_id"] for r in rows(data/"lineage.csv.gz") if r["id"] == held}
    expect(lineage == evidence, "Acapulco 189 locator exception")
    raw = [r for r in rows(data/"inputs/world.csv.gz") if evidence.get(r["source"]) == r["source_id"]]
    building = geo["w787860480"]
    expect(len(raw) == 2 and all(r["brand"] == "mcd" and r["country"] == "MX"
                                 and "500" in r["address"] and geometry_gap(point(r), building) < 1
                                 for r in raw), "Walmart 500")
    expect(obs["6202306"]["numero_ext"] == "500" and "189" in obs["6202306"]["nom_estab"]
           and 4800 < meters(building.centroid, point(signals["6202306"])) < 5000, "DENUE offset")


def audit(write=False, raw=None):
    files = ("review.csv other.csv observations.csv signals.csv states.csv places.ql places.geojson "
             "duplicates.csv conflicts.csv").split()
    digest = sha256(b"".join((HERE/name).read_bytes() for name in files)).hexdigest()
    expect(digest == PIN, "Recheck the public evidence and decision ledger")
    verify_states()
    reviews, other = indexed("review", "denue"), indexed("other", "denue")
    signals, obs = indexed("signals"), indexed("observations")
    pairs, conflict = indexed("duplicates", "drop"), indexed("conflicts")
    matched = {r["denue"] for r in pairs.values()}
    expect(len(obs) == 77 and set(obs) == (set(reviews)-{""}) | set(other) | CROSS | matched and
           not (reviews.keys() & other.keys()) and len(other) == 35, "Selection mismatch")
    expect(Counter(p["candidate"] for p in signals.values()) == {"mcd": 419, "kfc": 512}, "Screen")
    old = v180()
    for k, r in other.items():
        expect(r["reason"] and r["outcome"] in
               {"unrelated", "hold", "same-site", "represented", "closed", "conflict", "dessert"}, k)
        if r["url"]:
            verify_links(r["url"])
        if r["peer"]:
            if r["outcome"] == "same-site":
                expect((k, r["peer"]) in {("11786131", "12296890"), ("9765591", "9407491")}, k)
            else:
                expect(old[r["peer"]]["brand"] == signals[k]["candidate"], k)
    markers = {p["key"]: p for p in rows(HERE.parent/"dec_stores/markers.csv") if p["market"] == "MX"}
    expect(len(markers) == 459, "Mexico locator list")
    aliases(HERE, old, signals, obs, markers, pairs, conflict, write)
    geo = places(reviews.values(), raw)
    screen = measure(signals, old, reviews, other, write)
    cross_checks(obs, signals, screen, old)
    expect(obs["11729584"]["numero_ext"] == "4707" and obs["11729584"]["numero_int"] == "1"
           and obs["6742354"]["num_local"] == "215" and obs["6864035"]["num_local"] == "30"
           and [obs[k]["numero_ext"] for k in ("6864167", "6864035")] == ["700", "705"], "Units")
    expect("NB19" in obs["6305420"]["letra_int"] and obs["6305496"]["num_local"] == "NA-N7"
           and len({point(signals[i]).wkt for i in ("6309774", "6305420", "6305496")}) == 1,
           "Airport units and shared coordinate")
    expect(point(signals["9765591"]) == point(signals["9407491"]) and
           obs["9765591"]["nom_CenCom"] == obs["9407491"]["nom_CenCom"], "Henequén duplicate")
    acapulco(geo, obs, signals)
    extra, remove, checks = [], [], []
    mx = [t for t in old.values() if t["country"] == "MX"]
    for key, p in reviews.items():
        verify_links(p["url"]+"|"+p["support"])
        reason, action, sid, lvl = (p[k] for k in ("reason", "action", "id", "precision"))
        expect(reason and action in ("move", "omit", "add"), key)
        if action in ("move", "omit"):
            expect(sid == (MOVES[key] if action == "move" else OMIT), key)
            remove.append(dict(id=sid, reason=reason, url=p["url"], same_as="", action=action,
                               review_file=DIR+"review.csv", second_url=p["support"]))
            if action == "omit":
                expect(not key and not p["places"] and p["branch"] == "397", "Colima")
                continue
        expect(p["brand"] == signals[key]["candidate"] and obs[key]["codigo_act"] == "722516", key)
        pt, keys = point(signals[key]), p["places"].split()
        offsets = [geometry_gap(pt, geo[i]) for i in keys]
        if key == "6202306":
            expect(4800 < offsets[0] < 4900 and
                   geometry_gap(geo[keys[0]], geo[keys[1]]) < 170, key)
        elif key == "6742354":
            expect(160 < offsets[0] < 200 and min(offsets) < 4, key)
        else:
            expect(max(offsets) < 170 and min(offsets) < 26, key)
        radius = ""
        if key in FACILITIES:
            first = geo[keys[0]]
            loc = first.centroid
            expect(first.covers(loc) and first.geom_type in ("Point", "Polygon"), key)
            if first.geom_type == "Polygon":
                radius = str(math.ceil(max(meters(loc, Point(xy)) for xy in first.exterior.coords)))
            if key == "8696234":
                expect(first.covers(pt), key)
            source, source_id = "osm", ref(keys[0])
        else:
            # DENUE projects mall tenants to street fronts. Keep block precision.
            loc, source, source_id = pt, "denue", key
        marker = p["marker"]
        discrepancy = ""
        if marker:
            mp = markers[marker]
            expect(p["url"].endswith("/"+mp["slug"]), key)
            discrepancy = f"{meters(point(mp), pt):.2f}"
            expect(float(discrepancy) > 2500, key)
        second = p["support"].split("|")+[OSM+ref(k) for k in keys]
        row = dict(brand=p["brand"], country="MX", lat=f"{loc.y:.7f}", lon=f"{loc.x:.7f}",
                   city=p["city"], address=p["address"], name=p["name"], source=source, source_id=source_id,
                   url=p["url"], precision=lvl, reason=reason, basis="INEGI · DENUE 05/2026 · "+key,
                   action=action, flags="fieldcheck|"+lvl+("|check" if key in CHECK else ""),
                   radius_m=radius, review_id="mx-denue-"+key, review_file=EVIDENCE,
                   second_url="|".join(dict.fromkeys(second)))
        row["id"] = sid or addition_id(row)
        expect((not sid and row["id"] not in old) == (action == "add"), key)
        validate(row)
        nearest = min((r for r in mx if r["brand"] == p["brand"] and r["id"] != sid),
                      key=lambda t: distance(t, row))
        separation = 1000*distance(row, nearest)
        if key == "6864167":
            expect(nearest["id"] == MOVES["6864035"] and separation < 25, "Toluca original")
        else:
            expect(separation > 500 or (key == "9469356" and separation > 316), key)
        extra.append(row)
        checks.append(dict(denue=key, id=row["id"], action=action, precision=lvl, nearest_id=nearest["id"],
                           nearest_m=f"{separation:.2f}", map_offsets_m="|".join(f"{x:.2f}" for x in offsets),
                           denue_to_stop_m=f"{meters(pt, point(row)):.2f}", denue_to_brand_pin_m=discrepancy,
                           prior_to_stop_m=f"{1000*distance(row, old[sid]):.2f}" if sid else ""))
    for a, b in combinations(extra, 2):
        if {a["review_id"], b["review_id"]} == {"mx-denue-6864035", "mx-denue-6864167"}:
            expect(.4 < distance(a, b) < .48, "Toluca final separation")
        else:
            expect(a["brand"] != b["brand"] or distance(a, b) > .5, a["id"])
    expect(Counter(p["brand"] for p in extra if p["action"] == "add") == {"mcd": 3, "kfc": 13}
           and Counter(p["precision"] for p in extra) == {"building": 7, "block": 11}
           and {p["id"] for p in remove} == {OMIT, *MOVES.values()}, "Unexpected action totals")
    for name, columns, items in [("extra", EXTRA, extra), ("remove", REMOVE, remove),
                                 ("checks", list(checks[0]), checks)]:
        deliver(HERE/(name+".csv"), csv_bytes(columns, items), write)
    print("Mexico · 931 leads · 46 above 1 km · 77 detailed rows · 16 adds, 2 moves, 17 merges, 2 exclusions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--raw", type=Path, help="Pinned Overpass response to places.ql")
    audit(**vars(parser.parse_args()))
