"""Try to fit the lens. A seated copy alone misses the blocked turn."""

import unittest
from importlib.util import find_spec

import changes
import compare
from test_gallery import DrawingCase


class PrintedMark(unittest.TestCase):
    def test_crossed_strokes(self):
        import numpy as np
        from lettering import LETTERS, letter

        for glyph in LETTERS:
            with self.subTest(glyph=glyph):
                points, faces = letter(glyph)
                a, b, c = points[faces].transpose(1, 0, 2)
                x1, y1 = (b - a).T
                x2, y2 = (c - a).T
                areas = (x1 * y2 - x2 * y1) / 2
                self.assertTrue(np.all(areas > 0))
                if glyph == "+":
                    # Two horizontal half strokes and one vertical stroke.
                    # Each axis spans four units plus a 0.38 cap at either end.
                    self.assertAlmostEqual(areas.sum(), 2 * 4.76 * 0.76 - 0.76**2)


class Camera(DrawingCase):
    def test_optics(self):
        base = self.draw("camera", "normal")
        large = self.draw("camera", "wide", "--edit")
        long = self.draw("camera", "long", "--swap")
        for folder in (base, large, long):
            ports = compare.check(folder / "pack.toml", ["seat", "tripod"])
            self.assertEqual(ports["seat"], (-4, 26, 32))
        for level in ("close", "play", "far"):
            before = changes.load(base, level)
            fixed = [k for k in before["parts"] if not k.startswith("lens.front.")]
            for folder in (base, large, long):
                if level != "far" and find_spec("numpy"):
                    # A thin triangle between rotated strokes flipped on the wider bezel.
                    import numpy as np
                    from fit import geometry

                    record = changes.load(folder, level)
                    parts = dict(geometry((folder / (level + ".glb")).read_bytes(), record))
                    a, b, c = parts["lens.front.legend"].transpose(1, 0, 2)
                    self.assertTrue(np.all(np.cross(b - a, c - a)[:, 2] > 0))
                if folder == base:
                    continue
                delta = changes.compare(before, changes.load(folder, level), protected=fixed)
                self.assertFalse(delta["mounts"])
                self.assertTrue(delta["parts"]["lens.front.barrel"]["reshaped"])
        self.draw(
            "camera",
            "bad",
            "--jam",
            rejection=(
                "lens.lever crosses body.release at -35 deg, 0 mm forward. Entry, seated start and lock clear."
            ),
        )
        self.draw("camera", "lost", "--missing", rejection="unknown. Restore missing lens.lug1")
        self.unchanged(base, self.draw("camera", "undo"))

    def test_loading(self):
        base = self.draw("camera", "closed")
        opened = self.draw("camera", "open", "--open")
        approach = self.draw("camera", "load", "--open", "--load")
        self.draw("camera", "sealed", "--load", rejection="Open the back")
        bare = self.draw("camera", "empty", "--open", "--empty")
        wound = self.draw("camera", "wind", "--wind")
        entry = self.draw("camera", "entry", "--entry")
        middle = self.draw("camera", "turn", "--turn")
        for level in ("close", "play", "far"):
            initial = changes.load(base, level)
            for path, prefix in [(opened, "back."), (wound, "wind."), (entry, "lens."), (middle, "lens.")]:
                parts = changes.compare(initial, changes.load(path, level))["parts"]
                self.assertEqual(set(parts), {k for k in initial["parts"] if k.startswith(prefix)})
                for delta in parts.values():
                    self.assertTrue(delta["rotated"])
                    self.assertLessEqual(delta.keys(), {"rotated", "moved_mm"})
            full = changes.load(opened, level)
            shifted = changes.compare(full, changes.load(approach, level))["parts"]
            self.assertEqual(set(shifted), {k for k in full["parts"] if k.startswith("film.")})
            for move in shifted.values():
                self.assertEqual(set(move), {"moved_mm"})
                x, y, z = move["moved_mm"]
                self.assertEqual((x, y), (0, 0))
                self.assertAlmostEqual(z, -28, places=10)
            removed = changes.compare(full, changes.load(bare, level))["parts"]
            self.assertEqual(removed, {k: {"removed": True} for k in full["parts"] if k.startswith("film.")})
            self.assertIn("film.can", removed)

    def test_separate_copies(self):
        assembled = self.draw("camera", "assembled")
        for group in ("body", "lens"):
            single = self.draw("camera", group, "--part", group)
            required = "seat" if group == "body" else "flange"
            ports = compare.check(single / "pack.toml", [required])
            self.assertEqual(ports[required], (-4, 26, 32) if group == "body" else (0, 0, 0))
            for level in ("close", "play", "far"):
                all_parts = changes.load(assembled, level)["parts"]
                parts = changes.load(single, level)["parts"]
                self.assertEqual(
                    {k for k in all_parts if k.startswith("lens.") == (group == "lens")},
                    set(parts),
                )
                for name, part in parts.items():
                    for key in ("shape", "finish", "shading"):
                        self.assertEqual(part[key], all_parts[name][key])
                if find_spec("numpy"):
                    import numpy as np
                    from fit import geometry

                    def triangles(folder, level=level):
                        record = changes.load(folder, level)
                        return dict(geometry((folder / (level + ".glb")).read_bytes(), record))

                    original = triangles(assembled)
                    at = changes.load(assembled, level)["mounts"]["seat"]["at_mm"]
                    for name, faces in triangles(single).items():
                        placed = faces + at if group == "lens" else faces
                        np.testing.assert_allclose(placed, original[name], rtol=0, atol=0.00002, err_msg=name)
