"""Exploratory alternative after observing the original detector failures.
The original test suite is development data for this detector.
"""

import json
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from transport import reconstruct


def enclosed(p, v):
    # A transition on a nearly isometric grid stretches one principal direction.
    # Mark quads, close single-pixel breaks, then require an enclosed core.
    good = v[:-1, :-1] & v[1:, :-1] & v[1:, 1:] & v[:-1, 1:]
    if not good.any():
        return np.zeros_like(v)
    a, b, c, d = p[:-1, :-1], p[1:, :-1], p[1:, 1:], p[:-1, 1:]
    u = (b - a + c - d) / 2
    w = (d - a + c - b) / 2
    for vec in [u, w]:
        vec /= max(1e-9, np.median(np.linalg.norm(vec[good], axis=-1)))
    x = (u * u).sum(-1)
    y = (w * w).sum(-1)
    shear = (u * w).sum(-1)
    stretch = np.sqrt((x + y + np.hypot(x - y, 2 * shear)) / 2)
    ridge = ndi.binary_closing((stretch > 1.075) & good, structure=np.ones((3, 3)))
    pool = ndi.binary_fill_holes(ridge)
    labels, num = ndi.label(pool)
    out = np.zeros_like(v)
    for i in range(1, num + 1):
        part = labels == i
        if (part & ~ridge).sum() < 9 or (part & ~good).any():
            continue
        if not (9 <= part.sum() <= min(0.42 * v.sum(), 4096)):
            continue
        if (part & ~ndi.binary_erosion(good)).any():
            continue
        # Use vertices inside the closed band. An abrupt jump forms a one-quad rim.
        out[1:-1, 1:-1] |= part[:-1, :-1] & part[1:, :-1] & part[1:, 1:] & part[:-1, 1:]
    return out


def apply(p, v, vol=None):
    s = enclosed(p, v)
    out = p.copy()
    if s.any():
        out[s] = reconstruct(p, v & ~s, s, vol, "plate" if vol is None else "smooth")[s]
    return out, s


def trial(root):
    import bench

    def alternative(p, v, volume, method="smooth"):
        return apply(p, v, volume)

    return dict(
        islands=bench.islands(root, None, alternative),
        stress=bench.stress(root, alternative),
    )


if __name__ == "__main__":
    record = trial(Path(sys.argv[1]))
    for x in record["islands"]:
        print(
            x["center"],
            x["sign"],
            x["flagged"],
            x["off_target"],
            x["after"]["wrong_cells"],
            x["after"]["score"],
        )
    for mode in ["control", "jump", "ramp"]:
        a = [x for x in record["stress"] if x["mode"] == mode]
        print(
            mode,
            len(a),
            sum(x["changed"] > 0 for x in a),
            {k: sum(x[k] for x in a) for k in ["initial", "remaining", "false_edits"]},
        )
    Path(sys.argv[2], "exploratory.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )
