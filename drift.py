"""Re-predict a patch independently of its interior and gate coherent corrections."""

import numpy as np
from scipy import ndimage as ndi
from transport import reconstruct, normals


def proposals(draft, free, valid, vol):
    k = valid & ~free
    bridge = reconstruct(draft, k, free, None, "plate")
    estimate = reconstruct(draft, k, free, vol)
    n = normals(bridge, valid)
    gap = np.sum((draft - estimate) * n, axis=2)
    geom = np.sum((draft - bridge) * n, axis=2)
    return bridge, estimate, gap, geom


def gate(gap, geom, area, spacing):
    """Only propagate a sign supported by both models around a common seed."""
    result = np.zeros_like(area)
    for sign in (1, -1):
        a, b = sign * gap / spacing, sign * geom / spacing
        core = (a > 0.54) & (b > 0.36) & area
        cc, n = ndi.label(core)
        seeds = (np.bincount(cc.ravel())[cc] >= 5) & core
        if not seeds.any():
            continue
        support = (a > 0.17) & area
        result |= ndi.binary_propagation(seeds, mask=support)
    return result


def guarded(draft, free, valid, vol, spacing):
    if spacing <= 0 or not np.isfinite(spacing):
        raise ValueError("winding spacing must be positive")
    bridge, estimate, gap, geom = proposals(draft, free, valid, vol)
    edit = gate(gap, geom, free, spacing)
    out = draft.copy()
    out[edit] = estimate[edit]
    return out, edit


def scan(draft, valid, vol, spacing, core=12, collar=4):
    """Single tiling. Each complete core is predicted from an unedited perimeter."""
    out = draft.copy()
    inspected = np.zeros_like(valid)
    edits = np.zeros_like(valid)
    skipped = 0
    warnings = np.zeros_like(valid)
    for row in range(collar, len(draft) - core - collar + 1, core):
        for col in range(collar, valid.shape[1] - core - collar + 1, core):
            sl = np.s_[
                row - collar : row + core + collar, col - collar : col + core + collar
            ]
            if not valid[sl].all():
                skipped += 1
                continue
            area = np.zeros_like(valid[sl])
            area[collar:-collar, collar:-collar] = True
            try:
                patch, edit, drift = checked(draft[sl], area, valid[sl], vol, spacing)
            except FileNotFoundError:
                # Sparse CT stores may cover the target but not every context tile.
                # Report the gap in checked.png and never fabricate its voxels.
                skipped += 1
                continue
            if drift > 0.80:
                warnings[sl] |= area
            out[sl][edit] = patch[edit]
            inspected[sl] |= area
            edits[sl] |= edit
    return out, edits, inspected, warnings, skipped


def crossing_warning(p, vol, spacing):
    """Compare opposite edge bands after integrating a CT-derived relative shift.
    No absolute layer can be inferred here. Never use this warning alone for edits.
    """
    from transport import integrate

    valid = np.ones(p.shape[:2], bool)
    n = ndi.gaussian_filter(normals(p, valid), (2.0, 2.0, 0))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-8)
    solve = valid.copy()
    solve[len(p) // 2, p.shape[1] // 2] = False
    ray = p[valid, None] + n[valid, None] * np.arange(-12, 13)[None, :, None]
    prof = ndi.gaussian_filter1d(vol.sample(ray), 0.8, axis=1)
    d = np.zeros_like(valid, dtype=float)
    d[solve] = integrate(prof, valid, solve, False, "smooth")
    drift = max(abs(np.median(x[:3]) - np.median(x[-3:])) for x in (d, d.T))
    return float(drift / spacing)


def checked(draft, free, valid, vol, spacing):
    if spacing <= 0 or not np.isfinite(spacing):
        raise ValueError("invalid spacing")
    drift = crossing_warning(draft[2:-2, 2:-2], vol, spacing)
    if drift > 0.80:
        return draft.copy(), np.zeros_like(valid), drift
    q, edit = guarded(draft, free, valid, vol, spacing)
    return q, edit, drift
