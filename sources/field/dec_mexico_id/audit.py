"""Recheck twelve identity decisions against the frozen v1.8.1 Mexico points."""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from shapely.affinity import scale
from shapely.geometry import Point, shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.base181 import stops
from sources.field.dec_mexico.duplicates import LOCATOR, canonical, gap
from sources.field.dec_mexico.extract import FIELDS, cached, verify_states
from tools.extra import csv_bytes, deliver
from tools.revised_points import REMOVE, evidence, read
from tools.verify import expect, rows

MEX = ROOT / "sources/field/dec_mexico"
DIR = "sources/field/dec_mexico_id/"
# Key facts in the two 2026 directories and the old map. Different names for
# an address are checked separately instead of introducing general aliases.
# Values are branch, map evidence on each side, DENUE street, number.
FACTS = {
    "MX291": ("677", "carranza 605", "carranza 605", "emilio carranza", "605"),
    "MX136": ("720", "concepcion 22", "concepcion 22", "de la concepcion", "22"),
    "MX453": ("773", "mariano escobedo", "mariano escobedo 2920", "mariano escobedo", "2920"),
    "MX351": ("1347", "39 numero 319", "39 numero 319", "39", "319"),
    "MX110": ("243", "mexico puebla km 17 5", "mexico puebla km 17 5", "ninguno", ""),
    "MX88": ("661", "lopez mateos int 2125", "carlos amaya 2125", "carlos amaya", "2125"),
    "MX114": ("307", "insurgentes 5", "insurgentes 5", "emiliano zapata", "5"),
    "MX338": ("308", "arenero 650", "arenero 650", "naucalpan", ""),
    "MX218": ("1241", "3401 local fs 4", "forjadores de la republica 3401", "forjadores de puebla", "3401"),
    "MX238": ("544", "tecamachalco", "bosques 234 local 7", "de los bosques", "234"),
    "MX159": ("272", "100 manzana 1", "100 mz 1", "adolfo lopez mateos", "100"),
    "MX39": ("810", "reforma", "juarez 2049", "benito juarez", "2049"),
}


def registry(archive, ids):
    """Read only case evidence. No personal or contact columns are used."""
    import duckdb
    result = []
    sql = f"SELECT {','.join(FIELDS)} FROM read_parquet(?) WHERE id IN (SELECT unnest(?))"
    with duckdb.connect(config={"threads": 1, "memory_limit": "360MB"}) as db:
        for state in verify_states():
            path = cached(state, archive, False)
            for rec in db.execute(sql, [path, sorted(ids)]).fetchall():
                result.append({k: "" if v is None else str(v).strip() for k, v in zip(FIELDS, rec)})
    return sorted(result, key=lambda p: p["id"])


def linked_records(cases):
    data = ROOT / "data"
    look = {c[k] for c in cases.values() for k in ("keep", "candidate")}
    index = {(p["source"], p["source_id"]): p["id"] for p in rows(data/"lineage.csv.gz")
             if p["id"] in look}
    found = {}
    for p in rows(data/"inputs/world.csv.gz"):
        key = p["source"], p["source_id"]
        if key in index:
            found[key] = p
    expect(set(found) == set(index), "Missing raw records")
    for source, ref, tag, phrase in [
        ("fsq", "4d0e75b81f58224b15974da9", "MX453", "mariano escobedo 2920"),
        ("overture", "846da5a1-bbf5-49e1-84bc-8df0e4a31cf8", "MX39", "juarez 2029 int 2049"),
        ("osm", "way/30290691", "MX238", ""),
        ("osm", "way/931209669", "MX88", ""),
        ("osm", "node/6070672828", "MX218", ""),
    ]:
        key = source, ref
        expect(index.get(key) == cases[tag]["keep"] and
               phrase in canonical(found[key]["address"]), f"{tag}: changed lineage")
    shared = {index["overture", p["source_id"]] for p in rows(ROOT/"sources/overture/upstream.csv.gz")
              if p["dataset"] == "meta" and p["record_id"] == "489818694418791"
              and ("overture", p["source_id"]) in index}
    expect(shared == {cases["MX88"][k] for k in ("keep", "candidate")}, "Juárez upstream identity")
    return [dict(id=index[k], source=k[0], source_id=k[1], address=r["address"])
            for k, r in sorted(found.items(), key=lambda kv: (index[kv[0]], kv[0]))]


def street_checks(points, cases, raw):
    geo = json.loads((HERE/"places.geojson").read_bytes())
    by_id = {r["id"]: r for r in geo["features"]}
    if raw:
        source = json.loads(raw.read_bytes())
        expect(geo["timestamp"] == source["osm3s"]["timestamp_osm_base"], "Overpass timestamp")
        entries = {p["type"]+"/"+str(p["id"]): p for p in source["elements"]}
        for key, f in by_id.items():
            obj = entries[key]
            coords = [[x["lon"], x["lat"]] for x in obj.get("geometry", [obj])]
            stored = f["geometry"]["coordinates"]
            if f["geometry"]["type"] == "Polygon":
                stored, = stored
            if f["geometry"]["type"] == "Point":
                stored = [stored]
            expect(coords == stored and all(obj["tags"].get(k) == v for k, v in f["properties"].items()), key)
    streets = {key: shape(f["geometry"]) for key, f in by_id.items()}
    expect(len(streets) == 10 and all(g.is_valid for g in streets.values()), "Map extract")

    def point(marker, label):
        p = points[cases[marker][label]]
        return Point(float(p["lon"]), float(p["lat"]))

    def approx(p, key, cosine):
        return scale(streets[key], xfact=111195*cosine, yfact=111195, origin=p).distance(p)

    keep, far = [point("MX88", key) for key in ("keep", "candidate")]
    expect(streets["way/931209669"].covers(keep), "Juárez footprint")
    a, b = "way/762389359", "way/762389362"
    expect("Carlos Amaya" in by_id[a]["properties"]["alt_name"] and
           "Oscar Flores" in by_id[b]["properties"]["name"], "Juárez streets")
    crossing = streets[a].intersection(streets[b])
    expect(crossing.geom_type == "Point" and not crossing.is_empty, "No crossing")
    centre = dict(lat=crossing.y, lon=crossing.x)
    expect(110 < gap(centre, points[cases["MX88"]["keep"]]) < 115 and
           2270 < gap(centre, points[cases["MX88"]["candidate"]]) < 2285 and
           28 < approx(keep, "way/310997900", .851) < 32 and
           approx(far, "way/235898753", .851) < 3, "Juárez crossing")
    keep, far = [point("MX218", key) for key in ("keep", "candidate")]
    expect(approx(keep, "node/6070672828", .945) < .02 and
           120 < approx(keep, "way/646080244", .945) < 127 and
           approx(far, "way/646080244", .945) > 325 and
           approx(far, "way/762716530", .945) < 45 and
           approx(far, "way/1047780049", .945) < 3, "Cholula unresolved mall")


def verify_identity(c, place, left, right, marker):
    key = c["marker"]
    branch, first, second, street, number = FACTS[key]
    expect(c["branch"] == branch and first in canonical(left["address"])
           and second in canonical(right["address"]), key+" address")
    expect(street in canonical(place["nom_vial"]) and number == place["numero_ext"]
           and place["codigo_act"] == "722516", key+" DENUE")
    if key not in ("MX218", "MX338", "MX351"):
        expect(branch in re.findall(r"\d+", place["nom_estab"]), key+" store number")
    if key == "MX110":
        expect(place["letra_ext"] == "KM 17+500", key)
    if key == "MX238":
        expect(place["letra_int"] == "LOCAL 7", key)
    if key == "MX338":
        expect([place["nom_v_e_1"], place["nom_v_e_2"]] ==
               ["ADOLFO LOPEZ MATEOS", "VICENTE SUAREZ"], key)
    if key == "MX218":
        expect(place["num_local"] == "ES 4" and "FS-4" in c["listed"], key)
    if key == "MX114":
        expect(place["letra_ext"] == "LT5", key)
    if key == "MX159":
        expect("106" in c["listed"], key)
    if key == "MX39":
        expect(place["nom_v_e_1"] == "REFORMA" and "2029" in c["listed"], key)
    expect(c["brand"] == LOCATOR + marker["slug"] and c["url"].startswith(LOCATOR)
           and c["identity"] and c["conflict"] and c["unverified"], key+" evidence")
    secondary = c["second_url"] + ("|" + c["other_url"] if c["other_url"] else "")
    checks = c["evidence_checks"].split("|")
    expect(len(checks) == len(secondary.split("|")) and checks[0] == "opened"
           and set(checks) <= {"opened", "index"}, key+" sources")
    expect(all(not urlsplit(url).query for url in secondary.split("|")), key+" query")
    return secondary


def audit(write=False, archive=None, raw=None):
    all_stops = stops()
    points = {p["id"]: p for p in all_stops if p["brand"] == "kfc" and p["country"] == "MX"}
    markers = {p["key"]: p for p in rows(MEX.parent/"dec_stores/markers.csv") if p["market"] == "MX"}
    signals = {p["id"]: p for p in rows(MEX/"signals.csv") if p["candidate"] == "kfc"}
    expect((len(all_stops), len(points), len(markers), len(signals)) == (66718, 730, 459, 512),
           "Use the 1.8.1 register")
    batch = list(read(HERE/"review.csv", ["marker", "keep", "candidate", "decision", "denue"]))
    cases = {p["marker"]: p for p in batch}
    selected = {p[k] for p in batch for k in ("keep", "candidate")}
    changed = {p["id"] for f in ("extra.csv", "remove.csv") for p in rows(MEX/f)}
    changed.update(p["keep"] for p in rows(MEX/"duplicates.csv"))
    expect(cases.keys() == FACTS.keys() and len(selected) == 24 and len(batch) == 12
           and selected <= points.keys() and not selected & changed, "Check pair membership")
    observations = list(read(HERE/"denue.csv", FIELDS))
    reg = {p["id"]: p for p in observations}
    expect(len(reg) == len(observations) == 12 and set(reg) == {p["denue"] for p in batch}
           and not reg.keys() & {p["id"] for p in rows(MEX/"observations.csv")}, "Distinct DENUE rows")
    if archive is not None:
        expect(registry(archive, reg) == observations, "DENUE source mismatch")
    street_checks(points, cases, raw)
    links = linked_records(cases)
    result = []
    changes = []

    def closest(p, pool):
        return min((gap(p, q), k) for k, q in pool.items())[1]

    for c in batch:
        key, code, a, b = (c[k] for k in ("marker", "denue", "keep", "candidate"))
        pin, signal, obs = markers[key], signals[code], reg[code]
        left, right = points[a], points[b]
        expect(obs["latitud"] == signal["lat"] and obs["longitud"] == signal["lon"], code)
        expect(closest(pin, points) == closest(signal, points) == a
               and closest(left, markers) == key and closest(left, signals) == code, key+" cross-check")
        second = verify_identity(c, obs, left, right, pin)
        d = dict(candidate=b, keep=a, marker=key, denue=code, between_m=f"{gap(left,right):.2f}",
                 keep_brand_m=f"{gap(left,pin):.2f}", candidate_brand_m=f"{gap(right,pin):.2f}",
                 keep_denue_m=f"{gap(left,signal):.2f}", candidate_denue_m=f"{gap(right,signal):.2f}")
        result.append(d)
        hold = key == "MX218"
        expect(c["decision"] == ("hold" if hold else "merge"), key+" decision")
        files = ["review.csv", "denue.csv", "matches.csv"]
        if key == "MX88":
            files.append("places.geojson")
        item = dict(id=b, reason=c["reason"], url=c["url"], same_as=a, action="omit",
                    review_file="|".join(DIR+f for f in files), second_url=second)
        evidence(item)
        if not hold:
            changes.append(item)
    expect(len(changes) == 11, "Review count")
    for filename, fields, values in [
        ("matches.csv", list(links[0]), links), ("distances.csv", list(result[0]), result),
        ("remove.csv", REMOVE, changes),
    ]:
        deliver(HERE/filename, csv_bytes(fields, values), write)
    print(f"12 Mexico pairs, {len(links)} source rows, 11 proposed merges, 1 unresolved")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--archive", type=Path, help="32 cached DENUE state files")
    parser.add_argument("--streets", type=Path, help="Original Overpass JSON from streets.ql")
    args = parser.parse_args()
    audit(args.write, args.archive, args.streets)
