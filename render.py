"""Render triangulated mesh intersections, CT intensity on the surface and errors."""

import os

os.environ.setdefault("MPLCONFIGDIR", os.path.abspath(".mplcache"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from scipy.ndimage import map_coordinates
import numpy as np
from pathlib import Path
import json
import sys
from meshio_local import read, Volume
from metrics import evaluate


def paths(grid, s, z):
    ok = s[:-1, :-1] & s[1:, :-1] & s[:-1, 1:] & s[1:, 1:]
    a, b, c, d = [
        y[ok] for y in [grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]]
    ]
    tri = np.concatenate([np.stack(t, 1) for t in [(a, b, c), (a, c, d)]])
    t = np.roll(tri, 1, axis=1)
    cross = (tri[:, :, 2] < z) != (t[:, :, 2] < z)
    left, r = tri[cross], t[cross]
    pts = left + (r - left) * ((z - left[:, 2]) / (r[:, 2] - left[:, 2]))[:, None]
    return pts[:, :2].reshape(-1, 2, 2)


def render(data, out):
    fig = plt.figure(figsize=(15.6, 14.5), facecolor="#f7f8fa")
    layout = fig.add_gridspec(
        4,
        6,
        left=0.045,
        right=0.977,
        top=0.862,
        bottom=0.097,
        wspace=0.13,
        hspace=0.48,
        width_ratios=[1, 1, 1, 1, 1.32, 1.32],
    )
    fig.text(
        0.045,
        0.954,
        "Can local CT profiles recover a missing sheet?",
        fontsize=25,
        weight="bold",
        color="#102c41",
    )
    fig.text(
        0.045,
        0.925,
        "Real Herculaneum scans   /   9.362 µm voxels   /   Same target and intensity scale within each pair",
        fontsize=13,
        color="#385467",
    )
    cases = ["hole", "extension", "pherc0211__4_hole_2.3mm", "pherc0211__5_hole_1.8mm"]
    for row, case in enumerate(cases):
        folder = (
            data
            / "repo"
            / (
                "examples/" + case + "_1.9mm"
                if row < 2
                else "benchmark/finetune_pherc0211/cases/" + case
            )
        )
        vol = Volume(data / ("ct/0" if row < 2 else "ct211/0"))
        ref = np.load(folder / "arrays.npz")
        p, n, s = ref["P"], ref["N"], ref["S"]
        info = json.loads((out / (case + ".json")).read_text())
        cfg = info["case"]
        z = round(np.median(p[s, 2]))
        g = paths(p, s, z)
        center = g.mean((0, 1))
        span = max(48, np.abs(g - center).max() + 12)
        x0, y0 = np.floor(center - span).astype(int)
        size = int(2 * span + 1)
        y, x = np.mgrid[y0 : y0 + size, x0 : x0 + size]
        # Leave any uncollected context blank, never interpret it as scan intensity.
        ct = np.full(x.shape, np.nan)
        keys = (y // 128) * 1000 + x // 128
        for key in np.unique(keys):
            m = keys == key
            if (vol.path / f"{z // 128}/{key // 1000}/{key % 1000}").exists():
                ct[m] = vol.sample(np.stack([x[m], y[m], z * np.ones_like(y[m])], -1))
        low, high = np.nanpercentile(ct, [1, 99])
        i, j = np.where(s)
        sy, sx = np.mgrid[i.min() : i.max() : 200j, j.min() : j.max() : 200j]
        axes = [fig.add_subplot(layout[row, h]) for h in range(6)]
        title = [
            "PHerc0139   /   w059   /   Development hole",
            "PHerc0139   /   w056   /   Held-out extension",
            "PHerc0211   /   Hole 4   /   Cross-scroll",
            "PHerc0211   /   Hole 5   /   Cross-scroll",
        ][row]
        for b, method in enumerate(["plate", "smooth"]):
            q, v, _ = read(out / (case + "_" + method + ".tifxyz"))
            result, err, wrong = evaluate(p, n, s, q, v, cfg["spacing_vox"])
            mesh = np.stack(
                [map_coordinates(a, [sy, sx], order=1) for a in q.transpose(2, 0, 1)],
                -1,
            )
            image = vol.sample(mesh)
            axes[b].imshow(image, cmap="gray", vmin=low, vmax=high)
            e = abs(err[i.min() : i.max() + 1, j.min() : j.max() + 1])
            heat = axes[2 + b].imshow(
                e, cmap="magma", vmin=0, vmax=8, interpolation="nearest"
            )
            ax = axes[4 + b]
            ax.imshow(
                ct,
                cmap="gray",
                vmin=low,
                vmax=high,
                extent=(x0 - 0.5, x0 + size - 0.5, y0 + size - 0.5, y0 - 0.5),
            )
            ax.add_collection(LineCollection(g, colors="#00e7f1", lw=2.7))
            ax.add_collection(LineCollection(paths(q, s, z), colors="#ff7d32", lw=1.3))
            axes[2 + b].text(
                0.5,
                -0.095,
                f"{result['wrong_cells']:,} flagged",
                ha="center",
                transform=axes[2 + b].transAxes,
                fontsize=10,
            )
        for h, ax in enumerate(axes):
            ax.set_axis_off()
            if row == 0:
                ax.set_title(
                    [
                        "Plate · CT",
                        "Repair · CT",
                        "Plate · error",
                        "Repair · error",
                        "Plate · XY",
                        "Repair · XY",
                    ][h],
                    fontsize=12,
                    pad=28,
                    weight="bold",
                )
        fig.text(
            0.045,
            axes[0].get_position().y1 + 0.008,
            title
            + "     •     "
            + str(s.sum())
            + " target cells     •     z = "
            + str(z),
            fontsize=10.5,
            color="#14354c",
            weight="bold",
        )
    bar = fig.colorbar(
        heat,
        cax=fig.add_axes([0.047, 0.052, 0.215, 0.009]),
        orientation="horizontal",
        ticks=[0, 2, 4, 6, 8],
    )
    bar.ax.set_xticklabels(["0", "2", "4", "6", "8+"])
    bar.outline.set_visible(False)
    fig.text(0.274, 0.052, "Absolute normal error in voxels", fontsize=10)
    fig.text(0.54, 0.052, "━  Reference", color="#007889", weight="bold", fontsize=11)
    fig.text(0.65, 0.052, "━  Candidate", color="#c3500c", weight="bold", fontsize=11)
    fig.text(0.76, 0.052, "White margins lack CT coverage.", fontsize=10)
    fig.text(
        0.045,
        0.012,
        "Source: Vesuvius Challenge • Angelotti et al. • reference meshes and benchmark by nestorvfx • CC BY-NC 4.0 • rendered from CT and mesh coordinates",
        fontsize=9,
        color="#466071",
    )
    fig.savefig(out / "comparison.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
