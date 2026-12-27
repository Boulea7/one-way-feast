"""Engraving plates for the two globes and the paper mechanism. Runs outside Blender."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def enamel(base, low, high):
    a = np.array(bytes_to_rgb(low), np.float32)
    b = np.array(bytes_to_rgb(high), np.float32)
    return a + (b - a) * base[..., None]


def bytes_to_rgb(colour):
    return list(bytes.fromhex(colour))


def atlas(source, output, width=4096):
    """Re-enamel the relief from the project's existing Natural Earth atlas."""
    embossed = Image.open(source).convert("L").resize((width, width // 2), Image.Resampling.LANCZOS)
    embossed.save(output / "landform.png", compress_level=3)
    sheet = Image.new("RGB", embossed.size)
    for y in range(0, width // 2, 128):
        z = np.asarray(embossed.crop((0, y, width, y + 128)), np.float32)
        coast = np.clip(z / 98, 0, 1)[..., None]
        highland = np.clip((z - 82) / 146, 0, 1)
        sea = enamel(np.clip(z / 34, 0, 1), "0e3547", "107d89")
        lands = enamel(highland, "97704b", "fff0c4")
        shore = np.clip(1 - np.abs(z - 66) / 63, 0, 1)[..., None]
        rgb = (1 - coast) * sea + coast * lands + shore * [38, 21, 3]
        sheet.paste(Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")), (0, y))
    draw = ImageDraw.Draw(sheet, "RGBA")
    for i in range(24):
        x = round(i * width / 24)
        draw.line((x, 0, x, width // 2), (255, 222, 162, 112), width=1)
    for i in range(1, 12):
        y = round(i * width / 24)
        draw.line((0, y, width, y), (255, 222, 162, 129), width=2 if i == 6 else 1)
    sheet.save(output / "meridian.png", compress_level=3)


def selenography(output, w=3072):
    """An invented, hand-set arrangement of basins and rayed craters on fired clay."""
    h = w // 2
    rng = np.random.default_rng(431)
    scale = w / 360

    def noise(size):
        fine = rng.standard_normal((size // 2, size), dtype=np.float32)
        field = Image.fromarray(fine).resize((w, h), Image.Resampling.BICUBIC)
        return np.asarray(field, np.float32)

    broad = noise(30) + .53 * noise(67) + .275 * noise(147) + .14 * noise(345)
    fine = noise(1550) + .45 * noise(3010)
    maria = np.zeros_like(broad)
    clay = 139 + 3.6 * broad + 1.4 * fine + 1.7 * noise(749)
    glass = 208 + 5 * broad + 3 * fine
    # Coordinates in degrees on a painted sphere. No third-party lunar photography.
    def circle(lon, lat, radius, reach):
        x, y, r = scale * (lon + 180), scale * (90 - lat), scale * radius
        stretch = np.cos(np.radians(lat))
        patch = np.s_[max(0, int(y-r*reach)):min(h, int(y+r*reach)+1),
                      max(0, int(x-r*reach/stretch)):min(w, int(x+r*reach/stretch)+1)]
        b, a = patch
        u = (np.arange(a.start, a.stop, dtype=np.float32)[None, :] - x) * (stretch / r)
        v = (np.arange(b.start, b.stop, dtype=np.float32)[:, None] - y) / r
        d = np.hypot(u, v)
        return patch, d, u, v

    for x,y,r in [(-54,13,17),(-31,15,16),(-18,31,18),(-38,-17,12),(-15,-20,5),
                  (-10,6,8),(17,26,12),(31,7,13),(39,-11,11),(20,-16,6),
                  (59,18,8),(126,43,16),(-133,-16,24),(-113,44,13)]:
        a,d,_,_ = circle(x,y,r,1.65)
        basin = np.clip((.985 + broad[a] * .12 - d) * 2.68, 0, 1)
        maria[a] = np.maximum(maria[a], basin)
    glass -= maria * (np.clip(42 + broad * 5, 28, 56))
    clay -= maria * 7

    def crater(lon, lat, size, rays=False):
        a,d,u,v = circle(lon, lat, size, 9 if rays else 1.55)
        # Collapse pit, crystalline lip, catchlight and central uplift.
        d = d + .021 * broad[a] + .008 * fine[a]
        t = min(1, (size / 4.1) ** .75)
        pocket = np.clip(1 - d*d, 0, .75)
        rim = np.exp(-((d - 1) * 5.65)**2)
        uplift = np.maximum(0, 1 - d * 3) if size > 2 else 0
        shape = 37 * rim - 91 * pocket + 34 * uplift
        clay[a] += t * shape
        glass[a] += (24 * rim - 20 * pocket + 28 * uplift) * (t**.45)
        if rays:
            angle = np.arctan2(v, u)
            spokes = np.cos(21*angle + np.sin(9*angle) + broad[a]*.2)**16
            glass[a] += np.maximum(0, 1-d/9)**2 * (68*spokes+23)

    for lon,lat,r in [(-27,-43,9.7),(5,-23,6.8),(2,-35,4.1),(-56,-52,7.8),
                       (-82,5,5.6),(87,-40,9.5),(40,-34,7.3),(52,58,8.8),
                       (9,56,4.7),(80,30,6.1),(-61,51,9.2),(-64,-3,5.0),
                       (60,-20,9.8),(24,-49,6.5),(-18,-63,6.2),(-45,43,5.6),
                       (-23,50,5.0),(28,-28,3.7),(14,45,3.1),(9,-4,3.9)]:
        crater(lon, lat, r)
    for _ in range(10600):
        lon = rng.uniform(-175, 175)
        lat = np.rad2deg(np.arcsin(rng.uniform(-.99, .99)))
        r = .185 + 3.46*rng.random()**5
        if maria[int(scale*(90-lat)), int(scale*(lon+180))] > .47 and rng.random() < .84:
            continue
        crater(lon, lat, r)
    crater(-12, -45, 3.3, True)
    crater(-23, 9, 3.15, True)
    crater(35, -18, 1.95, True)
    for name, array in [("kaolin", clay), ("luna", glass)]:
        Image.fromarray(np.clip(array, 0, 255).astype("uint8")).save(output / (name+".png"), compress_level=3)


def tickets(output):
    """Seamless two-colour letterpress stock, illustrated with our own food pictograms."""
    for brand, ground, dark in [("wafer", "#ffb80b", "#ae4708"),
                                ("carton", "#e30029", "#870d13")]:
        w, h = 2048, 512
        sheet = Image.new("RGB", (w, h), ground)
        p = ImageDraw.Draw(sheet, "RGBA")
        cream = "#ffefcb"
        for y in (8, h-8):
            p.line((0,y,w,y), fill=cream, width=12)
        for y in (32, h-32):
            p.line((0,y,w,y), fill=dark, width=4)
        for x in range(32, w, 64):
            for y in (48, h-48):
                p.line((x-15,y,x+15,y), fill=(254,228,183,151), width=5)
        for x in range(0, w, 128):
            y = 70
            p.line((x,y,x,y+(41 if x % 512 == 0 else 18)), fill=dark, width=8)
            p.line((x,h-y,x,h-y-(41 if x % 512 == 0 else 18)), fill=dark, width=8)
        for x in (512, 1536):
            for x0,x1 in [(x-512,x-210),(x+210,x+512)]:
                for y in (230, 282):
                    p.line((x0,y,x1,y), fill=(255,235,197,147), width=6)
                p.line((x0,256,x1,256),fill=dark,width=10)
            if brand == "wafer":
                p.ellipse((x-171,85,x+171,427),fill=cream,outline=dark,width=6)
                p.ellipse((x-151,105,x+151,407),outline=ground,width=7)
                p.pieslice((x-103,168,x+103,300),180,360,fill=dark)
                p.rounded_rectangle((x-106,247,x+106,277),13,fill=dark)
                p.rounded_rectangle((x-99,289,x+99,338),27,fill=dark)
                for a,b in [(-36,205),(23,212),(49,194),(-4,187)]:
                    p.ellipse((x+a-4,b-3,x+a+4,b+3),fill=cream)
            else:
                p.rounded_rectangle((x-151,105,x+151,407),21,fill=cream,outline=dark,width=6)
                p.rounded_rectangle((x-134,122,x+134,390),12,fill=ground)
                for i in (-1,0,1):
                    xx = x + i*82
                    p.rectangle((xx-21,122,xx+21,390),fill=cream)
        sheet.save(output/(brand+".png"))


def main():
    ap = argparse.ArgumentParser(__doc__)
    ap.add_argument("directory", type=Path)
    ap.add_argument("--relief", type=Path, help="studio/dispatch relief map, default ../dispatch/emboss.png")
    options = ap.parse_args()
    out = options.directory.resolve()
    out.mkdir(parents=True,exist_ok=True)
    atlas(options.relief or out.parent / "dispatch" / "emboss.png", out)
    tickets(out)
    selenography(out)


if __name__ == "__main__":
    main()
