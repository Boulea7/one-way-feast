"""Prepare the sphere's equirectangular sea, land, relief and engraved graticule."""
import hashlib
from pathlib import Path
import sys
import urllib.request
import zipfile
import geopandas as gpd
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True, exist_ok=True)
files = {
    'SR_HR': 'b2619fff2fc73c17152983c066adfaa25c4b626916b822bad2fae8bcd9be41a5',
    'ne_10m_land': 'e547d749445eaa0964aba76738090ec88f5e63c4585122170f98c67a7ea922dc',
    'ne_10m_lakes': '0803a06f9c3cb4671d89b68c48b142aad9366ba40f665245e12a913fbc61722a',
}
for name, expected in files.items():
    folder = '10m_raster' if name == 'SR_HR' else '10m_physical'
    archive = root / (name + '.zip')
    if not archive.exists():
        urllib.request.urlretrieve(f'https://naturalearth.s3.amazonaws.com/{folder}/{name}.zip', archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
        raise ValueError(f'Unexpected Natural Earth file: {name}. Check version before using.')

w, h = 8192, 4096
mask = Image.new('L', (w, h))
draw = ImageDraw.Draw(mask)

def ring(line, color):
    coords = np.asarray(line.coords)[:, :2] * [w / 360, -h / 180] + [w / 2, h / 2]
    draw.polygon(coords.round().astype(int).ravel().tolist(), fill=color)

for name, color in [('land', 255), ('lakes', 0)]:
    dataset = gpd.read_file('zip://' + str(root / f'ne_10m_{name}.zip'))
    for shape in dataset.explode(index_parts=False).geometry:
        ring(shape.exterior, color)
        for hole in shape.interiors:
            ring(hole, 255 - color)

# Ocean and land differ in radius. This is a display offset, not elevation.
(root / "shelf.raw").write_bytes(mask.resize((1024, 513), Image.Resampling.LANCZOS).tobytes())
Image.MAX_IMAGE_PIXELS = 250000000
with zipfile.ZipFile(root / 'SR_HR.zip') as z:
    with z.open('SR_HR.tif') as f:
        relief = Image.open(f).convert('L').resize((w, h), Image.Resampling.LANCZOS)

# Keep the tint calculation in strips to limit peak memory.
base = Image.new('RGB', (w, h))
soft = mask.filter(ImageFilter.GaussianBlur(13))
edge = mask.filter(ImageFilter.GaussianBlur(1.35))
for y in range(0, h, 128):
    rect = (0, y, w, y + 128)
    def pixels(image):
        return np.asarray(image.crop(rect), dtype=np.float32)[..., None]
    land = pixels(mask) / 255
    relief_shade = ((pixels(relief) - 185) / 42).clip(-1.2, 1.5)
    sea = np.array([6, 19, 35]) + pixels(soft) / 255 * [15, 47, 55]
    tint = [38, 71, 82] + relief_shade * [32, 44, 46]
    coast = np.abs(land - pixels(edge) / 255)
    rgb = sea * (1 - land) + tint * land + coast * [75, 155, 169]
    base.paste(Image.fromarray(rgb.clip(0, 255).astype('uint8')), (0, y))

draw = ImageDraw.Draw(base, 'RGBA')
for idx in range(36):
    x = round(idx * w / 36)
    draw.line((x, 0, x, h), (129, 192, 221, 55))
for idx in range(1, 18):
    y = round(idx * h / 18)
    draw.line((0, y, w, y), (129, 192, 221, 90 if idx == 9 else 55))
base.save(root / 'atlas.png')
base.resize((1440, 720)).save(root / 'atlas-preview.jpg', quality=94)
