"""Composite each shot once, then join the video-only segments without re-encoding."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from artwork import CHAPTERS, CUES, FPS, LENGTH, PROJECT, SECONDS, TITLE, frame
from captions import caption, chapter_file, track
from check import parse
from render import CUTS, FRAMES

VARIANTS = ("clean", "theatrical", "web")
FF = ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-loglevel", "error", "-xerror"]
WEB_LIMIT = 90 * 1024**2
# kbit/s. Give the two rotating globes room for fine detail. Allow for the
# initial VBV buffer of each independent shot, one AAC stream and MP4 overhead.
WEB_RATE = {"passage": 5200, "orrery": 3800}
WEB_DEFAULT, WEB_BUFFER, WEB_AUDIO = 2900, 4500, 192


def _digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _source(art, cut):
    """Fingerprint the plates on the timeline, their layout and the compositor."""
    root = art / cut.name
    paths = [Path(__file__), Path(__file__).with_name("artwork.py"),
             PROJECT/"studio/film/graphics.py", PROJECT/"studio/film/captions.py",
             *sorted(root.glob("*.json"))]
    paths.extend(PROJECT/"data"/name for name in (
        "revised/summary.json", "revised/bounds.json", "iceland.json", "iceland-roads/routes.json",
        "updates/iguatemi.json", "updates/detours.csv"))
    files = [(p.name, _digest(p)) for p in paths]
    plates = []
    for name, n in FRAMES[cut.start*FPS:cut.end*FPS]:
        stat = (art/name/f"frames/shot_{n:04d}.png").stat()
        plates.append((name, n, stat.st_size, stat.st_mtime_ns))
    cues = [(a,b,zh) for a,b,zh,_ in CUES if a < cut.end and b > cut.start]
    data = [files, (root/"shot.blend").stat().st_mtime_ns, plates, cues,
            cut.start, cut.end, _keyframes(cut)]
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()


def _keyframes(cut):
    starts = [start-cut.start for start,_ in CHAPTERS if cut.start < start < cut.end]
    return ",".join(map(str, [0, *starts]))


def _output(cut, version, path, threads, preset, crf):
    web = version == "web"
    size = "1920:1080" if web else "3840:2160"
    scale = (f"scale={size}:in_range=full:out_range=tv:out_color_matrix=bt709:"
             "flags=lanczos+accurate_rnd+full_chroma_int,setsar=1,"
             "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    rate = WEB_RATE.get(cut.name, WEB_DEFAULT) if web else 72000
    return ["-map", "0:v:0", "-vf", scale, "-c:v", "libx264", "-profile:v", "high",
            "-threads:v", str(min(threads, 2) if web else threads),
            "-preset", "slow" if web else preset, "-crf", "17.5" if web else str(crf),
            "-maxrate", f"{rate}k", "-bufsize", f"{WEB_BUFFER if web else rate}k",
            "-g", "72", "-force_key_frames", _keyframes(cut), "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-video_track_timescale", "24000", str(path)]


def _encode(art, cut, tmp, threads, preset, crf):
    raw = FF + ["-threads", "1", "-filter_threads", "2", "-f", "rawvideo",
                "-pixel_format", "rgba", "-video_size", "3840x2160",
                "-framerate", str(FPS), "-i", "pipe:0"]

    def writer(*versions):
        cmd = raw.copy()
        for v in versions:
            cmd += _output(cut, v, tmp/f"{v}.mp4", threads, preset, crf)
        return subprocess.Popen(cmd, stdin=subprocess.PIPE)

    # Two bounded pipes provide backpressure. Scale web directly from the
    # untouched RGBA source, before the burn-in and before any chroma subsampling.
    with writer("clean", "web") as clean, writer("theatrical") as hard:
        for n in range(cut.start*FPS, cut.end*FPS):
            f = frame(art, n, captions=False)
            clean.stdin.write(memoryview(f.pixels()).cast("B"))
            caption(f, n/FPS, cues=CUES)
            hard.stdin.write(memoryview(f.pixels()).cast("B"))
            if (n+1) % 120 == 0:
                print(cut.name, n+1, "/", LENGTH, flush=True)
    for proc in (clean, hard):
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, proc.args)


def _probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))


def _video(probe, version, count):
    v, = [s for s in probe["streams"] if s["codec_type"] == "video"]
    size = (1920, 1080) if version == "web" else (3840, 2160)
    if not ((v["width"], v["height"]) == size and v["codec_name"] == "h264"
            and v["pix_fmt"] == "yuv420p" and v["sample_aspect_ratio"] == "1:1"
            and v["avg_frame_rate"] == f"{FPS}/1" and int(v["nb_frames"]) == count
            and float(v["start_time"]) == 0 and float(v["duration"]) == count/FPS
            and v["color_range"] == "tv" and all(v[k] == "bt709" for k in
                ("color_space", "color_transfer", "color_primaries"))):
        raise ValueError(f"Wrong {version} video format or frame count")


def _cached(folder, source, versions, settings=None):
    try:
        note = json.loads((folder/"receipt.json").read_text())
        return (note["source"] == source and (settings is None or settings == note["settings"])
                and all(note["sha256"][v] == _digest(folder/f"{v}.mp4") for v in versions))
    except (FileNotFoundError, KeyError, TypeError, ValueError):
        return False


def segments(art, shots=None, *, threads=3, preset="medium", crf=16, force=False):
    """Encode selected shot names (or every shot). Safe to resume after interruption."""
    names = {c.name for c in CUTS}
    selected = names if shots is None else ({shots} if isinstance(shots, str) else set(shots))
    if not selected or not selected <= names:
        raise ValueError(f"Select at least one valid shot. Unknown names: {selected-names}")
    if threads < 1 or not 0 < crf <= 51:
        raise ValueError("Require positive threads and a CRF in (0, 51]")
    settings = {"preset": preset, "crf": crf}
    for cut in CUTS:
        if cut.name not in selected:
            continue
        folder = art/"feature/edit/segments"/cut.name
        source = _source(art, cut)
        if not force and _cached(folder, source, VARIANTS, settings):
            print("Reusing", cut.name, flush=True)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as td:
            tmp = Path(td)
            print("Encoding", cut.name, flush=True)
            _encode(art, cut, tmp, threads, preset, crf)
            if _source(art, cut) != source:
                raise ValueError(f"Sources changed during {cut.name}")
            hashes = {}
            for v in VARIANTS:
                path = tmp/f"{v}.mp4"
                _video(_probe(path), v, cut.count)
                hashes[v] = _digest(path)
            note = dict(source=source, settings=settings, sha256=hashes)
            (tmp/"receipt.json").write_text(json.dumps(note)+"\n")
            # Publish the receipt last so a partial replacement cannot pass as complete.
            for name in [*(f"{v}.mp4" for v in VARIANTS), "receipt.json"]:
                (tmp/name).replace(folder/name)


def verify(path, version=None):
    """Return the track counts expected by the full decode audit in short.py."""
    counts = parse(path, seconds=SECONDS, chapters=CHAPTERS)
    probe = _probe(path)
    if version is None:
        video, = [s for s in probe["streams"] if s["codec_type"] == "video"]
        version = "web" if video["width"] == 1920 else "clean" if counts == (2,2) else "theatrical"
    if version not in VARIANTS or counts != ((2,2) if version == "clean" else (1,0)):
        raise ValueError(f"Unexpected tracks for {version}")
    _video(probe, version, LENGTH)
    tags = probe["format"]["tags"]
    if (tags.get("title") != TITLE or tags.get("artist") != "Boulea7"
            or "© OpenStreetMap contributors · ODbL 1.0" not in tags.get("comment", "")):
        raise ValueError("Missing title, author or attribution")
    if version == "web" and path.stat().st_size >= WEB_LIMIT:
        raise ValueError("Web copy must be smaller than 90 MiB")
    return counts


def assemble(art, version, dest):
    """Join validated segments and add continuous sound, chapters and optional captions."""
    if version not in VARIANTS:
        raise ValueError(version)
    edit = art/"feature/edit"
    folder = edit/"segments"
    for cut in CUTS:
        if not _cached(folder/cut.name, _source(art, cut), [version]):
            raise ValueError(f"Rebuild missing, stale or corrupt segments for {cut.name}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td, \
            tempfile.NamedTemporaryFile(mode="w", dir=folder) as listing:
        tmp = Path(td)
        for cut in CUTS:
            listing.write(f"file {cut.name}/{version}.mp4\nduration {cut.end-cut.start}\n")
        listing.flush()
        chapter_file(tmp/"chapters.txt", chapters=CHAPTERS, seconds=SECONDS, name=TITLE)
        cmd = FF + ["-f", "concat", "-i", listing.name, "-i", edit/"mandarin.wav",
                    "-f", "ffmetadata", "-i", tmp/"chapters.txt"]
        if version == "clean":
            track(tmp/"zh.srt", cues=CUES, seconds=SECONDS)
            track(tmp/"en.srt", True, cues=CUES, seconds=SECONDS)
            cmd += ["-i", edit/"instrumental.wav", "-i", tmp/"zh.srt", "-i", tmp/"en.srt"]
        cmd += ["-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "2", "-map_chapters", "2",
                "-metadata:s:a:0", "language=zho", "-metadata:s:a:0", "handler_name=普通话",
                "-disposition:a:0", "default"]
        if version == "clean":
            cmd += ["-map", "3:a:0", "-map", "4:s:0", "-map", "5:s:0", "-c:s", "mov_text",
                    "-metadata:s:a:1", "language=zxx", "-metadata:s:a:1", "handler_name=配乐与拟音",
                    "-metadata:s:s:0", "language=zho", "-metadata:s:s:1", "language=eng",
                    "-metadata:s:s:0", "handler_name=简体中文", "-metadata:s:s:1", "handler_name=English",
                    "-disposition:a:1", "0", "-disposition:s:0", "0", "-disposition:s:1", "0"]
        out = tmp/f"{version}.mp4"
        cmd += ["-c:v", "copy", "-c:a", "aac", "-ar", "48000",
                "-b:a", f"{WEB_AUDIO}k" if version == "web" else "256k",
                "-movflags", "+faststart", out]
        subprocess.run(cmd, check=True)
        verify(out, version)
        out.replace(dest)
    print(dest, dest.stat().st_size, "bytes", flush=True)
