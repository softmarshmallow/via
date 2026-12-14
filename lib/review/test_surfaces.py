"""Public vectors for spec/static-review.md section 4."""

import unittest
from decimal import Decimal, localcontext
from fractions import Fraction

if not __package__:
    __package__ = "lib.review"

from . import surfaces as s


T = ((0, 0, 0), (120000, 0, 0), (0, 80000, 0))


def move(vertices=T, dx=0, dy=0, dz=0):
    return tuple((x + dx, y + dy, z + dz) for x, y, z in vertices)


class Surfaces(unittest.TestCase):
    def test_same_batch_partial_edit_and_revert(self):
        shelf = s.Face("shelf", "top/0", T, material="lime", batch="panel")
        cap = s.Face("cap", "top/0", move(dx=60000), material="umber", batch="panel")
        hit, = s.overlaps([shelf, cap])
        self.assertEqual((hit.first, hit.second, hit.reason), (cap.ref, shelf.ref, "coplanar"))
        self.assertEqual((hit.area_mm2, hit.separation_um, hit.uncertainty_um), (1200, 0, 0))
        self.assertEqual(set(hit.patch_um), {(60000, 0, 0), (120000, 0, 0), (60000, 40000, 0)})
        self.assertEqual(list(s.overlaps([shelf, s.Face("cap", "top/0", move(dx=120000))])), [])
        self.assertEqual(list(s.overlaps([cap, shelf])), [hit])

    def test_same_mesh_and_shared_diagonal(self):
        a = s.Face("wall", "0", T)
        b = s.Face("wall", "1", (T[1], (120000, 80000, 0), T[2]))
        self.assertFalse(list(s.overlaps([a, b])))
        hit, = s.overlaps([a, b, s.Face("wall", "2", T[::-1])])
        self.assertTrue(hit.opposed)
        self.assertEqual((hit.first, hit.second), (a.ref, ("wall", "2")))
        self.assertFalse(list(s.overlaps([a, s.Face("wall", "3", (T[0], T[1], (5, 7, 100)))])))

    def test_tiny_gap_and_input_resolution(self):
        a = s.Face("one", "f", T)
        b = s.Face("two", "f", move(dz=250))
        self.assertFalse(list(s.overlaps([a, b], near_um=249)))
        hit, = s.overlaps([a, b], near_um=250)
        self.assertEqual((hit.reason, hit.separation_um), ("near_parallel", 250))
        for z in (0, 1, 250):
            c = s.Face("rounded", "f", move(dz=z), uncertainty_um=500)
            hit, = s.overlaps([a, c])
            self.assertEqual((hit.reason, hit.uncertainty_um), ("unresolved", 500))
        with self.assertRaisesRegex(ValueError, "integer"):
            s.Face("float", "f", move(dz=0.1))

    def test_rigid_rotation_large_translation_and_inclined_plane(self):
        def rotate(vertices):
            return tuple((10**16+3*x//5, -10**16+y, 4*x//5) for x, y, z in vertices)
        a = s.Face("one", "f", rotate(T))
        b = s.Face("two", "f", move(rotate(T), dx=-200, dz=150))
        with localcontext() as ctx:
            ctx.prec = 3
            hit, = s.overlaps([a, b], near_um=250)
        self.assertEqual((hit.area_mm2, hit.separation_um), (4800, 250))
        self.assertEqual(set(hit.patch_um), set(a.vertices_um))
        self.assertFalse(list(s.overlaps([a, b], near_um=249)))

    def test_non_integral_boundary(self):
        a = s.Face("one", "f", ((0, 0, 0), (2, 0, 0), (0, 1, 0)))
        b = s.Face("two", "f", ((1, 0, 0), (3, 0, 0), (1, 2, 0)))
        hit, = s.overlaps([a, b])
        self.assertIn((1, Fraction(1, 2), 0), hit.patch_um)
        self.assertEqual(hit.area_mm2, Decimal("0.00000025"))

    def test_errors_name_the_face(self):
        with self.assertRaisesRegex(ValueError, "flange"):
            s.Face("flange", "end", (T[0], T[1], T[0]))
        a = s.Face("flange", "end", T)
        with self.assertRaisesRegex(ValueError, "flange"):
            list(s.overlaps([a, a]))
        with self.assertRaises(ValueError):
            list(s.overlaps([a], near_um=-1))


class DrawEvidence(unittest.TestCase):
    def test_culling_needs_evidence_on_both_sides(self):
        a = s.Face("wall", "0", T, material="lime")
        b = s.Face("wall", "1", T[::-1])
        hit, = s.overlaps([a, b])
        self.assertEqual(s.compatibility(hit, {a.ref: s.Draw("back")}), "unknown")
        for cull, result in (("back", "exclusive_sides"), ("none", "possible"),
                             ("front", "possible"), ("unknown", "unknown")):
            self.assertEqual(s.compatibility(hit, {a.ref: s.Draw("back"), b.ref: s.Draw(cull)}), result)
        self.assertEqual(s.compatibility(hit, dict.fromkeys((a.ref, b.ref), s.Draw("none"))), "possible")
        near, = s.overlaps([a, s.Face("wall", "1", move(T[::-1], dz=1))], near_um=1)
        self.assertEqual(s.compatibility(near, dict.fromkeys((a.ref, b.ref), s.Draw("back"))), "possible")

    def test_only_explicit_states_exclude(self):
        a, b = s.Face("a", "0", T), s.Face("b", "0", T)
        hit, = s.overlaps([a, b])
        draws = {a.ref: s.Draw(states={"close"}), b.ref: s.Draw(states={"far"})}
        self.assertEqual(s.compatibility(hit, draws), "exclusive_states")
        draws[b.ref] = s.Draw("back", {"close", "far"})
        self.assertEqual(s.compatibility(hit, draws), "unknown")
        draws[a.ref] = s.Draw("front")
        self.assertEqual(s.compatibility(hit, draws), "exclusive_sides")
        self.assertEqual(list(s.overlaps([a, b])), [hit])
        for bad in (set(), {""}, "close"):
            with self.assertRaises(ValueError):
                s.Draw(states=bad)
        with self.assertRaises(ValueError):
            s.Draw("both")

    def test_screen_blocks_one_eye(self):
        a, b = s.Face("a", "0", T), s.Face("b", "0", T)
        hit, = s.overlaps([a, b])
        blockers = [s.Face(k, "0", move(dz=z)) for k, z in (("z", 50000), ("c", 50000), ("d", 40000))]
        first = s.exposure(hit, (40000, 30000, 100000), [*blockers, a, b])
        self.assertEqual(first.blocker, ("c", "0"))
        self.assertEqual(first.sample_um, (40000, Fraction(80000, 3), 0))
        second = s.exposure(hit, (400000, 30000, 100000), reversed(blockers))
        self.assertIsNone(second.blocker)
        self.assertEqual(first.sample_um, second.sample_um)
        self.assertEqual(list(s.overlaps([b, a])), [hit])
        with self.assertRaises(ValueError):
            s.exposure(hit, (0, 0, 0.5), [])

    def test_part_adapter_preserves_declared_resolution_and_ignores_physics(self):
        from .geometry import Part
        tri = ((0, 0, 0), (120, 0, 0), (0, 80, 0))
        part = Part("rounded", (tri,), (tri,))
        face, = s.visual_faces(part, uncertainty_um=500)
        self.assertEqual((face.ref, face.vertices_um), (("rounded", "0"), T))
        hit, = s.overlaps([face, s.Face("exact", "0", T)])
        self.assertEqual(hit.reason, "unresolved")
        with self.assertRaises(TypeError):
            s.visual_faces(part)


class Oracle(unittest.TestCase):
    def test_all_pairs_against_strict_separating_axes(self):
        # Independent planar oracle. Every edge normal must see overlapping interiors.
        from random import Random
        rng = Random(763)
        faces = []
        while len(faces) < 70:
            z = rng.choice((0, 1, 4, 8))
            xyz = tuple((rng.randrange(24), rng.randrange(24), z) for _ in range(3))
            try:
                faces.append(s.Face("profile", str(len(faces)), xyz))
            except ValueError as exc:
                self.assertIn("zero area", str(exc))

        def intersects(a, b):
            if abs(a[0][2] - b[0][2]) > 3:
                return False
            for tri in (a, b):
                for (x, y, _), (u, v, _) in zip(tri, tri[1:] + tri[:1]):
                    intervals = []
                    for t in (a, b):
                        values = [(u-x)*j - (v-y)*i for i, j, _ in t]
                        intervals.append((min(values), max(values)))
                    (l, r), (p, q) = intervals
                    if r <= p or q <= l:
                        return False
            return True

        expected = {tuple(sorted((a.ref, b.ref))) for i, a in enumerate(faces)
                    for b in faces[:i] if intersects(a.vertices_um, b.vertices_um)}
        actual = list(s.overlaps(faces, near_um=3))
        self.assertEqual({(h.first, h.second) for h in actual}, expected)
        self.assertEqual(len(actual), len(expected))
        rng.shuffle(faces)
        self.assertEqual(list(s.overlaps(faces, near_um=3)), actual)

    def test_index_prunes_and_streams(self):
        stats = s.Stats()
        faces = [s.Face(str(i), "0", move(dx=i*200000)) for i in range(500)]
        self.assertEqual(list(s.overlaps(faces, stats=stats)), [])
        self.assertEqual((stats.faces, stats.candidates), (500, 0))
        dense = s.overlaps((s.Face(str(i), "0", T) for i in range(500)), stats=stats)
        next(dense)
        self.assertEqual((stats.candidates, stats.findings), (1, 1))

    def test_area_against_rectangle_products(self):
        from random import Random
        rng = Random(211)
        for index in range(90):
            x, y = rng.randrange(-120, 121), rng.randrange(-80, 81)
            z = index % 3

            def rectangle(name, u, v, h):
                a, b, c, d = ((i*1000, j*1000, h) for i, j in
                              ((u, v), (u+120, v), (u+120, v+80), (u, v+80)))
                return [s.Face(name, "1", (a, b, c)), s.Face(name, "2", (a, c, d))]

            pairs = list(s.overlaps(rectangle("a", 0, 0, 0) + rectangle("b", x, y, z), near_um=2))
            self.assertTrue(all(h.first[0] != h.second[0] and h.separation_um == z for h in pairs))
            total = 0
            for hit in pairs:
                polygon = hit.patch_um
                exact = abs(sum(p[0]*q[1] - p[1]*q[0] for p, q in
                                zip(polygon, polygon[1:] + polygon[:1]))) / 2_000_000
                self.assertLess(abs(Fraction(hit.area_mm2) - exact), Fraction(1, 10**35))
                total += exact
            self.assertEqual(total, (120 - abs(x)) * (80 - abs(y)))
