"""Build and audit a movable, self-contained Blender video-editing kit."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import numpy as np
from PIL import Image
import soundfile as sf

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import AUDIO, FPS, FRAMES, HERE, MOVIE, ROOT, SCENES, captions, edits, sound_path

ART = Path.home() / ".cache/one-way-feast/art"
MASTER = ROOT / ".local/deliverables/one-way-feast-4k-clean.mp4"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def video(path, *, mixed):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", path])
    streams = json.loads(raw)["streams"]
    clip, = [s for s in streams if s["codec_type"] == "video"]
    assert clip["codec_name"] == "h264"
    assert (clip["width"], clip["height"]) == (3840, 2160)
    assert clip["avg_frame_rate"] == f"{FPS}/1" and int(clip["nb_frames"]) == FRAMES
    assert abs(float(clip["duration"]) - FRAMES / FPS) < .001
    assert all(clip[k] == "bt709" for k in ("color_space", "color_transfer", "color_primaries"))
    if mixed:
        for kind in ("subtitle", "audio"):
            assert sum(s["codec_type"] == kind for s in streams) == 2
    else:
        assert len(streams) == 1
    # This hash covers the encoded video packets only.
    return subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", path, "-map", "0:v:0",
        "-c:v", "copy", "-f", "hash", "-"])


def fill(kit, art, movie, proof):
    sys.path.insert(0, str(HERE.parent / "film"))
    from captions import CUES, caption, track
    from graphics import Frame

    (kit / "scenes").mkdir(parents=True)
    (kit / "media/zh").mkdir(parents=True)
    for file in [ROOT / "NOTICE.txt", HERE / "README.md"]:
        shutil.copyfile(file, kit / file.name)
    for name, path in SCENES.items():
        source = (HERE.parent if name == "01-food" else art) / path
        shutil.copyfile(source, kit / f"scenes/{name}.blend")
    for _, _, source, _ in AUDIO:
        target = kit / sound_path(source)
        shutil.copyfile(art / source, target)
        info = sf.info(target)
        assert info.samplerate == 48000 and info.frames * FPS == FRAMES * 48000
    track(kit / "media/zh-Hans.vtt")
    track(kit / "media/en.vtt", english=True)
    for (_, _, _, path), (start, end, _, _) in zip(captions(), CUES, strict=True):
        # Keep the type and its shadow intact without distributing system fonts.
        frame = Frame(art)
        frame.c.clear(0)
        caption(frame, (start + end) / 2)
        (kit / path).write_bytes(bytes(frame.surface.makeImageSnapshot().encodeToData()))
    original = video(movie, mixed=not proof)
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-n", "-i", movie,
        "-map", "0:v:0", "-c:v", "copy", "-map_metadata", "-1",
        "-map_chapters", "-1", "-movflags", "+faststart", kit / MOVIE], check=True)
    assert video(kit / MOVIE, mixed=False) == original, "Picture stream changed"


def blender(work, *options):
    env = dict(os.environ, TMPDIR=str(work) + os.sep, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([
        "blender", "-b", "--factory-startup", "--disable-autoexec", "-t", "2",
        "--python-exit-code", "1", *options], env=env, check=True)


def audit_scene(file, proof):
    raw = subprocess.check_output(["zstd", "-dc", file])
    assert raw.startswith(b"BLENDER")
    for prefix in (b"/Users/", b"/home/", b"/private/", b"/Volumes/", b"/tmp/"):
        if prefix in raw:
            raise ValueError(f"Found a local path in {file.name}")
    brand = {"04-globe": "both", "06-kfc": "kfc", "07-mcd": "mcd"}.get(file.stem)
    if not proof and brand:
        for path in ("stores.csv", f"routes/{brand}.csv"):
            if sha(ROOT / "data" / path).encode() not in raw:
                raise ValueError(f"Refresh {file.name} against {path}")


def compare(kit, qa):
    # Audaspace may append one silent processing block after the last sample.
    x, sr = sf.read(kit / "media/mandarin.wav", dtype="float32")
    y, rate = sf.read(qa / "check.wav", dtype="float32")
    assert sr == rate == 48000 and len(x) <= len(y) <= len(x) + 512
    peak = np.max(np.abs(y[:len(x)] - x))
    assert peak < 1e-5 and not np.any(np.abs(y[len(x):]) > 1e-5)
    errors = []
    probes = [124] + [(first + end) // 2 for first, end, *_ in edits()]
    for number in probes:
        raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-nostdin", "-threads", "2", "-filter_threads", "1",
            "-ss", f"{(number - 1) / FPS:.8f}", "-i", kit / MOVIE,
            "-frames:v", "1", "-pix_fmt", "rgb24", "-threads", "1", "-f", "rawvideo", "-"])
        expected = np.frombuffer(raw, np.uint8).reshape((2160, 3840, 3))
        frame = np.asarray(Image.open(qa / f"base-{number:04d}.png"))
        error = np.abs(frame.astype(np.int16) - expected).mean()
        if error > 1.5:
            raise ValueError(f"4K decode mismatch at frame {number}, error {error:.3f}")
        errors.append(error)
    clean = np.asarray(Image.open(qa / "base-0124.png"))
    title = np.asarray(Image.open(qa / "title-0124.png"))
    change = np.abs(clean.astype(np.int16) - title)
    assert change[:1500].max() <= 1 and (change[1830:2000] > 50).sum() > 10000
    print(f"{len(errors)} picture checks, max mean RGB error {max(errors):.3f}/255. "
          f"{len(x)} stereo samples, peak delta {peak:.8f}.")


def archive(kit, dest, proof):
    names = [
        "README.md", "NOTICE.txt", "edit.blend", MOVIE, "media/en.vtt", "media/zh-Hans.vtt",
        *(sound_path(row[2]) for row in AUDIO),
        *(f"scenes/{name}.blend" for name in SCENES),
        *(c[3] for c in captions()),
    ]
    sums = []
    for name in names:
        path = kit / name
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(kit):
            raise ValueError(f"Missing or non-local media: {name}")
        if path.suffix == ".blend":
            audit_scene(path, proof)
        sums.append(f"{sha(path)}  {name}")
    (kit / "SHA256SUMS").write_text("\n".join(sums)+"\n", encoding="utf-8")
    names.append("SHA256SUMS")
    partial = kit.parent / "pending.zip"
    with zipfile.ZipFile(partial, "x") as z:
        for name in names:
            entry = zipfile.ZipInfo(name, date_time=(2026, 12, 19, 0, 0, 0))
            entry.external_attr = 0o100644 << 16
            if name.endswith((".wav", ".txt", ".vtt", ".md")):
                entry.compress_type = zipfile.ZIP_DEFLATED
            with z.open(entry, "w") as output, (kit / name).open("rb") as source:
                shutil.copyfileobj(source, output, length=1024*1024)
    with zipfile.ZipFile(partial) as z:
        assert z.namelist() == names and z.testzip() is None
    if partial.stat().st_size >= 2_000_000_000:
        raise ValueError("Over the per-file release budget")
    partial.replace(dest)
    print(dest, dest.stat().st_size, sha(dest))


def main():
    if not __debug__:
        raise RuntimeError("Validation requires Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--art", type=Path, default=ART, help="Directory containing the rendered scenes and audio")
    parser.add_argument("--output", type=Path, default=ART / "timeline")
    parser.add_argument("--master", type=Path, default=MASTER)
    parser.add_argument("--proof", action="store_true", help="Test with a picture-only mock reel. Never publish.")
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=out, prefix="proof-" if args.proof else "build-"))
    print("Workspace", work, flush=True)
    stage = work / "stage"
    fill(stage, args.art, args.master, args.proof)
    blender(work, "--app-template", "Video_Editing", "-P", HERE / "assemble.py",
            "--", stage / "edit.blend")
    # The original directory no longer exists for the verification process.
    kit = work / "One Way Feast"
    stage.rename(kit)
    qa = work / "qa"
    blender(work, kit / "edit.blend", "-P", HERE / "verify.py", "--", qa)
    compare(kit, qa)
    output = work / "proof-only.zip" if args.proof else out / "one-way-feast-studio.zip"
    archive(kit, output, args.proof)


if __name__ == "__main__":
    main()
