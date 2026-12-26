"""Make the seven-film atlas, route data, 4K masters and Blender edition of The Switches."""
import argparse
from pathlib import Path
import shutil

from package_brazil import verify_archive
from package_release import ROOT, NOTICE, archived_files, audit, bundle, digest, MODES

MOVIES = ("one-way-feast-rail-4k.mp4", "one-way-feast-rail-4k-zh.mp4")
EXTRAS = {
    "README.md": "studio/railway/README.md",
    "EDIT.md": "studio/railvse/EDIT.md",
    "SCORE.md": "studio/score/SIGNAL.md",
    "rail.vtt": "docs/rail.vtt",
    "rail.en.vtt": "docs/rail.en.vtt",
}


def scenes(art, edit):
    files = {"NOTICE.txt": NOTICE, **{k: ROOT / v for k, v in EXTRAS.items()}}
    for item in ("nighttrain", "switchmap", "signalbox", "mileage", "iquitos"):
        files[f"{item}/shot.blend"] = art / item / "shot.blend"
        if item in ("switchmap", "signalbox", "iquitos"):
            files[f"{item}/labels.json"] = art / item / "labels.json"
        if item in ("switchmap", "iquitos"):
            files[f"{item}/plan.json"] = art / item / "plan.json"
    media = ["edit.blend", "media/picture.mp4"]
    media.extend(f"media/{lang}/{k:02d}.png" for lang in ("en", "zh") for k in range(1, 25))
    for item in media:
        files[item] = edit / item
    for name in ("audio/score", "audio/foley", "edit/narration", "edit/instrumental", "edit/mandarin"):
        item = f"signal/{name}.wav"
        files[item] = art / item
        if digest(edit / item) != digest(art / item):
            raise ValueError(f"Audio changed under edit: {item}")
    for k in range(1, 12):
        item = f"signal/voice/selected/vo-{k:02d}.wav"
        files[item] = art / item
    return files


def main():
    base = Path.home() / ".cache/one-way-feast"
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--art", type=Path, default=base / "art")
    cli.add_argument("--edit", type=Path, default=base / "railvse")
    cli.add_argument("--movies", type=Path, default=ROOT / ".local/deliverables")
    cli.add_argument("--output", type=Path, default=ROOT / ".local/v1.2.0")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    # Run tools/export_trips.py and tools/check_trips.py in this directory first.
    trips = [f"feast-{key}.zip" for key in MODES]
    kits = {"feast-rail.zip": scenes(args.art, args.edit),
            "feast-data.zip": archived_files("data", args.art),
            "feast-offline.zip": archived_files("offline", args.art)}
    for filename, entries in kits.items():
        if not args.check:
            bundle(out / filename, entries)
        verify_archive(out / filename, entries)
    for filename in MOVIES:
        target = out / filename
        master = args.movies / filename
        if not args.check and target.resolve() != master.resolve():
            shutil.copyfile(master, target)
        if digest(target) != digest(master):
            raise ValueError(f"Master mismatch: {filename}")
    paths = [out / name for name in sorted([*kits, *MOVIES, *trips])]
    for path in paths:
        audit(path)
    sums = out / "SHA256SUMS"
    text = "".join(f"{digest(path)}  {path.name}\n" for path in paths)
    if args.check:
        if sums.read_text(encoding="utf8") != text:
            raise ValueError("Release files and SHA256SUMS differ.")
    else:
        sums.write_text(text, encoding="utf8")


if __name__ == "__main__":
    main()
