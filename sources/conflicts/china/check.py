"""Rebuild the geographical conflict evidence without network access."""
import argparse
import csv
import gzip
import io
import math
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from statistics import median
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "data"
FERRY = "m-54ddd7cce300b"
TERMINAL = "m-d6609748ed33e"
SANDS = "m-fdb0dcf73a801"
DUP = "m-24f52d663997e"
FIELDS = "id country brand lat lon city address flags peers max_gap_km inputs origins".split()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKC", s).casefold() if c.isalnum())


def distance(a, b):
    y, x, v, u = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((y-v)/2)**2 + math.cos(y)*math.cos(v)*math.sin((x-u)/2)**2
    return 12742.0176 * math.asin(min(1, math.sqrt(h)))


def point(r):
    return float(r["lat"]), float(r["lon"])


def sources(stores):
    links = {(r["source"], r["source_id"]): r["id"]
             for r in read(DATA / "lineage.csv.gz") if r["id"] in stores}
    raw = defaultdict(dict)
    origins = defaultdict(set)
    candidate_origins = defaultdict(set)
    for r in read(DATA / "inputs/world.csv.gz"):
        key = (r["source"], r["source_id"])
        if key in links:
            i = links[key]
            raw[i][key] = r
            if key[0] == "fsq":
                origins[i].add(("Foursquare", key[1]))
    for r in read(ROOT / "sources/overture/upstream.csv.gz"):
        key = ("overture", r["source_id"])
        if key in links and r["record_id"] and not r["property"]:
            candidate_origins[key].add((r["dataset"], r["record_id"]))
            origins[links[key]].update(candidate_origins[key])
    check(sum(map(len, raw.values())) == len(links), "Missing lineage input")
    return raw, origins, candidate_origins


def scan(stores, origins):
    cities, addresses, roots = (defaultdict(list) for _ in range(3))
    flags, peers = defaultdict(set), defaultdict(set)
    for i, r in stores.items():
        if r["city"]:
            cities[norm(r["city"])].append(i)
        address = norm(r["address"])
        if len(address) >= 8 and any(c.isdigit() for c in address):
            addresses[r["brand"], address].append(i)
        for key in origins[i]:
            roots[r["brand"], key].append(i)

    def mark(ids, kind):
        for i in ids:
            flags[i].add(kind)
            peers[i].update(set(ids) - {i})

    for ids in cities.values():
        if len(ids) < 5:
            continue
        center = tuple(map(median, zip(*(point(stores[i]) for i in ids))))
        gaps = {i: distance(center, point(stores[i])) for i in ids}
        threshold = max(1000, 3 * median(gaps.values()))
        for i, km in gaps.items():
            if km > threshold:
                mark([i], "city")
    for ids in addresses.values():
        if any(distance(point(stores[a]), point(stores[b])) > .3 for a, b in combinations(ids, 2)):
            mark(ids, "address")
    for ids in roots.values():
        if len(ids) > 1:
            mark(ids, "upstream")
    # Manual comparison of two different written forms of the terminal address.
    check("city" in flags[FERRY], "Macau outlier missing")
    mark([FERRY, TERMINAL], "terminal")
    return flags, peers


def verify_omissions(stores, raw, origins, candidate_origins):
    fsq = ("fsq", "50dda339e4b02a7deec9bb28")
    ov = ("overture", "d2734371-087e-428c-9db1-3a7989e33465")
    check(set(raw[FERRY]) == {fsq, ov} and origins[FERRY] == {("Foursquare", fsq[1])}, FERRY)
    check(candidate_origins[ov] == {("Foursquare", fsq[1])}, ov)
    check(all(r["city"] == "Macau" and r["address"] == "3/F Macau Ferry Terminal"
              and point(r) == point(stores[FERRY]) for r in raw[FERRY].values()), FERRY)
    check(origins[TERMINAL] == {("meta", "546512939195557")}, TERMINAL)
    correct = raw[TERMINAL]["overture", "ebca4d05-8f84-4324-9ee1-8df82a297092"]
    check(correct["name"] == "McDonald's at Macau Ferry Terminal"
          and correct["address"] == "外港客運碼頭3樓3006號舖"
          and ("osm", "node/6852443142") in raw[TERMINAL]
          and distance(point(correct), point(stores[TERMINAL])) < .055, TERMINAL)
    source = ("meta", "2174183866131828")
    check(origins[DUP] == {source} and source in origins[SANDS], DUP)
    check(set(raw[DUP]) == {("overture", "c7de22c3-f2c3-44bb-9ac7-1e23cd6cf300")}, DUP)
    check(len(raw[SANDS]) == 3, SANDS)
    for i in (SANDS, DUP):
        for k, r in raw[i].items():
            if k[0] == "overture":
                check(candidate_origins[k] == {source} and r["address"] == stores[SANDS]["address"], k)
    corroboration = raw[SANDS]["fsq", "55a913f5498ec4f8a5130618"]
    check(corroboration["address"] == "The Sands" and point(corroboration) == point(stores[SANDS]), SANDS)
    check(stores[SANDS]["address"] == stores[DUP]["address"]
          == "孫逸仙大馬路金沙賭場1樓飲食中心1號舖", DUP)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write regenerated evidence to this path")
    args = parser.parse_args()
    stores = {r["id"]: r for f in ("stores.csv", "updates/extra.csv", "records/extra.csv")
              for r in read(DATA / f) if r["country"] in {"CN", "HK", "MO", "TW"}}
    counts = Counter(r["country"] for r in stores.values())
    check(counts == dict(CN=6189, HK=375, MO=49, TW=662), counts)
    raw, origins, candidate_origins = sources(stores)
    flags, peers = scan(stores, origins)
    verify_omissions(stores, raw, origins, candidate_origins)
    zhuzhou = [i for i in flags if stores[i]["address"] == "400 Xinhua West Road"]
    check(len(zhuzhou) == 10 and all(len(raw[i]) == 1 and
          next(iter(raw[i].values()))["updated"] == "2026-12-15" for i in zhuzhou), "Zhuzhou")
    result = io.StringIO()
    writer = csv.DictWriter(result, FIELDS, lineterminator="\n")
    writer.writeheader()
    for i in sorted(flags):
        r = stores[i]
        gap = max((distance(point(r), point(stores[j])) for j in peers[i]), default=0)
        writer.writerow(dict(id=i, country=r["country"], brand=r["brand"], lat=r["lat"], lon=r["lon"],
                             city=r["city"], address=r["address"], flags="|".join(sorted(flags[i])),
                             peers="|".join(sorted(peers[i])), max_gap_km=f"{gap:.6f}" if gap else "",
                             inputs="|".join("/".join(t) for t in sorted(raw[i])),
                             origins="|".join("/".join(t) for t in sorted(origins[i]))))
    body = result.getvalue().encode()
    if args.output:
        args.output.write_bytes(body)
        return
    check(body == (HERE / "evidence.csv").read_bytes(), "evidence.csv differs from snapshot")
    review = list(read(HERE / "review.csv"))
    check(Counter(r["id"] for r in review) == Counter(flags.keys()), "Review coverage")
    omit = {r["id"]: r["same_as"] for r in review if r["decision"] == "omit"}
    check(omit == {FERRY: TERMINAL, DUP: SANDS}, "Omissions")
    retain = {r["id"] for r in review if r["decision"] == "retain"}
    for r in review:
        i = r["id"]
        check(r["decision"] in {"retain", "hold", "omit"} and r["reason"].strip()
              and r["url"].startswith("https://"), i)
        if i in omit:
            check(omit[i] in peers[i] and omit[i] in retain, i)
        else:
            check(not r["same_as"], i)
    print(len(stores), "stations", Counter(k for s in flags.values() for k in s))
    print(len(review), "reviewed", Counter(r["decision"] for r in review))


if __name__ == "__main__":
    main()
