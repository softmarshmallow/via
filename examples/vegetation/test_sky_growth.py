"""Spatial exposure and conservative woody clearance checks."""

import math
import unittest

from vegetation.growth import (
    _SKY_DIRECTIONS,
    Box,
    RouteBlocked,
    SkyExposure,
    route,
    tree,
)


def _room(open_side):
    boxes = [
        Box("ceiling", (-3, -3, 5.1), (3, 3, 5.4)),
        Box("back", (-3, 3, 0), (3, 3.2, 5.4)),
        Box("front", (-3, -3.2, 0), (3, -3, 5.4)),
    ]
    for side in (-1, 1):
        low, high = sorted((side * 2.4, side * 2.6))
        panels = (
            (
                ("sill", -3, 3, 0, 1),
                ("head", -3, 3, 4.8, 5.4),
                ("jamb", -3, 0.5, 1, 4.8),
                ("return", 2.4, 3, 1, 4.8),
            )
            if side == open_side
            else (("wall", -3, 3, 0, 5.4),)
        )
        for panel, ymin, ymax, zmin, zmax in panels:
            boxes.append(Box(f"{side}/{panel}", (low, ymin, zmin), (high, ymax, zmax)))
    return tuple(boxes)


def _quarter_turn(box):
    xl, yl, zl = box.low
    xh, yh, zh = box.high
    return Box(box.id, (-yh, xl, zl), (-yl, xh, zh))


def _crown_tip_mean(axes):
    crown = axes[1:]
    return tuple(
        sum(axis.points[-1][i] for axis in crown) / len(crown) for i in range(3)
    )


class SkyTrees(unittest.TestCase):
    def test_empty_environment_preserves_legacy_axes(self):
        self.assertEqual(
            tree(seed=22, lean=(0.3, -0.2)),
            tree(seed=22, lean=(0.3, -0.2), sky=SkyExposure()),
        )

    def test_sampling_is_unit_length_and_reflects_about_each_horizontal_axis(self):
        for x, y, z in _SKY_DIRECTIONS:
            self.assertAlmostEqual(math.hypot(x, y, z), 1.0, places=14)
            for reflection in ((-x, y, z), (x, -y, z)):
                self.assertLess(
                    min(math.dist(reflection, ray) for ray in _SKY_DIRECTIONS), 1e-14
                )

    def test_response_interpolates_and_zero_preserves_the_unconstrained_tree(self):
        boxes = _room(1)
        neutral, half, full = (
            tree(height=4.6, sky=SkyExposure(boxes, response=weight))
            for weight in (0.0, 0.5, 1.0)
        )
        self.assertEqual(neutral, tree(height=4.6))
        for component in (0, 1):
            positions = [
                axes[0].points[-1][component] for axes in (neutral, half, full)
            ]
            self.assertGreater(positions[1], positions[0])
            self.assertGreater(positions[2], positions[1])
        for invalid in (-0.1, 1.1, math.inf, math.nan):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                SkyExposure(boxes, response=invalid)

    def test_zero_response_retains_radius_clearance_and_drops_clipped_junctions(self):
        slab = Box("slab", (-3.0, -3.0, 1.25), (3.0, 3.0, 1.2501))
        (trunk,) = tree(sky=SkyExposure((slab,), response=0.0))
        self.assertEqual(len(trunk.points), 3)
        self.assertLess(trunk.points[-1][2], tree()[0].points[2][2])
        self.assertTrue(
            route(
                trunk.id, (trunk.points[-2:],), trunk.radii[-2], 0.0, (slab,)
            ).complete
        )

    def test_seeded_trees_follow_actual_off_axis_and_rotated_openings(self):
        closed = tree(height=4.6, sky=SkyExposure(_room(None)))
        left = tree(height=4.6, sky=SkyExposure(_room(-1)))
        right = tree(height=4.6, sky=SkyExposure(_room(1)))
        rotated_boxes = tuple(map(_quarter_turn, _room(1)))
        rotated = tree(height=4.6, sky=SkyExposure(rotated_boxes))

        self.assertEqual(right, tree(height=4.6, sky=SkyExposure(_room(1))))
        self.assertEqual(right, tree(height=4.6, sky=SkyExposure(reversed(_room(1)))))
        self.assertAlmostEqual(closed[0].points[-1][0], 0.0)
        for axes, side in ((left, -1), (right, 1)):
            x, y, _ = _crown_tip_mean(axes)
            self.assertGreater(x * side, 0.65)
            self.assertGreater(y, 0.35)
        x, y, _ = _crown_tip_mean(rotated)
        self.assertLess(x, -0.25)
        self.assertGreater(y, 0.65)

    def test_shoot_extension_changes_with_available_sky(self):
        def limb_length(side, limb_id):
            axes = tree(height=4.6, sky=SkyExposure(_room(side)))
            points = next(axis.points for axis in axes if axis.id == limb_id)
            return sum(map(math.dist, points, points[1:]))

        self.assertGreater(limb_length(1, "limb-1"), limb_length(None, "limb-1"))
        self.assertGreater(limb_length(None, "limb-2"), limb_length(1, "limb-2"))

    def test_wood_is_clipped_before_touching_thin_ceiling(self):
        slab = Box("slab", (-3.0, -3.0, 2.0), (3.0, 3.0, 2.0001))
        axes = tree(sky=SkyExposure((slab,)))
        by_id = {axis.id: axis for axis in axes}

        self.assertLess(axes[0].points[-1][2], slab.low[2])
        self.assertLess(len(axes), len(tree()))
        for axis in axes:
            if axis.parent is not None:
                self.assertIn(axis.points[0], by_id[axis.parent].points)
            for a, b, radii in zip(
                axis.points, axis.points[1:], zip(axis.radii, axis.radii[1:])
            ):
                self.assertNotEqual(a, b)
                self.assertTrue(
                    route(axis.id, ((a, b),), max(radii), 0.0, (slab,)).complete
                )

    def test_rejects_obstacles_inside_the_basal_stem_radius(self):
        solid = Box("base-wall", (0.2, -1.0, -0.5), (0.3, 1.0, 0.25))
        with self.assertRaises(RouteBlocked):
            tree(sky=SkyExposure((solid,)))

    def test_explicit_guides_must_clear_sky_obstacles(self):
        wall = Box("wall", (1.5, -3.0, 0.0), (1.7, 3.0, 6.0))
        guides = {"trunk": ((0.0, 0.0, 0.0), (2.0, 0.0, 4.5))}
        with self.assertRaises(RouteBlocked):
            tree(guides=guides, sky=SkyExposure((wall,)))
