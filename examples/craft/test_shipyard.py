"""Refit the orbital works with its ferry still in the cradle."""

from math import cos, radians, sin

import changes
import compare
from test_gallery import DrawingCase


def carried(folder, records):
    from fit import geometry

    faces = geometry((folder / "close.glb").read_bytes(), records)
    return {key: tris for key, tris in faces if key.startswith(("dock.", "ferry."))}


class Yard(DrawingCase):
    def test_roll_and_refit(self):
        import numpy as np

        first = self.draw("shipyard", "before")
        self.draw("shipyard", "miss", "--edit", "--unseat", rejection="dock.1.foot gap 430")
        self.draw(
            "shipyard",
            "foul",
            "--edit",
            "--overreach",
            rejection="dock.1.jib1.torch crosses ferry.seal1",
        )
        second = self.draw("shipyard", "after", "--edit")
        a, b = changes.load(first), changes.load(second)
        fixed = {k for k in a["parts"] if k.startswith(("home.", "hub."))}
        self.assertTrue({"home.outer.track", "hub.axle"} <= fixed)
        delta = changes.compare(a, b, protected=fixed)
        self.assertEqual(delta["parts"]["shop.tank0"], {"removed": True})
        self.assertEqual(delta["parts"]["shop.forge"], {"added": True})
        self.assertEqual(delta["parts"]["span.web"], {"added": True})
        self.assertEqual(delta["mounts"]["journal"], {"moved_mm": [160000, 0, 0]})
        self.assertEqual(set(delta["mounts"]), {"journal", "foot0", "foot1"})

        # Check the delivery independently of the pose record. Undo only
        # the specified roll and extension, without estimating the pose.
        c, s = cos(radians(54)), sin(radians(54))
        inverse = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
        before, after = carried(first, a), carried(second, b)
        self.assertEqual(before.keys(), after.keys())
        self.assertTrue({"dock.0.foot", "dock.1.foot", "ferry.prow"} <= before.keys())
        self.assertEqual(len(before), 503)
        for key, triangles in before.items():
            self.assertEqual(set(delta["parts"][key]), {"moved_mm", "rotated"}, key)
            original = (after[key] - [160000, 0, 0]) @ inverse
            np.testing.assert_allclose(original, triangles, rtol=0, atol=0.15, err_msg=key)

        for out, shift, front, rise in ((first, 0, 0, -70000), (second, 160000, 56631, -41145)):
            marks = compare.measure(out, "close.glb", ["hub", "journal", "foot0", "foot1"])
            self.assertEqual(
                marks,
                {
                    "hub": (0, 0, 0),
                    "journal": (-430000 - shift, 0, 0),
                    "foot0": (-690000 - shift, front, rise),
                    "foot1": (-1030000 - shift, front, rise),
                },
            )
        self.unchanged(first, self.draw("shipyard", "restore"))
