"""Build and read back the five-version atlas, reviewed database and route kits."""
import argparse
from pathlib import Path

from check_trips import verify_archive as verify_trip
from package_brazil import verify_archive
from package_release import ROOT, MODES, archived_files, audit, bundle, digest


def kits():
    selections = {f"feast-{k}.zip": archived_files(k, None) for k in ("offline", "data")}
    required = ["extra.csv", "remove.csv", "stops.csv", "bounds.json", "audit.jsonl",
                "summary.json", "README.md", *(f"{b}.csv" for b in MODES), *(f"bounds/{b}.json" for b in MODES)]
    data = selections["feast-data.zip"]
    missing = {f"data/revised/{f}" for f in required} - data.keys()
    if 'sources/brand/mainland.csv' not in data:
        missing.add('sources/brand/mainland.csv')
    if missing:
        raise ValueError(f"Unversioned research files: {sorted(missing)}")
    return selections


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", required=True, type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    root = args.output.resolve()
    source = ROOT / "data"
    names = []
    for brand in MODES:
        filename = f"feast-{brand}.zip"
        verify_trip(root / filename, source, brand, revised=source / "revised")
        names.append(filename)
    for filename, entries in kits().items():
        if not args.check:
            bundle(root / filename, entries)
        verify_archive(root / filename, entries)
        names.append(filename)
    for filename in names:
        audit(root / filename)
    path = root / "SHA256SUMS"
    manifest = "".join(f"{digest(root / name)}  {name}\n" for name in sorted(names))
    if args.check:
        if path.read_text() != manifest:
            raise ValueError("Release hashes differ")
    else:
        path.write_text(manifest, encoding="utf-8")
    print(manifest, end="")


if __name__ == "__main__":
    main()
