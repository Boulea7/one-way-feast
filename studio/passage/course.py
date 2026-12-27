"""Index the three voyages by path distance; derive every animation cue from the CSVs."""
import bisect
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from math import cos, pi, radians, sin
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EDITION = ROOT / "data/revised"
R = 3.16
EARTH = 6371.0088
CHAPTERS = {"kfc": (1, 336), "mcd": (337, 672), "both": (673, 1056)}


def smooth(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)


def mix(a, b, t):
    return a + (b - a) * t


def interpolate(t, keys):
    for (x, a), (y, b) in zip(keys, keys[1:]):
        if t <= y:
            return mix(a, b, smooth((t-x)/(y-x)))
    return keys[-1][1]


def direction(lat, lon):
    a, b = radians(lat), radians(lon)
    return np.array((cos(a)*sin(b), -cos(a)*cos(b), sin(a)))


def unit(a):
    return a / np.maximum(1e-15, np.linalg.norm(a, axis=-1, keepdims=True))


def positions(u, v, rad, t):
    """A lifted thread. Endpoints stay on the sphere, regardless of the span."""
    p = unit(u*np.sin(rad*(1-t))+v*np.sin(rad*t))
    h = R + .011 + .29 * R * rad * (4*t*(1-t))
    return p * h


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        yield from csv.DictReader(file)


def registry():
    retired = {r["id"] for r in rows(EDITION / "remove.csv")}
    sources = ("stores.csv", "updates/extra.csv", "records/extra.csv")
    sites = {r["id"]:r for name in sources for r in rows(ROOT/"data"/name) if r["id"] not in retired}
    for p in rows(EDITION/"extra.csv"):
        if p["id"] in sites:
            raise ValueError("Duplicate ID after correction")
        sites[p["id"]] = p
    return sites


@dataclass
class Plan:
    which: str
    series: list
    digest: str

    def __post_init__(self):
        self.start, self.end = CHAPTERS[self.which]
        self.arc = np.array([float(p["leg_km"]) for p in self.series])
        self.d = np.array([float(p["total_km"]) for p in self.series])
        self.u = np.array([direction(float(p["lat"]), float(p["lon"])) for p in self.series])
        self.b = np.array([int(p["brand"]=="kfc") for p in self.series])
        self.changes = np.r_[0, np.cumsum(self.b[1:] != self.b[:-1])]
        self.ahead = np.flatnonzero(self.arc>1000)[0]
        self.longest = int(np.argmax(self.arc))
        self.first, self.last, self.maximum = self.series[0], self.series[-1], self.d[-1]
        self.ticks, self.spans = self.schedule()

    def schedule(self):
        # A slow look at Hawaii, one continuous offshore flight, and a time-lapse
        # of the rest of the sequence. No estimates from the number of points.
        first = int(self.ahead)
        a, b = self.d[first-1], self.d[first]
        if self.which == "kfc":
            ticks = [(1,0), (12,0), (44,a), (120,b), (258,.952*self.maximum), (301,self.maximum)]
            spans = {"depart":(1,44), "pacific":(45,120), "spin":(121,258), "arrive":(259,336)}
        elif self.which == "mcd":
            j = self.longest
            assert j>first and self.series[j-1]["country"]=="BR" and self.series[j]["country"]=="ZA"
            ticks = [(1,0), (7,0), (32,a), (88,b), (216,self.d[j-1]), (276,self.d[j]),
                     (311,self.maximum)]
            spans = {"depart":(1,32), "pacific":(33,88), "spin":(89,216),
                     "atlantic": (217,276), "arrive":(277,336)}
        else:
            ticks = [(1,0), (10,0), (60,a), (131,b), (301,.917*self.maximum), (342,self.maximum)]
            spans = {"depart":(1,60), "pacific":(61,131), "spin":(132,301), "arrive":(302,384)}
        # Vary speed for each map view, while never moving backwards.
        motion = []
        for j, ((f0,lo),(f1,hi)) in enumerate(zip(ticks,ticks[1:])):
            for f in range(f0, f1):
                t = (f-f0)/(f1-f0)
                if a==lo and b==hi or self.which == "mcd" and f0==216:
                    rate = .66*t+.34*smooth(t)
                elif j+2==len(ticks):
                    rate = (2-t)*t
                else:
                    rate = .37*t+.63*smooth(t)
                motion.append(mix(float(lo),float(hi),rate))
        motion.extend([float(self.maximum)]*(self.end-self.start+1-len(motion)))
        assert len(motion)==self.end-self.start+1 and min(np.diff(motion))>=0
        return motion, spans

    def shot(self, f):
        for name, (lo,hi) in self.spans.items():
            if lo<=f<=hi:
                return name,(f-lo)/(hi-lo)
        raise ValueError(f)

    def sample(self, f):
        dist = self.ticks[f-1]
        i = min(len(self.series)-1, bisect.bisect_right(self.d,dist))
        reached = i-int(dist<self.maximum)
        t = min(1,max(0,(dist-self.d[i-1])/self.arc[i])) if self.arc[i] else 1
        step = self.arc[i]/EARTH
        if step==0:
            return self.u[i]*(R+.011),i,reached,t
        return positions(self.u[i-1],self.u[i],step,t),i,reached,t

    def strips(self):
        # Oversample each long arc for a maximum angular step of .44 degrees.
        # The exact same-coordinate pair has two visits and zero drawable length.
        n = np.ceil(self.arc/(EARTH*pi/410)).astype(np.int64)
        edge = np.repeat(np.arange(len(n)),n)
        order = np.arange(len(edge)) - np.repeat(np.cumsum(n)-n,n)
        t = (order[:,None]+np.array([0.,1.]))/n[edge,None]
        rad = self.arc[edge,None,None]/EARTH
        p = positions(self.u[edge-1,None],self.u[edge,None],rad,t[:,:,None])
        values = self.d[edge-1,None]*(1-t)+self.d[edge,None]*t
        return edge,p,values

    def digest_data(self):
        for f in range(1,len(self.ticks)+1):
            q,i,j,t = self.sample(f)
            name, part = self.shot(f)
            yield dict(frame=self.start+f-1,local=f,route=self.which,shot=name,phase=round(part,6),
                       total=len(self.d),seq=int(j)+1,leg=int(i)+1,progress=round(float(t),6),
                       id=self.series[j]["id"],brand=self.series[j]["brand"],
                       changes=int(self.changes[j]),distance_km=round(self.ticks[f-1],6))

    def describe(self):
        def point(i):
            return {k:self.series[i][k] for k in ("id","seq","brand","lat","lon","city","country","name","address")}
        return dict(first=point(0),last=point(-1),route_sha256=self.digest,stops=len(self.series),
                    distance_km=float(self.maximum),switches=int(self.changes[-1]),
                    first_jump=[point(self.ahead-1),point(self.ahead),float(self.arc[self.ahead])],
                    longest=[point(self.longest-1),point(self.longest),float(self.arc[self.longest])])


def voyages():
    all_points = registry()
    proof = json.loads((EDITION/"bounds.json").read_text())
    for name in CHAPTERS:
        path = EDITION/(name+".csv")
        digest = sha256(path.read_bytes()).hexdigest()
        assert proof[name]["route_sha256"]==digest
        order = [all_points[r["id"]]|r for r in rows(path)]
        assert len(order)==proof[name]["n"]==len({q["id"] for q in order})
        assert all(name in ("both",q["brand"]) for q in order)
        yield Plan(name, order, digest)


def check(plan):
    edges, strips, travel = plan.strips()
    assert np.allclose(strips[1:,0],strips[:-1,1])
    assert np.allclose(travel[1:,0],travel[:-1,1])
    assert len(set(edges))==np.count_nonzero(plan.arc>0)
    assert travel[0,0]==0 and travel[-1,-1]==plan.maximum
    assert np.allclose(np.linalg.norm(plan.u,axis=-1),1.)
    track = list(plan.digest_data())
    assert track[0]["seq"]==1 and track[-1]["seq"]==len(plan.series)
    assert all(a["seq"]<=b["seq"] for a,b in zip(track,track[1:]))
    for key in ("pacific","atlantic"):
        if key in plan.spans:
            a,b = plan.spans[key]
            assert plan.sample(a)[1]==plan.sample(b-1)[1]
    return len(edges)


def manifest(plans):
    """A shared time reference for the animation, the edit and the sound department."""
    descriptions, frames = {}, []
    for plan in plans:
        descriptions[plan.which] = plan.describe()
        frames.extend(plan.digest_data())
    assert tuple(descriptions) == tuple(CHAPTERS)
    assert [item["frame"] for item in frames] == list(range(1,1057))
    return json.dumps(dict(routes=descriptions,frames=frames), ensure_ascii=False,
                      separators=(",",":"))+"\n"


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", type=Path, help="Frame index for the 44 s flight")
    cli.add_argument("--verify", type=Path, help="Compare the saved Blender index")
    args = cli.parse_args()
    plans = list(voyages())
    for voyage in plans:
        print(voyage.which, check(voyage), "strokes", len(voyage.ticks), "frames", voyage.digest[:12])
    if args.write or args.verify:
        data = manifest(plans)
        if args.verify and args.verify.read_text(encoding="utf8") != data:
            raise ValueError("Animation index and course no longer match")
        if args.write:
            args.write.parent.mkdir(parents=True, exist_ok=True)
            args.write.write_text(data, encoding="utf8")
