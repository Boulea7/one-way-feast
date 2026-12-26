"""Typeset the thermal paper texture using the film's own two open typefaces."""
from io import BytesIO
from pathlib import Path
import sys

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import numpy as np
from PIL import Image, ImageDraw, ImageFont


out = Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=True, parents=True)
web = Path(__file__).resolve().parents[2] / "web/node_modules"
mono = web / "@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-600-normal.woff2"
grotesk = web / "@fontsource-variable/space-grotesk/files/space-grotesk-latin-wght-normal.woff2"
w, h = 2200, 2360
sheet = Image.new("L", (w, h), 0)
draw = ImageDraw.Draw(sheet)


def face(path):
    font = TTFont(path)
    if path == grotesk:
        font = instantiateVariableFont(font, {"wght": 700})
    font.flavor = None
    buf = BytesIO()
    font.save(buf)
    return buf.getvalue()


sans, code = face(grotesk), face(mono)


def type_line(text, box, face=sans, spacing=0, ink=255):
    x1, y1, x2, y2 = box
    font = ImageFont.truetype(BytesIO(face), 500)
    stamp = Image.new('L', (int(font.getlength(text)) + (spacing + 12) * len(text) + 200, 840))
    pen = ImageDraw.Draw(stamp)
    x = 50
    for ch in text:
        pen.text((x, 640), ch, font=font, fill=255, anchor="ls")
        x += font.getlength(ch) + spacing
    mask = stamp.crop(stamp.getbbox()).resize((x2 - x1, y2 - y1), Image.Resampling.LANCZOS)
    sheet.paste(ink, (x1, y1), mask)


def dash(y):
    for x in range(166, 2020, 74):
        draw.rectangle((x, y, x + 46, y + 15), fill=236)


# The same winged compass rose is cast into the register.
def star(x, y, r, d, ink):
    draw.polygon([(x, y - r), (x+d, y-d), (x+r, y), (x+d, y+d),
                  (x, y+r), (x-d, y+d), (x-r, y), (x-d, y-d)], fill=ink)


for x in (259, 1941):
    star(x, 242, 100, 26, 255)
type_line("ONE WAY FEAST", (438, 185, 1762, 299), code, 52)
draw.rectangle((160, 384, 2040, 402), fill=255)
type_line("BRASIL", (514, 468, 1686, 701), sans, 68)
for side in (-1, 1):
    for i in range(3):
        a, b = sorted([1100 + side * 690, 1100 + side * (937 - i * 44)])
        draw.rectangle((a, 505 + i * 62, b, 537 + i * 62), fill=255)
dash(787)
type_line("23", (143, 900, 974, 1558))
type_line("×", (1055, 1113, 1262, 1317), code)
type_line("KFC", (1334, 1038, 2058, 1409))
dash(1670)
type_line("ROTA COMBINADA", (281, 1740, 1919, 1844), code, 112)
rng = np.random.default_rng(1923)
x = 230
while x < 1955:
    b = int(rng.choice([5, 6, 10, 14, 19, 29]))
    draw.rectangle((x, 1924, x + b, 2108), fill=237)
    x += b + int(rng.choice([5, 6, 9, 13, 18]))
type_line("23  00192", (641, 2147, 1559, 2220), code, 158)
# Imperfect rows of hot dots and fibre scatter follow the paper in UV space.
ink = np.array(sheet, dtype=np.float32) / 255
ink *= rng.uniform(.82, 1.04, (h, 1)).astype('f')
ink[::6] *= .84
ink *= rng.uniform(.84, 1.05, (h, w)).astype('f')
paper = rng.normal(0, 5, (h, w)).astype('f')
color = np.empty((h, w, 3), dtype=np.uint8)
for i, (a, b) in enumerate(zip((249, 242, 218), (0, 9, 13))):
    color[:, :, i] = np.clip(a - (a - b) * ink + paper, 0, 255)
Image.fromarray(color).save(out / 'ticket.png', compress_level=2)
