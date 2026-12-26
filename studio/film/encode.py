"""Encode a web cut, the subtitled theatrical cut, or a caption-selectable master."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from captions import caption, chapter_file, track, CHAPTERS, CUES
from edit import DEFAULT_ART, LENGTH, FPS, Frame, W, H

VARIANTS=("theatrical","clean","web")


def encode(art,version,dest,threads,preset,crf,frames,*,chapters=CHAPTERS,cues=CUES,
           seconds=84,title="单程食旅 · One Way Feast",compose=None):
    picture=art/"edit/picture"
    web=version=="web"
    hard=version=="theatrical"
    interactive=version=="clean"
    dest.parent.mkdir(exist_ok=True,parents=True)
    temp=dest.with_suffix(".rendering.mp4")
    if not compose and any(not (picture/f"shot_{i:04d}.png").is_file() for i in range(frames)):
        raise FileNotFoundError("Complete the 4K composite before encoding.")
    with tempfile.TemporaryDirectory(prefix="feast-chapters-") as td:
        tmp=Path(td)
        chapter_file(tmp/"chapters.txt",chapters=chapters,seconds=seconds,name=title)
        track(tmp/"zh.srt",cues=cues,seconds=seconds)
        track(tmp/"en.srt",True,cues=cues,seconds=seconds)
        cmd=["ffmpeg","-hide_banner","-nostdin","-nostats","-loglevel","error","-y",
             "-threads","2","-filter_threads","2"]
        if hard or compose:
            cmd+=["-f","rawvideo","-pixel_format","rgba","-video_size",f"{W}x{H}",
                  "-framerate",str(FPS),"-i","pipe:0"]
        else:
            cmd+=["-framerate",str(FPS),"-start_number","0","-i",str(picture/"shot_%04d.png")]
        cmd+=["-i",str(art/"edit/mandarin.wav"),"-f","ffmetadata","-i",str(tmp/"chapters.txt")]
        if interactive:
            cmd+=["-i",str(art/"edit/instrumental.wav"),"-i",str(tmp/"zh.srt"),"-i",str(tmp/"en.srt")]
        cmd+=["-map","0:v:0","-map","1:a:0","-map_metadata","2","-map_chapters","2",
              "-metadata:s:a:0","language=zho","-metadata:s:a:0","handler_name=普通话",
              "-disposition:a:0","default"]
        if interactive:
            cmd+=["-map","3:a:0","-map","4:s:0","-map","5:s:0","-c:s","mov_text",
                  "-metadata:s:a:1","language=zxx","-metadata:s:a:1","handler_name=配乐与拟音",
                  "-metadata:s:s:0","language=zho","-metadata:s:s:1","language=eng",
                  "-metadata:s:s:0","handler_name=简体中文","-metadata:s:s:1","handler_name=English",
                  "-disposition:a:1","0","-disposition:s:0","0","-disposition:s:1","0"]
        dim="1920:1080" if web else "3840:2160"
        opts="in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int"
        tags="setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
        quality=crf or ("19" if web else "16.5")
        points=",".join(str(start) for start,_ in chapters if start*FPS<frames)
        cmd+=["-t",str(frames/FPS),"-c:v","libx264","-threads:v",str(threads),"-preset",preset,
              "-profile:v","high","-crf",str(quality),"-g","72","-force_key_frames",points,
              "-pix_fmt","yuv420p","-vf",f"scale={dim}:{opts},setsar=1,{tags}",
              "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
              "-c:a","aac","-ar","48000","-b:a","192k" if web else "256k",
              "-movflags","+faststart",str(temp)]
        if hard or compose:
            process=subprocess.Popen(cmd,stdin=subprocess.PIPE)
            try:
                for i in range(frames):
                    if compose:
                        f=compose(i)
                    else:
                        f=Frame(art)
                        f.image(picture/f"shot_{i:04d}.png")
                    if hard:
                        caption(f,i/FPS,cues=cues)
                    process.stdin.write(memoryview(f.pixels()).cast("B"))
                    if (i+1)%120==0: print("Fed",i+1,flush=True)
            finally:
                process.stdin.close()
                code=process.wait()
            if code: raise subprocess.CalledProcessError(code,cmd)
        else:
            subprocess.run(cmd,check=True)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams",
                                             "-show_chapters","-show_format","-of","json",temp]))
    video,=[s for s in probe["streams"] if s["codec_type"]=="video"]
    if not (video["width"]==(1920 if web else W) and video["height"]==(1080 if web else H)
            and int(video["nb_frames"])==frames and video["avg_frame_rate"]=="24/1"
            and all(video.get(k)=="bt709" for k in ("color_space","color_transfer","color_primaries"))
            and video.get("color_range")=="tv" and video["pix_fmt"]=="yuv420p"):
        raise RuntimeError("Unexpected video format")
    audio=[s for s in probe["streams"] if s["codec_type"]=="audio"]
    if len(audio)!=(2 if interactive else 1) or any(abs(float(a["duration"])-frames/FPS)>.04 for a in audio):
        raise RuntimeError("Review audio length and channels")
    if frames==seconds*FPS and len(probe["chapters"])!=len(chapters):
        raise RuntimeError("Missing MP4 chapters")
    if web and temp.stat().st_size>92*1024**2:
        raise RuntimeError("Raise --crf for web publication.")
    temp.replace(dest)
    with dest.open("rb") as fp:
        print(dest,dest.stat().st_size,hashlib.file_digest(fp,"sha256").hexdigest())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("version",choices=VARIANTS)
    p.add_argument("output",type=Path)
    p.add_argument("--art",type=Path,default=DEFAULT_ART)
    p.add_argument("--threads",type=int,default=4)
    p.add_argument("--preset",default="medium")
    p.add_argument("--crf",type=float)
    p.add_argument("--frames",type=int,default=LENGTH,help="Short proof encodes only")
    a=p.parse_args()
    encode(a.art,a.version,a.output,a.threads,a.preset,a.crf,a.frames)
