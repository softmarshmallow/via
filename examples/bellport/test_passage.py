"""Small synthetic meshes exercise the district review outside the town."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from passage import clearance, perimeter, grade
from itertools import product


def box(lo, hi):
    points = list(product(*zip(lo, hi)))
    quads = (
        (0, 1, 3, 2),
        (4, 5, 7, 6),
        (0, 1, 5, 4),
        (2, 3, 7, 6),
        (0, 2, 6, 4),
        (1, 3, 7, 5),
    )
    return (
        lo,
        hi,
        np.array(
            [
                [points[a], points[b], points[c]]
                for q in quads
                for a, b, c in ((q[0], q[1], q[2]), (q[2], q[3], q[0]))
            ]
        ),
    )


class TestReceipt(unittest.TestCase):
    def test_impingement(self):
        q = [0, 0, 0, 1800, 2900, 2100]
        self.assertIsNone(clearance(q, {}))
        for h, hit in ((2099, True), (2100, False), (2101, False)):
            self.assertEqual(
                bool(clearance(q, {"lamp": box([800, 150, h], [960, 370, 3000])})), hit
            )

    def test_wall(self):
        req = {"rim": [0, 5000, 0, 200], "opening": [1000, 3000], "grip_end": False}
        wall = box([0, -100, 200], [1000, 100, 1300])
        other = box([3001, -100, 200], [5000, 100, 1300])
        stock = {"coping": wall, "pier": other}
        row = perimeter(req, dict(visual=stock, collider=stock), [])
        self.assertEqual(row["visible"], [[3000, 3001]])
        self.assertEqual(row["block"], [[3000, 3001]])
        self.assertEqual(row["grip"], [[0, 1000], [3000, 5000]])
        self.assertIsNone(perimeter(req, {}, []))

    def test_both_bearings(self):
        q = box([0, 0, 0], [3000, 5000, 300])
        self.assertEqual(grade(q, [[1500, 0, 300], [1500, 5000, 300]], 1500), [0, 0])
        self.assertEqual(grade(q, [[1500, 0, 300], [1500, 5000, 302]], 1500), [0, 2])

    def test_missing_channel_and_unsupported_cut(self):
        from passage import inspect
        from test_rise import LEASES, plan

        self.assertEqual(inspect(plan(LEASES, {}), {})["state"], "unknown")
        q = box([0, 0, 0], [3000, 5000, 300])
        self.assertIsNone(grade(q, [[1500, 0, 300], [2000, 5000, 300]], 1500))
        self.assertIsNone(grade(None, [[1500, 0, 300], [1500, 5000, 300]], 1500))
