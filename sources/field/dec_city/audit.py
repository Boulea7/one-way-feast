"""Count CN stop IDs strictly inside the land divisions named in the disclosures."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import shapely as sh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DISCLOSURES = ROOT / "sources/cn/disclosures.csv"
PARTS = HERE / "segments.json"
CACHE = Path.home() / ".cache/one-way-feast/qa/proof16/city"
ENDPOINT = "https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/"
BRANDS = ("mcd", "kfc")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def verified_file(cache, part, fetch):
    # A sparse local Parquet file is only valid for the row groups in the manifest.
    path = cache / (str(part["index"]) + ".parquet")
    size = part["size"]
    length, footer_hash = part["suffix"]
    ranges = [(size - length, size, footer_hash)] + [r[1:4] for r in part["rows"]]
    if not path.exists() and fetch:
        cache.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(b"PAR1")
            f.truncate(size)
    if not path.exists():
        raise FileNotFoundError(f"{path}: cache unavailable. Use --fetch to retrieve pinned ranges.")
    with path.open("r+b" if fetch else "rb") as f:
        require(path.stat().st_size == size and f.read(4) == b"PAR1", f"Wrong input: {path}")
        for start, end, digest in ranges:
            f.seek(start)
            chunk = f.read(end - start)
            if sha256(chunk).hexdigest() == digest:
                continue
            require(fetch and not any(chunk), f"Missing or invalid bytes at {path}:{start}")
            import requests
            headers = {"Range": f"bytes={start}-{end - 1}", "If-Match": '"' + part["etag"] + '"'}
            with requests.get(ENDPOINT + part["key"], headers=headers, timeout=90, stream=True) as r:
                require(r.status_code == 206, f"Expected HTTP 206, got {r.status_code}")
                payload = r.content
            require(sha256(payload).hexdigest() == digest, f"Range checksum at {start}")
            f.seek(start)
            f.write(payload)
    return path


def divisions(cities, cache, fetch):
    found = {}
    cols = ["id", "country", "class", "subtype", "names.common", "sources", "geometry"]
    for part in json.loads(PARTS.read_text(encoding="utf-8")):
        pf = pq.ParquetFile(verified_file(cache, part, fetch))
        for group, _, _, _, expected in part["rows"]:
            before = len(found)
            for row in pf.read_row_group(group, columns=cols).to_pylist():
                if row["country"] != "CN" or row["class"] != "land":
                    continue
                if row["subtype"] not in ("region", "county", "localadmin"):
                    continue
                city = dict(row["names"]["common"] or []).get("zh")
                if city not in cities:
                    continue
                require(city not in found, f"Ambiguous boundary: {city}")
                english = dict(row["names"]["common"] or []).get("en")
                require(english, "Missing English label for " + city)
                # The website uses Chinese and English names only.
                for src in row["sources"]:
                    prop = src["property"] or ""
                    if not prop.startswith("/properties/names/") or prop in (
                            "/properties/names/common/zh", "/properties/names/common/en"):
                        require((src["dataset"], src["license"]) == ("OpenStreetMap", "ODbL-1.0"), src)
                primary, = [x for x in row["sources"] if not x["property"]]
                poly = sh.from_wkb(row["geometry"])
                require(poly.is_valid and not poly.is_empty and poly.area > 0, city)
                found[city] = (poly, row["id"], row["subtype"], primary["record_id"], english)
            require(len(found) - before == expected, f"Changed city list in group {group}")
    return found


def classify(stops, areas, notes, additions, labels=None):
    ids, records, added, keys = set(), [], {}, []
    for r in rows(stops):
        if r["country"] != "CN":
            continue
        require(r["brand"] in BRANDS and r["id"] and r["id"] not in ids, r["id"])
        ids.add(r["id"])
        keys.append(r["id"])
        if r["id"] in additions:
            added[len(records)] = r["id"]
        records.append((r["brand"], float(r["lon"]), float(r["lat"])))
    xy = np.asarray([p[1:] for p in records], dtype=float).reshape(-1, 2)
    require(np.isfinite(xy).all() and (np.abs(xy) <= [180, 90]).all(), "Invalid point")
    names = sorted(areas)
    polygons = np.array([areas[city][0] for city in names])
    points = sh.points(xy)
    sh.prepare(polygons)
    i, j = sh.STRtree(polygons).query(points)
    inside = sh.contains(polygons[j], points[i])
    touching = sh.touches(polygons[j], points[i])
    hits = np.bincount(i[inside], minlength=len(points))
    edges = np.bincount(i[touching], minlength=len(points))
    counts = Counter()
    for p, a in zip(i[inside], j[inside]):
        if hits[p] == 1 and not edges[p]:
            counts[names[a], records[p][0]] += 1
            if labels is not None:
                labels[keys[p]] = names[a]
            if p in added:
                notes.setdefault(names[a], []).append(added[p])
    quality = {}
    for b in BRANDS:
        idx = np.array([brand == b for brand, _, _ in records], dtype=bool)
        quality[b] = dict(total=int(idx.sum()), assigned=sum(counts[c, b] for c in names),
                          outside=int((idx & (hits == 0) & (edges == 0)).sum()),
                          ambiguous=int((idx & ((hits > 1) | (edges > 0))).sum()))
        q = quality[b]
        require(q["total"] == q["assigned"] + q["outside"] + q["ambiguous"], b)
    return counts, quality


def audit(stops, cache, fetch=False):
    notices = list(rows(DISCLOSURES))
    cities = {r["city"]: int(r["rows"]) for r in notices}
    require(len(notices) == len(cities) == 314 and sum(cities.values()) == 8620, "Disclosure snapshot")
    areas = divisions(cities, cache, fetch)
    # stops.csv also contains action=add inherited from older editions.
    inputs = [stops, DISCLOSURES, PARTS]
    additions, corrected, withdrawals = set(), set(), {}
    old_counts = None
    if stops.parent.name == "fieldcheck":
        inputs.append(stops.with_name("extra.csv"))
        additions = {r["id"] for r in rows(inputs[-1])
                     if r["brand"] == "mcd" and r["country"] == "CN" and r["action"] == "add"}
        # An edit can change CN membership without changing coordinates (e.g. Zhuhai).
        corrected = {r["id"] for r in rows(inputs[-1])
                     if r["brand"] == "mcd" and r["action"] in {"move", "edit"}}
        # A closure or merge must not hide the additions made in the same city.
        previous = stops.parent.parent / "revised/stops.csv"
        inputs.append(stops.with_name("remove.csv"))
        omit = {r["id"] for r in rows(inputs[-1]) if r["action"] == "omit"}
        withdrawn = {r["id"] for r in rows(previous) if r["brand"] == "mcd"
                     and r["country"] == "CN" and r["id"] in omit}
        old_counts, _ = classify(previous, areas, withdrawals, withdrawn | corrected)
        require({k for v in withdrawals.values() for k in v} - corrected == withdrawn, "Unassigned removals")
    notes = {}
    labels = {} if stops.parent.name == "fieldcheck" else None
    counts, quality = classify(stops, areas, notes, additions | corrected, labels)
    require({k for v in notes.values() for k in v} - corrected == additions, "Unassigned disclosure additions")
    web, zero = [], []
    table = io.StringIO(newline="")
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow("city,notice_rows,mcd,mcd_minus_notice,kfc,subtype,division_area_id,osm_version".split(","))
    for city, notices in cities.items():
        m, k, gap = None, None, None
        area_id, subtype, ref = "", "", ""
        if city in areas:
            _, area_id, subtype, ref, _ = areas[city]
            m, k = counts[city, "mcd"], counts[city, "kfc"]
            gap = m - notices
            if m == 0 and notices > 0:
                zero.append(notices)
        writer.writerow([city, notices, m, gap, k, subtype, area_id, ref])
        row = dict(city=city, count=m, kfc=k)
        if stops.parent.name == "fieldcheck":
            # Compare region membership by ID before and after all corrections.
            after, before = set(notes.get(city, ())), set(withdrawals.get(city, ()))
            row["notes"] = sorted(after - corrected)
            row["removed"] = sorted(before - corrected)
            if (after - before) & corrected:
                row["incoming"] = sorted((after - before) & corrected)
            if (before - after) & corrected:
                row["outgoing"] = sorted((before - after) & corrected)
            require(m - old_counts[city, "mcd"] == len(after) - len(before), "Unexplained change in " + city)
        web.append(row)
    quality.update(matched_cities=len(areas), missing_cities=sorted(set(cities) - set(areas)),
                   zero_cities=len(zero), zero_notice_rows=sum(zero),
                   inputs={p.name: sha256(p.read_bytes()).hexdigest() for p in inputs})
    if stops.parent.name == "fieldcheck":
        quality["inputs"]["revised/stops.csv"] = sha256(previous.read_bytes()).hexdigest()
    results = {".json": json.dumps(web, ensure_ascii=False, separators=(",", ":")) + "\n",
               ".csv": table.getvalue(),
               "-summary.json": json.dumps(quality, ensure_ascii=False, indent=2) + "\n"}
    if labels is not None:
        lines = io.StringIO(newline="")
        output = csv.writer(lines, lineterminator="\n")
        output.writerow(("id", "division", "english"))
        output.writerows((key, area, areas[area][4]) for key, area in sorted(labels.items()))
        results["-areas.csv"] = lines.getvalue()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stops", type=Path, default=ROOT / "data/revised/stops.csv")
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--fetch", action="store_true", help="retrieve missing Overture blocks")
    parser.add_argument("--write", action="store_true", help="write edition outputs instead of checking")
    args = parser.parse_args()
    edition = args.stops.parent.name
    require(edition in {"fieldcheck", "revised"} and args.stops.name == "stops.csv", args.stops)
    result = audit(args.stops, args.cache, args.fetch)
    for suffix, text in result.items():
        path = HERE / (edition + suffix)
        data = text.encode("utf-8")
        if args.write:
            path.write_bytes(data)
        require(path.read_bytes() == data, f"Mismatch: {path}")
    print(edition, result["-summary.json"])


if __name__ == "__main__":
    main()
