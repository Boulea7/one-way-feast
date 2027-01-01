"""Replay the historical and v1.9.2 address screens independently, offline."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.base181 import FIELDS as REGISTER_FIELDS, fingerprint
from sources.field.dec_stores.audit import baseline
from tools.extra import csv_bytes, deliver
from tools.revised_points import REMOVE, read
from tools.verify import distance, expect, rows

DATA = ROOT / "data"
KEEP, OMIT = "k-4f8212db439d8", "k-6e24547387b91"
ATP = {KEEP: ("atp:hFaiWg3tPgjMhVhepXU5XVflyOc=", "1901"),
       OMIT: ("atp:JdkUAWFSfLuFs_l_HjVUNRegFKU=", "906")}
FSQ = "655f87485971ef05d4761e9d"
OVERTURE = "e1614515-6702-40d7-98ad-4a6678401798"
COLUMNS = "brand country min_m max_m ids".split()
FIELDS = REGISTER_FIELDS + ["ref"]
HISTORICAL = "fd641cacf050c1e03d7eb23bfef833a0acf16087a3f7b50ff803add20e1fdb67"
LATEST = "f4ea640e45fb12b236654798326c995b0832ca46adff5372b3e3bf19bf9f4616"
MERIDA = ("k-5ca6513df1344", "k-843c918922dc2")


def normalized(value):
    return "".join(c for c in unicodedata.normalize("NFKC", value).casefold() if c.isalnum())


def meters(a, b):
    return f"{distance(a, b) * 1000:.2f}"


def check_milan(pair):
    removal, = read(HERE / "remove.csv", REMOVE)
    expect((removal["id"], removal["action"], removal["same_as"]) == (OMIT, "omit", KEEP)
           and removal["review_file"] == "sources/field/dec_address/README.md"
           and removal["url"] == "https://www.kfc.it/termini-condizioni"
           and "https://www.merlatabloommilano.com/la-nostra-offerta/food/kfc/"
           in removal["second_url"].split("|"), "Merlata Bloom decision")
    expected = {("atp", key, sid, "anchor") for sid, (key, _) in ATP.items()}
    expected.add(("fsq", FSQ, KEEP, "linked"))
    linked = {(r["source"], r["source_id"], r["id"], r["disposition"])
              for r in rows(DATA / "lineage.csv.gz") if r["id"] in ATP}
    expect(linked == expected, "Milan source relationships")
    identifiers = {(s, k) for s, k, _, _ in expected} | {("overture", OVERTURE)}
    raw = {(r["source"], r["source_id"]): r for r in rows(DATA / "inputs/world.csv.gz")
           if (r["source"], r["source_id"]) in identifiers}
    expect(raw.keys() == identifiers and all(r["brand"] == "kfc" and r["country"] == "IT"
           and normalized(r["address"]) in {"viadaimler61", "viagottliebwilhelmdaimler61"}
           for r in raw.values()), "Brand and civic number")
    for sid, (key, ref) in ATP.items():
        src, point = raw["atp", key], pair[sid]
        expect(src["ref"] == point["ref"] == ref and "Merlata Bloom" in src["name"]
               and ("NCR" in src["name"]) == (sid == OMIT)
               and all(point[k] == src[k] for k in ("address", "lat", "lon", "brand", "country")),
               "Milan anchor " + sid)
    expect(meters(pair[KEEP], pair[OMIT]) == "216.73", "Milan separation")
    for origin, offsets in [(("fsq", FSQ), ["131.99", "301.38"]),
                            (("overture", OVERTURE), ["132.91", "314.96"])]:
        expect([meters(pair[x], raw[origin]) for x in (KEEP, OMIT)] == offsets, origin)


def historical():
    # v1.6.1 is reconstructed from the revised register and two pinned delta files.
    # Undo only the three reviews separating it from the published screen.
    register = baseline()
    additions = list(rows(HERE.parent / "dec_mu/extra.csv"))
    expect(len(additions) == 13 and all(r["action"] == "add" for r in additions), "Mauritius")
    for r in additions:
        expect(register.pop(r["id"]) == r, "Unexpected Mauritius addition " + r["id"])
    aliases = {r["id"]: r["action"] for r in read(HERE.parent / "dec_identity/remove.csv", REMOVE)}
    expect(Counter(aliases.values()) == {"omit": 56, "edit": 5}
           and not aliases.keys() & ATP.keys() and OMIT not in register, "Alias inventory")
    restore = set(aliases) | set(ATP)
    original = {r["id"]: r for r in read(DATA / "revised/stops.csv", FIELDS) if r["id"] in restore}
    expect(original.keys() == restore and all((sid in register) == (action == "edit")
           for sid, action in aliases.items()), "Original ID membership")
    expect(all(register[KEEP][k] == original[KEEP][k] for k in FIELDS), "Milan anchor")
    check_milan(original)
    register.update(original)
    expect(len(register) == 66547 and fingerprint(register.values()) == HISTORICAL,
           "Changed historical ID or address-screen metadata")
    return register


def group(register):
    buckets = defaultdict(list)
    for point in register.values():
        address = normalized(point["address"])
        if len(address) >= 8 and any(c.isdecimal() for c in address):
            buckets[point["brand"], point["country"], address].append(point)

    out = []
    near = full = 0
    for (brand, country, address), points in sorted(buckets.items()):
        if len(points) < 2:
            continue
        distances = [distance(a, b) for a, b in combinations(points, 2)]
        lo, hi = min(distances), max(distances)
        near += lo <= .3
        full += hi <= .3
        out.append(dict(brand=brand, country=country, min_m=f"{lo*1000:.2f}",
                        max_m=f"{hi*1000:.2f}", ids="|".join(sorted(p["id"] for p in points))))
    expect(sum(r["country"] == "CN" for r in out) == 6, "Mainland groups")
    groups = Counter(r["brand"] for r in out)
    members = Counter(r["brand"] for r in out for _ in r["ids"].split("|"))
    return out, (groups, members, near, full)


def check_merida(register):
    folder = HERE.parent / "dec_mexico_id"
    candidate, keep = MERIDA
    review, = (r for r in rows(folder / "review.csv") if r["candidate"] == candidate)
    denue, = (r for r in rows(folder / "denue.csv") if r["id"] == review["denue"])
    expect(review["decision"] == "merge" and review["keep"] == keep and review["branch"] == "1347"
           and "local 13" in review["listed"] and "kfc-leandro-valle-1347" in review["second_url"]
           and denue["id"] == "6415613" and denue["nom_estab"] == "KFC LEANDRO VALLE"
           and denue["nom_vial"] == "39" and denue["numero_ext"] == "319"
           and denue["num_local"] == "SN", "Merida shop and street")
    location = dict(lat=denue["latitud"], lon=denue["longitud"])
    expect(all(normalized(register[k]["address"]) == "calle39numero319" for k in MERIDA)
           and meters(register[candidate], register[keep]) == "1672.07"
           and [meters(register[k], location) for k in MERIDA] == ["1574.53", "101.76"],
           "Merida DENUE comparison")


def screen(stops):
    original = historical()
    table, counts = group(original)
    expect(counts == ({"mcd": 92, "kfc": 42}, {"mcd": 204, "kfc": 86}, 23, 22),
           "Historical address screen")
    check_merida(original)
    current = {}
    for r in read(stops, FIELDS):
        expect(r["id"] not in current, "Duplicate ID " + r["id"])
        current[r["id"]] = r
    expect(len(current) == 67666 and fingerprint(current.values()) == LATEST, "v1.9.2 register")
    expect(all(current[KEEP][k] == original[KEEP][k] for k in FIELDS), "Changed Milan point")
    latest, counts = group(current)
    expect(counts == ({"mcd": 90, "kfc": 38}, {"mcd": 200, "kfc": 78}, 22, 21),
           "Current address screen")
    paired = {r["id"]: r["same_as"] for r in read(DATA / "fieldcheck/remove.csv", REMOVE)
              if r["action"] == "omit" and r["same_as"]}
    absent = {sid for r in table for sid in r["ids"].split("|") if sid not in current}
    expect({k: paired[k] for k in absent} == {
        OMIT: KEEP, MERIDA[0]: MERIDA[1], "k-1b8d3083567a1": "k-f1153ed07fd24",
        "m-1acf4e3ee9ee1": "m-8c6f506e3e059", "m-8bd915ec108fc": "m-60756f3b3840e",
        "m-96fffaad48646": "m-60756f3b3840e",
    } and all(paired[k] in current for k in absent), "Address merge targets")
    toluca = "k-17dc62d4997d9|k-cb45644c169f3"
    unchanged = [r for r in table if not absent.intersection(r["ids"].split("|"))]
    expect(len(unchanged) == 129 and latest == [r for r in unchanged if r["ids"] != toluca],
           "Unexpected address-group changes")
    return table


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stops", type=Path, default=DATA / "fieldcheck/stops.csv")
    cli.add_argument("--write", action="store_true", help="Rebuild only groups.csv")
    args = cli.parse_args()
    table = screen(args.stops)
    deliver(HERE / "groups.csv", csv_bytes(COLUMNS, table), args.write)
    print("134 historical groups, 5 affected by merges, 1 by a corrected address. "
          "v1.9.2: 128 groups, 278 IDs, 6 CN, 22 with a pair within 300 m.")
