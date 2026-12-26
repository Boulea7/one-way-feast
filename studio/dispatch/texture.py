"""Make an engraved two-tone world map from the unmodified Natural Earth sources."""
from pathlib import Path
from hashlib import sha256
import sys
import zipfile

import geopandas as gpd
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ASSETS = {
    "SR_HR": "b2619fff2fc73c17152983c066adfaa25c4b626916b822bad2fae8bcd9be41a5",
    "ne_10m_land": "e547d749445eaa0964aba76738090ec88f5e63c4585122170f98c67a7ea922dc",
    "ne_10m_lakes": "0803a06f9c3cb4671d89b68c48b142aad9366ba40f665245e12a913fbc61722a",
}


def engrave(art, w=8192):
    source, folder = art / "globe", art / "dispatch"
    folder.mkdir(parents=True, exist_ok=True)
    for name, digest in ASSETS.items():
        path = source / (name + ".zip")
        if not path.is_file() or sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Build the globe maps first. Missing or changed file: {path}")
    h = w // 2
    land = Image.new("L", (w, h))
    draw = ImageDraw.Draw(land)

    def ring(section, tone):
        points = np.asarray(section.coords)[:, :2] * [w / 360, -h / 180] + [w / 2, h / 2]
        draw.polygon(points.round().astype(int).ravel().tolist(), fill=tone)

    for shape, value in (("land", 255), ("lakes", 0)):
        data = gpd.read_file("zip://" + str(source / f"ne_10m_{shape}.zip"))
        for geometry in data.explode(index_parts=False).geometry:
            ring(geometry.exterior, value)
            for hole in geometry.interiors:
                ring(hole, 255 - value)
    Image.MAX_IMAGE_PIXELS = 240000000
    with zipfile.ZipFile(source / "SR_HR.zip") as archive, archive.open("SR_HR.tif") as raster:
        relief = Image.open(raster).convert("L").resize(land.size, Image.Resampling.LANCZOS)
    sea = np.array([28, 33, 39], dtype=np.float32)
    graphite = np.array([93, 96, 100], dtype=np.float32)
    foil = np.array([83, 57, 16], dtype=np.float32)
    shade = Image.new("RGB", land.size)
    disp = Image.new("L", land.size)
    soft = land.filter(ImageFilter.GaussianBlur(1.8))
    for y in range(0, h, 128):
        bounds = (0, y, w, y + 128)

        def pixels(img):
            return np.asarray(img.crop(bounds), np.float32)[:, :, None]

        m = pixels(land) / 255
        z = np.clip((pixels(relief) - 185) / 52, -1.35, 1.3)
        coast = np.abs(m - pixels(soft) / 255)
        rgb = sea * (1 - m) + (graphite + z * 32) * m + foil * coast
        shade.paste(Image.fromarray(rgb.clip(0, 255).astype("uint8")), (0, y))
        depth = m * (160 + 42 * z)
        disp.paste(Image.fromarray(depth[:, :, 0].astype("uint8")), (0, y))
    grid = ImageDraw.Draw(shade, "RGBA")
    for i in range(24):
        x = round(i * w / 24)
        grid.line((x, 0, x, h), (238, 211, 139, 68), width=2)
    for i in range(1, 12):
        y = round(i * h / 12)
        grid.line((0, y, w, y), (238, 211, 139, 78), width=3 if i == 6 else 2)
    shade.save(folder / "lacquer.png", compress_level=3)
    disp.filter(ImageFilter.GaussianBlur(1.3)).save(folder / "emboss.png", compress_level=3)


if __name__ == "__main__":
    engrave(Path(sys.argv[1]).resolve())
