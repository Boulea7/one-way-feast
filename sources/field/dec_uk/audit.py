"""Offline UK comparisons. --write rebuilds the three tables only in this folder."""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FSA = HERE.parents[1] / "fsa"
DATA = HERE.parents[2] / "data"
OUT = "sources/field/dec_uk/review.csv"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def check(ok, context):
    if not ok:
        raise ValueError(context)


def distance(a, b):
    x, y, u, v = map(math.radians, map(float, (a["lat"], a["lon"], b["lat"], b["lon"])))
    h = math.sin((x-u)/2)**2 + math.cos(x)*math.cos(u)*math.sin((y-v)/2)**2
    return 12742017.6 * math.asin(math.sqrt(h))


def table(name, keys, rows, write):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(keys.split())
    writer.writerows(rows)
    data = out.getvalue().encode()
    if write:
        (HERE / name).write_bytes(data)
    else:
        check((HERE / name).read_bytes() == data, name)


def audit(args):
    old = {r["id"]: r for r in read(DATA / "revised/stops.csv") if r["country"] == "GB"}
    extra = {r["id"]: r for r in read(DATA / "fieldcheck/extra.csv") if r["country"] == "GB"}
    far = list(read(FSA / "far.csv"))
    reverse = {r["id"] for r in far if r["origin"] == "stores"}
    check(len(reverse) == 418 and reverse <= old.keys(), "reverse baseline")
    fsa = {r["fhrsid"]: r for r in read(FSA / "uk.csv")}
    reviewed = {r["fhrsid"]: r for r in read(FSA / "review.csv")}
    check(set(reviewed) == {r["id"] for r in far if r["origin"] == "fsa"}, "FSA review coverage")
    check(old.keys().isdisjoint(extra), "new ID already in baseline")
    held = []
    for key, r in reviewed.items():
        a = fsa[key]
        check(a["brand"] == r["brand"] and a["lat"] and a["lon"], key)
        def nearest(source):
            return min(((distance(a, b), k) for k, b in source.items() if b["brand"] == r["brand"]),
                       default=(math.inf, ""))
        d, n = nearest(old)
        e, k = nearest(extra)
        km, nid = min((d, n), (e, k))
        state, target = r["decision"], r["store_id"]
        if state == "missing":
            state, target = "already_revised", "add-739dca9ee8177"
            check(n == target and d < 20 and old[n]["ref"] == "5f33404ab7a7675fb434872f", key)
        if target:
            check(old[target]["brand"] == a["brand"], target)
        check(km == d, f"{key}: nearer fieldcheck entry {nid} needs review")
        held.append(["hold", key, a["brand"], r["area"], state, target, r["nearest_m"], n,
                     f"{d:.2f}", r["fsa_url"], r["url"]])
    check(len(held) == 38, "unexpected FSA count")
    print("FSA review outcomes", dict(Counter(r[4] for r in held)))
    reverse_sample = list(read(HERE / "reverse.csv"))
    check({r["id"] for r in reverse_sample} == {k for k in reverse
          if old[k]["sources"] == "atp" or "atp" not in old[k]["sources"].split("|")}, "reverse sample")
    evidence = list(read(HERE / "evidence.csv"))
    removal = []
    for r in evidence:
        key = r["id"]
        b = old[key]
        check(b["brand"] == "mcd" and b["ref"] == r["ref"] and "DELIVERY" in b["name"], key)
        check(not any(x.get("source_id") == r["ref"] for x in extra.values()), key)
        removal.append([key, r["reason"], r["locator"], "", "omit", OUT,
                        "https://ratings.food.gov.uk/business/" + r["fhrsid"]])
    check(len(removal) == len({r[0] for r in removal}) == 4, "duplicate")
    if args.national:
        digest = hashlib.sha256()
        with args.national.open("rb") as f:
            for chunk in iter(lambda: f.read(1048576), b""):
                digest.update(chunk)
        check(digest.hexdigest() == json.loads((FSA / "source.json").read_text())["sha256"], "FSA source")
        ids = {r["fhrsid"] for r in evidence}
        national = {r["FHRSID"]: r for r in read(args.national) if r["FHRSID"] in ids}
        for r in evidence:
            match = national[r["fhrsid"]]
            check(match["PostCode"] == r["postcode"] and match["RatingDate"] == r["rating_date"], r["id"])
            if r["fhrsid"] == "1695814":
                check("Delivery Kitchen" in match["BusinessName"] and not match["Latitude"], r["id"])
    table("hold.csv", "decision fhrsid brand area outcome matched_or_possible_id old_distance_m nearest_id revised_distance_m fsa_url url", held, args.write)
    table("review.csv", "id reason url same_as action review_file second_url", removal, args.write)
    table("extra.csv", "id brand lat lon country city address name source source_id url precision reason basis action flags radius_m review_id review_file second_url", [], args.write)
    print(f"GB baseline {len(old)}, additions compared {len(extra)}, omitted delivery kitchens {len(removal)}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--national", type=Path, help="Optional original FSA file")
    p.add_argument("--write", action="store_true")
    audit(p.parse_args())
