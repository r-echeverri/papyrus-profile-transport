"""Frozen four-direction experiment. Every direction reuses its region."""

from pathlib import Path
import resource
import sys
import json
import numpy as np
from meshio_local import Volume, read, write
from transport import normals
from wide import extend, polish
from holdout import ROOT, CENTERS, solve
from bench import timed
from metrics import evaluate

FRESH = ((27, 101), (257, 28), (317, 24), (507, 29), (643, 581), (293, 402))
METHODS = ("plate", "smooth", "adaptive", "project", "wide")


def regions(data):
    p, v, meta = read(data / ROOT / "sheet.tifxyz")
    ok = v.copy()
    for i in range(0, len(v) - 47, 48):
        for j in range(0, v.shape[1] - 47, 48):
            if v[i : i + 48, j : j + 48].all():
                ok[i : i + 48, j : j + 48] = False
    for f in (data / ROOT / "cases").glob("*/case.json"):
        a = json.loads(f.read_text())
        i, j = a["origin"]
        h, w = a["extent"]
        ok[i : i + h, j : j + w] = False
    for i, j in json.loads(Path(__file__).with_name("windows.json").read_text())["211"]:
        ok[i - 4 : i + 16, j - 4 : j + 16] = False
    for i, j in CENTERS:
        ok[i - 16 : i + 16, j - 16 : j + 16] = False
    for label, (i, j) in zip("DEFGHI", FRESH):
        sl = np.s_[i - 18 : i + 18, j - 18 : j + 18]
        assert ok[sl].all()
        ok[sl] = False
        for a in range(4):
            ref = np.rot90(p[sl], a).copy()
            s = np.zeros(ref.shape[:2], bool)
            s[9:] = True
            yield label, a, ref, s, meta


def apply(x, k, s, vol, method):
    if method in ["project", "wide"]:
        q = extend(x, k, s, vol, 24 if method == "wide" else 15)
        q = polish(q, k, s).astype("f4")
        assert np.array_equal(q[k], x[k])
        return q
    return solve(x, k, s, vol, method)


def run(data, out):
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for name, angle, p, s, meta in regions(data):
        v = np.ones_like(s)
        n = normals(p.astype(float), v)
        x = p.copy()
        x[s] = -1
        scores = []
        for method in METHODS:
            vol = Volume(data / "ct211/0")
            q, ms, times = timed(lambda: apply(x, ~s, s, vol, method), 3)
            m = evaluate(p, n, s, q, v, 12)[0]
            rows.append(
                dict(
                    case=name,
                    turns=angle,
                    method=method,
                    ms=ms,
                    times_ms=times,
                    keys=sorted(vol.keys),
                    **m,
                )
            )
            write(out / f"{name}{angle}_{method}.tifxyz", q, v, meta)
            scores.append(m["score"])
        print(name, angle, scores, flush=True)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024**2 if sys.platform == "darwin" else 1024
    )
    (out / "rotation.json").write_text(
        json.dumps(
            dict(rows=rows, process_peak_MiB=peak, centers=FRESH),
            indent=1,
            allow_nan=False,
        )
        + "\n"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
