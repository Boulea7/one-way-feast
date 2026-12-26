"""Combine the five 3D scenes with the score and both caption tracks. Only sample sheets may use preview frames."""
import argparse
import hashlib
from pathlib import Path
import sys

from artwork import CHAPTERS, CUES, FPS, LENGTH, PROJECT, SECONDS, TITLE, frame
from captions import track
from encode import encode
from check import decode_audio, decode_captions, decode_picture, parse

LOOK=[1.45,3.28,4.67,6.6,9.35,10.96,13.5,15.12,16.95,19.7,21.97,23.42,
      24.94,26.3,28.99,30.27,33.31,35.65,37.3,38.51,40.98,42.76,44.73,46.83,
      49.36,50.71,52.43,53.53,54.73,56.75,59.32,61.72,63.46,65.21,66.49,68.94,
      70.95,72.53,74.36,75.78,77.47,79.74,80.26,82.84,84.96,86.47,87.24,87.61]


def extras(art,folder):
    folder.mkdir(exist_ok=True,parents=True)
    for en in (False,True):
        track(folder/("rail.en.vtt" if en else "rail.vtt"),en,cues=CUES,seconds=SECONDS)
    frame(art,112,w=1920).save(folder/"rail.jpg",95)


def audit(video,sheet):
    streams,captions=parse(video,seconds=SECONDS,chapters=CHAPTERS)
    ff=["ffmpeg","-nostdin","-hide_banner","-nostats","-xerror","-threads","2",
        "-filter_threads","1","-i",video]
    decode_picture(ff,sheet,seconds=SECONDS,times=LOOK)
    for idx in range(streams):
        decode_audio(ff,idx)
    for idx in range(captions):
        decode_captions(ff,idx,cues=CUES)
    with video.open("rb") as h:
        print(video,hashlib.file_digest(h,"sha256").hexdigest())


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task",choices=["clean","theatrical","web","extras","check","sample"])
    cli.add_argument("output",type=Path)
    cli.add_argument("--art",type=Path,default=Path.home()/".cache/one-way-feast/art")
    cli.add_argument("--threads",type=int,default=3)
    cli.add_argument("--sheet",type=Path)
    args=cli.parse_args()
    if args.task=="check":
        audit(args.output,args.sheet)
    elif args.task=="extras":
        extras(args.art,args.output)
    elif args.task=="sample":
        for t in LOOK:
            frame(args.art,round(t*FPS),w=1280,captions=True,preview=True).save(args.output/f"{t:05.2f}.jpg")
    else:
        encode(args.art/"signal",args.task,args.output,args.threads,"slow",
               19 if args.task=="web" else 16,LENGTH,chapters=CHAPTERS,cues=CUES,
               seconds=SECONDS,title=TITLE,compose=lambda i:frame(args.art,i))
        audit(args.output,args.sheet)


if __name__=="__main__":
    main()
