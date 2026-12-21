"""Simulate bounded random localization error, not human corrections."""

import json
from pathlib import Path
import sys
import numpy as np
from meshio_local import Volume, read
from evaluate2 import allcases
from metrics import evaluate
from advance import adaptive
from PIL import Image


def run(data, out):
    chosen = json.loads((out / "pins.json").read_text())
    rows = []
    for ix, folder in enumerate(allcases(data)[2:5]):
        p, k, _ = read(folder / "sheet.tifxyz")
        s = np.asarray(Image.open(folder / "area.png")) > 0
        ref = np.load(folder / "arrays.npz")
        spacing = json.loads((folder / "case.json").read_text())["spacing_vox"]
        pins = next(
            r["points"]
            for r in chosen
            if r["case"] == folder.name
            and r["count"] == 7
            and r["rule"] == "disagreement"
        )
        mask = np.zeros_like(s)
        mask[tuple(np.array(pins).T)] = True
        vol = Volume(data / "ct211/0")
        for seed in range(5):
            offset = np.random.default_rng(4000 + ix * 100 + seed).normal(size=(7, 3))
            offset *= 2 / np.linalg.norm(offset, axis=1, keepdims=True)
            a = p.copy()
            a[mask] = ref["P"][mask] + offset
            q = adaptive(a, k | mask, s & ~mask, vol).astype("f4")
            m, _, _ = evaluate(ref["P"], ref["N"], s & ~mask, q, k | s, spacing)
            rows.append(dict(case=folder.name, seed=seed, **m))
            print(folder.name, seed, m["score"], m["wrong_cells"], flush=True)
    (out / "sensitivity.json").write_text(
        json.dumps(rows, indent=1, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
