"""Build the v1.9.2 archives and standalone ticket PDF. No uploads.

Run from a Git checkout with --output DIR. Add --check for read-only validation
against the current files, regenerated routes and external SHA256SUMS.
"""
import argparse
import base64
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import export_fieldcheck as routes, package_release as release
from tools.verify import expect

SUMS = "SHA256SUMS"
TICKETS = "one-way-feast-tickets.pdf"
DATA = "data/fieldcheck/"
PAIRS = "web/src/pair-records.json"
SUPPLEMENT = "web/src/pair-supplement.json"
REQUIRED = {
    *routes.trips.LICENSES, "requirements.txt", "data/revised/stops.csv",
    "studio/satara/measure.py", "report/satara.jpg", "report/mx.jpg",
    "tools/fieldcheck.py", "tools/field_sources.py", "tools/export_fieldcheck.py",
    "tools/package_fieldcheck.py", "tests/test_fieldcheck.py", "tests/test_export_fieldcheck.py",
    "tests/test_package_fieldcheck.py", "solver/followup/README.md", "solver/followup/run.py",
    "solver/followup/polish.py", "solver/followup/test_run.py", "solver/followup/island.py",
    "tests/test_directory_reviews.py", "sources/br/candidates.csv", "sources/br/malls.csv", "sources/br/review.csv",
    "sources/regional/citations.py", "sources/regional/citations.csv", "sources/regional/citations.md",
    "sources/field/base181.py", "sources/field/base190.py", "sources/field/base191.py", PAIRS, SUPPLEMENT,
    *(f"sources/field/dec_centres/{country}/{name}" for country in ("india", "vn", "ae")
      for name in ("README.md", "verify.py", "places.geojson", "review.csv")),
    *(f"sources/field/dec_{batch}/{name}" for batch, files in {
        "locator26": "README.md audit.py geometry.py fetch.py snapshot.py members.txt collections.csv "
                     "delta.csv.gz stable.csv.gz trace.csv excluded.csv review.csv map.geojson map.ql "
                     "parcels.geojson parcels.txt checks.csv extra.csv remove.csv",
        "corners": "README.md audit.py blocks.json streets.ql",
        "japan": "README.md audit.py announcement.csv crosswalk.csv extra.csv historic.csv remove.csv review.csv",
        "counter": "README.md audit.py checks.csv documents.csv evidence.csv extra.csv places.geojson review.csv",
        "shopfront": "README.md audit.py checks.csv evidence.csv extra.csv places.geojson review.csv",
        "tianning": "README.md audit.py checks.csv months.csv records.csv sites.geojson",
        "coffee": "README.md audit.py cities.csv index.csv summary.json",
        "host": "README.md audit.py checks.csv evidence.csv extra.csv neighbours.csv places.geojson review.csv",
        "shanghai": "README.md audit.py index.csv",
        "shvenues": "README.md audit.py checks.csv documents.csv evidence.csv extra.csv places.geojson review.csv",
        "models": "README.md audit.py international.geojson outline.ql outlines.json",
        "labels": "README.md audit.py branches.csv areas.py areas.csv membership.csv rail.py "
                  "south.geojson south.json notices.json",
        "city": "README.md audit.py fieldcheck-areas.csv fieldcheck.csv fieldcheck-summary.json fieldcheck.json",
        "centres": "README.md audit.py extra.csv remove.csv",
        "coast": "README.md audit.py areas.csv india.csv inputs.csv places.ql places.geojson "
                 "regions.ql review.csv extra.csv remove.csv",
        "italia": "README.md audit.py inputs.csv places.ql places.geojson review.csv extra.csv remove.csv",
        "near": "README.md audit.py alternatives.csv inputs.csv places.ql places.geojson review.csv "
                "extra.csv remove.csv",
        "binjiang": "README.md audit.py checks.csv citations.csv documents.csv evidence.csv "
                    "exclusions.csv extra.csv government-files.csv places.geojson review.csv sites.ql",
        "cross": "README.md audit.py checks.csv documents.csv evidence.csv extra.csv places.geojson "
                 "remove.csv review.csv",
        "direct": "README.md audit.py checks.csv documents.csv evidence.csv extra.csv places.geojson "
                  "review.csv",
        "leads": "README.md audit.py buildings.csv evidence.csv followup.csv geometry.csv snapshot.json",
        "mexico_id": "README.md audit.py denue.csv distances.csv matches.csv places.geojson remove.csv "
                     "review.csv streets.ql",
        "planet": "README.md audit.py changed.csv changed.rq checks.csv delta.csv.gz evidence.csv "
                  "extra.csv flags.csv flags.rq norway.csv norway.rq other.rq recent.rq remove.csv "
                  "review.csv sites.csv sites.rq snapshot.json",
        "sites": "README.md audit.py checks.csv documents.csv evidence.csv extra.csv mapcheck.py "
                 "places.geojson receipts.py review.csv",
        "szm": "README.md SZ.ql audit.py checks.csv documents.csv evidence.csv extra.csv places.geojson "
               "remove.csv review.csv",
        "assignment": "README.md audit.py assignment.json",
        "bank": "README.md audit.py screen.csv summary.json",
        "gallery_k": "README.md audit.py review.csv places.geojson checks.csv citations.csv "
                     "extra.csv CNk.ql CNk2.ql",
        "gallery_m": "README.md audit.py review.csv places.geojson checks.csv documents.csv "
                     "evidence.csv extra.csv remove.csv CNm0.ql CNm1.ql CNm2.ql CNk.ql CNk2.ql",
        "india_followup": "README.md audit.py cases.csv compared.csv links.csv pages.csv stops-1.7.1.csv",
        "brazil": "README.md audit.py review.csv places.ql places.geojson checks.csv extra.csv",
        "mexico": "README.md audit.py extract.py states.csv signals.csv observations.csv review.csv "
                  "other.csv places.ql places.geojson screen.csv checks.csv extra.csv remove.csv "
                  "duplicates.py duplicates.csv distances.csv conflicts.csv retired.csv "
                  "map/atlas.py map/atlas.json map/0.ql map/1.ql map/2.ql map/3.ql map/4.ql "
                  "map/5.ql map/6.ql map/7.ql map/8.ql map/9.ql map/10.ql map/coast.json map/coast.py",
        "zhuhai": "README.md audit.py review.csv area.geojson extra.csv remove.csv",
        "satara": "README.md audit.py review.csv places.geojson places.ql highway.json checks.csv extra.csv",
        "ph": "README.md audit.py neighbors.csv summary.json",
        "recheck": "README.md audit.py review.csv documents.csv sites.csv places.geojson "
                   "checks.csv evidence.csv extra.csv",
        "recheck/map": "districts.json atlas.py 0.ql 1.ql 2.ql 3.ql",
        "shakes": "README.md audit.py screen.csv candidates.csv footprints.geojson",
        "stores": "README.md audit.py checks.csv coast.csv directories.csv extra.csv footprints.geojson "
                  "locators.py markers.csv remove.csv review.csv screen.csv secondary.csv suspension.csv",
        "stores/map": "README.md island.py boracay.json boracay.ql",
        "venues": "README.md audit.py checks.csv extra.csv kfc.csv remove.csv sites.geojson",
    }.items() for name in files.split()),
    *(f"sources/field/dec_mu/{name}" for name in (
        "README.md", "audit.py", "review.csv", "markers.csv", "atlas.json", "sites.geojson",
        "kfc-sites.csv", "additions.csv", "extra.csv")),
    *(DATA + name for name in ("extra.csv", "remove.csv", "stops.csv", "summary.json",
                               "bounds.json", "audit.jsonl")),
    *(DATA + name for b in release.MODES for name in (f"{b}.csv", f"bounds/{b}.json")),
}
# Match concrete local paths and common live credential formats, not references
# to environment variables or checks for forbidden path prefixes in source code.
PRIVATE = re.compile(
    rb"/(?:Users|home|Volumes|private/var)/[\w.-]+/|[A-Za-z]:\\Users\\[\w.-]+\\"
    rb"|-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----"
    rb"|(?:gh[pousr]_|github_pat_|sk-proj-)[\w-]{24,}|(?:AKIA|ASIA)[A-Z0-9]{16}"
    rb"|https?://[^\s/@:]{1,80}:[^\s/@]{1,160}@|Bearer [\w.-]{24,}"
    rb"|[?&](?:access_token|api_key|X-Amz-Signature)=[\w.-]{16,}"
)


def review(name, path):
    expect(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT),
           f"Non-local or missing file: {name}")
    expect(path.suffix.lower() not in {".key", ".p12", ".pem", ".pfx", ".env", ".sqlite"},
           f"Review private file type: {name}")
    if path.suffix in {".jpg", ".mp4", ".webp", ".z"}:
        return
    with (gzip.open if path.suffix == ".gz" else open)(path, "rb") as src:
        tail = b""
        for block in iter(lambda: src.read(1024 * 1024), b""):
            expect(not PRIVATE.search(tail + block), f"Review credentials or private path in {name}")
            tail = block[-512:]


def verify_web(web, data):
    index = web["index.html"].read_text(encoding="utf-8")
    for name in ("atlas.js", "tour.js", "atlas.css", "icon.svg"):
        expect(f"./{name}?v={release.digest(web[name])[:12]}" in index, f"Rebuild index for {name}")
    payload = web["tour.js"].read_bytes().partition(b'window.FEAST="')[2].partition(b'"')[0]
    atlas = json.loads(gzip.decompress(base64.b64decode(payload, validate=True)))
    editions = atlas["editions"]
    with data["sources/regional/citations.csv"].open(encoding="utf-8", newline="") as stream:
        citations = {r["code"]: r["station_id"] for r in csv.DictReader(stream)}
    expect(citations and atlas["directory"].get("citations") == citations, "Rebuild docs/tour.js directory citations")
    expect(editions["stats"].get("fieldcheck") == json.loads(data[DATA + "summary.json"].read_bytes())
           and set(editions["plans"].get("fieldcheck", {})) == set(release.MODES),
           "Rebuild docs/tour.js for the current fieldcheck edition")


def verify_pairs(data):
    # A link from the data guide should resolve even without the film kit.
    groups = json.loads(data[PAIRS].read_bytes())
    expect(len(groups) == 49 and SUPPLEMENT in data, "Missing gallery or supplement")
    groups.extend(json.loads(data[SUPPLEMENT].read_bytes()))
    citations, seen, coordinates = {}, set(), set()
    for group in groups:
        expect(len(group["stops"]) == 2, "Expected a pair of stores")
        point = (float(group["lat"]), float(group["lon"]))
        expect(point not in coordinates, "Duplicate coordinate in gallery")
        coordinates.add(point)
        expect(len({s["url"] for s in group["stops"]}) == 2, "Duplicate link in pair")
        for stop in group["stops"]:
            ref, number = stop["file"], stop["line"]
            expect(ref in data, f"Missing pair source in data archive: {ref}")
            if ref not in citations:
                citations[ref] = data[ref].read_text(encoding="utf-8-sig").splitlines()
            lines = citations[ref]
            error = f"Stale pair citation: {ref} line {number}"
            expect(1 <= number <= len(lines) and stop.get("key") and stop["key"] in lines[number - 1], error)
            row = lines[number - 1]
            if ref.endswith(".csv"):
                record = next(csv.DictReader([lines[0], row]))
                if "id" in record:
                    expect(record["id"] == stop["id"], error)
            link = stop["url"]
            if link.startswith("https://github.com/"):
                expect(any(link == f"https://github.com/Boulea7/one-way-feast/blob/{tag}/{ref}#L{number}"
                           for tag in ("v1.9.0", "v1.9.1", "v1.9.2")), error)
            else:
                expect(link.startswith("https://") and link in row, error)
            expect(stop["id"] not in seen, f"Duplicate store in pair gallery: {stop['id']}")
            seen.add(stop["id"])
    expect(len(groups) == 72 and len(seen) == 144, "Incomplete Zero Metres gallery")


def verify_survey():
    # Recompute the current batch before building or accepting a bundle. A
    # matching ID alone cannot establish that a radius or address is current.
    for batch in ("host", "shanghai", "shvenues", "centres", "models", "labels"):
        subprocess.run([sys.executable, "-B", ROOT / "sources/field" / ("dec_" + batch) / "audit.py"],
                       cwd=ROOT, check=True)
    for tool in ("tools/field_sources.py", "sources/cn/lookup.py", "sources/regional/citations.py"):
        subprocess.run([sys.executable, "-B", ROOT / tool], cwd=ROOT, check=True)


def manifests():
    untracked = subprocess.check_output(
        ["git", "ls-files", "-zo", "--exclude-standard", "--", "data", "report", "sources",
         "solver", "tests", "tools", "requirements.txt", PAIRS, SUPPLEMENT], cwd=ROOT).split(b"\0")
    expect(not untracked[0], f"Review untracked research file before packaging: {untracked[0]!r}")
    data = release.archived_files("data", None)
    web = release.archived_files("offline", None)
    web["moon-en.jpg"] = ROOT / "docs/moon-en.jpg"
    expect(REQUIRED <= data.keys(), f"Missing release files: {sorted(REQUIRED - data.keys())}")
    for name in ("extra.csv", "remove.csv"):
        for row in routes.fieldcheck.read(data[DATA + name], ["review_file"]):
            for ref in row["review_file"].split("|"):
                expect(ref in data, f"Missing evidence in data archive: {ref}")
    verify_survey()
    verify_pairs(data)
    for files in (data, web):
        for name, path in files.items():
            review(name, path)
    verify_web(web, data)
    return {"feast-data.zip": data, "feast-offline.zip": web}


def compare(path, files):
    with ZipFile(path) as z:
        expect(set(z.namelist()) == files.keys(), f"Unexpected members in {path.name}")
        for name, source in files.items():
            with z.open(name) as fp:
                expect(hashlib.file_digest(fp, "sha256").hexdigest() == release.digest(source),
                       f"Stale member: {name}")


def package(folder, files, check):
    source = files["feast-offline.zip"][TICKETS]
    ticket = folder / TICKETS
    if check:
        expect(ticket.is_file() and not ticket.is_symlink(), f"Missing regular file: {TICKETS}")
        expect(release.digest(ticket) == release.digest(source), f"Stale file: {TICKETS}")
    else:
        shutil.copyfile(source, ticket)
    routes.build(folder, check=check)
    for name, entries in files.items():
        if check:
            compare(folder / name, entries)
        else:
            release.bundle(folder / name, entries)
    lines = []
    for name in sorted([routes.NAME, *files, TICKETS]):
        release.audit(folder / name)
        lines.append(f"{release.digest(folder / name)}  {name}\n")
    expected = "".join(lines).encode()
    if check:
        expect((folder / SUMS).read_bytes() == expected, "Stale SHA256SUMS")
    else:
        (folder / SUMS).write_bytes(expected)


def build(output, check=False):
    files = manifests()
    if check:
        package(output, files, True)
        return
    output.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output) as temp:
        stage = Path(temp)
        package(stage, files, False)
        for name in (routes.NAME, *files, TICKETS, SUMS):
            (stage / name).replace(output / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    build(args.output, args.check)
