"""Carry recent locator exclusions to the matching phase, without copying contact fields."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sources.atp.collect import read_features, extract, BRANDS, SPIDER
from tools.snapshot import write_gz


def run(cache, output):
    seen, records = set(), []
    def ingest(stream, spider):
        for date, f in read_features(stream, True):
            if f["id"] in seen:
                continue
            seen.add(f["id"])
            reason = Counter()
            if extract(f, spider, date, reason) or not reason:
                continue
            label = next(iter(reason))
            if label not in ("closed", "satellite counter", "McCafé", "non-store or placeholder coordinates"):
                continue
            place = f.get("geometry") or {}
            xy = place["coordinates"] if place.get("type") == "Point" else ("","")
            brand = BRANDS.get(f["properties"].get("brand:wikidata"), "mcd")
            records.append(dict(source_id="atp:"+f["id"],brand=brand,lat=xy[1],lon=xy[0],updated=date,reason=label))
    with ZipFile(cache/"output.zip") as archive:
        for name in sorted(archive.namelist()):
            spider = Path(name).stem
            if name.startswith("output/") and name.endswith(".geojson") and (SPIDER.match(spider) or spider=="kbp_foods_us"):
                with archive.open(name) as stream:
                    ingest(stream,spider)
    for line in (ROOT/"sources/atp/members.txt").read_text().splitlines():
        run, spider, size, digest = line.split()
        with (cache/"prior"/run/(spider+".geojson")).open("rb") as stream:
            ingest(stream,spider)
    print(Counter(r["reason"] for r in records))
    write_gz(output, list(records[0]),sorted(records,key=lambda r:r["source_id"]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("--output", type=Path, default=ROOT/"sources/atp/negative.csv.gz")
    args = cli.parse_args()
    run(args.cache,args.output)
