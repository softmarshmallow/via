"""Public opening profile and stock cut vectors."""

import unittest
from decimal import localcontext
from itertools import pairwise

# Discovery rooted at lib/masonry imports this file as a top-level module.
if not __package__:
    __package__ = "lib.masonry"

from .curve import Arch, cut_opening


def area(polygon):
    return sum(x * v - y * u for (x, y), (u, v) in pairwise(polygon + polygon[:1])) / 2


def box(left, bottom, right, top):
    return ((left, bottom), (right, bottom), (right, top), (left, top))


class ProfileTests(unittest.TestCase):
    def test_spring_crown_and_growth(self):
        arch = Arch(800, 400, 1500, 600)
        self.assertEqual(arch.crown_mm, 2100)
        self.assertEqual(arch.point(-1, 0, 20), (380, 1500))
        self.assertEqual(arch.point(1, 0, 20), (1220, 1500))
        self.assertEqual(arch.point(-1, 1, 20), arch.point(1, 1, 20))
        self.assertEqual(arch.point(1, 1), (800, 2100))
        opening = arch.opening(0, 20)
        self.assertEqual(opening[:3], ((380, 0), (1220, 0), (1220, 1500)))
        self.assertIn(arch.point(1, 1, 20), opening)
        self.assertEqual(len(arch.opening(1500)), 19)
        self.assertGreater(area(opening), 0)

    def test_semicircle_and_authored_edit(self):
        semicircle = Arch(0, 1000, 0, 1000)
        self.assertEqual(semicircle.point(1, 0.5), (707.107, 707.107))
        self.assertEqual(semicircle.crown_mm, 1000)
        self.assertEqual(semicircle.point(1, 1), (0, 1000))
        self.assertEqual(semicircle.point(-1, 1), (0, 1000))
        original = Arch(800, 400, 1500, 600)
        edited = Arch(900, 450, 1500, 700)
        stock = box(0, 0, 2000, 2500)
        for arch in (original, edited):
            opening = arch.opening(0)
            cut = cut_opening(stock, opening)
            self.assertAlmostEqual(
                sum(map(area, cut)) + area(opening), area(stock), delta=3
            )
        self.assertNotEqual(original.opening(0), edited.opening(0))

    def test_band_shared_edges_and_gap(self):
        arch = Arch(0, 400, 1500, 600)
        for side in (-1, 1):
            untrimmed = arch.band(side, (0, 0.5, 1), 0, 100)
            trimmed = arch.band(side, (0, 0.5, 1), 0, 100, gap=0.02)
            self.assertEqual(len(untrimmed), 2)
            self.assertTrue(
                all(
                    len(piece) == 4 and area(piece) > 0 for piece in untrimmed + trimmed
                )
            )
            self.assertEqual(
                set(untrimmed[0]) & set(untrimmed[1]),
                {arch.point(side, 0.5), arch.point(side, 0.5, 100)},
            )
            self.assertFalse(set(trimmed[0]) & set(trimmed[1]))
            self.assertIn(arch.point(side, 0.48), trimmed[0])
            self.assertIn(arch.point(side, 0.52), trimmed[1])
            self.assertIn(arch.point(side, 0), trimmed[0])
            self.assertIn(arch.point(side, 1), trimmed[1])

    def test_independent_of_decimal_context(self):
        arch = Arch(800, 400, 1500, 600)
        stock = box(0, 1470, 1600, 1600)
        expected = cut_opening(stock, arch.opening(0, 17))
        with localcontext(prec=6):
            self.assertEqual(expected, cut_opening(stock, arch.opening(0, 17)))

    def test_cut_handles_untouched_covered_and_coincident_stock(self):
        stock = box(0, 0, 10, 10)
        self.assertEqual(cut_opening(stock, box(10, 0, 15, 10)), (stock,))
        self.assertEqual(cut_opening(stock, box(20, 20, 30, 30)), (stock,))
        self.assertEqual(cut_opening(stock, stock), ())
        self.assertEqual(cut_opening(stock, box(-1, -1, 11, 11)), ())
        self.assertEqual(cut_opening(stock, box(4, 0, 10, 10)), (box(0, 0, 4, 10),))

    def test_cut_partitions_stock_without_minimum_piece_size(self):
        stock = box(0, 0, 10, 10)
        opening = box(0.001, 2, 9.999, 8)
        pieces = cut_opening(stock, opening)
        self.assertEqual(len(pieces), 4)
        self.assertTrue(all(area(piece) > 0 for piece in pieces))
        self.assertAlmostEqual(sum(map(area, pieces)) + area(opening), area(stock))

    def test_skewed_cut_and_oblique_contact(self):
        stock = ((0, 0), (10, 0), (10, 8), (0, 10))
        opening = ((5, 3), (11, 3), (11, 5), (5, 5))
        self.assertEqual(sum(map(area, cut_opening(stock, opening))), 80)
        first = ((0, 0), (4, 0), (0, 4))
        second = ((4, 0), (4, 4), (0, 4))
        self.assertEqual(cut_opening(first, second), (first,))

    def test_invalid_inputs(self):
        with self.assertRaisesRegex(ValueError, "rise_mm"):
            Arch(0, 300, 1000, 299.9999)
        with self.assertRaisesRegex(ValueError, "x_mm"):
            Arch(float("inf"), 300, 1000, 300)
        arch = Arch(0, 300, 1000, 400)
        with self.assertRaisesRegex(ValueError, "side"):
            arch.point(0, 0)
        with self.assertRaisesRegex(ValueError, "grow_mm"):
            arch.point(1, 0, -300)
        with self.assertRaisesRegex(ValueError, "floor_mm"):
            arch.opening(1100)
        with self.assertRaisesRegex(ValueError, "joints"):
            arch.band(1, (0, 0.5, 0.5, 1), 0, 10)
        with self.assertRaisesRegex(ValueError, "gap"):
            arch.band(1, (0, 0.5, 1), 0, 10, gap=0.5)
        with self.assertRaisesRegex(ValueError, "stock"):
            cut_opening(tuple(reversed(box(0, 0, 10, 10))), box(1, 1, 2, 2))
        with self.assertRaisesRegex(ValueError, "opening"):
            cut_opening(box(0, 0, 10, 10), ((1, 1), (5, 1), (3, 2), (5, 5), (1, 5)))
        with self.assertRaisesRegex(ValueError, "opening"):
            star = ((0, 0), (9, 6), (-2, 6), (7, 0), (4, 10))
            cut_opening(box(0, 0, 10, 10), star)
