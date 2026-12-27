"""Kinematics in local 24 fps frames. Positive web feed points toward the lens."""
from math import cos, pi, radians, sin

FPS = 24
LAST = 240
HITS = (25, 73)
PAPER = .016
WIDTH = 6.4
PITCH = WIDTH / 16
DIE_X = 1.4
PAD = .116
ROLLER = .278
GUIDE_Z = 4.68

CUES = {
    1: "Till bell",
    10: "Paper register",
    18: "Red die cocked",
    25: "Square hits",
    33: "Red carriage returns",
    48: "Red latch",
    61: "Amber release",
    73: "Round hits",
    81: "Gold carriage returns",
    90: "Counter turns",
    95: "One more stop",
    101: "Zero metres",
    150: "Paper advance",
    166: "Roller clutch",
    190: "Table run",
    240: "To Wrocław",
}


def smooth(x, a, b):
    t = min(1., max(0., (x-a)/(b-a)))
    return t*t*(3-2*t)


def spline(t, points):
    """Time-aware cubic Hermite interpolation with horizontal tangents at reversals."""
    if t <= points[0][0]:
        return points[0][1:]
    if t >= points[-1][0]:
        return points[-1][1:]
    i = next(i for i in range(len(points)-1) if t <= points[i+1][0])
    span = points[i+1][0] - points[i][0]
    u = (t-points[i][0])/span
    weight = u*u*(3-2*u)
    result = []
    for j in range(1, len(points[i])):
        def slope(k):
            return (points[k+1][j] - points[k][j])/(points[k+1][0] - points[k][0])

        def tangent(k):
            if not 0 < k < len(points)-1:
                return 0
            left, right = slope(k-1), slope(k)
            return 2*left*right/(left+right) if left*right > 0 else 0
        delta = u*(1-u)*span*((1-u)*tangent(i) - u*tangent(i+1))
        result.append(points[i][j]*(1-weight) + points[i+1][j]*weight + delta)
    return result


def feed(f):
    return spline(f, [(-3, -.91), (4, -.34), (10, 0.), (143, 0.),
                      (155, .22), (161, .22), (172, 1.23), (181, 3.1),
                      (198, 10.55), (212, 18.72), (240, 34.96), (300, 69.76)])[0]


def stroke(f, side):
    """The rubber foot compresses against the platen for three frames, then rebounds."""
    dt = f - (HITS[0] if side < 0 else HITS[1])
    lift = spline(dt, [(-78, .21), (-28, .36 if side > 0 else .31),
                       (-20, .84 if side > 0 else .34), (-8, 1.12), (-5, .995),
                       (-3, .757), (-1, .29), (0, -.064), (1, -.059),
                       (2, -.028), (3, .195), (7, 1.04), (10, 1.25),
                       (14, 1.12), (20, 1.16), (25, 1.12), (130, 1.12)])[0]
    outward = spline(dt, [(5, 0), (10, .47), (16, 2.54),
                          (22, 3.33), (25, 3.275), (28, 3.296)])[0]
    depth = PAD + min(0, lift)
    return side * (DIE_X + outward), PAPER + PAD + lift, depth


def counter(f, side):
    dt = f - (95 if side < 0 else 101)
    return radians(spline(dt, [(-10, 0), (-8, -3), (-6, 1), (-3, 47),
                               (0, 92.5), (2, 89), (5, 90)])[0])


# Frame, target XYZ, azimuth, elevation, width on target plane, lens,
# focal subject XYZ and f-stop at set scale.
SHOTS = [
    (-7, -.22, -.24, 1.78, -29, 13, 6.60, 60, -1.45, -.68, 1.99, .100),
    (1, -.27, -.21, 1.60, -19, 12, 7.06, 62, -1.45, -.57, 2.33, .134),
    (12, -.53, -.20, 2.05, -16, 13, 6.54, 68, -1.45, -.54, 2.55, .155),
    (17, -.78, -.18, 2.40, -15, 15, 6.51, 70, -1.34, -.80, 2.33, .137),
    (22, -.98, -.32, 1.93, -14, 17, 6.34, 72, -1.41, -1.02, 1.29, .146),
    (25, -1.03, -.44, 1.23, -12, 19, 6.04, 72, -1.44, -1.10, .64, .158),
    (29, -1.12, -.55, .83, -10, 23, 5.25, 72, -1.42, -.79, .39, .198),
    (37, -1.33, -.28, .12, -6, 35, 4.35, 69, -1.40, -.15, .02, .248),
    (43, -1.25, -.22, .15, -3, 42, 4.28, 62, -1.37, -.17, .02, .269),
    (49, -.56, -.24, .45, 4, 38, 5.17, 56, -.79, -.20, .24, .199),
    (57, .84, -.28, 2.13, 14, 19, 6.48, 60, 1.36, -.84, 2.18, .164),
    (64, 1.21, -.12, 2.39, 19, 15, 6.45, 69, 1.40, -.847, 2.825, .185),
    (68, 1.27, -.25, 2.25, 19, 16, 6.37, 70, 1.40, -.93, 1.75, .142),
    (73, 1.18, -.35, 1.24, 16, 20, 6.21, 68, 1.4, -1.15, .71, .177),
    (77, 1.09, -.46, .87, 13, 23, 5.9, 65, 1.4, -.72, .40, .205),
    (84, .79, -.24, .26, 8, 32, 6.45, 61, 1.39, -.21, .02, .265),
    (89, .28, .38, .57, 5, 35, 8.59, 59, .61, .06, .05, .31),
    (96, .06, .67, .95, 3, 37, 10.35, 60, .31, 1.01, .91, .49),
    (111, 0, .68, .96, .5, 39, 10.37, 62, 0., .83, .53, .52),
    (130, -.08, .62, .98, -3, 38, 10.18, 66, 0., .75, .51, .58),
    (141, -.14, .61, .96, -5, 37, 10.55, 62, 0., .66, .48, .52),
    (156, -.08, .32, 1.01, -8, 35, 11.89, 49, 0., .56, .34, .22),
    (168, .02, -.19, 1.65, -8, 29, 15.36, 46, 0., .14, .44, .128),
    (180, .06, -1.88, .85, -6, 31, 14.28, 45, 0., -2.42, .06, .119),
    (193, 0., -6.14, .10, -5, 37, 11.69, 44, 0., -7.12, .016, .108),
    (210, 0., -15.06, .016, -4, 35, 9.76, 42, 0., -16.25, .016, .157),
    (228, 0., -21.36, .016, 1, 28, 10.05, 42, 0., -21.36, .016, .177),
    (240, 0., -24.64, .016, 5, 25, 10.16, 42, 0., -24.64, .016, .169),
    (268, 0., -31.96, .016, 10, 19, 10.42, 42, 0., -31.96, .016, .155),
]


def camera(f):
    x, y, z, az, el, width, lens, fx, fy, fz, stop = spline(f, SHOTS)
    # A compact mechanical recoil at each contact, measured in hundredths of a unit.
    for event in HITS:
        shock = spline(f-event, [(-1, 0), (0, -.035), (2, .013), (4, -.002), (6, 0)])[0]
        z += shock
    az, el = radians(az), radians(el)
    axis = (sin(az)*cos(el), -cos(az)*cos(el), sin(el))
    pos = tuple(q + lens*width/36*u for q, u in zip((x, y, z), axis))
    focus = sum((q-p)*u for q, p, u in zip(pos, (fx, fy, fz), axis))
    return pos, axis, lens, focus, stop
