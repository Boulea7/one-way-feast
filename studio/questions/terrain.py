"""Use the numerical elevations in the Mapzen Terrain Tiles to draw local relief."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import time

import numpy as np
from PIL import Image
import requests

HERE = Path(__file__).resolve().parent
INDEX = HERE / 'manifest.json'
BOXES = {'yushu': (7, 94, 47, 10, 10), 'sonla': (8, 197, 108, 9, 9), 'dahab': (9, 301, 209, 10, 9)}
BASE = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/'


def tile_keys(key):
    z, l, t, w, h = BOXES[key]
    for j in range(h):
        for i in range(w):
            yield f'{z}/{l+i}/{t+j}.png', j*256, i*256


def elevation(blob):
    with Image.open(io.BytesIO(blob)) as raster:
        if raster.size != (256,256) or raster.mode != 'RGB':
            raise ValueError('Unexpected tile format')
        r, g, b = np.moveaxis(np.asarray(raster, np.float32), 2, 0)
        return r*256 + g + b/256 - 32768


def collect(root, fetch=False, initial=False):
    manifest = {} if initial else json.loads(INDEX.read_text(encoding='utf8'))
    client = requests.Session()
    client.headers['User-Agent'] = 'OneWayFeast/1.2 (open source illustration; github.com/Boulea7/one-way-feast)'
    for place in BOXES:
        keys = list(tile_keys(place))
        for i, (slug, _, _) in enumerate(keys, 1):
            path = root/slug
            if not path.is_file() and fetch:
                time.sleep(.8)
                res = client.get(BASE + slug, timeout=25)
                res.raise_for_status()
                blob = res.content
                elevation(blob)
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(blob)
                print(place, i, '/', len(keys), slug, len(blob), flush=True)
            data = path.read_bytes()
            sha = hashlib.sha256(data).hexdigest()
            if initial:
                manifest[slug] = sha
            if sha != manifest[slug]:
                raise ValueError('Elevation grid does not match pinned SHA-256 for ' + slug)
            elevation(data)
    client.close()
    if initial:
        INDEX.write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n', encoding='utf8')


def mosaic(root, place):
    _, _, _, w, h = BOXES[place]
    image = np.zeros((h*256, w*256), dtype=np.float32)
    for slug, j, i in tile_keys(place):
        image[j:j+256, i:i+256] = elevation((root/slug).read_bytes())
    return image


def colormap(values, stops):
    from PIL import ImageColor
    heights, colors = zip(*stops)
    palette = np.array([ImageColor.getrgb('#' + c) for c in colors])
    return np.stack([np.interp(values, heights, column).astype('f') for column in palette.T], axis=-1)


# Colour cues are unique to each landscape. They do not imply vegetation cover.
PALETTE = {
    'yushu': [(0,'173a42'), (600,'235047'), (2100,'45695b'), (3800,'7e8d80'),
               (4800,'ae9f84'), (5350,'c9c9b8'), (5960,'eeeedd'), (7600,'fff7de')],
    'sonla': [(0,'1b4242'), (240,'1f5a4d'), (700,'327c63'), (1300,'649273'), (1900,'a4ae89'),
              (2600,'d4c493'), (3500,'e4e4cd')],
    'dahab': [(0,'77584a'), (130,'8e684e'), (370,'bb885d'), (760,'cf995f'), (1250,'dbb985'),
              (2100,'ffe3ab'), (2700,'ffeece')],
}


def paint(h, place):
    from scipy.ndimage import gaussian_filter as blur
    z, x0, y0, w, k = BOXES[place]
    lat = np.arctan(np.sinh(np.pi*(1-2*(y0+k/2)/(2**z))))
    step = np.cos(lat)*40030228.88/256/(2**z)
    light = np.zeros_like(h)
    # Diffuse relief at three scales with a warm 10 o'clock key and cool sky fill.
    for sigma,weight,amp in [(.65,.56,4.),(2,.29,5.),(5,.15,5.6)]:
        dy, dx = np.gradient(blur(h, sigma))
        dx *= amp/step
        dy *= amp/step
        shine = (.62*dx+.51*dy+.598)/np.sqrt(1 + dx*dx + dy*dy)
        light += weight * shine
    light += np.clip((h-blur(h, 10.5))*.00064, -.21, .17)
    base = colormap(h, PALETTE[place])
    sun = np.clip((light+.08)*.94, .0, 1.05)[...,None]
    rgb = base*(sun+.165)*[1.,.975,.916] + (1-sun)*[7,17,32]
    under = colormap(h, [(-2500,'06152c'), (-1000,'092c48'), (-260,'074564'),
                         (-60,'107585'), (-18,'278e94'), (0,'82bdad')])
    # Sea-level water is inferred, not surveyed. Never turn shadow into a coastline.
    if place != 'yushu':
        coast = np.clip((h+5)/9, 0, 1)[...,None]
        rgb = rgb*coast + under*(1-coast)
    image = Image.fromarray(np.clip(rgb,0,255).astype('uint8'))
    return image


def make(root, output):
    import base64
    import zlib
    output.mkdir(parents=True, exist_ok=True)
    meta = {}
    for place, (z,x0,y0,w,k) in BOXES.items():
        data = mosaic(root,place)
        art = paint(data, place)
        art.save(output / (place+'.webp'), quality=87, method=5)
        # 32 segments per tile, with the last point at the outermost edge.
        rows, cols = k*32+1, w*32+1
        mesh = np.asarray(Image.fromarray(np.maximum(data, 0)).resize(
            (cols,rows), Image.Resampling.BILINEAR))
        hmax = int(np.ceil(mesh.max()))
        bytes_ = np.rint(mesh * (255/hmax)).astype(np.uint8).tobytes()
        encoded = base64.b64encode(zlib.compress(bytes_,9)).decode('ascii')
        meta[place] = dict(z=z,x0=x0,y0=y0,w=w,h=k,cols=cols,rows=rows,hmax=hmax,mesh=encoded)
        print(place, art.size, hmax, len(encoded), flush=True)
    (output/'grids.json').write_text(json.dumps(meta,separators=(',',':')) + '\n', encoding='utf8')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('cache', type=Path)
    cli.add_argument('--output', type=Path, default=HERE.parents[1]/'web/src/land')
    cli.add_argument('--fetch', action='store_true', help='Download only missing terrain data')
    cli.add_argument('--check', action='store_true', help='Verify local terrain files only')
    args = cli.parse_args()
    collect(args.cache, args.fetch)
    if not args.check:
        make(args.cache, args.output)
