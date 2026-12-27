"""Cut two new printing blocks. Generate a three-channel ink separation and outline fonts."""

import argparse
import csv
from io import BytesIO
from math import cos, pi, sin, tau
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / "web/node_modules"
MONO = FONTS / "@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-600-normal.woff2"
SANS = FONTS / "@fontsource-variable/space-grotesk/files/space-grotesk-latin-wght-normal.woff2"
IDENTITY = ("k-cbf7063415c64", "m-ab687618473bc")


def location():
    with (ROOT / "data/stores.csv").open(encoding="utf-8") as stream:
        places = {r["id"]: r for r in csv.DictReader(stream) if r["id"] in IDENTITY}
    a, b = [places[key] for key in IDENTITY]
    assert a["brand"] == "kfc" and b["brand"] == "mcd"
    assert all(a[k] == b[k] for k in ("lat", "lon", "city", "country"))
    assert a["city"] == "Wrocław"
    return f'{a["lat"]}° N', f'{a["lon"]}° E'


def font_bytes(path):
    face = TTFont(path)
    if path == SANS:
        face = instantiateVariableFont(face, {"wght": 700})
    face.flavor = None
    buffer = BytesIO()
    face.save(buffer)
    return buffer.getvalue()


def type_line(canvas, body, box, face, ink, spacing=0):
    x0, y0, x1, y1 = box
    font = ImageFont.truetype(BytesIO(face), 264)
    glyphs = Image.new("L", (int(font.getlength(body) + (spacing + 18) * len(body) + 100), 440))
    pen = ImageDraw.Draw(glyphs)
    pen.text((25, 330), body, anchor="ls", font=font, fill=255)
    if spacing:
        pen.rectangle((0, 0, glyphs.width, glyphs.height), fill=0)
        x = 25
        for char in body:
            pen.text((x, 330), char, anchor="ls", font=font, fill=255)
            x += font.getlength(char) + spacing
    mask = glyphs.crop(glyphs.getbbox()).resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS)
    canvas.paste(ink, (x0, y0, x1, y1), mask)


def star(d, x, y, r, ink):
    d.polygon([(x + cos(a * pi / 4) * (r if a % 2 == 0 else r * .36),
                y + sin(a * pi / 4) * (r if a % 2 == 0 else r * .36))
               for a in range(8)], fill=ink)


def square(sans, mono, coords):
    canvas = Image.new("RGB", (1600, 1600))
    d = ImageDraw.Draw(canvas)
    red, paper = (255, 0, 0), (0, 0, 0)
    for inset, radius, ink in ((111, 136, red), (143, 106, paper), (167, 85, red)):
        d.rounded_rectangle((inset, inset, 1600-inset, 1600-inset), radius, ink)
    for sign in (-1, 1):
        for i in range(3):
            x0, x1 = sorted((800 + sign * 327, 800 + sign * (539 - i * 38)))
            d.rounded_rectangle((x0, 351 + i * 49, x1, 371 + i * 49), 6, paper)
        for x, y in ((235, 236), (235, 1364)):
            star(d, 800 + sign * (800-x), y, 34, paper)
    # A cut paper pail with three pieces of chicken. This is an independent pictogram.
    d.polygon([(577, 347), (1023, 347), (985, 567), (615, 567)], paper)
    for x, y, radius in ((679, 303, 57), (706, 290, 58), (801, 280, 60),
                         (835, 278, 43), (918, 290, 51), (944, 309, 45)):
        d.ellipse((x - radius, y - radius, x + radius, y + radius), paper)
    d.rounded_rectangle((555, 323, 1045, 373), 24, paper, red, 10)
    for i in (-1, 0, 1):
        x, y = 800 + 131 * i, 800 + 109 * i
        d.polygon([(x-38, 374), (x+38, 374), (y+32, 548), (y-32, 548)], red)
    type_line(canvas, "KFC", (295, 608, 1305, 1000), sans, paper, 4)
    d.rounded_rectangle((307, 1050, 1293, 1063), 6, paper)
    for i, text in enumerate(coords):
        type_line(canvas, text, (321, 1110+i*137, 1279, 1205+i*137), mono, paper, 9)
    return canvas.rotate(2.3, resample=Image.Resampling.BICUBIC)


def roundel(sans, mono, coords):
    canvas = Image.new("RGB", (1600, 1600))
    d = ImageDraw.Draw(canvas)
    ochre, dark, paper = (0, 255, 0), (0, 0, 255), (0, 0, 0)
    for inset, ink in ((70, (0, 208, 47)), (81, ochre), (129, paper), (149, ochre)):
        d.ellipse((inset, inset, 1600-inset, 1600-inset), ink)
    for a in range(-3, 4):
        t = pi/2 + tau * a/68
        p = (800 + 592*cos(t), 800 + 592*sin(t))
        d.ellipse((*[i-10 for i in p], *[i+10 for i in p]), dark)
    for side in (-1, 1):
        star(d, 800 + side * 365, 462, 53, dark)
    # A freestanding brioche pictogram with a wavy lettuce line.
    d.pieslice((564, 246, 1036, 539), 180, 360, dark)
    for x, y in ((666, 341), (731, 307), (800, 339), (869, 307), (934, 341)):
        d.ellipse((x-14, y-9, x+14, y+9), ochre)
    d.rounded_rectangle((561, 423, 1039, 480), 27, dark)
    d.line([(580 + i*2, 523 + 14*sin(i*pi/22)) for i in range(221)], dark, 21)
    d.rounded_rectangle((584, 566, 1016, 623), 28, dark)
    type_line(canvas, "McDonald's", (208, 682, 1392, 893), sans, dark, -4)
    d.rounded_rectangle((309, 962, 1291, 974), 6, dark)
    for i, text in enumerate(coords):
        type_line(canvas, text, (395, 1021+i*136, 1205, 1108+i*136), mono, dark, 8)
    return canvas.rotate(-2.6, resample=Image.Resampling.BICUBIC)


def roughen(image):
    # Irregular transfer at the rubber edge, lower pressure along the pad and pinholes.
    rng = np.random.default_rng(51917)
    w, h = image.size

    def noise(dx, dy):
        return np.asarray(Image.fromarray(rng.standard_normal((h//dy, w//dx), dtype="f"))
                          .resize((w, h), Image.Resampling.BICUBIC))

    xx = np.arange(w)[None, :] + np.rint(.51*noise(1, 1) + .78*noise(6, 3)).astype("i")
    yy = np.arange(h)[:, None] + np.rint(.45*noise(1, 1) + .63*noise(3, 4)).astype("i")
    inks = np.asarray(image)[yy % h, xx % w]
    pulp = noise(1, 1) + .39*noise(5, 2) + .28*noise(12, 15)
    pressure = np.minimum(1, .987 + .035*pulp + .014*noise(120, 20) + .013*noise(30, 45))
    pressure *= np.clip(3.20+1.07*pulp, .02, 1.)
    return Image.fromarray((inks*pressure[:, :, None]).astype("B"))


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    sans, mono = font_bytes(SANS), font_bytes(MONO)
    (out/"grotesk.ttf").write_bytes(sans)
    (out/"plex.ttf").write_bytes(mono)
    coords = location()
    art = Image.new("RGB", (3200, 1600))
    art.paste(square(sans, mono, coords), (0, 0))
    art.paste(roundel(sans, mono, coords), (1600, 0))
    roughen(art).save(out/"separations.png")
    print("Two stamps at", *coords, "on", art.size, "separations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    main(parser.parse_args().out)
