"""Refit one bank, then change its drive without disturbing the other bank."""

import changes
import compare
from test_gallery import DrawingCase


class Pump(DrawingCase):
    def test_refit(self):
        base = self.draw("pump", "base")
        moved = self.draw("pump", "moved", "--edit")
        powered = self.draw("pump", "powered", "--swap")
        both = self.draw("pump", "both", "--edit", "--swap")
        for folder, offset in [(base, 0), (moved, 500), (powered, 0), (both, 500)]:
            marks = compare.check(folder / "pack.toml", ["intake", "outlet", "east", "west"])
            self.assertEqual(
                marks,
                {
                    "intake": (2760, 1720, 430),
                    "outlet": (-2760, -1120, 2600),
                    "west": (790, 250, 1540),
                    "east": (-940 - offset, 250, 1540),
                },
            )
            counts = [
                sum(p["count"] for p in changes.load(folder, k)["triangles"].values())
                for k in ("close", "play", "far")
            ]
            self.assertGreater(counts[0], counts[1])
            self.assertGreater(counts[1], counts[2])

        for level in ("close", "play", "far"):
            a, b, c, d = [changes.load(f, level) for f in (base, moved, powered, both)]
            for first, second in [(a, b), (c, d)]:
                fixed = [k for k in first["parts"] if not k.startswith("east.")]
                self.assertIn("west.scroll", fixed)
                diff = changes.compare(first, second, protected=fixed)
                self.assertEqual(diff["mounts"], {"east": {"moved_mm": [500, 0, 0]}})
                self.assertEqual(diff["parts"]["east.scroll"], {"moved_mm": [500, 0, 0]})
                self.assertTrue(diff["parts"]["east.reducer"]["reshaped"])
                self.assertEqual(diff["parts"]["east.bypass"], {"added": True})
            for first, second in [(a, c), (b, d)]:
                diff = changes.compare(first, second)
                self.assertFalse(diff["mounts"])
                for name in diff["parts"]:
                    self.assertTrue(name.startswith(("east.drive.", "east.valve.")), name)
                self.assertEqual(diff["parts"]["east.valve.wheel"], {"removed": True})
                self.assertEqual(diff["parts"]["east.valve.actuator"], {"added": True})
                self.assertTrue(diff["parts"]["east.drive.body"]["reshaped"])

        self.draw("pump", "gap", "--lift", rejection="east.valve.bottom gap 16.00 mm")
        self.draw("pump", "foul", "--edit", "--crowd", rejection="east.bypass to switch cabinet")
        self.unchanged(base, self.draw("pump", "restore"))
