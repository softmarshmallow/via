"""Authoring-time path and cut-stock vectors from spec/masonry.md."""

import math
from decimal import Decimal, localcontext
from pathlib import Path
import runpy
import unittest

module = runpy.run_path(str(Path(__file__).with_name("curve") / "planner.py"))
ArcPath = module["ArcPath"]
PolylinePath = module["PolylinePath"]
CuttableStock = module["CuttableStock"]
Reservation = module["Reservation"]
plan_courses = module["plan_courses"]


def layout(path, *, offsets=(-160, 0, 160), reservations=(), stock=CuttableStock(900, 200)):
    return plan_courses(path, section_offsets_mm=offsets, stock=stock, course_count=2,
                        reservations=reservations, max_section_step_mm=175)


def _edge(plan, course_index, side):
    course = plan.courses[course_index]
    return [
        *(s.points_mm[side] for piece in course for s in piece.sections[:-1]),
        course[-1].sections[-1].points_mm[side],
    ]


def _point_segment_distance(point, a, b):
    x, y = point
    dx, dy = b[0] - a[0], b[1] - a[1]
    length_squared = dx * dx + dy * dy
    fraction = ((x - a[0]) * dx + (y - a[1]) * dy) / length_squared if length_squared else 0
    fraction = min(1, max(0, fraction))
    return math.hypot(x - (a[0] + dx * fraction), y - (a[1] + dy * fraction))


def _edge_gap(a, b):
    return max(
        min(_point_segment_distance(point, c, d) for c, d in zip(boundary, boundary[1:]))
        for vertices, boundary in ((a, b), (b, a))
        for point in vertices
    )


def _concentric_bands(sweep, chord_count=None):
    options = {} if chord_count is None else {"chord_count": chord_count}
    radii = (4000, 4400, 4800)
    return [
        plan_courses(
            ArcPath((0, 0), radius, 15, sweep, **options),
            section_offsets_mm=(-200, 200),
            stock=CuttableStock(900, 200),
            course_count=2,
            max_section_step_mm=300,
        )
        for radius in radii
    ]


def _chord_knots(plan, count):
    length = Decimal(str(plan.length_mm))
    return [float(round(length * i / count, 3)) for i in range(count + 1)]


def _schedule(plan):
    return tuple(tuple((p.span_id, p.from_mm, p.to_mm, p.cut) for p in course)
                 for course in plan.courses)


class CurvedCourseTests(unittest.TestCase):
    def test_quarter_arc_measured_sections_and_stagger(self):
        path = ArcPath((0, 0), 2000, 0, 90)
        plan = layout(path)
        self.assertEqual(plan.length_mm, 3141.593)
        for course in plan.courses:
            self.assertEqual(course[0].from_mm, 0)
            self.assertEqual(course[-1].to_mm, plan.length_mm)
            self.assertEqual(sum(round((p.to_mm - p.from_mm) * 1000) for p in course), 3_141_593)
            for p in course:
                self.assertEqual(p.cut, round(p.to_mm - p.from_mm, 3) != 900)
            for a, b in zip(course, course[1:]):
                self.assertIs(a.sections[-1], b.sections[0])
                self.assertEqual(a.to_mm, b.from_mm)
        self.assertEqual(plan.courses[0][0].sections[0].points_mm, ((2160, 0), (2000, 0), (1840, 0)))
        self.assertEqual(plan.courses[1][-1].sections[-1].points_mm, ((0, 2160), (0, 2000), (0, 1840)))
        self.assertFalse({p.to_mm for p in plan.courses[0][:-1]} & {p.to_mm for p in plan.courses[1][:-1]})
        for s in plan.courses[0][1].sections:
            for point, radius in zip(s.points_mm, (2160, 2000, 1840)):
                self.assertAlmostEqual(math.hypot(*point), radius, delta=0.001)
        negative = layout(ArcPath((0, 0), 2000, 0, -90))
        self.assertEqual(negative.courses[0][0].sections[0].points_mm, ((1840, 0), (2000, 0), (2160, 0)))

    def test_shared_chord_grids_match_concentric_edges_with_different_bonds(self):
        for sweep, count in ((90, 32), (-90, 32), (360, 128), (-360, 128)):
            with self.subTest(sweep=sweep):
                old = _concentric_bands(sweep)
                bands = _concentric_bands(sweep, count)
                with localcontext() as context:
                    context.prec = 7
                    self.assertEqual(bands, _concentric_bands(sweep, count))
                self.assertEqual([b.length_mm for b in old], [b.length_mm for b in bands])
                self.assertEqual(list(map(_schedule, old)), list(map(_schedule, bands)))
                outward, inward = (0, 1) if sweep > 0 else (1, 0)
                for i, radius in enumerate((4200, 4600)):
                    a = _edge(bands[i], i % 2, outward)
                    b = _edge(bands[i + 1], (i + 1) % 2, inward)
                    self.assertLessEqual(_edge_gap(a, b), 0.003)
                    common_knots = {
                        (round(radius * math.cos(math.radians(15 + sweep * j / count)), 3),
                         round(radius * math.sin(math.radians(15 + sweep * j / count)), 3))
                        for j in range(count + 1)
                    }
                    self.assertTrue(common_knots <= set(a) & set(b))
                    if abs(sweep) == 360:
                        self.assertEqual(a[0], a[-1])
                        self.assertEqual(b[0], b[-1])
                if sweep == 90:
                    self.assertGreater(_edge_gap(_edge(old[0], 0, 0), _edge(old[1], 1, 1)), 2.5)

    def test_shared_chord_grid_preserves_reservations_and_reversed_rail(self):
        forward = ArcPath((213, -424), 4400, 15, 90, chord_count=31)
        reverse = ArcPath((213, -424), 4400, 105, -90, chord_count=31)
        forward_plan = layout(forward, offsets=(-200, 200))
        reverse_plan = layout(reverse, offsets=(-200, 200))
        self.assertLessEqual(_edge_gap(_edge(forward_plan, 0, 0), _edge(reverse_plan, 1, 1)), 0.003)
        reservations = (Reservation("opening", 2444.09, 3410.19),)
        opened = layout(forward, offsets=(-200, 200), reservations=reservations)
        for course in opened.courses:
            self.assertIn(2444.09, [p.to_mm for p in course])
            self.assertIn(3410.19, [p.from_mm for p in course])
        closed = layout(ArcPath((0, 0), 4000, 15, 360, chord_count=128),
                        reservations=(Reservation("opening", 23_000, 780),))
        self.assertEqual(closed.courses[0][0].from_mm, 780)
        self.assertEqual(closed.courses[0][-1].to_mm, 23_000)

    def test_shared_chord_grid_uses_only_knots_and_joints_when_they_cover_the_step(self):
        plan = plan_courses(
            ArcPath((0, 0), 4000, 15, 90, chord_count=32),
            section_offsets_mm=(-200, 200),
            stock=CuttableStock(900, 200),
            course_count=1,
            max_section_step_mm=300,
        )
        course = plan.courses[0]
        knots = set(_chord_knots(plan, 32))
        joints = {piece.from_mm for piece in course} | {course[-1].to_mm}
        samples = {section.station_mm for piece in course for section in piece.sections}
        self.assertEqual(samples, knots | joints)

    def test_shared_chord_grid_subdivides_only_by_the_tighter_linear_or_angular_bound(self):
        path = ArcPath((0, 0), 4000, 15, 90, chord_count=4)
        for step, subdivisions in ((2000, 3), (300, 6)):
            with self.subTest(step=step):
                plan = plan_courses(
                    path,
                    section_offsets_mm=(-200, 200),
                    stock=CuttableStock(900, 200),
                    course_count=1,
                    max_section_step_mm=step,
                )
                course = plan.courses[0]
                knots = _chord_knots(plan, 4)
                joints = {piece.from_mm for piece in course} | {course[-1].to_mm}
                stations = {section.station_mm for piece in course for section in piece.sections}
                required = set(knots) | joints
                for a, b in zip(knots, knots[1:]):
                    width = round((b - a) * 1000)
                    start = round(a * 1000)
                    required.update((start + i * width // subdivisions) / 1000
                                    for i in range(1, subdivisions))
                self.assertEqual(stations, required)
        with self.assertRaisesRegex(ValueError, "sections"):
            plan_courses(path, section_offsets_mm=(-200, 200), stock=CuttableStock(900, 200),
                         course_count=1, max_section_step_mm=0.1)

    def test_shared_chord_grid_refuses_invalid_counts_and_angles(self):
        for count in (0, -1, True, 3.5, 4097, "32", 3):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "chord_count"):
                layout(ArcPath((0, 0), 2000, chord_count=count))
        with self.assertRaisesRegex(ValueError, "chord_count.*station"):
            layout(ArcPath((0, 0), 1000, 0, 0.08, chord_count=4096))

    def test_s_path_opening_and_shared_cross_course_breakpoints(self):
        points = ((0, 0), (2300, 0), (4300, 700), (6300, 700), (8300, 0), (10600, 0))
        reservations = (Reservation("first", 2800, 3800), Reservation("second", 6400, 7200))
        path = PolylinePath(points)
        self.assertEqual(path.vertex_stations_mm[:2], (0, 2300))
        plan = layout(path, reservations=reservations)
        with localcontext() as decimal_context:
            decimal_context.prec = 7
            self.assertEqual(plan, layout(path, reservations=reservations[::-1]))
        next_plan = layout(path, reservations=(Reservation("first", 2500, 3800), reservations[1]))
        for course, next_course in zip(plan.courses, next_plan.courses):
            self.assertFalse(any(p.from_mm < 3800 and p.to_mm > 2800 for p in course))
            self.assertIn(2800, [p.to_mm for p in course])
            self.assertIn(3800, [p.from_mm for p in course])
            self.assertEqual(
                [(p.span_id, p.from_mm, p.to_mm) for p in course if p.from_mm >= 3800],
                [(p.span_id, p.from_mm, p.to_mm) for p in next_course if p.from_mm >= 3800],
            )
        rows = [{s.station_mm: s for p in course for s in p.sections} for course in plan.courses]
        self.assertEqual(rows[0], rows[1])
        for station, section in rows[0].items():
            self.assertIs(section, rows[1][station])
        miter = rows[0][2300].points_mm
        self.assertEqual(miter[1], (2300, 0))
        self.assertEqual(miter[2][1], 160)
        for row in rows:
            stations = sorted(row)
            for a, b in zip(stations, stations[1:]):
                if not any(a <= r.from_mm and r.to_mm <= b for r in reservations):
                    self.assertLessEqual(round(b - a, 3), 175)

    def test_closed_wrap_only_once_with_disjoint_joints(self):
        for path in (ArcPath((0, 0), 1900),
                     PolylinePath(((0, 0), (3500, 0), (3500, 3000), (0, 3000)), closed=True)):
            with self.subTest(path=path):
                plan = layout(path)
                even, odd = plan.courses
                self.assertEqual(even[0].from_mm, 0)
                self.assertEqual(even[-1].to_mm, plan.length_mm)
                self.assertEqual(even[0].sections[0].points_mm, even[-1].sections[-1].points_mm)
                wraps = [p for p in odd if p.from_mm < plan.length_mm < p.to_mm]
                self.assertEqual(len(wraps), 1)
                seam = [s for s in wraps[0].sections if s.station_mm == plan.length_mm]
                self.assertEqual(len(seam), 1)
                self.assertEqual(seam[0].points_mm, even[0].sections[0].points_mm)
                self.assertFalse({p.from_mm for p in even} & {p.from_mm for p in odd})
                for course in (even, odd):
                    self.assertEqual(len({p.from_mm for p in course}), len(course))
                    self.assertEqual(sum(round((p.to_mm - p.from_mm) * 1000) for p in course),
                                     round(plan.length_mm * 1000))
                for i, piece in enumerate(odd):
                    following = odd[(i + 1) % len(odd)]
                    self.assertEqual(piece.sections[-1].points_mm, following.sections[0].points_mm)
                    self.assertEqual(round(piece.to_mm % plan.length_mm, 3), following.from_mm)

    def test_closed_near_nominal_length_keeps_meaningful_seam_stagger(self):
        path = ArcPath((0, 0), 9000.01 / (2 * math.pi), 73, -360)
        plan = layout(path)
        even, odd = plan.courses
        self.assertEqual(plan.length_mm, 9000.01)
        for a in even:
            for b in odd:
                distance = abs(a.from_mm - b.from_mm)
                self.assertGreater(min(distance, plan.length_mm - distance), 100)

    def test_opening_can_cross_closed_origin(self):
        plan = layout(PolylinePath(((0, 0), (3000, 0), (3000, 2000), (0, 2000)), True),
                      reservations=(Reservation("opening", 9150, 700),))
        for course in plan.courses:
            self.assertEqual(course[0].from_mm, 700)
            self.assertEqual(course[-1].to_mm, 9150)
            self.assertEqual({p.span_id for p in course}, {"opening__opening"})
        plan = layout(ArcPath((0, 0), 2000), reservations=(Reservation("opening", 2500, 3500),))
        for course in plan.courses:
            self.assertIn(3500, [p.from_mm for p in course])
            self.assertIn(2500, [p.to_mm for p in course])
            self.assertEqual(len([p for p in course if p.from_mm < plan.length_mm < p.to_mm]), 1)

    def test_invalid_sections_and_geometries(self):
        for path, offsets, reason in (
            (ArcPath((0, 0), 200), (-100, 200), "radius"),
            (ArcPath((0, 0), 2000, 0, 361), (-50, 50), "sweep"),
            (ArcPath((0, 0), 2000, 0, 359.9999999), (-50, 50), "wider gap"),
            (PolylinePath(((0, 0), (1000, 0))), (-1_000_001, 50), "units"),
            (PolylinePath(((0, 0), (5000, 5000), (0, 5000), (5000, 0))), (-50, 50), "cross"),
            (PolylinePath(((0, 0), (1000, 0), (0, 0))), (-50, 50), "revers"),
            (PolylinePath(((0, 0), (3000, 0), (3000, 200), (0, 200))), (-100, 250), "fold"),
            (PolylinePath(((0, 0), (1000, 0), (1000, 0))), (-50, 50), "segment"),
            (PolylinePath(((0, 0), (4000, 0), (4000, 3000), (0, 3000), (0, 200))),
             (-400, 400), "offset strip"),
            (PolylinePath(((0, 0), (1000, 0))), (-50, -50), "offset"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                layout(path, offsets=offsets)

    def test_constrained_stagger_can_use_more_than_two_cuts(self):
        path = PolylinePath(((0, 0), (10000, 0)))
        plan = layout(path, stock=CuttableStock(5000, 3000))
        even, odd = plan.courses
        self.assertEqual([p.to_mm - p.from_mm for p in even], [5000, 5000])
        self.assertEqual(len(odd), 3)
        self.assertTrue(all(p.cut and p.to_mm - p.from_mm >= 3000 for p in odd))
        self.assertFalse({p.to_mm for p in even[:-1]} & {p.to_mm for p in odd[:-1]})
        self.assertEqual(odd[-1].to_mm, plan.length_mm)
        with self.assertRaisesRegex(ValueError, "stagger"):
            layout(path, stock=CuttableStock(5000, 4000))

    def test_course_count_is_bounded(self):
        with self.assertRaisesRegex(ValueError, "course_count"):
            plan_courses(ArcPath((0, 0), 1500), section_offsets_mm=(-40, 40),
                         stock=CuttableStock(850, 250), course_count=10**18)

    def test_invalid_stock_or_reservations(self):
        path = PolylinePath(((0, 0), (4000, 0)))
        for stock, reservations, reason in (
            (None, (), "CuttableStock"),
            (CuttableStock(500, 550), (), "min_cut_mm"),
            (CuttableStock(500, 250), (Reservation("door", 50, 950),), "50.*stock"),
            (CuttableStock(500, 250), (Reservation("door", 500, 950), Reservation("port", 900, 1200)), "overlap"),
            (CuttableStock(500, 250), (Reservation("door", 950, 500),), "reserved"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                layout(path, stock=stock, reservations=reservations)


if __name__ == "__main__":
    unittest.main()
