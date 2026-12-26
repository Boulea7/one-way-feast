"""Rebuild the Osaka City permit check offline. No writes outside this folder."""
import argparse
import csv
import hashlib
import io
import math
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = {
    "260930zenku.csv": "b40b25688110ce6e7e6cbf29cacf45481ec4b4fa97066e746d6040e628d0cc8f",
    "27127-24.0a.zip": "4225fc44120fb20bd0c422609c9e5ac2da56eef353dbf2a6da39694033ef9a2f",
}


def save(name, rows):
    with (HERE / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def extract(directory):
    for name, digest in FILES.items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected snapshot: {name}")
    sites = defaultdict(list)
    with (directory / "260930zenku.csv").open(encoding="cp932", newline="") as f:
        for row in csv.DictReader(f):
            if row["業種分類"] != "飲食店営業":
                continue
            name = "".join(unicodedata.normalize("NFKC", row["屋号"]).lower().split())
            if "マクドナルド" in name or "mcdonald" in name:
                brand = "mcd"
            elif "ケンタッキー" in name or "kfc" in name:
                brand = "kfc"
            else:
                continue
            # In the pinned City of Osaka snapshot, these headers are reversed.
            lat, lon = row["経度"], row["緯度"]
            if not (34.5 < float(lat) < 34.9 and 135.3 < float(lon) < 135.7):
                raise ValueError(row["No"])
            sites[brand, row["営業所所在地"], lat, lon].append(row["No"])
    permits = [
        dict(brand=brand, address=address, lat=lat, lon=lon,
             ids="|".join(sorted(set(ids))), records=len(ids))
        for (brand, address, lat, lon), ids in sorted(sites.items())
    ]
    with zipfile.ZipFile(directory / "27127-24.0a.zip") as archive:
        raw = archive.read("27127-24.0a/27127_2025.csv").decode("cp932")
    block, = (r for r in csv.DictReader(io.StringIO(raw))
              if r["市区町村名"] == "大阪市北区" and r["大字・丁目名"] == "錦町"
              and r["街区符号・地番"] == "3" and r["代表フラグ"] == "1")
    # Manually verified brand page. Only the current address uses the MLIT block.
    addition = dict(brand="mcd", lat=block["緯度"], lon=block["経度"], country="JP",
                    region="大阪府", city="大阪市北区", address="錦町3-6",
                    name="マクドナルド · 天満駅前店", ref="27852", precision="block",
                    url="https://map.mcdonalds.co.jp/map/27852")
    save("permits.csv", permits)
    save("additions.csv", [addition])


def distance(a, b):
    p, q = math.radians(float(a["lat"])), math.radians(float(b["lat"]))
    delta = math.radians(float(a["lon"]) - float(b["lon"]))
    h = math.sin((p-q)/2)**2 + math.cos(p)*math.cos(q)*math.sin(delta/2)**2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))


def compare():
    stores = defaultdict(list)
    with (HERE.parents[1] / "data/stores.csv").open(encoding="utf-8", newline="") as f:
        for store in csv.DictReader(f):
            if store["country"] == "JP":
                stores[store["brand"]].append(store)
    print("JP:", {brand: len(rows) for brand, rows in stores.items()})
    output = []
    for source, key in [("permits", "ids"), ("additions", "ref")]:
        with (HERE / f"{source}.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        print(source, Counter(r["brand"] for r in rows))
        for point in rows:
            brand = point["brand"]
            metres, nearest = min((distance(point, s), s["id"]) for s in stores[brand])
            output.append(dict(source=source, brand=brand, ids=point[key],
                               nearest_id=nearest, metres=f"{metres:.2f}"))
    save("nearest.csv", sorted(output, key=lambda row: -float(row["metres"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path, help="Directory containing both pinned downloads")
    args = parser.parse_args()
    if args.extract:
        extract(args.extract)
    compare()
