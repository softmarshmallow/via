"""The same indexed grid under the ship's and tourer's drawing conventions."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy"), "NumPy is needed for the mesh controls")
class Grid(unittest.TestCase):
    def test_units_winding_and_canvas_back(self):
        import numpy as np
        from ship import patch
        from tourer import surface

        equal = np.testing.assert_array_equal
        metre = np.array([[(x, y, 0) for x in (0, 0.5, 1)] for y in (0, 1)])
        cloth = patch("cloth", "linen", metre, both=True, repeats=(4, 3))
        panel = surface("panel", "ruby", metre * 1000)
        equal(cloth.points[:6] * 1000, panel.points)
        equal(cloth.faces[:4], [[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4]])
        equal(panel.faces[:2], [[0, 3, 4], [0, 4, 1]])
        equal(cloth.faces[4:], cloth.faces[:4, ::-1] + 6)
        equal(cloth.normals[6:], -cloth.normals[:6])
        equal(cloth.normals[:6], -panel.normals)
        equal(panel.normals, [[0, 0, -1]] * 6)
        equal(cloth.uv[:6], panel.uv * (4, 3))
        equal(cloth.uv[6:], cloth.uv[:6])
        with self.assertRaisesRegex(ValueError, "collapsed"):
            patch("collapsed", "linen", [metre[0], metre[0]])

    def test_smooth_trim_and_folded_cloth(self):
        import numpy as np
        from ship import patch
        from tourer import surface

        # Matching positions can share a tangent around a rim or meet at a sharp fold.
        ring = [[(x, y, z) for x, y in [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 0)]] for z in (0, 1)]
        rim = surface("rim", "chrome", ring, reverse=True)
        np.testing.assert_array_equal(rim.faces[:2], [[6, 5, 0], [1, 6, 0]])
        np.testing.assert_array_equal(rim.normals[[0, 4]], [[1, 0, 0], [1, 0, 0]])
        np.testing.assert_array_equal(rim.uv[[0, 4]], [[0, 0], [1, 0]])
        fold = patch("fold", "linen", ring)
        self.assertLess(fold.normals[4, 1], fold.normals[0, 1])
