"""Rebuild the B review example using only a small verified data subset."""

from pathlib import Path
import sys
import numpy as np
from meshio_local import read, write, Volume
from guide import recommend
from review import build
from holdout import solve
from rotation import apply
from fetch import check


def run(out):
    check(Path("data"), offline=True, demo=True)
    out.mkdir(parents=True, exist_ok=False)
    x, k, m = read("phase3/B_input.tifxyz")
    vol = Volume("data/ct211/0")
    q = solve(x, k, ~k, vol, "adaptive")
    np.testing.assert_allclose(
        q, read("phase3/B_adaptive.tifxyz")[0], rtol=0, atol=0.001
    )
    write(out / "draft.tifxyz", q, np.ones_like(k), m)
    wide = apply(x, k, ~k, vol, "wide")
    write(out / "wide.tifxyz", wide, np.ones_like(k), m)
    recommend(out / "requests.csv", x, k, ~k, q, vol, policy="distance")
    build(out / "draft.tifxyz", vol, out / "requests.csv", out / "ReviewB.html")
    print(
        "Verified four-pass draft. Wrote two meshes, point requests and offline HTML in",
        out,
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
