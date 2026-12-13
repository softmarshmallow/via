"""Inspect the bed in metres, before lighting or material."""

import unittest

if not __package__:
    __package__ = "lib.land"

from .wind_ripples import WindRipples


class WindRippleTests(unittest.TestCase):
    def test_seams_and_rotation(self):
        field = WindRipples(seed=-3)
        args = {"step_m": 1 / 32, "cols": 33, "rows": 33}
        tile = field.grid(east_m=-1, north_m=-1, **args)
        east = field.grid(east_m=0, north_m=-1, **args)
        north = field.grid(east_m=-1, north_m=0, **args)
        self.assertEqual(tile[-1], north[0])
        self.assertEqual([r[-1] for r in tile], [r[0] for r in east])
        rotated = WindRipples(seed=-3, wind_to_deg=0)
        for i, row in enumerate(tile):
            self.assertEqual(row[0], rotated.relief(1 - i / 32, -1))
        self.assertNotEqual(tile, WindRipples().grid(east_m=-1, north_m=-1, **args))

    def test_mask(self):
        field = WindRipples()
        points = [field.relief(i / 64, 0) for i in range(65)]
        self.assertLess(min(points), -0.004)
        self.assertGreater(max(points), 0.004)
        for i, z in enumerate(points):
            self.assertEqual(field.relief(i / 64, 0, mask=0), 0)
            self.assertEqual(field.relief(i / 64, 0, mask=0.5), z / 2)

    def test_crest_divides_and_one_arm_ends(self):
        field = WindRipples()

        def section(y):
            z = [field.relief(i / 1000, y) for i in range(1100, 1501)]
            peaks = [i for i in range(1, len(z) - 1) if z[i - 1] < z[i] > z[i + 1]]
            return z, peaks

        self.assertEqual(len(section(2.25)[1]), 1)
        gap = 0
        depth = 0
        for y in (2.05, 1.95, 1.85, 1.75, 1.65, 1.05):
            z, (a, b) = section(y)
            self.assertGreater(min(z[a], z[b]), 0.0049)
            self.assertGreater(b - a, gap)
            gap = b - a
            drop = min(z[a], z[b]) - min(z[a:b])
            self.assertGreater(drop, depth)
            depth = drop
        self.assertGreater(gap, 170)
        self.assertGreater(depth, 0.0099)
        for y in (0.85, 0.75, 0.65, 0.55):
            z, (a, b) = section(y)
            self.assertGreater(z[a], 0.0049)
            self.assertLess(z[b], (y - 0.55) * 0.015)
        self.assertEqual(len(section(0.35)[1]), 1)

    def test_site_boundaries(self):
        from .wind_ripples import _section, _value

        epsilon = 1e-7
        for i in range(-3, 3):
            for j in range(-3, 3):
                x = 8 * i
                y = 13 * j - 6 * _value(23, 3, i, 0)
                for k in range(17):
                    self.assertAlmostEqual(
                        _section(23, x - epsilon, y + k),
                        _section(23, x + epsilon, y + k),
                        places=5,
                    )
                    self.assertAlmostEqual(
                        _section(23, x + k / 2, y - epsilon),
                        _section(23, x + k / 2, y + epsilon),
                        places=5,
                    )

    def test_invalid_parameters(self):
        for kwargs in (
            {"seed": True},
            {"spacing_m": 0},
            {"amplitude_m": -1},
            {"wind_to_deg": 22},
            {"spacing_m": float("inf")},
        ):
            with self.assertRaises(ValueError):
                WindRipples(**kwargs)
        field = WindRipples()
        for args in ((0, 0, -0.1), (0, 0, 2), (0, float("nan")), (float("inf"), 1)):
            with self.assertRaises(ValueError):
                field.relief(*args)
        with self.assertRaises(ValueError):
            field.grid(east_m=0, north_m=0, step_m=0, cols=1, rows=1)
