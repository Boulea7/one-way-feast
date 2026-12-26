"""Conservative axis-aligned bounds of a flippable tile."""
from itertools import combinations
from math import cos, sin
from motion import pose


def bounds(p):
    c, s = abs(cos(p[3])), abs(sin(p[3]))
    return (.53*c+.21*s,.54,.53*s+.21*c)


def review(states):
    worst = {}
    for n in range(1,4):
        for quarter in range(20*4,84*4+1):
            frame = 192*n+quarter/4
            poses = {k:pose(states,k,frame) for k in "ABCDEFGH"}
            for a,b in combinations(poses,2):
                p,q = poses[a],poses[b]
                gap = [abs(x-y)-d-e for x,y,d,e in zip(p,q,bounds(p),bounds(q))]
                amount = max(gap)
                if amount < .036:
                    ident = (n,a,b)
                    worst[ident] = min(worst.get(ident,(1,)),(amount,frame,gap))
    return worst
