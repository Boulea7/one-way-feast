"""Build an inspectable store register from the four frozen extracts."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys
import unicodedata

import numpy as np
from rapidfuzz.fuzz import ratio
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sources.brand.benchmark import market_for as official_market
from tools.snapshot import write_gz

R = 6371008.8
PRIORITY = {"atp": 0, "osm": 1, "overture": 2, "fsq": 3}
FIELDS = "id brand lat lon country region city address name sources evidence ref flags".split()
CONTEXT = re.compile(r"\b(?:headquarters|distribution center|permanently closed|corporate office|training center|quiosque|centro de postres|dessert kiosk)\b|甜品站|甜品店|已停业|已停業|已关店|筹备中|閉店|永久关闭", re.I)
NORMAL = re.compile(r"[\W_]+")
# Feed-provided territory codes can differ from those used by the parent company.
EQUIV = [{"PR","US","VI","GU","MP","AS","CU"},{"FR","GF","GP","MQ","RE","NC","PF","MF","YT"},
         {"CN","HK","MO"},{"GB","JE","IM","GG","GI"},{"NL","BQ","AW","CW","SX"},
         {"IL","PS"},{"RS","XK"},{"CW","BQ"},{"FI","AX"},{"NZ","CK"}]


def market_for(brand, country):
    # Both appear in the UK locator, while the KFC quarterly table has no separate island row.
    if brand == 'kfc' and country in ('JE','IM'):
        return 'GB'
    return official_market(brand, country)


def records(path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8", newline="") as src:
        yield from csv.DictReader(src)


def emit(path, keys, data):
    with path.open("w", encoding="utf-8", newline="") as out:
        w = csv.DictWriter(out, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def norm(address):
    return NORMAL.sub("", unicodedata.normalize("NFKC", address).casefold())


def address_match(a, b):
    if min(len(a), len(b)) < 6:
        return False
    if a == b:
        return True
    if re.findall(r"\d+", a) != re.findall(r"\d+", b):
        return False
    return ratio(a, b, score_cutoff=89) >= 89


def match_distance(a, b, scale):
    """Pairwise radius in metres. Distinct locator codes usually describe distinct premises."""
    same_feed = a["source"] == b["source"]
    ref_pair = a["ref"] and b["ref"]
    if same_feed and ref_pair and a["ref"] != b["ref"] and a["source"] in ("atp","osm"):
        return 0.01
    if ref_pair and a["ref"] == b["ref"] and len(a["ref"]) >= 3:
        return 450
    if address_match(a["addr"], b["addr"]):
        return 300 * scale
    if same_feed and a["source"] == "atp":
        return 26 * scale
    if same_feed and a["source"] == "osm":
        return (52 if a["source_id"].split("/")[0] != b["source_id"].split("/")[0] else 26) * scale
    if same_feed and a["source"] == "overture":
        return 80 * scale
    return (125 if "fsq" in (a["source"], b["source"]) else 100) * scale


def spherical_tree(rows):
    lat, lon = np.radians([(float(r["lat"]), float(r["lon"])) for r in rows]).T
    xyz = R * np.column_stack([np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)])
    return xyz, cKDTree(xyz)


def source_order(a):
    return (PRIORITY[a["source"]], -float(a["confidence"] or 0),
            -int(a["updated"].replace("-","") or 0), -bool(a["address"]), a["source_id"])


def upstream():
    path = ROOT / "sources/overture/upstream.csv.gz"
    if not path.exists():
        return {}
    return {r["source_id"]: (r["dataset"].lower(), r["record_id"])
            for r in records(path) if not r["property"]}


def groups(rows, upstream_ids, scale=1.):
    # Never union along A-B-C chains. A match must be near the original anchor.
    rows.sort(key=source_order)
    xyz, tree = spherical_tree(rows)
    anchors, members, upstream_keys = {}, defaultdict(list), {}
    for i, row in enumerate(rows):
        src = row["source"]
        key = (src, row["source_id"])
        upstream_id = upstream_ids.get(row["source_id"]) if src == "overture" else None
        if upstream_id:
            dataset, rid = upstream_id
            if rid and dataset in ("foursquare", "alltheplaces"):
                key = ("fsq", rid) if dataset == "foursquare" else ("atp", "atp:" + rid)
        best = None
        for j in tree.query_ball_point(xyz[i], max(450, 300*scale)):
            if j not in anchors:
                continue
            other = rows[j]
            if row["cc"] != other["cc"] or row["brand"] != other["brand"]:
                continue
            dist = math.dist(xyz[i], xyz[j])
            shared = upstream_keys.get(key) == j
            if shared or dist <= match_distance(row, other, scale):
                # Direct source identity outranks similar spelling. Avoid bad nearest matches in malls.
                test = (not shared, not address_match(row["addr"], other["addr"]), dist, j)
                if best is None or test < best:
                    best = test
        if best is None:
            j = i
            anchors[j] = True
        else:
            j = best[-1]
        members[j].append(i)
        upstream_keys.setdefault(key, j)

    nearest = {}
    if len(anchors) > 1:
        selected = np.array(list(anchors))
        # Neighbour distances apply only within one brand. Resolve by brand in the caller.
        dist, _ = cKDTree(xyz[selected]).query(xyz[selected], k=2)
        nearest = dict(zip(anchors, dist[:,1]))
    for j in anchors:
        yield rows[j], [(rows[i], math.dist(xyz[i], xyz[j])) for i in members[j]], nearest.get(j, math.inf)


def eligibility(anchor, members, closest, upstream_ids, open_ids, locator_dense):
    src = anchor["source"]
    cc = anchor["cc"]
    confidence = float(anchor["confidence"] or 0)
    if cc == "CU" and not any(r["source"]=="osm" for r,_ in members):
        return "unconfirmed"
    if cc == "FJ" and anchor["brand"]=="mcd" and not any(r["source"]=="osm" for r,_ in members):
        return "unconfirmed"
    if anchor["brand"] == "kfc" and cc in {"TR","DK"} and not any(
            r["updated"] >= "2026-01-01" and r["source"] != "fsq" for r, _ in members):
        return "market_restructuring"
    if src == "atp":
        return ""
    explicit = any(r["source_id"] in open_ids for r,_ in members)
    recent_map = src == "osm" and anchor["updated"] >= "2025-01-01"
    corroborated = any(
        (r["source"] == "fsq" and r["updated"] >= "2025-08-01")
        or (r["source"] == "overture" and r["source_id"] in open_ids)
        for r,_ in members)
    if locator_dense:
        # Historical listings are common where a franchise has closed many outlets.
        # A recent map edit alone cannot confirm continued operation.
        if locator_dense == 2 and not (recent_map and corroborated):
            return "outside_locator"
        if src == "osm" and closest > 200 and (recent_map or corroborated) and len({r["source"] for r,_ in members}) >= 2:
            return ""
        if src == "overture" and closest > 400 and explicit and any(
                r["source"] == "fsq" and r["updated"] >= "2026-01-01" for r, _ in members):
            primary = upstream_ids.get(anchor["source_id"], ("", ""))[0]
            if primary not in ("foursquare", "alltheplaces") and confidence >= 0.85:
                return ""
        return "outside_locator"
    if src == "osm":
        return ""
    if anchor["brand"] == "kfc" and cc in {"TR","DK"} and not explicit:
        return "market_restructuring"
    if src == "overture":
        primary = upstream_ids.get(anchor["source_id"], ("", ""))[0]
        if primary == "alltheplaces" and not explicit and not corroborated:
            return "unconfirmed_locator"
        if primary == "foursquare":
            src = "fsq"
        elif confidence < 0.65:
            return "low_confidence"
        elif not explicit and not corroborated and (confidence < .8 or anchor["updated"] < "2025-01-01"):
            return "unconfirmed"
        elif closest < 170 and confidence < 0.9:
            return "possible_duplicate"
    if src == "fsq":
        if not any(r["updated"] >= "2025-08-01" and r["source"] == "fsq" for r, _ in members):
            return "stale_or_undated"
        if not any(r["address"] for r,_ in members):
            return "weak_address"
        if closest < 250:
            return "possible_duplicate"
    return ""


def make_store(a, members, closest):
    # Stable key within this snapshot, independent of row order and route optimization.
    key = (a["brand"] + "/" + a["source"] + "/" + a["source_id"]).encode()
    store_id = a["brand"][0] + "-" + hashlib.sha256(key).hexdigest()[:13]
    sources = sorted({r["source"] for r, _ in members}, key=PRIORITY.get)
    flags = []
    if len(sources) == 1:
        flags.append("single")
    if closest < 150:
        flags.append("near")
    if any(d > 125 for _, d in members):
        flags.append("displaced")
    if a["cc"]=="CU":
        flags.append("restricted")
    if any(r.get("corrected") for r,_ in members):
        flags.append("corrected")
    if a["coastal"]:
        flags.append("coast")
    if not a["country"]:
        flags.append("inferred")
    if a["source"] not in ("atp", "osm"):
        flags.append("check")
    def first(field):
        return next((r[field] for r, d in members if r[field] and d <= 100), "")
    store = {k:first(k) for k in ("region","city","address","name","ref")}
    store.update(id=store_id, brand=a["brand"], lat=a["lat"], lon=a["lon"], country=a["cc"],
                 sources="|".join(sources), evidence=len(members), flags="|".join(flags))
    return store


def review_rules(file):
    """Read corrections separately so targets always use the original coordinates."""
    overrides = {}
    for base in ("review.csv", "eligibility/uncertain.csv"):
        for row in records(ROOT / "sources" / base):
            key = row["source"], row["source_id"]
            if key in overrides or not row["evidence"]:
                raise ValueError(f"Invalid review entry: {key}")
            overrides[key] = row["reason"]
    replacements = {}
    for row in records(ROOT / "sources/corrections/corrections.csv"):
        key = row["source"], row["source_id"]
        if key in overrides or key in replacements or not row["evidence"]:
            raise ValueError(f"Ambiguous correction: {key}")
        if row["action"] == "exclude":
            overrides[key] = "misplaced_copy"
        elif row["action"] == "relocate":
            replacements[key] = row["target_source"], row["target_id"]
        else:
            raise ValueError(row["action"])
    targets = set(replacements.values())
    if targets & (set(overrides) | set(replacements)):
        raise ValueError("Correction target is also a correction subject")
    relevant = targets | set(replacements) | set(overrides)
    lookup = {}
    for r in records(file):
        key = r["source"], r["source_id"]
        if key in relevant:
            lookup[key] = r
    if relevant != set(lookup):
        raise ValueError(f"Review uses missing source keys: {relevant - set(lookup)}")
    patches = {}
    for key, target in replacements.items():
        old, new = lookup[key], lookup[target]
        if any(old[k] != new[k] for k in ("brand", "geo_country")):
            raise ValueError(f"Coordinate replacement changes market or brand: {key}")
        patches[key] = {k:new[k] for k in ("lat", "lon", "geo_country", "coastal")}
    return overrides, patches


def build(args):
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    market_rows = {(r["brand"], r["country"]):r for r in records(ROOT / "sources/brand/markets.csv")}
    excludes = {(r["brand"], r["country"]) for r in records(ROOT / "sources/eligibility/excludes.csv")}
    overrides, patches = review_rules(args.input)
    upstream_ids = upstream()
    open_ids = {r["source_id"] for r in records(ROOT/"sources/overture/status.csv.gz") if r["operating_status"] == "open"}
    brands, trace, stores = defaultdict(list), [], []
    source_counts = Counter()
    negatives = list(records(ROOT/"sources/atp/negative.csv.gz"))
    blocked = {r["source_id"] for r in negatives}
    closed = {brand:[r for r in negatives if r["reason"]=="closed" and r["lat"] and r["brand"]==brand]
              for brand in ("mcd","kfc")}
    closed_trees = {brand:spherical_tree(rows)[1] for brand,rows in closed.items() if rows}
    def near_closed(a):
        if a["source"] == "atp" or a["brand"] not in closed_trees:
            return False
        lat,lon = map(math.radians, (float(a["lat"]),float(a["lon"])))
        vec = [R*math.cos(lat)*math.cos(lon),R*math.cos(lat)*math.sin(lon),R*math.sin(lat)]
        return closed_trees[a["brand"]].query(vec,distance_upper_bound=65)[0] < 65
    def log(r, outcome, target="", d=None):
        trace.append(dict(source=r["source"],source_id=r["source_id"],id=target,
                          disposition=outcome,offset_m="" if d is None else f"{d:.1f}"))
    for r in records(args.input):
        patch = patches.get((r["source"], r["source_id"]))
        if patch:
            r.update(patch)
            r["corrected"] = True
        b, declared, geo = r["brand"], r["country"], r["geo_country"]
        source_counts[r["source"]] += 1
        cc = geo or declared
        reason = overrides.get((r["source"], r["source_id"]))
        provider, provider_id = upstream_ids.get(r["source_id"], ("",""))
        if reason:
            log(r, reason)
        elif provider == "alltheplaces" and "atp:" + provider_id in blocked:
            log(r, "upstream_excluded")
        elif not geo:
            log(r, "off_land")
        elif geo and declared and geo != declared and not any({declared,geo} <= g for g in EQUIV):
            log(r, "country_conflict")
        elif (b,cc) in excludes:
            log(r, "exited")
        elif (b,market_for(b,cc)) not in market_rows:
            log(r, "unmatched_market")
        elif CONTEXT.search(r["name"]):
            log(r, "not_restaurant")
        else:
            r["cc"], r["addr"] = cc, norm(r["address"])
            brands[b].append(r)
    locator_counts = Counter((r["brand"],market_for(r["brand"],r["cc"])) for rows in brands.values()
                             for r in rows if r["source"] == "atp")
    # Do not inherit locator coverage across geographically separate reporting subsidiaries.
    dense = {k: (2 if locator_counts[k] >= .97 * int(r["stores"]) else 1)
             for k,r in market_rows.items() if locator_counts[k] >= .85 * int(r["stores"])}
    held = []
    for brand, rows in brands.items():
        for anchor, members, nearest in groups(rows, upstream_ids, args.scale):
            reason = eligibility(anchor, members, nearest, upstream_ids, open_ids,
                                 dense.get((brand, anchor["cc"]), 2 if brand=="kfc" and anchor["cc"] in ("IM","JE") else 0))
            if not reason and near_closed(anchor):
                reason = "closure_nearby"
            if reason:
                item = make_store(anchor, members, nearest)
                held.append(dict(item,reason=reason))
                for r, d in members:
                    log(r, reason, item["id"], d)
            else:
                store = make_store(anchor, members, nearest)
                stores.append(store)
                for r, d in members:
                    log(r, "anchor" if r is anchor else "linked", store["id"], d)

    stores.sort(key=lambda r:r["id"])
    if len({r["id"] for r in stores}) != len(stores) or not stores:
        raise ValueError("ID collision or empty result")
    trace.sort(key=lambda r:(r["source"],r["source_id"]))
    if not len(trace) == sum(source_counts.values()) == len({(r["source"],r["source_id"]) for r in trace}):
        raise ValueError("Trace ledger does not account for each input exactly once")
    emit(out/"stores.csv", FIELDS, stores)
    write_gz(out/"review.csv.gz", FIELDS+["reason"], sorted(held, key=lambda r:r["id"]))
    write_gz(out/"lineage.csv.gz", list(trace[0]), trace)
    counts = Counter((r["brand"],market_for(r["brand"],r["country"])) for r in stores)
    solo = Counter((r["brand"],market_for(r["brand"],r["country"])) for r in stores if "|" not in r["sources"])
    coverage = []
    for key, r in market_rows.items():
        n = counts[key]
        coverage.append(dict(brand=key[0],country=key[1],market=r["market"],snapshot=n,single_source=solo[key],locator_rows=locator_counts[key],dense=dense.get(key,0),
                             benchmark=int(r["stores"]),as_of=r["as_of"],difference=n-int(r["stores"]),source=r["source"]))
    emit(out/"markets.csv", list(coverage[0]), coverage)
    summary = dict(input=source_counts, radius_scale=args.scale, corrected=len(patches),review_clusters=len(held),dense_markets=len(dense),
                   geocoded=Counter(r["brand"] for r in stores),areas=len(set(r["country"] for r in stores)),
                   decisions=Counter(r["disposition"] for r in trace),
                   combinations=Counter(r["sources"] for r in stores),
                   flags=Counter(k for r in stores for k in r["flags"].split("|") if k))
    (out/"selection.json").write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n")
    print(json.dumps(summary, indent=2))
    # Address-only rows never generate coordinates. Retain possible links only when unique on both sides.
    missing = args.input.with_name("unlocated.csv.gz")
    if missing.exists():
        def address_key(r):
            addr = norm(r["address"])
            if len(addr) >= 10 and any(ch.isdigit() for ch in addr):
                return (r["brand"],r["country"],addr)
        index = defaultdict(list)
        for store in stores:
            index[address_key(store)].append(store["id"])
        pending = list(records(missing))
        unique = Counter(address_key(r) for r in pending)
        results = []
        for r in pending:
            key = address_key(r)
            same = index.get(key, [])
            hint = same[0] if key and len(same)==1 and unique[key]==1 else ""
            results.append(dict(source_id=r["source_id"],brand=r["brand"],country=r["country"],
                                city=r["city"],address=r["address"],name=r["name"],possible_match=hint))
        emit(out/"unlocated.csv",list(results[0]),results)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", type=Path, default=ROOT/"data/inputs/world.csv.gz")
    ap.add_argument("--output", type=Path, default=ROOT/"data")
    ap.add_argument("--scale", type=float, default=1.0)
    build(ap.parse_args())
