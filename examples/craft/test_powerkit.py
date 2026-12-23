"""Verify a common battery in two separate packs and its space in the case."""

import changes
import compare
from test_gallery import DrawingCase


class PowerKit(DrawingCase):
    def test_refit(self):
        base = self.draw("powerkit", "case")
        large = self.draw("powerkit", "deep", "--edit")
        paddle = self.draw("powerkit", "paddle", "--swap")
        mounts = ["hammer_cell", "impact_cell", "charger_cell", "hammer_tip", "impact_tip"]
        original = compare.check(base / "pack.toml", mounts)
        self.assertEqual(original, compare.check(large / "pack.toml", mounts))
        changed = compare.check(paddle / "pack.toml", mounts)
        self.assertEqual({k for k in mounts if changed[k] != original[k]}, {"hammer_tip"})
        for level in ("close", "play", "far"):
            a, b, c = (changes.load(path, level) for path in (base, large, paddle))
            for other, prefix in [(b, "hammer.cell."), (c, "hammer.nose.")]:
                fixed = [k for k in a["parts"] if not k.startswith((prefix, "case.tray"))]
                diff = changes.compare(a, other, protected=fixed)
                self.assertTrue(diff["parts"]["case.tray"]["reshaped"])
                self.assertTrue(any(k.startswith(prefix) for k in diff["parts"]))
                self.assertTrue(all(k == "case.tray" or k.startswith(prefix) for k in diff["parts"]))
            self.assertTrue(changes.compare(a, b)["parts"]["hammer.cell.body"]["reshaped"])
            self.assertTrue(changes.compare(a, c)["parts"]["hammer.nose.paddle"]["added"])
        self.draw("powerkit", "bad", "--jam", rejection="hammer.cell.key rail clearance")
        self.draw("powerkit", "pinch", "--edit", "--pinch", rejection="case.tray pad gap")
        self.draw("powerkit", "foul", "--swap", "--pinch", rejection="crosses case.tray")
        self.unchanged(base, self.draw("powerkit", "undo"))

    def test_interchange(self):
        hammer = self.draw("powerkit", "hammer", "--tool", "hammer")
        impact = self.draw("powerkit", "impact", "--tool", "impact")
        for folder in (hammer, impact):
            self.assertEqual(compare.check(folder / "pack.toml", ["cell", "tip"])["cell"], (0, 0, 0))
        for level in ("close", "play", "far"):
            a, b = (changes.load(path, level)["parts"] for path in (hammer, impact))
            self.assertIn("cell.key", a)
            self.assertEqual(
                {k: v for k, v in a.items() if k.startswith("cell.")},
                {k: v for k, v in b.items() if k.startswith("cell.")},
            )
