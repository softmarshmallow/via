"""Probe the crest, gate and tracery using the same triangles the pack exports."""

import json
import struct
import tempfile
import tomllib
import unittest
from collections import Counter
from itertools import pairwise
from pathlib import Path
from unittest.mock import patch

import stonework
from garden import Mesh, ground, pack_text, world_text
from masonry.curve import solid_intervals
from stonework import build


def crosses_wall(x, z, triangles):
    """Return whether the north-going ray intersects the main wall's slab."""
    for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in triangles:
        if not min(ax, bx, cx) <= x <= max(ax, bx, cx):
            continue
        if not min(az, bz, cz) <= z <= max(az, bz, cz):
            continue
        abx, abz = bx - ax, bz - az
        acx, acz = cx - ax, cz - az
        determinant = abx * acz - abz * acx
        if abs(determinant) < 1e-10:
            continue
        u = ((x - ax) * acz - (z - az) * acx) / determinant
        v = (abx * (z - az) - abz * (x - ax)) / determinant
        if min(u, v, 1 - u - v) >= -1e-8:
            y = ay + u * (by - ay) + v * (cy - ay)
            if 1.4 <= y <= 2.6:
                return True
    return False


def triangles_for(mesh):
    return [
        tuple((x / 1000, y / 1000, z / 1000) for x, y, z in triangle) for triangle in mesh.triangles_mm()
    ]



def vertical_spans(triangles, x_mm, y_mm=2000):
    crossing = (
        triangle
        for triangle in triangles
        if min(p[0] for p in triangle) <= x_mm <= max(p[0] for p in triangle)
        and min(p[1] for p in triangle) <= y_mm <= max(p[1] for p in triangle)
    )
    return solid_intervals(crossing, at=(x_mm, y_mm))


class GardenGeometryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mesh = Mesh()
        cls.bearing = build(mesh, ground)
        cls.triangles = triangles_for(mesh)
        cls.world_triangles = tuple(mesh.triangles_mm())

    def test_default_window_shoulders_have_no_floating_course(self):
        # The old shoulder left 194 mm of air under the stone at these three stations.
        for x_mm in (-766.5, -730, -690):
            for y_mm in (1900, 2000, 2100):
                with self.subTest(x_mm=x_mm, y_mm=y_mm):
                    spans = vertical_spans(self.world_triangles, x_mm, y_mm)
                    self.assertTrue(any(3980 < hi for _, hi in spans), "lost the stone shoulder")
                    for (_, lower_top), (upper_base, _) in zip(spans, spans[1:]):
                        if 4200 <= upper_base <= 4400:
                            self.assertLessEqual(upper_base - lower_top, 22, "floating stone at the shoulder")

    def test_default_crest_retains_the_offset_wall_and_both_shoulders(self):
        def top(station_mm):
            return vertical_spans(self.world_triangles, station_mm + stonework.MAIN_ORIGIN_X_MM)[-1][1]

        self.assertTrue(all(top(x) > 4970 for x in (1450, 1800, 2120, 2500, 2850)))
        self.assertTrue(all(4250 < top(x) < 4700 for x in (3450, 3670)))
        self.assertGreater(top(2850) - top(3450), 500)
        self.assertGreater(top(4120) - top(3670), 270)
        self.assertGreater(top(4120) - top(5160), 800)

    def test_default_crest_left_step_keeps_a_seat(self):
        for x_mm in (1220, 1280, 1320):
            with self.subTest(station_mm=x_mm):
                spans = vertical_spans(self.world_triangles, x_mm + stonework.MAIN_ORIGIN_X_MM)
                self.assertGreater(spans[-1][1], 4970, "lost the upper wall at the step")
                for (_, lower_top), (upper_base, _) in pairwise(spans):
                    if lower_top < 4850 and upper_base > 4750:
                        self.assertLessEqual(upper_base - lower_top, 21, "the upper course lost its lower bed")

    def test_bearing_graph_checks_the_appended_mesh(self):
        append = Mesh.append

        def lift(mesh, other, **kwargs):
            if kwargs:
                return append(mesh, other, **kwargs)
            start = len(mesh.vertices)
            append(mesh, other)
            for i in range(start + 1, len(mesh.vertices), 6):
                mesh.vertices[i] += 0.07  # glTF stores the vertical coordinate in Y.

        with (
            patch.object(Mesh, "append", lift),
            self.assertRaisesRegex(ValueError, "final crest bearing failed"),
        ):
            build(Mesh(), ground)

    def test_bearing_report_records_refined_crest_seats(self):
        policy = self.bearing.policy
        fine_spacing = policy.sample_mm / 2
        self.assertEqual({block["sample_mm"] for block in self.bearing.blocks}, {policy.sample_mm, fine_spacing})
        seat = next(block for block in self.bearing.blocks if block["name"] == "west/course-17/stock-0155000/0")
        self.assertEqual(seat["sample_mm"], fine_spacing)
        self.assertGreaterEqual(seat["coverage_ratio"], policy.min_coverage)
        self.assertLessEqual(seat["max_overhang_mm"], policy.max_overhang_mm)
        self.assertTrue(seat["passed"] and seat["anchor_reachable"])
        self.assertEqual(
            {name: result.coverage_ratio for name, result in self.bearing.insert.seats.items()},
            {"foot": 1.0, "crown": 1.0},
        )
        self.assertGreater(self.bearing.insert.lancet_clearance_mm, 0)
        self.assertGreater(self.bearing.insert.arch_clearance_mm, 0)

    def test_raised_window_keeps_its_crown_link(self):
        mesh = Mesh()
        build(mesh, ground, window_rise_mm=1510)
        triangles = tuple(mesh.triangles_mm())
        for x_mm in (-1810, -1790, -1770):
            with self.subTest(x_mm=x_mm):
                crossing = (
                    triangle
                    for triangle in triangles
                    if min(p[0] for p in triangle) <= x_mm <= max(p[0] for p in triangle)
                    and min(p[1] for p in triangle) <= 2000 <= max(p[1] for p in triangle)
                )
                spans = solid_intervals(crossing, at=(x_mm, 2000))
                self.assertTrue(any(lo < 4400 < hi for lo, hi in spans), "open seam below raised crown")

    def test_bake_checks_the_emitted_crown_seat(self):
        transition = stonework.Stonework.insert_transition

        def raise_crown(self, plane, name, outline, depth_mm):
            if name == "crown":
                outline = [(x, z + 4) for x, z in outline]
            return transition(self, plane, name, outline, depth_mm)

        with (
            patch.object(stonework.Stonework, "insert_transition", raise_crown),
            self.assertRaisesRegex(ValueError, r"crown"),
        ):
            build(Mesh(), ground, window_rise_mm=1510)

    def test_standalone_insert_is_local_and_can_be_swapped(self):
        meshes = []
        for variant, rise in (("quatrefoil", 1360), ("quatrefoil", 1510), ("oculus", 1510)):
            host, insert = Mesh(), Mesh()
            build(host, ground, window_rise_mm=rise, insert_variant=variant, insert_mesh=insert)
            triangles = tuple(insert.triangles_mm())
            self.assertAlmostEqual(min(p[2] for t in triangles for p in t), 0, places=3)
            self.assertAlmostEqual(max(p[2] for t in triangles for p in t), 680, places=3)
            self.assertFalse(crosses_wall(-1.79, (stonework.insert_base_mm(rise) + 40) / 1000, triangles_for(host)))
            meshes.append((host.vertices, insert.vertices))
        self.assertEqual(meshes[0][1], meshes[1][1])
        self.assertEqual(meshes[1][0], meshes[2][0])
        self.assertNotEqual(meshes[1][1], meshes[2][1])

    def test_native_asset_uses_the_local_mounts_and_raised_surface(self):
        world = tomllib.loads(world_text(1510))
        pack = tomllib.loads(pack_text())
        self.assertEqual(world["instance"]["insert"]["asset"], "insert")
        self.assertEqual(world["instance"]["insert"]["surface"], "window_insert.top")
        footing = world["feature"]["window_insert"]
        self.assertEqual(footing["level"], stonework.insert_base_mm(1510) / 1000)
        x, y = world["instance"]["insert"]["at"]
        footprint = pack["asset"]["insert"]["footprint"]
        self.assertEqual(footing["region"], [[round(x + dx, 3), round(y + dy, 3)] for dx, dy in footprint])
        self.assertTrue(all(abs(dx) < 0.09 and abs(dy) < 0.075 for dx, dy in footprint))
        for name in ("foot", "crown"):
            host_mount = pack["asset"]["cloister"]["mount"][name]
            insert_mount = pack["asset"]["insert"]["mount"][name]
            self.assertEqual(host_mount["connector"], insert_mount["connector"])
            self.assertNotIn("rise", insert_mount)
        insert = Mesh()
        insert.face((0.5, 0.5, 0.5), ((0, 0, 0), (1, 0, 0), (0, 0, 1)))
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "insert.glb"
            insert.write(output, mounts=stonework.insert_mounts())
            data = output.read_bytes()
        size = struct.unpack_from("<I", data, 12)[0]
        gltf = json.loads(data[20:20 + size])
        nodes = {node["name"]: node for node in gltf["nodes"]}
        self.assertEqual(nodes["mount_foot"]["translation"], [0, 0, 0])
        self.assertEqual(nodes["mount_crown"]["translation"], [0, 0.68, 0])

    def test_width_and_pitch_edits_keep_openings_and_mullions(self):
        for width, rise, pitch, near_jamb_is_stone in (
            (1800, 1540, 440, True),
            (2320, 1200, 270, False),
        ):
            with self.subTest(width=width, rise=rise, pitch=pitch):
                mesh = Mesh()
                report = build(
                    mesh,
                    ground,
                    window_width_mm=width,
                    window_rise_mm=rise,
                    block_pitch_mm=pitch,
                    seed=stonework.DEFAULT_SEED + width,
                )
                self.assertEqual({m["name"].split("/")[0] for m in report.blocks}, {"main", "west", "east"})
                self.assertTrue(all(m["passed"] and m["anchor_reachable"] for m in report.blocks))
                triangles = triangles_for(mesh)
                for offset in (-0.66, 0, 0.66):
                    self.assertFalse(crosses_wall(-1.79 + offset, 2.50, triangles))
                for sign in (-1, 1):
                    self.assertTrue(crosses_wall(-1.79 + sign * 0.36, 2.50, triangles))
                    self.assertEqual(crosses_wall(-1.79 + sign * 0.95, 2.50, triangles), near_jamb_is_stone)
                ring_center = (2960 + rise - 475) / 1000
                self.assertFalse(crosses_wall(-1.79, ring_center, triangles))
                self.assertFalse(crosses_wall(1.37, 1.70, triangles))
                self.assertNotEqual(triangles, self.triangles)

    def test_dimensions_outside_supported_range_are_refused(self):
        for key, value, message in (
            ("window_rise_mm", 1541, "--window-rise-mm.*1200 to 1540"),
            ("window_width_mm", 1799, "--window-width-mm.*1800 to 2320"),
            ("block_pitch_mm", 269, "--block-pitch-mm.*270 to 440"),
        ):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, message):
                build(Mesh(), ground, **{key: value})

    def test_doorway_is_open_between_jambs_and_beneath_arch(self):
        for x in (1.02, 1.37, 1.72):
            for z in (0.12, 0.88, 1.70):
                with self.subTest(x=x, z=z):
                    self.assertFalse(crosses_wall(x, z, self.triangles))
        self.assertTrue(crosses_wall(0.53, 0.88, self.triangles))
        self.assertTrue(crosses_wall(2.29, 0.88, self.triangles))
        self.assertTrue(crosses_wall(1.37, 2.67, self.triangles))

    def test_tracery_has_open_glazing_and_a_stone_mullion(self):
        self.assertFalse(crosses_wall(-1.79, 2.50, self.triangles))
        self.assertTrue(crosses_wall(-1.45, 2.50, self.triangles))
        self.assertFalse(crosses_wall(-1.79, 3.845, self.triangles))


class OpeningStockMeshTest(unittest.TestCase):
    def test_notched_stock_has_one_closed_dressed_face_and_a_clear_reveal(self):
        mesh = Mesh()
        stone = stonework.Stonework(mesh, ground, stonework.DEFAULT_SEED)
        opening = ((90, -30), (250, -30), (170, 110))
        bearing, _ = stone.ashlar_wall(
            "test", lambda x, z, d: (x, 2 + d, z), 0.34, ((0, 0.34), (0.34, 0.34)), 0, 0.40, (opening,)
        )
        stock = [member for name, member in bearing.members.items() if "/course-00/stock-" in name]
        self.assertEqual(len(stock), 1, "the clipping partitions must remain one stone")

        triangles = tuple(mesh.triangles_mm(stock[0].start, stock[0].stop))
        edges = Counter(tuple(sorted(edge)) for a, b, c in triangles for edge in ((a, b), (b, c), (c, a)))
        self.assertEqual(set(edges.values()), {2}, "the dressed stone must have a closed surface")

        front, colors = [], set()
        for i, triangle in enumerate(triangles):
            start = stock[0].start + 3 * i
            indices = mesh.indices[start : start + 3]
            if all(mesh.vertices[6 * index + 5] > 0.995 for index in indices):
                colors.update(bytes(mesh.colours[4 * index : 4 * index + 3]) for index in indices)
                front.append(tuple(tuple(value / 1000 for value in point) for point in triangle))
        self.assertEqual(len(colors), 1, "triangulation must not change the stone's cap color")
        for x in (0.09, 0.135, 0.17, 0.205, 0.25):
            self.assertTrue(crosses_wall(x, 0.14, front), f"gap in the flat stock face at {x:g} m")

        all_triangles = triangles_for(mesh)
        for x in (0.137, 0.17, 0.203):
            self.assertFalse(crosses_wall(x, 0.05, all_triangles), f"stone or mortar in the opening at {x:g} m")


if __name__ == "__main__":
    unittest.main()
