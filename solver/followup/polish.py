"""Optional extra LP search. The normal certificate replay never imports this module."""

from contextlib import redirect_stdout
import os
import subprocess
import sys
from types import ModuleType


def backend():
    """Reuse the existing search with the standalone or SciPy-bundled HiGHS."""
    try:
        import highspy
    except ModuleNotFoundError as error:
        if error.name != "highspy":
            raise
        # Some project environments have only the version pinned in requirements.txt.
        # Confine this optional compatibility adapter to importing the old solver.
        from scipy.optimize._highspy import _core
        adapter = ModuleType("highspy")
        adapter.Highs = _core._Highs
        adapter.HighsModelStatus = _core.HighsModelStatus
        adapter.HighsStatus = _core.HighsStatus
        adapter.kHighsInf = _core.kHighsInf
        sys.modules["highspy"] = adapter
        try:
            from solver.refine_bound import search
        finally:
            del sys.modules["highspy"]
    else:
        from solver.refine_bound import search
    return search


def improve(tmp, tools, points, doc, order, rounds):
    """Look for tighter regional cuts using the entire set of sites."""
    search = backend()
    for name in ("regions", "separate"):
        binary = tmp / name
        if not binary.exists():
            subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "-O3",
                            search.FIND / f"{name}.cpp", "-o", binary], check=True)
    if tools != tmp and not (tmp / "price").exists():
        (tmp / "price").symlink_to((tools / "price").resolve())

    with redirect_stdout(sys.stderr):
        model = search.Search(tmp, points, doc, order)
        model.optimize()
        model.reprice(2)
        for turn in range(rounds):
            if search.peak_mb() > 1510:
                break
            with search.working_folder(tmp):
                cuts = search.regions.batch(model, turn)
                cuts.extend(model.local_paths(turn))
            if cuts:
                model.add_cuts(cuts)
                model.optimize()
                model.reprice(1)
        model.reprice(5)
        candidate = model.certify()
    if candidate["lower_cm"] <= doc["lower_cm"]:
        return doc
    updated = {**doc, **candidate}
    updated.update(lower_km=candidate["lower_cm"] / 1e5,
                   comb_count=len(candidate["combs"]), path_cut_count=len(candidate["path_cuts"]))
    return updated
