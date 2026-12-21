"""NumPy port of nestorvfx's local triangle search (MIT, UPSTREAM_LICENSE.txt).
Use double precision cKDTree instead of GPU nearest-node search.
"""

import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage
from upstream_score import summary


def dot(a, b):
    return (a * b).sum(-1)


def evaluate(p, n, s, q, v, spacing, pitch=9.362, geometry=True):
    q = q.astype(float)
    pts = p[s].astype(float)
    rc = np.argwhere(v)[cKDTree(q[v]).query(pts)[1]]
    offsets = np.indices((4, 4)).reshape(2, -1).T - 2
    i, j = (rc[:, None] + offsets).transpose(2, 0, 1)
    good = (i >= 0) & (j >= 0) & (i < v.shape[0] - 1) & (j < v.shape[1] - 1)
    i = i.clip(0, v.shape[0] - 2)
    j = j.clip(0, v.shape[1] - 2)
    good &= v[i, j] & v[i + 1, j] & v[i, j + 1] & v[i + 1, j + 1]
    a = q[i, j]
    b = q[i + 1, j]
    c = q[i + 1, j + 1]
    d = q[i, j + 1]
    x = pts[:, None]
    best = np.full(len(x), np.inf)
    closest = np.zeros_like(pts)

    def consider(t, ok):
        dist = np.where(ok, dot(t - x, t - x), np.inf)
        k = dist.argmin(1)
        rows = np.arange(len(x))
        sel = dist[rows, k] < best
        best[sel] = dist[rows, k][sel]
        closest[sel] = t[rows, k][sel]

    for u, w in [(a, b), (b, c), (c, d), (d, a), (a, c)]:
        h = w - u
        consider(
            u
            + h * (dot(x - u, h) / np.maximum(dot(h, h), 1e-20)).clip(0, 1)[..., None],
            good,
        )
    for u, w in [(b, c), (c, d)]:
        e, f = u - a, w - a
        normal = np.cross(e, f)
        den = dot(normal, normal)
        inside = den > 1e-18
        for left, r in [(a, u), (u, w), (w, a)]:
            inside &= dot(normal, np.cross(r - left, x - left)) >= 0
        consider(
            x - normal * (dot(normal, x - a) / np.maximum(den, 1e-20))[..., None],
            good & inside,
        )
    offset = closest - pts
    err = np.full(s.shape, np.nan)
    covered = np.zeros_like(s)
    err[s] = dot(offset, n[s])
    covered[s] = np.isfinite(best) & (
        np.linalg.norm(offset - err[s, None] * n[s], axis=-1) <= 3
    )
    res = summary(dict(error=err, covered=covered), s, spacing)
    wrong = s & (~covered | (abs(err) >= spacing / 2))
    if not geometry:
        res.update(
            wrong_cells=int(wrong.sum()), mean_distance_vox=float(np.sqrt(best).mean())
        )
        return res, err, wrong
    cells = s[:-1, :-1] & s[1:, :-1] & s[1:, 1:] & s[:-1, 1:]

    def area(t):
        z = t.astype(float)
        a, b, c, d = [
            a[cells] for a in (z[:-1, :-1], z[1:, :-1], z[1:, 1:], z[:-1, 1:])
        ]
        return (
            sum(
                np.linalg.norm(np.cross(e - a, f - a), axis=1).sum()
                for e, f in [(b, c), (c, d)]
            )
            * 0.5
            * (pitch / 1000) ** 2
        )

    # Interior edge-length tail and adjacent facet orientations quantify roughness.
    edges = []
    angles = []
    norm = np.cross(q[1:, :-1] - q[:-1, :-1], q[:-1, 1:] - q[:-1, :-1])
    norm /= np.maximum(np.linalg.norm(norm, axis=-1, keepdims=True), 1e-10)
    for k in [0, 1]:
        t = np.moveaxis(s, k, 0)
        z = np.moveaxis(cells, k, 0)
        edges.extend(
            np.linalg.norm(np.diff(np.moveaxis(q, k, 0), axis=0), axis=-1)[
                t[1:] & t[:-1]
            ]
        )
        u = np.moveaxis(norm, k, 0)
        angles.extend(
            np.degrees(np.arccos(dot(u[1:], u[:-1]).clip(-1, 1)))[z[1:] & z[:-1]]
        )
    res.update(
        wrong_cells=int(wrong.sum()),
        wrong_regions=int(ndimage.label(wrong)[1]),
        area_mm2=area(q),
        reference_mm2=area(p),
        p95_edge_vox=float(np.percentile(edges, 95)),
        p95_bend_deg=float(np.percentile(angles, 95)),
        mean_distance_vox=float(np.sqrt(best).mean()),
    )
    return res, err, wrong
