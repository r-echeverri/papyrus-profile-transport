"""Patch-scale TIFXYZ I/O and bounded local Zarr v2 sampling."""

import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates


def read(path):
    p = Path(path)
    meta = json.loads((p / "meta.json").read_text())
    xyz = np.stack(
        [np.asarray(Image.open(p / (c + ".tif")), dtype="f4") for c in "xyz"], -1
    )
    if xyz.ndim != 3 or "scale" not in meta:
        raise ValueError("expected a TIFXYZ segment with scale")
    return xyz, np.isfinite(xyz).all(-1) & (xyz >= 0).all(-1), meta


def write(path, xyz, valid, meta):
    out = Path(path)
    if not valid.any() or not np.isfinite(xyz[valid]).all() or (xyz[valid] < 0).any():
        raise ValueError("empty mesh or invalid coordinates")
    out.mkdir(parents=True, exist_ok=False)
    a = np.where(valid[..., None], xyz, -1).astype("f4")
    for c, plane in zip("xyz", a.transpose(2, 0, 1)):
        Image.fromarray(plane).save(out / (c + ".tif"))
    info = dict(
        meta,
        format="tifxyz",
        type="seg",
        bbox=[a[valid].min(0).tolist(), a[valid].max(0).tolist()],
    )
    (out / "meta.json").write_text(json.dumps(info, indent=2) + "\n")


class Volume:
    """XYZ points in level coordinates. One bounded ZYX slab, no implicit padding."""

    def __init__(self, path):
        self.path = Path(path)
        self.meta = json.loads((self.path / ".zarray").read_text())
        self.chunk = np.array(self.meta["chunks"])
        self.shape = np.array(self.meta["shape"])
        self.dt = np.dtype(self.meta["dtype"])
        if len(self.shape) != 3 or self.meta["order"] != "C":
            raise ValueError("expected a C-order ZYX level")
        self.keys = set()

    def sample(self, xyz):
        q = xyz[..., ::-1]
        if not np.isfinite(q).all():
            raise ValueError("nonfinite samples")
        p = q.reshape(-1, 3)
        lo = np.floor(p.min(0)).astype(int)
        hi = np.floor(p.max(0)).astype(int) + 2
        if (
            (lo < 0).any()
            or (hi > self.shape).any()
            or int(np.prod(hi - lo)) * self.dt.itemsize > 128 * 2**20
        ):
            raise ValueError("sample outside CT or slab >128 MiB. Use smaller patches.")
        block = np.empty(hi - lo, self.dt)
        # Only chunks touched by trilinear interpolation. Missing data must not masquerade as air.
        ix = np.floor(p).astype(int)
        flat = np.ravel_multi_index(
            (ix // self.chunk).T, (self.shape + self.chunk - 1) // self.chunk
        )
        stride = np.cumprod(
            [1, *((self.shape + self.chunk - 1) // self.chunk)[::-1][:-1]]
        )[::-1]
        ids = [flat]
        for a in range(3):
            at = (ix[:, a] + 1) % self.chunk[a] == 0
            ids += [np.where(at, r + stride[a], r) for r in ids]
        keys = np.unravel_index(
            np.unique(np.concatenate(ids)), (self.shape + self.chunk - 1) // self.chunk
        )
        for key in zip(*keys):
            name = self.meta.get("dimension_separator", ".").join(map(str, key))
            src = self.path / name
            if not src.is_file():
                raise FileNotFoundError(src)
            self.keys.add(name)
            start = self.chunk * key
            left = np.maximum(lo, start)
            h = np.minimum(hi, start + self.chunk)
            if self.meta["compressor"] or self.meta.get("filters"):
                import zarr

                tile = zarr.open_array(str(self.path), mode="r")[
                    tuple(map(slice, left, h))
                ]
            else:
                tile = np.memmap(src, mode="r", dtype=self.dt, shape=tuple(self.chunk))[
                    tuple(map(slice, left - start, h - start))
                ]
            block[tuple(map(slice, left - lo, h - lo))] = tile
        return map_coordinates(
            block, np.moveaxis(q - lo, -1, 0), order=1, output="f4", prefilter=False
        )
