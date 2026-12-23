"""Keep the register through a cut and recarve both bridge feet."""

from importlib.util import find_spec

import changes
import compare
from test_gallery import DrawingCase


class Sundial(DrawingCase):
    def test_carving(self):
        base = self.draw("guitar", "base")
        special = self.draw("guitar", "custom", "--custom")
        deep = self.draw("guitar", "deep", "--custom", "--edit")
        narrow = self.draw("guitar", "narrow", "--swap")
        one = self.draw("guitar", "one", "--custom", "--edit", "--swap")
        two = self.draw("guitar", "two", "--custom", "--edit", "--double")
        register = compare.check(two / "pack.toml", ["bridge", "nut"])
        self.assertEqual(register["bridge"], (0, 43, 245))
        self.assertEqual(register["nut"], (0, 34, 885))
        for level in ("close", "play", "far"):
            plain, marked, carved, cut, both = [
                changes.load(folder, level) for folder in (base, special, deep, one, two)
            ]
            ornament = changes.compare(plain, marked)["parts"]
            self.assertIn("head.inlay", ornament)
            self.assertEqual(set(ornament), {"head.inlay"})
            fixed = [k for k in marked["parts"] if k.startswith(("head.", "neck.", "string."))]
            self.assertIn("neck.fret12", fixed)
            self.assertIn("string.6", fixed)
            self.assertIn("head.inlay", fixed)
            for row in [plain, marked, carved, cut, both]:
                self.assertIn("body.back.sun", row["parts"])
                self.assertIn("body.back.rays", row["parts"])
            delta = changes.compare(marked, carved, protected=fixed)
            self.assertFalse(delta["mounts"])
            for foot in ["bridge.left", "bridge.right"]:
                self.assertTrue(delta["parts"][foot]["reshaped"])
            self.assertTrue(delta["parts"]["body.back.sun"]["reshaped"])
            self.assertTrue(delta["parts"]["body.top"]["reshaped"])
            for source, target in ((carved, cut), (cut, both)):
                report = changes.compare(source, target, protected=fixed + ["bridge.left", "bridge.right"])
                self.assertFalse(report["mounts"])
                self.assertTrue(report["parts"]["body.binding"]["reshaped"])
            self.assertNotIn("pickup.low.cover", carved["parts"])
            self.assertIn("pickup.low.cover", changes.load(narrow, level)["parts"])
            self.assertIn("pickup.low.cover", cut["parts"])
        if find_spec("numpy"):
            from fit import geometry
            from guitar import check_seams

            faces = dict(geometry((two / "far.glb").read_bytes(), changes.load(two, "far")))
            check_seams(faces, "far")
            # Even a small movement breaks the exact common edge of the inlay.
            faces["body.back.sun"] += [0, 0, 0.02]
            with self.assertRaisesRegex(ValueError, "far body.*shared carving"):
                check_seams(faces, "far")
        self.draw("guitar", "lift", "--edit", "--misfit", rejection="Reseat the left foot")
        self.unchanged(base, self.draw("guitar", "undo"))
