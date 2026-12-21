"""Development only. Record all rows including missing margins."""

import json
import sys
from pathlib import Path
from wide import extend, polish
from controls import cases
from meshio_local import Volume
import numpy as np
from metrics import evaluate


def run(data, out):
    rows = []
    for case, p, n, k, s, d in cases(data):
        x = np.where(k[..., None], p, -1).astype("f4")
        vol = Volume(data / "ct211/0")
        for r in [10, 15, 20, 24, 30]:
            for variant in ["smooth", "cycles"]:
                row = dict(case=case, r=r, variant=variant)
                try:
                    q = extend(x, k, s, vol, r, variant)
                    fitted = polish(q, k, s)
                    for name, t in [("one", q), ("fit", fitted)]:
                        row[name] = evaluate(p, n, s, t.astype("f4"), k | s, d)[0]
                    print(
                        case,
                        r,
                        variant,
                        round(row["fit"]["score"] * 100, 2),
                        row["fit"]["wrong_cells"],
                        flush=True,
                    )
                except FileNotFoundError as e:
                    row["missing"] = Path(e.args[0]).relative_to(data).as_posix()
                    print(case, r, variant, row["missing"], flush=True)
                rows.append(row)
    (out / "width.json").write_text(json.dumps(rows, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
