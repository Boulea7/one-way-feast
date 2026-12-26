"""Freeze redistributable inputs. Splitting this step keeps the route build offline."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
import re
import unicodedata

import numpy as np

if __package__:
    from .geography import classify, DIGEST, URL
else:
    from geography import classify, DIGEST, URL

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = "source source_id brand lat lon country region city address name confidence updated ref".split()
STRIP = re.compile(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069\ufeff]")
CONTACT = re.compile(r"(?:https?://|www\.|\S+@\S+\.\S+|(?:\+?\d[ ()-.]*){10,})", re.I)


def safe(s):
    s = " ".join(STRIP.sub(" ", unicodedata.normalize("NFC", s or "")).split())
    return "" if s.startswith(("=", "+", "@", "-")) or CONTACT.search(s) else s[:240]


def write_gz(path, fields, rows):
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
        with io.TextIOWrapper(gz, encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def freeze(sources, cache, output):
    records, hashes, seen = [], {}, set()
    for src in sources:
        path = cache / src / "candidates.csv"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open(encoding="utf-8-sig", newline="") as inp:
            data = csv.DictReader(inp)
            if data.fieldnames != COLUMNS:
                raise ValueError((src, data.fieldnames))
            for row in data:
                # Prefix URL-safe ATP hashes so hyphen-leading IDs stay text in a spreadsheet.
                if src == "atp":
                    row["source_id"] = "atp:" + row["source_id"]
                key = (src, row["source_id"])
                if (row["source"] != src or key in seen or not key[1] or row["brand"] not in ("kfc", "mcd")
                        or STRIP.search(key[1]) or key[1].startswith(("=", "+", "@", "-"))):
                    raise ValueError(f"Check candidate key {key!r}")
                seen.add(key)
                lat, lon = float(row["lat"]), float(row["lon"])
                if not (-90 <= lat <= 90 and -180 <= lon <= 180 and (lat or lon)):
                    raise ValueError(f"Invalid coordinate {key!r}")
                row["lat"], row["lon"] = f"{lat:.7f}", f"{lon:.7f}"
                row["country"] = row["country"].strip().upper()
                if not re.fullmatch("[A-Z]{2}", row["country"]):
                    row["country"] = ""
                if row["confidence"] and not 0 <= float(row["confidence"]) <= 1:
                    raise ValueError(f"Check confidence {key!r}")
                if row["updated"] and not re.fullmatch(r"\d{4}(-\d{2}){0,2}", row["updated"][:10]):
                    raise ValueError(f"Check date {key!r}")
                row["updated"] = row["updated"][:10]
                for k in ("name", "city", "region", "address", "ref"):
                    row[k] = safe(row[k])
                records.append(row)
        hashes[src] = digest
    records.sort(key=lambda x: (x["source"], x["source_id"]))
    x = np.array([(float(r["lat"]), float(r["lon"])) for r in records])
    area, near = classify(x[:,0], x[:,1], cache / "geo")
    for record, code, coast in zip(records, area, near):
        record["geo_country"] = str(code)
        record["coastal"] = "1" if coast else ""
    output.mkdir(parents=True, exist_ok=True)
    archive = output / "world.csv.gz"
    write_gz(archive, COLUMNS + ["geo_country", "coastal"], records)
    if "atp" in sources:
        unlocated = cache / "atp" / "unlocated.csv"
        hashes["atp_unlocated"] = hashlib.sha256(unlocated.read_bytes()).hexdigest()
        with unlocated.open(encoding="utf-8-sig", newline="") as f:
            addresses = list(csv.DictReader(f))
        for r in addresses:
            if r["lat"] or r["lon"] or r["brand"] not in ("kfc", "mcd"):
                raise ValueError("Unexpected address-only record")
            r["source_id"] = "atp:" + r["source_id"]
            for field in ("name", "city", "region", "address", "ref"):
                r[field] = safe(r[field])
        write_gz(output / "unlocated.csv.gz", COLUMNS, addresses)
    summary = {"raw_sha256": hashes, "territories": {"url":URL,"sha256":DIGEST},
               "rows":dict(sorted(Counter(r["source"] + "/" + r["brand"] for r in records).items())),
               "archive_sha256":hashlib.sha256(archive.read_bytes()).hexdigest()}
    (output / "snapshot.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cache", type=Path)
    ap.add_argument("--sources", nargs="+", default=["atp", "osm", "overture", "fsq"])
    ap.add_argument("--output", type=Path, default=ROOT / "data/inputs")
    args = ap.parse_args()
    freeze(args.sources, args.cache, args.output)
