"""The same wrist marker can sit at the centre of two different sleeve openings."""

import changes
import compare
from test_gallery import DrawingCase


class Regalia(DrawingCase):
    def test_refit(self):
        original = self.draw("regalia", "base")
        self.draw(
            "regalia",
            "mistake",
            "--edit",
            "--misbind",
            rejection="left.binding sample 0 gap -61.",
        )
        second = self.draw("regalia", "broad", "--edit")
        before, after = changes.load(original), changes.load(second)
        self.assertEqual(before["parts"].keys(), after["parts"].keys())
        fixed = [k for k in before["parts"] if k.startswith(("stand.", "waist.", "robe.", "collar."))]
        diff = changes.compare(before, after, protected=fixed)
        self.assertTrue({"stand.base", "waist.buckle", "robe.skirt", "collar.rim"} <= set(fixed))
        for side, dx in [("left", -55), ("right", 55)]:
            self.assertEqual(diff["mounts"][side], {"moved_mm": [dx, 0, 0]})
            self.assertEqual(diff["parts"][side + ".guard"], {"moved_mm": [dx, 0, 0]})
            self.assertTrue(diff["parts"][side + ".binding"]["reshaped"])
        self.assertEqual(set(diff["mounts"]), {"left", "right"})
        for name in ("mantle.silk", "mantle.halo0", "mantle.halo1", "bodice.chain1.0"):
            self.assertTrue(diff["parts"][name]["reshaped"], name)
        for folder, width in [(original, 542), (second, 597)]:
            self.assertEqual(
                compare.measure(folder, "close.glb", ["base", "left", "right"]),
                {"base": (0, 0, 0), "left": (width, 180, 921), "right": (-width, 180, 921)},
            )
        self.unchanged(original, self.draw("regalia", "restore"))
