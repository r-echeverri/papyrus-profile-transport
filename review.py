"""Create a standalone local CT point reviewer from a draft and request CSV."""

import csv
import json
import io
import base64
import argparse
from pathlib import Path
from PIL import Image
import numpy as np
from meshio_local import read, Volume
from controls import directions


def encode(a):
    stream = io.BytesIO()
    Image.fromarray(a.astype("uint8")).save(stream, format="PNG")
    return "data:image/png;base64," + base64.b64encode(stream.getvalue()).decode(
        "ascii"
    )


def build(draft, volume, requests, dest):
    q, v, _ = read(draft)
    n = directions(q, v)
    recs = []
    seen = set()
    with requests.open(newline="") as stream:
        for r in csv.DictReader(stream):
            i, j = int(r["row"]), int(r["col"])
            if (
                not (0 <= i < len(v) and 0 <= j < v.shape[1] and v[i, j])
                or (i, j) in seen
            ):
                raise ValueError("invalid or duplicate vertex")
            seen.add((i, j))
            point = q[i, j].astype(float)
            if not np.allclose(
                point, [float(r["draft_" + c]) for c in "xyz"], rtol=0, atol=0.001
            ):
                raise ValueError("CSV does not match this draft")
            normal = n[i, j]
            if np.linalg.norm(normal) < 0.9:
                raise ValueError("unreliable normal")
            axis = np.eye(3)[np.argmin(abs(normal))]
            u = np.cross(normal, axis)
            u /= np.linalg.norm(u)
            w = np.cross(normal, u)
            a, b = np.mgrid[-15:15:121j, -24:24:193j]
            images = []
            for t in [u, w]:
                coords = point + a[..., None] * normal + b[..., None] * t
                images.append(volume.sample(coords))
            lo, hi = np.percentile(images, [1, 99])
            imgs = [
                encode(np.clip((z - lo) * 255 / max(hi - lo, 1), 0, 255))
                for z in images
            ]
            recs.append(dict(i=i, j=j, p=point.tolist(), n=normal.tolist(), imgs=imgs))
    if not recs:
        raise ValueError("empty request list")
    template = Path(__file__).with_name("review_template.html").read_text()
    template = template.replace(
        "/*LOGIC*/", Path(__file__).with_name("review_logic.js").read_text()
    )
    with dest.open("x") as f:
        f.write(template.replace("/*POINTS*/[]", json.dumps(recs, allow_nan=False)))
    return recs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["draft", "level", "requests", "output"]:
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    build(a.draft, Volume(a.level), a.requests, a.output)
