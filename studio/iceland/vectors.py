"""Rasterise coastline, lakes and roads in the native DEM coordinate system."""
from hashlib import sha256
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw
from dem import WEST, NORTH, ORIGIN, SHAPE

WFS = "https://gis.natt.is/geoserver/IS_50V/ows?service=WFS&version=1.0.0&request=GetFeature"
LAYERS = {
    "strandlina_flakar": "fitjuflokkur",
    "vatnafar_flakar": "fitjuflokkur",
    "samgongur_linur": "kortbirta",
}
EXPECTED = {
    "strandlina_flakar": "f23184db39a9c6c91005a68ade8953aa1ecb87761b111673ba0f173ef43cfe36",
    "vatnafar_flakar": "a826de409709868e3589f8eb99970c139f3221da12c312dba033eb17d6d1d155",
    "samgongur_linur": "0d705db99a8f4629dc8e5a2b5b0ab410f54071f72594dee5754d924f731a3cd9",
}
X, Y = (ORIGIN + (WEST, NORTH)) * 1000


def get_features(folder, layer):
    path = folder / f"{layer}.geojson"
    if not path.exists():
        url = (f"{WFS}&typeName=IS_50V:{layer}&bbox=290000,347000,439000,455000,EPSG:3057"
               f"&propertyName=geom,{LAYERS[layer]}&outputFormat=application/json&srsName=EPSG:3057")
        data = subprocess.check_output(["curl", "--compressed", "--retry", "3", "--max-time", "180", "-fsSL", url])
        response = json.loads(data)
        if response["numberReturned"] != response["numberMatched"]:
            raise RuntimeError(f"Incomplete layer {layer}")
        path.write_bytes(data)
    return json.loads(path.read_bytes())["features"]


def rasterize(folder):
    def trace(coords):
        return [(round((x-X)/10), round((Y-y)/10)) for x, y in coords]

    for layer in LAYERS:
        mask = Image.new("L", SHAPE[::-1])
        draw = ImageDraw.Draw(mask)
        features = get_features(folder, layer)
        print(layer, len(features), {f["properties"][LAYERS[layer]] for f in features}, flush=True)
        for f in features:
            # In hydrography, 606 features are the islands cut out of 701 polygons.
            if layer == "vatnafar_flakar" and f["properties"]["fitjuflokkur"] == 606:
                continue
            geom = f["geometry"]
            if geom["type"] == "MultiPolygon":
                for poly in geom["coordinates"]:
                    draw.polygon(trace(poly[0]), fill=255)
                    for hole in poly[1:]:
                        draw.polygon(trace(hole), fill=0)
            elif geom["type"] == "MultiLineString":
                scale = f["properties"]["kortbirta"] or 50000
                for line in geom["coordinates"]:
                    draw.line(trace(line), fill=255 if scale > 50000 else 150, width=2 if scale > 50000 else 1)
            else:
                raise RuntimeError("Unknown geometry")
        if sha256(mask.tobytes()).hexdigest() != EXPECTED[layer]:
            raise RuntimeError(f"{layer} has changed. Reuse the cached GeoJSON from this edition.")
        mask.save(folder / f"{layer}.png", compress_level=2)


if __name__ == "__main__":
    rasterize(Path(sys.argv[1]))
