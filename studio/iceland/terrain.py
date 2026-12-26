"""Bake multi-scale relief and hypsometric tints from ÍslandsDEM and IS 50V."""

from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

from dem import SHAPE

EXAGGERATION = 5.8
STEP = 0.16
Image.MAX_IMAGE_PIXELS = SHAPE[0] * SHAPE[1]

# Colour in sRGB, height above sea level in metres.
TINTS = [
    (0, (41, 90, 77)), (38, (49, 101, 81)), (120, (51, 95, 72)),
    (230, (74, 104, 71)), (370, (108, 111, 83)), (525, (145, 140, 116)),
    (740, (181, 183, 169)), (935, (220, 227, 225)), (1400, (250, 249, 243)),
]


def smooth(a, radius):
    return nd.gaussian_filter(a, radius, mode="nearest", truncate=3.0)


def samples(a, stride):
    h, w = a.shape
    return a.reshape(h // stride, stride, w // stride, stride).mean((1, 3), dtype="f4")


def relief(h, land, water, roads, noise):
    slope = smooth(h, .68)
    broad = nd.uniform_filter(slope, 11)
    dy, dx = np.gradient(.69 * slope + .31 * broad, 20 / EXAGGERATION)
    key = (.69 * dx + .53 * dy + .49) / np.sqrt(1 + dx*dx + dy*dy)
    # Local convexity models light loss in gullies at two scales.
    convexity = np.tanh((slope - broad) * .12 + (broad - nd.uniform_filter(h, 55)) * .026)
    light = np.clip((key - .49)*.90 + .21 * convexity, -.8, 1)
    gold = np.maximum(light, 0)
    shadow = np.maximum(-light, 0)

    # The near-shore gradient encodes proximity to the coast, not bathymetry.
    foam = smooth(land, 1.25)
    surf = (foam * (1 - foam)) ** 1.6
    shelf = nd.uniform_filter(nd.uniform_filter(land, 160), 115)
    tide = nd.uniform_filter(nd.uniform_filter(land, 33), 27)
    ripples = .8 * noise + 2.8 * smooth(noise, (.43, 2.0))
    roads = .76 * roads + .24 * smooth(roads, 1.7)
    coast = (1 - land) * water
    inland = water - coast
    wide = land - inland
    atlas = np.zeros((*h.shape, 3), dtype=np.uint8)
    keys, colors = zip(*TINTS)
    for c in range(3):
        pigment = np.interp(slope, keys, [rgb[c] for rgb in colors]).astype("f4")
        pigment += noise * 1.8
        pigment += gold * (147, 121, 101)[c]
        pigment -= shadow * (pigment - (5, 22, 34)[c]) * 1.09
        pigment += roads * (58, 43, 31)[c]
        lagoon = (14, 61, 78)[c] + ripples
        ocean = (6, 34, 53)[c] + ripples + shelf*(22, 71, 76)[c] + tide*(19, 64, 64)[c]
        tint = wide * pigment + inland * lagoon + (1-land) * ocean
        tint += surf * (1030, 880, 738)[c]
        atlas[..., c] = np.clip(tint, 0, 255)
    return atlas


def build(folder):
    h0 = np.load(folder / "dem.npy", mmap_mode="r")
    assert h0.shape == SHAPE
    heights = samples(np.maximum(h0, 0), 2)
    del h0

    def mask(name):
        img = Image.open(folder / f"{name}.png")
        assert img.size == SHAPE[::-1]
        return samples(np.asarray(img), 2) / 255

    land = mask("strandlina_flakar")
    water = mask("vatnafar_flakar")
    roads = mask("samgongur_linur")
    heights *= land
    terrain = samples(heights, 8) * (EXAGGERATION / 1000)
    np.save(folder / "surface.npy", terrain)
    rng = np.random.default_rng(2991)
    # Fixed noise is in the print, not on the camera, and never displaces terrain.
    noise = rng.standard_normal(land.shape, dtype="f4")
    atlas = np.empty((*land.shape, 3), dtype="u1")
    for start in range(0, len(land), 512):
        print("Baking atlas row", start, flush=True)
        top, end = max(0, start-150), min(len(land), start+512)
        buf = slice(top, end + 150)
        strip = relief(heights[buf], land[buf], water[buf], roads[buf], noise[buf])
        atlas[start:end] = strip[start-top:end-top]
    image = Image.fromarray(atlas)
    path = folder / "atlas.png"
    image.save(path, compress_level=3)
    print("Atlas", sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    build(Path(sys.argv[1]))
