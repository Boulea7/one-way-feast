"""Shared artwork for the titles, cartography, credits and cover. All design units are 4K pixels."""
from functools import lru_cache
import io
from pathlib import Path

import skia as sk
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

PROJECT = Path(__file__).resolve().parents[2]
W, H = 3840, 2160
GOLD, SUN, RED, PAPER = 0xffFFBF60, 0xffFFD793, 0xffFF765A, 0xffFFF8EC
SOFT, ICE, SKY, INK = 0xffCAD9E7, 0xff8CE3F3, 0xff71C6ED, 0xff030c18
SAMPLER = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kNone)


def clamp(k):
    return min(1., max(0., k))


def smooth(k):
    k = clamp(k)
    return k*k*(3.-2.*k)


def gate(t, start, end, rise=.36, fall=.23):
    return smooth((t-start)/rise)*smooth((end-t)/fall)


def ease(k):
    return 1-(1-clamp(k))**4


def blend(a, b, t):
    return a + (b-a) * t


def rgba(rgb, a):
    return (rgb & 0xffffff) | int(clamp(a)*255+.5) << 24


@lru_cache(None)
def face(name):
    if name in ("digits", "mono", "latin"):
        book = PROJECT / "web/node_modules"
        if name == "mono":
            path = book / "@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-400-normal.woff2"
        else:
            path = book / "@fontsource-variable/space-grotesk/files/space-grotesk-latin-wght-normal.woff2"
        f = TTFont(path)
        if name != "mono":
            f = instantiateVariableFont(f, {"wght": 610 if name == "digits" else 480})
        f.flavor = None
        stream = io.BytesIO()
        f.save(stream)
        return sk.Typeface.MakeFromData(sk.Data.MakeWithCopy(stream.getvalue()))
    family, weight = {
        "title": ("Songti SC", 900), "serif": ("Songti SC", 600),
        "cn": ("PingFang SC", 400), "medium": ("PingFang SC", 500), "bold": ("PingFang SC", 600),
        "display": ("Baskerville", 600)
    }[name]
    font = sk.FontMgr.RefDefault().matchFamilyStyle(family, sk.FontStyle(weight, 5, sk.FontStyle.kUpright_Slant))
    if not font:
        raise RuntimeError("Install the local screen typeface " + family)
    return font


@lru_cache(512)
def font(name, size):
    result = sk.Font(face(name), size)
    result.setSubpixel(True)
    result.setHinting(sk.FontHinting.kNone)
    result.setLinearMetrics(True)
    result.setEdging(sk.Font.Edging.kAntiAlias)
    return result


def width(s, size, name="cn", space=0):
    return font(name, size).measureText(s)+(len(s)-1)*space


def paint(color, a=1, stroke=0, glow=0):
    p = sk.Paint(AntiAlias=True, Color=rgba(color, a))
    if stroke:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
        p.setStrokeWidth(stroke)
    if glow:
        p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.BlurStyle.kNormal_BlurStyle, glow))
    return p


@lru_cache(12)
def read_image(path):
    return sk.Image.open(str(path))


class Frame:
    def __init__(self, art, width=W):
        self.art = art
        self.w, self.h = width, width*9//16
        self.s = width/W
        self.surface = sk.Surface(self.w, self.h)
        self.c = self.surface.getCanvas()
        self.c.clear(INK)
        self.c.scale(self.s, self.s)

    def image(self, path, x=0, y=0, w=W, h=H, a=1, cache=False):
        if a < .001:
            return
        if isinstance(path, sk.Image):
            img = path
        else:
            img = read_image(path) if cache else sk.Image.open(str(path))
        p = sk.Paint(AntiAlias=True)
        p.setAlphaf(clamp(a))
        self.c.drawImageRect(img, sk.Rect.MakeXYWH(x,y,w,h), SAMPLER, p)

    def text(self, s, x, y, size, name="cn", color=PAPER, a=1, align="l", space=0, shadow=0):
        if a < .001 or not s:
            return
        f = font(name,size)
        length = width(s,size,name,space)
        x -= {"l":0, "m":.5, "r":1}[align]*length
        def layer(p, dy=0):
            if space:
                at = x
                for ch in s:
                    self.c.drawString(ch,at,y+dy,f,p)
                    at += f.measureText(ch)+space
            else:
                self.c.drawString(s,x,y+dy,f,p)
        if shadow:
            layer(paint(0xff00060e,a*.92,glow=shadow), shadow/4)
        layer(paint(color,a))

    def rect(self,x,y,w,h,color,a=1,r=0,stroke=0):
        self.c.drawRoundRect(sk.Rect.MakeXYWH(x,y,w,h),r,r,paint(color,a,stroke))

    def line(self,x1,y1,x2,y2,color=GOLD,a=1,sw=4,glow=0):
        self.c.drawLine(x1,y1,x2,y2,paint(color,a,sw,glow))

    def dot(self,x,y,r,color=GOLD,a=1,stroke=0,glow=0):
        self.c.drawCircle(x,y,r,paint(color,a,stroke,glow))

    def fade(self, x1,y1,x2,y2, a1,a2, color=INK):
        if max(a1,a2)<.001:
            return
        p = sk.Paint()
        p.setShader(sk.GradientShader.MakeLinear([(x1,y1),(x2,y2)],
                     [rgba(color,a1),rgba(color,a2)]))
        self.c.drawRect(sk.Rect.MakeWH(W,H),p)

    def haze(self,x,y,r,color,a):
        p = sk.Paint()
        p.setShader(sk.GradientShader.MakeRadial((x,y),r,[rgba(color,a),rgba(color,0)]))
        self.c.drawCircle(x,y,r,p)

    def pin(self,x,y,a=1,color=SUN,pulse=0,size=1):
        if a<.001: return
        self.dot(x,y,48*size,color,.65*a,glow=36*size)
        self.dot(x,y,14*size,color,a)
        self.dot(x,y,8*size,PAPER,a)
        self.dot(x,y,(22+ease(pulse)*90)*size,color,a*(1-clamp(pulse))*.9,3*size)
        self.dot(x,y,24*size,color,.9*a,3.5*size)

    def header(self, s, x, y, a=1, color=GOLD):
        self.line(x,y-15,x+110*a,y-15,color,a,5)
        self.text(s,x+145,y,45,"mono",color,a,space=6,shadow=8)

    def save(self,path,quality=95):
        path.parent.mkdir(parents=True,exist_ok=True)
        typ = sk.kJPEG if path.suffix==".jpg" else sk.kPNG
        self.surface.makeImageSnapshot().save(str(path),typ,quality)

    def pixels(self):
        return self.surface.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)


def emblem(f, x, y, scale, a):
    """The same fork, plate and orbit used in the interactive atlas."""
    f.c.save()
    f.c.translate(x,y)
    f.c.scale(scale,scale)
    pen=paint(GOLD,a,3.1)
    f.dot(31,31,23,GOLD,a,3.1)
    path=sk.Path()
    path.moveTo(23,16).lineTo(23,25).quadTo(23,30,29,30).quadTo(35,30,35,25).lineTo(35,16)
    path.moveTo(29,16).lineTo(29,43)
    path.moveTo(21,42).cubicTo(26,47,38,44,43,37)
    path.moveTo(8,39).cubicTo(0,41,2,51,19,48).cubicTo(35,46,64,28,58,20).lineTo(53,19)
    f.c.drawPath(path,pen)
    f.c.restore()
