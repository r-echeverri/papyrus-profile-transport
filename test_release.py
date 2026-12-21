import unittest
import tempfile
from pathlib import Path
import numpy as np
from holdout import solve
from guide import validate_review, apply_points, recommend
from meshio_local import Volume, read
from review import build
from wide import extend, polish
from rotation import apply


@unittest.skipUnless(Path("data/ct211/0/33/38/31").is_file(), "requires demo blocks")
class Release(unittest.TestCase):
    def setUp(self):
        self.x, self.k, _ = read("phase3/B_input.tifxyz")
        self.s = ~self.k
        self.vol = Volume("data/ct211/0")

    def test_marker(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "test.csv"
            out = Path(t) / "review.html"
            q = solve(self.x, self.k, self.s, self.vol, "adaptive")
            recommend(path, self.x, self.k, self.s, q, self.vol, policy="distance")
            items = build("phase3/B_adaptive.tifxyz", self.vol, path, out)
            self.assertEqual(len(items), 7)
            self.assertEqual(out.read_text().count("data:image/png;base64,"), 14)
            a = items[0]
            coords = np.asarray(a["p"]) + 2 * np.asarray(a["n"])
            line = ",".join(
                map(str, [a["i"], a["j"], *a["p"], *coords, 2, "confirmed"])
            )
            header = "row,col,draft_x,draft_y,draft_z,x,y,z,offset_vox,state\n"
            path.write_text(header + line + "\n")
            validate_review(path, self.x, self.k, self.s, self.vol)
            given, k, s = apply_points(path, self.x, self.k, self.s)
            self.assertEqual(s.sum(), 767)
            q = solve(given, k, s, self.vol, "adaptive")
            np.testing.assert_array_equal(q[k], given[k])
            path.write_text(
                header + line.replace(",2,confirmed", ",8,confirmed") + "\n"
            )
            with self.assertRaises(ValueError):
                validate_review(path, self.x, self.k, self.s, self.vol)
            path.write_text(header + line.replace("confirmed", "skipped") + "\n")
            with self.assertRaises(ValueError):
                validate_review(path, self.x, self.k, self.s, self.vol)

    def test_projection_cannot_read_target(self):
        q = apply(self.x, self.k, self.s, self.vol, "wide")
        x = self.x.copy()
        x[self.s] = np.nan
        other = polish(extend(x, self.k, self.s, self.vol, 24), self.k, self.s).astype(
            "f4"
        )
        np.testing.assert_array_equal(q, other)
        np.testing.assert_array_equal(q[self.k], x[self.k])
