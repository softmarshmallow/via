"""The approach, landing and quay have separate owners. All labels are in mm."""

import unittest
from test_market import examine, scene
from draw import layout
from trial import detail


class Arrival(unittest.TestCase):
    def test_no_bar_does_not_move_the_mouth(self):
        for edge, adjacent, required in (("west", 3000, True), ("none", -1, False)):
            result = examine(
                *scene(stair=1500, edge=edge, adjacent=adjacent, protection=required)
            )
            self.assertEqual(result["state"], "failed")
            self.assertEqual(result["outside_mouth"], [[2000, 2500]])
            self.assertEqual(result["arrival"], [])
            self.assertEqual(result["support"], "clear")
            self.assertEqual(result["edge"], "clear" if required else "review")

    def test_shared_volume_is_a_second_fault(self):
        for x, level, want in (
            (1000, 3000, []),
            (1500, -1, []),
            (
                1500,
                3000,
                [
                    ["stair/14", "quay", [2000, -600, 2800, 2500, -300, 2812]],
                    ["stair/15", "quay", [2000, -300, 2800, 2500, 0, 3000]],
                ],
            ),
        ):
            opts = dict(
                stair=x,
                mouth=x,
                edge="west" if level >= 0 else "none",
                adjacent=level,
                protection=level >= 0,
            )
            p, stock = scene(**opts)
            result = examine(p, stock)
            self.assertEqual(result["outside_mouth"], [])
            self.assertEqual(result["intersections"], want)
            self.assertEqual(result["state"], "failed" if want else "clear")
            if want:
                stock["quay"]["bounds"][0] = 2500
                self.assertEqual(examine(p, stock)["state"], "clear")
                stock["quay"]["bounds"][0] = 2501
                self.assertEqual(examine(p, stock)["gaps"]["body"], [[2500, 2501]])

    def test_whole_landing(self):
        for change in (
            dict(mesh=False),
            dict(body=False),
            dict(bounds=[1700, 0, 2800, 6000, 200, 3000]),
            dict(bounds=[0, 1, 2800, 6000, 2400, 3000]),
            dict(bounds=[0, 0, 2800, 5999, 2400, 3000]),
        ):
            p, stock = scene()
            stock["gallery"].update(change)
            row = examine(p, stock)
            self.assertEqual(row["state"], "failed")
            self.assertEqual(row["support"], "failed")

    def test_incomplete(self):
        for change in (
            dict(bounds=None),
            dict(bounds=[0, 1]),
            dict(body=None),
            dict(mesh=1),
            dict(bounds=[0, 0, 2800, 0, 200, 3000]),
            None,
        ):
            p, stock = scene()
            if change:
                stock["gallery"].update(change)
            else:
                stock["gallery"] = None
            self.assertEqual(examine(p, stock)["state"], "unknown")

    def test_advisory_ink(self):
        p, stock = scene(protection=False, edge="none")
        sheets = [*layout(p), *detail("quayside", examine(p, stock), stock)]
        ink = " ".join(sheet.html() for sheet in sheets)
        self.assertNotIn("required rim", ink)
        self.assertIn("advisory", ink.lower())
        self.assertNotIn("× uncovered", ink)

    def test_no_trace(self):
        from trial import verify_inventory

        row = {
            "probes": {
                k: {"reached": True, "trace": [[0, 0, 0]]}
                for k in (
                    "lower",
                    "upper",
                    "landing",
                    "500/in",
                    "500/out",
                    "3200/in",
                    "3200/out",
                )
            }
        }
        levels = {"full": row, "coarse": row}
        verify_inventory({"base": "kit"}, {"base": levels})
        row["probes"]["landing"]["trace"] = []
        with self.assertRaises(ValueError):
            verify_inventory({"base": "kit"}, {"base": levels})

    def test_landing_depth_and_height(self):
        p, stock = scene()
        # A separate arrival hazard completely beyond the lip of the stair.
        for n, h, want in (
            (1199, 5099, [[1750, 1950]]),
            (1200, 5099, []),
            (1199, 5100, []),
        ):
            stock["guest"] = dict(
                mesh=True, body=False, bounds=[1750, n, h, 1950, 1400, 5200]
            )
            row = examine(p, stock)
            self.assertEqual(row["arrival"], want)
            self.assertEqual(row["state"], "failed" if want else "clear")
