"""Prepare road paving, cast scenery, relief and motion in EPSG:3057."""
from pathlib import Path
import gzip, json, math, random, sys
from hashlib import sha256

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy import ndimage as nd
from pyproj import Transformer

P = Path(__file__).resolve().parents[2]
SOURCE = P / 'data/iceland-roads'
DATA = json.loads((SOURCE / 'routes.json').read_bytes())
FOCUS = DATA['focus']
T = Transformer.from_crs(4326, 3057, always_xy=True)
ZERO = np.array(T.transform(-21.69326, 64.1655))
rng = random.Random(1856519687)


def project(pt):
    return np.array(T.transform(*pt)) - ZERO


def line(points):
    return np.array(T.transform(*np.array(points).T)).T - ZERO


def distances(points):
    return np.r_[0., np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]


def interpolate(rows, frames):
    rows = np.array(rows, dtype=float)
    return PchipInterpolator(rows[:, 0], rows[:, 1:], axis=0)(frames)


def resample(points, step):
    d = distances(points)
    knots = np.unique(np.r_[d, np.arange(0., d[-1], step)])
    return np.stack([np.interp(knots, d, col) for col in points.T], axis=1)


def motion():
    baseline = DATA['routes']['baseline']['legs']
    detour = DATA['routes']['detour']['legs']
    assert baseline[:-1] == detour[:-1]
    b, a = [v['xy'] for v in baseline[-2:]]
    assert b[-1] == a[0] == DATA['stops']['D']['street']
    repeated = FOCUS['repeated']['xy']
    old = FOCUS['original']['xy']
    via = FOCUS['bypass']['xy']
    assert old[0] == via[0] and old[-1] == via[-1]
    assert a[a.index(via[0]):a.index(via[-1])+1] == old
    assert detour[-1]['xy'] == a[:a.index(via[0])] + via + a[a.index(via[-1])+1:]
    assert FOCUS['bypass']['mm'] - FOCUS['original']['mm'] == 106035
    assert FOCUS['repeated']['mm'] == 17676
    b = b[b.index(repeated[0])-10:]
    pts = b[:-1] + a[:a.index(repeated[0])+9]
    i, j = b.index(repeated[0]), len(b)-1+a.index(repeated[0])
    assert pts[i:i+4] == pts[j:j+4] == repeated
    route = line(pts)
    d = distances(route)
    x = d - d[i]
    d2 = x[j]
    split = x[pts.index(via[0])]
    stop = x[len(b)-1]
    # Camera and vehicle move in physical road metres. The accelerated transfer
    # between two passes includes D and the complete secondary roundabout.
    knots = [(1,-79.),(44,-42.),(73,-16.),
             *[(97+12*k,x[i+k]) for k in range(4)],
             (149,35.),(169,89.),(194,169.),(205,stop),(215,stop+14.),
             (231,246.),(242,split),(254,319.),(277,398.),(294,438.),
             (312,463.),*[(337+12*k,x[j+k]) for k in range(4)],
             (399,d2+39.),(446,d2+80.),(480,d2+114.)]
    drive = interpolate(knots, np.arange(1,481)).ravel()+d[i]
    # Macro transition uses one camera change on a beat, with the same heading,
    # geographic target and matching screen widths at both sides of the cut.
    via_d = interpolate([(481,-29.),(505,0.),(529,39.),(553,159.),(565,328.),
                         (574,605.),(595,1800.),(624,3930.),(657,7120.),
                         (689,10410.),(708,12470.),(721,13100.059),
                         (732,13210.),(768,13500.)], np.arange(481,769)).ravel()
    # Keep the outgoing vehicle on the common incoming part up to the split.
    enter = line(a[:a.index(old[0])+1])
    leave = line(a[a.index(old[-1]):a.index(old[-1])+32])
    det = np.vstack((enter[:-1], line(via), leave[1:]))
    via_m = distances(line(via))[-1]
    after = distances(enter)[-1] + via_d * via_m / 13100.059
    print('Repeat',d[i:i+4],d[j:j+4], 'D',d[len(b)-1],'fork',split+d[i])
    return dict(route=route, bypass=det, first=d[i:i+4], second=d[j:j+4],
                stop=project(a[0]), split=project(old[0]), merge=project(old[-1]),
                arc=line(repeated), drive=np.r_[drive,after], alt=via_d/13100.059,
                original=line(old), west=line(via), onward=leave, start=enter,
                through=route[:pts.index(via[0])+1])


def geometry():
    ways = json.load(gzip.open(SOURCE/'osm.json.gz'))['roads']
    roads, dashed, kerbs, lights, bollards = [], [], [], [], []
    area = sh.box(-550,-450,450,500)
    for ident, _, raw, props in ways:
        if not any(-21.706<x<-21.682 and 64.16<y<64.171 for x,y in raw):
            continue
        center = LineString(line(raw)).intersection(area)
        if center.is_empty or center.length < .2:
            continue
        kind = props['highway']
        fast = kind in ('trunk','secondary')
        ring = props.get('junction') == 'roundabout'
        width = 5.4 if fast else 3.65 if kind=='tertiary' else 2.55
        if ring: width += .18
        roads.append(center.buffer(width, quad_segs=6))
        for ln in sh.get_parts(center):
            if not isinstance(ln,LineString): continue
            if not fast and not ring: continue
            # On the large circle the lit trail lies in the middle of one
            # lane. All cartographic centre lines stay at OSM coordinates.
            ln = ln.offset_curve(1.65 if fast else 1.25,quad_segs=3)
            for seg in sh.get_parts(ln):
                for u in np.arange(.7,seg.length-1.7,4.7):
                    p,q = (np.array(seg.interpolate(t).coords[0]) for t in (u,u+1.84))
                    dashed.append([*(p+q)*.5,math.atan2(*(q-p)[::-1])])
    asphalt = sh.union_all(roads).buffer(1.2).buffer(-1.2).simplify(.075)
    tris = sh.constrained_delaunay_triangles(asphalt)
    paving = sh.get_coordinates(tris).reshape(-1,4,2)[:,:3,:]
    for poly in sh.get_parts(asphalt):
        for edge in [poly.exterior,*poly.interiors]:
            kerbs.append(list(edge.coords))
            if edge.length<40: continue
            path = LineString(edge.coords)
            for u in np.arange(1.,edge.length,5.75):
                p,q = (np.array(path.interpolate(t).coords[0]) for t in (u-.1,u+.1))
                tang = (q-p)/np.linalg.norm(q-p)
                perp = np.array([-tang[1],tang[0]])
                pos = (p+q)*.5
                if asphalt.contains(Point(pos+.35*perp)): perp *= -1
                x,y = pos + .59*perp
                if max(abs(x),abs(y))>250: continue
                if rng.random() < .20 and not (-86<x<45 and -102<y<-27) and \
                        not (-165<x<-66 and 82<y<154) and math.hypot(x,y)>36:
                    lights.append([x,y,math.atan2(*(-perp)[::-1])])
                elif math.hypot(x,y)<36 or rng.random() < .19:
                    bollards.append([x,y,math.atan2(*tang[::-1])])
    houses,trees,rocks = [], [], []
    busy = asphalt.buffer(2.9).union(Point(0,0).buffer(35)).union(Point(-115,124).buffer(18))
    # Fixed seed and spatial exclusion against actual roads, including services.
    footprints = []
    sh.prepare(busy)
    for _ in range(2300):
        x,y = rng.uniform(-410,340),rng.uniform(-275,360)
        if math.hypot(x,y)<57 or sh.contains_xy(busy,x,y): continue
        w = rng.uniform(7.,13.)
        r = w*.76+1.4
        if sh.intersects(busy,Point(x,y).buffer(r,quad_segs=4)): continue
        if any((x-u)**2+(y-v)**2<(r+s)**2 for u,v,s in footprints): continue
        footprints.append((x,y,r))
        houses.append([x,y,w,rng.choice((-.82,.73,.1,-.12)),rng.choice((1,1,2,2,3))])
    busy = busy.union(sh.union_all([Point(x,y).buffer(r) for x,y,r in footprints]))
    sh.prepare(busy)
    for _ in range(6700):
        x,y = rng.uniform(-310,260),rng.uniform(-190,300)
        if sh.contains_xy(busy,x,y) or (-104<x<20 and -125<y<-18): continue
        if rng.random()<.6:
            trees.append([x,y,rng.uniform(2.6,8.3)])
        else:
            rocks.append([x,y,rng.uniform(.3,2.1)])
    counts = [len(o) for o in [paving,kerbs,houses,trees,rocks,lights,bollards]]
    print('Town parts',counts)
    return dict(paving=paving, dashes=dashed, houses=houses, trees=trees,
                rocks=rocks, lights=lights, bollards=bollards,
                kerbs=np.vstack([np.vstack((pts,[[np.nan]*2])) for pts in kerbs]))


if __name__ == '__main__':
    work = Path(sys.argv[1])
    work.mkdir(exist_ok=True,parents=True)
    data = motion()
    data.update(geometry())
    data['digest'] = sha256((SOURCE/'routes.json').read_bytes()).hexdigest()
    np.savez_compressed(work/'town.npz',**data)
