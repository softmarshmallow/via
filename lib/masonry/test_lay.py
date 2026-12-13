"""Fixed-span vectors from spec/masonry.md, independent of kit art."""

import itertools
import math
from pathlib import Path
import runpy
import unittest

module = runpy.run_path(str(Path(__file__).with_name("lay.py")))
FitError = module["FitError"]
Frame = module["Frame"]
Piece = module["Piece"]
Span = module["Span"]
fit_span = module["fit_span"]


def block(pitch, left=None, right=None):
    return Piece(f"{pitch:04d}", pitch, (left if left is not None else -(pitch // 2), -100, 0,
                                    right if right is not None else (pitch + 1) // 2, 100, 300))


class FixedSpan(unittest.TestCase):
    def setUp(self):
        self.frame = Frame((0, 0), (6000, 0))
        self.kit = [block(p) for p in (600, 900, 1200)]

    def fit(self, start, end, pieces=None, course=0, frame=None):
        return fit_span(frame or self.frame, Span(start, end, "start", "end"),
                        self.kit if pieces is None else pieces, course)

    def test_reservation_and_stable_right(self):
        left = self.fit(0, 2100)
        right = self.fit(3300, 6000)
        moved_left = self.fit(0, 1800)
        self.assertEqual([p.pitch for p, _ in left.placements], [900, 1200])
        self.assertEqual([p.pitch for p, _ in moved_left.placements], [600, 1200])
        self.assertEqual(right, self.fit(3300, 6000, self.kit[::-1]))
        self.assertEqual([at for _, at in right.placements], [(3600, 0), (4350, 0), (5400, 0)])

    def test_nominal_failure_nearest(self):
        with self.assertRaises(FitError) as got:
            self.fit(0, 2150)
        self.assertEqual(got.exception.data["nearest_mm"], [2100, 2400])
        self.assertEqual(got.exception.data["residual_mm"], 50)

    def test_irreducibly_mixed(self):
        fit = self.fit(0, 2600, [block(p) for p in (600, 900, 1100)])
        self.assertEqual([p.pitch for p, _ in fit.placements], [600, 900, 1100])

    def test_asymmetric_end_requires_reordering(self):
        small, large = block(900, -430, 430), block(1200, -580, 620)
        fit = self.fit(0, 2100, [small, large])
        self.assertEqual(fit.placements, ((large, (600, 0)), (small, (1650, 0))))
        with self.assertRaises(FitError) as got:
            self.fit(0, 2100, [small, block(1200, -620, 620)])
        self.assertEqual(got.exception.data["residual_mm"], 0)
        self.assertGreater(got.exception.data["physical_rejection"]["excess_mm"], 0)

    def test_body_overlap_without_boundary_intrusion_is_refused(self):
        with self.assertRaises(FitError) as got:
            self.fit(0, 2100, [block(900, -449, 449), block(1200, -600, 620)])
        self.assertEqual(got.exception.data["physical_rejection"]["kind"], "joint")

    def test_odd_course_uses_alternative_joints(self):
        even = self.fit(0, 2100)
        odd = self.fit(0, 2100, course=1)
        self.assertEqual([p.pitch for p, _ in even.placements], [900, 1200])
        self.assertEqual([p.pitch for p, _ in odd.placements], [1200, 900])
        self.assertEqual([p.pitch for p, _ in self.fit(0, 2400).placements], [1200, 1200])
        offset = [p.pitch for p, _ in self.fit(0, 2400, course=1).placements]
        self.assertEqual(offset, [600, 900, 900])

    def test_rotation_respects_measured_box(self):
        pieces = [block(p, -p // 2 + 2, p // 2 - 2) for p in (600, 900, 1200)]
        angle = math.radians(37)
        end = (round(math.cos(angle) * 6000), round(math.sin(angle) * 6000))
        frame = Frame((0, 0), end)
        fit = self.fit(3300, 6000, pieces, frame=frame)
        self.assertAlmostEqual(frame.face, 323, places=2)
        for piece, (x, y) in fit.placements:
            for bx, by in itertools.product((piece.bounds[0], piece.bounds[3]), (-100, 100)):
                turn = math.radians(-frame.face)
                rx = x + bx * math.cos(turn) - by * math.sin(turn)
                ry = y + bx * math.sin(turn) + by * math.cos(turn)
                station = (rx * end[0] + ry * end[1]) / math.hypot(*end)
                self.assertGreaterEqual(station, 3300)
                self.assertLessEqual(station, 6000)

    def test_half_mm_pivot_and_residual_are_not_stretched(self):
        pieces = [block(601, -300, 300)]
        fit = self.fit(0, 1204, pieces)
        self.assertEqual(fit.residual, 2)
        self.assertEqual(fit.placements, ((pieces[0], (300, 0)), (pieces[0], (902, 0))))
        self.assertEqual(self.fit(0, 600, pieces).residual, -1)


if __name__ == "__main__":
    unittest.main()
