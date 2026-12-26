"""Check the ChinaTravel sample online, or compare against the route offline."""
import argparse
import csv
import gzip
import hashlib
import math
import re
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REVISION = "2a59328eccab17df86e5201f2d238ddede7f2b5f"
BASE = f"https://huggingface.co/datasets/LAMDA-NeSy/ChinaTravel-Sandbox/resolve/{REVISION}/data/zh/"
SHA256 = {
    "restaurants": "781893f1f8ae74af3dae2176b60665d12be41990163b25c579eff2ad84f3aaa9",
    "poi": "2c0cde306e15add7462fc0991ced1b133ca87277f842937a561538e1d101ecfd",
}
BRANDS = re.compile("麦当劳|麥當勞|肯德基|McDonald|KFC", re.I)


def extract(table):
    import pyarrow as pa
    import pyarrow.parquet as pq

    with urlopen(BASE + table + ".parquet", timeout=30) as response:
        data = response.read(1_000_000)
    if hashlib.sha256(data).hexdigest() != SHA256[table]:
        raise ValueError(f"Unexpected checksum for {table}")
    rows = pq.read_table(pa.BufferReader(data)).to_pylist()
    hits = [r for r in rows if BRANDS.search(r["name"])]
    print(table, len(hits), "/", len(rows))
    return hits


def verify(sample):
    hits = extract("restaurants")
    poi = extract("poi")
    keys = ("city", "name", "lat", "lon")
    expected = [{key: str(r[key]) for key in sample[0]} for r in hits]
    if sample != expected:
        raise ValueError("Sample differs from restaurant table")
    if sorted(tuple(r[k] for k in keys) for r in hits) != sorted(tuple(r[k] for k in keys) for r in poi):
        raise ValueError("POI index and restaurant table differ")


def distance(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    h = math.sin((lat1 - lat2) / 2) ** 2
    h += math.cos(lat1) * math.cos(lat2) * math.sin((lon1 - lon2) / 2) ** 2
    return 12742017.6 * math.asin(math.sqrt(h))


def compare(sample, candidates):
    from coord_convert.transform import wgs2bd, wgs2gcj

    root = HERE.parents[1] / "data"
    if candidates:
        source = gzip.open(root / "inputs/world.csv.gz", "rt", encoding="utf-8")
    else:
        source = (root / "stores.csv").open(encoding="utf-8")
    with source as f:
        stores = [
            (r["source_id" if candidates else "id"], float(r["lon"]), float(r["lat"]))
            for r in csv.DictReader(f)
            if r["brand"] == "mcd" and (candidates or r["country"] == "CN")
        ]
    for label, project in [("raw", lambda x, y: (x, y)), ("GCJ-02", wgs2gcj), ("BD-09", wgs2bd)]:
        points = [(key, project(x, y)) for key, x, y in stores]
        for r in sample:
            point = float(r["lon"]), float(r["lat"])
            metres, key = min((distance(point, xy), key) for key, xy in points)
            print(label, r["name"], key, round(metres), "m")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--verify-source", action="store_true", help="fetch the two pinned Parquet tables")
    modes.add_argument("--candidates", action="store_true", help="compare to the full candidate file")
    args = parser.parse_args()
    with (HERE / "restaurants.csv").open(encoding="utf-8") as f:
        sample = list(csv.DictReader(f))
    if args.verify_source:
        verify(sample)
    else:
        compare(sample, args.candidates)
