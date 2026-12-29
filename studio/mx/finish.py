"""Typeset and encode the 24-second Mexico short from the rendered frames and stereo mix."""
import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
from math import cos, pi

import json

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
NPM = ROOT/'web/node_modules'
SANS = NPM/'@fontsource-variable/dm-sans/files/dm-sans-latin-wght-normal.woff2'
TALL = NPM/'@fontsource/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2'
MONO = NPM/'@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-600-normal.woff2'
NATIVE = (3840,2160)
INK, PAPER = '#141616', '#fffaf1'
GOLD, RED = '#ffbc0d', '#e4002b'
WHITE, SECONDARY = '#ffffff', '#534b40'
FONTS = {}
# The downloadable project carries the actual fonts and their OFL notices.
KIT = ROOT / 'fonts'
if (KIT / SANS.name).is_file():
    SANS, TALL, MONO = (KIT / font.name for font in (SANS, TALL, MONO))
NOTO = KIT / 'NotoSansSC.ttf'
if not NOTO.is_file():
    NOTO = Path.home() / '.cache/one-way-feast/book/NotoSansSC.ttf'


def register(noto):
    if sha256(noto.read_bytes()).hexdigest() != 'a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da':
        raise ValueError('Use the same Noto Sans SC as the route tickets')
    FONTS['zh'] = str(noto)
    for code, path in (('en',SANS),('cond',TALL),('mono',MONO)):
        font = TTFont(path)
        font.flavor = None
        buf = BytesIO()
        font.save(buf)
        FONTS[code] = buf.getvalue()


@lru_cache(maxsize=44)
def face(family, size, weight):
    source = FONTS[family]
    font = ImageFont.truetype(source if family=='zh' else BytesIO(source),round(size*2))
    if family in ('zh','en'):
        axes = font.get_variation_axes()
        font.set_variation_by_axes([weight if a['name']==b'Weight' else a['default'] for a in axes])
    return font


def dim(*p):
    return tuple(round(n*2) for n in p)


class Mark:
    """Author at 1920×1080, rasterise glyphs directly at delivery resolution."""
    def __init__(self,w,h):
        self.im = Image.new('RGBA',dim(w,h))
        self.pen = ImageDraw.Draw(self.im)

    def rect(self,x,y,w,h,fill,r=0):
        self.pen.rounded_rectangle(dim(x,y,x+w,y+h),round(2*r),fill)

    def disc(self,x,y,r,fill):
        self.pen.ellipse(dim(x-r,y-r,x+r,y+r),fill)

    def type(self, text, x, y, size, fill=INK, font='zh', weight=800, anchor='lm'):
        f = face(font,size,weight)
        pos = dim(x,y)
        self.pen.text(pos,text,fill,font=f,anchor=anchor)
        b = self.pen.textbbox(pos,text,font=f,anchor=anchor)
        assert min(b[:2])>=0 and b[2]<=self.im.width and b[3]<=self.im.height, (text,b,self.im.size)

    def shadow(self):
        b = Image.new('RGBA',self.im.size,(35,18,3,0))
        b.putalpha(self.im.getchannel('A').filter(ImageFilter.GaussianBlur(16)).point(lambda a:a*.24))
        self.im = Image.alpha_composite(b,self.im)
        return self.im


def ease(v):
    v = max(0.,min(1.,v))
    return .5-.5*cos(pi*v)


def stripes(t,x,y,size,colour):
    for j in range(3):
        t.rect(x+j*.69*size,y,.32*size,size,colour)


def masthead():
    t=Mark(770,130)
    stripes(t,31,41,42,RED)
    t.type('单程食旅',130,61,38,PAPER,weight=750)
    t.rect(317,42,2,40,'#fff5da')
    t.type('MÉXICO',347,60,48,GOLD,'cond')
    t.type('墨西哥',508,61,38,PAPER,weight=750)
    return t.shadow()


def headline(text,ink):
    t=Mark(712,182)
    t.type(text,22,81,123,ink,weight=970)
    return t.shadow()


def visit(first):
    # Transparent notches register both sides of the miniature till slip.
    t=Mark(567,242)
    fg=RED if first else INK
    t.rect(20,19,527,196,PAPER,17)
    t.rect(20,19,132,196,fg,17)
    t.rect(126,19,26,196,fg)
    for y in (19,215):
        t.disc(152,y,11,(0,0,0,0))
    t.type('65' if first else '67',86,92,83,WHITE,'cond',anchor='mm')
    t.type('CALLE',86,159,34,WHITE,'cond',anchor='mm')
    for y in range(42,191,16):
        t.rect(162,y,2,7,'#b5a995')
    t.type('梅里达',187,64,35)
    t.type('MÉRIDA',517,64,36,SECONDARY,'cond',anchor='rm')
    t.rect(185,96,331,2,'#dbcebb')
    t.type('店号',186,153,41,INK,weight=760)
    t.type('1397' if first else '1129',518,151,74,fg,'en',880,'rm')
    return t.shadow()


def measure(first,visits):
    t=Mark(630,302)
    accent=RED if first else INK
    t.rect(28,24,574,248,PAPER,17)
    t.rect(28,24,574,76,accent,17)
    t.rect(28,71,574,29,accent)
    t.type('梅里达' if first else '韦拉克鲁斯',53,61,39,WHITE)
    t.type('MÉRIDA' if first else 'VERACRUZ',576,60,42,WHITE,'cond',anchor='rm')
    if first:
        t.type('球面测距',57,157,43,INK)
        t.type(f'联合路线   {visits[0]:,}  →  {visits[1]:,}',315,234,36,SECONDARY,weight=700,anchor='mm')
    else:
        t.type('两点相距',57,157,43,INK)
        t.type('同一商场，两条名录记录',315,234,36,SECONDARY,weight=700,anchor='mm')
    t.type('米',573,160,44,INK,anchor='rm')
    for x in range(56,570,17):
        t.rect(x,204,9,2,'#baa98f')
    return t.shadow()


@lru_cache(maxsize=6)
def dial(value):
    t=Mark(284,106)
    for x,char in zip((34,82,130,164,197,245),f'{value:6.2f}'):
        if char!=' ':
            t.type(char,x,49,78,INK,'en',850,'mm')
    return t.im


def line(text,size=42,ink=PAPER,bg=INK,weight=780,pad=32,family='zh'):
    w=round(face(family,size,weight).getlength(text)/2)
    h=round(size*1.95)
    t=Mark(52+2*pad+w,48+h)
    t.rect(26,21,w+2*pad,h,bg,12)
    t.type(text,26+pad,21+h/2-1,size,ink,family,weight)
    return t.shadow()


def playlist():
    s=json.loads(Path(__file__).with_name('survey.json').read_text())
    a,b=s['merida'],s['veracruz']
    visits=[p['visit'] for p in a['points']]
    assert visits[1]==visits[0]+1
    return {
        'header':masthead(),'title1':headline('两家，',PAPER),'title2':headline('还是一家？',GOLD),
        'plates':[visit(first) for first in (True,False)],
        'gauges':[measure(first,visits) for first in (True,False)],
        'metres':[a['metres'],b['metres']],
        'os':line('© OpenStreetMap contributors  /  ODbL',26,WHITE,(14,17,18,213),570,18,'en'),
        'denue':line('Fuente: INEGI · DENUE · mayo de 2026',26,WHITE,(14,17,18,213),570,18,'en'),
        'mock':line('街景为示意',30,WHITE,(14,17,18,201),600,20),
        'number':line('两个铺位，只查到一个店号',48,INK,GOLD),
        'results':[line('梅里达 · 两家',47,WHITE,INK),line('韦拉克鲁斯 · 暂计一家',47,INK,GOLD)]
    }


@lru_cache(maxsize=2)
def shade(w,h):
    row=Image.new('L',(w,1))
    row.putdata([round(194*ease(1.33-x/w*2.45)) for x in range(w)])
    return row.resize((w,h))


def thread(i):
    """Two auto-clamped Blender Bézier keys. Same scale as the measuring thread."""
    q=min(1., max(0.,(i-217)/33))
    return .00001+.99999*q*q*(3.-2.*q)


def paint(frame,i,titles):
    r = frame.width/NATIVE[0]
    def put(layer,left,top,alpha=1):
        if alpha<.001:return
        if r!=1:
            layer = layer.resize((round(layer.width*r),round(layer.height*r)),Image.Resampling.LANCZOS)
        mask = layer.getchannel('A')
        if alpha<1:
            mask = mask.point(lambda v:v*alpha)
        x,y=round(left*2*r),round(top*2*r)
        assert min(x,y)>=0 and x+layer.width<=frame.width and y+layer.height<=frame.height
        frame.paste(layer,(x,y),mask)

    def at(layer,x,y,a):
        put(layer,x-layer.width/4,y,a)

    if i<=72:
        gate=ease((56-i)/10)
        if gate<=0:return frame
        alpha=ease((i-1)/8)*gate
        if alpha>0:
            mask=shade(*frame.size)
            frame.paste((14,8,6),(0,0,*frame.size),mask if alpha==1 else mask.point(lambda v:v*alpha))
        put(titles['header'],80,269-21*(1-alpha),alpha)
        for k,name in enumerate(('title1','title2')):
            on=ease((i-2-k*8)/9)
            put(titles[name],77,407+k*145+24*(1-on)-21*(1-gate),on*gate)
    elif i<=204:
        which=int(i>144)
        a=ease((i-(144 if which else 72))/8)*ease(((205 if which else 145)-i)/6)
        put(titles['plates'][which],59-30*(1-a),47,a)
        if i<=144:
            put(titles['mock'],1573,918,a)
    elif i<=384:
        which=int(i>288)
        a=ease((i-(288 if which else 204))/8)*ease(((385 if which else 289)-i)/6)
        x,y=(1238 if which else 49),29-13*(1-a)
        put(titles['gauges'][which],x,y,a)
        fraction=1. if which else thread(i)
        metres=titles['metres'][which]
        put(dial(round(fraction*metres,2)),x+239,y+107,a)
        right=titles['os']
        put(right,1878-right.width/2,946,ease((i-204)/5)*ease((385-i)/6))
        if which:
            put(titles['denue'],42,946,a)
    elif i<=480:
        a=ease((i-412)/12)*ease((481-i)/7)
        at(titles['number'],960,887+29*(1-a),a)
    else:
        for k,x in enumerate((642,1277)):
            a=ease((i-505-k*24)/8)
            at(titles['results'][k],x,902+25*(1-a),a)
    return frame


def probe(folder,width):
    out=folder/'titles'
    out.mkdir(exist_ok=True)
    titles=playlist()
    for file in sorted((folder/'look').glob('????.png')):
        with Image.open(file) as pic:
            proof=pic.convert('RGB')
        if proof.width>width:
            proof=proof.resize((width,width*9//16),Image.Resampling.LANCZOS)
        paint(proof,int(file.stem),titles).save(out/file.name)


def output_args(path, web=False):
    size = '1920:1080' if web else '3840:2160'
    vf = (f'scale={size}:in_range=full:out_range=tv:out_color_matrix=bt709:'
          'flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,'
          'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    subs = [] if web else [
        '-map','2:s:0','-map','3:s:0','-map','4:s:0','-c:s','mov_text',
        '-metadata:s:s:0','language=zho','-metadata:s:s:1','language=eng',
        '-metadata:s:s:0','handler_name=简体中文','-metadata:s:s:1','handler_name=English',
        '-metadata:s:s:2','language=spa','-metadata:s:s:2','handler_name=Español',
        '-disposition:s:0','0','-disposition:s:1','0','-disposition:s:2','0']
    return [
        '-map','0:v:0','-map','1:a:0',*subs,'-vf',vf,
        '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
        '-c:v','libx264','-threads:v','1','-crf','20' if web else '14',
        '-preset','slow' if web else 'fast','-g','48','-force_key_frames','0,3,6,8.5,12,16,20,21,22',
        '-c:a','aac','-b:a','288k','-ar','48000','-movflags','+faststart',
        '-metadata','title=两家，还是一家？ / México · ¿Una o dos?  •  One Way Feast',
        '-metadata','comment=One Way Feast • © OpenStreetMap contributors • ODbL 1.0 • Fuente: INEGI. DENUE, mayo de 2026.',
        str(path)]


def optional_captions(path):
    """Keep captions selectable. FFmpeg enables the first subtitle even with all defaults cleared."""
    # The master already has Chinese art on screen. Clear just track_enabled
    # on the three text tracks in our faststart file, keeping in_movie set.
    with path.open('r+b') as stream:
        def boxes(lo, hi, name):
            while lo < hi:
                stream.seek(lo)
                size = int.from_bytes(stream.read(4), 'big')
                kind = stream.read(4)
                assert 8 <= size <= hi-lo, 'Expected an ordinary MP4 box'
                if kind == name:
                    yield lo+8, lo+size
                lo += size

        moov, = boxes(0, path.stat().st_size, b'moov')
        types, flags = [], []
        for track in boxes(*moov, b'trak'):
            media, = boxes(*track, b'mdia')
            handler, = boxes(*media, b'hdlr')
            stream.seek(handler[0]+8)
            types.append(stream.read(4))
            if types[-1] in (b'sbtl', b'subt'):
                header, = boxes(*track, b'tkhd')
                flags.append(header[0]+3)
        assert types[:2] == [b'vide', b'soun'] and len(types) == 5 and len(flags) == 3
        for pos in flags:
            stream.seek(pos)
            assert stream.read(1) in (bytes([2]), bytes([3]))
            stream.seek(pos)
            stream.write(bytes([2]))


def deliver(folder,song,output,web=None):
    frames = folder/'uhd'
    pictures = [frames/f'{i:04d}.png' for i in range(1,577)]
    for p in pictures:
        with Image.open(p) as im:
            assert im.mode=='RGB' and im.size==NATIVE and im.format=='PNG',p
    # Feed the RGB composite to both encoders, with one thread per output.
    # In particular, do not make the 1080p file from a lossy 4K encode.
    cmd = [
        'ffmpeg','-v','error','-nostdin','-y','-filter_threads','1','-threads','1',
        '-f','rawvideo','-video_size','3840x2160','-pixel_format','rgb24',
        '-framerate','24','-i','pipe:0','-i',str(song),
        '-i',str(ROOT/'docs/mx.vtt'),'-i',str(ROOT/'docs/mx.en.vtt'),'-i',str(ROOT/'docs/mx.es.vtt')]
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
                print(f'{i}/576',flush=True)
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
