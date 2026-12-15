"""The court chooses whether the two inner finishes should meet."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "steps"))
import descent
from kit import Scene


def stair(**params):
    scene = Scene()
    descent.flights(scene.at("court", 0, 0, 2), descent.blueprint(params), params)
    return {
        f"{group}/{key}": row for group, parts in scene.groups.items() for key, row in parts.items()
    }


class Return(unittest.TestCase):
    def test_optional_inner_cap(self):
        for depth in (2200, 2600):
            before = stair(turn_mm=depth)
            after = stair(turn_mm=depth, inner="sweep")
            cap = after.pop("court/sweep")
            self.assertEqual(before, after)
            self.assertEqual(cap[2:5], [9, 44.75, 11.43])
            self.assertAlmostEqual(cap[5], 0.50384, delta=0.0001)
            self.assertEqual(cap[-1], 0)
            self.assertEqual(before, stair(turn_mm=depth))

    def test_shared_newel(self):
        parts = stair(inner="newel")
        for key, x in (("west_arm", 8.8625), ("east_arm", 9.1375)):
            arm = parts["court/" + key]
            self.assertEqual(arm[2], x)
            self.assertEqual(arm[5], 0.155)
        self.assertEqual(parts["court/newel"][2:4], [9, 44.75])

    def test_unrecognised_detail(self):
        with self.assertRaisesRegex(ValueError, "inner"):
            stair(inner="unknown")
