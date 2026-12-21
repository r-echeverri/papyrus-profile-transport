"""Evaluate tile-based corrections on unmodified reconstruction outputs."""

from pathlib import Path
import json
import sys
import numpy as np
from evaluate2 import allcases
from meshio_local import read, Volume
from drift import checked
from metrics import evaluate


def run(data, out):
    rows = []
    for folder in allcases(data):
        cross = folder.name.startswith("pherc")
        case = folder.name if cross else folder.name.split("_")[0]
        vol = Volume(data / ("ct211/0" if cross else "ct/0"))
        truth = np.load(folder / "arrays.npz")
        s = truth["S"]
        spacing = json.loads((folder / "case.json").read_text())["spacing_vox"]
        for method in ("plate", "smooth", "adaptive"):
            f = out / f"{case}_{method}.tifxyz"
            if not f.exists():
                f = Path("results") / f.name
            p, v, _ = read(f)
            new = p.copy()
            edited = np.zeros_like(s)
            checked_mask = np.zeros_like(s)
            warnings = np.zeros_like(s)
            missing = []
            for i in range(4, len(p) - 15, 12):
                for j in range(4, p.shape[1] - 15, 12):
                    w = np.s_[i - 4 : i + 16, j - 4 : j + 16]
                    core = np.zeros((20, 20), bool)
                    core[4:-4, 4:-4] = True
                    if not v[w].all() or not (s[w] & core).any():
                        continue
                    try:
                        q, e, drift = checked(p[w], core, v[w], vol, 12.0)
                    except FileNotFoundError as err:
                        missing.append([i, j, str(err)])
                        continue
                    checked_mask[w] |= core & s[w]
                    if drift > 0.8:
                        warnings[w] |= core & s[w]
                    e &= s[w]
                    edited[w] |= e
                    new[w][e] = q[e]
            assert np.array_equal(new[~s], p[~s])

            def score(mesh):
                return evaluate(truth["P"], truth["N"], s, mesh, v, spacing)

            a, _, bad = score(p)
            b, _, after = score(new)
            row = dict(
                case=case,
                method=method,
                cells=int(s.sum()),
                checked=int(checked_mask.sum()),
                edits=int(edited.sum()),
                warnings=int(warnings.sum()),
                missed=missing,
                before=a,
                after=b,
                wrong_checked=int((bad & checked_mask).sum()),
                wrong_warned=int((bad & warnings).sum()),
                introduced=int((after & ~bad).sum()),
            )
            print(
                case,
                method,
                row["checked"],
                row["edits"],
                row["warnings"],
                a["wrong_cells"],
                b["wrong_cells"],
                missing[:1],
                flush=True,
            )
            rows.append(row)
    (out / "drafts.json").write_text(json.dumps(rows, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
