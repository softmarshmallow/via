"""Check the standalone shape operations with Blender deliberately unavailable."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from via import craft as shapes
from via.craft import _geometry
from via.craft.shapes import triangulate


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

    def test_draw_in_the_current_interpreter(self):
        with tempfile.TemporaryDirectory() as root:
            file = Path(root) / "first sketch.py"
            file.write_text(
                "import sys, via.craft\n"
                "assert sys.argv[1:] == ['--', 'new part', '--edit']\n"
                "assert not {'bpy', 'mathutils'}.intersection(sys.modules)\n"
                "print(via.craft.__file__)\n"
            )
            env = dict(os.environ, BLENDER="unavailable", PYTHONPATH=str(Path(shapes.__file__).parents[2]))
            result = subprocess.check_output(
                [sys.executable, "-m", "via.craft", file, "new part", "--edit"],
                cwd=root, env=env, text=True,
            )
            self.assertEqual(Path(result.strip()).resolve(), Path(shapes.__file__).resolve())

    def test_pierced_cap_and_turned_parts(self):
        origin = (0, 0, 0)
        with patch.dict(sys.modules, mathutils=None, bpy=None):
            for draw, args in (
                (shapes.turn, (origin, [(0, 1), (2, 2)])),
                (shapes.disk, (origin, 0, 2, 3)),
                (shapes.pipe, (origin, 0, 2, 3, 1)),
            ):
                part = draw("hub", "iron", *args, smooth=True)
                np.testing.assert_allclose(np.linalg.norm(part.normals, axis=1), 1, atol=1e-6)
            outside = shapes.rect(0, 0, 12, 10)
            hole = shapes.rect(0, 0, 2, 2)
            part = shapes.plate("web", "iron", outside, 0, 2, holes=[hole])
            index = shapes.tree(part.points[part.faces])
            self.assertIsNone(index.ray_cast((0, 0, 3), (0, 0, -1))[0])
            self.assertEqual(index.ray_cast((5, 0, 3), (0, 0, -2))[0].z, 2)
            self.assertAlmostEqual(index.find_nearest((5, 0, 3))[3], 1)
            with self.assertRaisesRegex(ValueError, "web"):
                shapes.plate("web", "iron", outside, 0, 2, holes=[shapes.rect(9, 0, 1, 1)])

    def test_joint_and_access(self):
        face = np.array([[(0, 0, 0), (4, 0, 0), (0, 4, 0)]], float)
        up = face + [0, 0, 2]
        a, b = shapes.tree(face), shapes.tree(up)
        for first, second, gap in ((a, b, 2), (b, a, -2)):
            self.assertEqual(shapes.probe(first, second, (1, 1, -1), (1, 1, 3)).gap, gap)
        self.assertIsNone(shapes.probe(a, b, (3, 3, -1), (3, 3, 3)))
        with self.assertRaises(ValueError):
            a.ray_cast((0, 0, 0), (0, 0, 0))
        with self.assertRaises(ValueError):
            shapes.tree(np.zeros((1, 3, 3)))
        self.assertFalse(a.overlap(b))
        self.assertFalse(a.overlap(a))
        crossing = np.array([[(1, 0, -1), (1, 2, 1), (1, 2, -1)]], float)
        hits = shapes.crossings({"arm": crossing, "base": face}, "play",
                                pairs=[("arm", "base")],
                                poses=[shapes.Frame(at=(0, 0, 4)), shapes.Frame()])
        self.assertEqual(list(hits), [(1, "arm", "base")])

    def test_rejected_cut_does_not_invalidate_other_queries(self):
        points = [(0, 0), (1, 0), (0, 1)]
        index = shapes.tree([[(0, 0, 0), (1, 0, 0), (0, 1, 0)]])
        for bad in ([0, 1, -1], [0, 1, 3], [0, 1, 1.2], [0, 1, 1]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                triangulate(points, [bad])
        _, faces, owners = triangulate(points, [np.arange(3)])
        self.assertEqual(len(faces), 1)
        self.assertEqual(owners, [[0]])
        self.assertEqual(index.ray_cast((0, 0, 1), (0, 0, -1))[3], 1)

    def test_interrupted_query_cannot_answer_the_next(self):
        def plate(z):
            return shapes.tree([[(0, 0, z), (10, 0, z), (0, 10, z)]])

        def distance(index):
            return index.ray_cast((1, 1, 5), (0, 0, -1))[3]

        near, far = plate(0), plate(-5)
        self.assertEqual((distance(near), distance(far)), (5, 10))
        # Stop after sending, before reading. The answer for near stays in the pipe.
        with patch.object(_geometry._session.process, "stdout") as pipe:
            pipe.readline.side_effect = KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                distance(near)
        for index in (far, near):
            with self.assertRaisesRegex(RuntimeError, "Build the index"):
                distance(index)
        self.assertEqual((distance(plate(-5)), distance(plate(0))), (10, 5))
