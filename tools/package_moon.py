"""Build the Postmarked Moon release from the final approved masters. No uploads."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from fractions import Fraction
from tempfile import TemporaryDirectory

from PIL import Image
from package_brazil import verify_archive
from package_release import ROOT, NOTICE, MODES, archived_files, audit, bundle, digest

FILM = ROOT / "studio/feature"
sys.path.insert(0, str(FILM))
from artwork import CHAPTERS, CUES, FPS, LENGTH, TITLE
from captions import track
from render import CUTS
from transcode import verify

sys.path.insert(0, str(ROOT/"studio/railvse"))
from build import picture

MOVIES = {"clean": "one-way-feast-moon-4k.mp4", "theatrical": "one-way-feast-moon-4k-zh.mp4",
          "web": "one-way-feast-moon-web.mp4"}
POSTERS = ("one-way-feast-moon-contact.jpg", "one-way-feast-moon-poster.jpg")
# The movie and sidecars share their stem on the release page and in browser downloads.
CAPTIONS = {"one-way-feast-moon-web.zh.vtt": "moon.vtt",
            "one-way-feast-moon-web.en.vtt": "moon.en.vtt"}
PROOF = "one-way-feast-moon.json"
STEMS = ("audio/score", "audio/foley", "edit/narration", "edit/mandarin", "edit/instrumental")


def scenes(art, edit):
    files = {"NOTICE.txt": NOTICE, "README.md": FILM/"README.md", "EDIT.md": FILM/"EDIT.md",
             "edit.blend": edit/"edit.blend", "media/picture.mp4": edit/"media/picture.mp4"}
    for cut in CUTS:
        key = f"{cut.name}/shot.blend"
        files[key] = art/key
    for shot in ("poptown", "shore", "bridges", "brazilmap", "orrery", "icefield", "gauges", "sundial"):
        key = f"{shot}/labels.json"
        files[key] = art/key
    for key in ("passage/journey.json", "brazilmap/plan.json", "icefield/camera.json", "icefield/survey.json"):
        files[key] = art/key
    for lang in ("zh", "en"):
        for i in range(1, len(CUES)+1):
            key = f"media/{lang}/{i:02d}.png"
            files[key] = edit/key
    for stem in STEMS:
        key = f"feature/{stem}.wav"
        if digest(edit/key) != digest(art/key):
            raise ValueError(f"Changed stem since the Blender edit was built: {key}")
        files[key] = art/key
    for name, source in CAPTIONS.items():
        files[name] = ROOT/"docs"/source
    for item in ("requirements.txt", "studio/requirements.txt", "studio/feature/subtitles.json",
                 "studio/feature/lines.json", "studio/feature/takes.json",
                 *(f"studio/score/{name}.py" for name in
                   ("courier", "courier_fx", "ice_score", "ice_fx", "synth", "foley")),
                 *(f"data/revised/{name}" for name in
                   ("summary.json", "bounds.json", "audit.jsonl", "stops.csv", "kfc.csv", "mcd.csv", "both.csv"))):
        files[item] = ROOT/item
    for key, source in files.items():
        if source.suffix in (".json", ".jsonl", ".py", ".md") and any(p in source.read_bytes()
                for p in (b"/Users/", b"/private/var/", b"/home/", b"/Volumes/")):
            raise ValueError(f"Found local path in {key}")
    return files


def cold_open(archive):
    plan = [dict(name=c.name, first=c.first, last=c.frames()[-1], length=c.length) for c in CUTS]
    subprocess.run(["blender", "-b", "--factory-startup", "--offline-mode", "--disable-autoexec",
                    "-t", "2", "--python-exit-code", "1", "-P", FILM/"inspect_kit.py", "--",
                    archive.resolve(), json.dumps(plan)], check=True)


def check_timing(path, frames=LENGTH, chapters=CHAPTERS):
    """The web map uses the presented frame, including on the first frame after a seek."""
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=time_base:packet=pts,duration,flags", "-of", "json", path]))
    step = 1 / (FPS * Fraction(info["streams"][0]["time_base"]))
    packets = sorted(info["packets"], key=lambda p: p["pts"])
    if len(packets) != frames or step.denominator != 1:
        raise ValueError(f"Cannot map each stop to a single frame in {path.name}")
    for n, packet in enumerate(packets):
        if packet["pts"] != n * step or packet["duration"] != step:
            raise ValueError(f"Timing discontinuity in {path.name} at frame {n+1}")
    for t, chapter in chapters:
        if "K" not in packets[t*FPS]["flags"]:
            raise ValueError(f"Missing keyframe in {path.name} at {chapter}")
    return {"presentation_frames_checked": len(packets), "chapter_keyframes_checked": len(chapters)}


def check_captions():
    with TemporaryDirectory() as tmp:
        for en, name in enumerate(CAPTIONS.values()):
            path = Path(tmp)/name
            track(path, bool(en), cues=CUES, seconds=LENGTH//FPS)
            if path.read_bytes() != (ROOT/"docs"/name).read_bytes():
                raise ValueError(f"Refresh captions for {name} before publication")


def verified_routes():
    audit_rows = (ROOT/"data/revised/audit.jsonl").read_text(encoding="utf-8").splitlines()
    audits = {k: v for row in audit_rows for k, v in json.loads(row).items()}
    bounds = json.loads((ROOT/"data/revised/bounds.json").read_bytes())
    report = json.loads((ROOT/"data/revised/summary.json").read_bytes())["routes"]
    routes = {}
    for key in MODES:
        entry = bounds[key]
        if digest(ROOT/f"data/revised/{key}.csv") != entry["route_sha256"]:
            raise ValueError(f"Route differs from certificate: {key}")
        row = audits[key]
        geo = row["geometry"]
        if (row["route_sha256"] != entry["route_sha256"] or row["stops"] != entry["n"]
                or geo["nonzero_legs"] != row["sites"] - 1
                or any(geo[f] for f in ("crossing_pairs", "overlap_pairs", "pass_through_sites"))):
            raise ValueError(f"Route does not match the published geometry audit: {key}")
        routes[key] = dict(entry, distance_km=report[key]["distance_km"],
                           first=report[key]["first"], last=report[key]["last"],
                           sites=row["sites"], geometry=geo)
    return routes


def manifest(art, out):
    routes = verified_routes()
    movies = {}
    for version, name in MOVIES.items():
        path = out/name
        verify(path, version)
        p = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries",
            "stream=codec_type,codec_name,width,height,nb_frames,sample_rate,channels,duration:stream_tags=language",
            "-of", "json", path]))
        movies[name] = {"sha256": digest(path), "bytes": path.stat().st_size,
                        "timing": check_timing(path),
                        "streams": [s for s in p["streams"] if s["codec_type"] != "data"]}
    return {"title": TITLE, "release": "v1.5.0", "fps": FPS, "frames": LENGTH,
            "duration_seconds": LENGTH//FPS, "chapters": CHAPTERS, "cues_per_language": len(CUES),
            "data": "https://github.com/Boulea7/one-way-feast/tree/v1.5.0/data/revised",
            "attribution": "© OpenStreetMap contributors · ODbL 1.0 · See NOTICE.txt",
            "model": "Open spherical paths, free endpoints, one visit per listed ID. "
                     "Incomplete public snapshot. Neither road navigation nor a proof of global optimality.",
            "routes": routes, "movies": movies, "shots": [
                {"name": c.name, "start_seconds": c.start, "first_source_frame": c.first,
                 "frames": c.count, "blend_sha256": digest(art/c.name/"shot.blend")} for c in CUTS],
            "pcm_sha256": {name: digest(art/f"feature/{name}.wav") for name in STEMS}}


def main():
    if not __debug__:
        raise RuntimeError("Validation requires assertions")
    base = Path.home()/".cache/one-way-feast"
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--art", type=Path, default=base/"art")
    p.add_argument("--edit", type=Path, default=base/"moonvse")
    p.add_argument("--output", type=Path, default=ROOT/".local/v1.5.0")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    out = args.output
    if digest(ROOT/"docs/moon.mp4") != digest(out/MOVIES["web"]):
        raise ValueError("Refresh the web movie before packaging")
    for name in POSTERS:
        with Image.open(out/name) as photo:
            if photo.size != (3840, 2160) or photo.format != "JPEG":
                raise ValueError(name)
            photo.verify()
    check_captions()
    for name, source in CAPTIONS.items():
        if not args.check:
            shutil.copyfile(ROOT/"docs"/source, out/name)
        if digest(out/name) != digest(ROOT/"docs"/source):
            raise ValueError(name)
    report = json.dumps(manifest(args.art, out), indent=2, ensure_ascii=False) + "\n"
    if not args.check:
        (out/PROOF).write_text(report, encoding="utf8")
    if (out/PROOF).read_text(encoding="utf8") != report:
        raise ValueError("Refresh the movie and shot manifest")
    plan = {"length": LENGTH, "fps": FPS, "markers": [(1+t*FPS, title) for t, title in CHAPTERS]}
    if picture(args.edit/"media/picture.mp4", plan) != picture(out/MOVIES["clean"], plan, True):
        raise ValueError("The edit does not use the current clean master")
    kits = {"feast-moon.zip": scenes(args.art, args.edit),
            "feast-offline.zip": archived_files("offline", args.art)}
    for name, entries in kits.items():
        target = out/name
        if not args.check:
            bundle(target, entries)
        verify_archive(target, entries)
    if args.check:
        cold_open(out/"feast-moon.zip")
    names = [*kits, *MOVIES.values(), *CAPTIONS, *POSTERS, PROOF]
    for name in names:
        audit(out/name)
    sums = out/"SHA256SUMS"
    hashes = "".join(f"{digest(out/n)}  {n}\n" for n in sorted(names))
    if not args.check:
        sums.write_text(hashes, encoding="utf8")
    if sums.read_text(encoding="utf8") != hashes:
        raise ValueError("Release files and SHA256SUMS differ")


if __name__ == "__main__":
    main()
