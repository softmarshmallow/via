"""Challenge 118. These vectors run against the same interfaces in source and wheel."""

import os
import sys
import unittest
from dataclasses import replace
from fractions import Fraction

if not sys.flags.isolated and os.getenv("VIA_TEST_SOURCE"):
    from lib.masonry import boundary as m
    from lib.review import surfaces as s
else:
    import via

    m = via.library("masonry.boundary")
    s = via.library("review.surfaces")

import study as demo


def owners(build):
    return {frozenset(hit["owners"]) for hit in demo.trace(s, build)}


def snapshot(rows):
    # Deliberately separate arrays to reproduce the stale-table regression.
    return [r.face for r in rows], {r.face.ref: r.origin for r in rows}


class Origins(unittest.TestCase):
    leaf = ("middle", "leaf", "front")
    plate = ("middle", "plate", "front")
    conflict = frozenset([frozenset((leaf, plate))])

    def test_same_refs_wrong_build(self):
        parts = demo.hatches(m)
        key, x, (front, lip, plate) = parts[1]
        _, old_table = snapshot(demo.emit(s, parts))
        parts[1] = key, x, (lip, front, plate)
        rows = demo.emit(s, parts)
        new_faces, new_table = snapshot(rows)
        self.assertEqual(new_table.keys(), old_table.keys())
        self.assertNotEqual(new_table, old_table)
        self.assertEqual(owners(rows), self.conflict)
        hits = list(s.overlaps(new_faces))
        self.assertEqual(sum(h.area_mm2 for h in hits), 6000)
        self.assertTrue(any(old_table[h.first] == ("middle", "leaf", "lip") for h in hits))
        with self.assertRaisesRegex(TypeError, "origin"):
            demo.trace(s, (new_faces, old_table))

    def test_rename_identical_geometry(self):
        parts = demo.hatches(m)
        key, x, (front, lip, plate) = parts[1]
        old_faces, old_table = snapshot(demo.emit(s, parts))
        renamed = replace(
            plate, member="badge", panels=tuple(replace(p, owner="badge") for p in plate.panels)
        )
        parts[1] = key, x, (front, lip, renamed)
        rows = demo.emit(s, parts)
        new_faces, new_table = snapshot(rows)
        self.assertEqual(new_faces, old_faces)
        self.assertEqual(owners(rows), {frozenset((self.leaf, ("middle", "badge", "front")))})
        self.assertIn(("middle", "badge", "front"), new_table.values())
        with self.assertRaisesRegex(TypeError, "origin"):
            demo.trace(s, (new_faces, old_table))

    def test_reorder_filter_and_regroup(self):
        parts = demo.hatches(m)
        self.assertIs(parts[0][2][0].panels[0], parts[2][2][0].panels[0])
        merged = demo.emit(s, parts)
        split = demo.emit(s, reversed(parts), merged=False)
        self.assertEqual(owners(merged), self.conflict)
        self.assertEqual(owners(split), self.conflict)
        faces, table = snapshot(merged)
        self.assertEqual(set(table), {f.ref for f in faces})
        self.assertNotIn(("west", "plate", "front"), table.values())
        self.assertIn(("west", "leaf", "lip"), table.values())
        self.assertEqual(len({f.batch for f in faces}), 1)
        self.assertEqual(len({f.batch for f in snapshot(split)[0]}), 2)
        self.assertEqual(list(s.overlaps(faces)), list(s.overlaps(reversed(snapshot(split)[0]))))
        self.assertEqual(demo.trace(s, merged), demo.trace(s, split))
        self.assertEqual(
            owners(demo.emit(s, parts, include_hidden=True)),
            {
                frozenset(((i, "leaf", "front"), (i, "plate", "front")))
                for i in ("west", "middle", "east")
            },
        )

    def test_topology_refit_and_undo(self):
        def build(**options):
            return demo.emit(s, demo.hatches(m, **options))

        before = build()
        edited = build(divide=True)
        fixed = build(divide=True, fit=True)
        for pair, count in ((before, 3), (edited, 4)):
            hits = list(s.overlaps(r.face for r in pair))
            self.assertEqual(len(hits), count)
            self.assertEqual(sum(h.area_mm2 for h in hits), 6000)
        for pair in (before, edited, fixed):
            self.assertEqual(len(demo.trace(s, pair)), len(list(s.overlaps(r.face for r in pair))))
        self.assertEqual(owners(edited), self.conflict)
        self.assertFalse(owners(fixed))
        self.assertEqual({r.origin for r in before}, {r.origin for r in fixed})

        def plate_ids(pair):
            return {r.face.ref for r in pair if r.origin == self.plate}

        self.assertTrue(plate_ids(before).isdisjoint(plate_ids(edited)))
        for other in (edited, fixed):
            self.assertEqual(
                [r for r in before if r.face.source != "middle"],
                [r for r in other if r.face.source != "middle"],
            )
        self.assertEqual(build(divide=True), edited)
        self.assertEqual(build(), before)

    def test_no_ambiguous_origins(self):
        west, middle, east = demo.hatches(m)
        _key, x, skins = west
        for broken in (
            west,
            ("", x, skins),
            ("other", x, skins + (skins[-1],)),
            ("other", x, (replace(skins[0], member=" "),)),
            ("other", x, (replace(skins[0], surface=""),)),
        ):
            with self.subTest(broken=broken[0]), self.assertRaises(ValueError):
                demo.emit(s, [west, broken])
        a = demo.emit(s, [middle])
        with self.assertRaisesRegex(TypeError, "origin"):
            demo.trace(s, (a[0].face,))
        with self.assertRaisesRegex(ValueError, "origin"):
            demo.trace(s, (*a, a[0]))
        twin = demo.emit(s, [west, (east[0], x, east[2])])
        self.assertIn(
            frozenset((("west", "leaf", "front"), ("east", "leaf", "front"))), owners(twin)
        )


class Frames(unittest.TestCase):
    def test_rounding_even_when_parallelism_survives(self):
        a, b = demo.slopes(s)
        pose = demo.Pose(12, 5, 13)
        b = replace(b, vertices_um=a.vertices_um)
        r = demo.measure(s, (a, b), (pose, pose))
        self.assertEqual(r["model"][0].reason, "coplanar")
        self.assertEqual(r["world"][0].reason, "unresolved")
        self.assertEqual(r["world"][0].uncertainty_um, 2)
        self.assertTrue(r["limit"])

    def test_runnable_report(self):
        report = demo.report(s, m)
        panels = report["hatches"]
        self.assertEqual(panels["original"], panels["restored"])
        self.assertEqual(panels["divided"], panels["undo_fit"])
        self.assertEqual(panels["fitted"], [])
        turned = report["slopes"]["oblique"]
        self.assertTrue(turned["limit"])
        self.assertEqual(turned["world"], [])
        self.assertEqual(turned["model"][0]["area_mm2"], "7000")
        self.assertEqual(report["slopes"]["relative"]["world"][0]["separation_um"], "250")
        self.assertIsNone(report["slopes"]["relative"]["model"])
        self.assertEqual(report["joint"]["raw"]["area_mm2"], "4800")
        self.assertEqual(report["joint"]["joined"]["pairs"], 0)

    def check_pair(self, poses, **kwargs):
        return demo.measure(s, demo.slopes(s, **kwargs), poses, near_um=9000)

    def test_exact_translation_and_turn(self):
        for pose in (demo.Pose(), demo.Pose(shift=(9712345, -5821007, 33)), demo.Pose(0, 1, 1)):
            r = self.check_pair((pose, pose))
            self.assertEqual(r["model"][0].area_mm2, 7000)
            self.assertEqual(r["world"][0].area_mm2, 7000)
            self.assertFalse(r["rounded"])
            self.assertEqual(r["model"][0].first, r["world"][0].first)
            if pose.shift[0]:
                self.assertNotEqual(r["model"][0].patch_um, r["world"][0].patch_um)

    def test_lost_parallelism(self):
        pose = demo.Pose(12, 5, 13, (395001, -480607, 19))
        r = self.check_pair((pose, pose))
        (hit,) = r["model"]
        self.assertEqual(hit.reason, "coplanar")
        self.assertEqual(hit.area_mm2, 7000)
        self.assertEqual(r["rounded"], [hit.first, hit.second])
        self.assertEqual(r["world"], [])
        self.assertIn("round", r["limit"])
        self.assertEqual([f.ref for f in r["placed"]], r["rounded"])
        self.assertEqual(len(r["witness_um"]), 1)
        self.assertEqual(
            r["witness_um"][0][0],
            (395001 + Fraction(380000, 13), -480607 + Fraction(440000, 13), 30019),
        )
        self.assertFalse(
            list(s.overlaps([replace(f, uncertainty_um=0) for f in r["placed"]], near_um=9000))
        )
        (near,) = self.check_pair((pose, pose), gap=True)["model"]
        self.assertEqual((near.reason, near.separation_um), ("near_parallel", 250))

    def test_distinct_transforms_are_mandatory(self):
        a = demo.Pose()
        b = demo.Pose(shift=(-150, 0, 200))
        r = self.check_pair((a, b))
        self.assertIsNone(r["model"])
        self.assertEqual(r["world"][0].separation_um, 250)
        for pose in (demo.Pose(shift=(900000, 0, 0)), demo.Pose(12, 5, 13)):
            result = self.check_pair((a, pose))
            self.assertIsNone(result["model"])
            self.assertTrue(result["limit"])
            self.assertFalse(result["world"])
        with self.assertRaisesRegex(ValueError, "placement"):
            self.check_pair((None, None))
        with self.assertRaises(ValueError):
            demo.Pose(1, 1, 1)
        with self.assertRaisesRegex(ValueError, "precision"):
            demo.measure(s, [replace(f, uncertainty_um=1) for f in demo.slopes(s)], (a, a))

    def test_actual_fold_and_edge(self):
        for case in ("fold", "edge"):
            for pose in (demo.Pose(), demo.Pose(12, 5, 13)):
                r = self.check_pair((pose, pose), **{case: True})
                self.assertEqual(r["model"], [])
                self.assertEqual(r["world"], [])


class Joint(unittest.TestCase):
    def test_connections_are_explicit(self):
        raw = demo.assembly(s, m, connected=False)
        self.assertTrue(list(s.overlaps(raw)))
        fixed = demo.assembly(s, m, connected=True)
        broken = demo.assembly(s, m, connected=False, start=753000)
        self.assertEqual(len(raw), len(broken))
        self.assertFalse(list(s.overlaps(broken)))
        with self.assertRaisesRegex(ValueError, "station"):
            demo.assembly(s, m, connected=True, start=753000)

        def free(faces):
            return [f for f in faces if f.face.startswith("outer/")]

        self.assertEqual(len(free(raw)), 16)
        self.assertEqual(free(fixed), free(raw))
        self.assertEqual(free(broken), free(raw))
        self.assertFalse(list(s.overlaps(fixed)))
        self.assertEqual(fixed, demo.assembly(s, m, connected=True))
        for active in ({"left"}, {"right"}, set()):
            frames = demo.assembly(s, m, connected=True, active=active)
            self.assertEqual(frames, [f for f in raw if f.source in active])

    def test_declared_joint_undo_and_coverage(self):
        before = demo.section(m, repair=False)
        self.assertEqual(sum(h.area_mm2 for h in s.overlaps(demo.joint_faces(s, before))), 4800)
        for left, right in ((140000, 80000), (152000, 80000), (140000, 64000)):
            panels = demo.section(m, left=left, right=right)
            self.assertFalse(list(s.overlaps(demo.joint_faces(s, panels))))
            area = {}
            for p in panels:
                x, y, u, v = p.bounds_um
                self.assertFalse(x < 116000 and u > 96000 and y < 80000 and v > 20000)
                area[p.owner] = area.get(p.owner, 0) + (u - x) * (v - y)
            self.assertEqual(
                area,
                {
                    "left": right * 100000,
                    "right": (230000 - left) * 100000,
                    "joint": (left - right) * 100000 - 20000 * 60000,
                },
            )
        self.assertEqual(demo.section(m, repair=False), before)
        self.assertEqual(demo.section(m), demo.section(m, left=140000, right=80000))

    def test_free_end_break_and_states(self):
        both = demo.section(m, repair=False)
        self.assertEqual(demo.section(m, connected=False), both)
        for side in ("left", "right"):
            free = demo.section(m, active={side})
            self.assertEqual(free, tuple(p for p in both if p.owner == side))
        self.assertEqual(demo.section(m, active=set()), ())
        with self.assertRaises(ValueError):
            demo.section(m, left=105000)
        with self.assertRaises(ValueError):
            demo.section(m, active={"other"})
        faces = demo.joint_faces(s, both)
        hit = next(s.overlaps(faces))
        draws = {f.ref: s.Draw("none", {f.source}) for f in faces}
        self.assertEqual(s.compatibility(hit, draws), "exclusive_states")
        self.assertNotEqual(s.compatibility(hit, {}), "exclusive_states")
        self.assertTrue(list(s.overlaps(faces)))


if __name__ == "__main__":
    unittest.main()
