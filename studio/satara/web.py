"""Create the atlas poster and small menu illustration."""
import argparse
from pathlib import Path
from subprocess import run, Popen, PIPE
from shutil import copyfileobj

ROOT = Path(__file__).resolve().parents[2]


def encode(path, settings, output):
    run(['ffmpeg','-hide_banner','-v','error','-y','-nostdin','-filter_threads','1',
         '-threads','1','-i',str(path), *settings, str(output)],check=True)


def preview(folder, out):
    # Four takes, 120 frames. Leave the final distance for the full film.
    takes = [(1,36), (118,141), (190,213), (302,337)]
    cmd = ['ffmpeg','-hide_banner','-v','error','-nostdin','-y','-filter_threads','1',
           '-threads','1','-framerate','24','-f','image2pipe','-c:v','png','-i','pipe:0',
           '-an','-vf','scale=640:360:flags=lanczos:out_color_matrix=bt709,format=yuv420p',
           '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
           '-c:v','libx264','-preset','medium','-crf','18','-threads','1','-movflags','+faststart',
           '-metadata','comment=One Way Feast • © OpenStreetMap contributors • ODbL 1.0',str(out)]
    with Popen(cmd, stdin=PIPE) as p:
        for a,b in takes:
            for i in range(a,b+1):
                with (folder/f'{i:04d}.png').open('rb') as source:
                    copyfileobj(source,p.stdin)
        p.stdin.close()
        if p.wait():
            raise RuntimeError('Satara preview failed')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('frames',type=Path)
    ap.add_argument('--docs',type=Path,default=ROOT/'docs')
    ap.add_argument('--master',type=Path, help='Also save frame 478 from the captioned master')
    args = ap.parse_args()
    docs = args.docs
    (docs/'screen').mkdir(exist_ok=True,parents=True)
    preview(args.frames, docs/'screen/satara-loop.mp4')
    if args.master:
        (docs.parent/'report').mkdir(exist_ok=True)
        encode(args.master, ['-ss','19.875','-vf','scale=1536:864:flags=lanczos',
               '-frames:v','1','-q:v','2','-threads','1'],docs.parent/'report/satara.jpg')
    encode(args.frames/'0478.png', ['-vf','scale=1536:864:flags=lanczos',
           '-frames:v','1','-q:v','2','-threads','1'],docs/'satara.jpg')
    run(['cwebp','-quiet','-q','87','-resize','640','360',
         str(args.frames/'0001.png'),'-o',str(docs/'screen/satara.webp')],check=True)
