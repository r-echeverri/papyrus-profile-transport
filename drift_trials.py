"""Fixed grid with shared context and non-overlapping cores within each source."""

from pathlib import Path
import json
import sys
import time
import numpy as np
from meshio_local import Volume, read
from drift import checked
from transport import normals, detect, reconstruct
from experimental import enclosed


def windows(data, tag):
    if tag == "211":
        p, v, _ = read(data / "repo/benchmark/finetune_pherc0211/sheet.tifxyz")
        level = data / "ct211/0"
    else:
        d = np.load(data / "repo/examples" / f"{tag}_1.9mm/arrays.npz")
        p, v = d["P"], d["V"]
        level = data / "ct/0"
    vol = Volume(level)
    ids = json.loads(Path(__file__).with_name("windows.json").read_text())[tag]
    for i, j in ids:
        win = np.s_[i - 4 : i + 16, j - 4 : j + 16]
        assert v[win].all()
        yield i, j, p[win].astype(float), vol


def drafts(ref, vol, i, j, tag):
    rng = np.random.default_rng(23123 + i * 1024 + j)
    valid = np.ones((20, 20), bool)
    area = np.zeros_like(valid)
    area[4:-4, 4:-4] = True
    n = normals(ref, valid)
    row, col = np.mgrid[:20, :20]
    cx, cy = rng.uniform(8.7, 10.3, 2)
    radius = np.hypot(row - cx, (col - cy) * rng.uniform(1.0, 1.35))
    shift = rng.uniform(10, 14) * (-1 if rng.random() < 0.5 else 1)
    yield "clean", ref.copy(), area
    yield (
        "smooth",
        ref + shift * n * np.clip((5.1 - radius) / 3.3, 0, 1)[..., None],
        area,
    )
    yield "crossing", ref + shift * n * np.clip((col - 6) / 7, 0, 1)[..., None], area
    # Two actual reconstruction drafts, generated with only anchors and CT.
    for method in ("plate", "bright"):
        yield method, reconstruct(ref, ~area, area, vol, method), area


def run(data, tags):
    rows = []
    for tag in tags:
        for i, j, p, vol in windows(data, tag):
            v = np.ones(p.shape[:2], bool)
            n = normals(p, v)
            try:
                for kind, draft, area in drafts(p, vol, i, j, tag):
                    start = time.perf_counter()
                    q, edit, drift = checked(draft, area, v, vol, 12.0)
                    ms = (time.perf_counter() - start) * 1000
                    assert np.array_equal(q[~edit], draft[~edit])
                    pre = abs(np.sum((draft - p) * n, -1))
                    post = abs(np.sum((q - p) * n, -1))
                    bad = (pre >= 6) & area
                    after = (post >= 6) & area
                    rows.append(
                        dict(
                            tag=tag,
                            row=i,
                            col=j,
                            kind=kind,
                            ms=ms,
                            drift=drift,
                            warning=bool(drift > 0.80),
                            before=int(bad.sum()),
                            after=int(after.sum()),
                            edits=int(edit.sum()),
                            new_errors=int((after & ~bad).sum()),
                            trigger=bool(edit.any()),
                            hit=int((edit & bad).sum()),
                            long_edge=bool(detect(draft, v).any()),
                            strain=bool(enclosed(draft, v).any()),
                            initial_mae=float(pre[area].mean()),
                            final_mae=float(post[area].mean()),
                        )
                    )
            except (FileNotFoundError, ValueError) as e:
                rows.append(dict(tag=tag, row=i, col=j, kind="missing", error=str(e)))
    return rows


def summarize(rows):
    for kind in ["clean", "smooth", "crossing", "plate", "bright", "missing"]:
        batch = [r for r in rows if r["kind"] == kind]
        if kind == "missing":
            print(kind, len(batch), batch[:3])
            continue
        print(
            kind,
            len(batch),
            {
                k: sum(x[k] for x in batch)
                for k in (
                    "trigger",
                    "warning",
                    "long_edge",
                    "strain",
                    "before",
                    "after",
                    "new_errors",
                    "hit",
                    "edits",
                )
            },
            "ms",
            round(np.median([x["ms"] for x in batch]), 2),
        )


if __name__ == "__main__":
    data, out = map(Path, sys.argv[1:3])
    dev = "--dev" in sys.argv
    rows = run(data, ["hole", "extension"] if dev else ["211"])
    summarize(rows)
    (out / ("drift_dev.json" if dev else "drift_test.json")).write_text(
        json.dumps(rows, indent=1, allow_nan=False) + "\n"
    )
