"""Physical camera arc for the six-second coda, with a tangent horizon at the start."""

from math import asin, atan, cos, exp, log, radians, sin, sqrt

FPS = 24
LAST = 6 * FPS
RADIUS = 1.0
PLATE_TOP = 0.16
CENTER = (0, 0, PLATE_TOP + RADIUS)


def ease(t, start, end):
    p = min(1.0, max(0.0, (t - start) / (end - start)))
    return (3 - 2 * p) * p * p


def pose(frame):
    t = (frame - 1) / FPS
    reveal = ease(t, -0.16, 2.11)
    settle = ease(t, 0.75, 5.8)
    drift = t / 6
    pull = 0.92 * reveal + 0.08 * drift
    azimuth = radians(-11 + 10 * reveal + 4 * drift)
    elevation = radians(5.5 + 20 * reveal + 6.3 * settle)
    d = exp(log(1.34) + log(13.56 / 1.34) * reveal) + 0.47 * drift
    lens = 48 + 28 * pull
    # Keep the horizon inside the frame until the globe becomes a whole disc.
    # The lens shift changes composition without keystoning the place setting.
    shift_x = -0.194 * ease(t, 0.48, 1.91)
    shift_y = -0.061 * ease(t, 0.59, 1.87)
    sky = 0.26 - 0.154 * ease(t, 0, 1.87)
    pitch = asin(RADIUS / d) - atan(((0.5 - sky) * 20.25 + shift_y * 36) / lens)
    pitch *= 1 - ease(t, 1.67, 2.11)
    position = (
        d * sin(azimuth) * cos(elevation),
        -d * cos(azimuth) * cos(elevation),
        CENTER[2] + d * sin(elevation),
    )
    rotation = (radians(90) - elevation + pitch, 0, azimuth)
    bank = radians(-5 * (1 - reveal))
    # Intersect the optical axis with the sphere, then rack focus to the
    # center of the tabletop composition as the dolly comes to rest.
    near = d * cos(pitch) - sqrt(max(0, RADIUS**2 - (d * sin(pitch)) ** 2))
    focus = near + (d - 0.58 - near) * ease(t, 0.7, 2.05)
    fstop = 4.2 - 3.48 * ease(t, 0, 1.71)
    longitude = radians(130 - 23 * reveal - 39 * drift)
    return position, rotation, bank, lens, shift_x, shift_y, focus, fstop, longitude
