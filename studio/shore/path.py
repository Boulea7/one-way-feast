"""Optical layout and the path of the car on the paper road, in metres."""
from math import sin, cos, pi, atan2, degrees, radians, tan, floor, sqrt, hypot

FPS = 24
WIDTH = 8.0
LANE = -1.78
AXLE = 1.31
SEA = -10.5
# Car advances 8.9 m/s measured at the rear axle, slowing on the tight bend.
LENGTH = 0.375
WAKE = 116

def clamp(v):
    return max(0., min(1., v))


def blend(t):
    t = clamp(t)
    return t*t*(3-2*t)


def curve(f, rows):
    """Shape preserving cubic with one-sided end derivatives."""
    xs, ys = zip(*rows)
    if f <= xs[0]: return ys[0]
    if f >= xs[-1]: return ys[-1]
    j = next(i for i, x in enumerate(xs) if x > f)-1
    def sec(i):
        return (ys[i+1]-ys[i])/(xs[i+1]-xs[i])
    def slope(i):
        if not i: return sec(i)
        if i == len(xs)-1: return sec(i-1)
        a, b = sec(i-1), sec(i)
        if a*b <= 0: return 0
        return 2*a*b/(a+b)
    h = xs[j+1]-xs[j]
    t = (f-xs[j])/h
    return (ys[j]+(ys[j+1]-ys[j])*blend(t)
            + h*t*(1-t)*((1-t)*slope(j)-t*slope(j+1)))


def heading(s):
    return radians(-15*blend((s-3)/21) + 64*blend((s-30)/40)
                   - 58*blend((s-73)/43) + 53*blend((s-112)/54))


def curvature(s):
    return (heading(s+.005)-heading(s-.005))*100


def move(p, a, u, v, w=0.):
    return p[0]+u*cos(a)-v*sin(a), p[1]+u*sin(a)+v*cos(a), p[2]+w


# Integrate the tangent to arc length. The shoulder uses a normal offset.
STEPS = 48
coords = {}
for direction in (-1, 1):
    xy = (0., 0., 0.)
    for i in range(220*STEPS):
        coords[i*direction] = xy
        xy = move(xy, heading((i+.5)*direction/STEPS), direction/STEPS, 0.)


def road(s, v=0, h=0):
    i = round(s*STEPS)
    return move(coords[i], heading(s), s-i/STEPS, v, h)


def rear_at(f):
    # Integrate distance along the inside or outside of the curve.
    d = (f-1)*LENGTH-AXLE
    # Arc length s - LANE * theta; inverse by Newton's method.
    s = d
    for _ in range(3): s -= (s-LANE*heading(s)-d)/(1-LANE*curvature(s))
    return s


def car(f):
    s = rear_at(f)
    a = heading(s)
    return move(road(s, LANE), a, AXLE, 0.), a, curvature(s)/(1.-LANE*curvature(s))


def camera(f):
    """Frame, lateral and height staging before and after the roof crossing."""
    centre, angle, _ = car(f)
    x, y, z = move(centre, angle,
             curve(f, [(1,-12.6),(24,-10.4),(48,-7.2),(72,-5.25),
                       (93,-4.15),(108,-2.52),(120,-.02),(140,4.8)]),
             curve(f, [(1,1.78),(24,2.85),(49,4.68),(67,4.95),
                       (87,3.91),(106,2.12),(122,-.19),(140,-4.65)]),
             curve(f, [(1,1.18),(47,2.08),(69,1.64),(87,1.94),
                       (112,3.34),(129,4.12),(150,4.42)]))
    p, a, _ = car(120)
    at = move(p, a, -.02, 0., 0.)
    # Camera carries its forward speed past the roof as the road bends away.
    # Blend to the independent crane-to-sea path.
    q = blend((f-98)/39)
    if q:
        distance = curve(f,[(90,-17),(120,0),(154,22),(198,56),
                              (250,97),(288,126)])
        cross = curve(f,[(90,2.5),(120,0),(152,-1.2),(187,-5.1),
                            (243,-5.6),(288,1.3)])
        u, v, _ = move(at, radians(-18), distance, cross)
        x, y = x+q*(u-x), y+q*(v-y)
    if f >= 129:
        z = curve(f,[(129,4.12),(145,4.42),(166,2.56),(187,-2.83),
                     (209,-7.34),(231,-8.89),(255,-9.32),(288,-8.7)])
    aim = move(centre, angle, .31, 0., 1.16)
    p = blend((f-77)/46)
    az = atan2(aim[1]-y, aim[0]-x)
    az *= blend((f-1)/39)
    az += (radians(curve(f, [(72,-48),(119,-29),(154,-28),(193,-23),
                              (224,-24),(247,-21),(288,-12)])) - az)*p
    el = radians(curve(f, [(1,-2.32),(22,-3.02),(48,-5.25),(65,-3.84),
                           (83,-5.95),(101,-12.55),(111,-13.65),(129,-9),
                           (152,-16),(176,-24.5),(196,-13),(212,-5.2),
                           (239,-2.25),(272,1.05),(288,1.4)]))
    roll = curve(f,[(1,0.),(45,-1.3),(80,0),(113,2.3),(147,1.2),
                    (175,-3.9),(218,1.6),(258,-.77),(282,0.)])
    lens = curve(f,[(1,35),(46,39),(68,38),(101,25),(128,23),
                    (170,25),(204,27),(232,30),(268,38),(288,41)])
    focus = curve(f,[(1,12.1),(30,10),(59,7.52),(78,6.48),(94,5.2),
                     (105,3.48),(111,3.07),(123,8.35),(148,27),
                     (173,21),(203,14),(234,11),(269,19),(288,48)])
    fstop = curve(f,[(1,.95),(49,1.27),(84,1.39),(104,1.79),
                     (117,2.15),(144,1.18),(227,.98),(288,1.75)])
    return (x,y,z), az, el, radians(roll), lens, focus, fstop


def project(f, p):
    eye, az, el, roll, lens, *_ = camera(f)
    u, v, w = (b-a for a, b in zip(eye,p))
    across, ahead = u*sin(az)-v*cos(az), u*cos(az)+v*sin(az)
    top = w*cos(el)-ahead*sin(el)
    depth = w*sin(el)+ahead*cos(el)
    if depth <= .01: return -100., -100.
    return (.5+(across*cos(roll)+top*sin(roll))*lens/36/depth,
            .5-(top*cos(roll)-across*sin(roll))*lens/20.25/depth)


if __name__ == '__main__':
    print('frame   road(s), car.x y yaw      cam.x y z yaw el   u v width height   speed')
    for f in [1]+list(range(6,289,6)):
        p, yaw, k = car(f)
        eye, az, el, roll, lens, *_ = camera(f)
        u, v = project(f,move(p,yaw,0,0,1.0))
        bbox = [project(f,move(p,yaw,a,b,c))
                 for a in (-2.,2.) for b in (-.98,.98) for c in (.13,2.02)]
        w, h = (max(i)-min(i) for i in zip(*bbox))
        speed = 24*sqrt(sum((b-a)**2 for a,b in zip(eye,camera(f+1)[0])))
        print(f'{f:3d}   {rear_at(f):5.1f} {p[0]:5.1f} {p[1]:5.1f} {degrees(yaw):4.0f}'
              f'  {eye[0]:6.1f} {eye[1]:5.1f} {eye[2]:5.1f} {degrees(az):5.1f} {degrees(el):5.1f}  '
              + (f'{u:.2f} {v:.2f} {w:.2f} {h:.2f}' if f < 121 else '                   ')
              + f'    {speed:4.1f}')

# A single gull drops into the updraft beyond the rail and leads the camera out.
# World-space keys; y and z are independent of the lens.
FLIGHT = [(1,-9.,-3.,6.8),(78,36.,-1.83,5.65),(100,46.3,-4.36,3.64),
          (119,55.11,-10.97,3.17),(143,65.41,-17.74,2.23),
          (161,77.35,-23.72,.088),(177,90.3,-28.92,-4.4),
          (197,103.84,-34.19,-7.37),(216,117.9,-37.93,-8.68),
          (232,129.6,-41.33,-8.91),(250,144.02,-44.91,-8.17),
          (268,158.72,-44.93,-6.16),(288,173.52,-41.64,-3.14)]
def gull(f):
    return tuple(curve(f,[(r[0],r[i]) for r in FLIGHT]) for i in range(1,4))
