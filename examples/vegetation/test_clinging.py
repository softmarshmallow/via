"""Source-only conformance tests for surface-clinging plants."""

import hashlib
import json
import math
import struct
import unittest
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

from vegetation.growth import Attachment, Axis, Box, Face, vine
from vegetation.growth.climbing import cling

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
FRONT = Face("front", (-1, 0, 0), X, Z, (1, 4))
SIDE = Face("return", (0, 0, 0), Y, Z, (1, 4))
ROOT = ("front", (0.97, 0.12))


EPS = 1e-7


def clearance(a, b, ra, rb, flat):
    """Minimum signed margin to solid y >= 0 (also x <= 0 after folding).

    The distance to this convex solid minus a linear radius is convex in t.
    Minimize on the entire segment, including the inside of each bend.
    """

    def margin(t):
        x, y, _ = (p + t * (q - p) for p, q in zip(a, b))
        return math.hypot(0 if flat else max(x, 0), min(y, 0)) - (ra + t * (rb - ra))

    low, high = 0.0, 1.0
    for _ in range(60):
        step = (high - low) / 3
        if margin(low + step) < margin(high - step):
            high -= step
        else:
            low += step
    return min(margin(0), margin(1), margin((low + high) / 2))


def hosts(plant):
    return {c.host_id for row in plant.contacts.values() for c in row if c}


class Clinging(unittest.TestCase):
    def check_structure(self, plant, faces, tip=0.15):
        by_id = {face.id: face for face in faces}
        self.assertIsInstance(plant.axes, tuple)
        axes = {a.id: a for a in plant.axes}
        self.assertEqual(len(axes), len(plant.axes))
        self.assertEqual(set(axes), set(plant.contacts))
        self.assertEqual(sum(a.parent is None for a in plant.axes), 1)
        for axis in plant.axes:
            self.assertIsInstance(axis, Axis)
            contacts = plant.contacts[axis.id]
            self.assertIsInstance(contacts, tuple)
            self.assertGreaterEqual(len(axis.points), 2)
            self.assertEqual(len(axis.points), len(contacts))
            self.assertEqual(len(axis.points), len(axis.radii))
            self.assertIsNotNone(contacts[0])
            if axis.parent is not None:
                self.assertIn(axis.points[0], axes[axis.parent].points)
                ancestor = axis
                for _ in axes:
                    if ancestor.parent is None:
                        break
                    ancestor = axes[ancestor.parent]
                else:
                    self.fail("cycle in branch ancestry")
            free = 0.0
            for i, (point, contact, radius) in enumerate(
                zip(axis.points, contacts, axis.radii)
            ):
                self.assertTrue(all(math.isfinite(x) for x in point))
                self.assertTrue(0 < radius <= 0.018 + EPS)
                if i:
                    self.assertGreater(math.dist(point, axis.points[i - 1]), 0)
                if contact is None:
                    free += math.dist(point, axis.points[i - 1])
                    continue
                self.assertEqual(free, 0, "free tip reattached across a gap")
                self.assertIsInstance(contact, Attachment)
                face = by_id[contact.host_id]
                self.assertEqual(contact.normal, face.normal)
                delta = tuple(a - b for a, b in zip(contact.point, face.origin))
                for direction, size in zip(
                    (face.u, face.v, face.normal), (*face.size, 0)
                ):
                    coord = sum(x * y for x, y in zip(direction, delta))
                    self.assertTrue(-EPS <= coord <= size + EPS)
                normal = contact.normal
                following = contacts[i + 1] if i + 1 < len(contacts) else None
                if following and following.normal != normal:
                    self.assertLess(math.dist(contact.point, following.point), EPS)
                    normal = tuple(a + b for a, b in zip(normal, following.normal))
                expected = tuple(x + radius * n for x, n in zip(contact.point, normal))
                self.assertLess(math.dist(point, expected), EPS)
            self.assertLessEqual(free, tip + EPS)

    def test_profile_opt_in(self):
        faces = [FRONT, SIDE]
        baseline = cling("ivy", faces, ROOT)
        self.assertEqual(baseline, cling("ivy", faces, ROOT, profile="standard"))
        self.assertTrue(
            all(
                r == 0.018
                for axis in baseline.axes
                for r, c in zip(axis.radii, baseline.contacts[axis.id])
                if c
            )
        )
        with self.assertRaisesRegex(ValueError, "profile"):
            cling("ivy", faces, ROOT, profile="unknown")

    def test_ivy_taper_and_secondary_joints(self):
        faces = [FRONT, SIDE]
        plant = cling("ivy", faces, ROOT, profile="ivy")
        self.check_structure(plant, faces)
        self.assertEqual(plant, cling("ivy", faces[::-1], ROOT, profile="ivy"))
        self.assertNotEqual(
            plant.axes, cling("ivy", faces, ROOT, profile="ivy", seed=42).axes
        )
        self.assertEqual(hosts(plant), {"front", "return"})
        axes = {a.id: a for a in plant.axes}
        self.assertLessEqual(len(axes), 26)
        self.assertTrue(any(a.parent and axes[a.parent].parent for a in plant.axes))
        self.assertEqual(axes["ivy"].radii[0], 0.018)
        for axis in plant.axes:
            contacts = plant.contacts[axis.id]
            if axis.parent:
                parent = axes[axis.parent]
                i = parent.points.index(axis.points[0])
                self.assertEqual(parent.radii[i], axis.radii[0])
                self.assertEqual(plant.contacts[parent.id][i], contacts[0])
                if parent.parent:
                    self.assertIsNone(axes[parent.parent].parent)
            supported = [r for r, c in zip(axis.radii, contacts) if c]
            if axis.parent is None:
                self.assertLess(supported[-1], supported[0])
            self.assertGreater(min(axis.radii), 0)
            for i, (ra, rb) in enumerate(pairwise(axis.radii)):
                self.assertLessEqual(rb, ra + EPS)
                a, b = axis.points[i : i + 2]
                self.assertGreaterEqual(clearance(a, b, ra, rb, flat=False), -EPS)
                c, d = contacts[i : i + 2]
                if c and d and c.host_id != d.host_id:
                    self.assertAlmostEqual(ra, rb)
                    self.assertLess(math.dist(c.point, d.point), EPS)

    def test_ivy_clearance_uses_local_radius(self):
        # Only a tapered stem can fit through the 23 mm gap above 1.7 m.
        screen = Box("screen", (-5, -1, 1.7), (5, -0.023, 3.7))
        root = ("front", (0.5, 0.12))
        for profile in ("standard", "ivy"):
            plant = cling(
                "ivy", [FRONT], root, guide=Z, profile=profile, blockers=[screen]
            )
            self.check_structure(plant, [FRONT])
            leader = plant.axes[0]
            height = max(
                p[2] for p, c in zip(leader.points, plant.contacts[leader.id]) if c
            )
            if profile == "ivy":
                self.assertGreater(height, 2.5)
            else:
                self.assertLess(height, screen.low[2])

    def test_ivy_curved_tip_stops_at_wire(self):
        plant = cling("ivy", [FRONT], ROOT, guide=X, profile="ivy")
        self.check_structure(plant, [FRONT])
        leader = plant.axes[0]
        self.assertGreaterEqual(plant.contacts[leader.id].count(None), 2)
        # No sample lies on the wire. The last span sweeps through it.
        x = (leader.points[-2][0] + leader.points[-1][0]) / 2
        wire = Box("wire", (x, -1, 0), (x + 0.00001, 1, 4))
        stopped = cling("ivy", [FRONT], ROOT, guide=X, profile="ivy", blockers=[wire])
        self.check_structure(stopped, [FRONT])
        self.assertTrue(stopped.axes)
        for axis in stopped.axes:
            for p, r in zip(axis.points, axis.radii):
                self.assertLessEqual(p[0] + r, x + EPS)

    def test_fold_wall(self):
        for tangent in (X, Y):
            far = Face("return", (0, 0, 0), tangent, Z, (1, 4))
            faces = [FRONT, far]
            plant = cling("ivy", faces, ROOT, seed=1)
            self.check_structure(plant, faces)
            self.assertEqual(hosts(plant), {"front", "return"})
            main = next(a for a in plant.axes if a.parent is None)
            self.assertAlmostEqual(main.radii[0], 0.018)
            self.assertEqual(plant.contacts[main.id][0].point, FRONT.point(ROOT[1]))
            self.assertTrue(
                any(
                    c and c.host_id == "return" and c.point[tangent.index(1)] > 0.05
                    for row in plant.contacts.values()
                    for c in row
                )
            )
            for axis in plant.axes:
                for args in zip(
                    axis.points, axis.points[1:], axis.radii, axis.radii[1:]
                ):
                    self.assertGreaterEqual(clearance(*args, flat=tangent == X), -EPS)

    def test_fold_near_end_of_step(self):
        # This route reaches the seam with less than a bend left in one step.
        for millimetres in range(860, 901, 5):
            root = ("front", (millimetres / 1000, 0.12))
            plant = cling("ivy", [FRONT, SIDE], root, guide=X)
            self.assertIn("return", hosts(plant), root)
        root = ("front", (0.88, 0.12))
        short = cling("ivy", [FRONT, SIDE], root, guide=X, length=0.14, free_tip=0)
        self.assertNotIn("return", hosts(short))
        for axis in short.axes:
            self.assertLessEqual(
                sum(math.dist(a, b) for a, b in pairwise(axis.points)), 0.14 + EPS
            )

    def test_subdivided_edge(self):
        near = Face("near", (0, 0, 0), Y, Z, (1, 1))
        high = Face("high", (0, 1, 4), (0, -1, 0), (0, 0, -1), (1, 3))
        for height, expected in ((0.12, "near"), (2.12, "high")):
            plant = cling(
                "ivy",
                [FRONT, near, high],
                ("front", (0.97, height)),
                guide=X,
                length=0.3,
            )
            self.assertEqual(hosts(plant), {"front", expected})

    def test_free_tip_sweeps_blockers(self):
        clear = cling("ivy", [FRONT], ROOT, guide=X)
        self.check_structure(clear, [FRONT])
        self.assertIsNone(clear.contacts[clear.axes[0].id][-1])
        fence = Box("wire", (0.04, -1, 0), (0.04001, 1, 4))
        blocked = cling("ivy", [FRONT], ROOT, guide=X, blockers=[fence])
        self.check_structure(blocked, [FRONT])
        for axis in blocked.axes:
            for p, r in zip(axis.points, axis.radii):
                self.assertLessEqual(p[0] + r, 0.04 + EPS)

    def test_stopped_specimen(self):
        lid = Box("lid", (-1, -1, 0.14), (1, 1, 0.15))
        plant = cling("ivy", [FRONT], ("front", (0.5, 0.12)), guide=Z, blockers=[lid])
        self.assertEqual(plant.axes, ())
        self.assertEqual(plant.contacts, {})

    def test_overlapping_supports(self):
        for x in (-1, -0.5):
            extra = Face("duplicate", (x, 0, 0), X, Z, (1, 4))
            with self.assertRaises(ValueError):
                cling("ivy", [FRONT, extra], ROOT)

    def test_rebuild_and_seed(self):
        plant = cling("ivy", [FRONT, SIDE], ROOT)
        self.assertTrue(any(axis.parent is not None for axis in plant.axes))
        self.assertEqual(plant, cling("ivy", [SIDE, FRONT], ROOT))
        self.assertEqual(plant, cling("ivy", [FRONT, SIDE], ROOT))
        self.assertNotEqual(plant.axes, cling("ivy", [FRONT, SIDE], ROOT, seed=42).axes)

    def test_rotated_translated_wall(self):
        def place(p):
            return (4 - p[1], 2 + p[0], 1 + p[2])

        faces = [
            Face("front", place(FRONT.origin), Y, Z, FRONT.size),
            Face("return", place(SIDE.origin), (-1, 0, 0), Z, SIDE.size),
        ]
        base = cling("ivy", [FRONT, SIDE], ROOT, guide=X)
        moved = cling("ivy", faces, ROOT, guide=Y)
        self.check_structure(moved, faces)
        self.assertEqual(hosts(moved), {"front", "return"})
        self.assertEqual([a.id for a in base.axes], [a.id for a in moved.axes])
        for a, b in zip(base.axes, moved.axes):
            self.assertEqual(len(a.points), len(b.points))
            for p, q in zip(a.points, b.points):
                self.assertLess(math.dist(place(p), q), EPS)

    def test_gap_point_contact_and_near_plate(self):
        for origin in ((0.002, 0, 0), (0, 0, 4), (0, 0.003, 0)):
            far = Face("far", origin, X, Z, (1, 4))
            faces = [FRONT, far]
            plant = cling("ivy", faces, ROOT, guide=X, free_tip=0.06)
            self.check_structure(plant, faces, tip=0.06)
            self.assertEqual(hosts(plant), {"front"})
            with self.assertRaisesRegex(ValueError, r"ivy.*far.*local XYZ \(.*\) m"):
                cling("ivy", faces, ROOT, guide=X, required_face="far")

    def test_window(self):
        # Leave the centre cell out. Every remaining shared edge is full.
        faces = [
            Face(f"tile{x}{z}", (x, 0, z), X, Z, (1, 1))
            for x in range(3)
            for z in range(3)
            if (x, z) != (1, 1)
        ]
        plant = cling("ivy", faces, ("tile10", (0.5, 0.8)), guide=Z, free_tip=0)
        self.check_structure(plant, faces, tip=0)
        for row in plant.contacts.values():
            for a, b in pairwise(row):
                for index in (0, 2):
                    lo, hi = sorted((a.point[index], b.point[index]))
                    if hi <= 1 + EPS or lo >= 2 - EPS:
                        break
                else:
                    self.fail("supported segment cuts through the window")

    def test_thin_blocker_and_tied_order(self):
        boxes = [Box(name, (-5, -1, 0.511), (5, 1, 0.51101)) for name in ("a", "b")]
        root = ("front", (0.5, 0.12))
        plant = cling("ivy", [FRONT], root, blockers=boxes, guide=Z)
        self.check_structure(plant, [FRONT])
        self.assertEqual(
            plant, cling("ivy", [FRONT], root, blockers=boxes[::-1], guide=Z)
        )
        for axis in plant.axes:
            for p, r in zip(axis.points, axis.radii):
                self.assertLessEqual(p[2] + r, 0.511 + EPS)

    def test_facing_slab_blocks_between_samples(self):
        slab = Face("soffit", (-1.1, -0.005, 0.513), X, (0, -1, 0), (1.2, 0.5))
        faces = [FRONT, slab]
        plant = cling("ivy", faces, ("front", (0.5, 0.12)), guide=Z)
        self.check_structure(plant, faces)
        self.assertEqual(hosts(plant), {"front"})
        for axis in plant.axes:
            for p, r in zip(axis.points, axis.radii):
                self.assertLessEqual(p[2] + r, 0.513 + EPS)

    def test_required_face_and_blocked_root(self):
        plant = cling("ivy", [FRONT, SIDE], ROOT, required_face="return")
        self.assertIn("return", hosts(plant))
        buried = Box("stone", (-0.1, -0.1, 0), (0.1, 0.1, 0.2))
        with self.assertRaisesRegex(ValueError, "ivy.*front"):
            cling("ivy", [FRONT], ROOT, blockers=[buried])

    def test_invalid_roots_and_supports(self):
        for root in (
            ("lost", (0, 0)),
            ("front", (-0.001, 0)),
            ("front", (0, math.nan)),
        ):
            with self.assertRaisesRegex(ValueError, f"ivy.*{root[0]}"):
                cling("ivy", [FRONT], root)
        third = Face("third", (0, 0, 0), X, Z, (1, 4))
        for faces in ([FRONT, FRONT], [FRONT, SIDE, third]):
            with self.assertRaises(ValueError):
                cling("ivy", faces, ROOT)
        for options in (
            {"radius": -1},
            {"length": math.inf},
            {"free_tip": -1},
            {"guide": (math.nan, 0, 1)},
        ):
            with self.assertRaises(ValueError):
                cling("ivy", [FRONT], ROOT, **options)

    def test_guided_vine_unchanged(self):
        axis, contacts = vine("old", FRONT, [(0.5, 0), (0.5, 1)], free_tip=0)
        self.assertEqual(
            axis,
            Axis("old", None, ((-0.5, -0.025, 0), (-0.5, -0.025, 1)), (0.025, 0.025)),
        )
        self.assertEqual(
            contacts,
            tuple(Attachment("front", (-0.5, 0, z), (0, -1, 0)) for z in (0, 1)),
        )


class BakedWall(unittest.TestCase):
    def test_corner_appearance_preserves_growth(self):
        from climbing_wall.bake import bake
        from verify_geometry import _triangles

        def compare(a, b):
            self.assertEqual(a["axes"], b["axes"])
            self.assertEqual(a["contacts"], b["contacts"])
            left, right = a["metrics"], b["metrics"]
            self.assertEqual(left["models"]["wood"], right["models"]["wood"])
            self.assertNotEqual(
                left["models"]["foliage"]["sha256"],
                right["models"]["foliage"]["sha256"],
            )
            # Keep the density comparison fair while allowing for whole
            # leaves discarded near a wall or the ground.
            self.assertAlmostEqual(
                left["leaves"], right["leaves"], delta=0.1 * left["leaves"]
            )

        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "corner"
            baseline = bake(folder, "corner", stage="baseline")
            compare(baseline, bake(folder, "corner", stage="foliage"))
            branched = bake(folder, "corner", stage="branched")
            self.assertIsNone(branched["leaf_finish"])
            final = bake(folder, "corner", leaf_finish="matte")
            compare(branched, final)
            positions, _, _ = _triangles(folder / "foliage.glb")
            for options, finish in (
                ({}, "tintable"),
                ({"autumn": True}, "tintable"),
                ({"leaf_surface": True}, "legacy-tissue"),
            ):
                with self.subTest(**options):
                    alternate = bake(folder, "corner", **options)
                    self.assertEqual(alternate["leaf_finish"], finish)
                    compare(final, alternate)
                    emitted, _, _ = _triangles(folder / "foliage.glb")
                    self.assertTrue(emitted == positions, "Appearance moved foliage")

    def test_submillimetre_tip_cannot_cross_a_solid(self):
        from climbing_wall.verify import margin

        slab = Box("slab", (-1, -1, -0.004), (1, 1, 0.004))
        gap = margin((0, 0, -0.01), (0, 0, 0.01), 0.0006, 0.0002, slab)
        self.assertAlmostEqual(gap, -0.0044)

    def test_rejects_wrong_secondary_parent(self):
        from climbing_wall.bake import bake
        from climbing_wall.verify import verify_variant

        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "removed"
            bake(folder, "removed", stage="branched")
            self.assertGreater(verify_variant(folder)["secondary_shoots"], 0)
            path = folder / "geometry.json"
            data = json.loads(path.read_text())
            shoot = next(a for a in data["axes"] if a["parent"] not in (None, "ivy"))
            shoot["parent"] = "ivy"
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "'disconnected': 1"):
                verify_variant(folder)

    def test_rejects_blade_and_petiole_crossing_opening(self):
        from climbing_wall.bake import bake
        from climbing_wall.verify import verify_variant

        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "window"
            bake(folder, "window", leaf_surface=True)
            verify_variant(folder)
            model = folder / "foliage.glb"
            raw = bytearray(model.read_bytes())
            end = 20 + struct.unpack_from("<I", raw, 12)[0]
            doc = json.loads(raw[20:end])
            # One triangle per material. All vertices clear the opening,
            # but both interiors cross it. Coordinates here are glTF Y-up.
            for double_sided in (False, True):
                primitive = next(
                    p
                    for p in doc["meshes"][0]["primitives"]
                    if doc["materials"][p["material"]]["doubleSided"] == double_sided
                )
                accessor = doc["accessors"][primitive["attributes"]["POSITION"]]
                view = doc["bufferViews"][accessor["bufferView"]]
                offset = (
                    end + 8 + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
                )
                struct.pack_into(
                    "<9f", raw, offset, 0.4, 1.4, 0.05, 1.55, 1.4, 0.05, 1, 2.6, 0.05
                )
            model.write_bytes(raw)
            path = folder / "geometry.json"
            data = json.loads(path.read_text())
            data["metrics"]["models"]["foliage"]["sha256"] = hashlib.sha256(
                raw
            ).hexdigest()
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "'foliage_forbidden_triangles': 2"):
                verify_variant(folder)

    def test_rejects_displaced_contact_with_unchanged_wood(self):
        from climbing_wall.bake import bake
        from climbing_wall.verify import verify_variant

        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "corner"
            bake(folder, "corner")
            self.assertEqual(verify_variant(folder)["leader"], ["front", "return"])
            path = folder / "geometry.json"
            data = json.loads(path.read_text())
            data["contacts"]["ivy"][1]["point"][2] += 0.01
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "contact error"):
                verify_variant(folder)
