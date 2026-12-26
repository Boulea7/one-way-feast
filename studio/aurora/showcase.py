"""Small silent motion poster for the cinema landing page."""
import argparse
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def export(art, dest):
    dest.mkdir(exist_ok=True, parents=True)
    seq = art / "frostcar/frames"
    subprocess.run(["cwebp", "-quiet", "-q", "92", "-resize", "1856", "0",
                    seq/"shot_0060.png", "-o", dest/"ice.webp"], check=True)
    subprocess.run([
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-threads", "1", "-filter_threads", "1",
        "-framerate", "24", "-start_number", "3", "-i", seq/"shot_%04d.png",
        "-vf", "scale=1280:720:flags=lanczos:out_color_matrix=bt709,format=yuv420p",
        "-an", "-c:v", "libx264", "-crf", "19", "-preset", "slow", "-threads", "2",
        "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
        "-color_range", "tv", "-frames:v", "144", "-movflags", "+faststart", dest/"aurora.mp4"
    ], check=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("art", type=Path)
    cli.add_argument("--out", type=Path, default=ROOT/"docs/screen")
    args = cli.parse_args()
    export(args.art, args.out)
