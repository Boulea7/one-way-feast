"""Retain only the groups used by positive local prices."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from local import METHOD


def compact(d):
    n = d["n"]
    h = d.pop("hierarchy")

    def group(u):
        stack = [u]
        out = []
        while stack:
            v = stack.pop()
            if v < n:
                out.append(v)
            else:
                stack.extend(h[v - n])
        return sorted(out)

    atoms = sorted({a for _, _, E in d["path_cuts"] for u, v, w in E for a in (u, v)})
    ids = {a: i for i, a in enumerate(atoms)}
    d["groups"] = [group(v) for v in atoms]
    d["path_cuts"] = [[q, z, [[ids[a], ids[b], v] for a, b, v in E]] for q, z, E in d["path_cuts"]]
    d.update(method=METHOD, path_cut_count=len(d["path_cuts"]), comb_count=len(d["combs"]))
    return d


if __name__ == "__main__":
    d = compact(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(d, separators=(",", ":")) + "\n")
