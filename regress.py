"""Run the projected solvers on all earlier examples to check for regressions."""

from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
from evaluate2 import allcases
from meshio_local import read, Volume
from metrics import evaluate
from rotation import apply
from bench import timed


def run(data, out):
    results = []
    for f in allcases(data):
        x, k, _ = read(f / "sheet.tifxyz")
        s = np.asarray(Image.open(f / "area.png")) > 0
        x[s] = -1
        vol = Volume(data / ("ct211/0" if f.name.startswith("pherc") else "ct/0"))
        a = np.load(f / "arrays.npz")
        d = json.loads((f / "case.json").read_text())["spacing_vox"]
        for method in ["smooth", "project", "wide"]:
            try:
                q, ms, times = timed(lambda: apply(x, k, s, vol, method), 3)
                m = evaluate(a["P"], a["N"], s, q, k | s, d)[0]
                results.append(
                    dict(case=f.name, method=method, ms=ms, times_ms=times, **m)
                )
                print(
                    f.name,
                    method,
                    m["score"],
                    m["wrong_cells"],
                    round(m["p95_bend_deg"], 2),
                    flush=True,
                )
            except FileNotFoundError as e:
                rel = Path(e.args[0]).relative_to(data).as_posix()
                print(f.name, method, rel, flush=True)
                results.append(dict(case=f.name, method=method, missing=rel))
    (out / "regressions.json").write_text(
        json.dumps(results, indent=1, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
