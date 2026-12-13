"""Opening-aware stock fit vectors, measured from the actual cut outlines."""

import unittest
from decimal import localcontext
from itertools import pairwise

if not __package__:
    __package__ = "lib.masonry"

from .curve import Arch, CuttableStock, cut_outlines, fit_opening_course


def box(left, bottom, right, top):
    return ((left, bottom), (right, bottom), (right, top), (left, top))


def area(points):
    return sum(x * v - z * u for (x, z), (u, v) in pairwise(points + points[:1])) / 2


def remnants(course, bottom, top, openings, joint=14):
    return tuple(
        outline
        for a, b in course
        for outline in cut_outlines(box(a + joint / 2, bottom, b - joint / 2, top), openings)
    )


def slivers(outlines, height, minimum=122, joint=14):
    return [
        points
        for points in outlines
        if area(points) < (minimum - joint) * height / 2 - 0.001
        or max(z for _, z in points) - min(z for _, z in points) < height / 3 - 0.001
    ]


class InfillTests(unittest.TestCase):
    stock = CuttableStock(340, 122)
    nominal = tuple(pairwise(range(0, 2721, 340)))

    def fit(self, bottom, top, openings, *, course=None, stock=None, lower=()):
        return fit_opening_course(
            self.nominal if course is None else course,
            bottom,
            top,
            openings,
            stock=stock or self.stock,
            lower_joints_mm=lower,
            joint_mm=14,
        )

    def assert_bond(self, fitted, start=0, end=2720, *, stock=None):
        stock = stock or self.stock
        self.assertEqual((fitted[0][0], fitted[-1][1]), (start, end))
        self.assertTrue(all(b == u for (_, b), (u, _) in pairwise(fitted)))
        for a, b in fitted:
            self.assertGreaterEqual(b - a, stock.min_cut_mm - 0.000001)
            self.assertLessEqual(b - a, stock.pitch_mm + 0.000001)

    def test_rectangular_jambs_move_both_shoulders_and_hold_remote_joints(self):
        openings = (box(705, 0, 1335, 500),)
        original = remnants(self.nominal, 100, 270, openings)
        self.assertEqual(len(slivers(original, 170)), 2)
        fitted = self.fit(100, 270, openings)
        self.assert_bond(fitted)
        self.assertEqual(fitted[0], self.nominal[0])
        self.assertEqual(fitted[-3:], self.nominal[-3:])
        self.assertNotIn(680, {b for _, b in fitted})
        self.assertNotIn(1360, {b for _, b in fitted})
        self.assertFalse(slivers(remnants(fitted, 100, 270, openings), 170))

    def test_round_pointed_and_crown_rows_have_no_slivers(self):
        for x, width, rise, bottom, top in (
            (1337, 580, 580, 780, 945),
            (1337, 450, 580, 720, 885),
            (1190, 580, 580, 900, 1035),
            (1337, 470, 640, 760, 925),
        ):
            with self.subTest(width=width, rise=rise, bottom=bottom, top=top):
                openings = (Arch(x, width, 440, rise).opening(0),)
                self.assertTrue(slivers(remnants(self.nominal, bottom, top, openings), top - bottom))
                fitted = self.fit(bottom, top, openings)
                self.assert_bond(fitted)
                self.assertFalse(slivers(remnants(fitted, bottom, top, openings), top - bottom))
                self.assertEqual(fitted[-2:], self.nominal[-2:])

    def test_multiple_openings_and_staggered_visible_joints(self):
        openings = (box(705, 0, 1335, 500), box(1725, 0, 2015, 500))
        lower = tuple(range(340, 2720, 340))
        fitted = self.fit(100, 270, openings, lower=lower)
        self.assert_bond(fitted)
        self.assertFalse(slivers(remnants(fitted, 100, 270, openings), 170))
        self.assertEqual(fitted, self.fit(100, 270, tuple(reversed(openings)), lower=reversed(lower)))
        for _, x in fitted[:-1]:
            if 550 < x < 2250 and not (705 <= x <= 1335 or 1725 <= x <= 2015):
                self.assertGreaterEqual(min(abs(x - y) for y in lower), 14)

    def test_a_joint_can_open_an_enclosed_void(self):
        openings = (box(144, 60, 176, 125),)
        fitted = self.fit(0, 185, openings, course=((0, 340),))
        self.assert_bond(fitted, 0, 340)
        self.assertEqual(len(fitted), 2)
        self.assertTrue(137 <= fitted[0][1] <= 183)
        self.assertFalse(slivers(remnants(fitted, 0, 185, openings), 185))

    def test_retains_untouched_runs_and_uses_fixed_width_when_stagger_is_impossible(self):
        course = ((-410, -170), *self.nominal, (2850, 2980))
        self.assertEqual(self.fit(501, 670, (box(705, 0, 1335, 500),), course=course), course)
        fitted = self.fit(100, 270, (box(705, 0, 1335, 500),), course=course)
        self.assertEqual((fitted[0], fitted[-1]), (course[0], course[-1]))
        self.assert_bond(fitted[1:-1])
        stock = CuttableStock(340, 340)
        self.assertEqual(
            self.fit(100, 270, (box(860, 0, 1180, 500),), stock=stock, lower=(680, 1360)),
            self.nominal,
        )

    def test_dimension_and_pitch_edits_are_reproducible(self):
        for width, rise, pitch in ((460, 560, 280), (510, 640, 410)):
            with self.subTest(width=width, rise=rise, pitch=pitch):
                opening = Arch(1341.219, width, 440, rise).opening(0, 60)
                course = tuple(pairwise(i * pitch for i in range(10)))
                stock = CuttableStock(pitch, round(pitch * 0.33, 3))
                fitted = self.fit(810.217, 975.217, (opening,), course=course, stock=stock)
                self.assert_bond(fitted, 0, 9 * pitch, stock=stock)
                self.assertFalse(
                    slivers(remnants(fitted, 810.217, 975.217, (opening,)), 165, stock.min_cut_mm)
                )
                with localcontext(prec=3):
                    self.assertEqual(
                        fitted, self.fit(810.217, 975.217, (opening,), course=course, stock=stock)
                    )

    def test_impossible_remnants_report_the_span_and_an_edit(self):
        with self.assertRaisesRegex(ValueError, r"\[0, 120\] mm.*allow different stock lengths"):
            self.fit(
                0, 185, (box(15, -10, 150, 210),), course=((0, 120),), stock=CuttableStock(120, 120)
            )
        with self.assertRaisesRegex(ValueError, r"unavoidable thin remnant.*opening floor or lintel"):
            self.fit(100, 270, (box(705, 110, 2015, 500),))
        with self.assertRaisesRegex(ValueError, "does not fit"):
            self.fit(100, 270, (), course=((0, 100),))
        with self.assertRaisesRegex(ValueError, "joint_mm"):
            fit_opening_course(self.nominal, 100, 270, (), stock=self.stock, joint_mm=135)


if __name__ == "__main__":
    unittest.main()
