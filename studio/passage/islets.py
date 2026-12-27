"""Build solid cut-paper coastlines from Natural Earth 1:10m land, in geographic coordinates."""
from hashlib import sha256
from pathlib import Path
import sys

import geopandas as gpd
import numpy as np
import shapely

from course import R, direction

NE = "e547d749445eaa0964aba76738090ec88f5e63c4585122170f98c67a7ea922dc"
WINDOWS = [
    (-161.7,18.5,-154.5,23),       # Hawaiian chain
    (-150.3,-18.0,-148.5,-17),     # Tahiti and Moorea
    (55.0,-21.9,58.2,-19.4),       # Réunion and Mauritius
    (172.54,-35.83,174.89,-34.15), # Aupōuri Peninsula
]


def build(root):
    source = root/"globe/ne_10m_land.zip"
    assert sha256(source.read_bytes()).hexdigest()==NE
    land = gpd.read_file("zip://"+str(source))
    selection = shapely.union_all([shapely.box(*w) for w in WINDOWS])
    result = []
    for geo in land.geometry:
        if geo.intersects(selection):
            result.extend(shapely.get_parts(geo.intersection(selection)))
    # Independent top triangles retain holes. Tessellate at sub-degree scale:
    # no flat chord can cut through the edge of the curved globe.
    points, faces, sides = [], [], []
    for part in result:
        if part.geom_type!="Polygon" or part.area<.00009:
            continue
        part = shapely.orient_polygons(shapely.simplify(part,.0024,preserve_topology=True))
        for x in np.arange(part.bounds[0],part.bounds[2],.4):
            for y in np.arange(part.bounds[1],part.bounds[3],.4):
                g = part.intersection(shapely.box(x,y,x+.4,y+.4))
                for p in shapely.get_parts(shapely.constrained_delaunay_triangles(g)):
                    if p.is_empty or p.area<1e-14:
                        continue
                    v = np.asarray(p.exterior.coords)[:3]
                    if not shapely.is_ccw(p.exterior):
                        v = v[::-1]
                    k = len(points)
                    points.extend([direction(lat,lon)*(R+.0055) for lon,lat in v])
                    faces.append((k,k+1,k+2))
        for ring in [part.exterior,*part.interiors]:
            xy = np.asarray(shapely.segmentize(ring,.07).coords)
            for a,b in zip(xy,xy[1:]):
                # Do not paint a thick line at the boundary of a clipping window.
                if selection.boundary.distance(shapely.Point((a+b)*.5))<.00001:
                    continue
                sides.append([direction(*a[::-1]),direction(*b[::-1])])
    folder = root/"passage"
    folder.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(folder/"islets.npz",points=np.array(points),faces=np.array(faces),sides=np.array(sides))
    print(len(faces),"land facets,",len(sides),"coastline segments")


if __name__=="__main__":
    build(Path(sys.argv[1]))
