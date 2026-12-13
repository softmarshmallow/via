"""Terrain and grade course vectors from spec/masonry.md."""

import unittest
from itertools import pairwise
from math import cos, nan, sin

# Discovery rooted at lib/masonry imports this file as a top-level module.
if not __package__:
    __package__ = "lib.masonry"

from .curve import (
    ArcPath,
    CuttableStock,
    PolylinePath,
    Reservation,
    plan_grade_courses,
    sample_terrain,
)

STRAIGHT = PolylinePath(((0, 0), (4800, 0)))
OFFSETS = (-150, 0, 150)
STOCK = CuttableStock(800, 200)


def profile(heights, path=STRAIGHT, **options):
    return sample_terrain(
        path, section_offsets_mm=OFFSETS, sample_heights_mm=heights, **options
    )


def plan(terrain, path=STRAIGHT, **options):
    return plan_grade_courses(
        path,
        profile=terrain,
        section_offsets_mm=OFFSETS,
        stock=STOCK,
        course_height_mm=200,
        wall_height_mm=600,
        **options,
    )


class GradeCourseTests(unittest.TestCase):
    def test_transverse_samples_and_isolated_micro_relief(self):
        batches = []

        def heights(points):
            batches.append(points)
            return [y * 0.5 + (20 if x == 600 else 0) for x, y in points]

        terrain = profile(heights, max_section_step_mm=200, micro_relief_mm=15)
        assert len(batches) == 1
        sample = next(s for s in terrain.samples if s.section.station_mm == 600)
        assert sample.raw_mm == (-55, 20, 95)
        assert sample.macro_mm == (-70, 5, 80)
        assert (sample.low_mm, sample.high_mm) == (-55, 95)
        assert (sample.macro_low_mm, sample.macro_high_mm) == (-70, 80)

    def test_level_stagger_and_flat_embedded_crest(self):
        result = plan(
            profile(lambda points: [0 for _ in points]),
            mode="embedded",
            embedment_mm=20,
        )
        assert len(result.courses) >= 3
        assert all(
            len(set(piece.top_mm)) == 1 for row in result.courses for piece in row
        )
        assert all(piece.foundation for piece in result.courses[0])
        for lower, upper in pairwise(result.courses):
            assert {p.piece.to_mm for p in lower[:-1]}.isdisjoint(
                p.piece.to_mm for p in upper[:-1]
            )
        assert len({value for piece in result.coping for value in piece.top_mm}) == 1

    def test_nonmonotonic_lateral_grade_and_terraces(self):
        terrain = profile(
            lambda points: [0.2 * min(x, 4800 - x) + y * 0.6 for x, y in points]
        )
        result = plan(terrain, embedment_mm=10, max_burial_mm=50)
        tops = [piece.top_mm[0] for piece in result.coping]
        assert tops[0] < max(tops) and tops[-1] < max(tops)
        assert all(piece.top_mm[0] == piece.top_mm[-1] for piece in result.coping)
        assert any(d.code == "excess_burial" for d in result.diagnostics)
        assert result == plan(terrain, embedment_mm=10, max_burial_mm=50)

    def test_raked_and_crest_controls_keep_top_at_shared_sections(self):
        terrain = profile(lambda points: [0.15 * x + 0.2 * y for x, y in points])
        result = plan(terrain, mode="raked", crest_floor_mm=((0, 900), (1200, 700)))
        assert result.coping[0].top_mm[0] == 900
        assert result.coping[-1].top_mm[-1] == 1350
        for first, second in pairwise(result.coping):
            assert first.piece.sections[-1] == second.piece.sections[0]
            assert first.top_mm[-1] == second.top_mm[0]
        assert any(piece.top_mm[0] != piece.top_mm[-1] for piece in result.coping)
        assert all(piece.bottom_mm[0] == piece.bottom_mm[-1] for piece in result.coping)

    def test_closed_winding_wrap_with_reservation(self):
        for sweep in (360, -360):
            path = ArcPath((0, 0), 1000, sweep_deg=sweep)
            terrain = profile(lambda points: [x / 8 + y / 7 for x, y in points], path)
            assert terrain.samples[0].macro_mm == terrain.samples[-1].macro_mm
            result = plan(
                terrain,
                path,
                mode="raked",
                reservations=(Reservation("entry", 1000, 1800),),
            )
            assert any(p.piece.to_mm > result.length_mm for p in result.coping)
            for course in (*result.courses, result.coping):
                assert all(not 1000 < p.piece.from_mm < 1800 for p in course)
                assert all(
                    200 <= p.piece.to_mm - p.piece.from_mm <= 800.001 for p in course
                )

    def test_grade_rejects_invalid_samples_and_stock(self):
        with self.assertRaisesRegex(ValueError, "station.*offset"):
            profile(lambda points: [nan for _ in points])
        with self.assertRaisesRegex(ValueError, "returned 0 heights"):
            profile(lambda _: [])
        with self.assertRaisesRegex(ValueError, "abrupt terrain grade.*station"):
            profile(
                lambda points: [4000 if x > 1500 else 0 for x, _ in points], max_grade=2
            )
        terrain = profile(lambda points: [x / 2 for x, _ in points])
        with self.assertRaisesRegex(ValueError, "coping.*station"):
            plan(terrain, mode="raked", max_coping_height_mm=150)
        with self.assertRaisesRegex(ValueError, "stock"):
            plan(terrain, reservations=(Reservation("entry", 100, 1200),))

    def test_embedded_footing_stays_level_over_lateral_and_longitudinal_grade(self):
        terrain = profile(lambda points: [x / 4 + y / 3 for x, y in points])
        result = plan(terrain, mode="embedded", embedment_mm=30)
        self.assertEqual(
            {
                piece.bottom_mm[0]
                for row in result.courses
                for piece in row
                if piece.foundation
            },
            {-200},
        )
        self.assertEqual(len({height for p in result.coping for height in p.top_mm}), 1)

    def test_auxiliary_station_next_to_miter_does_not_collapse_the_rail(self):
        path = PolylinePath(((0, 0), (1000.001, 0), (1600.001, 800)))
        terrain = profile(
            lambda points: [x / 10 for x, _ in points], path, max_section_step_mm=1000
        )
        result = plan(terrain, path, max_section_step_mm=1000)
        stations = {
            s.station_mm for piece in result.coping for s in piece.piece.sections
        }
        self.assertIn(1000.001, stations)
        self.assertNotIn(1000, stations)

    def test_course_bears_on_lower_stock_or_on_ground(self):
        terrain = profile(
            lambda points: [0.42 * min(x, 4800 - x) + y * 0.3 for x, y in points]
        )
        result = plan(terrain, mode="raked", embedment_mm=25)
        for index, row in enumerate(result.courses):
            lower = result.courses[index - 1] if index else ()
            for piece in row:
                for first, second in pairwise(piece.piece.sections):
                    ground = min(
                        0.42 * min(x, 4800 - x) + y * 0.3
                        for section in (first, second)
                        for x, y in section.points_mm
                    )
                    over_stock = any(
                        p.piece.from_mm <= first.station_mm
                        and p.piece.to_mm >= second.station_mm
                        for p in lower
                    )
                    self.assertTrue(
                        over_stock or piece.bottom_mm[0] <= ground,
                        (first, second, ground, piece),
                    )

    def test_raked_crest_refuses_incompatible_limits(self):
        terrain = profile(lambda points: [x / 2 for x, _ in points])
        with self.assertRaisesRegex(
            ValueError, "required crest exceeds crest_max_mm at station"
        ):
            plan(terrain, mode="raked", crest_max_mm=1000)

    def test_closed_grade_refits_physically_coincident_lattice_joints(self):
        offsets = (-745, 0, 745)
        stock = CuttableStock(1120, 275)

        def heights(points):
            return [540 * sin(x / 2400) + 380 * cos(y / 2800) for x, y in points]

        for sweep in (360, -360):
            with self.subTest(sweep=sweep):
                path = ArcPath((0, 0), 16000, 0, sweep)
                terrain = sample_terrain(
                    path,
                    section_offsets_mm=offsets,
                    sample_heights_mm=heights,
                    max_section_step_mm=125,
                    micro_relief_mm=12,
                )
                result = plan_grade_courses(
                    path,
                    profile=terrain,
                    section_offsets_mm=offsets,
                    stock=stock,
                    course_height_mm=420,
                    wall_height_mm=1840,
                    mode="stepped",
                    max_section_step_mm=320,
                    embedment_mm=190,
                    coping_height_mm=210,
                )
                self.assertTrue(
                    any(
                        p.piece.to_mm > result.length_mm
                        for row in result.courses
                        for p in row
                    )
                )
                for row in (*result.courses, result.coping):
                    for p in row:
                        length = round(p.piece.to_mm - p.piece.from_mm, 3)
                        self.assertTrue(stock.min_cut_mm <= length <= stock.pitch_mm)
                        for a, b in pairwise(p.piece.sections):
                            self.assertTrue(
                                all(x != y for x, y in zip(a.points_mm, b.points_mm))
                            )

    def test_closed_grade_rejects_coincident_authored_sections(self):
        path = ArcPath((0, 0), 16000)
        offsets = (-745, 0, 745)
        terrain = sample_terrain(
            path,
            section_offsets_mm=offsets,
            sample_heights_mm=lambda points: [0] * len(points),
        )
        with self.assertRaisesRegex(
            ValueError, "section folds or collapses near station"
        ):
            plan_grade_courses(
                path,
                profile=terrain,
                section_offsets_mm=offsets,
                stock=CuttableStock(1120, 275),
                course_height_mm=420,
                wall_height_mm=1840,
                crest_floor_mm=((99545.482, 0), (99545.483, 0)),
            )
