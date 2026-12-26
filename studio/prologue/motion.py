"""Lens, dolly and drop curves in seconds. One beat is twelve frames."""

from math import cos, exp, pi, radians, sin, sqrt

FPS = 24
LAST = 7 * FPS
# Contact time, height above rest, pivot, spin, pitch, roll, lateral drift,
# and conservation of vertical speed on impact.
DROPS = (
    (2.00, 0.16, 0.20, 6, 0, 0, 0.035, 0.12),
    (2.25, 0.44, 0.39, -10, 2, -1, -0.055, 0.13),
    (2.50, 0.75, 0.65, 12, -1, 2, 0.042, 0.12),
    (3.00, 1.08, 1.04, -8, 2, 0, -0.068, 0.11),
    (3.25, 1.37, 1.33, 13, -2, -1, 0.072, 0.10),
    (3.50, 1.71, 1.48, -16, 1, 2, -0.06, 0.12),
    (4.00, 2.11, 1.68, 15, -2, 1, 0.052, 0.14),
)


def ease(t, lo, hi):
    u = min(1, max(0, (t - lo) / (hi - lo)))
    return u * u * (3 - 2 * u)


def curve(t, *keys):
    """Hermite interpolation of (seconds, value, velocity) control points."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (start, a, va), (end, b, vb) in zip(keys, keys[1:]):
        if t < end:
            dt = end - start
            u = (t - start) / dt
            return (
                a + (b - a) * (3 - 2 * u) * u**2
                + dt * u * (1 - u) * ((1 - u) * va - u * vb)
            )
    return keys[-1][1]


def transform(index, t):
    hit, h, pivot, yaw, pitch, roll, x, restitution = DROPS[index]
    remaining = hit - t
    # The initial drift leads into a constant-acceleration fall. The short
    # rebound has a finite landing time, leaving no tail that crosses the base.
    fall = sqrt(2 * h / 7.2)
    if remaining > 0:
        u = max(0, 1 - remaining / fall)
        k = 0.75 * (1 - u**2) + 0.25 * (1 - ease(t, 1.25, hit))
        z = k * h
    else:
        u = min(1, -remaining / (2 * fall * restitution))
        k = 0
        z = 4 * u * (1 - u) * h * restitution**2
    spin = k * yaw * (1 + 0.16 * sin(t * 2 + index))
    tilt = k * (0.85 + 0.15 * cos(2 * t))
    return (
        (x * k, 0, pivot + z),
        (radians(pitch * tilt), radians(roll * tilt), radians(spin)),
    )


def compress(t):
    # Compress around the contact patch, including every layer at rest.
    amount = 0
    for drop, depth in zip(DROPS, (0.046, 0.008, 0.029, 0.021, 0.007, 0.004, 0.035)):
        dt = t - drop[0]
        if 0 < dt < 0.4:
            amount += depth * exp(-12 * dt) * sin(9 * pi * dt)
    return 1 - amount


def lens(t):
    # Keep a moving patch of the crust in focus through the first turn.
    # The pull-back decelerates as the first patty lands, then a smaller
    # arc reveals parallax between the paper rim and the frill of lettuce.
    yaw = curve(t, (0, 48, -13), (1.25, 21, -27), (2.5, 3.3, -2.4),
                (4, 0.5, -1.7), (7, -7.25, -1.6))
    elevation = curve(t, (0, 8.6, 3), (1.2, 15, 4), (2.5, 12, -1),
                      (4, 10.8, 0), (7, 14.8, 0.6))
    width = curve(t, (0, 1.03, 0.2), (0.65, 1.26, 0.62), (1.25, 2.26, 3.85),
                  (1.84, 8.39, 9.3), (2.36, 9.93, 0), (4, 9.69, -0.18),
                  (7, 9.32, -0.06))
    bank = curve(t, (0, -4.7, 1.7), (1.48, 2.0, 0), (2.5, 0, 0))
    radius = curve(t, (0, 1.04, -0.07), (1.3, 0.805, -0.32), (2.28, 0, 0))
    slide = ease(t, 1.37, 2.46)
    shift = curve(t, (0, 0, 0), (1.34, 0, 0), (2.48, -0.196, 0),
                  (4.0, -0.198, 0), (7, -0.203, 0))
    z = curve(t, (0, 4.37, 0.01), (0.78, 4.36, -0.1), (1.25, 4.19, -0.8),
              (1.84, 2.43, -2.55), (2.45, 1.99, -0.22), (3.3, 1.76, -0.38),
              (4.08, 1.45, -0.03), (7, 1.45, 0))
    focal = 78 - 12 * ease(t, 1.05, 2.52)
    fstop = curve(t, (0, 2.1, -0.5), (1.15, 0.78, -0.68),
                  (2.5, 0.24, 0), (4, 0.275, 0), (7, 0.28, 0))
    yaw, elevation = radians(yaw), radians(elevation)
    x = 1.02 * slide + radius * sin(yaw)
    y = 0.41 * slide - radius * cos(yaw)
    target = (x, y, z)
    distance = width * focal / 36
    location = (
        x + sin(yaw) * cos(elevation) * distance,
        y - cos(yaw) * cos(elevation) * distance,
        z + sin(elevation) * distance,
    )
    focus = distance - 0.045 - 0.53 * ease(t, 1.0, 2.52)
    return location, target, radians(bank), focal, shift, focus, fstop
