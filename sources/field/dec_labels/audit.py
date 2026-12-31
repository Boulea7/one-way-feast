"""Check display-only labels for the field-check edition, independently of the route solver."""
import argparse
from collections import Counter
import csv
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from sources.field.dec_sites.mapcheck import PBF, STAMP
from tools.verify import distance, expect

CITY = HERE.parent / "dec_city"
NAMES = {"mcd": "麦当劳", "kfc": "肯德基"}


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def replay(archive, branches, stops):
    import osmium

    with archive.open("rb") as fp:
        expect(file_digest(fp, "sha256").hexdigest() == PBF, "Wrong OSM snapshot")
    ids = {int(r["source"][5:]): r for r in branches}
    proc = osmium.FileProcessor(archive, osmium.osm.NODE, thread_pool=osmium.io.ThreadPool(1, 4))
    expect(proc.header.get("osmosis_replication_timestamp") == STAMP, "Wrong extract date")
    seen = set()
    for obj in proc.with_filter(osmium.filter.IdFilter(sorted(ids))):
        row = ids[obj.id]
        expect(obj.id not in seen and obj.version == int(row["version"])
               and obj.timestamp.date().isoformat() == row["changed"], row["source"])
        expect(obj.tags.get("branch") == row["branch"] and obj.tags.get("name") == NAMES[row["brand"]]
               and obj.tags.get("amenity") == "fast_food", "OSM label " + row["source"])
        expect(distance(dict(lat=obj.location.lat, lon=obj.location.lon), stops[row["id"]]) <= .0001,
               "OSM coordinate " + row["source"])
        seen.add(obj.id)
    expect(seen == set(ids), "Unreplayed OSM branches")


def check_areas(stops, comparison, english):
    levels = ("region", "county", "localadmin", "locality")
    areas = read(HERE / "areas.csv")
    members = read(HERE / "membership.csv")
    by_ref = {r["osm_version"]: r for r in areas}
    expect(len(areas) == len(by_ref) == len({r["division_area_id"] for r in areas}) == 2867, "Area dictionary")
    expect({r["id"] for r in members} == stops.keys() and len(members) == len(stops), "Incomplete label index")
    expect({m[l] for m in members for l in levels if m[l]} == by_ref.keys(), "Orphan relation")
    counts = Counter()
    for m in members:
        labels = {}
        for level in levels:
            ref = m[level]
            if not ref:
                continue
            item = by_ref[ref]
            expect(item["level"] == level and item["zh"] and re.fullmatch(r"r\d+@\d+", ref), ref)
            expect(item["en"] or level == "locality", ref)
            counts[level] += 1
            labels[item["zh"]] = item["en"]
        key = m["id"]
        expect(labels, "Empty area set " + key)
        # Pingtan intersects two county-level records in this larger screen.
        # Suppress that level, even though the smaller study has just one match.
        if key == "m-e04229c85bf7f":
            expect(not m["county"] and "平潭县" in labels, "Pingtan overlap")
        elif key in comparison:
            zh = comparison[key]
            expect(labels.get(zh) == english[zh], "Area comparison " + key)
    expect(counts == dict(zip(levels, (7129, 5708, 6967, 4013))), "Unexpected administrative counts")
    print(f"{len(members)} search entries, {len(areas)} areas", dict(counts))


def audit(archive=None):
    registry = ROOT / "data/fieldcheck/stops.csv"
    summary = json.loads((CITY / "fieldcheck-summary.json").read_text())
    with registry.open("rb") as fp:
        expect(file_digest(fp, "sha256").hexdigest() == summary["inputs"]["stops.csv"],
               "Rebuild the district screen for the current register")
    stops = {p["id"]: p for p in read(registry) if p["country"] == "CN"}
    empty = {k for k, p in stops.items() if not p["city"]}
    areas = read(CITY / "fieldcheck-areas.csv")
    labels = {e["id"]: e["division"] for e in areas}
    expect(len(empty) == 3982 and labels.keys() <= stops.keys() and len(areas) == len(labels) == 7116,
           "Only index points with one unique assignment")
    missing = empty & labels.keys()
    expect(len(missing) == 3965 and len({labels[k] for k in missing}) == 227, "Missing cities")
    names = {e["city"] for e in read(CITY / "fieldcheck.csv")}
    english = {e["division"]: e["english"] for e in areas}
    expect(english.keys() <= names and len(english) == 288
           and all(e["english"] and e["english"] == english[e["division"]] for e in areas), "Area names")
    groups = Counter((labels[k], stops[k]["brand"]) for k in labels)
    for r in read(CITY / "fieldcheck.csv"):
        for brand in NAMES:
            expect(groups[r["city"], brand] == int(r[brand]), "Stop counts " + r["city"])
    check_areas(stops, labels, english)
    branches = read(HERE / "branches.csv")
    with gzip.open(ROOT / "data/lineage.csv.gz", "rt", encoding="utf-8", newline="") as src:
        anchors = {e["id"]: e["source_id"] for e in csv.DictReader(src)
                   if e["id"] in stops and e["source"] == "osm" and e["disposition"] == "anchor"}
    expect(len({e["id"] for e in branches}) == len({e["source"] for e in branches}) == len(branches) == 253,
           "Duplicate or missing label")
    expect(Counter(r["brand"] for r in branches) == {"kfc": 172, "mcd": 81}, "Branch counts")
    for r in branches:
        k = r["id"]
        expect(anchors.get(k) == r["source"] and re.fullmatch(r"node/[1-9]\d*", r["source"]),
               "Missing OSM anchor " + k)
        expect(stops[k]["brand"] == r["brand"] and stops[k]["name"] == NAMES[r["brand"]]
               and 3 <= len(r["branch"]) <= 36 and re.search("[一-龥]", r["branch"])
               and r["branch"].endswith(("餐厅", "店")) and int(r["version"]) > 0, "Name " + k)
    from sources.field.dec_labels.rail import check as rail_check
    rail_check()
    if archive:
        replay(archive, branches, stops)
    print(f"{len(areas)} administrative labels and {len(branches)} OSM branch labels verified."
          + (" Replayed the pinned OSM extract." if archive else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pbf", type=Path, help="Replay the published branch tags from the pinned China extract")
    audit(parser.parse_args().pbf)
