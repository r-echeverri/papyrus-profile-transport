"""Run the frozen four-pass method and compare with all seven original cases."""

import sys
import json
import resource
from pathlib import Path
import numpy as np
from PIL import Image
from advance import adaptive, rerun, march, staged
from meshio_local import Volume, read, write
from metrics import evaluate
from bench import timed


def allcases(data):
    return [
        data / "repo/examples" / f"{name}_1.9mm" for name in ["hole", "extension"]
    ] + sorted((data / "repo/benchmark/finetune_pherc0211/cases").glob("pherc*"))


def score(fn, folder, data, out=None):
    cross = folder.name.startswith("pherc")
    case = folder.name if cross else folder.name.split("_")[0]
    p, k, meta = read(folder / "sheet.tifxyz")
    s = np.asarray(Image.open(folder / "area.png")) > 0
    info = json.loads((folder / "case.json").read_text())
    vol = Volume(data / ("ct211/0" if cross else "ct/0"))
    try:
        q, ms, times = timed(
            lambda: fn(p, k, s, vol).astype("f4"), 3 if out is not None else 1
        )
    except (ValueError, FileNotFoundError) as exc:
        return dict(error=str(exc), case=case)
    assert np.array_equal(p[k], q[k])
    if out is not None:
        path = out / (case + "_adaptive.tifxyz")
        write(path, q, k | s, meta)
        q, v, _ = read(path)
        assert np.array_equal(v, k | s)
    d = np.load(folder / "arrays.npz")
    result, err, wrong = evaluate(d["P"], d["N"], s, q, k | s, info["spacing_vox"])
    # Two triangles of each target quad should agree on orientation.
    mask = s[:-1, :-1] & s[1:, :-1] & s[1:, 1:] & s[:-1, 1:]
    a, b, c, e = [j[mask] for j in (q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:])]
    discord = (np.cross(b - a, c - a) * np.cross(c - a, e - a)).sum(-1) <= 0
    result.update(
        ms=ms,
        times_ms=times,
        case=case,
        keys=sorted(vol.keys),
        discordant_quads=int(discord.sum()),
        quads=int(mask.sum()),
    )
    return result


def run(data, out):
    out.mkdir(exist_ok=True, parents=True)
    rows = []
    for folder in allcases(data):
        r = score(adaptive, folder, data, out)
        print({k: v for k, v in r.items() if k not in ["keys", "times_ms"]}, flush=True)
        rows.append(r)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024**2 if sys.platform == "darwin" else 1024
    )
    (out / "adaptive.json").write_text(
        json.dumps(dict(rows=rows, process_peak_MiB=peak), indent=2, allow_nan=False)
        + "\n"
    )


def ablate(data, out):
    rows = []
    for desc, fn in [
        ("realign2", rerun),
        ("realign4", lambda *a: rerun(*a, passes=4)),
        ("march", march),
        ("march+1", lambda *a: march(*a, refine=1)),
        ("project005", lambda *a: adaptive(*a, weight=0.005)),
        ("project0005", lambda *a: adaptive(*a, weight=0.0005)),
        ("late5", staged),
        ("project05", adaptive),
    ]:
        for f in allcases(data)[2:4]:
            row = score(fn, f, data)
            print(desc, row["case"], row.get("score"), flush=True)
            rows.append(dict(method=desc, **row))
    (out / "ablation.json").write_text(
        json.dumps(rows, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    root, out = map(Path, sys.argv[1:3])
    if "--ablate" in sys.argv:
        ablate(root, out)
    else:
        run(root, out)
