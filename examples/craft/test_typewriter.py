"""Keep a chosen key through a new layout and refit both carriage bearings."""

from importlib.util import find_spec

import changes
import compare
from test_gallery import DrawingCase


class Folio(DrawingCase):
    def check_rollers(self, folder, receipt):
        import numpy as np
        from fit import geometry

        level = receipt["level"]
        faces = dict(geometry((folder / f"{level}.glb").read_bytes(), receipt))
        # A tilted roller can pierce the flat sheet at one end and pass the centre probe.
        sheet = faces["carriage.sheet"]
        # The highest triangle lies on the flat run above the platen in both drawings.
        a, b, c = sheet[sheet[:, :, 1].mean(axis=1).argmax()]
        normal = np.cross(b - a, c - a)
        normal /= np.linalg.norm(normal)
        for side in ("left", "right"):
            name = f"carriage.{side}.roller"
            distance = (faces[name] - a) @ normal
            self.assertAlmostEqual(distance.min(), 0, delta=0.01, msg=f"{level} align {name} with the sheet")

    def test_second_layout(self):
        base = self.draw("typewriter", "desk")
        red = self.draw("typewriter", "red", "--custom")
        long = self.draw("typewriter", "long", "--custom", "--edit")
        ledger = self.draw("typewriter", "ledger", "--custom", "--edit", "--swap")
        for folder in (base, long, ledger):
            compare.check(folder / "pack.toml", ["strike", "left", "right", "q"])
        for level in ("close", "play", "far"):
            a, b, c, d = [changes.load(f, level) for f in (base, red, long, ledger)]
            if find_spec("numpy"):
                self.check_rollers(base, a)
                self.check_rollers(ledger, d)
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
