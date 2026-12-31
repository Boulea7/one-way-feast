"""Typeset the 32-second stop-pair film and deliver 4K video with optional transcripts."""
import argparse
from pathlib import Path
from math import ceil
import subprocess
import sys

from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'studio'))
from mx.finish import (
    INK, PAPER, WHITE, GOLD, NOTO, NATIVE,
    Mark, face, register, ease, dim, optional_captions,
)

CHERRY='#CC0025'
NIGHT='#032C36'
MINT='#80F8E6'


def text(s,size,paint=WHITE,weight=910,lang='zh'):
    width=ceil(face(lang,size,weight).getlength(s)/2)
    mark=Mark(width+54,56+size*1.41)
    mark.type(s,27,mark.im.height/4-3,size,paint,lang,weight)
    return mark.shadow()


def slug(place,brand):
    """A destination tag and a cut-paper pin, just inside the title-safe area."""
    f=face('zh',39,750)
    width=ceil(f.getlength(place)/2)+120
    t=Mark(width+36,130)
    t.rect(17,20,width,79,INK,40)
    x,y=61,57
    colour=brand
    t.disc(x,y-4,18,colour)
    t.pen.polygon([dim(x-14,y+7),dim(x+14,y+7),dim(x,y+24)],fill=colour)
    t.disc(x,y-4,7,INK)
    t.type(place,98,y,39,WHITE,weight=750)
    return t.shadow()


def address(name,detail,dark=False):
    """Marquee-orange and red name blocks change on the two shop cuts."""
    back,ink=(CHERRY,WHITE) if dark else (GOLD,INK)
    width=ceil(face('zh',57,800).getlength(detail)/2)
    t=Mark(width+323,175)
    t.rect(22,21,width+268,119,PAPER,16)
    t.rect(22,21,221,119,back,16)
    t.rect(221,21,23,119,back)
    t.type(name,133,76,55,ink,weight=920,anchor='mm')
    t.type(detail,276,77,57,INK)
    return t.shadow()


def floor(badge,scene,code):
    t=Mark(651,173)
    t.rect(21,18,604,124,NIGHT,19)
    t.rect(34,31,98,98,GOLD,12)
    t.type(badge,83,77,83,INK,'cond',anchor='mm')
    t.type(scene,158,77,51,WHITE)
    t.rect(417,49,3,62,'#87A4A4')
    t.type(code,447,78,53,MINT,'mono')
    return t.shadow()


def cue(s,size=54,bg=INK,paint=PAPER):
    w=ceil(face('zh',size,830).getlength(s)/2)
    t=Mark(w+126,163)
    t.rect(23,21,w+80,110,bg,19)
    t.type(s,63,73,size,paint,weight=830)
    return t.shadow()


def counter():
    t=Mark(495,374)
    t.type('49',14,178,327,GOLD,'cond',anchor='lm')
    t.type('对',303,245,86,WHITE,weight=910)
    t.rect(32,344,367,6,PAPER,3)
    return t.shadow()


def count_row(n,detail):
    t=Mark(531,134)
    t.type(n,27,61,74,GOLD,'cond',anchor='lm')
    t.type(detail,132,64,46,PAPER)
    return t.shadow()


def film_tag():
    t=Mark(610,123)
    for j in range(3):
        t.rect(26+22*j,30,14,44,GOLD if j==0 else PAPER)
    t.type('ONE WAY FEAST',119,52,39,PAPER,'en',955)
    return t.shadow()


def playlist():
    return {
        'one':text('两家店，',116,WHITE),
        'zero':text('零米？',124,GOLD),
        'north':slug('秦皇岛 · 万达广场',GOLD),
        'thai':slug('曼谷 · 暹罗百丽宫',MINT),
        'mcd':address('麦当劳','两个铺号，一家店'),
        'kfc':address('肯德基','另一家在 1033 铺',True),
        'onemap':cue('两家店，共用一个商场坐标'),
        'mock':cue('布局示意',32,(27,17,13,206),WHITE),
        'g':floor('G','首层商场','TH231'),
        'five':floor('5','五楼影院','TH261'),
        'lift':cue('楼上还有一家麦当劳',51,NIGHT,WHITE),
        'twins':cue('两家麦当劳',61,NIGHT,WHITE),
        'point':cue('同一个坐标',61,GOLD,INK),
        'keyboard':cue('每一键，两家店'),
        'flag':text('共用坐标',69,PAPER),
        'stat':counter(),
        'mixed':count_row('48','麦当劳和肯德基'),
        'same':count_row('01','两家麦当劳'),
        'brand':film_tag(),
        'end1':text('地图上',92,PAPER),
        'end2':text('相距零米。',113,GOLD),
        'end3':text('楼里得走多远？',67,PAPER),
        'end4':text('还没量过。',67,PAPER),
    }


def paint(frame,i,titles):
    assert 1<=i<=768 and frame.mode=='RGB' and frame.width*9==frame.height*16
    r=frame.width/NATIVE[0]

    def put(name,x,y,a=1,mid=False):
        if a<.001:return
        t=titles[name]
        cx=x-t.width/4 if mid else x
        left,top=dim(cx,y)
        assert min(left,top)>=0 and left+t.width<=3840 and top+t.height<=2160,(name,i,cx,y,t.size)
        if r!=1:
            t=t.resize((round(t.width*r),round(t.height*r)),Image.Resampling.LANCZOS)
        mask=t.getchannel('A')
        if a<1:mask=mask.point(lambda w:w*a)
        frame.paste(t,(round(left*r),round(top*r)),mask)

    def band(name,start,end,y=842,x=960,fade=7):
        a=ease((i-start)/fade)*ease((end-i)/fade)
        put(name,x,y+23*(1-a),a,True)

    def rise(name,x,y,start,end=796,dur=10):
        a=ease((i-start)/dur)
        put(name,x,y+28*(1-a),a*ease((end-i)/7))

    if i<=96:
        rise('one',156,168,22,97)
        rise('zero',1328,161,42,97)
    elif i<=288:
        rise('north',56,32,96,289,7)
        if i<=192:
            band('mcd',97,145)
            band('kfc',145,193)
        else:
            band('onemap',195,288,881)
            rise('mock',1607,23,199,289)
    elif i<=552:
        rise('thai',55,30,288,358,7)
        if i<=420:
            band('g',290,359,838)
            band('lift',361,420,846)
        else:
            band('five',421,483,837)
            rise('twins',73,358,503,553,7)
            rise('point',73,491,507,553,7)
            rise('mock',1607,23,488,552)
    elif i<=672:
        band('keyboard',556,606,857)
        rise('flag',87,141,608)
        rise('stat',87,262,611)
        rise('mixed',87,635,615)
        rise('same',87,759,618)
    else:
        rise('brand',103,138,673)
        rise('end1',103,251,678)
        rise('end2',97,362,684)
        rise('end3',103,589,698)
        rise('end4',103,682,716)
    return frame


def probe(folder,width):
    out=folder/'titles'
    out.mkdir(exist_ok=True)
    titles=playlist()
    indices=(1,27,40,51,66,92,110,124,142,161,182,208,232,273,310,345,383,407,437,
             475,504,523,541,569,599,615,629,653,669,684,695,710,732,766)
    for i in indices:
        with Image.open(folder/'uhd'/f'{i:04d}.png') as pic:
            pic.thumbnail((width,width*9//16),Image.Resampling.LANCZOS)
            paint(pic,i,titles).save(out/f'{i:04d}.png')


def output_args(path, web=False):
    size = '1920:1080' if web else '3840:2160'
    vf = (f'scale={size}:in_range=full:out_range=tv:out_color_matrix=bt709:'
          'flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,'
          'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    subs = [] if web else [
        '-map','2:s:0','-map','3:s:0','-map','4:s:0','-c:s','mov_text',
        '-metadata:s:s:0','language=zho','-metadata:s:s:1','language=eng',
        '-metadata:s:s:0','handler_name=简体中文','-metadata:s:s:1','handler_name=English',
        '-metadata:s:s:2','language=tha','-metadata:s:s:2','handler_name=ไทย',
        '-disposition:s:0','0','-disposition:s:1','0','-disposition:s:2','0']
    return [
        '-map','0:v:0','-map','1:a:0',*subs,'-vf',vf,
        '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
        '-c:v','libx264','-threads:v','1','-crf','20' if web else '14',
        '-preset','slow' if web else 'fast','-g','48','-force_key_frames','0,4,6,8,12,15,17.5,20,23,28',
        '-c:a','aac','-b:a','288k','-ar','48000','-movflags','+faststart',
        '-metadata','title=两家店，零米？ / Two stops at zero metres  •  One Way Feast',
        '-metadata','comment=One Way Feast • © OpenStreetMap contributors • ODbL 1.0 • Illustrative models • Stop sample v1.9.0',
        str(path)]


def deliver(folder,song,output,web=None):
    frames = folder/'uhd'
    pictures = [frames/f'{i:04d}.png' for i in range(1,769)]
    for p in pictures:
        with Image.open(p) as im:
            assert im.mode=='RGB' and im.size==NATIVE and im.format=='PNG',p
    # Feed the RGB composite to both encoders, with one thread per output.
    # In particular, do not make the 1080p file from a lossy 4K encode.
    cmd = [
        'ffmpeg','-v','error','-nostdin','-y','-filter_threads','1','-threads','1',
        '-f','rawvideo','-video_size','3840x2160','-pixel_format','rgb24',
        '-framerate','24','-i','pipe:0','-i',str(song),
        '-i',str(ROOT/'docs/zero.vtt'),'-i',str(ROOT/'docs/zero.en.vtt'),'-i',str(ROOT/'docs/zero.th.vtt')]
    if web is not None and web.resolve()==output.resolve():
        raise ValueError('Choose different output paths')
    targets = [output] if web is None else [output,web]
    for target in targets:
        target.parent.mkdir(parents=True,exist_ok=True)
        cmd.extend(output_args(target.with_suffix('.part.mp4'), target == web))
    titles = playlist()
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        for i,p in enumerate(pictures,1):
            with Image.open(p) as frame:
                process.stdin.write(paint(frame,i,titles).tobytes())
            if i%24==0:
                print(f'{i}/768',flush=True)
        process.stdin.close()
        if process.wait():
            raise RuntimeError('Encoder failed')
    optional_captions(output.with_suffix('.part.mp4'))
    for target in targets:
        target.with_suffix('.part.mp4').replace(target)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--noto',type=Path,default=NOTO)
    ap.add_argument('--probe',type=int,metavar='WIDTH')
    ap.add_argument('--mix',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--web',type=Path,help='Also make a 1080p version from the same RGB frames')
    args=ap.parse_args()
    register(args.noto)
    if args.probe:
        probe(args.folder,args.probe)
    elif args.output and args.mix:
        deliver(args.folder,args.mix,args.output,args.web)
    else:
        ap.error('Choose --probe WIDTH or provide --mix and --output')
