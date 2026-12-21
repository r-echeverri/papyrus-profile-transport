"""Fixed cross-scroll consistency trial on native PHerc1447 w062 vertices."""

from pathlib import Path
import json
import sys
import resource
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, uniform_filter
from meshio_local import Volume, write
from rotation import METHODS, apply
from transport import normals
from metrics import evaluate
from bench import timed


def mesh(data):
    return np.stack(
        [np.asarray(Image.open(data / "w062.tifxyz" / (c + ".tif"))) for c in "xyz"], -1
    )


def select(p):
    valid = (p >= 0).all(-1) & np.isfinite(p).all(-1)
    h, w = valid.shape
    full = uniform_filter(valid.astype(float), 13, mode="constant") > 0.999999
    out = []
    for r, c in [(0, 0), (0, 1), (1, 0), (1, 1)]:
        sy, sx = r * (h // 2), c * (w // 2)
        rows, cols = np.where(full[sy + 6 : sy + h // 2 - 6, sx + 6 : sx + w // 2 - 6])
        options = []
        for i, j in zip(rows + sy + 6, cols + sx + 6):
            a = p[i - 6 : i + 7, j - 6 : j + 7].reshape(-1, 3)
            count = np.prod((a.max(0) + 26) // 128 - (a.min(0) - 26) // 128 + 1)
            d = (i - sy - h / 4) ** 2 + (j - sx - w / 4) ** 2
            options.append((count, d, int(i), int(j)))
        out.append(min(options)[2:])
    return out


def dense(p):
    y, x = np.mgrid[0 : 4 * (len(p) - 1) + 1, 0 : 4 * (p.shape[1] - 1) + 1] / 4.0
    return np.stack(
        [map_coordinates(a, [y, x], order=1) for a in p.transpose(2, 0, 1)], -1
    )


def supplied(strip):
    assert strip.shape == (4, 13, 3)
    x = np.full((49, 49, 3), -1, dtype="f4")
    x[:13] = dense(strip)
    return x, x[..., 0] >= 0


def trials(data):
    p = mesh(data)
    for name, (i, j) in zip("JKLM", select(p)):
        for turn in range(4):
            ref = np.rot90(p[i - 6 : i + 7, j - 6 : j + 7], turn).copy()
            assert (ref >= 0).all()
            x, k = supplied(ref[:4].copy())
            yield name, turn, (i, j), x, k, ref


def measure(ref, q):
    p = dense(ref)
    s = np.zeros((49, 49), bool)
    s[13:] = True
    native = np.zeros_like(s)
    native[16::4, ::4] = True
    v = np.ones_like(s)
    n = normals(p.astype(float), v)
    # Surface area and roughness require complete quads, so compute on the full grid.
    geom = evaluate(p, n, s, q, v, 12, pitch=8.64)[0]
    m = evaluate(p, n, native, q, v, 12, pitch=8.64, geometry=False)[0]
    for d in [10, 16]:
        m[f"score_at_{d}"] = evaluate(
            p, n, native, q, v, d, pitch=8.64, geometry=False
        )[0]["score"]
    for key in ["p95_bend_deg", "p95_edge_vox", "area_mm2", "reference_mm2"]:
        m[key] = geom[key]
    return m


def run(data, out):
    out.mkdir(exist_ok=False, parents=True)
    rows = []
    for name, turn, center, x, k, ref in trials(data):
        scores = []
        for method in METHODS:
            vol = Volume(data / "ct1447/0")
            q, ms, times = timed(lambda: apply(x, k, ~k, vol, method), 3)
            assert np.array_equal(x[k], q[k])
            m = measure(ref, q)
            rows.append(
                dict(
                    case=name,
                    turns=turn,
                    center=center,
                    method=method,
                    keys=sorted(vol.keys),
                    ms=ms,
                    times_ms=times,
                    **m,
                )
            )
            write(
                out / f"{name}{turn}_{method}.tifxyz",
                q,
                np.ones_like(k),
                dict(scale=[0.2, 0.2]),
            )
            scores.append(m["score"])
        print(name, turn, scores, flush=True)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024**2 if sys.platform == "darwin" else 1024
    )
    (out / "transfer.json").write_text(
        json.dumps(dict(rows=rows, process_peak_MiB=peak), indent=1, allow_nan=False)
        + "\n"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
