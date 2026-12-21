"""Reserved spatial check from PLAN2.md. Use only eight rows and explicit pins."""

import json
import resource
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from advance import adaptive
from anchors import choose, priority
from transport import normals, reconstruct
from bench import timed
from metrics import evaluate
from meshio_local import read, write, Volume

CENTERS = ((423, 28), (544, 32), (688, 395))
ROOT = "repo/benchmark/finetune_pherc0211"


def crops(data):
    p, v, meta = read(data / ROOT / "sheet.tifxyz")
    ok = v.copy()
    for i in range(0, len(v) - 47, 48):
        for j in range(0, v.shape[1] - 47, 48):
            if v[i : i + 48, j : j + 48].all():
                ok[i : i + 48, j : j + 48] = False
    cases = list((data / ROOT / "cases").glob("*/case.json"))
    assert len(cases) == 5
    for f in cases:
        d = json.loads(f.read_text())
        i, j = d["origin"]
        a, b = d["extent"]
        ok[i : i + a, j : j + b] = False
    for i, j in json.loads(Path(__file__).with_name("windows.json").read_text())["211"]:
        ok[i - 4 : i + 16, j - 4 : j + 16] = False
    for label, (i, j) in zip("ABC", CENTERS):
        box = np.s_[i - 16 : i + 16, j - 16 : j + 16]
        assert ok[box].all()
        ok[box] = False
        s = np.zeros((32, 32), bool)
        s[8:] = True
        yield label, p[box].copy(), s, meta


def solve(x, k, s, vol, method):
    assert not (k & s).any() and np.all(x[s] == -1)
    q = (
        adaptive(x, k, s, vol)
        if method == "adaptive"
        else reconstruct(x, k, s, vol, method)
    ).astype("f4")
    np.testing.assert_array_equal(q[k], x[k])
    return q


def run(data, out):
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for label, p, s, meta in crops(data):
        v = np.ones_like(s)
        n = normals(p.astype(float), v)
        hidden = p.copy()
        hidden[s] = -1
        write(out / f"{label}_input.tifxyz", hidden, ~s, meta)
        Image.fromarray(255 * s.astype("uint8")).save(out / f"{label}_area.png")
        answers = {}
        for name in ("plate", "smooth", "adaptive", "distance", "disagreement"):
            pts = []
            if name in ("distance", "disagreement"):
                spread = (
                    priority(answers["smooth"], answers["adaptive"], s)
                    if name == "disagreement"
                    else None
                )
                pts = choose(~s, s, 7, spread)
                assert len(pts) == 7
            mask = s.copy()
            given = hidden.copy()
            for i, j in pts:
                assert mask[i, j]
                mask[i, j] = False
                given[i, j] = p[i, j]
            vol = Volume(data / "ct211/0")
            q, ms, times = timed(
                lambda: solve(given, ~mask, mask, vol, "adaptive" if pts else name), 3
            )
            file = out / f"{label}_{name}.tifxyz"
            write(file, q, v, meta)
            a, b, _ = read(file)
            np.testing.assert_array_equal(q, a)
            assert b.all()
            answers[name] = q
            score = evaluate(p, n, mask, q, v, 12)[0]
            row = dict(
                case=label,
                method=name,
                points=pts,
                keys=sorted(vol.keys),
                ms=ms,
                times_ms=times,
                **score,
            )
            if pts:
                row["controls"] = {
                    m: evaluate(p, n, mask, answers[m], v, 12)[0]
                    for m in ["plate", "smooth", "adaptive"]
                }
            rows.append(row)
            print(
                label,
                name,
                score["score"],
                score["wrong_cells"],
                round(ms, 1),
                round(score["area_mm2"], 4),
                round(score["reference_mm2"], 4),
                round(score["p95_bend_deg"], 2),
                flush=True,
            )
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024**2 if sys.platform == "darwin" else 1024
    )
    (out / "holdout.json").write_text(
        json.dumps(
            dict(rows=rows, process_peak_MiB=peak, centers=CENTERS),
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )
    print("Peak MiB", peak)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
