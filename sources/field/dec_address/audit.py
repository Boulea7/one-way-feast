"""Recreate the pre-merge same-address screen and check Milan offline."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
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
FIELDS = "id brand country address lat lon ref".split()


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


def screen(stops):
    # Restore the register as it stood when the screening was carried out.
    # Later alias decisions both omit records and edit the spelling of addresses.
    identities = {p["id"] for p in read(HERE.parent / "dec_identity/remove.csv", REMOVE)}
    # Replay the inventory used when the screen was published. The island
    # review relocates existing IDs and also suspends a market wholesale.
    retouched = {p["id"] for p in read(HERE.parent / "dec_stores/remove.csv", REMOVE)}
    retouched.update(p["id"] for p in read(HERE.parent / "dec_venues/remove.csv", REMOVE))
    retouched.update(p["id"] for p in read(HERE.parent / "dec_gallery_m/remove.csv", REMOVE))
    retouched.update(p["id"] for p in read(HERE.parent / "dec_zhuhai/remove.csv", REMOVE))
    retouched.update(p["id"] for p in read(HERE.parent / "dec_mexico/remove.csv", REMOVE))
    retouched.update(p["id"] for p in read(HERE.parent / "dec_mexico/retired.csv", REMOVE))
    expect(not retouched & identities, "Reconcile overlapping evidence before replay")
    later = identities | retouched
    original = {p["id"]: p for p in read(DATA / "revised/stops.csv", FIELDS)
                if p["id"] in later or p["id"] in ATP}
    expect(len(identities) == 61 and later <= original.keys() and not later & ATP.keys(),
           "Unmatched identity review")
    pair = {sid: original[sid] for sid in ATP}
    check_milan(pair)
    buckets = defaultdict(list)

    def add(point):
        address = normalized(point["address"])
        if len(address) >= 8 and any(c.isdecimal() for c in address):
            buckets[point["brand"], point["country"], address].append(point)

    # The Mauritius additions arrived after this screen and were never in its denominator.
    subsequent = {p["id"] for p in rows(HERE.parent / "dec_mu/extra.csv")}
    expect(len(subsequent) == 13 and not subsequent & original.keys(), "Mauritius additions")
    subsequent.update(p["id"] for p in rows(HERE.parent / "dec_stores/extra.csv")
                      if p["action"] == "add")
    for phase in ("dec_venues", "dec_recheck", "dec_gallery_m", "dec_gallery_k", "dec_satara",
                  "dec_brazil", "dec_mexico"):
        subsequent.update(p["id"] for p in rows(HERE.parent / phase / "extra.csv") if p["action"] == "add")
    expect(not subsequent & original.keys(), "Unrecognised change at an original site")
    seen = set()
    for point in read(stops, FIELDS):
        sid = point["id"]
        expect(sid not in seen, "Duplicate ID " + sid)
        seen.add(sid)
        if sid in pair:
            expect(all(point[k] == pair[sid][k] for k in FIELDS), "Changed Milan point")
        if sid != OMIT and sid not in later and sid not in subsequent:
            add(point)
    expect(KEEP in seen, "Missing retained Milan point")
    screened = (seen - subsequent) | later | {OMIT}
    expect(len(screened) == 66547, "Historical size of address screen")
    # This screen precedes this batch's decision. Always replay the original anchor once.
    add(pair[OMIT])
    for sid in sorted(later):
        add(original[sid])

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
    expect(Counter(r["brand"] for r in out) == {"mcd": 92, "kfc": 42}, "Group counts")
    expect((near, full) == (23, 22), "Nearest / farthest pair threshold")
    expect(sum(r["country"] == "CN" for r in out) == 6, "Mainland groups")
    expect(any(r["ids"] == KEEP + "|" + OMIT for r in out), "Missing Milan pair")
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stops", type=Path, default=DATA / "fieldcheck/stops.csv")
    cli.add_argument("--write", action="store_true", help="Rebuild only groups.csv")
    args = cli.parse_args()
    table = screen(args.stops)
    deliver(HERE / "groups.csv", csv_bytes(COLUMNS, table), args.write)
    print(len(table), "same-address groups, 6 CN, 23 with a pair within 300 m, 4 groups with subsequent merges")
