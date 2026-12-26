"""Render the nine packed projects from feast-blender.zip on one GPU at a time."""
import argparse
from pathlib import Path
import subprocess

STUDIO = Path(__file__).resolve().parent
SHOTS = {"prologue": 168, "bridges": 240, "iceland": 240, "pacific": 192, "finale": 144, "orbit": 288}
INSERTS = ("kfc", "mcd", "both")


def commands(art, target):
    """Yield invocations, letting the operator inspect or schedule the individual shots."""
    def load(scene):
        if not scene.is_file():
            raise FileNotFoundError(scene)
        return ["blender", "-b", "--factory-startup", "--disable-autoexec", str(scene),
                "-t", "2", "--python-exit-code", "1"]

    if target in ("all", "food"):
        yield load(art / "food/miniatures.blend") + [
            "-P", str(STUDIO / "food/spin.py"), "--", str(art / "food/frames"), "900", "12"]
    for name, end in SHOTS.items():
        if target not in (name, "all"):
            continue
        folder = art / name
        is_earth = name == "orbit"
        scene = folder / ("one-way-feast.blend" if is_earth else "shot.blend")
        prefix = "atlas_" if is_earth else "shot_"
        yield load(scene) + ["-o", str(folder / "frames" / prefix), "-s", "1", "-e", str(end), "-a"]
    for b in INSERTS:
        if target not in (b, "all"):
            continue
        folder = art / "orbit"
        scene = (folder if b == "both" else folder / b) / "one-way-feast.blend"
        yield load(scene) + ["-P", str(STUDIO / "globe/cut.py"), "--", b, str(folder / "cuts" / b)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("art", type=Path, help="Root of expanded feast-blender.zip")
    p.add_argument("--shot", choices=("all", "food", *SHOTS, *INSERTS), default="all")
    p.add_argument("--check", action="store_true", help="Check packed input paths without rendering")
    args = p.parse_args()
    art = args.art.resolve()
    if args.shot == "all":
        for path in ["globe/atlas.png", "bridges/labels.json", "iceland/labels.json", "pacific/labels.json"]:
            if not (art / path).is_file():
                raise FileNotFoundError(art / path)
    plan = list(commands(art, args.shot))
    if not args.check:
        for key in INSERTS:
            if args.shot in ("all", key):
                (art / "orbit/cuts" / key).mkdir(parents=True, exist_ok=True)
    for cmd in plan:
        print(Path(cmd[4]).relative_to(art), *cmd[9:], flush=True)
        if not args.check:
            subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
