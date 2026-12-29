"""Metre axes at Satara. The reference line is the two-stop great circle."""
import csv
import json
from math import atan2, cos, hypot, radians, sin, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT/'sources/field/dec_satara'
IDS = ('k-f3ca6c8666228', 'add-596af33db984c')
R = 6371008.8


def stop_numbers(stops=ROOT/'data/fieldcheck/stops.csv'):
    """Use the current publication's actual joint order for compositing."""
    with stops.open(newline='', encoding='utf-8-sig') as stream:
        tab = {r['id']: int(r['both_seq']) for r in csv.DictReader(stream) if r['id'] in IDS}
    numbers = [tab[key] for key in IDS]
    if numbers[0]+1 != numbers[1]:
        raise ValueError('The film requires consecutive KFC and McDonald’s visits')
    return numbers


def plan(stops=ROOT/'data/fieldcheck/stops.csv'):
    with stops.open(newline='', encoding='utf-8-sig') as stream:
        tab = {r['id']: r for r in csv.DictReader(stream) if r['id'] in IDS}
    k, m = (tab[key] for key in IDS)
    a, b = (radians(float(row['lat'])) for row in (k, m))
    la, lb = (radians(float(row['lon'])) for row in (k, m))
    u = sin(.5*(b-a))**2 + cos(a)*cos(b)*sin(.5*(lb-la))**2
    length = 2*R*atan2(sqrt(u), sqrt(1-u))
    assert abs(length - 45.048158390) < .000001
    # Local tangent plane. X points from the KFC reference towards McDonald's.
    e, n = (lb-la)*cos((a+b)/2), b-a
    f = R/hypot(e, n)

    def xy(p):
        lon, lat = map(radians, p)
        dx = (lon-.5*(la+lb))*cos(.5*(a+b))
        dy = lat-.5*(a+b)
        return (dx*e+dy*n)*f, (dy*e-dx*n)*f

    ways = {f['id']: f for f in json.loads((STUDY/'places.geojson').read_text())['features']}
    roads = []
    for key in ('w211854787', 'w211854786'):
        way = ways[key]
        tags = way['properties']
        assert (tags['ref'], tags['ref:old'], tags['oneway'], tags['lanes']) == ('NH48', 'NH4', 'yes', '2')
        line = [xy(p) for p in way['geometry']['coordinates']]
        (x, y), (X, Y) = next((p, q) for p, q in zip(line, line[1:]) if p[0]*q[0] < 0)
        assert min(abs(x), abs(X)) > 200
        slope = (Y-y)/(X-x)
        roads.append(dict(way=key, angle=atan2(Y-y, X-x), at=y-slope*x,
                          sign=1 if X > x else -1))
    assert [q['sign'] for q in roads] == [1, -1]
    return dict(length=length, roads=roads, ids=IDS,
                pins=[xy((float(row['lon']), float(row['lat']))) for row in (k, m)])


if __name__ == '__main__':
    print(json.dumps(plan(), indent=2))
