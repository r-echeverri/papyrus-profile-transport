"""A single mistaken winding among seven otherwise correct correspondences."""

from pathlib import Path
import sys
import json
import numpy as np
from meshio_local import read, Volume
from evaluate2 import allcases
from advance import adaptive
from metrics import evaluate


def run(data, out):
    records = []
    rows = json.loads((out / "pins.json").read_text())
    for f in allcases(data)[2:5]:
        r = next(
            r
            for r in rows
            if r["case"] == f.name and r["rule"] == "disagreement" and r["count"] == 7
        )
        p, k, _ = read(f / "sheet.tifxyz")
        a = np.load(f / "arrays.npz")
        s = a["S"].copy()
        d = json.loads((f / "case.json").read_text())["spacing_vox"]
        v = Volume(data / "ct211/0")
        for i, j in r["points"]:
            p[i, j] = a["P"][i, j]
            k[i, j] = True
            s[i, j] = False
        for rank, (i, j) in enumerate(r["points"], 1):
            for sign in (-1, 1):
                x = p.copy()
                x[i, j] += sign * d * a["N"][i, j]
                row = dict(
                    case=f.name,
                    rank=rank,
                    sign=sign,
                    control=r["before"]["score"],
                    control_wrong=r["before"]["wrong_cells"],
                )
                try:
                    q = adaptive(x, k, s, v).astype("f4")
                    m, _, _ = evaluate(a["P"], a["N"], s, q, k | s, d)
                    row.update(m)
                except (FileNotFoundError, ValueError) as e:
                    row["error"] = str(e)
                records.append(row)
        print(f.name, flush=True)
    (out / "mispin.json").write_text(
        json.dumps(records, indent=1, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
