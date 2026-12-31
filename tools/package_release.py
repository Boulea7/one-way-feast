"""Package the published research, original assets and offline atlas. No uploads."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MODES = ("kfc", "mcd", "both")
SHOT_NAMES = ("prologue", "bridges", "iceland", "pacific", "finale")
PORTRAIT = "one-way-feast-vertical.mp4"
CUTS = ("one-way-feast-4k.mp4", "one-way-feast-4k-clean.mp4", PORTRAIT,
        *(f"one-way-feast-{b}-4k.mp4" for b in MODES))
ARTWORK = ("one-way-feast-studio.zip", "one-way-feast-poster-4k.png", "one-way-feast-atlas.pdf")
BUNDLES = ("data", "offline", "blender", "plates", "soundtrack")
NOTICE = ROOT / "NOTICE.txt"


def digest(file):
    with file.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def bundle(dest, entries):
    """Write portable archives with stable timestamps, permissions and member order."""
    tmp = dest.with_suffix(".building.zip")
    with zipfile.ZipFile(tmp, "w") as z:
        for member, file in sorted(entries.items()):
            if file.is_symlink() or not file.is_file():
                raise ValueError(f"Missing regular file: {file}")
            name = Path(member)
            if name.is_absolute() or any(s.startswith(".") for s in name.parts):
                raise ValueError(f"Unexpected archive member: {member}")
            info = zipfile.ZipInfo(name.as_posix(), (2026, 12, 19, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            if file.suffix not in {".blend", ".gz", ".jpg", ".mp4", ".pdf", ".png", ".webp"}:
                info.compress_type = zipfile.ZIP_DEFLATED
            with file.open("rb") as src, z.open(info, "w") as out:
                shutil.copyfileobj(src, out, 512 * 1024)
    tmp.replace(dest)


def archived_files(kind, art):
    entries = {"NOTICE.txt": NOTICE}
    if kind == "data":
        # Only include reviewed, versioned resources. A checkout may also contain local research.
        tracked = subprocess.check_output(
            ["git", "ls-files", "-z", "--", "data", "report", "sources", "solver", "tests",
             "tools", "requirements.txt", "studio/satara/measure.py",
             "web/src/pair-records.json", "web/src/pair-supplement.json"], cwd=ROOT).decode("utf-8").split("\0")
        entries.update({s: ROOT / s for s in tracked if s})
        if not {"data/stores.csv", "data/README.md", "tools/verify.py",
                "data/inputs/world.csv.gz", "data/lineage.csv.gz"}.issubset(entries):
            raise ValueError("Build the data archive in the published Git checkout.")
        entries["README.md"] = ROOT / "report/DATA.md"
    elif kind == "offline":
        web = ROOT / "docs"
        if digest(web / "NOTICE.txt") != digest(NOTICE):
            raise ValueError("Build the atlas again after editing NOTICE.txt.")
        for name in ("index.html", "atlas.css", "atlas.js", "tour.js", "web-licenses.txt",
                     "cover.jpg", "one-way-feast-tickets.pdf", "terrain/iceland.webp", "tabletop.jpg", "tabletop-en.jpg", "icon.svg", "film.mp4", "vertical.mp4", "vertical.jpg",
                     "film.vtt", "film.en.vtt", "brazil.mp4", "brazil.jpg",
                     "brazil.vtt", "brazil.en.vtt", "rail.mp4", "rail.jpg", "rail.vtt", "rail.en.vtt",
                     "zero.mp4", "zero.jpg", "screen/zero.webp", "screen/zero-loop.mp4", "zero.vtt", "zero.en.vtt", "zero.th.vtt",
                     "mx.mp4", "mx.jpg", "screen/mx.webp", "screen/mx-loop.mp4", "mx.vtt", "mx.en.vtt", "mx.es.vtt",
                     "satara.mp4", "satara.jpg", "screen/satara.webp", "screen/satara-loop.mp4", "satara.vtt", "satara.en.vtt",
                     "boracay.mp4", "boracay.jpg", "screen/boracay.webp", "moon.mp4", "moon.jpg", "moon.vtt", "moon.en.vtt", "screen/moon-loop.mp4",
                     "ice.mp4", "ice.jpg", "ice.vtt", "ice.en.vtt", "screen/aurora.mp4",
                     "screen/depart.mp4", *(f"screen/{key}.webp" for key in
                     ("moon", "film", "rail", "ice", "brazil", "vertical", *MODES))):
            entries[name] = web / name
        for place in ("yushu", "sonla", "dahab", "roads"):
            entries[f"terrain/{place}.js"] = web / f"terrain/{place}.js"
        for b in MODES:
            entries[f"plates/{b}.jpg"] = web / f"plates/{b}.jpg"
            for suffix in ("jpg", "mp4"):
                member = f"flights/{b}.{suffix}"
                entries[member] = web / member
        entries["README.txt"] = ROOT / "web/OFFLINE.txt"
        entries["preview.py"] = ROOT / "web/preview.py"
    elif kind == "plates":
        entries["README.md"] = ROOT / "studio/prints/README.md"
        for b in MODES:
            for ext in ("png", "pdf", "jpg"):
                entries[f"{b}.{ext}"] = art / f"prints/{b}.{ext}"
            if digest(entries[f"{b}.jpg"]) != digest(ROOT / f"docs/plates/{b}.jpg"):
                raise ValueError(f"Web plate out of date: {b}")
    elif kind == "blender":
        entries["README.md"] = ROOT / "studio/SCENES.md"
        entries["food/miniatures.blend"] = ROOT / "studio/food/miniatures.blend"
        for model in ("burger", "bucket"):
            entries[f"food/{model}.png"] = ROOT / f"studio/food/{model}.png"
        for shot in SHOT_NAMES:
            entries[f"{shot}/shot.blend"] = art / f"{shot}/shot.blend"
        for shot in ("bridges", "pacific", "iceland"):
            entries[f"{shot}/labels.json"] = art / f"{shot}/labels.json"
        for folder in ("orbit", "orbit/mcd", "orbit/kfc"):
            entries[f"{folder}/one-way-feast.blend"] = art / f"{folder}/one-way-feast.blend"
        for name in ("globe/atlas.png", "globe/shelf.raw"):
            entries[name] = art / name
    elif kind == "soundtrack":
        entries["README.md"] = ROOT / "studio/SOUND.md"
        for key in MODES:
            entries[f"music/{key}.wav"] = art / f"music/{key}.wav"
        for filename in ("music/score", "music/foley", "edit/instrumental",
                         "edit/mandarin", "edit/narration", "portrait/portrait"):
            entries[filename + ".wav"] = art / (filename + ".wav")
        for i in range(1, 8):
            take = f"voice/selected/vo-{i:02d}.wav"
            entries[take] = art / take
        for filename in ("film.vtt", "film.en.vtt"):
            entries[filename] = ROOT / "docs" / filename
    return entries


def audit(file):
    if not (0 < file.stat().st_size < 2_000_000_000):
        raise ValueError(f"Check release size: {file}")
    if file.suffix == ".zip":
        with zipfile.ZipFile(file) as z:
            bad = z.testzip()
            if bad or len(set(z.namelist())) != len(z.namelist()):
                raise ValueError(f"Invalid archive: {file} {bad}")
            if z.read("NOTICE.txt") != NOTICE.read_bytes():
                raise ValueError(f"Update data notices in {file}")
    print(file.name, f"{file.stat().st_size:,}", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--art", type=Path, default=Path.home() / ".cache/one-way-feast/art")
    cli.add_argument("--output", type=Path, default=ROOT / ".local/deliverables")
    cli.add_argument("--only", nargs="+", choices=BUNDLES)
    cli.add_argument("--check", action="store_true", help="Verify all assets against SHA256SUMS")
    args = cli.parse_args()
    out, art = args.output, args.art
    out.mkdir(exist_ok=True, parents=True)
    if not args.check:
        for kind in args.only or BUNDLES:
            target = out / f"feast-{kind}.zip"
            bundle(target, archived_files(kind, art))
            if args.only:
                audit(target)
        if args.only:
            return
        shutil.copyfile(art / "portrait" / PORTRAIT, out / PORTRAIT)
        if digest(out / PORTRAIT) != digest(ROOT / "docs/vertical.mp4"):
            raise ValueError("Refresh the portrait film in the atlas.")
    names = [*CUTS, *ARTWORK, *(f"feast-{b}.zip" for b in (*MODES, *BUNDLES))]
    lines = []
    for name in sorted(names):
        path = out / name
        audit(path)
        lines.append(f"{digest(path)}  {name}\n")
    sums = out / "SHA256SUMS"
    if args.check:
        if sums.read_text(encoding="utf-8") != "".join(lines):
            raise ValueError("Release files and SHA256SUMS differ.")
    else:
        sums.write_text("".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
