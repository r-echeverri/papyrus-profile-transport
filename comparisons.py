"""Draw all orientations with identical CT windows for every method."""

import json
import sys
import csv
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from render import plt, LineCollection, paths
from meshio_local import Volume, read
from rotation import METHODS, regions
from holdout import crops


def context(vol, p, s):
    z = int(round(np.median(p[s, 2])))
    g = paths(p, s, z)
    yx = g.reshape(-1, 2)[:, ::-1]
    low, high = (
        np.floor(yx.min(0) - 13).astype(int),
        np.ceil(yx.max(0) + 14).astype(int),
    )
    span = np.maximum(high - low, [65, 110])
    mid = (low + high) // 2
    y, x = np.mgrid[
        mid[0] - span[0] // 2 : mid[0] + (span[0] + 1) // 2,
        mid[1] - span[1] // 2 : mid[1] + (span[1] + 1) // 2,
    ]
    a = np.stack([x, y, np.full_like(x, z)], axis=-1)
    # Crop display to a common available rectangle, never pad absent blocks.
    while True:
        try:
            ct = vol.sample(a)
            break
        except FileNotFoundError:
            if min(a.shape[:2]) < 28:
                raise
            a = a[1:-1, 1:-1]
    e = (a[0, 0, 0] - 0.5, a[0, -1, 0] + 0.5, a[-1, 0, 1] + 0.5, a[0, 0, 1] - 0.5)
    return z, g, ct, e


def draw(data, out, angle=None, transfer=False):
    first = angle is None
    if transfer:
        from transfer import dense, trials

        assert angle is not None
        folder = out / "cross_scroll"
        rows = json.loads((folder / "transfer.json").read_text())["rows"]
        series = [
            (name, dense(ref), ~k)
            for name, t, _, _, k, ref in trials(data)
            if t == angle
        ]
        vol = Volume(data / "ct1447/0")
        methods = ["plate", "smooth", "wide"]
        captions = ["Thin plate", "Single pass", "Wide + projection"]
    else:
        folder = out / (
            ("v3" if (out / "v3").is_dir() else "phase3") if first else "directions"
        )
        rows = json.loads(
            (folder / ("holdout.json" if first else "rotation.json")).read_text()
        )["rows"]
        series = (
            [(label, p, s) for label, p, s, _ in crops(data)]
            if first
            else [(label, p, s) for label, t, p, s, _ in regions(data) if t == angle]
        )
        vol = Volume(data / "ct211/0")
        methods = (
            ["plate", "smooth", "adaptive"] if first else ["plate", "project", "wide"]
        )
        captions = (
            ["Thin plate", "Single pass", "Four updates"]
            if first
            else ["Thin plate", "Projected single pass", "Wide + projection"]
        )
    bg = "#f5f7fa"
    ink = "#142f45"
    N = len(series)
    fig = plt.figure(figsize=(15.6, 2.57 * N + 2.6), facecolor=bg)
    gs = fig.add_gridspec(
        N,
        6,
        left=0.09,
        right=0.978,
        top=1 - 1.85 / (N * 2.57 + 2.6),
        bottom=0.84 / (N * 2.57 + 2.6),
        wspace=0.11,
        hspace=0.52,
    )
    fig.text(
        0.032,
        1 - 0.48 / (N * 2.57 + 2.6),
        ("PHerc1447   /   w062   /   " if transfer else "PHerc0211   /   ")
        + (
            "Three reserved extensions"
            if first
            else "Growth from the "
            + ["top", "right", "bottom", "left"][angle]
            + " edge"
        ),
        weight="bold",
        fontsize=23,
        color=ink,
    )
    fig.text(
        0.032,
        1 - 0.86 / (N * 2.57 + 2.6),
        "No supplied correction points     •     Score out of 100     •     Fewer flags are better     •     CT sampled on each predicted surface and at the same XY slice",
        size=12,
        color="#416277",
    )
    for h, (label, p, s) in enumerate(series):
        z, g, ct, e = context(vol, p, s)
        lo, hi = np.percentile(ct, [1, 99])
        i, j = np.where(s)
        sy, sx = np.mgrid[i.min() : i.max() : 210j, j.min() : j.max() : 270j]
        box = gs[h, 0].get_position(fig)
        fig.text(0.031, box.y1 - 0.037, label, weight="bold", color=ink, size=20)
        fig.text(0.031, box.y1 - 0.057, f"z {z}", size=9, color=ink)
        for b, method in enumerate(methods):
            name = label + ("" if first else str(angle)) + "_" + method + ".tifxyz"
            q = read(folder / name)[0]
            row = next(
                r
                for r in rows
                if r["case"] == label
                and r["method"] == method
                and r.get("turns") == angle
            )
            texture = vol.sample(
                np.stack(
                    [
                        map_coordinates(t, [sy, sx], order=1)
                        for t in q.transpose(2, 0, 1)
                    ],
                    -1,
                )
            )
            ax = fig.add_subplot(gs[h, 2 * b])
            ax.imshow(texture, cmap="gray", vmin=lo, vmax=hi)
            xy = fig.add_subplot(gs[h, 2 * b + 1])
            xy.imshow(ct, cmap="gray", extent=e, vmin=lo, vmax=hi)
            for seg, color, w in [
                (g, "#14ebf1", 3.4),
                (paths(q, s, z), "#ff731a", 1.55),
            ]:
                xy.add_collection(LineCollection(seg, colors=color, linewidths=w))
            xy.set_xlim(*e[:2])
            xy.set_ylim(*e[2:])
            for a in [ax, xy]:
                a.set_axis_off()
            pos = gs[h, 2 * b].get_position(fig)
            pos2 = gs[h, 2 * b + 1].get_position(fig)
            center = 0.5 * (pos.x0 + pos2.x1)
            if h == 0:
                fig.text(
                    center,
                    pos.y1 + 0.28 / (N * 2.57 + 2.6),
                    captions[b],
                    color=ink,
                    weight="bold",
                    ha="center",
                    size=14,
                )
            fig.text(
                center,
                pos.y0 - 0.24 / (N * 2.57 + 2.6),
                f"{100 * row['score']:.2f}    /    {row['wrong_cells']} flagged of {row['cells']}",
                color=ink,
                weight="bold",
                ha="center",
                size=11,
            )
    fig.text(
        0.032,
        0.22 / (N * 2.57 + 2.6),
        (
            "Vesuvius Challenge • Angelotti et al. • public w062 mesh • CC BY-NC 4.0 • 8.64 µm voxels"
            if transfer
            else "Vesuvius Challenge • Angelotti et al. • mesh by nestorvfx • CC BY-NC 4.0 • 9.362 µm voxels"
        ),
        size=10,
        color="#416277",
    )
    fig.text(
        0.686,
        0.22 / (N * 2.57 + 2.6),
        "━  Reference",
        color="#007384",
        size=11,
        weight="bold",
    )
    fig.text(
        0.826,
        0.22 / (N * 2.57 + 2.6),
        "━  Predicted mesh",
        color="#bd4e08",
        size=11,
        weight="bold",
    )
    fig.savefig(folder / ("reserved.png" if first else f"edge_{angle}.png"), dpi=150)
    plt.close(fig)


def report(out):
    rows = json.loads((out / "directions/rotation.json").read_text())["rows"]
    with (out / "directions/all_trials.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[k for k in rows[0] if k not in ("times_ms", "keys")],
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)
    for m in METHODS:
        d = [r for r in rows if r["method"] == m]
        print(
            m,
            round(np.mean([r["score"] * 100 for r in d]), 3),
            sum(r["wrong_cells"] for r in d),
        )


if __name__ == "__main__":
    data, out = map(Path, sys.argv[1:])
    report(out)
    for a in [None, 0, 1, 2, 3]:
        draw(data, out, a)
