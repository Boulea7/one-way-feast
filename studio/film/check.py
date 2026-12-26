"""Decode a released film, verify tracks and chapters, and optionally print a review sheet."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

import numpy as np
from PIL import Image

from captions import CHAPTERS, CUES, tc

FPS, SECONDS = 24, 84
TIMES = [1.25, 5, 9.5, 12.25, 17, 22.8, 25.3, 30.5, 34.2, 41.4,
         46.6, 52.5, 56.7, 60.7, 64.7, 68.7, 72.25, 74.5, 78.6, 82.1]


def expect(cond, reason):
    if not cond:
        raise ValueError(reason)


def parse(path,*,seconds=SECONDS,chapters=CHAPTERS):
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_chapters", "-of", "json", path]))
    def streams(kind):
        return [s for s in probe["streams"] if s["codec_type"] == kind]
    video, = streams("video")
    audio, subs = streams("audio"), streams("subtitle")
    size = video["width"], video["height"]
    expect(size in ((1920, 1080), (3840, 2160)), "Unexpected frame size")
    expect(video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p"
           and video["avg_frame_rate"] == "24/1" and video["sample_aspect_ratio"] == "1:1"
           and video["color_range"] == "tv" and video["color_space"] == "bt709"
           and video["color_transfer"] == "bt709" and video["color_primaries"] == "bt709",
           "Incorrect video metadata")
    expect(int(video["nb_frames"]) == FPS*seconds and float(video["duration"]) == seconds,
           "Wrong video length")
    clean = len(audio) == 2
    expect([a["tags"]["language"] for a in audio] == (["zho","zxx"] if clean else ["zho"]),
           "Missing or mislabelled audio")
    expect([s["tags"]["language"] for s in subs] == (["zho", "eng"] if clean else []),
           "Missing or mislabelled captions")
    expect(all(a["codec_name"] == "aac" and a["sample_rate"] == "48000" and
               a["channels"] == 2 and abs(float(a["duration"])-seconds) < .03 and
               a["disposition"]["default"] == (i == 0) for i,a in enumerate(audio)),
           "Audio format or track order differs")
    expect([(float(c["start_time"]), c["tags"]["title"]) for c in probe["chapters"]] == chapters,
           "Chapter list differs")
    print(path.name, *size, len(chapters), "chapters", flush=True)
    return len(audio), len(subs)


def decode_picture(ff, sheet,*,seconds=SECONDS,times=TIMES):
    width, height = 400, 225
    picks = [round(t*FPS) for t in times]
    if sheet:
        expect(picks and len(set(picks)) == len(picks), "Review times must resolve to distinct frames")
        expect(min(picks) >= 0 and max(picks) < FPS * seconds, "Review time outside movie")
    album = Image.new("RGB", (4*width, ((len(picks)+3)//4)*height)) if sheet else None
    cmd = ff + ["-v", "error", "-map", "0:v:0", "-vf", f"scale={width}:{height}:flags=lanczos",
                "-pix_fmt", "rgb24", "-threads:v", "1", "-fps_mode", "passthrough",
                "-f", "rawvideo", "-"]
    prev, repeated, longest, dark = None, 0, 0, []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as pipe:
        for n in range(FPS * seconds):
            frame = pipe.stdout.read(width * height * 3)
            expect(len(frame) == width * height * 3, f"Truncated frame at {n}")
            a = np.frombuffer(frame, dtype=np.uint8).reshape(height, width, 3)
            # Intentional dips at the head, the cut to credits, and the final fade.
            if a.max() < 48 and min(abs(n - t*FPS) for t in ((0, 80, seconds) if seconds == SECONDS else (0, seconds))) > 6:
                dark.append(n)
            if album is not None and n in picks:
                i = picks.index(n)
                album.paste(Image.fromarray(a), (i%4*width, i//4*height))
            repeated = repeated+1 if prev == frame else 0
            longest = max(longest, repeated)
            prev = frame
        expect(not pipe.stdout.read(), "Unexpected frames at end")
    if pipe.returncode:
        raise subprocess.CalledProcessError(pipe.returncode, cmd)
    expect(not dark, f"Check dark frames at {dark[:10]}")
    expect(longest < FPS, f"Unexpected freeze for {longest} frames")
    print(FPS*seconds, "decoded, longest exact repeat", longest, flush=True)
    if album is not None:
        album.save(sheet, quality=94)


def decode_audio(ff, i):
    result = subprocess.run(ff + ["-map", f"0:a:{i}", "-af", "ebur128=peak=true",
                                  "-f", "null", "-"], capture_output=True, check=True)
    summary = result.stderr.decode().rsplit("Summary:",1)[-1]
    lu = float(re.search(r"\bI:\s+([-\d.]+) LUFS", summary).group(1))
    peak = float(re.search(r"\bPeak:\s+([-\d.]+) dBFS", summary).group(1))
    print(f"audio {i}  {lu:.1f} LUFS  {peak:.1f} dBTP", flush=True)
    expect(-16.3 < lu < -14.9 and peak < -.5, "Review loudness or peak level")


def decode_captions(ff, i,*,cues=CUES):
    src = subprocess.check_output(ff+["-v", "error", "-map", f"0:s:{i}", "-f", "srt", "-"])
    blocks = src.decode("utf-8").replace("\r", "").strip().split("\n\n")
    expect(len(blocks) == len(cues), f"Incomplete subtitle stream {i}")
    for n,(cue,block) in enumerate(zip(cues,blocks),1):
        _,stamp,words = block.split("\n",2)
        expect(stamp == f"{tc(cue[0],',')} --> {tc(cue[1],',')}" and words == cue[2+i],
               f"Subtitle {i} cue {n} differs")
    print(f"track {i}  {len(blocks)} captions", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("film", type=Path)
    cli.add_argument("--sheet", type=Path)
    args = cli.parse_args()
    streams, captions = parse(args.film)
    ffmpeg = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror", "-threads", "2",
              "-filter_threads", "1", "-i", args.film]
    decode_picture(ffmpeg, args.sheet)
    for idx in range(streams):
        decode_audio(ffmpeg, idx)
    for idx in range(captions):
        decode_captions(ffmpeg, idx)
    with args.film.open("rb") as fp:
        print(hashlib.file_digest(fp, "sha256").hexdigest())
