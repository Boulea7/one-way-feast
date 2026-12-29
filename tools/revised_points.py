"""Assemble reviewed changes to v1.2.0 offline, without touching any route.

--output DIR writes remove.csv and extra.csv. --check [DIR] compares both
byte-for-byte (default data/revised). Apply removals before extras so that a
move or text edit reuses its original ID. Include additional approved files
explicitly, repeating any option as needed. No directory is auto-discovered.

--reviews PATH    Field review CSV. For move/edit, review_id is the old ID.
--conflicts PATH  Conflict CSV containing id,decision,same_as,reason,url.
--include PATH    Normalized CSV with the first 16 extra columns (INPUT).
                  An add ID may be blank. radius_m and review_id are optional.
All three inputs may carry second_url for an additional independent link.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from scipy.spatial import cKDTree
from shapely import Point, from_wkt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.extra import BASE, SRC, csv_bytes, deliver
from tools.record_points import coords
from tools.verify import R, distance, expect, rows

DEST = BASE / "revised"
CONFLICTS = [SRC / f"conflicts/{area}/review.csv" for area in ("china", "world")]
CONFLICTS.extend(SRC / f"field/{area}/conflicts.csv" for area in ("harbour", "hkcoords", "second", "krfood", "trfood", "westafrica", "eurasia"))
QUESTIONS = SRC / "questions/points.json"
FIELDS = ("amazon", "remote", "indiak", "harbour", "hkmcd", "cnextra", "highway", "pkextra",
          "wdbrand", "jpfood", "second", "krfood", "trfood", "westafrica", "eurasia")
REVIEWS = [SRC / f"field/{area}/review.csv" for area in FIELDS]
REVIEWS.append(SRC / "cnmalls/review.csv")
INCLUDES = [SRC / "field/hkcoords/corrections.csv", SRC / "field/cnrail/add.csv"]
MATCHES = SRC / "field/second/identity.csv"
INPUT = ("id brand lat lon country city address name source source_id url "
         "precision reason basis action flags").split()
EXTRA = INPUT + ["radius_m", "review_id", "review_file", "second_url"]
REMOVE = "id reason url same_as action review_file second_url".split()
SOURCES = {"osm", "fsq", "atp", "overture", "semas", "mlit", "denue"}
DECISIONS = {"propose": "add", "mall_building": "add", "move": "move", "edit": "edit"}


def label(path):
    path = path.resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name


def read(path, required):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames or []
        expect(len(header) == len(set(header)) and set(required) <= set(header),
               f"{path}: duplicate or missing columns {sorted(set(required)-set(header))}")
        for row in reader:
            expect(None not in row and None not in row.values(), f"{path}:{reader.line_num}: row length")
            yield row


def master():
    old = {}
    for filename in ("stores.csv", "updates/extra.csv", "records/extra.csv"):
        for p in rows(BASE / filename):
            expect(p["id"] not in old, "Repeated base ID " + p["id"])
            old[p["id"]] = p
    expect(len(old) == 66203, "Expected the 66,203 v1.2.0 stops")
    return old


def addition_id(p):
    key = "/".join(p[k] for k in ("brand", "source", "source_id"))
    return "add-" + hashlib.sha256(key.encode()).hexdigest()[:13]


def evidence(p):
    expect(p["reason"].strip(), f'{p["id"]}: missing reason')
    for field in ("url", "second_url"):
        value = p.get(field, "")
        if field == "second_url" and not value:
            continue
        for link in value.split("|"):
            url = urlsplit(link)
            expect(url.scheme == "https" and url.hostname and url.username is None
                   and not any(c.isspace() for c in link), f'{p["id"]}: invalid {field}')


def omissions(old, files, questions):
    removed = {}
    for path in files:
        for row in read(path, ["id", "decision", "same_as", "reason", "url"]):
            key = row["id"]
            expect(row["decision"] in {"retain", "omit", "hold"}, f"{path}: {key} decision")
            if row["decision"] != "omit":
                continue
            expect(key in old and key not in removed, f"{path}: duplicate or unknown omission {key}")
            evidence(row)
            peer = row["same_as"]
            if peer:
                expect(peer in old and old[key]["brand"] == old[peer]["brand"], f"{key}: same_as")
                km = distance(old[key], old[peer])
                for field, scale, tolerance in (("separation_km", 1, .00051), ("peer_m", 1000, .051)):
                    if row.get(field):
                        expect(abs(km * scale - float(row[field])) <= tolerance, f"{key}: {field}")
            removed[key] = dict(id=key, action="omit", same_as=peer, reason=row["reason"],
                                url=row["url"], review_file=label(path), second_url=row.get("second_url", ""))
    # The Qinghai point with a Macau address also has a same_as decision.
    # Keep that richer evidence and link both reviews.
    seen = set()
    for row in json.loads(questions.read_text(encoding="utf-8")):
        key = row["id"]
        expect(key not in seen and key in old and old[key]["country"] == row["cc"], f"{key}: question")
        seen.add(key)
        entry = dict(id=key, action="omit", same_as="", reason=row["info"],
                     url=row["url"], review_file=label(questions), second_url=row.get("second_url", ""))
        if "osm" in row:
            node = row["osm"]
            expect(isinstance(node, str) and node.isascii() and node.isdigit(), f"{key}: OSM node")
            history = f"https://www.openstreetmap.org/node/{node}/history"
            if history != entry["url"] and not entry["second_url"]:
                entry["second_url"] = history
        evidence(entry)
        if key in removed:
            prior = removed[key]
            prior["review_file"] += "|" + entry["review_file"]
            if not prior["second_url"] and prior["url"] != entry["url"]:
                prior["second_url"] = entry["url"]
        else:
            removed[key] = entry
    return removed


def from_review(path, old):
    fields = ["decision", "review_id", "basis", *INPUT[1:11]]
    for r in read(path, fields):
        decision, ref = r["decision"], r["review_id"]
        if decision in ("hold", "retain"):
            continue
        expect(decision in DECISIONS and ref, f"{path}: invalid decision or review ID {ref}")
        action = DECISIONS[decision]
        key = r.get("id") or (addition_id(r) if action == "add" else ref)
        expect(action == "add" or key == ref, f"{key}: correction ID")
        kind = r.get("precision") or ("building" if decision == "mall_building" else "poi")
        expect(decision != "mall_building" or kind == "building", f"{key}: building precision")
        # Some review tables use reason for the old deferral code.
        reason = r.get("note") or r.get("evidence") or r.get("reason", "")
        if r.get("nearest_id") or r.get("nearest_km"):
            near = old.get(r.get("nearest_id"))
            expect(near and near["brand"] == r["brand"] and r.get("nearest_km")
                   and abs(distance(r, near) - float(r["nearest_km"])) < .00051,
                   f"{key}: stale nearest_id or nearest_km")
        yield {**r, "id": key, "action": action, "precision": kind, "reason": reason,
               "flags": r.get("flags") or "revised|" + kind}


def reidentify(points, old, path):
    """Keep a pre-existing ID when later address research links a proposed building to it."""
    by_id = {p["id"]: p for p in points}
    for link in read(path, ["proposal", "review_id", "id", "address", "reason", "url"]):
        key = link["id"]
        p = by_id.get(link["proposal"])
        expect(p and p["action"] == "add" and p["review_id"] == link["review_id"]
               and p["id"] == addition_id(p) and p["precision"] == "building",
               f"{key}: unmatched building proposal")
        expect(key in old and old[key]["brand"] == p["brand"] and
               old[key]["country"] == p["country"] and old[key]["address"]
               and old[key]["address"] in link["address"], f"{key}: address mismatch")
        p.update(id=key, action="move", address=link["address"], reason=link["reason"],
                 url=link["url"], basis=p["basis"] + " · " + label(path))


def candidates(old, reviews, includes):
    for files, normalized in ((reviews, False), (includes, True)):
        for path in files:
            table = read(path, INPUT) if normalized else from_review(path, old)
            for row in table:
                p = {k: row.get(k, "") for k in EXTRA}
                p["review_file"] = label(path)
                if not p["id"] and p["action"] == "add":
                    p["id"] = addition_id(p)
                yield p


def validate(p):
    key = p["id"]
    expect(all(p[k].strip() for k in INPUT), f"{key}: incomplete row in {p['review_file']}")
    evidence(p)
    expect(p["brand"] in ("mcd", "kfc") and re.fullmatch("[A-Z]{2}", p["country"]),
           f"{key}: brand or country")
    expect(-90 <= float(p["lat"]) <= 90 and -180 <= float(p["lon"]) <= 180, f"{key}: coordinates")
    expect(p["action"] in ("add", "move", "edit") and p["precision"] in ("poi", "block", "building"),
           f"{key}: action or precision")
    flags = p["flags"].split("|")
    conflicting = {"poi", "block", "building"} - {p["precision"]}
    expect(len(set(flags)) == len(flags) and all(re.fullmatch("[a-z][a-z0-9_-]*", f) for f in flags)
           and conflicting.isdisjoint(flags), f"{key}: flags")
    if p["radius_m"]:
        radius = float(p["radius_m"])
        expect(math.isfinite(radius) and radius > 0, f"{key}: radius_m")
    expect(p["source"] in SOURCES and p["source_id"] == p["source_id"].strip(), f"{key}: source")
    if p["source"] == "denue":
        expect(p["country"] == "MX" and re.fullmatch(r"[1-9][0-9]+", p["source_id"])
               and p["precision"] == "block", f"{key}: DENUE reference")
    if p["source"] == "osm":
        expect(re.fullmatch(r"(node|way|relation)/[1-9][0-9]*", p["source_id"]), f"{key}: OSM ID")


def reconcile(old, removed, points):
    """Return one live row per ID. An explicit omit cannot also be a correction."""
    changed = set()
    for p in points:
        validate(p)
        key = p["id"]
        expect(key not in changed and key not in removed, f"{key}: conflicting decisions")
        changed.add(key)
        if p["action"] == "add":
            expect(key not in old and key == addition_id(p), f"{key}: addition ID")
            continue
        before = old.get(key)
        expect(before and before["brand"] == p["brand"], f"{key}: correction must match old brand and ID")
        km = distance(before, p)
        if p["action"] == "move":
            expect(km > 0, f"{key}: move without a location change")
            if km > 1:
                print(f"Review move: {key} {km:.3f} km")
        else:
            expect(km == 0 and any(before[k] != p[k] for k in ("name", "address", "city", "country")),
                   f"{key}: edit must change text only")
        removed[key] = {k: p.get(k, "") for k in REMOVE}
    live = {k: p for k, p in old.items() if k not in removed}
    live.update((p["id"], p) for p in points)
    for entry in removed.values():
        key, peer = entry["id"], entry["same_as"]
        expect((key in live) == (entry["action"] != "omit"), f"{key}: unpaired correction")
        expect(not peer or peer in live, f"{key}: missing retained counterpart {peer}")
    return live


def feature(p):
    return p["source"], p["source_id"]


def buildings(points):
    """Match geocoded areas to the frozen OSM shapes underlying their surveys."""
    surveys = (("field/harbour", "source_id"), ("cnmalls", "osm"), ("field/cnextra", "osm"),
               ("field/pkextra", "source_id"), ("field/highway", "source_id"))
    for directory, column in surveys:
        batch = [p for p in points if p["review_file"] == f"sources/{directory}/review.csv"]
        if not batch:
            continue
        shapes = {r[column]: from_wkt(r["wkt"]) for r in rows(SRC / directory / "geometry.csv")}
        sections = {}
        if directory == "field/highway":
            # At Puli one building spans both carriageways. The shop licences
            # refer to different sections on opposite sides of the motorway.
            sections = {r["site_id"]: r["building_id"] for r in rows(SRC / directory / "review.csv")
                        if r["licence"]}
        for p in batch:
            key = p["source_id"]
            shape = shapes.get(key)
            if key in sections:
                shape = shape.intersection(shapes[sections[key]])
            point = Point(float(p["lon"]), float(p["lat"]))
            kinds = ("building", "block") if directory in ("field/pkextra", "field/highway") else ("building",)
            expect(p["source"] == "osm" and p["precision"] in kinds and p["radius_m"]
                   and shape is not None and shape.is_valid and shape.contains(point)
                   and shape.centroid.distance(point) < 8e-8, p["id"] + ": area centroid")


def check_sources(old, points):
    """Check features, including aliases in the base and earlier additions."""
    targets = {feature(p): p for p in points}
    expect(len(targets) == len(points), "Two changes cite the same source feature")
    existing = {feature(p): p["id"] for p in old.values() if "source" in p}
    for key, p in targets.items():
        expect(key not in existing or existing[key] == p["id"], f"{key}: reused addition")
    # A review group can include several raw features. A different feature in
    # a group already promoted by an earlier edition is not a new site.
    promoted = {}
    links = {}
    for row in rows(BASE / "lineage.csv.gz"):
        key = feature(row)
        if key in existing:
            promoted[row["id"]] = existing[key]
        if key in targets:
            expect(key not in links, f"{key}: duplicate lineage")
            links[key] = row["id"]
    groups = set()
    own_features = set()
    for key, group in links.items():
        p = targets[key]
        owner = promoted.get(group, group if group in old else None)
        expect(owner in (None, p["id"]) and group not in groups, f"{key}: repeated group {group}")
        if owner == p["id"]:
            own_features.add(key)
        groups.add(group)
        if p["action"] == "add" and p["review_id"]:
            expect(p["review_id"] == group, f"{key}: review group {group} differs")
    raw = {feature(r): r for r in rows(BASE / "inputs/world.csv.gz") if feature(r) in targets}
    expect(raw.keys() == links.keys(), "Source features disagree with lineage")
    for key, p in targets.items():
        origin = raw.get(key)
        if origin:
            expect(origin["brand"] == p["brand"], f"{key}: raw brand")
            # Correcting the original provider's misplaced point can change
            # its coordinates. Restoring an unused POI keeps the frozen point.
            if key not in own_features:
                expect(all(p[k] == origin[k] for k in ("lat", "lon"))
                       and (origin["country"] or origin["geo_country"]) == p["country"],
                       f"{key}: raw position changed")
        else:
            expect(p["source"] not in {"fsq", "atp", "overture"}
                   and (p["action"] != "add" or not re.fullmatch("[km]-[0-9a-f]{13}", p["review_id"])),
                   f"{key}: missing frozen candidate")
    buildings(points)


def proximity(live, points):
    """Report every close pair involving a changed point, including exact ties."""
    if not points:
        return []
    all_points = list(live.values())
    tree = cKDTree(coords(all_points))
    near = tree.query_ball_point(coords(points), 2 * math.sin(.5 / R))
    messages = []
    seen = set()
    for p, neighbors in zip(points, near):
        for i in neighbors:
            q = all_points[i]
            pair = tuple(sorted((p["id"], q["id"])))
            if pair[0] == pair[1] or pair in seen:
                continue
            seen.add(pair)
            same = p["brand"] == q["brand"]
            meters = 1000 * distance(p, q)
            if same or meters <= 100:
                kind = "same brand" if same else "other brand"
                messages.append(f"Review proximity ({kind}): {pair[0]} {pair[1]} {meters:.2f} m")
    return sorted(messages)


def materialize(folder, write=False, reviews=(), conflicts=(), includes=()):
    old = master()
    removed = omissions(old, [*CONFLICTS, *conflicts], QUESTIONS)
    points = list(candidates(old, [*REVIEWS, *reviews], [*INCLUDES, *includes]))
    if SRC / "cnmalls/review.csv" in REVIEWS:
        reidentify(points, old, MATCHES)
    live = reconcile(old, removed, points)
    check_sources(old, points)
    for message in proximity(live, points):
        print(message)
    for name, fields, table in (("remove", REMOVE, removed.values()), ("extra", EXTRA, points)):
        data = csv_bytes(fields, sorted(table, key=lambda p: p["id"]))
        deliver(folder / f"{name}.csv", data, write)
    counts = Counter(p["brand"] for p in live.values())
    actions = Counter(p["action"] for p in points)
    print(f"{len(old)} - {len(removed)} + {len(points)} = {len(live)} IDs "
          f"({counts['kfc']} KFC, {counts['mcd']} McDonald's). "
          f"{actions['add']} additions, {actions['move']} moves, {actions['edit']} edits.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--output", type=Path, metavar="DIR")
    mode.add_argument("--check", type=Path, nargs="?", const=DEST, default=DEST, metavar="DIR")
    for option in ("reviews", "conflicts", "include"):
        cli.add_argument("--" + option, type=Path, action="append", default=[], metavar="PATH")
    args = cli.parse_args()
    materialize(args.output or args.check, args.output is not None, args.reviews, args.conflicts, args.include)
