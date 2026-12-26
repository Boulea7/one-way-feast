"""Validate original graph vertices, letter assignments and selected UHD stills."""

import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image
from relief import ROOT, project
from scipy.spatial import cKDTree

folder = Path(sys.argv[1])
source = (ROOT / "data/iceland-roads/routes.json").read_bytes()
routes = json.loads(source)
survey = json.loads((folder / "survey.json").read_bytes())
labels = json.loads((folder / "labels.json").read_bytes())
assert sha256(source).hexdigest() == survey["source"]
assert survey["ids"] == json.loads((ROOT / "data/iceland.json").read_bytes())["nodes"]
assert labels["names"][:8] == list(routes["stops"])
for route, cues in labels["beats"].items():
    for station, beat in zip(cues["order"], cues["frames"]):
        assert labels["label_ok"][beat - 1][labels["names"].index(station)]
    if route == "globe":
        continue
    raw = routes["routes"][route]
    assert raw["order"] == cues["order"]
    assert round(cues["km"] * 1_000_000) == raw["mm"]
    retained = 0
    error = 0.0
    for leg, original in zip(survey["paths"][route]["legs"], raw["legs"], strict=True):
        assert leg["pair"] == original["from"] + original["to"]
        pts = np.asarray(leg["xyz"])[:, :2]
        distances, idx = cKDTree(pts).query(project(original["xy"]))
        assert np.all(np.diff(idx) > 0)
        retained += len(idx)
        error = max(error, float(distances.max()))
    assert retained == raw["edges"] + len(raw["legs"])
    assert error < 1e-7
    print(route, retained, "vertices in order, maximum planar residual", error * 1000, "m")
strict = routes["routes"]["strict"]
assert strict["edges"] == strict["unique_edges"] and strict["repeat_mm"] == 0
assert len(strict["repeat_nodes"]) == 2
for i, node in enumerate(strict["repeat_nodes"]):
    assert sum(leg["xy"].count(node) for leg in strict["legs"]) == 2
    assert np.linalg.norm(project([node])[0] - survey["anchors"][8 + i][:2]) < 1e-8
    assert labels["label_ok"][labels["crossings"][i] - 1][8 + i]

for number in sys.argv[2:]:
    f = int(number)
    path = folder / f"uhd_{f:04}.png"
    with Image.open(path) as image:
        assert image.size == (3840, 2160) and image.mode == "RGB"
        assert image.format == "PNG"
        assert "/Users/" not in str(image.info)
        a = np.asarray(image)
        assert np.std(a) > 15
        print(path.name, image.size, image.mode, sha256(path.read_bytes()).hexdigest())
