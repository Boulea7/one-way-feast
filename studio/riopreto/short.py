"""Combine the five 3D scenes with the score and both caption tracks. No preview substitutions."""
import argparse
import hashlib
from pathlib import Path
import sys

from artwork import CHAPTERS, CUES, FPS, LENGTH, PROJECT, SECONDS, TITLE, frame
from captions import track
from encode import encode
from check import decode_audio, decode_captions, decode_picture, parse

LOOK=[.65,2.5,4.72,6.82,9.5,11.6,13.6,16.83,19.2,21.85,23.42,24.6,
      26.5,28.5,31.1,33.35,36.72,38.75,40.6,42.96]


def extras(art,folder):
    folder.mkdir(exist_ok=True,parents=True)
    for en in (False,True):
        track(folder/("brazil.en.vtt" if en else "brazil.vtt"),en,cues=CUES,seconds=SECONDS)
    frame(art,118,w=1920).save(folder/"brazil.jpg",95)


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
            frame(args.art,round(t*FPS),w=1280,captions=True).save(args.output/f"{t:05.2f}.jpg")
    else:
        encode(args.art/"riopreto",args.task,args.output,args.threads,"slow",
               19 if args.task=="web" else 16,LENGTH,chapters=CHAPTERS,cues=CUES,
               seconds=SECONDS,title=TITLE,compose=lambda i:frame(args.art,i))
        audit(args.output,args.sheet)


if __name__=="__main__":
    main()
