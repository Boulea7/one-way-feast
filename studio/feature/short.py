"""Postmarked Moon delivery, storyboard sampling and full decoded film audits."""
import argparse
from pathlib import Path

from artwork import CHAPTERS, CUES, FPS, SECONDS, frame
from captions import track
from check import decode_audio, decode_captions, decode_picture
from render import CUTS, SHOTS, FRAMES
from transcode import VARIANTS, assemble, segments, verify

# Two samples per line, followed by the cuts and some unvoiced scale transitions.
LOOK = sorted({round(t*FPS) for a,b,*_ in CUES for t in (.68*a+.32*b, .21*a+.79*b)}
              | {c.start*FPS+9 for c in CUTS}
              | {round(t*FPS) for t in (9.21, 21.53, 33.29, 78.82, 108.34, 132.37, 136.40,
                                        137.82, 140.15, 156.60, 171.58, 176.80, 179.36)})


def extras(art,folder):
    folder.mkdir(exist_ok=True,parents=True)
    for en in (False,True):
        track(folder/("moon.en.vtt" if en else "moon.vtt"),en,cues=CUES,seconds=SECONDS)
    from screen import poster
    poster(art, folder/"moon.jpg", width=1920)
    poster(art, folder/"moon-en.jpg", width=1920, english=True)


def audit(video,sheet,version=None):
    streams,captions=verify(video,version)
    ff=["ffmpeg","-nostdin","-hide_banner","-nostats","-xerror","-threads","2",
        "-filter_threads","1","-i",video]
    if sheet:sheet.parent.mkdir(parents=True,exist_ok=True)
    decode_picture(ff,sheet,seconds=SECONDS,times=[n/FPS for n in LOOK])
    for idx in range(streams):
        decode_audio(ff,idx)
    for idx in range(captions):
        decode_captions(ff,idx,cues=CUES)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task",choices=(*VARIANTS,"sample","extras","check","segments","assemble"))
    cli.add_argument("output",type=Path,nargs="?")
    cli.add_argument("--art",type=Path,default=Path.home()/".cache/one-way-feast/art")
    cli.add_argument("--threads",type=int,default=3)
    cli.add_argument("--preset",default="medium")
    cli.add_argument("--crf",type=float,default=16)
    cli.add_argument("--force",action="store_true")
    cli.add_argument("--sheet",type=Path)
    cli.add_argument("--shot",nargs="+",choices=list(SHOTS))
    cli.add_argument("--at",type=float,nargs="+",help="Seconds, for sample only")
    cli.add_argument("--width",type=int,default=1280)
    cli.add_argument("--version",choices=VARIANTS)
    cli.add_argument("--require-plates",action="store_true",help="Forbid approximate lighting tests")
    args=cli.parse_args()
    output=args.output
    if args.task!="segments" and not output:
        cli.error("Supply an output location or the file to be audited")
    if args.shot and args.task not in ("segments","sample"):
        cli.error("Select shots only with segments or sample")
    if args.task=="assemble" and not args.version:
        cli.error("Specify --version when joining existing segments")
    if args.task=="check":
        audit(output,args.sheet,args.version)
    elif args.task=="extras":
        extras(args.art,output)
    elif args.task=="sample":
        picks=[round(t*FPS) for t in args.at] if args.at else LOOK
        for n in picks:
            if n<0 or n>=len(FRAMES):cli.error(f"Frame {n} outside film")
            key,_=FRAMES[n]
            if args.shot and key not in args.shot:continue
            image=frame(args.art,n,w=args.width,captions=True,preview=not args.require_plates)
            image.save(output/f"{n:04}_{key}.jpg")
    else:
        if args.task!="assemble":
            segments(args.art,args.shot,threads=args.threads,preset=args.preset,
                     crf=args.crf,force=args.force)
        if args.task!="segments":
            version=args.version if args.task=="assemble" else args.task
            assemble(args.art,version,output)
            audit(output,args.sheet,version)


if __name__=="__main__":
    main()
