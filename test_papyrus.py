import tempfile
import unittest
import json
from pathlib import Path
import numpy as np
from PIL import Image
from transport import normals, register, detect, reconstruct
from meshio_local import read, write, Volume
from metrics import evaluate


class Tests(unittest.TestCase):
    def setUp(self):
        i, j = np.mgrid[:26, :26]
        self.plane = np.stack((j + 5, i + 5, 0 * i + 20.0), -1).astype(float)
        self.s = (i > 8) & (i < 17) & (j > 8) & (j < 17)
        self.v = np.ones_like(self.s)

    def test_flat(self):
        plane = self.plane

        class Constant:
            def sample(self, q):
                return np.ones(q.shape[:-1])

        a = reconstruct(plane, ~self.s, self.s, Constant())
        np.testing.assert_allclose(a, plane, atol=1e-6)

    def test_sign(self):
        x = np.arange(31)
        a = np.exp(-0.25 * (x - 14) ** 2)[None, :]
        self.assertAlmostEqual(register(a, np.roll(a, 2))[0][0], 2, places=3)

    def test_bad_masks(self):
        with self.assertRaises(ValueError):
            reconstruct(self.plane, self.v, self.s)

    def test_cut(self):
        p = self.plane.copy()
        p[self.s, 2] += 10
        np.testing.assert_array_equal(detect(p, self.v), self.s)
        self.assertFalse(detect(self.plane, self.v).any())

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "tifxyz"
            write(out, self.plane, ~self.s, {"scale": [1, 1]})
            a, v, _ = read(out)
            np.testing.assert_array_equal(v, ~self.s)
            np.testing.assert_array_equal(a[v], self.plane[v])
            self.assertTrue((a[~v] == -1).all())

    def test_chunk_boundary(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / ".zarray").write_text(
                json.dumps(
                    dict(
                        shape=[4] * 3,
                        chunks=[2] * 3,
                        dtype="|u1",
                        order="C",
                        compressor=None,
                    )
                )
            )
            z, y, x = np.indices((4, 4, 4))
            ct = (z * 40 + y * 5 + x).astype("u1")
            for key in np.ndindex(2, 2, 2):
                ct[tuple(slice(t * 2, t * 2 + 2) for t in key)].tofile(
                    d / ".".join(map(str, key))
                )
            q = np.array([[1.1, 1.2, 1.3]])
            vol = Volume(d)
            self.assertAlmostEqual(vol.sample(q)[0], 59.1, places=4)
            self.assertEqual(len(vol.keys), 8)
            (d / "1.1.1").unlink()
            with self.assertRaises(FileNotFoundError):
                vol.sample(q)

    def test_metrics(self):
        r, _, _ = evaluate(
            self.plane,
            normals(self.plane, self.v),
            self.s,
            self.plane + [0, 0, 7],
            self.v,
            12,
        )
        self.assertEqual(r["wrong_cells"], 64)

    def test_hidden_truth(self):
        source = Path("data/repo/examples/hole_1.9mm")
        examples = [
            (Path("phase3/B_input.tifxyz"), Path("phase3/B_area.png"), "data/ct211/0")
        ]
        if (source / "sheet.tifxyz").exists() and Path("data/ct/0/.zarray").exists():
            examples.append((source / "sheet.tifxyz", source / "area.png", "data/ct/0"))
        for sheet, area, level in examples:
            with self.subTest(sheet=sheet):
                p, k, _ = read(sheet)
                s = np.asarray(Image.open(area)) > 0
                a = reconstruct(p, k, s, Volume(level))
                p[~k] = np.nan
                b = reconstruct(p, k, s, Volume(level))
                np.testing.assert_array_equal(a, b)
                np.testing.assert_array_equal(a[k], p[k])


if __name__ == "__main__":
    unittest.main()
