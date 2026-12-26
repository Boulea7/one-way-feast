"""Package the Iceland road film, the tabletop, its edit and the eight-film atlas."""
import argparse
from pathlib import Path
import shutil

from package_brazil import verify_archive
from package_release import ROOT, NOTICE, archived_files, audit, bundle, digest

MOVIES = ("one-way-feast-ice-4k.mp4", "one-way-feast-ice-4k-zh.mp4")
SHOTS = ("frostcar", "icefield", "looproad", "lastmetres")


def scenes(art, edit):
    files = {
        "NOTICE.txt": NOTICE,
        "README.md": ROOT / "studio/aurora/README.md",
        "EDIT.md": ROOT / "studio/aurora/EDIT.md",
        "ice.vtt": ROOT / "docs/ice.vtt",
        "ice.en.vtt": ROOT / "docs/ice.en.vtt",
    }
    # Keep optional sound reconstruction self-contained. Relative imports and
    # the references in ICE.md use the same directory structure as the repo.
    for item in ("requirements.txt", "studio/requirements.txt", "studio/score/ICE.md",
                 "studio/score/ice_score.py", "studio/score/ice_fx.py", "studio/score/foley.py",
                 "studio/score/synth.py", "studio/film/mix.py", "studio/aurora/audio.py",
                 "studio/aurora/lines.json", "studio/aurora/takes.json", "studio/aurora/subtitles.json"):
        files[item] = ROOT / item
    for item in SHOTS:
        files[f"{item}/shot.blend"] = art / item / "shot.blend"
        if item != "frostcar":
            files[f"{item}/labels.json"] = art / item / "labels.json"
    for item in ("icefield/camera.json", "icefield/survey.json", "icefield/height.npy",
                 "icefield/snow.png", "icefield/night.png", "looproad/frames.npz", "looproad/town.npz"):
        files[item] = art / item
    for item in ("data/iceland.json", "data/iceland-roads/routes.json", "data/iceland-roads/osm.json.gz"):
        files[item] = ROOT / item
    media = ["edit.blend", "media/picture.mp4"]
    media.extend(f"media/{lang}/{k:02d}.png" for lang in ("en", "zh") for k in range(1, 32))
    for item in media:
        files[item] = edit / item
    for name in ("audio/score", "audio/foley", "edit/narration", "edit/instrumental", "edit/mandarin"):
        item = f"aurora/{name}.wav"
        files[item] = art / item
        if digest(edit / item) != digest(art / item):
            raise ValueError(f"Audio changed under edit: {item}")
    for k in range(1, 17):
        item = f"aurora/voice/selected/vo-{k:02d}.wav"
        files[item] = art / item
    return files


def tabletop(art):
    """Editable scene and full-resolution press images, all self-contained."""
    sources = ROOT / "studio/dispatch"
    files = {"NOTICE.txt": NOTICE, "README.md": sources / "README.md"}
    folder = art / "dispatch"
    for item in ("tabletop.blend", "tabletop.png", "zh.png", "en.png"):
        files[item] = folder / item
    for item in ("build.py", "cover.py", "texture.py", "verify.py"):
        files["studio/dispatch/" + item] = sources / item
    files["studio/film/graphics.py"] = ROOT / "studio/film/graphics.py"
    return files


def main():
    base = Path.home() / ".cache/one-way-feast"
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--art", type=Path, default=base / "art")
    cli.add_argument("--edit", type=Path, default=base / "icevse")
    cli.add_argument("--movies", type=Path, default=ROOT / ".local/deliverables")
    cli.add_argument("--output", type=Path, default=ROOT / ".local/v1.3.0")
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    kits = {"feast-ice.zip": scenes(args.art, args.edit),
            "feast-tabletop.zip": tabletop(args.art),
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
    paths = [out / name for name in sorted([*kits, *MOVIES])]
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
