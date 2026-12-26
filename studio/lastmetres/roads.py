"""Clip only the background roads. Never clip a component or its cut edge."""
import gzip
import json
from cmath import exp
from math import cos, radians, sqrt
from pathlib import Path

root = Path(__file__).resolve().parents[2] / "data"
roads = root / "iceland-roads"
stations = json.loads((root / "iceland.json").read_text())["nodes"]
data = json.loads((roads / "routes.json").read_text())
with gzip.open(roads / "osm.json.gz") as stream:
    ways = {w: xy for w, _, xy, tags in json.load(stream)["roads"]}

# Each index is read from the input station list in its published order.
assert [stations[i] for i in (1, 3, 6)] == [
    "k-12ed8a600307c", "k-7f62266c550a0", "k-cf93441cc0238"]
# Angle, centre in local east/north metres, scene units/metre and selected context.
views = {
    "B": (.12, 24 - 6j, .050, [107649900, 168992932, 744113847, 744113848]),
    "D": (-.34, -13 + 10j, .096, [26779116, 220935405, 1486474922]),
    "G": (.22, -21 + 20j, .102, [26529198, 136724136, 27439830, 27439831]),
}


def clip(p, q, radius=4.25):
    d = q - p
    t = -(p * d.conjugate()).real / abs(d)**2
    delta = radius**2 - abs(p + t*d)**2
    if delta <= 0:
        return
    a = sqrt(delta) / abs(d)
    i, j = max(0, t-a), min(1, t+a)
    if i < j:
        return p+i*d, p+j*d


class Plate:
    def __init__(self, letter):
        angle, centre, scale, ids = views[letter]
        bridge = data["bridges"][letter]
        lon, lat = bridge["xy"][0]

        def pos(point):
            p = complex((point[0]-lon)*cos(radians(lat)), point[1]-lat)*111195.08
            return (p - centre)*scale*exp(1j*angle)

        self.letter = letter
        self.store, self.street, self.near = [pos(data["stops"][letter][i])
                                             for i in ("store", "street", "near")]
        self.cut = tuple(map(pos, bridge["xy"]))
        self.links = [tuple(map(pos, xy)) for xy in bridge["links"]]
        nodes = set(sum(self.links, ()))
        assert self.near in nodes and self.cut[0] not in nodes and self.cut[1] in nodes
        assert len(nodes) == bridge["size"] and max(map(abs, nodes)) < 4.22
        self.roads = []
        for way in ids:
            parts = list(map(pos, ways[way]))
            for p, q in zip(parts, parts[1:]):
                if p in nodes or q in nodes:
                    continue
                segment = clip(p, q)
                if segment:
                    self.roads.append(segment)
            if way == 220935405:
                self.drive = parts[-3:]
        if letter == "D":
            assert self.drive[-1] == self.cut[0] and self.cut[1] == self.near
            self.drive.append(self.near)
