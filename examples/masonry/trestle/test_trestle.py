"""Conformance vectors for the timber trestle authoring recipe."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from trestle import build_trestle, main


def axis_bounds(mesh, axis):
    coordinates = [point[axis] for triangle in mesh for point in triangle]
    return min(coordinates), max(coordinates)


class TrestleTests(unittest.TestCase):
    def test_seats_are_separate_and_the_centre_is_open(self):
        members, results = build_trestle()
        self.assertEqual(set(members), {"bed", "left_post", "right_post", "beam"})
        self.assertEqual(axis_bounds(members["left_post"], 0), (0, 180))
        self.assertEqual(axis_bounds(members["right_post"], 0), (1180, 1360))
        self.assertEqual(axis_bounds(members["left_post"], 2), (0, 920))
        self.assertEqual(axis_bounds(members["beam"], 2), (920, 1120))
        left, right = results["beam"]
        self.assertEqual((left.region, right.region), ("left_seat", "right_seat"))
        self.assertEqual((left.supporters, right.supporters), (("left_post",), ("right_post",)))
        for seat in (left, right):
            self.assertEqual(seat.coverage_ratio, 1.0)
            self.assertTrue(seat.anchor_reachable)
            self.assertTrue(seat.passed)

    def test_width_edit_refits_only_generated_members(self):
        original, _ = build_trestle()
        wide, results = build_trestle(width_mm=1450)
        for name in ("bed", "left_post"):
            self.assertEqual(wide[name], original[name])
        self.assertEqual(axis_bounds(wide["right_post"], 0), (1630, 1810))
        self.assertEqual(axis_bounds(wide["beam"], 0), (-85, 1895))
        self.assertTrue(all(result.passed for group in results.values() for result in group))

    def test_losing_or_moving_right_post_fails_only_that_seat(self):
        for edit, coverage in (({"remove_right": True}, 0.0), ({"move_right_mm": 90}, 0.5)):
            with self.subTest(edit=edit):
                _, results = build_trestle(**edit)
                left, right = results["beam"]
                self.assertTrue(left.passed)
                self.assertFalse(right.passed)
                self.assertEqual(right.coverage_ratio, coverage)

    def test_floating_posts_do_not_ground_the_beam(self):
        members, results = build_trestle(lift_mm=80)
        for name in ("left_post", "right_post"):
            self.assertEqual(axis_bounds(members[name], 2)[1], axis_bounds(members["beam"], 2)[0])
            (foot,) = results[name]
            self.assertEqual(foot.max_gap_mm, 80)
            self.assertFalse(foot.passed)
        for seat in results["beam"]:
            self.assertFalse(seat.anchor_reachable)
            self.assertFalse(seat.passed)

    def test_fixed_right_post_conflict_and_bed_extent(self):
        original, _ = build_trestle(fixed_right=True)
        with self.assertRaisesRegex(ValueError, r"fixed right_post.*1180 mm.*1630 mm"):
            build_trestle(width_mm=1450, fixed_right=True)
        repeated, _ = build_trestle(fixed_right=True)
        self.assertEqual(original, repeated)
        far, results = build_trestle(width_mm=1900)
        self.assertEqual(far["bed"], original["bed"])
        self.assertFalse(results["right_post"][0].passed)
        self.assertFalse(results["beam"][1].passed)

    def test_cli_exports_deterministic_mesh_only_after_checks_pass(self):
        with (
            tempfile.TemporaryDirectory() as temporary,
            redirect_stdout(io.StringIO()) as report,
            redirect_stderr(io.StringIO()) as errors,
        ):
            model = Path(temporary) / "trestle.obj"
            self.assertEqual(main(["--remove-right", "--obj", str(model)]), 1)
            self.assertIn("beam.right_seat fail 0%", report.getvalue())
            self.assertFalse(model.exists())
            self.assertEqual(main(["--obj", str(model)]), 0)
            first = model.read_bytes()
            self.assertEqual(main(["--obj", str(model)]), 0)
            self.assertEqual(model.read_bytes(), first)
            self.assertEqual(first.count(b"\nf "), 48)
            self.assertIn(b"\no beam\n", first)
            self.assertEqual(main(["--fixed-right", "--width-mm", "1450", "--obj", str(model)]), 1)
            self.assertIn("fixed right_post", errors.getvalue())
            self.assertEqual(model.read_bytes(), first)


if __name__ == "__main__":
    unittest.main()
