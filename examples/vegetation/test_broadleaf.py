"""Geometry contracts for the open-grown broadleaf reference."""

import math
import unittest

from vegetation.growth import tree
from vegetation.growth.broadleaf import broadleaf


class Broadleaf(unittest.TestCase):
    def test_deterministic_seed_and_height_scaling(self):
        reference = broadleaf(seed="reference")
        self.assertEqual(reference, broadleaf(seed="reference"))
        self.assertNotEqual(reference, broadleaf(seed="alternate"))
        half = broadleaf(seed="reference", height=3.5)
        self.assertEqual(len(reference), len(half))
        for full_axis, half_axis in zip(reference, half):
            self.assertEqual(full_axis.id, half_axis.id)
            self.assertEqual(full_axis.parent, half_axis.parent)
            self.assertEqual(
                half_axis.points,
                tuple(
                    tuple(coordinate * 0.5 for coordinate in p)
                    for p in full_axis.points
                ),
            )
            self.assertEqual(
                half_axis.radii, tuple(radius * 0.5 for radius in full_axis.radii)
            )
        self.assertEqual(max(p[2] for axis in half for p in axis.points), 3.5)

    def test_native_axis_junctions_and_taper(self):
        seen = {}
        for axis in broadleaf():
            self.assertNotIn(axis.id, seen)
            self.assertEqual(len(axis.points), len(axis.radii))
            self.assertTrue(all(a != b for a, b in zip(axis.points, axis.points[1:])))
            self.assertTrue(all(a > b > 0 for a, b in zip(axis.radii, axis.radii[1:])))
            if axis.parent is None:
                self.assertEqual(axis.id, "trunk")
                self.assertEqual(axis.points[0], (0.0, 0.0, 0.0))
                self.assertGreater(axis.radii[0], 1.4 * axis.radii[2])
            else:
                parent = seen[axis.parent]
                station = parent.points.index(axis.points[0])
                self.assertGreater(parent.radii[station], axis.radii[0])
            seen[axis.id] = axis

    def test_reference_has_a_spreading_hierarchical_crown(self):
        axes = broadleaf()
        self.assertEqual(sum(axis.id.startswith("root-") for axis in axes), 4)
        scaffold = [
            axis
            for axis in axes
            if axis.id.startswith("scaffold-") and "/" not in axis.id
        ]
        self.assertEqual(len(scaffold), 5)
        self.assertGreater(scaffold[0].radii[0], 2 * scaffold[-1].radii[0])
        tips = [axis.points[-1] for axis in axes if "/twig-" in axis.id]
        self.assertGreaterEqual(len(tips), 60)
        self.assertLessEqual(len(tips), 110)
        self.assertGreater(min(z for _, _, z in tips), 2.6)
        for heading in (0.0, math.pi / 3, 2 * math.pi / 3):
            projection = [
                x * math.cos(heading) + y * math.sin(heading) for x, y, _ in tips
            ]
            self.assertGreater(max(projection) - min(projection), 5.2)

    def test_invalid_height(self):
        for height in (0.0, -8.0, float("inf"), float("nan")):
            with self.subTest(height=height), self.assertRaises(ValueError):
                broadleaf(height=height)

    def test_generic_tree_remains_independent(self):
        before = tree()
        broadleaf()
        self.assertEqual(tree(), before)
        self.assertEqual(tree()[1].id, "limb-1")
