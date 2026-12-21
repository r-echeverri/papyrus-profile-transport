"""CT surface, central XY cut and registered geometric error for all three extensions."""

import json
import sys
from pathlib import Path
from render import paths, plt, LineCollection
from meshio_local import read, Volume
from evaluate2 import allcases
from metrics import evaluate
import numpy as np
from scipy.ndimage import map_coordinates


def make(data, out, guided=False):
    labels = ("unguided", "guided") if guided else ("first", "updated")
    methods = ("adaptive", "disagreement") if guided else ("smooth", "adaptive")
    fig = plt.figure(figsize=(15, 13.5), facecolor="#f7f8fb")
    grid = fig.add_gridspec(
        3, 6, left=0.045, right=0.96, top=0.855, bottom=0.102, wspace=0.08, hspace=0.48
    )
    fig.text(
        0.045,
        0.95,
        "What changed with seven simulated corrections?"
        if guided
        else "How much of the sheet did the solver recover?",
        size=23,
        weight="bold",
        color="#102b46",
    )
    fig.text(
        0.045,
        0.917,
        "PHerc0211   /   Both scores exclude the seven supplied reference vertices, shown in green on the right-hand error map"
        if guided
        else "PHerc0211   /   9.362 µm voxels   /   No extra reference points   /   One pass compared with four geometry updates",
        size=12,
        color="#3e5769",
    )
    for h, folder in enumerate(allcases(data)[2:5]):
        name = folder.name
        truth = np.load(folder / "arrays.npz")
        p, s, n = truth["P"], truth["S"], truth["N"]
        spacing = json.loads((folder / "case.json").read_text())["spacing_vox"]
        vol = Volume(data / "ct211/0")
        z = round(np.median(p[s, 2]))
        g = paths(p, s, z)
        center = g.mean((0, 1))
        span = max(48, np.abs(g - center).max() + 12)
        x0, y0 = np.floor(center - span).astype(int)
        size = int(2 * span + 1)
        y, x = np.mgrid[y0 : y0 + size, x0 : x0 + size]
        ct = vol.sample(np.stack([x, y, z * np.ones_like(x)], -1))
        low, high = np.percentile(ct, [1, 99])
        i, j = np.where(s)
        sy, sx = np.mgrid[i.min() : i.max() : 330j, j.min() : j.max() : 330j]
        inside = map_coordinates(s.astype(float), [sy, sx], order=1) > 0.999
        axes = [fig.add_subplot(grid[h, a]) for a in range(6)]
        label = [
            "01    Extension from one edge",
            "02    Same target with two trusted edges",
            "03    Separate edge region",
        ][h]
        for b, method in enumerate(methods):
            q, v, _ = read(out / f"{name}_{method}.tifxyz")
            sel = s.copy()
            if guided:
                pts = next(
                    r["points"]
                    for r in json.loads((out / "pins.json").read_text())
                    if r["case"] == name
                    and r["count"] == 7
                    and r["rule"] == "disagreement"
                )
                rows, cols = np.asarray(pts).T
                sel[rows, cols] = False
                if b == 1:
                    axes[b + 2].scatter(
                        cols - j.min(),
                        rows - i.min(),
                        s=25,
                        c="#50ff8b",
                        edgecolor="#102b46",
                        linewidth=0.65,
                        zorder=5,
                    )
            m, err, wrong = evaluate(p, n, sel, q, v, spacing)
            tex = np.full(sy.shape, np.nan)
            mesh = np.stack(
                [map_coordinates(a, [sy, sx], order=1) for a in q.transpose(2, 0, 1)],
                -1,
            )
            tex[inside] = vol.sample(mesh[inside])
            aspect = (i.max() - i.min()) / (j.max() - j.min())
            axes[b].imshow(tex, cmap="gray", vmin=low, vmax=high, aspect=aspect)
            img = axes[b + 2].imshow(
                abs(err[i.min() : i.max() + 1, j.min() : j.max() + 1]),
                cmap="magma",
                vmin=0,
                vmax=10,
                interpolation="nearest",
            )
            ax = axes[b + 4]
            ax.imshow(
                ct,
                cmap="gray",
                vmin=low,
                vmax=high,
                extent=(x0 - 0.5, x0 + size - 0.5, y0 + size - 0.5, y0 - 0.5),
            )
            for seg, color, width in [
                (g, "#24f6ff", 2.7),
                (paths(q, s, z), "#fe863c", 1.4),
            ]:
                ax.add_collection(LineCollection(seg, colors=color, linewidths=width))
            axes[b + 2].text(
                0.5,
                -0.097,
                f"{m['wrong_cells']:,} flagged",
                transform=axes[b + 2].transAxes,
                ha="center",
                fontsize=10,
                color="#334d60",
            )
            axes[b].text(
                0.5,
                -0.097,
                f"Score   {m['score'] * 100:.2f}",
                transform=axes[b].transAxes,
                ha="center",
                fontsize=10,
                weight="bold",
                color="#143452",
            )
        for j, ax in enumerate(axes):
            ax.set_axis_off()
            if h == 0:
                ax.set_title(
                    [
                        f"Surface · {labels[0]}",
                        f"Surface · {labels[1]}",
                        f"Error · {labels[0]}",
                        f"Error · {labels[1]}",
                        f"XY · {labels[0]}",
                        f"XY · {labels[1]}",
                    ][j],
                    fontsize=12,
                    pad=36,
                    weight="bold",
                    color="#183952",
                )
        fig.text(
            0.045,
            grid[h, 0].get_position(fig).y1 + 0.008,
            label + f"      /      {s.sum():,} vertices      /      z = {z}",
            size=11,
            weight="bold",
            color="#17455d",
        )
    bar = fig.colorbar(
        img,
        cax=fig.add_axes([0.045, 0.053, 0.20, 0.009]),
        orientation="horizontal",
        ticks=[0, 2, 4, 6, 8, 10],
    )
    bar.ax.set_xticklabels(["0", "2", "4", "6", "8", "10+"])
    bar.outline.set_visible(False)
    fig.text(0.257, 0.051, "Absolute normal error in voxels", fontsize=10)
    fig.text(0.54, 0.052, "━  Reference", color="#007889", weight="bold", fontsize=11)
    fig.text(0.66, 0.052, "━  Prediction", color="#bc4c0b", weight="bold", fontsize=11)
    fig.text(
        0.045,
        0.012,
        "Vesuvius Challenge • Angelotti et al. • reference cases by nestorvfx • CC BY-NC 4.0 • Flags include missing coverage and errors of at least half a winding.",
        size=9,
        color="#466071",
    )
    fig.savefig(out / ("guidance.png" if guided else "extensions.png"), dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    make(*map(Path, sys.argv[1:]))
    make(*map(Path, sys.argv[1:]), guided=True)
