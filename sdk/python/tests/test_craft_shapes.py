"""Check the standalone shape operations with Blender deliberately unavailable."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from via import craft as shapes


class CraftShapes(unittest.TestCase):
    def test_plain_python_shapes_and_pose(self):
        with patch.dict(sys.modules, mathutils=None):
            rows = [[(x, y, 0) for x in (0, 10)] for y in (0, 4)]
            lid = shapes.grid("lid", "blue", rows, row_first=False)
            pin = shapes.spar("pin", "iron", [(0, 0, 0), (10, 0, 0)], 1, sides=6)
            frame = shapes.Frame.turn("z", 90, at=(2, 4, 6))
            (carried,) = frame.carry([pin.translated((1, 2, 0))])
        np.testing.assert_array_equal(lid.faces, [[0, 1, 3], [0, 3, 2]])
        self.assertEqual(len(pin.faces), 20)
        self.assertEqual(carried.at, (0, 5, 6))
        self.assertIs(carried.points, pin.points)

    def test_unusable_samples_name_the_part(self):
        for rows in (
            [[(0, 0, 0)]],
            [[(0, 0, 0), (2, 0, 0)], [(0, 1, 0)]],
            [[(0, 0, 0), (2, 0, 0)], [(0, 1, 0), (2, 1, np.nan)]],
        ):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "lid.*XYZ"):
                shapes.grid("lid", "blue", rows, row_first=False)
        with self.assertRaisesRegex(ValueError, "pin.*radius"):
            shapes.spar("pin", "iron", [(0, 0, 0), (10, 0, 0)], 1, end=0)
        with self.assertRaisesRegex(ValueError, "pin.*sides"):
            shapes.spar("pin", "iron", [(0, 0, 0), (10, 0, 0)], 1, sides=2)

    def test_blender_operations_explain_how_to_run_the_drawing(self):
        origin = (0, 0, 0)
        with patch.dict(sys.modules, mathutils=None):
            for draw, args in (
                (shapes.plate, (shapes.rect(0, 0, 8, 6), 0, 2)),
                (shapes.turn, (origin, [(0, 1), (2, 2)])),
                (shapes.disk, (origin, 0, 2, 3)),
                (shapes.pipe, (origin, 0, 2, 3, 1)),
            ):
                with (
                    self.subTest(draw=draw.__name__),
                    self.assertRaisesRegex(RuntimeError, r"hub.*Blender.*python -m via\.craft"),
                ):
                    draw("hub", "iron", *args)
