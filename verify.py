"""Compare deterministic outputs after repeating the benchmark."""

import json
from pathlib import Path
import sys
import numpy as np
from meshio_local import read


def strip(d):
    if isinstance(d, list):
        return [strip(x) for x in d]
    if isinstance(d, dict):
        return {
            k: strip(v)
            for k, v in d.items()
            if k not in ("times_ms", "ms", "process_peak_MiB")
        }
    return d


if __name__ == "__main__":
    ref = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("results")
    new = Path(sys.argv[1])
    for p in ref.glob("*.json"):
        a, b = [strip(json.loads(x.read_text())) for x in [p, new / p.name]]
        if a != b:
            raise ValueError("Different metrics in " + p.name + " (check for roundoff)")
    for p in ref.glob("*.tifxyz"):
        a, v, _ = read(p)
        b, w, _ = read(new / p.name)
        np.testing.assert_array_equal(v, w)
        np.testing.assert_allclose(a[v], b[w], rtol=0, atol=0.001)
    print("All non-timing metrics and mesh comparisons passed.")
