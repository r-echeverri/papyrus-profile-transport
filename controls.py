"""Exploratory comparisons. Preserve matched information across all arms."""

from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
from holdout import crops, solve
from meshio_local import Volume, read
from evaluate2 import allcases
from transport import normals
from metrics import evaluate
from anchors import priority, choose
from advance import fair, metric_project
from bench import timed


def cases(data):
    for f in allcases(data)[2:5]:
        x, k, _ = read(f / "sheet.tifxyz")
        truth = np.load(f / "arrays.npz")
        s = np.asarray(Image.open(f / "area.png")) > 0
        assert not (s & k).any()
        yield (
            f.name,
            truth["P"],
            truth["N"],
            k,
            s,
            json.loads((f / "case.json").read_text())["spacing_vox"],
        )
    for label, p, s, _ in crops(data):
        yield label, p, normals(p.astype(float), np.ones_like(s)), ~s, s, 12


def directions(q, v):
    from scipy.ndimage import gaussian_filter

    n = gaussian_filter(normals(q.astype(float), v) * v[..., None], (1.8, 1.8, 0))
    return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)


def finish(q, k, s, project=True):
    t = fair(q.astype(float), k | s, s, s.astype(float), 1.0)
    if project:
        t = metric_project(t, k, s)
    return t.astype("f4")


def run(data, out):
    rows = []
    vol = Volume(data / "ct211/0")
    for case, p, n, k, s, d in cases(data):
        v = k | s
        x = np.full_like(p, -1, dtype="f4")
        x[k] = p[k]

        def record(rule, kind, method, q, mask, ms, **extra):
            m = evaluate(p, n, mask, q, v, d)[0]
            rows.append(
                dict(
                    case=case, rule=rule, kind=kind, method=method, ms=ms, **m, **extra
                )
            )
            return (m["score"], m["wrong_cells"], round(m["p95_bend_deg"], 1))

        init = {}
        for method in ["plate", "smooth", "adaptive"]:
            q, ms, _ = timed(lambda: solve(x, k, s, vol, method), 1)
            init[method] = q
            print(case, method, record("none", "none", method, q, s, ms), flush=True)
        for proj in [False, True]:
            q, ms, _ = timed(lambda: finish(init["smooth"], k, s, proj), 1)
            method = "project" if proj else "fair"
            print(case, method, record("none", "none", method, q, s, ms), flush=True)
        for rule, spread in [
            ("distance", None),
            ("disagreement", priority(init["smooth"], init["adaptive"], s)),
        ]:
            pts = choose(k, s, 7, spread)
            idx = tuple(np.asarray(pts).T)
            mask = s.copy()
            mask[idx] = False
            q0 = init["adaptive"]
            a = directions(q0, v)[idx]
            offsets = np.round(((p[idx] - q0[idx]) * a).sum(1))
            for kind, coords in [
                ("exact", p[idx]),
                ("normal", q0[idx] + a * offsets.clip(-15, 15)[:, None]),
            ]:
                given = x.copy()
                given[idx] = coords
                summary = []
                for method in ["plate", "smooth", "adaptive"]:
                    try:
                        q, ms, _ = timed(
                            lambda: solve(given, v & ~mask, mask, vol, method), 1
                        )
                        summary.append(
                            record(
                                rule,
                                kind,
                                method,
                                q,
                                mask,
                                ms,
                                points=pts,
                                offsets=offsets.tolist(),
                                clipped=int((abs(offsets) > 15).sum()),
                            )
                        )
                    except (FileNotFoundError, ValueError) as exc:
                        rows.append(
                            dict(
                                case=case,
                                rule=rule,
                                kind=kind,
                                method=method,
                                error=str(exc),
                            )
                        )
                        summary.append(str(exc))
                print(case, rule, kind, summary, flush=True)
    (out / "controls.json").write_text(
        json.dumps(rows, indent=1, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
