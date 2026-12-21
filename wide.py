"""Development experiment. Vary profile length and use a soft metric projection."""

import numpy as np
from scipy.ndimage import gaussian_filter1d
from transport import normals, integrate, reconstruct
from scipy.ndimage import binary_dilation
from advance import metric_project, fair


def extend(p, k, s, vol, radius=24, variant="smooth", amount=1.0):
    q = reconstruct(p, k, s, vol, "plate").astype(float)
    n = normals(q, k | s)
    reg = binary_dilation(s) & (k | s)
    if (np.linalg.norm(n[reg], axis=-1) < 0.9).any():
        raise ValueError("degenerate normal")
    ray = q[reg, None] + n[reg, None] * np.arange(-radius, radius + 1)[None, :, None]
    profiles = gaussian_filter1d(vol.sample(ray), 0.8, axis=1)
    d = integrate(profiles, reg, s, False, variant)
    q[s] += amount * n[s] * d[:, None]
    return q


def polish(q, k, s):
    return metric_project(fair(q.astype(float), k | s, s, s.astype(float), 1.0), k, s)
