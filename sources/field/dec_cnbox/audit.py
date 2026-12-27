"""Compare public disclosure rows to the union of conservative city envelopes. Offline."""
import argparse
import csv
import gzip
from hashlib import sha256
from itertools import combinations
import io
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("FEAST_ROOT", HERE.parents[2]))
DEFAULT = ROOT/"data/revised/stops.csv"
RAW = ROOT/"data/inputs/world.csv.gz"
NOTICES = ROOT/"sources/cn/disclosures.csv"
EXTENTS = HERE/"extents.csv"
BRANDS = ("mcd", "kfc")
UNION = "四城并集"
PADS = (0, 3, 6)  # integer arcminutes per side


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt",
            encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def verify_titles(cache, official):
    sys.path.insert(0, str(ROOT))
    from sources.cn.disclosures import Directory, sha
    directory = Directory(cache, False)
    for city, record in official.items():
        pages = int(record["pages"])
        rows = []
        for p in range(1, pages+1):
            page = directory.get(city, p)
            if page["last"] != pages:
                raise ValueError(city)
            rows.extend(page["rows"])
        digest = sha(json.dumps(rows, separators=(",", ":")))
        if len(rows) != int(record["rows"]) or record["digest"] != digest:
            raise ValueError(city)
        if city == "昌都市" and not (len(rows) == 1 and rows[0][0] == sha("麦当劳昌都茶马广场餐厅")):
            raise ValueError("Branch name changed")
    print("Verified city digests and the Chamdo branch name against offline snapshots.")


def minutes(dm):
    d, m = divmod(int(dm), 100)
    if not (0 <= d <= 180 and 0 <= m < 60):
        raise ValueError(dm)
    return d*60 + m


def envelope(r, pad):
    w, e, s, n = [minutes(r[k + "_dm"]) for k in ("west", "east", "south", "north")]
    if w >= e or s >= n:
        raise ValueError(r)
    return (w-pad)/60, (e+pad)/60, (s-pad)/60, (n+pad)/60


def touches(a, b):
    return max(a[0], b[0]) <= min(a[1], b[1]) and max(a[2], b[2]) <= min(a[3], b[3])


def memberships(path, windows, raw=False):
    inside = {(c, pad, b): set() for c, pad in windows for b in BRANDS}
    seen = set()
    hk = set()
    for r in read(path):
        key = (r["source"], r["source_id"]) if raw else r["id"]
        x, y, b = float(r["lon"]), float(r["lat"]), r["brand"]
        if (not key or key in seen or b not in BRANDS
                or not (-180 <= x <= 180 and -90 <= y <= 90)):
            raise ValueError(f"Invalid input row {key!r}")
        seen.add(key)
        if not raw and r["country"] == "HK":
            hk.add(key)
        for (city, pad), (w, e, s, n) in windows.items():
            if w <= x <= e and s <= y <= n:
                inside[city, pad, b].add(key)
    return inside, len(seen), hk


def audit(stops, cache):
    cities = {r["city"]: r for r in read(EXTENTS)}
    four = [c for c in cities if cities[c]["group"] == "four"]
    if len(four) != 4:
        raise ValueError("Expected four comparison cities")
    official = {r["city"]: r for r in read(NOTICES) if r["city"] in cities}
    if cache:
        verify_titles(cache, official)
    windows = {(c, p): envelope(r, p) for c, r in cities.items() for p in PADS}
    chosen, size, hk = memberships(stops, windows)
    candidates, nraw, _ = memberships(RAW, windows, True)
    output = []
    for pad in PADS:
        intersections = [[a,b] for a,b in combinations(four, 2)
                         if touches(windows[a,pad], windows[b,pad])]
        for b in BRANDS:
            for group in [*cities, UNION]:
                members = four if group == UNION else [group]
                subset = [chosen[c,pad,b] for c in members]
                union = set().union(*subset)
                count = len(union)
                source_count = len(set().union(*(candidates[c,pad,b] for c in members)))
                notices = None
                if b == "mcd" and all(c in official for c in members):
                    notices = sum(int(official[c]["rows"]) for c in members)
                rec = official.get(group, {}) if b == "mcd" else {}
                output.append(dict(city=group, brand=b, padding_deg=f"{pad/60:.2f}",
                                   notice_rows="" if notices is None else notices, stops=count,
                                   stops_minus_notice="" if notices is None else count-notices,
                                   raw_rows=source_count, hk_stops=len(union & hk),
                                   overlaps=len(intersections) if group == UNION else "",
                                   double_counts=sum(map(len,subset))-count if group == UNION else "",
                                   notice_digest=rec.get("digest",""), notice_url=rec.get("url","")))
                if group == UNION and b == "mcd":
                    print(f"padding {pad/60:.2f}°, {len(intersections)} intersecting pairs, "
                          f"{notices} notices, {count} stops, {source_count} raw rows")
    s = io.StringIO()
    w = csv.DictWriter(s, fieldnames=list(output[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(output)
    fingerprints = {k: sha256(f.read_bytes()).hexdigest() for k, f in
                    [("stops",stops), ("candidates",RAW), ("notices",NOTICES), ("notice_meta", NOTICES.with_suffix(".json")),
                     ("extents",EXTENTS)]}
    meta = dict(stop_count=size, candidate_rows=nraw, union=four, sha256=fingerprints,
                disclosure_dates_utc=json.loads(NOTICES.with_suffix(".json").read_text())["dates_utc"],
                csv_sha256=sha256(s.getvalue().encode()).hexdigest())
    return s.getvalue(), json.dumps(meta, ensure_ascii=False, indent=2)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stops", type=Path, default=DEFAULT)
    parser.add_argument("--notices", type=Path, help="Optional local public-notice cache")
    parser.add_argument("--output", type=Path, help="Write CSV and sibling JSON. Without this flag, verify the CSV for the supplied edition.")
    args = parser.parse_args()
    csv_text, provenance = audit(args.stops, args.notices)
    edition = args.stops.parent.name
    if not args.output and edition not in ('revised', 'fieldcheck'):
        parser.error("Specify --output for an unrecognised input directory")
    dest = args.output or HERE/(edition + ".csv")
    if dest.suffix != ".csv":
        parser.error("Output must end with .csv")
    for f, text in ((dest, csv_text),(dest.with_suffix(".json"), provenance)):
        if args.output:
            if f.resolve() in {p.resolve() for p in (args.stops, RAW, NOTICES, NOTICES.with_suffix(".json"), EXTENTS)}:
                raise ValueError("Output would overwrite input")
            f.write_bytes(text.encode())
        elif f.read_bytes() != text.encode():
            raise ValueError(f"Mismatch in {f.name}")
    print("Wrote" if args.output else "Verified", dest.name, "and provenance.")


if __name__ == "__main__":
    main()
