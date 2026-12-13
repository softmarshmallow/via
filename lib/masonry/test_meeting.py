"""Vectors for fitting a declared meeting and measuring baked mesh contact."""

import unittest

# Discovery rooted at lib/masonry imports this file as a top-level module.
if not __package__:
    __package__ = "lib.masonry"

from .curve import check_contact, fit_between, solid_intervals


def box(bottom, top, *, x=0, y=0):
    a, b, c, d = (
        (x, y, bottom),
        (x + 10, y, bottom),
        (x + 10, y + 10, bottom),
        (x, y + 10, bottom),
    )
    e, f, g, h = (x, y, top), (x + 10, y, top), (x + 10, y + 10, top), (x, y + 10, top)
    return [
        (a, c, b),
        (a, d, c),
        (e, f, g),
        (e, g, h),
        (a, b, f),
        (a, f, e),
        (b, c, g),
        (b, g, f),
        (c, d, h),
        (c, h, g),
        (d, a, e),
        (d, e, h),
    ]


class FittingTests(unittest.TestCase):
    def test_fit_again_after_upper_anchor_moves(self):
        for upper in (1040, 1075.25):
            link = fit_between("landing link", 320, upper, inset_mm=20, max_span_mm=800)
            self.assertEqual(link, (300, upper + 20))
            self.assertEqual(
                check_contact("lower landing", (0, 320), link, max_overlap_mm=20), -20
            )
            self.assertEqual(
                check_contact("upper landing", link, (upper, 1400), max_overlap_mm=20),
                -20,
            )

    def test_fit_bounds_include_inset(self):
        self.assertEqual(
            fit_between("step", 10, 20, inset_mm=5, min_span_mm=20, max_span_mm=20),
            (5, 25),
        )
        with self.assertRaisesRegex(ValueError, r"step.*20 mm.*19 mm.*reduce"):
            fit_between("step", 10, 20, inset_mm=5, max_span_mm=19)
        with self.assertRaisesRegex(ValueError, r"step.*10 mm.*11 mm.*increase"):
            fit_between("step", 10, 20, min_span_mm=11)

    def test_fit_rejects_invalid_dimensions(self):
        for lower, upper, bounds in [
            (10, 10, {}),
            (20, 10, {}),
            (0, 10, {"inset_mm": -1}),
            (0, 10, {"min_span_mm": -1}),
            (0, 10, {"max_span_mm": -1}),
            (0, 10, {"min_span_mm": 11, "max_span_mm": 10}),
            (0, float("inf"), {}),
            (0, float("nan"), {}),
        ]:
            with (
                self.subTest(lower=lower, upper=upper, bounds=bounds),
                self.assertRaisesRegex(ValueError, "step"),
            ):
                fit_between("step", lower, upper, **bounds)

    def test_signed_contact_including_lattice_rounding(self):
        self.assertEqual(check_contact("joint", (0, 20), (20, 100)), 0)
        self.assertEqual(
            check_contact("joint", (0, 20), (21.25, 100), max_gap_mm=1.25), 1.25
        )
        self.assertEqual(
            check_contact("joint", (0, 20), (19.7501, 100), max_overlap_mm=0.25), -0.25
        )
        with self.assertRaisesRegex(ValueError, r"joint.*gap.*\+150 mm.*0 mm.*move"):
            check_contact("joint", (0, 20), (170, 300))
        with self.assertRaisesRegex(ValueError, r"joint.*overlap.*-2 mm.*1 mm.*move"):
            check_contact("joint", (0, 20), (18, 100), max_overlap_mm=1)

    def test_decimal_ties_match_the_course_lattice(self):
        self.assertEqual(fit_between("lattice", 0.0005, 0.0015), (0, 0.002))
        self.assertEqual(solid_intervals(box(-0.0005, 1.0005), (5, 5)), ((0, 1),))

    def test_out_of_range_inputs_report_how_to_fix_units(self):
        with self.assertRaisesRegex(
            ValueError, r"step upper anchor.*within.*check the units"
        ):
            fit_between("step", 0, 10**100)

    def test_contact_rejects_inversion_and_negative_allowance(self):
        for first, second, bounds in [
            ((20, 0), (21, 100), {}),
            ((0, 20), (30, 21), {}),
            ((0, 20), (0, 0), {}),
            ((0, 20), (-2, 100), {}),
            ((0, 20), (10, 18), {}),
            ((0, 20), (20, 30), {"max_gap_mm": -1}),
            ((0, 20), (20, 30), {"max_overlap_mm": -1}),
        ]:
            with (
                self.subTest(first=first, second=second, bounds=bounds),
                self.assertRaisesRegex(ValueError, "joint"),
            ):
                check_contact("joint", first, second, **bounds)


class ProbeTests(unittest.TestCase):
    def test_shared_diagonal_and_coincident_faces(self):
        triangles = box(0, 5) + box(5, 20)
        for at in ((5, 5), (2.5, 7.5)):
            self.assertEqual(solid_intervals(iter(triangles), at), ((0, 20),))
            self.assertEqual(solid_intervals(reversed(triangles), at), ((0, 20),))

    def test_overlap_and_disconnected_components_give_union(self):
        triangles = box(-5, 10) + box(0, 20) + box(170, 210)
        spans = solid_intervals(triangles, (5, 5))
        self.assertEqual(spans, ((-5, 20), (170, 210)))
        with self.assertRaisesRegex(ValueError, r"landing.*gap.*\+150 mm"):
            check_contact("landing", *spans)

    def test_probe_must_cross_projected_geometry(self):
        self.assertEqual(
            solid_intervals(box(0, 20) + box(20, 40, x=100), (5, 5)), ((0, 20),)
        )
        self.assertEqual(solid_intervals(box(0, 20), (30, 5)), ())

    def test_sloped_face_interpolates_height(self):
        triangles = [
            tuple((x, y, z + 0.25 * x) for x, y, z in triangle)
            for triangle in box(1.25, 5.75)
        ]
        self.assertEqual(solid_intervals(triangles, (5.5, 2.25)), ((2.625, 7.125),))

    def test_open_and_reversed_surface_are_reported(self):
        triangles = box(0, 10)
        broken = [triangles[:2], triangles[2:4], [t[::-1] for t in triangles]]
        for mesh in broken:
            with (
                self.subTest(mesh=mesh),
                self.assertRaisesRegex(ValueError, r"probe.*5.*winding"),
            ):
                solid_intervals(mesh, (5, 5))

    def test_bad_coordinates_are_reported(self):
        with self.assertRaisesRegex(ValueError, "probe.*finite"):
            solid_intervals(box(0, 20), (float("inf"), 5))
        with self.assertRaisesRegex(ValueError, "triangle.*finite"):
            solid_intervals([((0, 0, 0), (1, 1, 1), (0, 1, float("nan")))], (0.5, 0.5))


if __name__ == "__main__":
    unittest.main()
