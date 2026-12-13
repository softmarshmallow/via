"""Conformance vectors for a common-plane prismatic interference check."""

import unittest
from decimal import Inexact, localcontext

if not __package__:
    __package__ = "lib.masonry"

from .interference import Interference, Prism, find_interferences


def block(name, x0=0, x1=40, y0=0, y1=40, depth=(0, 60)):
    return Prism(name, ((x0, y0), (x1, y0), (x0, y1), (x1, y1)), depth)


class InterferenceTests(unittest.TestCase):
    def test_overlapping_boxes_with_clear_diagonal_faces(self):
        left = Prism("left", ((0, 0), (40, 0), (0, 40)), (0, 60))
        right = Prism("right", ((20, 40), (40, 20), (40, 40)), (0, 60))
        self.assertEqual(find_interferences([left, right]), ())
        self.assertEqual(find_interferences([right, left]), ())

    def test_separating_axis_from_the_second_profile_is_required(self):
        a = block("a", 0, 10, 0, 10)
        b = Prism("b", ((8, 14), (14, 8), (14, 14)), (0, 60))
        self.assertEqual(find_interferences([a, b]), ())
        self.assertEqual(find_interferences([a, b], clearance_mm=1.4), ())
        self.assertEqual(
            find_interferences([a, b], clearance_mm=1.5),
            (Interference("a", "b", -1.414213562),),
        )

    def test_contact_at_face_edge_and_corner(self):
        for other in (
            block("other", 40, 80),
            block("other", 40, 80, 40, 80),
            block("other", 40, 80, 40, 80, depth=(60, 100)),
            block("other", depth=(60, 100)),
            Prism("other", ((0, 40), (40, 0), (40, 40)), (0, 60)),
        ):
            with self.subTest(other=other):
                left = Prism("left", ((0, 0), (40, 0), (0, 40)), (0, 60))
                self.assertEqual(find_interferences([left, other]), ())

    def test_measures_extrusion_overlap_and_respects_clearance(self):
        left = Prism("left", ((0, 0), (40, 0), (0, 40)), (0, 60))
        insert = Prism("insert", ((10, 10), (25, 10), (10, 25)), (55, 80))
        self.assertEqual(
            find_interferences([left, insert]), (Interference("insert", "left", 5.0),)
        )
        self.assertEqual(find_interferences([left, insert], clearance_mm=-5), ())
        self.assertEqual(len(find_interferences([left, insert], clearance_mm=-4.99)), 1)
        self.assertEqual(find_interferences([left, block("far", depth=(61, 90))]), ())

    def test_diagonal_depth_uses_normalized_axis(self):
        a = Prism("a", ((0, 0), (40, 0), (0, 40)), (0, 100))
        b = Prism("b", ((18, 18), (40, 18), (18, 40)), (0, 100))
        with localcontext() as context:
            context.prec = 2
            context.traps[Inexact] = True
            (hit,) = find_interferences([a, b])
        self.assertAlmostEqual(hit.penetration_mm, 2.828427125, places=9)
        self.assertEqual(len(find_interferences([a, b], clearance_mm=-2.828427124)), 1)
        self.assertEqual(find_interferences([a, b], clearance_mm=-2.828427125), ())

    def test_containment_is_translation_depth(self):
        outer = block("outer", depth=(0, 100))
        inner = block("inner", 5, 7, 10, 15, (20, 30))
        self.assertEqual(
            find_interferences([outer, inner]), (Interference("inner", "outer", 7.0),)
        )

    def test_positive_clearance_flags_near_gaps_and_touch(self):
        a = block("a")
        b = block("b", 42, 80)
        self.assertEqual(find_interferences([a, b], clearance_mm=2), ())
        self.assertEqual(
            find_interferences([a, b], clearance_mm=2.01),
            (Interference("a", "b", -2.0),),
        )
        self.assertEqual(
            find_interferences([a, block("b", 40, 80)], clearance_mm=1),
            (Interference("a", "b", 0.0),),
        )

    def test_cloud_order_and_large_translations_leave_results_stable(self):
        offset = 10**18
        x0, x1 = offset, offset + 40
        a = block("a", x0, x1)
        points = (*reversed(a.points_mm), a.points_mm[0], (x0 + 5, 7), (x1, 28))
        a = Prism("a", points, a.extrusion_mm)
        b = block("b", x1 - 1, x1 + 40)
        c = block("c", x1 - 2, x1 + 40)
        expect = (
            Interference("a", "b", 1.0),
            Interference("a", "c", 2.0),
            Interference("b", "c", 40.0),
        )
        self.assertEqual(find_interferences(iter([b, c, a])), expect)
        self.assertEqual(find_interferences(iter([c, a, b])), expect)

    def test_rejects_invalid_parts_and_clearance(self):
        for invalid in (
            Prism("bad", ((0, 0), (0, 10), (0, 20)), (0, 1)),
            Prism("bad", ((0, 0), (0, 10), (10, 0.5)), (0, 1)),
            Prism("bad", ((0, 0), (0, 10), (10, 0)), (0, 0.5)),
            block("bad", depth=(2, 1)),
            block("bad", depth=(1, 1)),
        ):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "bad"):
                find_interferences([invalid])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            find_interferences([block("duplicate"), block("duplicate")])
        with self.assertRaisesRegex(ValueError, "name"):
            find_interferences([block("")])
        with self.assertRaisesRegex(ValueError, "clearance"):
            find_interferences([], clearance_mm=float("nan"))
