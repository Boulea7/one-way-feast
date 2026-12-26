"""Resolve missing territory codes using public-domain Natural Earth map units."""

import hashlib
import urllib.request
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely

URL = "https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_map_units.zip"
DIGEST = "45bebe2aaf8bf42b9daf4428594925bcb11eabd32fe9dc6e0acf681438053eb5"
CODES = {"USG": "CU", "CYN": "CY", "ESB": "CY", "WSB": "CY", "SOL": "SO"}


def classify(lat, lon, cache):
    path = Path(cache) / "units.zip"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        urllib.request.urlretrieve(URL, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Natural Earth map units changed. Verify the archive before updating its hash.")
    maps = gpd.read_file("zip://" + str(path.resolve())).explode(index_parts=False)
    codes = np.array([CODES.get(gu, code if len(code) == 2 else "")
                      for code, gu in zip(maps.ISO_A2_EH, maps.GU_A3)])
    geoms = np.asarray(maps.geometry)
    pts = shapely.points(lon, lat)
    # Test prepared polygons, then handle waterfront POIs displaced outside a simplified coast.
    shapely.prepare(geoms)
    tree = shapely.STRtree(geoms)
    pi, gi = tree.query(pts)
    hits = shapely.covers(geoms[gi], pts[pi])
    result = np.full(len(pts), "", dtype="<U2")
    result[pi[hits]] = codes[gi[hits]]
    missing = np.flatnonzero(result == "")
    shore = np.zeros(len(pts), dtype=bool)
    if len(missing):
        tests = pts[missing]
        (idx, g), distances = tree.query_nearest(tests, max_distance=0.035, all_matches=False, return_distance=True)
        result[missing[idx]] = codes[g]
        shore[missing[idx]] = True
    return result, shore
