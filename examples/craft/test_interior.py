"""The wall can lose a corner without losing the opposite sash or desk."""

from importlib.util import find_spec

import changes
import compare
from test_gallery import DrawingCase


class Interior(DrawingCase):
    def check_insert(self, base, sash, level):
        import numpy as np
        from fit import geometry

        def read(folder):
            model = (folder / (level + ".glb")).read_bytes()
            return dict(geometry(model, changes.load(folder, level)))

        placed = read(base)
        for key, tris in read(sash).items():
            # The local sash faces +Z. A quarter turn puts it in the west wall.
            expected = tris[:, :, (2, 1, 0)] * (1, 1, -1) + (-2400, 0, 1710)
            np.testing.assert_allclose(placed[key], expected, rtol=0, atol=0.001, err_msg=key)

    def test_corner(self):
        base = self.draw("interior", "base")
        strip = self.draw("interior", "strip", "--strip")
        cut = self.draw("interior", "cut", "--edit")
        broken = self.draw("interior", "broken", "--swap")
        sash = self.draw("interior", "sash", "--sash")
        for folder in (base, strip, cut, broken):
            dims = compare.check(folder / "pack.toml", ["corner", "window", "desk"])
            self.assertEqual(dims["corner"], (0, 0, 0))
        compare.check(sash / "pack.toml", ["window"])
        for level in ("close", "play", "far"):
            if find_spec("numpy"):
                self.check_insert(base, sash, level)
            a = changes.load(base, level)
            keep = [k for k in a["parts"] if not k.startswith(("bay.", "return.", "rubble."))]
            for key in ("desk.top", "sash.sill", "supply.hot", "power.box"):
                self.assertIn(key, keep)
            stripped = changes.compare(a, changes.load(strip, level), protected=keep)
            for key, flags in stripped["parts"].items():
                if key in ("bay.base", "bay.face"):
                    self.assertTrue(flags["reshaped"])
                else:
                    self.assertTrue(key.startswith("bay.ink"))
                    self.assertEqual(flags, {"removed": True})
            self.assertIn("bay.face", stripped["parts"])
            for folder in (cut, broken):
                edit = changes.compare(a, changes.load(folder, level), protected=keep)
                self.assertFalse(edit["mounts"])
                self.assertTrue(edit["parts"]["bay.face"]["reshaped"])
                self.assertIn("bay.stud2", edit["parts"])
                self.assertEqual(folder == broken, "return.face" in edit["parts"])
            single = changes.load(sash, level)["parts"]
            self.assertEqual(single.keys(), {k for k in a["parts"] if k.startswith("sash.")})
            for key in single:
                for fact in ("shape", "shading", "finish"):
                    self.assertEqual(single[key][fact], a["parts"][key][fact])
        self.draw("interior", "bar", "--edit", "--block", rejection="far bay.stray")
        self.draw("interior", "skin", "--swap", "--patch", rejection="play return.patch")
        self.draw("interior", "seat", "--missing", rejection="missing sash.sill")
        self.draw("interior", "stump", "--swap", "--stump", rejection="missing bay.stud2.crown")
        self.unchanged(base, self.draw("interior", "undo"))
