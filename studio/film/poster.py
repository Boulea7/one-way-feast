"""4K key art from the combined route render and the two food miniatures.

Run after rendering the 288-frame atlas shot. The artwork uses the same
camera and physical Earth as the film. Only the rim light and stars are
decorative. The path is part of the rendered globe.
"""
import argparse
import json
from pathlib import Path
import random

from graphics import (
    Frame, GOLD, ICE, INK, PAPER, PROJECT, SKY, SOFT, SUN, W, H, emblem, sk,
)


def spot(f, x, y, w, h, color, alpha):
    f.c.save()
    f.c.translate(x, y)
    f.c.scale(w, h)
    f.haze(0, 0, 1, color, alpha)
    f.c.restore()


def sky(f):
    plate = f.art / "orbit" / "frames" / "atlas_0138.png"
    image = sk.Image.open(str(plate))
    if (image.width(), image.height()) != (W, H):
        raise ValueError("Render the globe at 3840 × 2160 before making the cover.")

    # Frame 138 projects a globe of radius 989 centred on (2595, 1098).
    # Preserve the Atlantic crossings just above the meal, clear of the bucket.
    x, y, r = 2800, 888, 835
    k = r / 989
    left = x - 2595*k
    f.image(image, left, y - 1098*k, W*k, H*k)
    f.fade(left + 28, 0, x - 1.16*r, 0, 1, 0)
    f.fade(0, 0, 0, 72, .20, 0)
    f.fade(0, 1960, 0, 990, 1, 0)
    f.haze(x + 565, y - 500, 1400, 0xff56cdfe, .09)

    rng = random.Random(27)
    for _ in range(600):
        sx, sy = rng.uniform(0, W), rng.uniform(0, H)
        if (150 < sx < 1815 and 188 < sy < 1850) or (sx-x)**2 + (sy-y)**2 < (r+15)**2:
            continue
        t = rng.random()
        color = SUN if rng.random() < .3 else ICE
        f.dot(sx, sy, .6 + t**7*3, color, .17 + .46*t)
        if t > .91:
            f.dot(sx, sy, 6, color, .53, glow=7)

    # Reflected highlights and a soft penumbra at the edge of the horizon.
    spot(f, 2533, 1947, 1560, 584, 0xffed7d34, .28)
    spot(f, 2733, 1927, 1730, 287, 0xffecad67, .46)
    spot(f, 3243, 1807, 1220, 402, SKY, .29)
    spot(f, 2830, 1160, 1350, 800, SKY, .13)
    sx, sy = x - r*.813, y - r*.555
    spot(f, sx, sy, 445, 6, 0xffffb75e, .57)
    spot(f, sx, sy, 171, 68, 0xfffb9345, .34)
    f.haze(sx, sy, 50, 0xffffeeb0, .91)
    f.dot(sx, sy, 8.5, PAPER)
    f.dot(sx, sy, 14, PAPER, .89, glow=9)


def food(f, name, x, floor, size, reflected=False):
    burger = name == "burger"
    path = PROJECT / "studio" / "food" / (name + ".png")
    # Contact point measured on the original transparent 1800 × 1800 PNGs.
    left = size * (-.5 if burger else -.522)
    top = size * (-.902 if burger else -.908)
    c = f.c
    c.save()
    c.translate(x, floor)
    if reflected:
        c.scale(1, -.52)
        blur = sk.Paint()
        blur.setImageFilter(sk.ImageFilters.Blur(12, 25))
        blur.setAlphaf(.43)
        c.saveLayer(None, blur)
    else:
        shadow = size * (.57 if burger else .475)
        spot(f, 0, 0, shadow * 2, 220, 0xff000009, .55)
        spot(f, 0, -12, shadow, 100, 0xff000000, .99)
        spot(f, 0, -44, shadow * .73, 101, 0xff000000, 1)
        c.saveLayer(None, None)
    f.image(path, left, top, size, size)

    def tint(start, end, color1, color2):
        paint = sk.Paint()
        paint.setShader(sk.GradientShader.MakeLinear([start, end], [color1, color2]))
        paint.setBlendMode(sk.BlendMode.kSrcATop)
        c.drawPaint(paint)

    if not reflected:
        tint((0, 0), (size*.035, -size*.14), 0x69000009, 0x0003081b)
        tint((size*(.33 if burger else -.26), -size*.79), (0, -size*.27), 0x14ffffd9, 0x00ffd391)
    c.restore()
    c.restore()


def lettering(f):
    count = json.loads((PROJECT / "data" / "summary.json").read_text())["routes"]["both"]["stops"]
    x = 187
    emblem(f, x-4, 196, 2.6, 1)
    f.text("单程食旅", x+192, 286, 77, "bold", PAPER, space=12)
    f.text("ONE WAY FEAST", x+194, 344, 34, "mono", GOLD, space=6)
    f.text("吃遍全球，", x-7, 924, 316, "title", PAPER, space=6, shadow=24)
    f.text("要走多远？", x-7, 1305, 316, "title", SUN, space=6, shadow=24)
    f.line(x+15, 1486, x+1280, 1486, GOLD, .56, 3)
    for t in (x+24, x+604, x+1280):
        f.dot(t, 1486, 15, INK)
        f.dot(t, 1486, 15, SUN, .8, 3)
        f.dot(t, 1486, 7, SUN)
        f.dot(t, 1486, 12, SUN, .78, glow=19)
    f.text("麦当劳  ×  肯德基", x+14, 1667, 103, "medium", PAPER, space=6)
    f.text(f"{count:,} 站    ·    三条环球路线", x+15, 1800, 73, "cn", SOFT, space=2)
    f.text("© OpenStreetMap contributors · ODbL 1.0", x+15, 2064, 41, "cn", SOFT, .9)


def compose(art):
    f = Frame(art)
    sky(f)
    bucket = ("bucket", 3030, 1836, 1186)
    burger = ("burger", 2320, 1965, 1270)
    food(f, *bucket, reflected=True)
    food(f, *burger, reflected=True)
    f.fade(0, 2159, 0, 1810, .96, 0)
    food(f, *bucket)
    spot(f, 3248, 935, 410, 184, ICE, .115)
    spot(f, 2600, 1380, 610, 500, 0xff100e21, .68)
    spot(f, 2492, 981, 380, 332, 0xffffb060, .34)
    spot(f, 2727, 1750, 554, 502, 0xff0b0a22, .36)
    food(f, *burger)
    spot(f, 2503, 995, 277, 112, 0xffffeca6, .30)
    lettering(f)
    return f


def cover(art, dest):
    small = Frame(art, 1920)
    small.image(compose(art).surface.makeImageSnapshot())
    small.save(dest, 94)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--art", type=Path, required=True, help="Directory containing orbit/frames/")
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    poster = compose(args.art)
    poster.save(args.output / "poster.png")
    poster.save(args.output / "poster.jpg", 97)
    web = Frame(args.art, 1920)
    web.image(poster.surface.makeImageSnapshot())
    web.save(args.output / "cover.jpg", 94)
