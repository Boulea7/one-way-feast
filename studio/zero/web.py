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
    # Five seconds of movement. One beat per twelve frames.
    takes = [(1,24), (35,70), (222,245), (380,403), (564,575)]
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
            raise RuntimeError('Zero preview failed')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('frames',type=Path)
    ap.add_argument('--docs',type=Path,default=ROOT/'docs')
    ap.add_argument('--master',type=Path, help='Also save frame 65 from the captioned master')
    args = ap.parse_args()
    docs = args.docs
    (docs/'screen').mkdir(exist_ok=True,parents=True)
    preview(args.frames, docs/'screen/zero-loop.mp4')
    if args.master:
        (docs.parent/'report').mkdir(exist_ok=True)
        encode(args.master, ['-ss','2.667','-vf','scale=1536:864:flags=lanczos',
               '-frames:v','1','-q:v','2','-threads','1'],docs.parent/'report/zero.jpg')
    encode(args.frames/'0079.png', ['-vf','scale=1536:864:flags=lanczos',
           '-frames:v','1','-q:v','2','-threads','1'],docs/'zero.jpg')
    run(['cwebp','-quiet','-q','87','-resize','640','360',
         str(args.frames/'0079.png'),'-o',str(docs/'screen/zero.webp')],check=True)
