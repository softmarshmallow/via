"""Direct distance and side, Appearance §§3.3 and 4.1."""

from fractions import Fraction
from pathlib import Path
import tomllib
import unittest

if not __package__:
    __package__ = "lib.appearance"

from .geometry import GeometryError, Rectangle, boundary_distance


class BoundaryVectors(unittest.TestCase):
    def test_distance_vectors(self):
        path = Path(__file__).resolve().parents[2] / "spec/vectors/appearance/geometry.toml"
        rows = tomllib.loads(path.read_text(encoding="utf-8"))["vector"]
        checked = set()
        for name, row in rows.items():
            if row["family"] != "distance":
                continue
            checked.add(name)
            given, want = row["input"], row["expected"]
            if isinstance(given, list):
                for case, result in zip(given, want, strict=True):
                    with self.subTest(name=name, reason=result["reason"]):
                        with self.assertRaises(GeometryError) as caught:
                            boundary = (Rectangle(**case["rectangle"]) if "rectangle" in case
                                        else case["segment_mm"])
                            boundary_distance(case["point_mm"], boundary)
                        self.assertEqual(caught.exception.outcome, result["outcome"])
                        self.assertEqual(caught.exception.reason, result["reason"])
                continue
            rectangle = Rectangle(**given["rectangle"])
            for point, side, distance in zip(given["points_mm"], want["side"], want["distance_mm"], strict=True):
                with self.subTest(name=name, point=point):
                    result = boundary_distance(point, rectangle)
                    self.assertEqual(result.side, side)
                    self.assertAlmostEqual(result.distance_mm, distance, delta=0.001)
                    self.assertEqual(rectangle.contains(point), side != "outside")
        self.assertEqual(checked, {"rect_sides", "rect_rotated", "rect_precise", "rect_invalid"})

    def test_rotated_corner_and_nearby_points(self):
        # (3, 4) and (-1.6, 1.2) reach both positive limits.
        rect = Rectangle((0, 0), (5, 2), ((0.6, 0.8), (-0.8, 0.6)))
        self.assertEqual(boundary_distance((1.4, 5.2), rect).side, "on")
        self.assertTrue(rect.contains((1.4, 5.2)))
        for y, expected in [(5.19999999, "inside"), (5.20000001, "outside")]:
            self.assertEqual(boundary_distance((1.4, y), rect).side, expected)

    def test_fractional_origin_with_a_large_offset(self):
        # Subtract the declared centre before converting a distance for display.
        centre = 10**15
        rect = Rectangle((centre, 0), (1, 1))
        gap = Fraction(1, 5000)
        result = boundary_distance((centre + 1 + gap, 0), rect)
        self.assertEqual(result.side, "outside")
        self.assertAlmostEqual(result.distance_mm, float(gap), places=10)

    def test_unreportable_distance(self):
        rect = Rectangle((0, 0), (1, 1))
        # At this scale even rounding to the nearest float can lose a whole mm.
        self.assertEqual(boundary_distance((10**16 + 1, 0), rect).distance_mm, 10**16)
        for x in (10**16 + 2, 10**400):
            with self.subTest(x=x), self.assertRaisesRegex(GeometryError, "distance_out_of_range"):
                boundary_distance((x, 0), rect)

    def test_no_interior_from_missing_or_invalid_geometry(self):
        for axes in [((1, 0), (1, 0)), ((2, 0), (0, 1)), ((1, 0),), ((1, 0), (0, float("nan")))]:
            with self.subTest(axes=axes), self.assertRaises(GeometryError):
                Rectangle((0, 0), (1, 2), axes)
        for point in [None, (1,), (1, float("inf")), (False, 0), ("1", 2), (1, 2, 3)]:
            with self.subTest(point=point), self.assertRaises(GeometryError):
                boundary_distance(point, Rectangle((0, 0), (1, 1)))
        with self.assertRaises(GeometryError):
            boundary_distance((0, 0), None)
