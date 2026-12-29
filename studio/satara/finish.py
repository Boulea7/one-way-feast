"""Typeset and encode the 20-second Satara short from the rendered frames and stereo mix."""
import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
from math import cos, pi

from measure import plan, stop_numbers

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


def opening():
    t = Mark(810,316)
    # Stamped road shield and location. Leave the moving truck unobscured.
    t.rect(22,26,552,80,INK,13)
    t.rect(29,33,112,66,GOLD,7)
    t.type('NH 48',85,65,41,INK,'cond',anchor='mm')
    t.type('印度 · 萨塔拉',261,64,33,WHITE,anchor='mm')
    t.rect(378,46,2,40,'#676764')
    t.type('SATARA',475,66,32,PAPER,'mono',anchor='mm')
    t.type('下一站有多远',19,171,97,WHITE,weight=925)
    t.type('?',619,176,122,GOLD,'en',940)
    return t.shadow()


def visit(i, number):
    t = Mark(496,311)
    accent,fg = (GOLD,INK) if i else (RED,WHITE)
    place = 'Khed' if i else 'Wade'
    # A through ticket. Keep the same registration for both match cuts.
    t.rect(30,30,430,242,PAPER,16)
    t.rect(30,30,430,96,accent,16)
    t.rect(30,85,430,41,accent)
    if i:
        t.disc(76,76,18,INK)
    else:
        t.rect(59,59,34,34,WHITE,4)
    t.type('第',125,76,33,fg)
    t.type(f'{number:,}',277,74,56,fg,'en',850,'mm')
    t.type('站',395,76,33,fg)
    t.type('麦当劳' if i else '肯德基',58,163,49,INK)
    t.type(place,426,167,39,INK,'en',710,'rm')
    for x in range(58,427,17):
        t.rect(x,204,8,1.5,'#baa98f')
    t.type('地号',59,236,29,SECONDARY,weight=600)
    t.type('313/4',146,236,33,INK,'mono')
    if not i:
        t.type('02 号铺',425,236,29,SECONDARY,weight=650,anchor='rm')
    return t.shadow()


def title():
    t = Mark(616,150)
    t.rect(29,25,558,90,INK,45)
    t.rect(52,56,26,26,RED,4)
    t.type('同一个地号，两家店',308,69,44,WHITE,anchor='mm')
    t.disc(540,69,14,GOLD)
    return t.shadow()


def counter_shell():
    t = Mark(522,248)
    t.rect(30,23,462,201,INK,19)
    t.rect(36,81,450,91,PAPER)
    t.type('参考点间球面距离',261,51,33,WHITE,weight=680,anchor='mm')
    t.type('入口和步行距离待核',261,196,31,WHITE,weight=610,anchor='mm')
    t.rect(61,113,27,27,RED,5)
    t.disc(444,126,14,GOLD)
    t.type('米',374,132,41,INK,weight=820,anchor='mm')
    return t.shadow()


@lru_cache(maxsize=20)
def reading(value):
    t = Mark(250,104)
    # Anchor the decimal point to prevent lateral jitter with proportional digits.
    for x, digit in zip((32,81,118,157,205),value):
        t.type(digit,x,49,78,INK,'en',850,'mm')
    return t.im


def credit():
    t = Mark(976,116)
    t.rect(28,25,920,62,(18,20,20,221),10)
    t.type('建筑为示意',57,56,31,PAPER,weight=600)
    t.rect(248,41,2,30,'#a7a49b')
    t.type('© OpenStreetMap contributors  /  ODbL',918,57,31,WHITE,'en',600,'rm')
    return t.shadow()


def ease(v):
    v = max(0.,min(1.,v))
    return .5-.5*cos(pi*v)


def playlist():
    numbers = stop_numbers()
    return {
        'distance':plan()['length'],
        'open':opening(), 'stops':[visit(i, n) for i, n in enumerate(numbers)],
        'title':title(),'read':counter_shell(),'credit':credit()
    }


@lru_cache(maxsize=3)
def shade(w,h):
    row = Image.new('L',(1,h))
    row.putdata([round(199*ease(1.15-y/h*2.52)) for y in range(h)])
    return row.resize((w,h))


def paint(frame,i,titles):
    """Frame numbers and tape endpoints follow the evaluated Blender action."""
    r = frame.width/NATIVE[0]
    def put(layer,left,top,alpha=1):
        if r!=1:
            layer = layer.resize((round(layer.width*r),round(layer.height*r)),Image.Resampling.LANCZOS)
        mask = layer.getchannel('A')
        if alpha<1:
            mask = mask.point(lambda v:v*alpha)
        x,y=round(left*2*r),round(top*2*r)
        assert min(x,y)>=0 and x+layer.width<=frame.width and y+layer.height<=frame.height
        frame.paste(layer,(x,y),mask)

    if i<=96:
        opacity=ease((i-3)/11)*ease((96-i)/8)
        if opacity>0:
            veil=shade(frame.width,frame.height)
            if opacity<1:
                veil=veil.point(lambda v:v*opacity)
            frame.paste((7,14,17),(0,0,*frame.size),veil)
            put(titles['open'],71-20*(1-opacity),31,opacity)
    elif i<=240:
        mcd=i>168
        f=i-(168 if mcd else 96)
        a,b=ease(f/7),ease((73-f)/7)
        x=1368 if mcd else 51
        dx=(1-a)*45+(1-b)*15
        put(titles['stops'][int(mcd)],x+(dx if mcd else -dx),47,a*b)
    else:
        if i<289:
            a,b=ease((i-241)/8),ease((289-i)/7)
            put(titles['title'],652,30+(1-a)*25,a*b)
        if i>=277:
            fraction=max(0.,min(1.,(i-277)/104))
            a=ease((i-277)/9)
            # Match the actual moving endpoint to the display. In the final few
            # frames let the readout land with a tiny overshoot and hold still.
            bounce=9*ease((i-378)/4)*ease((391-i)/9)
            x,y=699,796+(1-a)*34-bounce
            put(titles['read'],x,y,a)
            put(reading(f"{titles['distance']*fraction:05.2f}"),x+107,y+77,a)
        if i>=371:
            put(titles['credit'],472,19,ease((i-371)/10))
    return frame


def probe(folder,width):
    out = folder/'titles'
    out.mkdir(exist_ok=True)
    titles = playlist()
    frames = {}
    for path in ('look','uhd'):
        for p in sorted((folder/path).glob('????.png')):
            i=int(p.stem)
            if path=='look' or i in (1,19,73,89,96,97,108,140,145,163,175,210,218,240,267,277,284,314,340,381,401,445,478):
                frames[i]=p
    for i,name in sorted(frames.items()):
        with Image.open(name) as pic:
            proof = pic.convert('RGB')
        if proof.width>width:
            proof = proof.resize((width,width*9//16),Image.Resampling.LANCZOS)
        paint(proof,i,titles).save(out/name.name)


def output_args(path, web=False):
    size = '1920:1080' if web else '3840:2160'
    vf = (f'scale={size}:in_range=full:out_range=tv:out_color_matrix=bt709:'
          'flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,'
          'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    subs = [] if web else [
        '-map','2:s:0','-map','3:s:0','-c:s','mov_text',
        '-metadata:s:s:0','language=zho','-metadata:s:s:1','language=eng',
        '-metadata:s:s:0','handler_name=简体中文','-metadata:s:s:1','handler_name=English',
        '-disposition:s:0','0','-disposition:s:1','0']
    return [
        '-map','0:v:0','-map','1:a:0',*subs,'-vf',vf,
        '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
        '-c:v','libx264','-threads:v','1','-crf','20' if web else '14',
        '-preset','slow' if web else 'fast','-g','48','-force_key_frames','0,4,7,10,16',
        '-c:a','aac','-b:a','288k','-ar','48000','-movflags','+faststart',
        '-metadata','title=45 米外的下一站 / Satara  •  One Way Feast',
        '-metadata','comment=One Way Feast • © OpenStreetMap contributors • ODbL 1.0',
        str(path)]


def optional_captions(path):
    """Keep captions selectable. FFmpeg enables the first subtitle even with both defaults cleared."""
    # The master already has Chinese art on screen. Clear just track_enabled
    # on the two text tracks in our faststart file, keeping in_movie set.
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
        assert types[:2] == [b'vide', b'soun'] and len(types) == 4 and len(flags) == 2
        for pos in flags:
            stream.seek(pos)
            assert stream.read(1) in (bytes([2]), bytes([3]))
            stream.seek(pos)
            stream.write(bytes([2]))


def deliver(folder,song,output,web=None):
    frames = folder/'uhd'
    pictures = [frames/f'{i:04d}.png' for i in range(1,481)]
    for p in pictures:
        with Image.open(p) as im:
            assert im.mode=='RGB' and im.size==NATIVE and im.format=='PNG',p
    # Feed the RGB composite to both encoders, with one thread per output.
    # In particular, do not make the 1080p file from a lossy 4K encode.
    cmd = [
        'ffmpeg','-v','error','-nostdin','-y','-filter_threads','1','-threads','1',
        '-f','rawvideo','-video_size','3840x2160','-pixel_format','rgb24',
        '-framerate','24','-i','pipe:0','-i',str(song),
        '-i',str(ROOT/'docs/satara.vtt'),'-i',str(ROOT/'docs/satara.en.vtt')]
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
                print(f'{i}/480',flush=True)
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
