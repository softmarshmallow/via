"""Fixed examples independent of the construction rows."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "steps"))
from saffron import plan, district
from kit import Scene

LEASES = {"plots#spice_3": [61, 16, 2, 0], "plots#spice_4": [67, 16, 2, 0]}


class Passage(unittest.TestCase):
    def test_lease(self):
        for depth, rear, end in ((10000, 26000, 30500), (9000, 25000, 29500)):
            p = plan(LEASES, {"perfume_mm": depth})
            self.assertEqual(p["rear"], rear)
            self.assertEqual(p["opening"], [65750, 68250])
            self.assertEqual(p["rim"], [64000, 70000, end, 6200])
            self.assertEqual(p["link"], [[67000, end, 6200], [67000, 35000, 6800]])
            self.assertEqual(
                p["turn"], [64300, rear + 1250, 6200, 66300, rear + 3250, 8300]
            )

    def test_moving_two_owners(self):
        a, b = [], []
        for depth in (10000, 9000, 10000):
            scene = Scene()
            params = dict(perfume_mm=depth)
            district(scene, plan(LEASES, params), params)
            a.append(scene.groups)
            b.append(scene.groups["crossing"]["deck"])
        self.assertEqual(a[0], a[2])
        self.assertNotEqual(b[0], b[1])
        self.assertEqual(a[0]["tea"], a[1]["tea"])
        self.assertEqual(a[0]["plots#spice_3"], a[1]["plots#spice_3"])
        self.assertAlmostEqual(b[1][3], 32.25, delta=0.03)

    def test_no_room_for_a_return(self):
        with self.assertRaises(ValueError):
            plan(LEASES, {"perfume_mm": 13000})
