"""Sand-only sections and a change of regime over the same world window."""

import unittest

if not __package__:
    __package__ = "lib.land"

from .dunes import DuneField, _section


class Dunes(unittest.TestCase):
    def test_section_and_downwind_horns(self):
        field = DuneField(seed=23, supply=0.18, wind_to_deg=90)

        # Site (1, 1), independent of any requested sample extent.
        def section(x, y=0):
            return field.thickness(131.0625 + x, 92.25 + y)

        self.assertGreater(section(0), 5)
        self.assertAlmostEqual(section(0) - section(5), 3.15)
        self.assertGreater(section(-15), section(7))
        # A thin patch may cross the hollow between the horns.
        self.assertLess(section(12), 0.06)
        for y in (-20, 16):
            self.assertGreater(section(12, y), 0.5)
            self.assertGreater(section(12, y), section(0, y))
        self.assertLess(section(0, -31), 0.06)

    def test_shoulder_and_slip_face(self):
        x, y = 131.0625, 92.25
        peak = DuneField().thickness(x, y)
        for ratio in (0.25, 2.1, 4):
            field = DuneField(brink_offset_ratio=ratio)

            def section(d, field=field):
                return field.thickness(x + d, y)

            span = peak * ratio
            self.assertEqual(section(0), peak)
            self.assertTrue(0 < peak - section(-0.001) < 1e-6)
            mid, brink = section(span / 2), section(span)
            self.assertGreater(peak, mid)
            self.assertGreater(mid - brink, peak - mid)
            self.assertAlmostEqual(peak - brink, 0.055 * span)
            self.assertAlmostEqual(brink - section(span + 1), 0.63)

    def test_brink_follows_joined_height_and_tapers(self):
        # Straight sections isolate the joined crest from horn curvature.
        sites = [(0, 0, 6, 10, 10, 0, 0, 0), (5, 0, 3, 10, 10, 0, 0, 0)]
        summit = 1  # Height-squared weighting, 36:9.
        previous = 20
        for across in (0, 5, 8, 9.5):

            def section(d, across=across):
                return _section(sites, 1, 0, summit + d, across, 2)[0]

            height = section(0)
            span = 2 * height
            self.assertTrue(0 < span < previous)
            self.assertAlmostEqual(section(span), 0.89 * height)
            self.assertAlmostEqual(section(span) - section(span + 0.1), 0.063)
            previous = span

    def test_shoulder_frame_scale_and_tiles(self):
        x, y = 131.0625, 92.25
        east = DuneField(brink_offset_ratio=2.1)
        north = DuneField(wind_to_deg=0, brink_offset_ratio=2.1)
        large = DuneField(spacing_m=168, brink_offset_ratio=2.1)
        for d in range(-5, 16):
            h = east.thickness(x + d, y)
            self.assertEqual(h, north.thickness(x, y + d))
            self.assertEqual(2 * h, large.thickness(2 * (x + d), 2 * y))
        field = DuneField(supply=0.65, wind_to_deg=45, brink_offset_ratio=4)
        grid = field.grid(east_m=40, north_m=23, step_m=0.5, cols=61, rows=40)
        tile = field.grid(east_m=49, north_m=26, step_m=0.5, cols=21, rows=19)
        self.assertEqual(tile, [row[18:39] for row in grid[6:25]])

    def test_dense_ridge_has_one_lee_break_through_the_saddle(self):
        field = DuneField(supply=0.65)
        for y in range(93, 136):
            section = [field.thickness(x, y) for x in range(110, 181)]
            peaks = [
                b
                for a, b, c in zip(section, section[1:], section[2:])
                if a < b >= c and b > 0.5
            ]
            self.assertEqual(len(peaks), 1, y)

    def test_world_frame_and_sampling_order(self):
        east, north = DuneField(), DuneField(wind_to_deg=0)
        points = [(x, y) for x in range(-210, 252, 7) for y in (-124, 0, 99, 161)]
        values = [east.thickness(x, y) for x, y in points]
        self.assertNotEqual(values, [north.thickness(x, y) for x, y in points])
        # Stay on this section. The toe of the next dune can approach
        # from a different distance after changing the wind.
        for dx in range(-20, 10):
            self.assertEqual(
                east.thickness(131.0625 + dx, 92.25),
                north.thickness(131.0625, 92.25 + dx),
            )
        self.assertEqual(values[::-1], [east.thickness(*p) for p in reversed(points)])
        self.assertNotEqual(values, [DuneField(seed=24).thickness(*p) for p in points])

    def test_supply_joins_crests(self):
        def widths(supply):
            field = DuneField(supply=supply)
            sand = {
                (x, y)
                for x in range(0, 256, 2)
                for y in range(0, 256, 2)
                if field.thickness(x, y) > 0.5
            }
            cover = len(sand) / (128 * 128)
            spans = []
            while sand:
                stack = [sand.pop()]
                ys = []
                while stack:
                    x, y = stack.pop()
                    ys.append(y)
                    for p in ((x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2)):
                        if p in sand:
                            sand.remove(p)
                            stack.append(p)
                spans.append(max(ys) - min(ys))
            return cover, max(spans)

        sparse, isolated = widths(0.18)
        dense, joined = widths(0.65)
        self.assertTrue(0.1 < sparse < 0.4)
        self.assertLess(isolated, 90)
        self.assertGreater(dense, 1.6 * sparse)
        self.assertGreater(joined, 190)

    def test_cell_edges_do_not_clip_neighbouring_deposits(self):
        for bearing in range(0, 360, 45):
            field = DuneField(seed=-19, supply=1, wind_to_deg=bearing)
            for edge in (*range(-112, 128, 32), *range(-126, 127, 84)):
                for other in range(-120, 120, 7):
                    for x, y in ((edge, other), (other, edge)):
                        before = field.thickness(x - 1e-7, y - 1e-7)
                        after = field.thickness(x + 1e-7, y + 1e-7)
                        self.assertAlmostEqual(before, after, places=5)

    def test_supply_and_scale(self):
        x, y = 131.0625, 92.25
        heights = []
        for i in range(101):
            field = DuneField(supply=i / 100)
            heights.append(
                max(field.thickness(x + dx / 50, y) for dx in range(-250, 1001))
            )
        self.assertEqual(heights[0], 0)
        self.assertEqual(sorted(heights), heights)
        self.assertLess(heights[1], 0.1)
        for dx in range(-45, 45):
            self.assertEqual(
                DuneField(spacing_m=168).thickness(2 * (x + dx), 2 * y),
                2 * DuneField().thickness(x + dx, y),
            )

    def test_streamers_and_exposed_bed(self):
        field = DuneField()
        values = [field.thickness(x, y) for x in range(256) for y in range(0, 256, 2)]
        thin = sum(0 < z < 0.06 for z in values)
        self.assertTrue(0.15 < thin / len(values) < 0.35)
        self.assertGreater(values.count(0), len(values) * 0.25)
        self.assertTrue(any(0.02 < z < 0.06 for z in values))

    def test_partial_apron_near_windward_toes(self):
        field = DuneField()
        near = far = 0
        for y in range(256):
            line = [field.thickness(x, y) for x in range(-32, 256)]
            for i in range(32, len(line)):
                if line[i - 1] <= 0.08 < line[i] and line[i - 8] < 0.06:
                    near += line[i - 8]
                    far += min(0.06, line[i - 25])
        self.assertGreater(near, far)

    def test_grade_at_saddle_and_shared_posts(self):
        field = DuneField(supply=0.65)
        grid = field.grid(east_m=40, north_m=23, step_m=0.5, cols=61, rows=40)
        tile = field.grid(east_m=49, north_m=26, step_m=0.5, cols=21, rows=19)
        self.assertEqual(tile, [row[18:39] for row in grid[6:25]])
        for j in range(1, len(grid) - 1):
            for i in range(1, len(grid[j]) - 1):
                z = grid[j][i]
                dx = max(abs(z - grid[j][i + d]) for d in (-1, 1))
                dy = max(abs(z - grid[j + d][i]) for d in (-1, 1))
                self.assertLess(dx * dx + dy * dy, (0.7 * 0.5) ** 2)

    def test_grid_contract(self):
        params = {"east_m": -10, "north_m": 21, "step_m": 0.5, "rows": 2, "cols": 3}
        self.assertEqual(DuneField(supply=0).grid(**params), [[0, 0, 0], [0, 0, 0]])
        for change in (
            {"step_m": 0},
            {"step_m": float("inf")},
            {"step_m": True},
            {"rows": 0},
            {"cols": 1.5},
        ):
            with self.assertRaises(ValueError):
                DuneField().grid(**(params | change))

    def test_bad_inputs(self):
        for params in (
            {"brink_offset_ratio": True},
            {"brink_offset_ratio": float("nan")},
            {"brink_offset_ratio": float("inf")},
            {"brink_offset_ratio": -0.1},
            {"brink_offset_ratio": 4.1},
            {"seed": True},
            {"supply": -1},
            {"supply": float("nan")},
            {"supply": 1.1},
            {"spacing_m": 0},
            {"wind_to_deg": 13},
            {"wind_to_deg": False},
        ):
            with self.assertRaises(ValueError):
                DuneField(**params)
        with self.assertRaises(ValueError):
            DuneField().thickness(float("inf"), 0)
