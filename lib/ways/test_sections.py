"""Final strip checks. The real worker and terrain writes run in authority/road_sections."""

import os
import runpy
import unittest


MODULE = runpy.run_path(os.path.join(os.path.dirname(__file__), "sections.py"))
PATH = [(1000, 4000), (5000, 4000)]
ATTRS = dict(width=4, shoulder=1, camber=0.02, max_grade=0.025, z0=9, z1=9.1)


class Terrain:
    grid = dict(resolution_mm=1000, extent_mm=[0, 0, 1_000_000, 8000])

    def __init__(self, changes=None):
        self.changes = changes or {}

    def terrain_at(self, xs, ys):
        values = []
        for x, y in zip(xs, ys):
            assert 0 <= y <= 8000
            z = 9 + 0.025 * (x - 1000) / 1000 - 0.02 * abs(y - 4000) / 1000
            values.append(self.changes.get((x, y), z))
        return dict(inside=[v is not None for v in values], z=values)


class Sections(unittest.TestCase):
    def inspect(self, changes=None, path=PATH, **attrs):
        return MODULE["inspect"](Terrain(changes), path, dict(ATTRS, **attrs))

    def test_exact_grade_both_directions(self):
        self.assertEqual(self.inspect(), (25, {}))
        self.assertEqual(self.inspect(path=PATH[::-1], z0=9.1, z1=9), (25, {}))

    def test_modified_shoulders_are_visible_from_both_directions(self):
        for y, forward, reverse in [(1000, "right", "left"), (7000, "left", "right")]:
            changes = {(3000, y): 9.5}
            for errors, side in [(self.inspect(changes)[1], forward),
                                 (self.inspect(changes, PATH[::-1], z0=9.1, z1=9)[1], reverse)]:
                self.assertEqual(set(errors), {"profile", "grade"})
                for _, _, details in errors.values():
                    self.assertEqual(details["strip"], side + "_shoulder")

    def test_missing_support_keeps_the_first_hole(self):
        _, errors = self.inspect({(1000, 6000): None, (2000, 6000): None})
        self.assertEqual(set(errors), {"support"})
        self.assertEqual(errors["support"][1], (1000, 6000))
        _, errors = self.inspect(path=[(1000, 2500), (5000, 2500)])
        self.assertEqual(errors["support"][1], (1000, -500))

    def test_design_grade_cannot_accumulate_a_millimetre_each_metre(self):
        _, errors = self.inspect(max_grade=0.0249)
        self.assertEqual(errors["grade"][2]["source"], "anchors")

    def test_sample_batch_boundary_retains_the_previous_station(self):
        # Station 819 straddles two batches. The last centre of the first batch
        # and the first centre of the second differ by 26.6 mm over one metre.
        changes = {(820000, 4000): 29.4742, (821000, 4000): 29.5008}
        count, errors = self.inspect(changes, path=[(1000, 4000), (821000, 4000)], z1=29.5)
        self.assertEqual(count, 4105)
        self.assertEqual(set(errors), {"grade"})
        self.assertEqual(errors["grade"][1], (821000, 4000))


if __name__ == "__main__":
    unittest.main()
