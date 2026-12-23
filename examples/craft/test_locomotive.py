"""The engine must fit at several crank angles and survive a change of stock."""

from importlib.util import find_spec

import changes
import compare
from test_gallery import DrawingCase


class Locomotive(DrawingCase):
    def test_quartered_drive(self):
        def draw(name, *args, reject=None):
            path = self.draw("locomotive", name, *args, rejection=reject)
            if path:
                return changes.load(path)

        base = draw("base", "--sweep")
        tall = draw("tall", "--edit", "--sweep")
        fixed = [k for k in base["parts"] if not k.startswith("drive.")]
        edit = changes.compare(base, tall, protected=fixed)
        self.assertEqual(base["parts"].keys(), tall["parts"].keys())
        self.assertEqual(edit["mounts"], {"axle": {"moved_mm": [0, 65, 0]}})
        self.assertTrue(edit["parts"]["drive.right.middle.tyre"]["reshaped"])
        for name, rise in (("base", 645), ("tall", 710)):
            mounts = compare.measure(self.root / name, "close.glb", ["axle", "drawbar"])
            self.assertEqual(mounts, {"axle": (0, 0, rise), "drawbar": (4050, 0, 915)})
        pose = draw("turned", "--angle", "90")
        turn = changes.compare(base, pose, protected=fixed)
        self.assertFalse(turn["mounts"])
        for key, delta in turn["parts"].items():
            self.assertTrue(set(delta) <= {"moved_mm", "rotated"}, key)
        for bank in ("right", "left"):
            prefix = f"drive.{bank}."
            self.assertEqual(set(turn["parts"][prefix + "rod"]), {"moved_mm", "rotated"})
            self.assertEqual(turn["parts"][prefix + "middle.web"], {"rotated": True})
            self.assertEqual(turn["parts"][prefix + "rod.bush1"].get("rotated"), True)
            self.assertNotIn("reshaped", edit["parts"][prefix + "rod"])
        self.assertEqual(set(turn["parts"]["drive.right.middle.pin"]), {"moved_mm"})
        engine = [k for k in base["parts"] if not k.startswith("tender.")]
        tank = draw("tank", "--tank")
        swap = changes.compare(base, tank, protected=engine)
        self.assertTrue(swap["parts"]["tender.tank"]["added"])
        self.assertFalse(swap["mounts"])
        draw("miss", "--slip", "9", reject="drive.right.rod crank bore")
        # The original hanger clears the default angle but clips the sliding shoe mid-stroke.
        draw("foul", "--edit", "--sweep", "--hanger", "1710", reject="guide.hanger")
        draw("undo")
        self.unchanged(self.root / "base", self.root / "undo")
        if find_spec("numpy"):
            self.check_rigid_rod(base, pose)

    def check_rigid_rod(self, base, pose):
        import numpy as np
        from fit import geometry

        def in_pin_frame(folder, receipt, side):
            # Use the crank and wrist pins, independently of the recorded turns.
            prefix = f"drive.{side}."
            p, q = [np.array(receipt["parts"][prefix + pin]["at_mm"]) for pin in ("middle.pin", "wrist")]
            axis = (q - p) / 2050
            self.assertAlmostEqual(np.linalg.norm(axis), 1)
            turn = np.array([axis, [-axis[1], axis[0], 0], [0, 0, 1]])
            model = (self.root / folder / "close.glb").read_bytes()
            return {
                key: (triangles - p) @ turn.T
                for key, triangles in geometry(model, receipt)
                if key.startswith(prefix + "rod")
            }

        for bank in ("left", "right"):
            first = in_pin_frame("base", base, bank)
            last = in_pin_frame("turned", pose, bank)
            self.assertEqual(len(first), 4)  # Rod, two bushes and flute.
            for key, corners in first.items():
                np.testing.assert_allclose(corners, last[key], rtol=0, atol=0.001, err_msg=key)
