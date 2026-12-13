"""Independent crest controls, world-frame samples and composed ridge terrain."""

import unittest
from dataclasses import replace
from math import inf, nan

if not __package__:
    __package__ = "lib.land"

from .dune_ridge import DuneRidge, grade_limited
from .dunes import DuneField


class RidgeTests(unittest.TestCase):
    def setUp(self):
        self.ridge = DuneRidge(
            path=((-40, -12), (0, 12), (40, -12)),
            elevations=((-60, 14), (-20, 18), (20, 12), (60, 20)),
        )

    def test_independent_knots_and_extensions(self):
        ridge = self.ridge
        self.assertEqual(ridge.crest(-100), (-12, 14))
        self.assertEqual(ridge.crest(-20), (0, 18))
        self.assertEqual(ridge.crest(0), (12, 15))
        self.assertEqual(ridge.crest(100), (-12, 20))
        flat = replace(ridge, elevations=((1, 11),))
        straight = replace(ridge, path=((0, -2),))
        for y in range(-65, 66):
            x, h = ridge.crest(y)
            self.assertEqual(flat.crest(y), (x, 11))
            self.assertEqual(straight.crest(y), (-2, h))
            self.assertEqual(ridge.thickness(x, y), h)
            self.assertGreater(h, ridge.thickness(x - 1, y))
            self.assertGreater(ridge.thickness(x - 1, y), ridge.thickness(x + 1, y))
        self.assertAlmostEqual(ridge.thickness(13.7, 0), 14)
        self.assertEqual(ridge.thickness(12 - 4.5 * 15, 0), 0)
        self.assertEqual(ridge.thickness(12 + 1.7 * 15, 0), 0)

    def test_tangent_and_world_frame(self):
        ridge = self.ridge
        # At -20 m the path slope is 0.9. The normal projection lengthens the run.
        self.assertGreater(ridge.thickness(1.7, -20), 17)
        for angle in range(0, 360, 45):
            turned = replace(ridge, bearing_deg=angle, east_m=72, north_m=-123)
            for y in (-39, -18, 0, 22):
                e, n, h = turned.crest_point(y)
                self.assertAlmostEqual(turned.thickness(e, n), h)
        east = replace(ridge, bearing_deg=90, east_m=5, north_m=-6)
        for x in range(-22, 23):
            self.assertEqual(east.thickness(26, -6 - x), ridge.thickness(x, 21))

    def test_seeded_turns_order_and_controls(self):
        ridge = DuneRidge.meander(seed=-121)
        other = DuneRidge.meander(seed=41)
        points = list(range(-450, 451, 5))
        values = [ridge.crest(y) for y in points]
        self.assertNotEqual(values, [other.crest(y) for y in points])
        self.assertEqual(values[::-1], [ridge.crest(y) for y in reversed(points)])
        self.assertEqual(ridge.crest(0), (0, 18))
        for y in range(-360, 361, 180):
            self.assertGreater(ridge.crest(y + 45)[0], 10)
            self.assertLess(ridge.crest(y - 45)[0], -10)
            for seam in (y, y + 90):
                left, centre, right = [
                    ridge.crest(seam + d)[0] for d in (-1e-4, 0, 1e-4)
                ]
                self.assertAlmostEqual(centre - left, right - centre, places=8)
        flat = DuneRidge.meander(seed=-121, relief_m=0)
        self.assertEqual([x for x, _ in values], [flat.crest(y)[0] for y in points])

    def test_background_and_absolute_tiles(self):
        detail = DuneField(seed=11, spacing_m=30)
        for angle in (0, 45):
            ridge = replace(self.ridge, detail=detail, bearing_deg=angle)
            args = {
                "east_m": -18,
                "north_m": -19,
                "step_m": 1.5,
                "cols": 27,
                "rows": 19,
            }
            grid = ridge.grid(**args)
            background = [
                [detail.thickness(-18 + i * 1.5, -19 + j * 1.5) for i in range(27)]
                for j in range(19)
            ]
            self.assertEqual(
                grid, replace(ridge, detail=None).grid(**args, background=background)
            )
            tile = ridge.grid(east_m=-12, north_m=-10, step_m=1.5, cols=11, rows=7)
            self.assertEqual(tile, [line[4:15] for line in grid[6:13]])
            for j, line in enumerate(grid):
                for i, value in enumerate(line):
                    self.assertEqual(
                        value, ridge.thickness(-18 + i * 1.5, -19 + j * 1.5)
                    )

    def test_composed_bends_and_grade(self):
        ridge = DuneRidge.meander(detail=DuneField(spacing_m=24))
        raw = ridge.grid(east_m=-72, north_m=-72, step_m=1.5, cols=97, rows=97)
        grid = grade_limited(raw, 1.5, passes=60)
        for y in (-45, 45):
            row = grid[48 + int(y / 1.5)]
            x, h = ridge.crest(y)
            self.assertAlmostEqual(row.index(max(row)) * 1.5 - 72, x, delta=1.5)
            self.assertAlmostEqual(max(row), h, delta=0.5)
            self.assertGreater(max(row) - row[48], 1)
        for j in range(2, 95):
            for i in range(2, 95):
                h = grid[j][i]
                dx = max(abs(h - grid[j][i + d]) for d in (-1, 1))
                dy = max(abs(h - grid[j + d][i]) for d in (-1, 1))
                self.assertLess(dx * dx + dy * dy, (0.64 * 1.5) ** 2)

    def test_lift_halo_and_copy(self):
        grid = [[0.0] * 48 for _ in range(36)]
        grid[15][21] = 5
        whole = grade_limited(grid, 1, passes=5)
        self.assertGreater(whole[15][22], 0)
        self.assertEqual(grid[15][22], 0)
        small = grade_limited([row[6:40] for row in grid[3:33]], 1, passes=5)
        self.assertEqual(
            [row[10:-10] for row in small[10:-10]], [row[16:30] for row in whole[13:23]]
        )

    def test_bad_arguments(self):
        for args in (
            {"path": []},
            {"path": [(0, 1), (0, 2)]},
            {"path": [(1, nan)]},
            {"elevations": [(1, -1)]},
            {"right_run": 0},
            {"left_run": True},
            {"bearing_deg": 20},
            {"detail": True},
            {"east_m": inf},
        ):
            with self.assertRaises(ValueError):
                replace(self.ridge, **args)
        for args in (
            {"seed": True},
            {"wavelength_m": 0},
            {"relief_m": 19},
            {"amplitude_m": -1},
            {"height_m": nan},
        ):
            with self.assertRaises(ValueError):
                DuneRidge.meander(**args)
        for args in (
            {"rows": 0},
            {"cols": True},
            {"step_m": 0},
            {"background": [[nan]]},
            {"background": [[]]},
        ):
            with self.assertRaises(ValueError):
                self.ridge.grid(
                    **(
                        {"east_m": 0, "north_m": 0, "step_m": 1, "cols": 1, "rows": 1}
                        | args
                    )
                )
        with self.assertRaises(ValueError):
            self.ridge.thickness(0, inf)
        with self.assertRaises(ValueError):
            grade_limited([[0], [1, 2]], 1)
