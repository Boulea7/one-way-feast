"""Two self-contained emissive atlas layers from the plus and control station lists."""
from pathlib import Path
from argparse import ArgumentParser
import csv
import math
import numpy as np
import skia as sk

ROOT = Path(__file__).resolve().parents[2]/"data"
W, H = 8192, 4096


def read(f):
    with (ROOT/f).open(encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def make(which, out):
    stores = {r["id"]: r for f in ("stores.csv","updates/extra.csv") for r in read(f)}
    path = read(f"{which}/both.csv")
    assert len(path)==len(stores) and {r["id"] for r in path}==set(stores)
    points = [stores[r["id"]] for r in path]
    phi,lam = np.radians(np.array([[float(p["lat"]),float(p["lon"])] for p in points])).T
    xyz = np.column_stack((np.cos(phi)*np.cos(lam), np.cos(phi)*np.sin(lam), np.sin(phi)))
    # Normalized linear interpolation samples exactly on each minor great-circle arc.
    steps = np.maximum(1, np.ceil(np.linalg.norm(np.diff(xyz,axis=0),axis=1)*440).astype(int))
    assert steps.max()<520
    segments = np.repeat(np.arange(len(steps)), steps)
    t = (np.arange(len(segments)) - (np.cumsum(steps)-steps)[segments])/steps[segments]
    p = xyz[segments] + (xyz[segments+1]-xyz[segments])*t[:,None]
    x,y,z = np.vstack((p,xyz[-1:])).T
    xx = np.unwrap(np.arctan2(y,x))*W/math.tau + W/2
    yy = H/2-np.arctan2(z,np.hypot(x,y))*H/math.pi
    track = sk.Path()
    track.addPoly(list(zip(xx,yy)),False)
    surface = sk.Surface(W,H)
    canvas = surface.getCanvas()
    canvas.clear(0xff000000)
    color = 0xfffc974d if which=="updates" else 0xff6ffcea
    for index in range(math.floor(xx.min()/W),1+math.floor(xx.max()/W)):
        canvas.save()
        canvas.translate(-index*W,0)
        paint = sk.Paint(AntiAlias=True,Color=color,Style=sk.Paint.kStroke_Style,StrokeWidth=1.75)
        canvas.drawPath(track,paint)
        canvas.restore()
    locs = np.column_stack((W/2 + lam*W/math.tau, H/2 - phi*H/math.pi))
    for brand,c in (("kfc",0xffff7849),("mcd",0xffffdc95)):
        stamps=[sk.Point(float(x),float(y)) for (x,y),p in zip(locs,points) if p["brand"]==brand]
        ink = sk.Paint(AntiAlias=True,Color=c,StrokeWidth=4.35,StrokeCap=sk.Paint.kRound_Cap)
        canvas.drawPoints(sk.Canvas.kPoints_PointMode,stamps,ink)
    surface.makeImageSnapshot().save(str(out),sk.kPNG)
    print(out, len(points),len(xx),flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    folder=cli.parse_args().folder
    folder.mkdir(parents=True,exist_ok=True)
    make("updates",folder/"fixed.png")
    make("records/control",folder/"free.png")
