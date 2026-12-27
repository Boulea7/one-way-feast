"""Geometry, edit timing and a projection oracle. No dependency on Blender."""
from math import cos, isfinite, radians, sin, tau
from decimal import Decimal, ROUND_CEILING
import json
from pathlib import Path

FPS, LAST = 24, 192
BRANDS = ("kfc", "mcd", "both")
X = (-3.88, 0., 3.88)
Z = 2.63
PLATE = (-1.083, 1.065)  # ordinate and depth on the front of each gauge
PRINT = (1.51, .382)
PERCENT = .178          # one percentage point on the magnified differential
APERTURE = (.51, .60)   # starting distances of lower and upper faces from centre
TOOTH = .30 * tau / 16
PREVIEW = (.87, .96, .84)
LOWER = (55, 67, 79)
UPPER = (97, 109, 121)
CUES = {
    1: "One red seal",
    19: "Lower racks engage",
    55: "K • lower detent",
    67: "M • lower detent",
    79: "Both • lower detent",
    97: "K • upper detent",
    109: "M • upper detent",
    121: "Both • upper detent",
    133: "Three slivers of light",
    192: "To the breakfast clock",
}


def checked(values):
    if len(values) != 3 or any(not isfinite(v) or not 0 < v < 1 for v in values):
        raise ValueError("Supply three positive percentage values below 1 in K, M, both order.")
    return tuple(values)


def certificate(path):
    """Match the outward rounding and denominator used by tools/export_trips.py."""
    records = json.loads(Path(path).read_text(encoding="utf-8"))
    result = []
    for key in BRANDS:
        item = records[key]
        lo, hi = (Decimal(item[k]) for k in ("lower_km", "route_ceiling_km"))
        if not 0 < lo < hi:
            raise ValueError(f"Bad interval for {key}")
        pct = (100*(hi-lo)/lo).quantize(Decimal(".01"), rounding=ROUND_CEILING)
        if pct != Decimal(item["gap_ceiling_pct"]):
            raise ValueError(f"Outward rounding disagrees with certificate for {key}")
        result.append(float(pct))
    return checked(result)


def travel(f, i, side, gap):
    """Signed jaw coordinate and matched pinion angle. No motion past a limit."""
    end = (LOWER if side < 0 else UPPER)[i]
    duration = 36 if side < 0 else 28
    t = min(1., max(0., 1+(f-end)/duration))
    # Coarse feed to a dwell, then a slow final approach.
    def ease(u):
        u = min(1., max(0., u))
        return u*u*(3-2*u)
    feed = .78*ease(t/.68) + .22*ease((t-.63)/.37)
    start = APERTURE[side > 0]
    run = feed*(start-gap*PERCENT/2)
    # Upper rack on left side of RH wheel, lower rack on right side of LH wheel.
    return side*(start-run), run/.30


def camera(f):
    """One circular travel past the gauges, easing back onto the normal for the read."""
    keys = (
        # frame, x, height offset, azimuth, elevation, width, lens, focus x, stop
        (-12, -4.10,  .20, -54, 22,  3.93, 64, -4.06, .18),
        (1,   -3.63, -.05, -42, 18,  5.36, 62, -3.86, .235),
        (15,  -2.39, -.21, -27, 13,  8.85, 59, -3.66, .24),
        (34,   -.29, -.39,  -8,  8, 12.65, 55, -1.97, .265),
        (49,    .23, -.43,  10,  5, 13.64, 54,   .04, .287),
        (72,    .79, -.39,  29,  2, 12.99, 54,  2.32, .29),
        (84,    .72, -.36,  27,  1, 12.89, 58,  1.71, .32),
        (106,   .16, -.32,   9,  3, 13.12, 62,   .22, .34),
        (126,   .01, -.31, 1.5,  5, 13.00, 65,     0, .35),
        (157,     0, -.35,   0,  5, 12.68, 67,     0, .33),
        (207,     0, -.40,   0,  3, 12.03, 70,     0, .31),
    )
    i = next(j for j in range(len(keys)-1) if f <= keys[j+1][0])
    span = keys[i+1][0]-keys[i][0]
    t = (f-keys[i][0])/span

    def interp(k):
        def slope(j):
            return (keys[j+1][k]-keys[j][k])/(keys[j+1][0]-keys[j][0])

        def tangent(j):
            if j == 0 or j == len(keys)-1:
                return 0.
            a, b = slope(j-1), slope(j)
            return 2*a*b/(a+b) if a*b > 0 else 0.
        return (keys[i][k] + span*(t*t*(3-2*t)*slope(i)
                + t*(1-t)*((1-t)*tangent(i) - t*tangent(i+1))))

    x, z, az, el, width, lens, fx, stop = map(interp, range(1, 9))
    a, e = radians(az), radians(el)
    right = (cos(a), sin(a), 0.)
    up = (-sin(a)*sin(e), cos(a)*sin(e), cos(e))
    axis = (sin(a)*cos(e), -cos(a)*cos(e), sin(e))
    loc = tuple(v + width*lens/36*u for v, u in zip((x, -.32, Z+z), axis))
    focus = sum((v-w)*u for v, w, u in zip(loc, (fx, -.42, Z), axis))
    return loc, axis, lens, focus, stop, right, up


def project(f, point):
    loc, axis, lens, _, _, right, up = camera(f)
    def dot(direction):
        return sum((q-p)*u for q, p, u in zip(point, loc, direction))
    pixels = -3840*lens/36/dot(axis)
    return [round(1920+pixels*dot(right), 3), round(1080-pixels*dot(up), 3)]


def anchors(f, gaps):
    plates = {}
    for i, key in enumerate(BRANDS):
        def xy(dx, dy):
            return project(f, (X[i]+dx, -PLATE[1], Z+PLATE[0]+dy))
        quad = [xy(s*PRINT[0]/2, t*PRINT[1]/2) for s, t in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        jaws = [project(f, (X[i], -.445, Z+travel(f, i, s, gaps[i])[0])) for s in (1, -1)]
        plates[key] = dict(xy=xy(0, 0), quad=quad, jaws=jaws, read_from=UPPER[i])
    return dict(f=f, plates=plates)


def labels(gaps):
    return dict(width=3840, height=2160, origin="top-left", fps=FPS, read_from=121,
                gaps=dict(zip(BRANDS, gaps)), unit="percent of certified lower bound",
                frames=[anchors(f, gaps) for f in range(1, LAST+1)])


def drum(f, i):
    """Rotate the name slug out of the aperture as the top rack reaches its stop."""
    t = min(1., max(0., 1+(f-UPPER[i])/12))
    return t*t*(3-2*t)*tau/4


if __name__ == "__main__":
    for i, gap in enumerate(PREVIEW):
        span = [travel(f, i, 1, gap)[0]-travel(f, i, -1, gap)[0] for f in range(1, LAST+1)]
        assert all(a >= b > 0 for a, b in zip(span, span[1:]))
        assert abs(span[-1]-gap*PERCENT) < 1e-9
        assert span[UPPER[i]-2] > span[-1] == span[UPPER[i]-1]
    for frame in labels(PREVIEW)["frames"]:
        for key, plate in frame["plates"].items():
            if frame["f"] >= plate["read_from"]:
                assert all(120 < u < 3720 and 1100 < v < 1720 for u, v in plate["quad"])
            if frame["f"] >= 34 or key == "kfc":
                assert all(80 < u < 3760 and 150 < v < 1700 for u, v in plate["jaws"])
    print("192-frame motion, safe areas and outward gap scaling passed")
