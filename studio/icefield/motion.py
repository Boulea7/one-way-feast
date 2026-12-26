"""Camera and route timing, indexed by a local 1-based frame number."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

# frame, look-at in km, focus width in km, view elevation and local heading in degrees.
# Each shot is an independent spline. Frames 384 and 385 are separated by another scene.
FIRST = [
    (-12, -18, -3.0, 0.4, 181, 21, -24),
    (1, -14, -3.0, 0.4, 149, 25, -20),
    (25, 7, -4.0, 0.9, 87, 34, -13),
    (43, 12.2, 1.8, 1.6, 59, 44, -8),
    (61, 1.2, 9.55, 0.75, 30, 50, -3),
    (81, -4.7, 10, 0.54, 19, 51, 4),
    (100, -7, 8, 0.5, 18, 54, 9),
    (121, -12, 5.1, 0.58, 29, 59, 9),
    (139, -18, 1.55, 0.85, 63, 65, 3),
    (157, -5, 0.8, 0.98, 105, 65, -5),
    (181, -3, 0.6, 0.97, 107, 60, -8),
    (193, -5, 0.45, 0.8, 104, 56, -10),
    (214, -18, 0.6, 0.62, 59, 52, -11),
    (229, -10, 5.95, 0.45, 31, 51, -10),
    (249, -7, 8.2, 0.42, 18, 55, -7),
    (265, -4.7, 9.5, 0.47, 17, 59, -6),
    (284, -1, 10, 0.5, 25, 63, -4),
    (300, 4, 6, 0.8, 50, 62, -1),
    (321, 3, 1, 1.1, 93, 58, -3),
    (337, -3, 0.3, 1.15, 104, 55, -8),
    (349, -2, 1.2, 1.0, 99, 54, -11),
    (365, 1.25, 9, 0.7, 40, 52, -19),
    (377, 3.18, 12.65, 0.47, 8.7, 54, -30),
    (384, 3.67, 12.86, 0.32, 2.32, 56, -37),
    (388, 3.8, 12.9, 0.33, 1.62, 56, -39),
]
SECOND = [
    (372, -14, 4.0, 1.0, 142, 31, 9),
    (385, -8, 1.5, 0.95, 125, 38, 6),
    (409, -4, 0.9, 1.0, 109, 46, 0),
    (433, -2, 0.4, 1.0, 105, 53, -6),
    (457, 9, 1.0, 1.2, 68, 57, -12),
    (481, 1.0, 8.5, 0.55, 31, 57, -17),
    (505, -0.3, 10.5, 0.50, 23, 52, -15),
    (529, -4.1, 9.8, 0.46, 19, 48, -7),
    (553, -6.5, 9.6, 0.42, 16, 49, 2),
    (577, -7.3, 7.7, 0.4, 16, 54, 9),
    (601, -11, 5, 0.48, 26, 58, 13),
    (625, -20.0, 0.8, 0.6, 61, 60, 10),
    (649, -5.0, 0.4, 0.75, 107, 62, 1),
    (661, -5.0, 0.4, 0.75, 104, 63, -2),
    (673, -3.0, 1.0, 0.71, 101, 64, -2),
    (692, -6.0, 6.1, 0.45, 40, 63, 6),
    (709, -6.6, 8.7, 0.33, 16, 59, 20),
    (725, -6.1, 8.1, 0.27, 11.8, 57, 30),
    (745, -5.95, 7.8, 0.26, 10.5, 57, 36),
    (768, -5.82, 7.65, 0.25, 9.8, 58, 41),
    (780, -5.75, 7.55, 0.25, 9.2, 59, 43),
]


def poses():
    result = []
    for data, frames in ((FIRST, range(1, 385)), (SECOND, range(385, 769))):
        table = np.array(data, dtype=float)
        table[:, 4] = np.log(table[:, 4])
        spline = CubicSpline(table[:, 0], table[:, 1:], axis=0)
        for f in frames:
            x, y, z, lw, elev, az = spline(f)
            # Lift over the ridge on both visits to the B–D corridor. The cosine
            # easing leaves the adjacent shots and their label positions intact.
            for center, radius, rise in ((284, 34, 8.0), (504, 47, 13.0)):
                if abs(f - center) < radius:
                    elev += rise * (1 + np.cos(np.pi * (f - center) / radius)) / 2
            w = np.exp(lw)
            lens = 49.0
            d = w * lens / 36.0
            a, b = np.deg2rad((az, 90 - elev))
            right = np.array([np.cos(a), np.sin(a), 0])
            up = np.array([-np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])
            eye = np.array([x, y, z]) + np.cross(right, up) * d
            result.append({"eye": eye.tolist(), "rot": [b, 0, a], "w": w, "d": d, "lens": lens})
    return result


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    camera = poses()
    (folder / "camera.json").write_text(json.dumps(camera, separators=(",", ":")))
    print("Camera frames", len(camera))
