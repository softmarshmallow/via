"""Conformance checks for the interchangeable carved window inserts."""

import unittest
from collections import Counter
from itertools import pairwise

from garden import Mesh
from masonry.curve import solid_intervals
from ornament import check_clearance, make


class OrnamentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inserts = {}
        for variant in ("quatrefoil", "oculus"):
            mesh = Mesh()
            make(mesh, variant)
            cls.inserts[variant] = list(mesh.triangles_mm())

    def test_shared_envelope_and_integral_bearings(self):
        for variant, triangles in self.inserts.items():
            with self.subTest(variant=variant):
                x, y, z = zip(*(point for triangle in triangles for point in triangle))
                self.assertAlmostEqual(min(z), 0, places=3)
                self.assertAlmostEqual(max(z), 680, places=3)
                self.assertAlmostEqual(min(x), -max(x), places=3)
                self.assertGreaterEqual(max(x) - min(x), 780)
                self.assertLessEqual(max(x) - min(x), 810)
                self.assertLessEqual(max(y) - min(y), 360)

                for x, y in ((-90, -75), (-90, 75), (0, 0), (90, -75), (90, 75)):
                    spans = solid_intervals(triangles, (x, y))
                    self.assertEqual(spans[0][0], 0)
                    self.assertGreater(spans[0][1], 70)
                for x, y in ((-45, -65), (-45, 65), (0, 0), (45, -65), (45, 65)):
                    spans = solid_intervals(triangles, (x, y))
                    self.assertEqual(spans[-1][1], 680)
                    self.assertLess(spans[-1][0], 620)

    def test_pierced_silhouettes(self):
        for variant, triangles in self.inserts.items():
            with self.subTest(variant=variant):
                # Rotate the depth axis upward, preserving handedness for winding.
                through_depth = [
                    tuple((x, -z, y) for x, y, z in triangle) for triangle in triangles
                ]
                for x, z in ((0, 340), (-160, 340), (160, 340), (0, 180), (0, 500)):
                    self.assertEqual(solid_intervals(through_depth, (x, -z)), ())
                self.assertTrue(solid_intervals(through_depth, (360, -340)))
                diagonal = solid_intervals(through_depth, (150, -470))
                self.assertEqual(bool(diagonal), variant == "quatrefoil")

    def test_one_closed_oriented_surface(self):
        for variant, triangles in self.inserts.items():
            with self.subTest(variant=variant):
                edges = Counter()
                neighbours = {}
                for a, b, c in triangles:
                    u = tuple(q - p for p, q in zip(a, b))
                    v = tuple(q - p for p, q in zip(a, c))
                    self.assertTrue(
                        any(u[i] * v[j] != u[j] * v[i] for i, j in ((0, 1), (1, 2), (2, 0)))
                    )
                    for p, q in pairwise((a, b, c, a)):
                        edges[p, q] += 1
                        neighbours.setdefault(p, set()).add(q)

                self.assertTrue(
                    all(count == 1 and edges[q, p] == 1 for (p, q), count in edges.items())
                )
                unseen = set(neighbours)
                pending = [unseen.pop()]
                while pending:
                    adjacent = neighbours[pending.pop()] & unseen
                    unseen.difference_update(adjacent)
                    pending.extend(adjacent)
                self.assertFalse(unseen)
                self.assertEqual(len(neighbours) - len(edges) // 2 + len(triangles), 0)

    def test_clearance_checks_between_insert_vertices(self):
        insert = (((-100, 0, 40), (100, 0, 40), (0, 0, 20)),)
        foot = (((-100, 0, 0), (100, 0, 0), (0, 0, 10)),)
        crown = (((-100, 0, 60), (100, 0, 60), (0, 0, 50)),)
        self.assertEqual(check_clearance(insert, crown, foot), (10, 10))
        # The curved host dips into an insert edge between ornament vertices.
        crown = (((-100, 0, 60), (100, 0, 60), (10, 0, 39)),)
        with self.assertRaisesRegex(ValueError, "outer arch"):
            check_clearance(insert, crown, foot)


if __name__ == "__main__":
    unittest.main()
