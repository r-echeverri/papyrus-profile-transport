import unittest
import tempfile
from pathlib import Path
import numpy as np
from transport import normals
from advance import metric_project
from guide import apply_points
from anchors import choose
from drift import scan


class Followup(unittest.TestCase):
    def setUp(self):
        y, x = np.mgrid[:20, :20]
        self.p = np.stack([x + 10, y + 10, x * 0 + 20], -1).astype(float)
        self.s = (y > 3) & (y < 16) & (x > 3) & (x < 16)
        self.k = ~self.s

    def test_projection(self):
        q = metric_project(self.p, self.k, self.s)
        np.testing.assert_allclose(q, self.p, rtol=0, atol=1e-9)
        q[self.s, 2] += 2
        a = metric_project(q, self.k, self.s)
        np.testing.assert_array_equal(a[self.k], self.p[self.k])

    def test_sparse_boundary(self):
        valid = self.s.copy()
        valid[3, 9] = valid[0, 0] = True
        n = normals(self.p, valid)
        np.testing.assert_allclose(n[3, 9], n[4, 9])
        np.testing.assert_array_equal(n[0, 0], np.zeros(3))

    def test_distinct_suggestions(self):
        picks = choose(self.k, self.s, 7, self.s.astype(float))
        self.assertEqual(len(set(map(tuple, picks))), 7)
        self.assertTrue(all(self.s[i, j] for i, j in picks))

    def test_points(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "guide.csv"
            head = "row,col,x,y,z\n"
            path.write_text(head + "6,7,1,2,3\n5,5,,,\n")
            q, k, s = apply_points(path, self.p, self.k, self.s)
            self.assertEqual(s.sum(), 143)
            self.assertTrue(k[6, 7] and not self.k[6, 7])
            np.testing.assert_array_equal(q[6, 7], [1, 2, 3])
            for rows in [
                "5,5,1,2,3\n5,5,2,3,4",
                "6,7,nan,3,4",
                "-1,5,1,2,3",
                "0,0,2,3,4",
                "5,5,1,,3",
            ]:
                path.write_text(head + rows)
                with self.assertRaises(ValueError):
                    apply_points(path, self.p, self.k, self.s)

    def test_missing_ct(self):
        class Absent:
            def sample(self, ray):
                raise FileNotFoundError()

        q, edit, checked, warn, skip = scan(self.p, self.s | self.k, Absent(), 12)
        np.testing.assert_array_equal(q, self.p)
        self.assertEqual(skip, 1)
        self.assertFalse((edit | checked | warn).any())
