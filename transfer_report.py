"""Summarize native-vertex transfer scores and export every CT comparison."""

from pathlib import Path
import csv
import json
import sys
import numpy as np
from comparisons import draw
from rotation import METHODS


def report(data, root):
    out = root / "cross_scroll"
    rec = json.loads((out / "transfer.json").read_text())
    rows = rec["rows"]
    assert len(rows) == 80 and all(r["cells"] == 117 for r in rows)
    assert len({(r["case"], r["turns"], r["method"]) for r in rows}) == 80
    with (out / "native.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[key for key in rows[0] if key not in ["keys", "times_ms"]],
            extrasaction="ignore",
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(rows)
    print("peak", rec["process_peak_MiB"])
    for m in METHODS:
        t = [r for r in rows if r["method"] == m]
        base = [r for r in rows if r["method"] == "plate"]
        print(
            m,
            "wins",
            sum(r["score"] > b["score"] for r, b in zip(t, base)),
            "flags",
            sum(r["wrong_cells"] for r in t),
            "ms",
            round(np.median([r["ms"] for r in t]), 2),
            "means",
            [
                (k, round(np.mean([r[k] for r in t]), 6))
                for k in [
                    "score",
                    "score_at_10",
                    "score_at_16",
                    "mean_distance_vox",
                    "within_1vox",
                    "p95_bend_deg",
                ]
            ],
        )
    for label in "JKLM":
        print(
            label,
            [
                round(
                    100
                    * np.mean(
                        [
                            r["score"]
                            for r in rows
                            if r["case"] == label and r["method"] == m
                        ]
                    ),
                    3,
                )
                for m in METHODS
            ],
        )
    for angle in range(4):
        draw(data, root, angle, transfer=True)


if __name__ == "__main__":
    report(*map(Path, sys.argv[1:]))
