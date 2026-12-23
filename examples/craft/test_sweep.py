"""Open section runs, including two folds that escaped the face checks."""

import unittest
from importlib.util import find_spec

import changes
from test_gallery import DrawingCase


@unittest.skipUnless(find_spec("numpy"), "NumPy is needed for section checks")
class Sweep(unittest.TestCase):
    def test_nearly_vertical_end(self):
        import numpy as np
        from shapes import spar

        rims = []
        for delta in (-1e-9, 0, 1e-9, -1e-9):
            path = [(0, 0, 0), (2, -1, 3), (2, 6, 3 + delta)]
            with self.assertRaisesRegex(ValueError, "arm.*station 2.*start"):
                spar("arm", "iron", path, 0.1)
            part = spar("arm", "iron", path, 0.1, start=(1, 0, 0))
            self.assertTrue(np.isfinite(part.points).all())
            rims.append(part.normals[18:27])
        np.testing.assert_array_equal(rims[0], rims[-1])
        for rim in rims[1:3]:
            np.testing.assert_allclose(rim, rims[0], atol=1e-9)

    def test_rotated_start_and_path(self):
        import numpy as np
        from shapes import spar

        # A bend in the arm used to force the author to change the centreline.
        path = np.array([(1175, 3066, 1350), (1355, 2988, 1600), (1393, 2950, 1773), (1393, 2843, 1773)])
        start = np.array([0, 1, 0])
        turn = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]])
        a = spar("arm", "iron", path, 15, start=start)
        b = spar("arm", "iron", path @ turn + 20, 15, start=start @ turn)
        np.testing.assert_allclose(b.points, a.points @ turn + 20, atol=1e-10)
        np.testing.assert_allclose(b.normals, a.normals @ turn, atol=1e-12)
        np.testing.assert_array_equal(b.faces, a.faces)
        np.testing.assert_array_equal(b.uv, a.uv)

    def test_ambiguous_or_missing_station(self):
        from shapes import spar

        x, y, zero = (1, 0, 0), (0, 1, 0), (0, 0, 0)
        for path, guide, station in [
            ([zero, x], x, 0),
            ([zero, x], (1, 1e-12, 0), 0),
            ([zero, x], (0, float("inf"), 0), 0),
            ([zero, x, x, y], y, 2),
            ([zero, x, (-1, 0, 0)], y, 1),
            ([zero, x, (1, float("nan"), 0)], y, 2),
        ]:
            with (
                self.subTest(path=path, guide=guide),
                self.assertRaisesRegex(ValueError, f"post.*station {station}"),
            ):
                spar("post", "iron", path, 0.1, start=guide)

    def test_projection_cannot_always_continue(self):
        import numpy as np
        from shapes import section_sides, spar

        x, y, z = np.eye(3)
        np.testing.assert_array_equal(section_sides("rim", [x, y], z), [z, z])
        for tangent in [y, -x, 2 * z, (0, 1)]:
            with self.assertRaisesRegex(ValueError, "rim.*station 1"):
                section_sides("rim", [x, tangent], y)
        with self.assertRaisesRegex(ValueError, "rim.*station"):
            section_sides("rim", [], z)
        with self.assertRaisesRegex(ValueError, "rail.*XYZ"):
            spar("rail", "iron", [(1, 2), (1, 3)], 0.1)

    def test_steady_seam_can_still_fold_the_tube(self):
        from shapes import spar

        with self.assertRaisesRegex(ValueError, "pipe.*station 1.*bend"):
            spar("pipe", "iron", [(0, 0, 0), (2, 0, 0), (-1, 1, 0)], 0.1, start=(0, 0, 1))

    def test_small_projection_is_perpendicular(self):
        import numpy as np
        from shapes import section_sides

        x = (1 + 4e-13, 0, 0)
        sides = section_sides("rim", [x, x], (1, 2e-8, 0))
        np.testing.assert_allclose(sides, [(0, 1, 0)] * 2, atol=1e-12)


@unittest.skipUnless(find_spec("numpy"), "NumPy is needed to inspect the exported strips")
class DeliveredSweep(DrawingCase):
    def test_no_reversed_seam(self):
        from fit import geometry

        for drawing, names, sides in [
            ("excavator", ("house.rail", "cab.arm"), 8),
            ("locomotive", ("pilot.right.hose",), 12),
        ]:
            folder = self.draw(drawing, drawing)
            model = (folder / "close.glb").read_bytes()
            parts = dict(geometry(model, changes.load(folder)))
            for name in names:
                self.check_strip(parts[name], sides, name)

    def check_strip(self, faces, sides, name):
        import numpy as np

        # Each quad is (a, a+1, b+1), (a, b+1, b). Ignore both cap fans.
        strip = faces[: -2 * (sides - 2)].reshape(-1, sides, 2, 3, 3)
        rings = np.concatenate([strip[:, :, 0, 0], strip[-1:, :, 1, 2]])
        radial = rings - rings.mean(axis=1, keepdims=True)
        self.assertGreater((radial[1:] * radial[:-1]).sum(axis=2).min(), 0, name)
