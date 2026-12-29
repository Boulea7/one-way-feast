"""Build two metric urban reliefs. Only the surveyed features are geographic data."""
import argparse
import json
import math
from pathlib import Path
import random

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from shapely import (LineString, Point, Polygon, box, make_valid,
                     orient_polygons, unary_union)
from shapely.affinity import rotate

from survey import ROOT, BOOK, check

NPM = ROOT/'web/node_modules'
FONTS = {
    'display':'@fontsource-variable/dm-sans/files/dm-sans-latin-wght-normal.woff2',
    'sign':'@fontsource/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2',
    'ticket':'@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-600-normal.woff2',
}
WIDTH = {'primary':7, 'secondary':5.7, 'secondary_link':4.5, 'tertiary':5.2,
         'residential':4.7, 'unclassified':4., 'service':2.9, 'pedestrian':3.8, 'living_street':3.6}


def parts(g, cls=Polygon):
    if g.is_empty:
        return
    if isinstance(g, cls):
        yield g
    elif hasattr(g,'geoms'):
        for part in g.geoms:
            yield from parts(part, cls)


def outline(g):
    return [[round(x,3),round(y,3)] for x,y in orient_polygons(g).exterior.coords[:-1]]


def plan(name, data):
    # The miniature blocks and street widths are illustrative. The road centrelines
    # and landmark footprints derive from the same extract as the interactive atlas.
    m = name == 'merida'
    rng = random.Random(65476 if m else 1439)
    U = rng.uniform
    angle = -10.4 if m else 6.5
    w = 424 if m else 239
    field = box(-w,-w*.74,w,w*.74)
    parks, lanes, veh, shrubs = [], [], [], []
    stops = [Point(*x) for x in data['xy']]
    redzone = unary_union([p.buffer(15 if m else 8) for p in stops])
    for key, kind, coords in data['roads']:
        half = WIDTH[kind]
        paved = kind not in ('pedestrian','living_street','service')
        path = LineString(coords).intersection(field)
        for g in parts(path,LineString):
            if g.length < .4:
                continue
            lanes.append((kind, half, [[round(x,3),round(y,3)] for x,y in g.coords]))
            parks.append(g.buffer(half+2.4))
            if not paved or g.length < 20:
                continue
            for j in range(int(g.length/15)):
                d = (j+.5)*15
                a, b = g.interpolate(d-.8), g.interpolate(d+.8)
                yaw = math.atan2(b.y-a.y, b.x-a.x)
                if rng.random() > .60:
                    side = rng.choice([1,-1])
                    lat = half*.48*side
                    pt = Point(a.x-math.sin(yaw)*lat,a.y+math.cos(yaw)*lat)
                    if not redzone.intersects(pt):
                        veh.append([round(pt.x,3),round(pt.y,3),round(yaw+(math.pi if side>0 else 0),4)])
    roads = unary_union(parks)
    refs, taken = [], []
    for date, pts in data['buildings']:
        g = make_valid(Polygon(pts)).intersection(field)
        g = g.difference(roads.buffer(-2.1))
        for p in parts(g):
            if p.area<190:
                continue
            p = p.simplify(.50)
            refs.append((date,outline(p)))
            taken.append(p.buffer(1.))
    # The car park in front of the plaza stays open. Do not infer a second
    # building at the duplicate directory reference.
    if not m:
        taken.append(box(-225,-87,12,118))
    ground = field.difference(unary_union([roads,redzone,*taken]))
    houses = []
    for g in parts(rotate(ground,-angle,origin=(0.,0.))):
        if g.area < 95:
            continue
        a,b,c,d = g.bounds
        hor = max(1,round((c-a)/U(15,23)))
        ver = max(1,round((d-b)/U(16,28)))
        width,height = (c-a)/hor,(d-b)/ver
        for i in range(hor):
            for j in range(ver):
                x,y=a+i*width,b+j*height
                specs = box(x+.6,y+.6,x+width-.6,y+height-.6)
                if width < 3 or height < 3:
                    continue
                for p in parts(g.intersection(specs).buffer(-.7,join_style='mitre').buffer(.65,join_style='mitre')):
                    if p.area < 49:
                        continue
                    q=rotate(p,angle,origin=(0.,0.))
                    if rng.random() < .21:
                        for _ in range(rng.randint(1,5)):
                            lo,lo2,hi,hi2=q.bounds
                            x1,y1=U(lo,hi),U(lo2,hi2)
                            if q.contains(Point(x1,y1)):
                                shrubs.append((round(x1,2),round(y1,2),round(U(2.7,4.45),2)))
                    else:
                        houses.append(outline(q.simplify(.46)))
    return dict(lanes=lanes, places=refs, courts=houses, trees=shrubs, cars=veh)


def prepare(out):
    out.mkdir(parents=True, exist_ok=True)
    for face, name in FONTS.items():
        font = TTFont(ROOT/'fonts'/Path(name).name if (ROOT/'fonts'/Path(name).name).exists() else NPM/name)
        font.flavor=None
        if 'fvar' in font:
            instantiateVariableFont(font, {'wght':920}, inplace=True)
        font.save(out/(face+'.ttf'))
    data = json.loads(BOOK.read_text())
    check(data)
    for name in ('merida','veracruz'):
        layout = plan(name,data[name])
        print(name,{k:len(v) for k,v in layout.items()})
        (out/(name+'.json')).write_text(json.dumps(layout,separators=(',',':'))+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    prepare(parser.parse_args().output)
