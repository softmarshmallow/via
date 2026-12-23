"""Inspect paired Craft exports in the checkout and with the installed wheel."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from functools import partial
from importlib.util import find_spec
from pathlib import Path

from surfaces import report


@unittest.skipUnless(
    find_spec("numpy") and find_spec("via"),
    "Install NumPy and libvia for surface review",
)
class Surfaces(unittest.TestCase):
    def setUp(self):
        import via

        if not sys.flags.isolated and os.getenv("VIA_TEST_SOURCE"):
            from lib.review import surfaces as review
        else:
            try:
                via.runtime_path()
            except FileNotFoundError:
                self.skipTest("Use the installed libvia wheel for surface review.")
            review = via.library("review.surfaces")

        import numpy as np
        from shapes import Part

        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.report = partial(report, review, self.folder)
        self.plate = Part(
            "plate",
            "ink",
            np.array([[0, 0, 0], [10, 0, 0], [0, 10, 0]], float),
            np.array([[0, 0, 1]] * 3, float),
            np.zeros((3, 2)),
            np.array([[0, 1, 2]]),
            (0, 0, 0),
        )

    def write(self, *parts, level="close"):
        from export import encode

        model, data = encode(parts, {}, level, palette={"ink": ("000000", 0, 1, None)})
        (self.folder / f"{level}.glb").write_bytes(model)
        (self.folder / f"{level}.json").write_text(json.dumps(data))
        return data["sha256"]

    def test_same_member_and_opposed_back(self):
        import numpy as np

        self.write(replace(self.plate, faces=np.array([[0, 1, 2], [0, 1, 2], [0, 2, 1]])))
        result = self.report(limit=1)
        self.assertEqual(result["faces"], 3)
        self.assertEqual(result["same"]["pairs"], 1)
        self.assertEqual(result["opposed"]["pairs"], 2)
        (group,) = result["opposed"]["groups"]
        self.assertEqual(group["owners"], ("plate", "plate"))
        self.assertEqual(group["pairs"], 2)
        pair = result["same"]["groups"][0]["witness"]
        self.assertEqual(pair["first"], ("plate", "0"))
        self.assertEqual(pair["second"], ("plate", "1"))
        self.assertEqual(float(pair["area_mm2"]), 50)
        self.assertEqual(pair["point_um"], ["0", "0", "0"])
        self.assertEqual(pair["reason"], "unresolved")
        self.assertEqual(pair["uncertainty_um"], 2)

    def test_bound_groups_without_losing_counts(self):
        import numpy as np

        # Two faces in the first part revisit a retained pair after the cap.
        a = replace(self.plate, name="a", faces=np.array([[0, 1, 2], [0, 1, 2]]))
        b, c = replace(self.plate, name="b"), replace(self.plate, name="c")
        self.write(c, a, b)
        same = self.report(limit=2)["same"]
        self.assertEqual(same["pairs"], 6)
        self.assertEqual(same["omitted_pairs"], 3)
        self.assertEqual([g["pairs"] for g in same["groups"]], [1, 2])
        self.write(a, b, c)
        self.assertEqual(self.report(limit=2)["same"], same)
        self.assertEqual(
            self.report(limit=0)["same"],
            {"groups": [], "pairs": 6, "omitted_pairs": 6},
        )

    def test_offset_and_shared_edge(self):
        low = replace(self.plate, name="inset", at=(0, 0, 0.001))
        high = replace(self.plate, name="trim", at=(0, 0, 0.3))
        edge = replace(self.plate, name="other", points=(10, 10, 0) - self.plate.points)
        self.write(self.plate, low, high, edge)
        result = self.report()
        self.assertEqual(result["same"]["pairs"], 1)
        self.assertEqual(result["opposed"]["pairs"], 0)
        pair = result["same"]["groups"][0]["witness"]
        self.assertEqual(float(pair["separation_um"]), 1)
        self.assertEqual(pair["reason"], "unresolved")

    def test_resolution_and_receipt(self):
        import numpy as np

        self.write(self.plate.translated((1300000, 0, 0)))
        self.assertGreater(self.report()["max_step_um"], 120)
        self.write(self.plate)
        saved = (self.folder / "close.json").read_bytes()
        self.write(replace(self.plate, name="cover"))
        (self.folder / "close.json").write_bytes(saved)
        with self.assertRaisesRegex(ValueError, "unknown"):
            self.report()
        with self.assertRaisesRegex(ValueError, "unknown"):
            self.report("play")
        # The second tip flips across a nonzero edge on rounding.
        sliver = np.array([[0, 0, 0], [2.45, 1.51, 0], [1.51, 1.49, 0]]) / 1000
        for points in (self.plate.points * 0.00001, sliver):
            self.write(replace(self.plate, points=points))
            with self.assertRaisesRegex(ValueError, "plate.*triangle 0"):
                self.report()

    def test_unsafe_integer_cross_product(self):
        self.write(replace(self.plate, points=self.plate.points * 300000))
        with self.assertRaisesRegex(ValueError, "plate.*edge"):
            self.report()

    def test_command_selects_one_copy(self):
        import via

        def command(*flags):
            return subprocess.run(
                [
                    sys.executable,
                    Path(__file__).with_name("surfaces.py"),
                    self.folder,
                    *flags,
                ],
                check=False,
                text=True,
                capture_output=True,
            )

        digest = self.write(self.plate, replace(self.plate, name="cap"), level="play")
        run = command("--level", "play")
        try:
            via.runtime_path()
        except FileNotFoundError:
            # The CLI must explain a missing wheel even when the SDK source imports.
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("wheel", run.stderr)
            self.assertNotIn("Traceback", run.stderr)
            self.assertEqual(run.stdout, "")
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["level"], "play")
        self.assertEqual(result["sha256"], digest)
        self.assertEqual(result["same"]["pairs"], 1)
        for flags, message in [((), "unknown"), (("--limit", "-1"), "nonnegative")]:
            failure = command(*flags)
            self.assertNotEqual(failure.returncode, 0)
            self.assertIn(message, failure.stderr)
            self.assertNotIn("Traceback", failure.stderr)
            self.assertEqual(failure.stdout, "")
