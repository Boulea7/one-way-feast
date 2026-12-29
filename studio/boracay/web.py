"""Create the atlas poster and small menu illustration."""
import argparse
from pathlib import Path
from subprocess import run

ROOT = Path(__file__).resolve().parents[2]


def encode(path, settings, output):
    run(['ffmpeg','-hide_banner','-v','error','-y','-nostdin','-filter_threads','1',
         '-threads','1','-i',str(path), *settings, str(output)],check=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('frames',type=Path)
    ap.add_argument('--docs',type=Path,default=ROOT/'docs')
    args = ap.parse_args()
    docs = args.docs
    (docs/'screen').mkdir(exist_ok=True,parents=True)
    encode(args.frames/'0384.png', ['-vf','scale=1536:864:flags=lanczos',
           '-frames:v','1','-q:v','2','-threads','1'],docs/'boracay.jpg')
    run(['cwebp','-quiet','-q','87','-resize','640','360',
         str(args.frames/'0260.png'),'-o',str(docs/'screen/boracay.webp')],check=True)
