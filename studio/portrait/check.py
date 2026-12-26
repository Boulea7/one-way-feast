"""Fully decode the portrait short and build a phone-size review sheet."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

FPS, LENGTH = 24, 36
DEFAULT = Path.home()/".cache/one-way-feast/art/portrait/one-way-feast-vertical.mp4"


def check(path):
    probe = json.loads(subprocess.check_output(
        ["ffprobe","-v","error","-show_streams","-of","json",path]))
    video,audio = probe["streams"]
    if not (video["width"]==1080 and video["height"]==1920
            and int(video["nb_frames"])==FPS*LENGTH and video["avg_frame_rate"]=="24/1"
            and video["pix_fmt"]=="yuv420p" and video["color_space"]=="bt709"
            and video["color_primaries"]=="bt709" and video["color_transfer"]=="bt709"
            and video["color_range"]=="tv" and audio["channels"]==2 and audio["sample_rate"]=="48000"
            and abs(float(audio["duration"])-LENGTH)<.03):
        raise ValueError("Unexpected video or audio format")
    ff = ["ffmpeg","-v","error","-xerror","-threads","1","-filter_threads","1","-i",path]
    subprocess.run(ff+["-map","0:a:0","-f","null","-"],check=True)
    cmd = ff+["-map","0:v:0","-vf","scale=270:480:flags=lanczos",
              "-f","rawvideo","-pix_fmt","rgb24","-"]
    # Use actual frames after H.264 compression for visual checks.
    times = [2.9,6.6,9.0,12.5,16.5,20.5,25.5,30.2,34.]
    indices = [round(t*FPS) for t in times]
    sheet = Image.new("RGB",(3*270,3*480))
    prev = None
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as pipe:
        for n in range(FPS*LENGTH):
            frame = pipe.stdout.read(270*480*3)
            if frame == prev:
                raise ValueError(f"Repeated frame {n}")
            rgb = np.frombuffer(frame,dtype=np.uint8).reshape(480,270,3)
            if rgb.max()<60 and min(abs(n-k*FPS) for k in [0,32,36])>6:
                raise ValueError(f"Dark frame {n}")
            if n in indices:
                j = indices.index(n)
                sheet.paste(Image.fromarray(rgb),(j%3*270,j//3*480))
            prev = frame
        if pipe.stdout.read():
            raise ValueError("Unexpected tail")
    if pipe.returncode:
        raise subprocess.CalledProcessError(pipe.returncode,cmd)
    sheet.save(path.with_name("preview.jpg"),quality=95)
    with path.open("rb") as f:
        print(path.name,hashlib.file_digest(f,"sha256").hexdigest())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("film",nargs="?",type=Path,default=DEFAULT)
    check(ap.parse_args().film)
