"""Independent checks of local poses and the resulting static mesh."""

import unittest
from dataclasses import replace
from importlib.util import find_spec

import changes


@unittest.skipUnless(find_spec("numpy"), "NumPy is needed for the mesh controls")
class Rigid(unittest.TestCase):
    def setUp(self):
        import numpy as np
        from shapes import Part

        self.tab = Part(
            "tab",
            "iron",
            np.array([[0, 0, 0], [3, 0, 0], [0, 2, 0]], float),
            np.array([[0, 0, 1]] * 3, float),
            np.eye(3, 2),
            np.array([[0, 1, 2]]),
            (0, 0, 0),
        )

    def draw(self, part):
        from export import encode

        paint = {
            "iron": ("222222", 0.8, 0.3, None),
            "brass": ("AA7722", 0.6, 0.2, None),
        }
        return encode([part], {}, "close", palette=paint)

    def test_nested_axes(self):
        import numpy as np
        from fit import geometry
        from shapes import Frame

        lever = Frame.turn("x", 90, at=(4, 0, 0))
        leaf = Frame.turn("z", 90, at=(10, 0, 0))
        self.assertEqual(leaf.point(lever.point((0, 2, 0))), (10, 4, 2))
        (placed,) = leaf.carry(lever.carry([self.tab.translated((0, 1, 0))]))
        self.assertIs(placed.points, self.tab.points)
        model, receipt = self.draw(placed)
        doc, start = changes.verify(model, receipt)
        vertices = dict(geometry(model, receipt))["tab"][0]
        np.testing.assert_allclose(vertices, [[10, 4, 1], [10, 7, 1], [10, 4, 3]], atol=1e-6)
        attrs = doc["meshes"][0]["primitives"][0]["attributes"]
        for attr, expected in [
            ("NORMAL", [[1, 0, 0]] * 3),
            ("TEXCOORD_0", self.tab.uv),
        ]:
            view = doc["bufferViews"][doc["accessors"][attrs[attr]]["bufferView"]]
            raw = np.frombuffer(model, "<f4", view["byteLength"] // 4, start + view["byteOffset"])
            np.testing.assert_array_equal(raw.reshape(3, -1), expected)
        self.assertEqual(receipt["parts"]["tab"]["rotation"], [[0, 0, 1], [1, 0, 0], [0, 1, 0]])

    def test_in_place_and_combined_edits(self):
        from shapes import Frame

        original = self.draw(self.tab)
        self.assertNotIn("rotation", original[1]["parts"]["tab"])
        (turned,) = Frame.turn("y", 37).carry([self.tab])
        _, after = self.draw(turned)
        self.assertEqual(changes.compare(original[1], after)["parts"], {"tab": {"rotated": True}})
        (tiny,) = Frame.turn("x", 1e-11).carry([self.tab])
        self.assertEqual(
            changes.compare(original[1], self.draw(tiny)[1])["parts"], {"tab": {"rotated": True}}
        )
        with self.assertRaisesRegex(ValueError, "tab rotated"):
            changes.compare(original[1], after, protected=["tab"])
        bent = replace(
            turned.translated((2, 3, 0)),
            finish="brass",
            points=turned.points * 2,
            uv=turned.uv * 0.5,
        )
        _, edited = self.draw(bent)
        self.assertEqual(
            changes.compare(original[1], edited)["parts"]["tab"],
            {
                "moved_mm": [2, 3, 0],
                "rotated": True,
                "reshaped": True,
                "reshaded": True,
                "refinished": True,
            },
        )
        (restored,) = Frame.turn("y", 360).carry([self.tab])
        self.assertEqual(original, self.draw(restored))

    def test_reject_non_rigid(self):
        import numpy as np
        from shapes import Frame

        for bad in [
            np.diag([-1, 1, 1]),
            np.diag([1, 1, 2]),
            np.eye(2),
            [[1, 1, 0], [0, 1, 0], [0, 0, 1]],
            np.eye(3) * np.nan,
        ]:
            with self.assertRaisesRegex(ValueError, "rotation"):
                Frame(bad)
            with self.assertRaisesRegex(ValueError, "rotation"):
                self.draw(replace(self.tab, rotation=bad))
        for axis, angle in [("w", 3), ("x", np.inf)]:
            with self.assertRaises(ValueError):
                Frame.turn(axis, angle)
        with self.assertRaises(ValueError):
            Frame(at=(0, np.nan, 0))
