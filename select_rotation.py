from holdout import CENTERS
from meshio_local import read, Volume
import numpy as np
import itertools
import json
import glob
from scipy import ndimage as ndi
from pathlib import Path

p, v, _ = read(Path("data/repo/benchmark/finetune_pherc0211/sheet.tifxyz"))
vol = Volume("data/ct211/0")
free = v.copy()
for i in range(0, len(p) - 47, 48):
    for j in range(0, p.shape[1] - 47, 48):
        if v[i : i + 48, j : j + 48].all():
            free[i : i + 48, j : j + 48] = False
for f in glob.glob("data/repo/benchmark/*/cases/*/case.json"):
    d = json.load(open(f))
    i, j = d["origin"]
    a, b = d["extent"]
    free[i : i + a, j : j + b] = False
for i, j in json.load(open("windows.json"))["211"]:
    free[i - 4 : i + 16, j - 4 : j + 16] = False

for i, j in CENTERS:
    free[i - 16 : i + 16, j - 16 : j + 16] = False
for size in [40, 36, 32]:
    possible = ndi.minimum_filter(free, size, mode="constant")
    print(size, possible.sum())
    candidates = []
    for i, j in np.argwhere(possible)[::3]:
        crop = p[i - size // 2 : i + size // 2, j - size // 2 : j + size // 2].reshape(
            -1, 3
        )[:, ::-1]
        lo, hi = (
            np.floor(t / 128).astype("i") for t in [crop.min(0) - 27, crop.max(0) + 27]
        )
        keys = list(itertools.product(*(range(low, h + 1) for low, h in zip(lo, hi))))
        candidates.append((len(keys), i, j, lo, hi))
    chosen = []
    for n, i, j, lo, hi in sorted(candidates):
        if all(max(abs(i - y), abs(j - x)) >= size + 24 for y, x in chosen):
            chosen.append((i, j))
            print(n, i, j, lo, hi)
        if len(chosen) >= 6:
            break
