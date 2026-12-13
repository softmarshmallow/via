"""Grounded lofts, route exclusion and edit locality on synthetic terrain."""

from dataclasses import replace
from random import Random
import unittest

if not __package__:
    __package__ = "lib.land"

from .rock import (
    RockStation, RouteExclusion, _IndexedRoute, _edges, _inside, _orientation, _route_hits,
    _segments_near, plan_rock,
)


STATIONS = tuple(
    RockStation(f"s{index}", (x, 0), 1400 + 80 * index, 1100, 1400)
    for index, x in enumerate(range(0, 8001, 2000))
)


def slope(points):
    return [x // 40 + y // 20 for x, y in points]


class RockLayout(unittest.TestCase):
    def test_finite_outcrop_and_scarp_ground_at_every_column(self):
        narrow = replace(STATIONS[2], rise_mm=650, back_mm=700, face_mm=650)
        outcrop = plan_rock((*STATIONS[:2], narrow), slope, seed=23, dip_permille=200)
        scarp = plan_rock(STATIONS, slope, seed=23, dip_permille=200)
        for plan, count in ((outcrop, 3), (scarp, 5)):
            self.assertTrue(plan.passed, plan.diagnostics)
            self.assertTrue(plan.contact.passed)
            self.assertEqual(len(plan.sections), count)
            self.assertEqual(len(plan.footprint_mm), count * 2)
            for station, section in zip(STATIONS, plan.sections):
                self.assertEqual(len(section.columns), 5)
                self.assertEqual(section.columns[2].xy_mm, station.crest_mm)
                for column in section.columns:
                    self.assertEqual(column.ground_mm, slope([column.xy_mm])[0])
                    self.assertEqual(column.layer_bounds_mm[0], column.ground_mm - 100)
                    self.assertEqual(column.layer_bounds_mm, tuple(sorted(column.layer_bounds_mm)))
            self.assertEqual(plan.sections[0].columns[0].layer_bounds_mm[-1],
                             plan.sections[0].columns[0].ground_mm)

    def test_seed_changes_shoulders_and_dip_changes_bands(self):
        first = plan_rock(STATIONS, slope, seed=23)
        seeded = plan_rock(STATIONS, slope, seed=441)
        dipped = plan_rock(STATIONS, slope, seed=23, dip_permille=330)
        self.assertEqual(first, plan_rock(STATIONS, slope, seed=23))
        for plan in (first, seeded, dipped):
            self.assertTrue(plan.passed, plan.diagnostics)
        self.assertEqual(first.footprint_mm, seeded.footprint_mm)
        self.assertEqual(first.dip_permille, 0)
        self.assertEqual(dipped.dip_permille, 330)
        self.assertEqual(first.sections[0].columns[2], seeded.sections[0].columns[2])
        self.assertNotEqual(first.sections[0].columns[1], seeded.sections[0].columns[1])
        self.assertNotEqual(first.sections[0].columns[3].layer_bounds_mm[1:-1],
                            dipped.sections[0].columns[3].layer_bounds_mm[1:-1])

    def test_path_trims_only_incident_stations_and_edit_is_reversible(self):
        route = RouteExclusion("path", ((300, -930), (800, -930)), 150)
        moved = replace(route, points_mm=((6300, -930), (6800, -930)))
        base = plan_rock(STATIONS, slope, seed=21)
        west = plan_rock(STATIONS, slope, seed=21, routes=(route,))
        east = plan_rock(STATIONS, slope, seed=21, routes=(moved,))
        for plan in (base, west, east):
            self.assertTrue(plan.passed, plan.diagnostics)
        self.assertEqual([d.code for d in west.diagnostics], ["route_trimmed"])
        self.assertEqual(west.sections[2:], base.sections[2:])
        self.assertEqual(east.sections[:3], base.sections[:3])
        self.assertNotEqual(west.sections[0].columns[0], base.sections[0].columns[0])
        self.assertNotEqual(east.sections[-1].columns[0], base.sections[-1].columns[0])
        for before, after in zip(base.sections, west.sections):
            self.assertEqual(before.columns[2:], after.columns[2:])

    def test_route_looked_at_between_stations_and_impossible_edit_refuses(self):
        route = RouteExclusion("crossing", ((1000, -2000), (1000, 2000)), 10)
        plan = plan_rock(STATIONS, slope, routes=(route,))
        self.assertFalse(plan.passed)
        self.assertEqual(plan.sections, ())
        self.assertEqual(plan.footprint_mm, ())
        self.assertIn("route_conflict", [d.code for d in plan.diagnostics])
        self.assertIn("crossing", plan.diagnostics[0].message)

    def test_folded_footprint_is_refused(self):
        folded = (*STATIONS[:2], replace(STATIONS[2], crest_mm=(1100, 0)))
        result = plan_rock(folded, slope)
        self.assertFalse(result.passed)
        self.assertEqual(result.sections, ())
        self.assertIn("invalid_footprint", [d.code for d in result.diagnostics])

    def test_indexed_route_matches_exact_scan_for_off_axis_and_tangent_segments(self):
        random = Random(625)
        for offset in (0, 2**57):
            polygon = tuple((offset + x, -offset + y) for x, y in ((0, 0), (3000, 900), (2300, 2700), (-700, 1800)))
            orientation = _orientation(polygon)
            for radius in (0, 19, 350):
                for trial in range(36):
                    points = tuple((offset + random.randrange(-6000, 6500), -offset + random.randrange(-5000, 7000))
                                   for _ in range(30))
                    if trial == 0:
                        points = (*points, polygon[2])
                    route = RouteExclusion("survey", points, radius)
                    expected = any(_inside(p, polygon, orientation) for p in points) or any(
                        _segments_near(a, b, c, d, radius)
                        for a, b in _edges(polygon) for c, d in zip(points, points[1:])
                    )
                    self.assertEqual(_route_hits(polygon, _IndexedRoute.from_route(route)), expected)

        rectangle = ((0, 0), (4000, 0), (4000, 2000), (0, 2000))
        surveyed = tuple((x, 2250) for x in range(-2100, 7100, 330))
        tangent = RouteExclusion("tangent", surveyed, 250)
        clear = replace(tangent, radius_mm=249)
        self.assertTrue(_route_hits(rectangle, _IndexedRoute.from_route(tangent)))
        self.assertFalse(_route_hits(rectangle, _IndexedRoute.from_route(clear)))

    def test_self_crossing_reports_the_first_exact_boundary_pair(self):
        # The centre line goes around a broad loop and crosses its start, while
        # individual crest pairs keep a consistent across direction.
        stations = (
            RockStation("a", (0, 0), 800, 400, 420, (0, 1)),
            RockStation("b", (6000, 0), 800, 400, 420, (-1, 1)),
            RockStation("c", (6000, 6000), 800, 400, 420, (-1, -1)),
            RockStation("d", (0, 6000), 800, 400, 420, (1, -1)),
            RockStation("e", (-400, -1200), 800, 400, 420, (1, 0)),
        )
        result = plan_rock(stations, slope, min_side_mm=250)
        self.assertFalse(result.passed)
        self.assertEqual(result.diagnostics[-1].code, "invalid_footprint")
        self.assertEqual(result.diagnostics[-1].subject, "boundary edges 0 and 5")

    def test_missing_ground_inside_a_strip_refuses_geometry(self):
        def hole(points):
            return [
                None if x not in {0, 2000, 4000, 6000, 8000} else z
                for (x, _), z in zip(points, slope(points))
            ]

        result = plan_rock(STATIONS, hole)
        self.assertFalse(result.passed)
        self.assertIsNotNone(result.contact)
        self.assertIn("missing_ground", [f.code for z in result.contact.bearing for f in z.failures])
        self.assertEqual(result.sections, ())

    def test_missing_ground_at_a_column_refuses_geometry(self):
        result = plan_rock(STATIONS, lambda points: [None] * len(points))
        self.assertFalse(result.passed)
        self.assertEqual(result.sections, ())
        self.assertEqual(result.diagnostics[0].code, "missing_ground")
        self.assertIsNotNone(result.diagnostics[0].xy_mm)

    def test_narrowing_to_minimum_can_be_impossible_without_crossing_crest(self):
        route = RouteExclusion("track", ((150, -350), (1850, -350)), 125)
        result = plan_rock(STATIONS, slope, routes=(route,), min_side_mm=300)
        self.assertFalse(result.passed)
        self.assertIn("route_conflict", [d.code for d in result.diagnostics])


if __name__ == "__main__":
    unittest.main()
