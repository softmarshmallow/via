"""Grid registration, linear quantisation and nearest-cell protection (§4.2)."""

from fractions import Fraction
from pathlib import Path
import tomllib
import unittest

if not __package__:
    __package__ = "lib.appearance"

from .geometry import GeometryError
from .sampling import Encoding, Grid, minimum_threshold


class SamplingVectors(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[2] / "spec/vectors/appearance/geometry.toml"
        row = tomllib.loads(path.read_text(encoding="utf-8"))["vector"][self._testMethodName[5:]]
        self.given, self.expected = row["input"], row["expected"]

    def test_grid_limits(self):
        s, e = self.given, self.expected
        grid = Grid(s["lower_left_mm"], s["extent_mm"], s["samples"])
        for point, cell, centre, row in zip(s["points_mm"], e["ij"], e["centre_mm"], e["file_row"], strict=True):
            with self.subTest(point=point):
                i, j = grid.ij(point)
                self.assertEqual([i, j], cell)
                self.assertEqual(list(grid.centre_mm(i, j)), centre)
                self.assertEqual(grid.file_row(j), row)

    def test_grid_invalid(self):
        for s, e in zip(self.given, self.expected, strict=True):
            with self.subTest(reason=e["reason"]):
                with self.assertRaises(GeometryError) as caught:
                    if "range_mm" in s:
                        Encoding(*s["range_mm"], bits=s["bits"]).encode(s["value_mm"])
                    else:
                        Grid(s["lower_left_mm"], s["extent_mm"], s["samples"]).ij(s["point_mm"])
                self.assertEqual(caught.exception.outcome, e["outcome"])
                self.assertEqual(caught.exception.reason, e["reason"])

    def test_quantise_even(self):
        s, e = self.given, self.expected
        channel = Encoding(*s["range_mm"], bits=s["bits"])
        codes = [channel.encode(value) for value in s["values_mm"]]
        self.assertEqual(codes, e["codes"])
        self.assertEqual(channel.max_error, e["max_quantisation_error_mm"])
        for code, value in zip(codes, s["values_mm"], strict=True):
            self.assertAlmostEqual(channel.decode(code), value, delta=channel.max_error)

    def test_minimum_margin(self):
        s, e = self.given, self.expected
        limit = minimum_threshold(s["margin_mm"], s["cell_mm"], s["centre_error_mm"])
        self.assertEqual(limit, e["threshold_mm"])
        self.assertEqual([d <= limit for d in s["decoded_mm"]], e["protect"])


class SamplingChecks(unittest.TestCase):
    def test_reported_codes_keep_decimal_ties_and_range(self):
        # Binary64 distances and fractions enter the encoder as decimal text.
        # Using their exact binary ratios instead would change some of these ties.
        for channel in (Encoding(-0.1, 0.5, 2), Encoding(-12, 31),
                        Encoding(Fraction(-1, 3), Fraction(4, 7), 64)):
            for value in (-0.1, -5e-324, 0., 0.2, 0.4, 0.4000000000000001, 0.5):
                self.assertEqual(channel._reported(value), channel.encode(value))
        for value in (-0.10000000000000002, 0.5000000000000001):
            with self.assertRaisesRegex(GeometryError, "outside_encoding_range"):
                Encoding(-0.1, 0.5, 2)._reported(value)

    def test_affine_codes_match_individual_rounding(self):
        channel = Encoding(-1, 2, 4)
        # Halfway codes on each step in both directions. Only exact ties round to even.
        tiny = Fraction(1, 10**30)
        for offset in (0, -tiny, tiny):
            for step in (Fraction(1, 5), Fraction(-1, 5), Fraction(0)):
                start = (Fraction(-9, 10) if step > 0 else Fraction(19, 10)) + offset
                points = [start + step*i for i in range(15)]
                self.assertEqual(channel._line(start, step, 15),
                                 [channel.encode(v) for v in points])
        with self.assertRaisesRegex(GeometryError, "outside_encoding_range"):
            channel._line(Fraction(1), Fraction(1, 10) + tiny, 11)

    def test_exact_internal_ties_and_centres(self):
        grid = Grid((0.1, -1), (0.3, 1), (3, 3))
        self.assertEqual(grid.cell_mm, (Fraction(1, 10), Fraction(1, 3)))
        self.assertEqual(grid.ij((0.3, Fraction(-1, 3))), (2, 2))
        self.assertEqual(grid.ij((0.29999999, -0.333334)), (1, 1))
        self.assertEqual(grid.centre_mm(2, 1), (Fraction(7, 20), Fraction(-1, 2)))
        with self.assertRaises(GeometryError):
            grid.ij((0.4, 0.00000001))

    def test_invalid_counts_extents_and_indices(self):
        for counts in ((1, 0), (-1, 1), (True, 1), (1, 1.0), (1,), None):
            with self.subTest(counts=counts), self.assertRaises(GeometryError):
                Grid((0, 0), (1, 1), counts)
        for extent in ((1, 0), (-1, 1), (1, float("inf"))):
            with self.subTest(extent=extent), self.assertRaises(GeometryError):
                Grid((0, 0), extent, (3, 2))
        grid = Grid((0, 0), (1, 1), (3, 2))
        for i in (-1, 3, 0.5, True):
            with self.subTest(i=i), self.assertRaises(GeometryError):
                grid.centre_mm(i, 1)
        with self.assertRaises(GeometryError):
            grid.file_row(2)

    def test_unsigned_codes_and_decimal_ties(self):
        channel = Encoding(-0.1, 0.5, 2)
        self.assertEqual([channel.encode(v) for v in (0, 0.2, 0.4)], [0, 2, 2])
        for invalid in (-1, 4, 2.0, False):
            with self.subTest(invalid=invalid), self.assertRaises(GeometryError):
                channel.decode(invalid)
        for args in [(1, 1), (1, 0), (0, 10**400), (0, Fraction(1, 10**400)),
                     (0, 1, 0), (0, 1, True), (0, 1, 1.5)]:
            with self.subTest(args=args), self.assertRaises(GeometryError):
                Encoding(*args)

    def test_minimum_bound_is_conservative(self):
        cutoff = minimum_threshold(3, (1, 1), 0.001)
        extra = Fraction.from_float(cutoff) - Fraction(3001, 1000)
        self.assertGreaterEqual(extra**2, Fraction(1, 2))
        for args in [(-1, (1, 1), 0), (0, (0, 1), 0), (0, (1, 1), -0.01)]:
            with self.subTest(args=args), self.assertRaises(GeometryError):
                minimum_threshold(*args)
