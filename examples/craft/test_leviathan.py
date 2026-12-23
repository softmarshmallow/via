"""Follow the skin across a change of girth and crest anatomy."""

import changes
import compare
from test_gallery import DrawingCase


class Leviathan(DrawingCase):
    def test_crest(self):
        first = self.draw("leviathan", "base")
        next_form = self.draw("leviathan", "lean", "--edit")
        self.draw("leviathan", "loose", "--edit", "--miss-root", rejection="crest.ray.0 gap")
        self.draw("leviathan", "island", "--loose-lamp", rejection="Detached from the body (9 parts)")
        a, b = changes.load(first), changes.load(next_form)
        fixed = [k for k in a["parts"] if k.startswith(("head.", "tail."))]
        delta = changes.compare(a, b, protected=fixed)
        self.assertIn("head.jaw", fixed)
        self.assertIn("tail.web", fixed)
        self.assertTrue(delta["parts"]["trunk"]["reshaped"])
        self.assertTrue(delta["parts"]["crest.ray.0"]["reshaped"])
        self.assertTrue(delta["parts"]["scale.1.2.4"]["reshaped"])
        self.assertTrue(delta["parts"]["wing.1.ray.0"]["reshaped"])
        self.assertNotIn("scale.1.2.23", delta["parts"])
        self.assertLessEqual(a["parts"].keys(), b["parts"].keys())
        for i in range(12, 16):
            self.assertEqual(delta["parts"][f"vertebra.{i}"], {"added": True})
        extra = {k for k, edit in delta["parts"].items() if edit.get("added") and k.startswith("crest.ray.")}
        self.assertEqual(len(extra), 4)
        self.assertEqual(set(delta["mounts"]), {"crest"})
        p, q = [compare.measure(d, "close.glb", ["hinge", "crest"]) for d in (first, next_form)]
        self.assertEqual(p, {"hinge": (0, 0, 0), "crest": (-3317, -1520, 2516)})
        self.assertEqual(q, {"hinge": (0, 0, 0), "crest": (-3369, -1520, 2214)})
        for gap, offset in zip(
            delta["parts"]["crest.ray.0"]["moved_mm"], delta["mounts"]["crest"]["moved_mm"], strict=True
        ):
            self.assertAlmostEqual(gap, offset)
        self.unchanged(first, self.draw("leviathan", "restore"))
