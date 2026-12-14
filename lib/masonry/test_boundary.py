"""Ownership of the exposed skin, spec/masonry.md section 12."""

import unittest

if not __package__:
    __package__ = "lib.masonry"

from .boundary import Panel, partition


class Boundary(unittest.TestCase):
    def test_partial_cover_and_abutting_step(self):
        shelf = Panel("shelf", "clay", (0, 0, 120000, 80000))
        slab = Panel("slab", "stone", (30000, 0, 120000, 40000))
        step = Panel("step", "tile", (60000, 40000, 90000, 60000))
        pieces = partition(shelf, [slab])
        self.assertEqual([p.bounds_um for p in pieces], [(0, 0, 30000, 80000),
                         (30000, 40000, 120000, 80000), slab.bounds_um])
        result = partition(shelf, [slab, step])
        self.assertEqual(result, partition(shelf, [step, slab]))
        self.assertEqual(partition(shelf, [slab]), pieces)
        for x in range(5000, 120000, 10000):
            for y in range(5000, 80000, 10000):
                expected = slab if x > 30000 and y < 40000 else (
                    step if 60000 < x < 90000 and 40000 < y < 60000 else shelf)
                piece, = (p for p in result for a, b, c, d in [p.bounds_um] if a < x < c and b < y < d)
                self.assertEqual((piece.owner, piece.material), (expected.owner, expected.material))
        area = 0
        for p in result:
            for (x, y, z), (a, b, _), (c, d, _) in p.triangles_um():
                det = (a-x)*(d-y) - (b-y)*(c-x)
                self.assertGreater(det, 0)
                area += det
        self.assertEqual(area, 2 * 120000 * 80000)

    def test_only_owned_patches(self):
        base = Panel("base", "clay", (-1, -1, 3, 3))
        self.assertEqual(partition(base, []), (base,))
        lid = Panel("cover", "green", base.bounds_um)
        self.assertEqual(partition(base, [lid]), (lid,))
        for bad in ([base], [lid, Panel("step", "tile", (1, 1, 2, 2))],
                    [Panel("outside", "gold", (1, 1, 4, 3))]):
            with self.assertRaises(ValueError):
                partition(base, bad)
        for bounds in ((0, 0, 0, 1), (1, 1, 0.5, 3)):
            with self.assertRaises(ValueError):
                Panel("cap", "lime", bounds)
