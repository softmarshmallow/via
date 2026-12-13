"""Geometry contracts for the deterministic plant helpers."""
import unittest

from vegetation.growth import Box, Face, Rect, RouteBlocked, coverage, route, tree, vine


class Trees(unittest.TestCase):
    def test_lean_sweeps_base_and_preserves_junctions(self):
        upright = tree()
        leaned = tree(lean=(1.0, -0.5))
        self.assertEqual(leaned, tree(lean=(1.0, -0.5)))
        self.assertNotEqual(upright, tree(seed=18))
        self.assertEqual([a.id for a in upright], [a.id for a in leaned])
        self.assertEqual(leaned[0].points[0], (0.0, 0.0, 0.0))
        self.assertEqual(upright[0].points[1], (0.0, 0.0, 0.5))
        x, y, z = leaned[0].points[1]
        self.assertGreater(x, 0.0)
        self.assertAlmostEqual(y, -0.5 * x)
        self.assertEqual(z, 0.5)
        self.assertEqual(leaned[0].points[-2], (1.0, -0.5, 4.5))
        self.assertEqual(leaned[0].points[-1][:2], (1.0, -0.5))
        axes = {a.id: a for a in leaned}
        for axis in leaned:
            self.assertEqual(len(axis.points), len(axis.radii))
            self.assertGreaterEqual(min(axis.radii), 0.0)
            if axis.parent is not None:
                self.assertIn(axis.points[0], axes[axis.parent].points)


class Routes(unittest.TestCase):
    wall = Box("window", (1.0, -0.4, -0.4), (1.00001, 0.4, 0.4))
    straight = ((0.0, 0.0, 0.0), (2.0, 0.0, 0.0))
    avoid = ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (2.0, 1.0, 0.0))

    def test_thin_window_swept_and_clipped(self):
        result = route("limb", [self.straight], 0.1, 0.05, [self.wall])
        self.assertFalse(result.complete)
        self.assertEqual(result.blocked_by, "window")
        self.assertAlmostEqual(result.contact.point[0], 0.85)
        self.assertLess(result.points[-1][0], result.contact.point[0])
        with self.assertRaisesRegex(RouteBlocked, "limb.*window") as error:
            route("limb", [self.straight], 0.1, 0.05, [self.wall], required=True)
        self.assertEqual(error.exception.result, result)

    def test_first_clear_alternative_and_independent_margins(self):
        result = route("limb", [self.straight, self.avoid], 0.1, 0.05, [self.wall])
        self.assertTrue(result.complete)
        self.assertEqual(result.points, self.avoid)
        offset = ((0.0, 0.58, 0.0), (2.0, 0.58, 0.0))
        self.assertTrue(route("twig", [offset], 0.02, 0.1, [self.wall]).complete)
        self.assertFalse(route("twig", [offset], 0.1, 0.1, [self.wall]).complete)

    def test_zero_radius_hits_a_zero_width_face(self):
        face = Box("pane", (0.15, -0.4, -0.4), (0.15, 0.4, 0.4))
        path = ((-0.11, 0.0, 0.0), (0.74, 0.0, 0.0))
        result = route("twig", [path], 0.0, 0.0, [face])
        self.assertEqual(result.blocked_by, "pane")
        self.assertAlmostEqual(result.contact.point[0], 0.15)
        self.assertLess(result.points[-1][0], 0.15)

    def test_hits_use_path_order_then_contact_order(self):
        farther = Box("wall", (1.5, -1.0, -1.0), (1.6, 1.0, 1.0))
        coincident = Box("apron", self.wall.low, self.wall.high)
        obstacles = [farther, self.wall, coincident]
        result = route("limb", [self.straight], 0.05, 0.0, obstacles)
        self.assertEqual(result.blocked_by, "apron")
        self.assertEqual(result, route("limb", [self.straight], 0.05, 0.0, reversed(obstacles)))

    def test_capsule_clears_outside_rounded_corner(self):
        offset = ((0.0, 0.48, 0.48), (2.0, 0.48, 0.48))
        self.assertTrue(route("twig", [offset], 0.1, 0.0, [self.wall]).complete)

    def test_grazing_counts_and_start_inside_has_no_safe_point(self):
        tangent = ((0.0, 0.5, 0.0), (2.0, 0.5, 0.0))
        self.assertFalse(route("twig", [tangent], 0.1, 0.0, [self.wall]).complete)
        reverse = ((1.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        self.assertEqual(route("twig", [reverse], 0.0, 0.0, [self.wall]).points, ())


class Hosts(unittest.TestCase):
    face = Face("wall", (2.0, 3.0, 0.0), (0.6, 0.8, 0.0), (0.0, 0.0, 1.0), (2.0, 3.0))

    def test_rotated_host_and_free_tip(self):
        axis, supports = vine("vine", self.face, [(0.5, 0.2), (0.5, 1.2)])
        self.assertEqual(supports[0].host_id, "wall")
        self.assertEqual(supports[0].point, (2.3, 3.4, 0.2))
        self.assertEqual(supports[0].normal, (0.8, -0.6, 0.0))
        self.assertGreater(len(axis.points), len(supports))
        self.assertGreater(axis.points[-1][0], axis.points[1][0])
        self.assertLess(axis.points[-1][1], axis.points[1][1])

    def test_coverage_respects_local_exclusions(self):
        clear = coverage(self.face, spacing=0.25)
        masked = coverage(self.face, [Rect((0.5, 0.75), (1.5, 2.25))], spacing=0.25)
        self.assertTrue(set(masked) < set(clear))
        self.assertEqual(masked, coverage(self.face, [Rect((0.5, 0.75), (1.5, 2.25))], spacing=0.25))
        for sample in masked:
            x, y, z = sample.point
            s = (x - 2.0) * 0.6 + (y - 3.0) * 0.8
            self.assertFalse(0.5 <= s <= 1.5 and 0.75 <= z <= 2.25)


class Guides(unittest.TestCase):
    def test_edited_limb_keeps_descendants_and_other_branches(self):
        baseline = {a.id: a for a in tree()}
        old = baseline["limb-1"]
        x, y, z = old.points[0]
        guide = (old.points[0], (x + 0.5, y, z), (x + 1.5, y, z))
        edited = {a.id: a for a in tree(guides={old.id: guide})}
        self.assertEqual(list(edited), list(baseline))
        self.assertEqual(edited[old.id].points, guide)
        self.assertEqual(edited[old.id].radii[0], old.radii[0])
        self.assertEqual(edited[old.id].radii[-1], old.radii[-1])
        for key in ("trunk", "limb-2", "limb-2/twig-1"):
            self.assertEqual(edited[key], baseline[key])
        for key in ("limb-1/twig-1", "limb-1/twig-2"):
            twig = edited[key]
            self.assertEqual(twig.points[0][1:], (y, z))
            self.assertGreater(twig.points[0][0], x)
            self.assertLess(twig.points[0][0], x + 1.5)
            for axis in range(3):
                self.assertAlmostEqual(twig.points[-1][axis] - twig.points[0][axis],
                                       baseline[key].points[-1][axis] - baseline[key].points[0][axis])

    def test_stale_and_unknown_guides_report_the_anchor(self):
        old = {a.id: a for a in tree()}
        root = old["limb-1"].points[0]
        x, y, z = root
        guides = {"limb-1": (root, (x + 1.5, y, z)),
                  "limb-1/twig-1": old["limb-1/twig-1"].points}
        with self.assertRaisesRegex(ValueError, "limb-1/twig-1.*anchor.*limb-1"):
            tree(guides=guides)
        with self.assertRaisesRegex(ValueError, "missing-limb"):
            tree(guides={"missing-limb": old["limb-1"].points})


class MeshHosts(unittest.TestCase):
    def test_raycast_respects_winding_and_nearby_compartments(self):
        from vegetation.growth import Triangle, raycast

        # Vertical, rotated surface with external unit normal (0.8, -0.6, 0).
        front = Triangle("front", (2.0, 3.0, 0.0), (2.6, 3.8, 0.0), (2.0, 3.0, 1.0))
        # A nearby surface, closer to the incoming ray, faces into a different compartment.
        back = Triangle("back", (2.08, 2.94, 0.0), (2.08, 2.94, 1.0), (2.68, 3.74, 0.0))
        origin = (2.95, 2.6, 0.25)
        hit = raycast(origin, (-0.8, 0.6, 0.0), [back, front], 1.1)
        self.assertEqual(hit.host_id, "front")
        for actual, expected in zip(hit.point, (2.15, 3.2, 0.25)):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(hit.normal[0], 0.8)
        self.assertAlmostEqual(hit.normal[1], -0.6)
        self.assertIsNone(raycast(origin, (-0.8, 0.6, 0.0), [back, front], 0.99))
        self.assertEqual(raycast((1.35, 3.8, 0.25), (1.6, -1.2, 0), [front, back], 1.2).host_id,
                         "back")
