"""A stair that fits three walls. Inspect each delivered tier independently."""

import os
import sys
from importlib.util import find_spec

import changes
import compare
from test_gallery import DrawingCase


class Escape(DrawingCase):
    def test_rest(self):
        first = self.draw("escape", "first")
        rest = self.draw("escape", "rest", "--edit")
        foundry = self.draw("escape", "foundry", "--swap")
        works = self.draw("escape", "works", "--works")
        folded = self.draw("escape", "folded", "--stow")
        module = self.draw("escape", "run", "--flight")
        for folder in [first, rest, foundry, works, folded, module]:
            marks = ["foot", "head"]
            if folder != module:
                marks.extend(["porch", "turn", "exit"])
            if folder == rest:
                marks.append("rest")
            points = compare.check(folder / "pack.toml", marks)
            self.assertEqual(points["foot"][0], -1400 if folder == works else 1400)
            self.assertEqual(points["head"][2] - points["foot"][2], 1980 if folder == foundry else 1800)
        for level in ("close", "play", "far"):
            a, b, c = [changes.load(folder, level) for folder in (first, rest, folded)]
            fixed = [k for k in a["parts"] if k.startswith(("first.", "turn.", "start.", "ladder."))]
            diff = changes.compare(a, b, protected=fixed)
            self.assertEqual(diff["parts"]["return.rest.spine"], {"added": True})
            self.assertEqual(diff["parts"]["return.step6.spine"], {"moved_mm": [-1120, 0, 0]})
            self.assertEqual(diff["mounts"]["exit"], {"moved_mm": [-1120, 0, 0]})
            motion = changes.compare(a, c)
            self.assertEqual(len(motion["parts"]), 8)
            self.assertTrue(all(k.startswith("ladder.sliding.") for k in motion["parts"]))
            self.assertTrue(all(change == {"moved_mm": [0, 1200, 0]} for change in motion["parts"].values()))
            loose = changes.load(module, level)
            self.assertEqual(loose["parts"], {k: v for k, v in a["parts"].items() if k.startswith("first.")})
        self.unchanged(first, self.draw("escape", "undo"))

    def test_broken_connections(self):
        for fault, notice in [("loose", "wall gap"), ("short", "rail gap"), ("low", "headroom")]:
            self.draw("escape", fault, "--" + fault, rejection=notice)

    def test_crossing_between_samples(self):
        if not find_spec("numpy"):
            self.skipTest("Install NumPy for route review.")
        if not sys.flags.isolated and os.getenv("VIA_TEST_SOURCE"):
            from lib.review import geometry as geo
        else:
            if not find_spec("via"):
                self.skipTest("Install libvia for route review.")
            import via

            geo = via.library("review.geometry")
        import escape
        from fit import geometry

        model = self.draw("escape", "with_rest", "--edit")
        for level in ("close", "play", "far"):
            record = changes.load(model, level)
            pieces = dict(geometry((model / (level + ".glb")).read_bytes(), record))
            escape.review(geo, pieces, record)
            # Move a small service from the ground storey between the fifth and sixth readings.
            bar = pieces["services.lip0"]
            pieces["services.lip0"] = (
                bar[:, :, [1, 2, 0]] - bar[:, :, [1, 2, 0]].mean(axis=(0, 1)) + [0, 5200, 1930]
            )
            with self.assertRaisesRegex(ValueError, "services.lip0.*headroom"):
                escape.review(geo, pieces, record)
            del pieces["services.lip0"]
            del pieces["first.step6.spine"]
            with self.assertRaisesRegex(ValueError, "support"):
                escape.review(geo, pieces, record)
