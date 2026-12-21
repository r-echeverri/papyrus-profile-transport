"""Counterfactual annotation cost. No oracle used for selecting points."""

import json
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from evaluate2 import allcases
from meshio_local import Volume, read, write
from metrics import evaluate
from advance import adaptive
from bench import timed
from PIL import Image


def priority(single, refined, area):
    delta = np.linalg.norm(single - refined, axis=-1)
    return ndi.gaussian_filter(np.where(area, delta, 0.0), 2.0)


def choose(k, s, count, spread=None):
    used = k.copy()
    coords = []
    for _ in range(count):
        distance = ndi.distance_transform_edt(~used)
        utility = (
            distance
            if spread is None
            else distance * (1 + np.minimum(spread / 6.0, 3.0))
        )
        # Only request a point that belongs to a complete quad neighborhood.
        pick = ndi.binary_erosion(k | s) & s & ~used
        if not pick.any():
            break
        i, j = np.unravel_index(np.argmax(np.where(pick, utility, -1)), k.shape)
        used[i, j] = True
        coords.append([int(i), int(j)])
    return coords


def run(data, out):
    records = []
    for folder in allcases(data)[2:5]:
        case = folder.name
        p, k, m = read(folder / "sheet.tifxyz")
        s = np.asarray(Image.open(folder / "area.png")) > 0
        spacing = json.loads((folder / "case.json").read_text())["spacing_vox"]
        vol = Volume(data / "ct211/0")
        one = read(out / (case + "_smooth.tifxyz"))[0]
        four = read(out / (case + "_adaptive.tifxyz"))[0]
        for mode, spread in [
            ("distance", None),
            ("disagreement", priority(one, four, s)),
        ]:
            coords = choose(k, s, 7, spread)
            truth = np.load(folder / "arrays.npz")
            for count in (1, 3, 7):
                pts = coords[:count]
                pins = np.zeros_like(k)
                pins[tuple(np.array(pts).T)] = True
                given = p.copy()
                given[pins] = truth["P"][pins]
                sel = s & ~pins
                row = dict(case=case, rule=mode, count=count, points=pts)
                try:
                    q, ms, _ = timed(
                        lambda: adaptive(given, k | pins, sel, vol).astype("f4"), 1
                    )
                    assert np.array_equal(q[k | pins], given[k | pins])
                    results = []
                    for mesh in (four, q):
                        results.append(
                            evaluate(truth["P"], truth["N"], sel, mesh, k | s, spacing)[
                                0
                            ]
                        )
                    row.update(before=results[0], after=results[1], ms=ms)
                    print(
                        case,
                        mode,
                        count,
                        results[1]["score"],
                        results[1]["wrong_cells"],
                        round(results[1]["area_mm2"], 2),
                        flush=True,
                    )
                    if count == 7:
                        write(out / f"{case}_{mode}.tifxyz", q, k | s, m)
                except (FileNotFoundError, ValueError) as e:
                    row["error"] = str(e)
                    print(row, flush=True)
                records.append(row)
    (out / "pins.json").write_text(
        json.dumps(records, indent=1, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
