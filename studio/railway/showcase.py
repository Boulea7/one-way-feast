"""Export small WebP covers and one silent excerpt from the original Blender renders."""
import argparse
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
SCREENS={
    "rail": "nighttrain/frames/shot_0112.png",
    "film": "prologue/frames/shot_0074.png",
    "brazil":"receipt/frames/shot_0109.png",
    "vertical":"finale/frames/shot_0130.png",
    "kfc":"orbit/cuts/kfc/shot_0049.png",
    "mcd":"orbit/cuts/mcd/shot_0049.png",
    "both":"orbit/cuts/both/shot_0089.png"
}


def export(art,dest):
    dest.mkdir(exist_ok=True,parents=True)
    ff=["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-threads","1","-filter_threads","1"]
    for k,path in SCREENS.items():
        width=1856 if k=="rail" else 800
        subprocess.run(["cwebp","-quiet","-q","91","-resize",str(width),"0",
                        art/path,"-o",dest/f"{k}.webp"],check=True)
    subprocess.run(ff+["-framerate","24","-start_number","57","-i",art/"nighttrain/frames/shot_%04d.png",
        "-vf","scale=1248:702:flags=lanczos:out_color_matrix=bt709,format=yuv420p",
        "-an","-c:v","libx264","-crf","19","-preset","slow","-threads","2",
        "-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709","-color_range","tv",
        "-frames:v","128","-movflags","+faststart",dest/"depart.mp4"],check=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("art",type=Path)
    cli.add_argument("--out",type=Path,default=ROOT/"docs/screen")
    args=cli.parse_args()
    export(args.art,args.out)
