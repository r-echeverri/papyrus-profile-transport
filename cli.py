"""Produce a new patch with no in-place changes."""

import argparse
from pathlib import Path
from PIL import Image
import numpy as np
from meshio_local import read, write, Volume
from transport import reconstruct, detect


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sheet", type=Path)
    ap.add_argument(
        "level", type=Path, help="local CT level in the mesh coordinate frame"
    )
    ap.add_argument("output", type=Path)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--area", type=Path, help="binary mask, white for missing or suspect vertices"
    )
    group.add_argument(
        "--auto",
        action="store_true",
        help="experimental long-edge detector, enclosed jumps only",
    )
    ap.add_argument(
        "--known", type=Path, help="optional white anchors, exclusive of area"
    )
    group.add_argument(
        "--scan",
        action="store_true",
        help="experimental tiled drift check with review masks",
    )
    ap.add_argument(
        "--spacing",
        type=float,
        default=12.0,
        help="nominal winding spacing in voxels for --scan",
    )
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument(
        "--project",
        action="store_true",
        help="apply metric projection once after registration",
    )
    mode.add_argument(
        "--wide", action="store_true", help="use half-width 24 and metric projection"
    )
    ap.add_argument(
        "--policy",
        choices=["distance", "disagreement"],
        default="disagreement",
        help="placement rule for --suggest",
    )
    mode.add_argument(
        "--adaptive",
        action="store_true",
        help="four-pass transport for larger marked extensions",
    )
    ap.add_argument(
        "--suggest", type=Path, help="write seven candidate points to a fresh CSV"
    )
    ap.add_argument(
        "--points", type=Path, help="CSV with measured x,y,z and target row,col"
    )
    args = ap.parse_args()
    if args.output.exists():
        ap.error("output must be a new directory")
    if not args.area and (
        args.known
        or args.adaptive
        or args.project
        or args.wide
        or args.suggest
        or args.points
    ):
        ap.error("use these options with --area")
    if args.suggest and (not args.adaptive or args.suggest.exists()):
        ap.error("--suggest requires --adaptive and a new CSV path")
    if args.suggest and args.points:
        ap.error("separate suggestion and correction runs")

    p, v, m = read(args.sheet)

    def mask(path):
        a = np.asarray(Image.open(path).convert("L")) > 0
        if a.shape != v.shape:
            ap.error("wrong mask shape")
        return a

    if args.scan:
        from drift import scan

        q, edits, checked, review, skipped = scan(
            p, v, Volume(args.level), args.spacing
        )
        write(args.output, q, v, m)
        for name, a in [("edits", edits), ("checked", checked), ("review", review)]:
            Image.fromarray(a.astype("uint8") * 255).save(args.output / (name + ".png"))
        print(
            f"{edits.sum()} edits, {review.sum()} cells marked for review, {checked.sum()} checked, {skipped} incomplete tiles skipped"
        )
        return
    s = detect(p, v) if args.auto else mask(args.area)
    k = mask(args.known) if args.known else (v & ~s)
    if (k & ~v).any() or (k & s).any():
        ap.error("invalid or overlapping anchors")
    if s.sum() > 16384:
        ap.error("use a smaller patch, maximum 16,384 target vertices")
    if args.points:
        from guide import apply_points, validate_review

        validate_review(args.points, p, k, s, Volume(args.level))
        p, k, s = apply_points(args.points, p, k, s)
        v |= k
    if s.any():
        from advance import adaptive

        vol = Volume(args.level)
        if args.wide or args.project:
            from wide import extend, polish

            q = polish(extend(p, k, s, vol, 24 if args.wide else 15), k, s)
        else:
            q = (adaptive if args.adaptive else reconstruct)(p, k, s, vol)
        if args.suggest:
            from guide import recommend

            print(
                recommend(args.suggest, p, k, s, q, vol, policy=args.policy),
                "candidate points",
            )
        p[s] = q[s]
    write(args.output, p, v | s, m)
    print(f"{s.sum()} vertices targeted, {k.sum()} anchors fixed")


if __name__ == "__main__":
    main()
