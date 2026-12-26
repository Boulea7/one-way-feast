"""Build or audit the companion release. Run from the repository root."""
import argparse
from pathlib import Path
import shutil
import zipfile

from package_release import ROOT, NOTICE, archived_files, audit, bundle, digest

MOVIES = ["one-way-feast-brazil-4k.mp4", "one-way-feast-brazil-4k-zh.mp4"]


def scenes(art, edit):
    files = {"NOTICE.txt": NOTICE, "README.md": ROOT/"studio/riopreto/README.md",
             "EDIT.md": ROOT/"studio/riovse/README.md"}
    for item in ["receipt", "mall", "brazilmap", "ledger", "compass"]:
        files[f"{item}/shot.blend"] = art/item/"shot.blend"
    media = ["edit.blend", "media/picture.mp4"]
    media.extend(f"media/{lang}/{k:02d}.png" for lang in ("en","zh") for k in range(1,17))
    for item in media:
        files[item] = edit/item
    for item in ["brazilmap/labels.json", "brazilmap/plan.json", "compass/labels.json"]:
        files[item] = art/item
    for name in ["audio/score", "audio/foley", "edit/narration", "edit/instrumental", "edit/mandarin"]:
        item = f"riopreto/{name}.wav"
        files[item] = art/item
        if digest(edit/item) != digest(art/item):
            raise ValueError(f"Audio changed since the edit was cut: {item}")
    for k in range(1,8):
        item = f"riopreto/voice/selected/vo-{k:02d}.wav"
        files[item] = art/item
    for item in ("brazil.vtt", "brazil.en.vtt"):
        files[item] = ROOT/"docs"/item
    return files


def verify_archive(path, entries):
    with zipfile.ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(entries):
            raise ValueError(f"Archive list mismatch in {path}")
        for name, source in entries.items():
            with archive.open(name) as a, source.open("rb") as b:
                while True:
                    data = b.read(2 ** 20)
                    if data != a.read(2 ** 20):
                        raise ValueError(f"{path} out of date: {name}")
                    if not data:
                        break


def main():
    base = Path.home()/".cache/one-way-feast"
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--art", type=Path, default=base/"art")
    cli.add_argument("--edit", type=Path, default=base/"riovse")
    cli.add_argument("--movies", type=Path, default=ROOT/".local/deliverables")
    cli.add_argument("--output", type=Path, default=ROOT/".local/v1.1.0")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    kits = {"feast-brazil.zip": scenes(args.art, args.edit),
            "feast-offline.zip": archived_files("offline", args.art)}
    for filename, entries in kits.items():
        if not args.check:
            bundle(out/filename, entries)
        verify_archive(out/filename, entries)
    for filename in MOVIES:
        target = out/filename
        if not args.check and target.resolve() != (args.movies/filename).resolve():
            shutil.copyfile(args.movies/filename, target)
        if digest(target) != digest(args.movies/filename):
            raise ValueError(f"Master mismatch: {filename}")
    lines = []
    for filename in sorted([*kits, *MOVIES]):
        audit(out/filename)
        lines.append(f"{digest(out/filename)}  {filename}\n")
    sums = out/"SHA256SUMS"
    if args.check:
        if sums.read_text() != "".join(lines):
            raise ValueError("Companion release and SHA256SUMS differ")
    else:
        sums.write_text("".join(lines))


if __name__ == "__main__":
    main()
