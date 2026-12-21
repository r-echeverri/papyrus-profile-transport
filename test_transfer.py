"""Native vertex scoring and held-back coordinates on a coarse grid."""

import unittest
import numpy as np
from transfer import supplied, dense, measure


class Transfer(unittest.TestCase):
    def setUp(self):
        i, j = np.mgrid[:13, :13]
        self.ref = np.stack([100 + 20 * i, 200 + 20 * j, 300.0 + i**2 / 3], -1).astype(
            "f4"
        )

    def test_no_target_interpolation(self):
        x, k = supplied(self.ref[:4])
        self.assertEqual(int(k.sum()), 637)
        self.assertTrue(np.all(x[~k] == -1))
        np.testing.assert_array_equal(x[:13:4, ::4], self.ref[:4])
        with self.assertRaises(AssertionError):
            supplied(self.ref)

    def test_native_vertices_only(self):
        q = dense(self.ref)
        np.testing.assert_array_equal(q[::4, ::4], self.ref)
        m = measure(self.ref, q)
        self.assertEqual(m["cells"], 117)
        self.assertEqual(m["score"], 1.0)
        self.assertEqual(m["wrong_cells"], 0)
        self.assertEqual(m["score_at_10"], m["score_at_16"])
