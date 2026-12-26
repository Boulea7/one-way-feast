"""UK Food Standards Agency national extract and offline coordinate check."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
STORES = HERE.parents[1] / "data/stores.csv"
CACHE = Path.home() / ".cache/one-way-feast/fsa"
URL = "https://safhrsprodstorage.blob.core.windows.net/opendatafileblobstorage/FHRS_All_en-GB.csv"
LANDING = "https://ratings.food.gov.uk/open-data"
POINTS = HERE / "uk.csv"
META = HERE / "source.json"
RADIUS = 6371008.8
LIMIT = 1000
PATTERNS = {
    "mcd": re.compile(r"\bmc\W*donald", re.I),
    "kfc": re.compile(r"\b(?:k\W*f\W*c\b|kentucky\s+fried\s+chicken)", re.I),
}


MCD_NAME = re.compile(r"\bmc\W*donald(?:\W?s\b|\s+restaurant|$)", re.I)
EXCLUDE = re.compile(
    r"ronald|old mc|ice cream|bakers|coffee shop|delivery kitchen|fish & chip", re.I,
)


def excluded_name(brand, name):
    if EXCLUDE.search(name):
        return True
    if brand == "mcd":
        return not MCD_NAME.search(name) or bool(re.search(r".+\bmc\W*donald$", name, re.I))
    return False


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download():
    CACHE.mkdir(parents=True, exist_ok=True)
    for url, name in [(LANDING, "index.html"), (URL, "all.csv")]:
        cmd = ["curl", "-fsSL", "--max-time", "600"]
        if url == URL:
            cmd += ["-D", str(CACHE / "headers")]
        subprocess.run([*cmd, "-o", str(CACHE / name), url], check=True)


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fields, lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def save(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def extract():
    page = (CACHE / "index.html").read_text()
    published, expected = re.search(
        re.escape(URL) + r'".*?</td><td>([^<]+)</td><td>(\d+)</td>',
        page, re.S).groups()
    headers = (CACHE / "headers").read_text()
    raw = CACHE / "all.csv"
    if int(re.search(r"(?im)^Content-Length: (\d+)", headers)[1]) != raw.stat().st_size:
        raise ValueError("Incomplete download")
    rows = []
    excluded = Counter()
    with raw.open(encoding="utf-8-sig", newline="") as f:
        for count, r in enumerate(csv.DictReader(f), 1):
            name = r["BusinessName"]
            for brand, pattern in PATTERNS.items():
                if not pattern.search(name):
                    continue
                if excluded_name(brand, name.strip()):
                    excluded[brand] += 1
                    continue
                lat, lon = r["Latitude"], r["Longitude"]
                if not (lat and lon and 49 <= float(lat) <= 61 and -9 <= float(lon) <= 2):
                    lat = lon = ""
                rows.append(dict(fhrsid=r["FHRSID"], brand=brand, lat=lat, lon=lon))
    if count != int(expected) or len({r["fhrsid"] for r in rows}) != len(rows):
        raise ValueError("National row count changed or ambiguous FHRSID")
    write_csv(POINTS, ["fhrsid", "brand", "lat", "lon"], sorted(rows, key=lambda r: int(r["fhrsid"])))
    save(META, dict(source=LANDING, url=URL, national_rows=count, updated=published, excluded=dict(excluded),
                    downloaded=re.search(r"(?im)^Date: (.+)", headers)[1],
                    last_modified=re.search(r"(?im)^Last-Modified: (.+)", headers)[1],
                    bytes=raw.stat().st_size, sha256=sha(raw), extract_sha256=sha(POINTS)))


def xyz(rows):
    lat, lon = np.radians([(float(r["lat"]), float(r["lon"])) for r in rows]).T
    return np.column_stack((np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)))


def compare(left, right, brand, origin, key, far):
    chord, idx = cKDTree(xyz(right)).query(xyz(left), workers=1)
    d = 2 * RADIUS * np.arcsin(np.clip(chord / 2, 0, 1))
    for i in np.flatnonzero(d > LIMIT):
        far.append(dict(brand=brand, origin=origin, id=left[i][key], distance_m=round(float(d[i]), 2)))
    return dict(rows=len(left), distinct_nearest_ids=len(set(idx)), median_m=round(float(np.median(d)), 2),
                p95_m=round(float(np.percentile(d, 95)), 2), max_m=round(float(d.max()), 2),
                over_m={str(x): int((d > x).sum()) for x in (100, 250, 500, LIMIT, 5000)})


def audit():
    if sha(POINTS) != json.loads(META.read_text())["extract_sha256"]:
        raise ValueError("Extract checksum mismatch")
    with POINTS.open(encoding="utf-8") as f:
        points = list(csv.DictReader(f))
    with STORES.open(encoding="utf-8") as f:
        stores = [r for r in csv.DictReader(f) if r["country"] == "GB"]
    summary = {"stores_sha256": sha(STORES), "uk_sha256": sha(POINTS)}
    far = []
    for brand in PATTERNS:
        all_rows = [r for r in points if r["brand"] == brand]
        valid = [r for r in all_rows if r["lat"] and r["lon"]]
        local = [r for r in stores if r["brand"] == brand]
        coords = Counter((float(r["lat"]), float(r["lon"])) for r in valid)
        summary[brand] = dict(fsa_rows=len(all_rows), missing_coords=len(all_rows)-len(valid),
                              shared_coordinate_rows=sum(n for n in coords.values() if n > 1),
                              fsa_to_stores=compare(valid, local, brand, "fsa", "fhrsid", far),
                              stores_to_fsa=compare(local, valid, brand, "stores", "id", far))
    write_csv(HERE / "far.csv", ["brand", "origin", "id", "distance_m"],
              sorted(far, key=lambda r: -r["distance_m"]))
    save(HERE / "summary.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--download", action="store_true", help="Replace the cached national file and published extract")
    mode.add_argument("--extract", action="store_true", help="Rebuild extract from cached national file")
    args = parser.parse_args()
    if args.download:
        download()
    if args.download or args.extract:
        extract()
    audit()
