"""Combine the four 3D scenes with the score and both caption tracks. Only sample sheets may use preview frames."""
import argparse
import hashlib
from pathlib import Path
import sys

from artwork import CHAPTERS, CUES, FPS, LENGTH, PROJECT, SECONDS, TITLE, frame
from captions import track
from encode import encode
from check import decode_audio, decode_captions, decode_picture, parse

LOOK=[
    1.38,2.47,3.64,5.83,7.54,9.44,11.06,12.72,13.31,14.58,
    15.64,16.76,18.74,19.40,20.31,21.86,23.52,25.00,26.15,27.81,
    29.40,31.37,32.92,33.98,36.62,37.72,40.99,42.91,44.04,45.54,
    47.18,48.92,50.19,53.12,56.68,58.97,59.36,60.87,62.74,64.99,
    66.41,67.20,68.33,70.48,73.32,74.97,76.48,77.77,78.52,80.92,
    82.37,83.92,84.93,86.92,88.23,89.42,90.90,92.57,95.34,97.26,
    98.87,100.61,102.27,103.37,
]


def extras(art,folder):
    folder.mkdir(exist_ok=True,parents=True)
    for en in (False,True):
        track(folder/("ice.en.vtt" if en else "ice.vtt"),en,cues=CUES,seconds=SECONDS)
    frame(art,56,w=1920).save(folder/"ice.jpg",95)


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
        encode(args.art/"aurora",args.task,args.output,args.threads,"slow",
               21.75 if args.task=="web" else 16,LENGTH,chapters=CHAPTERS,cues=CUES,
               seconds=SECONDS,title=TITLE,compose=lambda i:frame(args.art,i))
        audit(args.output,args.sheet)


if __name__=="__main__":
    main()
