"""Keep a chosen key through a new layout and refit both carriage bearings."""

import changes
import compare
from test_gallery import DrawingCase


class Folio(DrawingCase):
    def test_second_layout(self):
        base = self.draw("typewriter", "desk")
        red = self.draw("typewriter", "red", "--custom")
        long = self.draw("typewriter", "long", "--custom", "--edit")
        ledger = self.draw("typewriter", "ledger", "--custom", "--edit", "--swap")
        for folder in (base, long, ledger):
            compare.check(folder / "pack.toml", ["strike", "left", "right", "q"])
        for level in ("close", "play", "far"):
            a, b, c, d = [changes.load(f, level) for f in (base, red, long, ledger)]
            self.assertEqual(
                changes.compare(a, b)["parts"],
                {"key.Q.face": {"refinished": True}, "key.Q.touch": {"added": True}},
            )
            fixed = [k for k in b["parts"] if not k.startswith("carriage.")]
            change = changes.compare(b, c, protected=fixed)
            self.assertEqual(set(change["mounts"]), {"left", "right"})
            self.assertEqual(change["parts"]["carriage.left.knob"], {"moved_mm": [-40, 0, 0]})
            self.assertTrue(change["parts"]["carriage.platen"]["reshaped"])
            keep = [k for k in c["parts"] if k.startswith(("carriage.", "basket.", "reel."))]
            delta = changes.compare(c, d, protected=keep)
            self.assertEqual(set(delta["mounts"]), {"q"})
            self.assertEqual(delta["parts"]["key.Q.face"], delta["mounts"]["q"])
            self.assertEqual(d["parts"]["key.Q.face"]["finish"], "signal")
            self.assertEqual(delta["parts"]["key.TAB.face"], {"added": True})
            self.assertTrue(delta["parts"]["case.left.wall"]["reshaped"])
            self.assertEqual(delta["parts"]["key.Q.touch"], delta["mounts"]["q"])
            self.assertEqual(d["parts"]["key.TOTAL.cup"]["at_mm"][0], -45.5)
            self.assertEqual(d["parts"]["key.SET.cup"]["at_mm"][0], 88.5)
        self.draw("typewriter", "raised", "--swap", "--misfit", rejection="key.Q.face gap 2.00 mm")
        self.unchanged(base, self.draw("typewriter", "restore"))
