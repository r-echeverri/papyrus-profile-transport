"""Replicate the local CT tests. Never pass hidden coordinates to inference."""

import argparse
import time
import resource
import sys
import json
from pathlib import Path
import numpy as np
from PIL import Image
from transport import reconstruct, repair, normals
from meshio_local import read, write, Volume
from metrics import evaluate


def timed(fn, repeats=5):
    times = []
    for i in range(repeats):
        start = time.perf_counter()
        result = fn()
        times.append(1000 * (time.perf_counter() - start))
    return result, np.median(times), times


def run(data, out, split):
    src = data / "repo"
    dev = split == "hole"
    folder = src / "examples" / (split + "_1.9mm")
    cross = split.startswith("pherc")
    if cross:
        folder = src / "benchmark/finetune_pherc0211/cases" / split
    case = json.loads((folder / "case.json").read_text())
    p, k, meta = read(folder / "sheet.tifxyz")
    s = np.asarray(Image.open(folder / "area.png")) > 0
    assert np.array_equal(k, np.asarray(Image.open(folder / "known.png")) > 0)
    vol = Volume(data / ("ct211/0" if cross else "ct/0"))
    rows = {}
    methods = (
        ["plate", "bright", "transport", "robust", "refocus", "cycles", "smooth"]
        if dev
        else ["plate", "bright", "smooth"]
    )
    for method in methods:
        q, ms, times = timed(lambda: reconstruct(p, k, s, vol, method).astype("f4"))
        assert np.array_equal(p[k], q[k])
        if method in ["plate", "smooth"]:
            path = out / (split + "_" + method + ".tifxyz")
            write(path, q, k | s, meta)
            q, v, _ = read(path)
            assert np.array_equal(k | s, v)
        truth = np.load(folder / "arrays.npz")
        assert np.array_equal(truth["S"], s) and np.array_equal(truth["K"], k)
        metrics, err, wrong = evaluate(
            truth["P"], truth["N"], s, q, k | s, case["spacing_vox"]
        )
        rows[method] = dict(metrics, ms=ms, times_ms=times)
        print(
            split,
            method,
            metrics["score"],
            metrics["wrong_cells"],
            round(ms, 2),
            round(metrics["p95_bend_deg"], 2),
            flush=True,
        )
    upstream = {}
    files = (
        ["scores", "scores_recto"]
        if not cross
        else ["finetune_pherc0211/scores_" + t for t in ["base", "recto", "ft"]]
    )
    for fn in files:
        for line in (src / "docs/results" / (fn + ".jsonl")).read_text().splitlines():
            obj = json.loads(line)
            if obj["case"]["name"] == case["name"]:
                for tag, r in obj["methods"].items():
                    upstream[("ft_" if fn.endswith("_ft") else "") + tag] = {
                        k: r.get(k)
                        for k in (
                            "score",
                            "coverage",
                            "wrong_sheet",
                            "p50",
                            "p90",
                            "seconds",
                        )
                    }
    return dict(case=case, keys=sorted(vol.keys), local=rows, published=upstream)


def stress(data, repair=repair):
    p, v, _ = read(data / "repo/benchmark/finetune_pherc0211/sheet.tifxyz")
    records = []
    i, j = np.indices((48, 48))
    r = np.hypot(i - 23.5, j - 23.5)
    for row in range(0, len(p) - 47, 48):
        for col in range(0, p.shape[1] - 47, 48):
            tile = np.s_[row : row + 48, col : col + 48]
            valid = v[tile]
            if not valid.all():
                continue
            ref = p[tile].astype(float)
            n = normals(ref, valid)
            for mode in ["control", "jump", "ramp"]:
                for sign in [0] if mode == "control" else [-1, 1]:
                    offset = (
                        12
                        * sign
                        * ((r <= 9) if mode != "ramp" else np.clip((14 - r) / 5, 0, 1))
                    )
                    draft = ref + offset[..., None] * n
                    (q, mask), ms, _ = timed(
                        lambda: repair(draft, valid, None, "plate"), 1
                    )
                    error = np.abs(np.sum((q - ref) * n, axis=2))
                    records.append(
                        dict(
                            row=row,
                            col=col,
                            mode=mode,
                            sign=sign,
                            ms=ms,
                            changed=int(mask.sum()),
                            false_edits=int((mask & (offset == 0)).sum()),
                            initial=int((abs(offset) >= 6).sum()),
                            remaining=int((error >= 6).sum()),
                            mae_vox=float(error[r <= 9].mean()),
                        )
                    )
    return records


def islands(data, out, repair=repair):
    d = np.load(data / "repo/examples/extension_1.9mm/arrays.npz")
    results = []
    for u, v, sign in [(112, 75, 1), (110, 115, -1)]:
        window = np.s_[u - 8 : u + 9, v - 8 : v + 9]
        p = d["P"][window].astype(float)
        s = np.zeros((17, 17), bool)
        s[4:13, 4:13] = True
        valid = np.ones_like(s)
        vol = Volume(data / "ct/0")
        spacing = 13.363763048331275
        for direction in (0, sign):
            draft = p.copy()
            draft[s] += direction * spacing * d["N"][window][s]
            (q, mask), ms, _ = timed(lambda: repair(draft, valid, vol))
            record = dict(
                center=[u, v],
                sign=direction,
                ms=ms,
                flagged=int(mask.sum()),
                off_target=int((mask & ~s).sum()),
                keys=sorted(vol.keys),
            )
            for name, grid in [("before", draft), ("after", q)]:
                record[name] = evaluate(p, d["N"][window], s, grid, valid, spacing)[0]
            results.append(record)
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for part in [
        "hole",
        "extension",
        "pherc0211__4_hole_2.3mm",
        "pherc0211__5_hole_1.8mm",
        "islands",
        "stress",
    ]:
        fn = {
            "islands": lambda: islands(a.data, a.out),
            "stress": lambda: stress(a.data),
        }
        results = fn[part]() if part in fn else run(a.data, a.out, part)
        (a.out / (part + ".json")).write_text(
            json.dumps(results, indent=2, allow_nan=False) + "\n"
        )
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024**2 if sys.platform == "darwin" else 1024
    )
    (a.out / "memory.json").write_text(json.dumps(dict(process_peak_MiB=peak)) + "\n")
    print("process peak MiB", peak)
