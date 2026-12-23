"""Can the same ornament survive a change to its supporting form?"""

import unittest
from importlib.util import find_spec

import changes
import compare
from test_gallery import DrawingCase


class Harness(DrawingCase):
    def test_recut(self):
        base = self.draw("armour", "base")
        award = self.draw("armour", "badge", "--custom")
        broad = self.draw("armour", "broad", "--custom", "--edit")
        tourney = self.draw("armour", "grille", "--custom", "--edit", "--swap")
        for folder in [base, tourney]:
            mounts = compare.check(folder / "pack.toml", ["left", "right", "pivot", "jewel"])
            # Drawing names follow a viewer facing the armour. Via reports the wearer's right.
            width = 215 if folder == base else 260
            self.assertEqual(mounts["right"], (-width, 0, 508))
            self.assertEqual(mounts["left"], (width, 0, 508))
            self.assertEqual(mounts["jewel"], (0, 179, 372))
            self.assertEqual(mounts["pivot"], (-121, 0, 742))
        for level in ("close", "play", "far"):
            a, b, c, d = (changes.load(f, level) for f in (base, award, broad, tourney))
            diff = changes.compare(a, b)
            self.assertFalse(diff["mounts"])
            self.assertEqual(diff["parts"]["right.badge.tab"], {"added": True})
            self.assertTrue(all(k.startswith("right.badge.") for k in diff["parts"]))
            fixed = [k for k in b["parts"] if k.startswith(("stand.", "helm.", "visor."))]
            recut = changes.compare(b, c, protected=fixed)
            self.assertEqual(set(recut["mounts"]), {"left", "right"})
            self.assertEqual(set(b["parts"]), set(c["parts"]))
            self.assertTrue(recut["parts"]["breast.outer"]["reshaped"])
            self.assertTrue(recut["parts"]["belt.hide.outer"]["reshaped"])
            self.assertTrue(recut["parts"]["breast.wing1.0"]["reshaped"])
            for side, dx in [("left", -45), ("right", 45)]:
                self.assertEqual(recut["mounts"][side], {"moved_mm": [dx, 0, 0]})
                for name in b["parts"]:
                    if name.startswith(side + "."):
                        move = recut["parts"][name]
                        self.assertEqual(set(move), {"moved_mm"}, name)
                        x, y, z = move["moved_mm"]
                        self.assertEqual((y, z), (0, 0))
                        self.assertAlmostEqual(x, dx, places=10, msg=name)
            self.assertEqual(recut["parts"]["right.badge.ruby"], {"moved_mm": [45, 0, 0]})
            kept = [k for k in c["parts"] if not k.startswith(("visor.", "helm.comb"))]
            replacement = changes.compare(c, d, protected=kept)
            self.assertFalse(replacement["mounts"])
            self.assertEqual(replacement["parts"]["visor.beak.outer"], {"removed": True})
            self.assertEqual(replacement["parts"]["visor.bar0"], {"added": True})
        exploded = self.draw("armour", "separate", "--explode")
        for level in ("close", "play", "far"):
            copy = changes.load(exploded, level)
            self.assertFalse(copy["mounts"])
            diff = changes.compare(changes.load(base, level), copy)
            self.assertTrue(all(set(change) == {"moved_mm"} for change in diff["parts"].values()))
            self.assertEqual(diff["parts"]["visor.beak.outer"]["moved_mm"], [0, 142, 295])
        self.draw("armour", "bad", "--edit", "--misfit", rejection="jewel gap 8.00 mm")
        self.draw("armour", "coarse", "--coarse", rejection="play visor.flute-1.1 detached")
        self.unchanged(base, self.draw("armour", "restore"))


@unittest.skipUnless(find_spec("numpy"), "The inspection uses NumPy arrays")
class Evidence(unittest.TestCase):
    def test_incomplete_visor(self):
        from unittest.mock import patch

        from armour import inspect_visor

        with patch("armour.tree") as tree:
            with self.assertRaisesRegex(ValueError, "play.*unknown.*visor.bar-6"):
                inspect_visor({}, "play", True)
            tree.assert_not_called()
