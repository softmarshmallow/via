"""Conformance vectors for authored geometric support."""

import unittest

# Discovery rooted at lib/masonry imports this file as a top-level module.
if not __package__:
    __package__ = "lib.masonry"

from .curve import SupportGraph, SupportPolicy, SupportRegion
from .test_meeting import box


def solid(x0, y0, z0, x1, y1, z1):
    return [
        tuple(
            (x0 + x * (x1 - x0) / 10, y0 + y * (y1 - y0) / 10, z)
            for x, y, z in triangle
        )
        for triangle in box(z0, z1)
    ]


def bed(name="bed", bounds=(0, 0, 100, 100)):
    return SupportRegion(name, bounds)


class SupportTests(unittest.TestCase):
    def test_roots_and_all_regions_are_required_in_declaration_order(self):
        g = SupportGraph()
        g.anchor("west", solid(0, 0, 0, 40, 100, 60))
        g.add(
            "lintel",
            solid(0, 0, 60, 100, 100, 80),
            regions=(bed("west", (0, 0, 40, 100)), bed("east", (60, 0, 100, 100))),
        )
        g.add("cap", solid(0, 0, 80, 100, 100, 100), regions=(bed(),))
        cap, lintel = g.evaluate().values()
        self.assertEqual([r.region for r in lintel], ["west", "east"])
        self.assertEqual([r.passed for r in lintel], [True, False])
        self.assertFalse(cap[0].passed)
        self.assertIsNone(lintel[1].max_gap_mm)
        self.assertIn("east", lintel[1].message)

        g.anchor("east", solid(60, 0, 0, 100, 100, 60))
        result = g.evaluate()
        self.assertEqual(list(result), ["cap", "lintel"])
        self.assertTrue(all(r.passed for regions in result.values() for r in regions))
        self.assertEqual(result["cap"][0].supporters, ("lintel",))
        self.assertEqual(
            [r.supporters for r in result["lintel"]], [("west",), ("east",)]
        )
        self.assertTrue(result["cap"][0].anchor_reachable)

    def test_gap_and_overlap_allowances_are_inclusive(self):
        policy = SupportPolicy(gap_tolerance_mm=2, max_overlap_mm=1)
        for offset, passes in ((2, True), (2.001, False), (-1, True), (-1.001, False)):
            with self.subTest(offset=offset):
                g = SupportGraph()
                g.anchor("base", solid(0, 0, 0, 100, 100, 50))
                g.add(
                    "cap",
                    solid(0, 0, 50 + offset, 100, 100, 80),
                    regions=(bed(),),
                    policy=policy,
                )
                result = g.evaluate()["cap"][0]
                self.assertEqual(result.passed, passes)
                self.assertEqual(result.max_gap_mm, offset)
                self.assertEqual(result.coverage_ratio, float(passes))

    def test_region_area_holes_and_missing_subject_are_counted(self):
        # The central void lowers area coverage. It does not reach an edge.
        bars = (
            solid(0, 0, 0, 20, 100, 50)
            + solid(80, 0, 0, 100, 100, 50)
            + solid(20, 0, 0, 80, 20, 50)
            + solid(20, 80, 0, 80, 100, 50)
        )
        g = SupportGraph()
        g.anchor("ring", bars)
        g.add(
            "cap",
            solid(0, 0, 50, 100, 100, 80),
            regions=(bed(),),
            policy=SupportPolicy(min_coverage=0.60, sample_mm=20, max_overhang_mm=0),
        )
        g.add(
            "short",
            solid(0, 0, 100, 60, 100, 120),
            regions=(bed(),),
            policy=SupportPolicy(
                min_coverage=0.60,
                sample_mm=20,
                max_overhang_mm=39,
                gap_tolerance_mm=20,
            ),
        )
        results = g.evaluate()
        ring, short = results["cap"][0], results["short"][0]
        self.assertEqual((ring.coverage_ratio, ring.max_overhang_mm), (0.64, 0))
        self.assertEqual((short.coverage_ratio, short.max_overhang_mm), (0.60, 40))
        self.assertTrue(ring.passed)
        self.assertFalse(short.passed)
        self.assertIsNone(short.max_gap_mm)
        self.assertIn("overhang", short.message)

    def test_no_covered_cell_fails_even_with_a_permissive_local_policy(self):
        g = SupportGraph()
        g.add(
            "stone",
            solid(0, 0, 0, 100, 50, 20),
            regions=(bed(bounds=(0, 0, 100, 50)),),
            policy=SupportPolicy(min_coverage=0, require_anchor=False),
        )
        result = g.evaluate()["stone"][0]
        self.assertFalse(result.passed)
        self.assertEqual(result.coverage_ratio, 0)
        self.assertEqual(result.max_overhang_mm, 100)
        self.assertEqual(result.supporters, ())

    def test_exact_policy_is_the_default(self):
        g = SupportGraph()
        g.anchor("base", solid(0, 0, 0, 100, 100, 50))
        g.add("cap", solid(0, 0, 50.001, 100, 100, 80), regions=(bed(),))
        result = g.evaluate()["cap"][0]
        self.assertFalse(result.passed)
        self.assertIn("gap 0.001 mm", result.message)

    def test_edge_distance_uses_nearest_cell_in_two_dimensions(self):
        for label, root, bounds, coverage in (
            ("strip", solid(0, 0, 0, 80, 50, 50), (0, 0, 100, 50), 0.80),
            (
                "corner",
                solid(0, 0, 0, 60, 100, 50)
                + solid(60, 0, 0, 100, 60, 50)
                + solid(60, 60, 0, 80, 80, 50),
                (0, 0, 100, 100),
                0.88,
            ),
        ):
            with self.subTest(label=label):
                g = SupportGraph()
                g.anchor("base", root)
                g.add(
                    "cap",
                    solid(0, 0, 50, bounds[2], bounds[3], 80),
                    regions=(bed(bounds=bounds),),
                    policy=SupportPolicy(
                        min_coverage=coverage, max_overhang_mm=20, sample_mm=20
                    ),
                )
                result = g.evaluate()["cap"][0]
                self.assertEqual(result.coverage_ratio, coverage)
                self.assertEqual(result.max_overhang_mm, 20)
                self.assertTrue(result.passed)

    def test_refinement_resolves_a_support_boundary(self):
        for pitch, coverage, overhang, passes in (
            (25, 0.5, 50, False),
            (10, 0.6, 40, True),
            (5, 0.6, 40, True),
        ):
            with self.subTest(pitch=pitch):
                g = SupportGraph()
                g.anchor("base", solid(0, 0, 0, 61, 100, 50))
                g.add(
                    "cap",
                    solid(0, 0, 50, 100, 100, 80),
                    regions=(bed(),),
                    policy=SupportPolicy(
                        min_coverage=0.60, max_overhang_mm=40, sample_mm=pitch
                    ),
                )
                result = g.evaluate()["cap"][0]
                self.assertEqual(result.coverage_ratio, coverage)
                self.assertEqual(result.max_overhang_mm, overhang)
                self.assertEqual(result.passed, passes)

    def test_axis_sides_and_candidate_allowlist(self):
        directions = ("-x", "+x", "-y", "+y", "-z", "+z")
        for direction in directions:
            with self.subTest(direction=direction):
                axis = "xyz".index(direction[1])
                axes = ((axis + 1) % 3, (axis + 2) % 3, axis)

                def reorder(mesh, axes=axes):
                    return [
                        tuple(
                            tuple(point[axes.index(i)] for i in range(3)) for point in t
                        )
                        for t in mesh
                    ]

                if direction[0] == "-":
                    root_z, subject_z = (0, 50), (50, 80)
                else:
                    root_z, subject_z = (80, 100), (50, 80)
                g = SupportGraph()
                g.add(
                    "cap",
                    reorder(solid(10, 20, subject_z[0], 70, 60, subject_z[1])),
                    regions=(SupportRegion("seat", (10, 20, 70, 60), direction),),
                    candidates=("fixed",),
                )
                for name in ("alternate", "fixed"):
                    g.anchor(name, reorder(solid(10, 20, root_z[0], 70, 60, root_z[1])))
                only = g.evaluate()["cap"][0]
                self.assertTrue(only.passed)
                self.assertEqual(only.max_gap_mm, 0)
                self.assertEqual(only.supporters, ("fixed",))

    def test_floating_cycle_cannot_ground_itself(self):
        g = SupportGraph()
        g.add(
            "low",
            solid(0, 0, 0, 100, 100, 50),
            regions=(SupportRegion("ceiling", (0, 0, 100, 100), "+z"),),
        )
        g.add("high", solid(0, 0, 50, 100, 100, 80), regions=(bed(),))
        g.anchor("far", solid(0, 120, 0, 100, 220, 50))
        for results in g.evaluate().values():
            self.assertFalse(results[0].passed)
            self.assertFalse(results[0].anchor_reachable)

    def test_local_only_member_cannot_ground_a_dependent(self):
        g = SupportGraph()
        g.anchor("base", solid(0, 0, 0, 100, 100, 50))
        g.add(
            "local",
            solid(0, 0, 50, 100, 100, 80),
            regions=(bed(),),
            policy=SupportPolicy(require_anchor=False),
        )
        g.add("dependent", solid(0, 0, 80, 100, 100, 100), regions=(bed(),))
        g.add(
            "unrooted",
            solid(0, 0, 100, 100, 100, 130),
            regions=(bed(),),
            policy=SupportPolicy(require_anchor=False),
        )
        results = g.evaluate()
        self.assertTrue(results["local"][0].passed)
        self.assertTrue(results["local"][0].anchor_reachable)
        self.assertFalse(results["dependent"][0].passed)
        self.assertTrue(results["unrooted"][0].passed)
        self.assertFalse(results["unrooted"][0].anchor_reachable)

    def test_unrooted_geometry_masks_farther_root_even_when_excluded(self):
        g = SupportGraph()
        g.anchor("base", solid(0, 0, 0, 100, 100, 50))
        g.add(
            "floating",
            solid(50, 0, 55, 100, 100, 60),
            regions=(bed(),),
            policy=SupportPolicy(gap_tolerance_mm=0),
        )
        g.add(
            "deck",
            solid(0, 0, 65, 100, 100, 100),
            regions=(bed(),),
            candidates=("base",),
            policy=SupportPolicy(min_coverage=0.60, gap_tolerance_mm=20),
        )
        result = g.evaluate()["deck"][0]
        self.assertEqual(result.supporters, ("base",))
        self.assertEqual(result.coverage_ratio, 0.5)
        self.assertEqual(result.max_gap_mm, 15)
        self.assertFalse(result.passed)

    def test_repeated_evaluation_is_order_independent_after_an_edit(self):
        def build(second_height, reverse):
            g = SupportGraph()
            supports = [
                ("west", solid(0, 0, 0, 50, 100, 40)),
                ("east", solid(50, 0, 0, 100, 100, second_height)),
            ]
            if reverse:
                supports.reverse()
            for name, mesh in supports:
                g.anchor(name, reversed(mesh) if reverse else mesh)
            g.add(
                "top",
                solid(0, 0, 60, 100, 100, 100),
                regions=(bed(),),
                policy=SupportPolicy(gap_tolerance_mm=20),
            )
            return g

        initial = build(35, False)
        before = initial.evaluate()
        self.assertEqual(before, initial.evaluate())
        self.assertFalse(before["top"][0].passed)
        changed = build(40, True).evaluate()
        self.assertEqual(changed, build(40, False).evaluate())
        self.assertTrue(changed["top"][0].passed)
        self.assertEqual(changed["top"][0].supporters, ("east", "west"))
        self.assertEqual(initial.evaluate(), before)

    def test_invalid_declarations_and_winding(self):
        mesh = solid(0, 0, 0, 100, 100, 50)
        for policy in (
            {"min_coverage": -0.1},
            {"min_coverage": 1.1},
            {"sample_mm": 0},
            {"sample_mm": 0.0004},
            {"sample_mm": 0.001},
            {"gap_tolerance_mm": -1},
            {"max_overlap_mm": -5},
            {"max_overhang_mm": float("nan")},
        ):
            with (
                self.subTest(policy=policy),
                self.assertRaises(ValueError),
            ):
                g = SupportGraph()
                g.add("stone", mesh, regions=(bed(),), policy=SupportPolicy(**policy))
                g.evaluate()

        for bounds, direction in (((0, 0, 0, 1), "-z"), ((0, 0, 1, 1), "down")):
            with self.assertRaises(ValueError):
                g = SupportGraph()
                g.add("stone", mesh, regions=(SupportRegion("bed", bounds, direction),))
                g.evaluate()

        g = SupportGraph()
        g.anchor("base", mesh)
        with self.assertRaisesRegex(TypeError, "stone.*require_anchor"):
            g.add(
                "stone", mesh, regions=(bed(),), policy=SupportPolicy(require_anchor=1)
            )
        with self.assertRaisesRegex(ValueError, "base"):
            g.anchor("base", mesh)
        with self.assertRaisesRegex(ValueError, "region"):
            g.add("stone", mesh, regions=())
        with self.assertRaisesRegex(ValueError, "bed"):
            g.add("stone", mesh, regions=(bed(), bed()))
        with self.assertRaisesRegex(ValueError, "missing"):
            g.add("stone", mesh, regions=(bed(),), candidates=("missing",))
            g.evaluate()

        g = SupportGraph()
        g.anchor("base", (triangle[::-1] for triangle in mesh))
        g.add("cap", solid(0, 0, 50, 100, 100, 80), regions=(bed(),))
        with self.assertRaisesRegex(ValueError, "base.*winding"):
            g.evaluate()


if __name__ == "__main__":
    unittest.main()
