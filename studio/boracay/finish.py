"""Typeset and encode the island short from the rendered frames and stereo mix."""
import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess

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
    t = Mark(679,388)
    t.rect(32,60,570,263,PAPER,15)
    t.rect(69,32,347,66,INK,8)
    t.type('BORACAY  /  PH',242,64,33,PAPER,'mono',anchor='mm')
    for i,c in enumerate((GOLD,GOLD,RED)):
        x = 457+46*i
        t.rect(x,60,27,46,c)
    t.type('长滩岛',64,161,103,weight=900)
    t.type('漏掉的三家店',70,257,45,weight=650)
    # A three-stop route key follows the same circle and square code as the atlas.
    t.rect(435,196,111,9,INK)
    for i,c in enumerate([GOLD,GOLD,RED]):
        x = 435+i*55
        if i<2:
            t.disc(x,201,20,INK)
            t.disc(x,201,15,c)
        else:
            t.rect(x-19,182,38,38,INK,7)
            t.rect(x-14,187,28,28,c,4)
    return t.shadow()


def visit(i):
    # Top line is the brand. Bottom line is the individual branch.
    en = ['MAIN ROAD', 'STATION 2', 'PENINSULA'][i]
    name = ['主路店','海滨店','半岛酒店'][i]
    mcd = i<2
    t = Mark(553,228)
    t.rect(31,31,491,166,PAPER,16)
    if mcd:
        t.disc(115,114,56,GOLD)
    else:
        t.rect(59,58,112,112,RED,15)
    t.type(f'{i+1}',115,111,84,INK if mcd else WHITE,'cond',800,'mm')
    t.type('麦当劳' if mcd else '肯德基',196,77,32,SECONDARY,weight=650)
    t.type(en,495,80,26,SECONDARY,'mono',anchor='rm')
    t.type(name,193,135,62,weight=900)
    return t.shadow()


def leg(i):
    t = Mark(342,158)
    c = GOLD if not i else RED
    t.rect(26,28,290,102,INK,13)
    t.rect(44,48,13,62,c,6)
    t.type('347' if not i else '100',78,75,70,PAPER,'en',880)
    t.type('米',252,76,43,WHITE,weight=700,anchor='mm')
    return t.shadow()


def receipt():
    t = Mark(816,293)
    t.rect(27,28,762,235,PAPER,14)
    t.rect(383,60,3,171,'#dbd4c8',1)
    t.type('447',58,122,120,INK,'en',930)
    t.type('米',324,139,50,weight=850,anchor='mm')
    t.type('两段球面距离',68,200,39,SECONDARY,weight=660)
    t.type('347 m',527,95,37,INK,'en',800,'mm')
    t.type('100 m',672,95,37,INK,'en',800,'mm')
    t.rect(452,168,291,7,INK,3)
    for i,x in enumerate([451,599,741]):
        if i<2:
            t.disc(x,171,30,GOLD)
        else:
            t.rect(x-30,141,60,60,RED,9)
        t.type(str(i+1),x,169,42,INK if i<2 else WHITE,'en',860,'mm')
    return t.shadow()


def credit():
    t = Mark(424,75)
    t.rect(3,7,418,59,(8,23,32,180),11)
    t.type('© OpenStreetMap contributors',211,35,26,WHITE,'en',630,'mm')
    return t.im


def ease(v):
    v = max(0.,min(1.,v))
    return v*v*(3.-2.*v)


def playlist():
    return [(opening(),4,69,72,542),
            (visit(0),88,137,1292,111),
            (leg(0),127,179,1496,814),
            (visit(1),184,225,1292,76),
            (leg(1),211,284,1496,815),
            (visit(2),232,286,83,30),
            (receipt(),299,410,65,694),
            (credit(),302,410,1395,918)]


def paint(frame,i,titles):
    r = frame.width/NATIVE[0]
    for layer,start,end,left,top in titles:
        if i<start or i>=end:
            continue
        a,b = ease((i-start)/8),ease((end-i)/7)
        height = top+22*(1-a)-10*(1-b)
        x,y = round(left*2*r),round(height*2*r)
        if r!=1:
            layer = layer.resize((round(layer.width*r),round(layer.height*r)),Image.Resampling.LANCZOS)
        mask = layer.getchannel('A')
        if a*b<1:
            mask = mask.point(lambda v:v*a*b)
        frame.paste(layer,(x,y),mask)
    return frame


def probe(folder,width):
    out = folder/'titles'
    out.mkdir(exist_ok=True)
    titles = playlist()
    frames = sorted((folder/'look').glob('????.png'))
    frames += sorted(p for p in (folder/'uhd').glob('????.png') if int(p.stem) in (1,34,113,155,199,260,336,384))
    for name in frames:
        i = int(name.stem)
        with Image.open(name) as pic:
            proof = pic.convert('RGB')
        if proof.width>width:
            proof = proof.resize((width,width*9//16),Image.Resampling.LANCZOS)
        paint(proof,24 if i==1 else i,titles).save(out/name.name)


def output_args(path, web=False):
    size = '1920:1080' if web else '3840:2160'
    vf = (f'scale={size}:in_range=full:out_range=tv:out_color_matrix=bt709:'
          'flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,'
          'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    return [
        '-map','0:v:0','-map','1:a:0','-vf',vf,
        '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
        '-c:v','libx264','-threads:v','1','-crf','19' if web else '14',
        '-preset','slow' if web else 'fast','-g','48','-force_key_frames','0,3.25,8,12',
        '-c:a','aac','-b:a','288k','-ar','48000','-movflags','+faststart',
        '-metadata','title=长滩岛 · 447 米 / White Beach',
        '-metadata','comment=One Way Feast • © OpenStreetMap contributors • ODbL 1.0',
        str(path)]


def deliver(folder,song,output,web=None):
    frames = folder/'uhd'
    pictures = [frames/f'{i:04d}.png' for i in range(1,385)]
    for p in pictures:
        with Image.open(p) as im:
            assert im.mode=='RGB' and im.size==NATIVE and im.format=='PNG',p
    # Feed the RGB composite to both encoders, with one thread per output.
    # In particular, do not make the 1080p file from a lossy 4K encode.
    cmd = [
        'ffmpeg','-v','error','-nostdin','-y','-filter_threads','1','-threads','1',
        '-f','rawvideo','-video_size','3840x2160','-pixel_format','rgb24',
        '-framerate','24','-i','pipe:0','-i',str(song)]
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
                print(f'{i}/384',flush=True)
        process.stdin.close()
        if process.wait():
            raise RuntimeError('Encoder failed')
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
