"""CSV point requests and re-solving from measured XYZ correspondences."""

import csv
import numpy as np
from anchors import choose, priority


def recommend(path, p, k, s, initial, vol, count=7, policy="disagreement"):
    from transport import reconstruct

    spread = None
    if policy == "disagreement":
        base = reconstruct(p, k, s, vol).astype("f4")
        spread = priority(base, initial.astype("f4"), s)
    elif policy != "distance":
        raise ValueError("Unknown policy")
    points = choose(k, s, count, spread)
    with path.open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["rank", "row", "col", "draft_x", "draft_y", "draft_z", "x", "y", "z"]
        )
        for rank, (i, j) in enumerate(points, 1):
            writer.writerow([rank, i, j, *initial[i, j], "", "", ""])
    return len(points)


def validate_review(path, p, k, s, vol):
    """Reject stale review exports. Plain hand-entered CSV uses the legacy format."""
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if "state" not in (reader.fieldnames or []):
            return
        rows = list(reader)
    from advance import adaptive
    from controls import directions

    q = adaptive(p, k, s, vol).astype("f4")
    n = directions(q, k | s)
    seen = set()
    for row in rows:
        i, j = int(row["row"]), int(row["col"])
        if not (0 <= i < len(s) and 0 <= j < s.shape[1] and s[i, j]) or (i, j) in seen:
            raise ValueError("invalid review index")
        seen.add((i, j))
        draft = [float(row["draft_" + c]) for c in "xyz"]
        if not np.allclose(q[i, j], draft, rtol=0, atol=0.002):
            raise ValueError("review belongs to a different draft")
        xyz = [row[c].strip() for c in "xyz"]
        if row["state"] in ("unreviewed", "skipped") and not any(xyz):
            continue
        d = int(row["offset_vox"])
        if (
            row["state"] != "confirmed"
            or abs(d) > 15
            or not np.allclose(
                np.asarray(xyz, float), q[i, j] + d * n[i, j], rtol=0, atol=0.003
            )
        ):
            raise ValueError("inconsistent point in review export")


def apply_points(path, p, k, s):
    given = p.copy()
    known = k.copy()
    target = s.copy()
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            xyz = [row[c].strip() for c in "xyz"]
            if not any(xyz):
                continue
            i, j = int(row["row"]), int(row["col"])
            if not 0 <= i < len(p) or not 0 <= j < p.shape[1] or not target[i, j]:
                raise ValueError("duplicate point or outside target")
            coord = np.asarray(xyz, float)
            if not np.isfinite(coord).all() or (coord < 0).any():
                raise ValueError("invalid point")
            given[i, j] = coord
            known[i, j] = True
            target[i, j] = False
    return given, known, target
