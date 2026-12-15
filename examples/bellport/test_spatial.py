"""Small source and kit contracts. The installed trials exercise the bound scene."""

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "steps")]
import descent
from kit import Scene

from spatial import bounds, floor_faces, inspect_use, tiles


class Plan(unittest.TestCase):
    def test_two_firm_choices(self):
        with self.assertRaisesRegex(ValueError, "court/mid.*turn_mm"):
            descent.blueprint({"turn_mm": 3000})

    def test_scope(self):
        base = descent.blueprint({})
        closed = descent.blueprint({"boarded": True})
        self.assertEqual(set(base["uses"]) - set(closed["uses"]), {"ribbons"})
        self.assertIn("bypass", closed["uses"])
        self.assertIn("ribbons", closed["ends"])

    def test_repair(self):
        def build(**params):
            scene = Scene()
            descent.landing(
                scene.at("court", 0, 0, 2), descent.blueprint(params), params
            )
            return scene.groups["court"]

        good = build()
        self.assertEqual(set(good) - set(build(missing=True)), {"mid_corner"})
        self.assertEqual(set(good), set(build(turn_mm=2600)))
        self.assertEqual(good, build())

    def test_floor_union_and_gate(self):
        turn = descent.blueprint({})["uses"]["turn"]
        lo, hi = bounds(turn)
        self.assertEqual(lo, [6600, 45050, 10400])
        self.assertEqual(hi, [11400, 47250, 10400])
        first = [6000, 45000, 12000, 46650]
        last = [7200, 46650, 12000, 47250]
        # Overlapping coverage cannot compensate for the missing corner.
        corner = [6600, 46650, 7200, 47250]
        self.assertEqual(tiles(lo, hi, [first, first, last]), [corner])
        self.assertFalse(tiles(lo, hi, [first, last, corner]))

    def test_exit_orientation_is_independent_of_clearance(self):
        apron = descent.blueprint({})["uses"]["ribbons"]
        terrain = np.full((241, 481), 2)
        result = inspect_use(
            "ribbons", {**apron, "leave": [0, -1]}, {}, terrain, "visual"
        )
        self.assertTrue(result["entry"])
        self.assertFalse(result["departure"])
        self.assertIsNone(result["forward"])
        self.assertFalse(result["passed"])

    def test_unverified_top(self):
        gallery = descent.blueprint({})["uses"]["gallery"]
        lo, hi = bounds(gallery)
        mesh = np.array([[lo, hi, [lo[0], hi[1], hi[2]]]])
        rows = {gallery["floor"]: (lo, hi, mesh)}
        with self.assertRaisesRegex(ValueError, "Unverified floor"):
            floor_faces("gallery", gallery, rows, None)

    def test_no_geometry_cannot_clear_a_use(self):
        gallery = descent.blueprint({})["uses"]["gallery"]
        result = inspect_use("gallery", gallery, {}, None, "collider")
        self.assertFalse(result["line_tested"])
        self.assertFalse(result["passed"])
        self.assertEqual(result["broken"], ["court/link"])


if __name__ == "__main__":
    unittest.main()
