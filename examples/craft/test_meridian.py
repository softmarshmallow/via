"""Read two angles at two radii. Only the radius changes the pointer's shape."""

from math import cos, radians, sin

import changes
from test_gallery import DrawingCase


class Meridian(DrawingCase):
    def test_pointer(self):
        stock = self.draw("meridian", "stock")
        left = self.draw("meridian", "left", "--pointer", "-23")
        self.check_turn(stock, left)

        larger = ("--radius", "172", "--land")
        wide = self.draw("meridian", "wide", *larger)
        wide_left = self.draw("meridian", "wide-left", *larger, "--pointer", "-23")
        self.check_turn(wide, wide_left)

        delta = changes.compare(changes.load(left), changes.load(wide_left))
        self.assertEqual(delta["parts"]["index.arm"], {"reshaped": True, "reshaded": True})
        clamp = delta["parts"]["index.clamp"]
        self.assertEqual(set(clamp), {"moved_mm"})
        x, y, z = clamp["moved_mm"]
        self.assertAlmostEqual(x, 24 * sin(radians(-23)))
        self.assertAlmostEqual(y, -24 * cos(radians(-23)))
        self.assertEqual(z, 0)
        self.unchanged(stock, self.draw("meridian", "restore"))

    def check_turn(self, start, end):
        import numpy as np
        from fit import geometry

        a, b = changes.load(start), changes.load(end)
        moving = {k for k in a["parts"] if k.startswith("index.")}
        self.assertEqual(len(moving), 36)
        delta = changes.compare(a, b, protected=["pivot.lock.east"])
        self.assertFalse(delta["mounts"])
        self.assertEqual(delta["parts"].keys(), moving)
        for key, edit in delta["parts"].items():
            x, y, _ = a["parts"][key]["at_mm"]
            expected = {"rotated", "moved_mm"} if x or y else {"rotated"}
            self.assertEqual(set(edit), expected, key)
            self.assertTrue(edit["rotated"], key)

        # Use the requested readings and actual GLB vertices, independent of the pose records.
        c, s = cos(radians(-40)), sin(radians(-40))
        turn = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        after = dict(geometry((end / "close.glb").read_bytes(), b))
        for key, triangles in geometry((start / "close.glb").read_bytes(), a):
            if key in moving:
                np.testing.assert_allclose(
                    after[key], triangles @ turn.T, atol=0.00005, rtol=0, err_msg=key
                )
            else:
                np.testing.assert_array_equal(after[key], triangles, err_msg=key)
