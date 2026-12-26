"""Optional POSIX lock for local chapters sharing one GPU. Run before Blender."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys


def main(args):
    if not args:
        raise SystemExit("Usage: python studio/render_queue.py blender -b ...")
    directory = Path.home() / ".cache" / "one-way-feast" / "art"
    directory.mkdir(exist_ok=True, parents=True)
    os.nice(15)
    with (directory / "gpu.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        print("GPU ready", flush=True)
        return subprocess.call(args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
