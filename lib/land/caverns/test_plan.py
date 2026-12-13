"""Geometric acceptance checks for the reusable cavern plan."""

import unittest
from itertools import pairwise

from .plan import LAYOUTS, build_plan


def _heights(meshes, x, y):
    """Intersect a vertical line against all nonvertical triangles."""
    hits = set()
    for vertices, triangles in meshes.values():
        for i, j, k in triangles:
            ax, ay, az = vertices[i]
            bx, by, bz = vertices[j]
            cx, cy, cz = vertices[k]
            determinant = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(determinant) < 1e-9:
                continue
            u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / determinant
            v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / determinant
            w = 1 - u - v
            if min(u, v, w) >= -1e-9:
                hits.add(round(u * az + v * bz + w * cz, 6))
    return sorted(hits)


def _contains(polygon, x, y):
    crossings = 0
    for (ax, ay), (bx, by) in pairwise([*polygon, polygon[0]]):
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            crossings += 1
    return crossings % 2 == 1


class CavernPlan(unittest.TestCase):
    def test_geometry_and_topology_repeat(self):
        for layout in LAYOUTS:
            with self.subTest(layout=layout):
                plan = build_plan(layout, seed=17)
                self.assertEqual(build_plan(layout, seed=17), plan)
                self.assertNotEqual(
                    build_plan(layout, seed=18)["meshes"], plan["meshes"]
                )
                self.assertEqual(set(plan["meshes"]), {"shell", "mouth", "ramp", "end"})
                without_ramp = build_plan(layout, seed=17, ramp=False)
                self.assertEqual(without_ramp["links"], [])
                self.assertEqual(
                    {
                        name: mesh
                        for name, mesh in plan["meshes"].items()
                        if name != "ramp"
                    },
                    without_ramp["meshes"],
                )
                self.assertEqual(plan["walks"][:-1], without_ramp["walks"])
                self.assertEqual(plan["links"], [("floor", "ramp"), ("ramp", "shelf")])
                for vertices, triangles in plan["meshes"].values():
                    for triangle in triangles:
                        self.assertEqual(len(set(triangle)), 3)
                        self.assertGreaterEqual(min(triangle), 0)
                        self.assertLess(max(triangle), len(vertices))

    def test_chamber_opens_after_low_entry_and_has_an_open_skylight(self):
        plan = build_plan("low_entry_chamber", ramp=False)
        self.assertLess(_heights(plan["meshes"], 0, 4)[1], 3.5)
        self.assertGreater(_heights(plan["meshes"], 2, 16)[1], 8)
        self.assertEqual(_heights(plan["meshes"], -2, 24), [0.0])
        self.assertEqual(len(_heights(plan["meshes"], 3, 24)), 3)
        moved = build_plan("low_entry_chamber", ramp=False, skylight_offset=3)
        self.assertEqual(_heights(moved["meshes"], 1, 24), [0.0])
        self.assertEqual(len(_heights(moved["meshes"], -2, 24)), 3)
        wider = build_plan("low_entry_chamber", width=7)
        self.assertEqual(wider["mounts"]["left_jamb"], [-3.5, 0, 0.0])
        self.assertEqual(wider["mounts"]["right_jamb"], [3.5, 0, 0.0])
        self.assertFalse(_contains(plan["walks"][0]["polygon"], 2.6, 0.5))
        self.assertTrue(_contains(wider["walks"][0]["polygon"], 2.6, 0.5))

    def test_chamber_shelf_leaves_a_continuous_lower_bypass(self):
        plan = build_plan("low_entry_chamber", ramp=False)
        lower, upper = plan["walks"]
        for point in [(-7, 28), (-7, 32), (-5, 37)]:
            self.assertTrue(_contains(lower["polygon"], *point))
            self.assertFalse(_contains(upper["polygon"], *point))
            self.assertEqual(_heights(plan["meshes"], *point)[0], 0.0)
        self.assertTrue(_contains(upper["polygon"], 2.5, 33))
        self.assertEqual(_heights(plan["meshes"], 2.5, 33)[0], 3.0)

    def test_rear_closure_faces_into_chamber_without_folded_triangles(self):
        plan = build_plan("low_entry_chamber")
        vertices, triangles = plan["meshes"]["end"]
        center = vertices[0]
        cap = [triangle for triangle in triangles if 0 in triangle]
        self.assertEqual(len(cap), len(plan["end_profile"]))
        self.assertEqual(center[1], 40)
        for i, j, k in cap:
            (ax, _, az), (bx, _, bz), (cx, _, cz) = (
                vertices[i],
                vertices[j],
                vertices[k],
            )
            self.assertLess((bz - az) * (cx - ax) - (bx - ax) * (cz - az), 0)

    def test_ramp_lands_at_the_level_used_by_walk_mesh_and_landmark(self):
        for layout in LAYOUTS:
            with self.subTest(layout=layout):
                plan = build_plan(layout, ledge_height=3.8)
                ramp = next(walk for walk in plan["walks"] if walk["id"] == "ramp")
                self.assertEqual(ramp["z1"], plan["mounts"]["landmark"][2])
                self.assertEqual(ramp["z1"], 3.8)
                start, end = ramp["path"]
                midpoint = [(a + b) / 2 for a, b in zip(start, end, strict=True)]
                self.assertEqual(_heights(plan["meshes"], *midpoint)[:2], [0.0, 1.9])
                self.assertIn(3.8, _heights(plan["meshes"], *end))

    def test_ramp_has_a_battered_shoulder_beyond_both_walk_edges(self):
        for layout in LAYOUTS:
            with self.subTest(layout=layout):
                plan = build_plan(layout)
                walk = next(walk for walk in plan["walks"] if walk["id"] == "ramp")
                (x0, y0), (x1, y1) = walk["path"]
                length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
                dx, dy = (y1 - y0) / length, (x0 - x1) / length
                x, y = (x0 + x1) / 2, (y0 + y1) / 2
                ramp = {"ramp": plan["meshes"]["ramp"]}
                half_width = walk["width"] / 2
                for side in (-1, 1):
                    edge = _heights(
                        ramp, x + dx * half_width * side, y + dy * half_width * side
                    )
                    shoulder = half_width + 0.4
                    batter = _heights(
                        ramp, x + dx * shoulder * side, y + dy * shoulder * side
                    )
                    self.assertEqual(edge, [1.5])
                    self.assertEqual(len(batter), 1)
                    self.assertGreater(batter[0], 0)
                    self.assertLess(batter[0], edge[0])

    def test_slot_keeps_stacked_walks_and_upper_ledge_disconnected(self):
        plan = build_plan("opposed_ledges", ramp=False)
        x, y = plan["stacked_walk_probe"]
        walks = [walk for walk in plan["walks"] if _contains(walk["polygon"], x, y)]
        self.assertEqual(
            [(walk["id"], walk["level"]) for walk in walks],
            [("floor", 0.0), ("shelf", 3.0)],
        )
        hits = _heights(plan["meshes"], x, y)
        self.assertEqual(hits[0], 0)
        self.assertEqual(hits[-1], 3)
        self.assertGreater(hits[1], 2.6)
        self.assertLess(hits[1], 2.95)
        self.assertEqual(plan["links"], [])
        self.assertEqual(plan["skylight"], [])
        self.assertEqual(_heights(plan["meshes"], 0, 20), [0])

    def test_invalid_control_names_the_field(self):
        for controls, field in [
            ({"width": True}, "width"),
            ({"width": float("nan")}, "width"),
            ({"ledge_height": 0.3}, "ledge_height"),
            ({"skylight_offset": float("inf")}, "skylight_offset"),
            ({"ramp": 1}, "ramp"),
            ({"seed": True}, "seed"),
        ]:
            with (
                self.subTest(field=field, controls=controls),
                self.assertRaisesRegex((TypeError, ValueError), field),
            ):
                build_plan("low_entry_chamber", **controls)

    def test_explicit_empty_profile_has_identical_output(self):
        for layout in LAYOUTS:
            self.assertEqual(build_plan(layout, profile_edits=[]), build_plan(layout))

    def test_local_profile_changes_shell_cut_and_walk(self):
        baseline = build_plan("low_entry_chamber")
        edited = build_plan(
            "low_entry_chamber",
            profile_edits=[
                {"at": 12, "radius": 5, "ceiling_drop": 4, "right_inset": 2}
            ],
        )
        self.assertGreater(_heights(baseline["meshes"], 0, 12)[1], 6)
        self.assertLess(_heights(edited["meshes"], 0, 12)[1], 3.5)
        self.assertTrue(_contains(baseline["walks"][0]["polygon"], 5, 12))
        self.assertFalse(_contains(edited["walks"][0]["polygon"], 5, 12))
        self.assertLess(_heights(edited["meshes"], 5, 12)[1], 2)
        for y in [6.5, 7, 17, 17.5, 19, 30, 39]:
            for x in [-3.75, -1.75, 0, 1.5, 4.5]:
                self.assertEqual(
                    _heights(edited["meshes"], x, y),
                    _heights(baseline["meshes"], x, y),
                )
        for key in [
            "mounts",
            "approach_cut",
            "section_profile",
            "end_profile",
            "links",
        ]:
            self.assertEqual(edited[key], baseline[key])
        self.assertEqual(edited["meshes"]["ramp"], baseline["meshes"]["ramp"])
        self.assertLess(
            min(
                band["ceiling"]
                for band in edited["terrain_bands"]
                if _contains(band["polygon"], 0, 12.1)
            ),
            min(
                band["ceiling"]
                for band in baseline["terrain_bands"]
                if _contains(band["polygon"], 0, 12.1)
            ),
        )

    def test_profile_edit_between_original_stations(self):
        baseline = build_plan("opposed_ledges")
        edited = build_plan(
            "opposed_ledges",
            profile_edits=[{"at": 26.3, "radius": 0.2, "left_inset": 1}],
        )
        for y in [26.0, 26.1, 26.5, 26.6]:
            for x in [-12.5, -8.6, -7, 0, 7.1, 12]:
                self.assertEqual(
                    _heights(edited["meshes"], x, y),
                    _heights(baseline["meshes"], x, y),
                )
        self.assertTrue(_contains(baseline["walks"][1]["polygon"], -13, 26.3))
        self.assertFalse(_contains(edited["walks"][1]["polygon"], -13, 26.3))
        self.assertIn(3, _heights(baseline["meshes"], -13, 26.3))
        self.assertNotIn(3, _heights(edited["meshes"], -13, 26.3))
        self.assertEqual(edited["mounts"], baseline["mounts"])
        self.assertEqual(edited["meshes"]["ramp"], baseline["meshes"]["ramp"])

    def test_nearby_profile_samples_do_not_create_submillimetre_regions(self):
        edited = build_plan(
            "low_entry_chamber",
            profile_edits=[{"at": 12.00001, "radius": 0.2, "right_inset": 2}],
        )
        for band in edited["terrain_bands"]:
            forwards = [y for _, y in band["polygon"]]
            self.assertGreaterEqual(max(forwards) - min(forwards), 0.002)
        self.assertFalse(_contains(edited["walks"][0]["polygon"], 5, 12))

    def test_unramped_cleft_edit_keeps_the_stacked_walk_probe_on_both_surfaces(self):
        edited = build_plan(
            "opposed_ledges",
            ramp=False,
            profile_edits=[{"at": 20, "radius": 1, "left_inset": 2}],
        )
        x, y = edited["stacked_walk_probe"]
        self.assertAlmostEqual(x, -6.8)
        self.assertEqual(y, 20)
        self.assertEqual(
            [
                walk["id"]
                for walk in edited["walks"]
                if _contains(walk["polygon"], x, y)
            ],
            ["floor", "shelf"],
        )
        heights = _heights(edited["meshes"], x, y)
        self.assertEqual((heights[0], heights[-1]), (0, 3))

    def test_impossible_profile_edits_name_the_constraint(self):
        for layout, edits, message in [
            ("opposed_ledges", [{"at": 25, "radius": 1, "ceiling_drop": 1}], "open"),
            ("low_entry_chamber", [{"at": 5, "radius": 2, "right_inset": 1}], "join"),
            ("low_entry_chamber", [{"at": 39, "radius": 2, "right_inset": 1}], "rear"),
            (
                "low_entry_chamber",
                [{"at": 12, "radius": 5, "ceiling_drop": 8}],
                "clearance",
            ),
            ("opposed_ledges", [{"at": 17, "radius": 1, "left_inset": 1}], "ramp"),
            (
                "low_entry_chamber",
                [{"at": 20, "radius": 2, "ceiling_drop": 8.2}],
                "ramp clearance",
            ),
            (
                "low_entry_chamber",
                [
                    {"at": 12, "radius": 5, "right_inset": 1},
                    {"at": 18, "radius": 2, "left_inset": 1},
                ],
                "overlap",
            ),
        ]:
            with self.subTest(edits=edits), self.assertRaisesRegex(ValueError, message):
                build_plan(layout, profile_edits=edits)
