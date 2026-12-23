"""Original timber coordinates, checked against the painted rail in Appearance §8.3."""

from fractions import Fraction
from pathlib import Path
import tomllib
import unittest

if not __package__:
    __package__ = "lib.appearance"

from .frame import RigidFrame, metres_to_mm, original_mm
from .geometry import GeometryError


RAIL = Path(__file__).resolve().parents[2] / "spec/vectors/appearance/rail.toml"
VECTORS = tomllib.loads(RAIL.read_text(encoding="utf-8"))["vector"]


def saw_pieces(source):
    """Place the right piece's local origin at its cut, then close the gap."""
    right = source["saw_x_mm"][1]
    return {
        "left": (RigidFrame(), RigidFrame()),
        "right": (RigidFrame(origin_mm=(right, 0, 0)),
                  RigidFrame(origin_mm=(right + source["right_shift_mm"], 0, 0))),
    }


def at_joint(point, pieces, owner):
    blank, world = pieces.get(owner, (None, None))
    return original_mm(point, piece_to_blank=blank, piece_to_world=world)


class FrameVectors(unittest.TestCase):
    def setUp(self):
        row = VECTORS[self._testMethodName.removeprefix("test_")]
        self.given, self.expected = row["input"], row["expected"]

    def test_frame_piece_to_blank(self):
        s = self.given
        frame = RigidFrame(s["piece_to_blank_r"], s["piece_origin_in_blank_mm"])
        point = original_mm(s["piece_mm"], piece_to_blank=frame)
        self.assertEqual(list(point), self.expected["blank_mm"])

    def test_frame_inverse(self):
        s = self.given
        reverse = RigidFrame(s["blank_to_piece_r"], s["blank_origin_in_piece_mm"])
        point = original_mm(s["piece_mm"], piece_to_blank=reverse.inverse())
        self.assertEqual(list(point), self.expected["blank_mm"])

    def test_frame_world_turn(self):
        s, e = self.given, self.expected
        world = RigidFrame(s["piece_to_world_r"], metres_to_mm(s["piece_origin_in_world_m"]))
        point = original_mm(metres_to_mm(s["world_m"]), piece_to_blank=RigidFrame(), piece_to_world=world)
        self.assertEqual(list(point), e["blank_mm"])
        scratch = all(lo <= value < hi for (lo, hi), value in zip(s["scratch_xy_mm"], point[:2], strict=True))
        self.assertEqual(scratch, e["scratch"])
        end = world.apply((s["repeat_mm"], 0, 0))
        self.assertEqual([b - a for a, b in zip(world.origin_mm, end)], e["grain_repeat_world_mm"])
        self.assertEqual(world.apply((s["length_mm"], 0, 0))[1], e["right_edge_world_y_mm"])

    def test_frame_saw_planes(self):
        s, e = self.given, self.expected
        pieces = saw_pieces(s)
        points = [at_joint(s["assembly_mm"], pieces, owner) for owner in s["owners"]]
        self.assertEqual([list(p) for p in points], e["blank_mm"])
        phases = [(p[0] + s["phase_at_left_mm"]) % s["grain_repeat_mm"] for p in points]
        self.assertEqual(phases, e["phase_mm"])
        self.assertEqual(points[1][0] - points[0][0], e["saw_loss_mm"])

    def test_frame_saw_centres(self):
        s, e = self.given, self.expected
        density = s["samples_per_mm"]
        pieces = saw_pieces(s)
        xs = [(i + 0.5) / density for i in s["joined_columns"]]
        self.assertEqual(xs, e["assembly_x_mm"])
        blank = [at_joint((x, 2, 0), pieces, name)[0] for x, name in zip(xs, ("left", "right"), strict=True)]
        self.assertEqual(blank, e["blank_x_mm"])
        self.assertEqual([x * density - 0.5 for x in blank], e["source_columns"])
        self.assertEqual(blank[1] - blank[0], e["centre_separation_mm"])

    def check_rejection(self, query):
        with self.assertRaises(GeometryError) as caught:
            query()
        self.assertEqual(caught.exception.outcome, self.expected["outcome"])
        self.assertEqual(caught.exception.reason, self.expected["reason"])
        self.assertFalse(self.expected["coordinate_returned"])

    def test_frame_saw_unknown_owner(self):
        s = self.given
        self.check_rejection(lambda: at_joint(s["assembly_mm"], saw_pieces(s), s["owner"]))

    def invalid_transform(self):
        s = self.given
        frame = RigidFrame(s["piece_to_blank_r"], s["piece_origin_in_blank_mm"])
        return original_mm(s["piece_mm"], piece_to_blank=frame)

    def test_frame_reflected(self):
        self.check_rejection(self.invalid_transform)

    def test_frame_scaled(self):
        self.check_rejection(self.invalid_transform)


class FrameChecks(unittest.TestCase):
    def test_joined_samples_skip_the_mark_in_the_saw_cut(self):
        # Cross-check the geometry against the mask's independent column ranges.
        row = VECTORS["rail_saw_marks"]
        s, e = row["input"], row["expected"]
        density = VECTORS["frame_saw_centres"]["input"]["samples_per_mm"]
        pieces = saw_pieces(s)
        width = (s["length_mm"] + s["right_shift_mm"]) * density
        self.assertEqual(width, e["joined_columns"])
        columns = []
        for i in range(width):
            x = Fraction(2 * i + 1, 2 * density)
            owner = "left" if x < s["saw_x_mm"][0] else "right"
            source_x = at_joint((x, s["cream_y_mm"][0], 0), pieces, owner)[0]
            columns.append(source_x * density - Fraction(1, 2))
        self.assertEqual(columns, [i for a, b in e["retained_source_columns"] for i in range(a, b)])
        y0, y1 = s["cream_y_mm"]
        for (lo, hi), span, count in zip(s["cream_x_mm"], e["joined_cream_columns"],
                                         e["joined_cream_texels"], strict=True):
            hits = [i for i, c in enumerate(columns) if lo * density <= c < hi * density]
            self.assertEqual(hits, list(range(*span)) if span else [])
            self.assertEqual(len(hits) * (y1 - y0) * density, count)

    def test_all_frame_vectors_have_queries(self):
        methods = unittest.defaultTestLoader.getTestCaseNames(FrameVectors)
        expected = {name for name, row in VECTORS.items() if row["family"] == "frame"}
        self.assertEqual({method.removeprefix("test_") for method in methods}, expected)

    def test_fine_offset_survives_world_translation(self):
        origin = 10**15
        world = RigidFrame(origin_mm=(origin, 0, 0))
        gap = Fraction(1, 5000)
        point = original_mm((origin + gap, 0, 0), piece_to_blank=RigidFrame(), piece_to_world=world)
        self.assertEqual(point, (gap, 0, 0))

    def test_two_distinct_rotations(self):
        blank = RigidFrame(((0.6, -0.8, 0), (0.8, 0.6, 0), (0, 0, 1)), (1, 2, 3))
        world = RigidFrame(((0, 0, 1), (1, 0, 0), (0, 1, 0)), (-4, 8, 3))
        # Local (3, 1, -1) maps to (2, 5, 2) on the blank.
        point = original_mm((-5, 11, 4), piece_to_blank=blank, piece_to_world=world)
        self.assertEqual(point, (2, 5, 2))
        self.assertEqual(blank.inverse().apply(point), (3, 1, -1))

    def test_bad_frames_and_points(self):
        for blank, world in [((), None), (RigidFrame(), False)]:
            with self.subTest(blank=blank, world=world), self.assertRaises(GeometryError):
                original_mm((0, 0, 0), piece_to_blank=blank, piece_to_world=world)
        for matrix in ((), ((1, 0),) * 3, ((1, 0, 0), (1, 0, 0), (0, 0, 1))):
            with self.subTest(matrix=matrix), self.assertRaises(GeometryError):
                RigidFrame(matrix)
        for point in ((1, 2), (0, float("nan"), 1), (0, 1, float("inf"))):
            with self.subTest(point=point), self.assertRaises(GeometryError):
                RigidFrame(origin_mm=point)
            with self.subTest(point=point), self.assertRaises(GeometryError):
                original_mm(point, piece_to_blank=RigidFrame())
