"""One unbroken 84-second take, from the first store to the last."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

from course import Journey, SIZE, FPS, SECONDS
from tracking import Stage
from graphics import W, H
from stations import Plan, PROGRAM
from instruments import Instruments
from check import decode_picture, decode_audio, expect

# Recent FFmpeg propagates raw RGBA's unspecified primaries and transfer
# through scale unless the filter output itself is also explicitly tagged.
BT709 = 'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'


def cuts(plan):
    # Use an integer clock for unambiguous MP4 chapter boundaries.
    return [(round(b.arrival*1000) if i else 0, f'{b.name} · {b.seq:,}')
            for i,b in enumerate(plan.labels)]


def web_index():
    """The atlas uses the film clock itself. No independent browser interpolation."""
    index = {}
    for k in PROGRAM:
        r = Journey(k)
        p = Plan(r)
        index[k] = {
            "name": PROGRAM[k][1], "score": PROGRAM[k][4],
            "visits": r.visits.tolist(),
            "markers": [{"time": 0 if i == 0 else round(item.arrival*FPS)/FPS,
                         "index":item.seq-1, "id":r.stops[item.seq-1]["id"], "name":item.name}
                        for i,item in enumerate(p.labels)]
        }
    return (json.dumps(index, ensure_ascii=False, separators=(',',':'))+'\n').encode('utf-8')


def metadata(plan, path):
    _,title,_,_,music,_=PROGRAM[plan.route.key]
    text=[';FFMETADATA1',f'title=单程食旅 · {title}', 'album=单程食旅 / One Way Feast',
          f'artist=One Way Feast · 《{music}》',
          'comment=© OpenStreetMap contributors · ODbL 1.0 | https://github.com/Boulea7/one-way-feast']
    chapters=cuts(plan)
    for (start,label), end in zip(chapters,[t for t,_ in chapters[1:]]+[SECONDS*1000]):
        text.extend(['[CHAPTER]','TIMEBASE=1/1000',f'START={start}',f'END={end}',f'title={label}'])
    path.write_text('\n'.join(text)+'\n',encoding='utf-8')


def confirm(plan, movie, is_web=False):
    focus = 1920 if is_web else W
    meta = json.loads(subprocess.check_output(
        ['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',movie]))
    v, = [s for s in meta['streams'] if s['codec_type']=='video']
    a, = [s for s in meta['streams'] if s['codec_type']=='audio']
    expect((v['width'],v['height']) == (focus,focus*9//16), 'Size mismatch')
    expect(v['avg_frame_rate']=='24/1' and int(v['nb_frames'])==SIZE and
           v['pix_fmt']=='yuv420p' and v['codec_name']=='h264' and v['color_range']=='tv' and
           v['sample_aspect_ratio']=='1:1' and float(v['duration'])==84 and
           all(v[k]=='bt709' for k in ('color_space','color_transfer','color_primaries')),
           'Picture format')
    expect(a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000' and
           abs(float(a['duration'])-84)<.03 and a['tags']['language']=='zxx','Sound format')
    got=[(round(float(c['start_time'])*1000),c['tags']['title']) for c in meta['chapters']]
    expect(cuts(plan)==got, 'Incorrect city markers')
    if is_web:
        expect(movie.stat().st_size < 92*1024**2,'Reduce the bitrate for GitHub Pages.')
    with movie.open('rb') as fp:
        print(f'{movie.name}  {focus}px  {len(got)} chapters  {movie.stat().st_size:,} bytes',
              hashlib.file_digest(fp,'sha256').hexdigest(),flush=True)


def render(plan,args):
    route = plan.route
    width = args.width if args.preview else W
    dial = Instruments(plan,args.art)
    stage = Stage(route,args.art,width)

    def image(n):
        f,c=stage.render(n)
        dial.draw(f,n)
        return f

    start=time.monotonic()
    if args.preview:
        for t in args.preview:
            n=min(SIZE-1,max(0,round(t*FPS)))
            image(n).save(args.out/f'{route.key}-{t:.2f}.jpg',96)
        print('Rendered',len(args.preview),'frames in',round(time.monotonic()-start,2),'s')
        return

    movie = args.out
    movie.parent.mkdir(exist_ok=True,parents=True)
    pending = movie.with_suffix('.rendering.mp4')
    wav = args.art/'music'/f'{route.key}.wav'
    if not wav.is_file():
        raise FileNotFoundError(wav)
    with tempfile.TemporaryDirectory(prefix='journeys-') as work:
        chapter = Path(work)/'chapters.txt'
        metadata(plan,chapter)
        cue = ','.join(str(t/1000) for t,_ in cuts(plan))
        color = 'scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int'
        cmd=['ffmpeg','-v','error','-nostdin','-y','-threads','1','-filter_threads','1',
             '-f','rawvideo','-pixel_format','rgba','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0',
             '-i',wav,'-f','ffmetadata','-i',chapter,'-map','0:v:0','-map','1:a:0',
             '-map_metadata','2','-map_chapters','2','-metadata:s:a:0','language=zxx',
             '-metadata:s:a:0',f'handler_name=《{PROGRAM[route.key][4]}》',
             '-t',str(SECONDS),'-c:v','libx264','-threads:v',str(args.threads),'-preset',args.preset,
             '-crf',str(args.crf),'-g','72','-force_key_frames',cue,'-profile:v','high',
             '-pix_fmt','yuv420p','-vf',color+',setsar=1,'+BT709,'-color_range','tv','-colorspace','bt709',
             '-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-ar','48000','-b:a','256k',
             '-movflags','+faststart',pending]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
            for n in range(SIZE):
                picture=image(n).pixels()
                process.stdin.write(memoryview(picture).cast('B'))
                if n==7 or (n+1)%96==0:
                    elapsed=time.monotonic()-start
                    print(f'{n+1:4} / {SIZE}, {elapsed:.1f}s  {(n+1)/elapsed:.2f} fps', flush=True)
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode,cmd)
    confirm(plan,pending)
    pending.replace(movie)


def transcode(plan, args):
    """Make a lightweight 1080p edition from the checked UHD master."""
    pending = args.out.with_suffix('.rendering.mp4')
    args.out.parent.mkdir(exist_ok=True,parents=True)
    confirm(plan,args.web)
    subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-filter_threads','1','-threads','2',
                    '-i',args.web,'-map','0:v:0','-map','0:a:0','-map_metadata','0','-map_chapters','0',
                    '-vf','scale=1920:1080:flags=lanczos+accurate_rnd,setsar=1,'+BT709,
                    '-c:v','libx264','-threads:v',str(args.threads),'-preset',args.preset,'-crf',str(args.crf),
                    '-profile:v','high','-pix_fmt','yuv420p','-g','72','-color_range','tv',
                    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                    '-c:a','copy','-movflags','+faststart',pending],check=True)
    confirm(plan,pending,True)
    pending.replace(args.out)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('key',choices=(*PROGRAM,'index'))
    cli.add_argument('--art',type=Path,default=Path.home()/'.cache/one-way-feast/art')
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--width',type=int,default=W)
    cli.add_argument('--threads',type=int,default=3)
    cli.add_argument('--preset',default='slow')
    cli.add_argument('--crf',type=float)
    cli.add_argument('--preview',type=float,nargs='+',help='Seconds for review stills')
    cli.add_argument('--web',type=Path,help='Source UHD movie for a web transcode')
    cli.add_argument('--check',action='store_true')
    cli.add_argument('--sheet',type=Path)
    args=cli.parse_args()
    if args.key=='index':
        index=web_index()
        if args.check:
            expect(args.out.read_bytes()==index,'The web clocks are out of date')
        else:
            args.out.write_bytes(index)
        print(len(index),'bytes of chapter and frame records')
        return
    plan=Plan(Journey(args.key))
    if args.crf is None:
        args.crf=20 if args.web else 16
    if args.check:
        confirm(plan,args.out, bool(args.web))
        ff=['ffmpeg','-nostdin','-hide_banner','-nostats','-xerror','-threads','2','-filter_threads','1','-i',args.out]
        decode_picture(ff,args.sheet)
        decode_audio(ff,0)
    elif args.web:
        transcode(plan,args)
    else:
        render(plan,args)


if __name__=='__main__':
    main()
