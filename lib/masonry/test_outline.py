"""Public cut outline and face triangulation vectors."""

import unittest
from collections import Counter
from itertools import pairwise

# Discovery rooted at lib/masonry imports this file as a top-level module.
if not __package__:
    __package__ = "lib.masonry"

from .curve import Arch, cut_opening, cut_outlines, triangulate_face
from .test_profile import area, box


class OutlineTests(unittest.TestCase):
    def test_arch_shoulder_is_one_stone_with_the_profile_corner(self):
        stock = box(1537, 4065.012, 1863, 4238.635)
        opening = Arch(2550, 1040, 2960, 1360).opening(1040, 185)
        pieces = cut_opening(stock, opening)
        self.assertEqual(len(pieces), 5)
        (outline,) = cut_outlines(stock, [opening])
        self.assertEqual(
            outline,
            (
                (1537, 4065.012),
                (1776.775, 4065.012),
                (1842.128, 4135.338),
                (1863, 4151.59),
                (1863, 4238.635),
                (1537, 4238.635),
            ),
        )
        self.assertAlmostEqual(area(outline), sum(map(area, pieces)), delta=0.1)

    def test_no_cut_and_tangential_contact(self):
        stock = box(0, 0, 10, 10)
        for openings in (
            (),
            (box(20, 20, 30, 30),),
            (box(10, 3, 15, 7),),
            (box(10, 10, 15, 15),),
        ):
            with self.subTest(openings=openings):
                self.assertEqual(cut_outlines(stock, openings), (stock,))
        self.assertEqual(
            cut_outlines(((0, 0), (4, 0), (0, 4)), [((4, 0), (4, 4), (0, 4))]),
            (((0, 0), (4, 0), (0, 4)),),
        )
        self.assertEqual(cut_outlines(stock, [stock]), ())
        self.assertEqual(cut_outlines(stock, [box(-1, -1, 11, 11)]), ())

    def test_stock_and_opening_collinear_vertices_are_removed(self):
        self.assertEqual(
            cut_outlines(
                ((0, 0), (3, 0), (10, 0), (10, 10), (0, 10)),
                [((7, -1), (10, -1), (10, 5), (10, 11), (7, 11), (7, 5))],
            ),
            (box(0, 0, 7, 10),),
        )

    def test_split_and_point_contacts(self):
        stock = box(0, 0, 10, 10)
        self.assertEqual(
            cut_outlines(stock, [box(5, -1, 7, 11)]),
            (box(0, 0, 5, 10), box(7, 0, 10, 10)),
        )
        self.assertEqual(
            cut_outlines(stock, [box(6, 6, 11, 11), box(-1, -1, 6, 6)]),
            (box(0, 6, 6, 10), box(6, 0, 10, 6)),
        )

    def test_partial_edges_do_not_leave_partition_vertices(self):
        stock = box(0, 0, 10, 10)
        opening = box(5, -1, 7, 3)
        self.assertEqual(
            cut_outlines(stock, [opening]),
            (((0, 0), (5, 0), (5, 3), (7, 3), (7, 0), (10, 0), (10, 10), (0, 10)),),
        )

    def test_multiple_openings_remove_their_union_in_either_order(self):
        stock = box(0, 0, 10, 10)
        first = box(5, -1, 7, 3)
        second = box(6, 2, 10, 5)
        expected = (
            ((0, 0), (5, 0), (5, 3), (6, 3), (6, 5), (10, 5), (10, 10), (0, 10)),
            box(7, 0, 10, 2),
        )
        self.assertEqual(cut_outlines(stock, [first, second]), expected)
        self.assertEqual(cut_outlines(stock, [second, first]), expected)
        self.assertEqual(
            cut_outlines(stock, [first, first]), cut_outlines(stock, [first])
        )
        self.assertEqual(
            cut_outlines(stock, [box(-1, 0, 5, 10), box(5, 0, 11, 10)]), ()
        )

    def test_enclosed_and_point_touching_holes_are_reported(self):
        stock = box(0, 0, 10, 10)
        hole = box(2, 2, 8, 8)
        with self.assertRaisesRegex(ValueError, "hole"):
            cut_outlines(stock, [hole])
        with self.assertRaisesRegex(ValueError, "hole"):
            cut_outlines(stock, [((5, 0), (7, 2), (5, 4), (3, 2))])
        self.assertEqual(
            cut_outlines(stock, [hole, box(2, -1, 8, 3)]),
            cut_outlines(stock, [box(2, -1, 8, 8)]),
        )

    def test_sub_lattice_remnant_collapses(self):
        stock = box(0, 0, 0.002, 0.002)
        opening = ((0, -0.001), (0.003, -0.001), (0.003, 0.007), (0.001, 0.007))
        self.assertEqual(cut_outlines(stock, [opening]), ())

    def test_cut_validates_stock_and_all_openings(self):
        stock = box(0, 0, 10, 10)
        with self.assertRaisesRegex(ValueError, "stock.*convex counterclockwise"):
            cut_outlines(stock[::-1], [])
        with self.assertRaisesRegex(ValueError, "opening 2.*convex counterclockwise"):
            cut_outlines(stock, [stock, stock[::-1]])
        with self.assertRaisesRegex(ValueError, "sequence of opening polygons"):
            cut_outlines(stock, None)


class TriangulationTests(unittest.TestCase):
    def test_concave_cap_keeps_every_side_and_collinear_vertex_in_both_windings(self):
        face = (
            (0, 0),
            (5, 0),
            (10, 0),
            (10, 10),
            (7, 10),
            (7, 3),
            (3, 3),
            (3, 10),
            (0, 10),
        )
        for polygon in (face, face[::-1]):
            with self.subTest(polygon=polygon):
                triangles = triangulate_face(polygon)
                self.assertEqual(len(triangles), len(face) - 2)
                self.assertTrue(all(area(triangle) > 0 for triangle in triangles))
                self.assertEqual(sum(map(area, triangles)), area(face))
                uses = Counter(
                    tuple(sorted(edge))
                    for triangle in triangles
                    for edge in pairwise(triangle + triangle[:1])
                )
                self.assertEqual(
                    {edge for edge, count in uses.items() if count == 1},
                    {tuple(sorted(edge)) for edge in pairwise(face + face[:1])},
                )
                self.assertTrue(all(count <= 2 for count in uses.values()))

    def test_triangle_winding_and_lattice_precision(self):
        self.assertEqual(
            triangulate_face(((1.2345, 0), (0, 0), (0, 1.2355))),
            (((0, 1.236), (0, 0), (1.234, 0)),),
        )

    def test_invalid_faces_are_reported(self):
        for face in (
            ((0, 0), (2, 2), (0, 2), (2, 0)),
            ((0, 0), (2, 0), (1, 0), (1, 2)),
            ((0, 0), (0.0001, 0), (0, 1)),
            ((0, 0), (1, 1), (2, 2)),
            ((0, 0), (0, 1), (float("inf"), 0)),
        ):
            with self.subTest(face=face), self.assertRaisesRegex(ValueError, "face"):
                triangulate_face(face)


if __name__ == "__main__":
    unittest.main()
