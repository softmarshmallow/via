"""Conformance for the installed broadleaf appearance."""

import json
import math
import struct
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from vegetation.appearance import broadleaf_model
from vegetation.appearance._bark_png import read_rgb, write_rgb
from vegetation.growth import Axis
from vegetation.growth.broadleaf import broadleaf


def read_glb(path):
    raw = path.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    return json.loads(raw[20 : 20 + size]), raw[28 + size :]


def material_primitives(doc):
    return {
        doc["materials"][primitive["material"]]["name"]: primitive
        for primitive in doc["meshes"][0]["primitives"]
    }


def triangles(stream):
    return zip(stream[::3], stream[1::3], stream[2::3], strict=True)


def embedded_png(doc, payload, binding):
    texture = doc["textures"][binding["index"]]
    image = doc["images"][texture["source"]]
    assert image["mimeType"] == "image/png"
    view = doc["bufferViews"][image["bufferView"]]
    start = view["byteOffset"]
    return payload[start : start + view["byteLength"]]


def values(doc, payload, primitive, attribute, width):
    accessor = doc["accessors"][primitive["attributes"][attribute]]
    view = doc["bufferViews"][accessor["bufferView"]]
    code = {5121: "B", 5126: "f"}[accessor["componentType"]]
    start = view["byteOffset"]
    return tuple(
        struct.iter_unpack(
            f"<{width}{code}", payload[start : start + view["byteLength"]]
        )
    )


class BroadleafAppearance(unittest.TestCase):
    def test_natural_preserves_distal_geometry_and_leaf_cards(self):
        axes = broadleaf()
        with tempfile.TemporaryDirectory() as folder:
            natural = Path(folder) / "natural.glb"
            cards = Path(folder) / "cards.glb"
            broadleaf_model(axes).write(natural)
            broadleaf_model(axes, look="leaf-cards").write(cards)
            doc, payload = read_glb(natural)
            card_doc, card_payload = read_glb(cards)

        natural_surfaces = material_primitives(doc)
        wood = natural_surfaces["natural-oak-bark"]
        junction = natural_surfaces["natural-oak-bark-junction"]
        leaves = natural_surfaces["leaf-sprays"]
        card_surfaces = material_primitives(card_doc)
        self.assertEqual(set(card_surfaces), {"ridged-bark", "leaf-sprays"})
        card_wood = card_surfaces["ridged-bark"]
        card_leaves = card_surfaces["leaf-sprays"]
        self.assertTrue(all("uri" not in image for image in doc["images"]))
        positions = values(doc, payload, wood, "POSITION", 3)
        junction_positions = values(doc, payload, junction, "POSITION", 3)
        card_positions = values(card_doc, card_payload, card_wood, "POSITION", 3)
        self.assertTrue(junction_positions)
        natural_triangles = Counter(triangles(positions)) + Counter(
            triangles(junction_positions)
        )
        stock_triangles = Counter(triangles(card_positions))
        scale = 7.0 / 8
        anchors = [
            (x, z, -y)
            for axis in axes
            if axis.parent == "trunk" and axis.radii[0] >= 0.12 * scale
            for x, y, z in axis.points[:1]
        ]
        for added_or_removed in (
            natural_triangles - stock_triangles,
            stock_triangles - natural_triangles,
        ):
            self.assertTrue(added_or_removed)
            for triangle in added_or_removed:
                self.assertTrue(
                    any(
                        all(math.dist(pos, anchor) < 1.6 * scale for pos in triangle)
                        for anchor in anchors
                    ),
                    triangle,
                )
        for attr, width in (
            ("POSITION", 3),
            ("TEXCOORD_0", 2),
            ("NORMAL", 3),
            ("COLOR_0", 4),
        ):
            self.assertEqual(
                values(doc, payload, leaves, attr, width),
                values(card_doc, card_payload, card_leaves, attr, width),
            )
        uv = values(doc, payload, wood, "TEXCOORD_0", 2)
        card_uv = values(card_doc, card_payload, card_wood, "TEXCOORD_0", 2)
        card_triangles = {
            card_positions[start : start + 3]: card_uv[start : start + 3]
            for start in range(0, len(card_positions), 3)
        }
        for start in range(0, len(positions), 3):
            card_corners = card_triangles.get(positions[start : start + 3])
            if card_corners is None:
                continue
            for (_, v), (_, stock_v) in zip(
                uv[start : start + 3], card_corners, strict=True
            ):
                self.assertAlmostEqual(v, stock_v * 1.02 / 2.0, places=6)

        normals = values(doc, payload, wood, "NORMAL", 3)
        colors = values(doc, payload, wood, "COLOR_0", 4)
        tangents = values(doc, payload, wood, "TANGENT", 4)
        groups = defaultdict(set)
        seam = defaultdict(set)
        cap_shared = set()
        for start in range(0, len(uv), 3):
            end = start + 3
            tri_uv = uv[start:end]
            flat_u = len({u for u, _ in tri_uv}) == 2
            flat_v = len({v for _, v in tri_uv}) == 2
            for i in range(start, end):
                n, t = normals[i], tangents[i]
                self.assertAlmostEqual(math.hypot(*n), 1, places=6)
                self.assertAlmostEqual(math.hypot(*t[:3]), 1, places=6)
                self.assertAlmostEqual(
                    sum(a * b for a, b in zip(n, t[:3], strict=True)), 0, places=6
                )
                self.assertIn(t[3], (-1.0, 1.0))
                r, g, b, a = colors[i]
                self.assertEqual((g, b, a), (r, r, 255))
                if flat_u and flat_v:
                    groups[positions[i]].add((n, colors[i], t))
                    seam[positions[i]].add(uv[i][0])
                else:
                    cap_shared.add((positions[i], n))
        for attrs in groups.values():
            self.assertEqual(len(attrs), 1)
        wraps = [sorted(u) for u in seam.values() if len(u) > 1]
        self.assertTrue(wraps)
        for start, end in wraps:
            self.assertEqual(start, 0)
            self.assertTrue(end.is_integer())
        self.assertTrue(
            any(
                pos in groups and n not in {item[0] for item in groups[pos]}
                for pos, n in cap_shared
            )
        )

    def test_junction_bakes_two_embedded_maps_and_preserves_boundary_frames(self):
        axes = (
            Axis(
                "trunk",
                None,
                ((0, 0, 0), (0, 0, 0.6), (0, 0, 1.5)),
                (0.10, 0.085, 0.01),
            ),
            Axis(
                "child",
                "trunk",
                ((0, 0, 0.6), (0.25, 0, 0.75), (0.32, 0, 0.8)),
                (0.05, 0.035, 0.005),
            ),
        )
        # Around the attachment the trunk's physical V samples the red stripe.
        # The child's proximal stock UV only samples blue. A red signal in the
        # child atlas therefore requires contribution from the parent.
        swatch = b"".join(
            bytes((230, 32, 32) if 17 <= row <= 25 else (32, 32, 230)) * 32
            for row in range(32)
        )
        albedo = write_rgb(32, 32, swatch)
        normal = write_rgb(32, 32, bytes((128, 128, 255)) * (32 * 32))

        def swatch_model():
            mesh = broadleaf_model(axes, look="natural")
            wood = mesh.materials["natural-oak-bark"]
            for binding, png in (
                (wood["pbrMetallicRoughness"]["baseColorTexture"], albedo),
                (wood["normalTexture"], normal),
            ):
                index = binding["index"]
                name, _, repeat = mesh._textures[index]
                mesh._textures[index] = (name, png, repeat)
            return mesh

        with tempfile.TemporaryDirectory() as folder:
            natural = Path(folder) / "natural.glb"
            repeat = Path(folder) / "repeat.glb"
            mesh = swatch_model()
            mesh.write(natural)
            swatch_model().write(repeat)
            self.assertEqual(natural.read_bytes(), repeat.read_bytes())
            mesh.write(repeat)
            self.assertEqual(natural.read_bytes(), repeat.read_bytes())
            doc, payload = read_glb(natural)

        surfaces = material_primitives(doc)
        wood = surfaces["natural-oak-bark"]
        junction = surfaces["natural-oak-bark-junction"]
        wood_mat = doc["materials"][wood["material"]]
        junction_mat = doc["materials"][junction["material"]]
        self.assertEqual(
            junction_mat["normalTexture"]["scale"], wood_mat["normalTexture"]["scale"]
        )
        for material_key in ("pbrMetallicRoughness", "normalTexture"):
            with self.subTest(material_key=material_key):
                ordinary_binding = wood_mat[material_key]
                baked_binding = junction_mat[material_key]
                if material_key == "pbrMetallicRoughness":
                    ordinary_binding = ordinary_binding["baseColorTexture"]
                    baked_binding = baked_binding["baseColorTexture"]
                self.assertNotEqual(ordinary_binding["index"], baked_binding["index"])
                self.assertTrue(
                    embedded_png(doc, payload, baked_binding).startswith(
                        b"\x89PNG\r\n\x1a\n"
                    )
                )
        uv = values(doc, payload, junction, "TEXCOORD_0", 2)
        self.assertTrue(uv)
        self.assertTrue(all(0 < u < 1 and 0 < v < 1 for u, v in uv))
        width, height, rows = read_rgb(
            embedded_png(
                doc, payload, junction_mat["pbrMetallicRoughness"]["baseColorTexture"]
            )
        )
        left, right = (
            round(extreme(u for u, _ in uv) * width) for extreme in (min, max)
        )
        top, bottom = (
            round(extreme(v for _, v in uv) * height) for extreme in (min, max)
        )
        self.assertTrue(
            any(
                row[x * 3] > row[x * 3 + 2] + 32
                for row in rows[top:bottom]
                for x in range(left, right)
            )
        )
        # The outer collar edge restores the child texture's exact V phase.
        self.assertTrue(
            all(
                rows[top][3 * x + 2] > rows[top][3 * x] + 100
                for x in range(left, right)
            )
        )
        for a, b, c in triangles(uv):
            self.assertNotEqual(
                (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]), 0
            )

        def frames(primitive):
            by_position = defaultdict(set)
            for pos, n, t in zip(
                values(doc, payload, primitive, "POSITION", 3),
                values(doc, payload, primitive, "NORMAL", 3),
                values(doc, payload, primitive, "TANGENT", 4),
                strict=True,
            ):
                self.assertAlmostEqual(math.hypot(*n), 1, places=6)
                self.assertAlmostEqual(math.hypot(*t[:3]), 1, places=6)
                self.assertAlmostEqual(
                    sum(a * b for a, b in zip(n, t[:3], strict=True)), 0, places=6
                )
                self.assertIn(t[3], (-1.0, 1.0))
                by_position[pos].add((n, t))
            return by_position

        wood_frames, collar_frames = frames(wood), frames(junction)
        boundary = wood_frames.keys() & collar_frames.keys()
        self.assertTrue(boundary)
        for pos in boundary:
            self.assertTrue(wood_frames[pos] & collar_frames[pos])

    def test_natural_repeat_count_scales_with_the_trunk(self):
        for height, repeats in ((7.0, 1.0), (21.0, 4.0)):
            with self.subTest(height=height), tempfile.TemporaryDirectory() as folder:
                trunk = broadleaf(height=height)[0]
                path = Path(folder) / "trunk.glb"
                broadleaf_model((trunk,)).write(path)
                doc, payload = read_glb(path)
                (wood,) = doc["meshes"][0]["primitives"]
                positions = values(doc, payload, wood, "POSITION", 3)
                uv = values(doc, payload, wood, "TEXCOORD_0", 2)
                base_u = defaultdict(set)
                for position, (u, v) in zip(positions, uv, strict=True):
                    if v == 0:
                        base_u[position].add(u)
                self.assertEqual(
                    [u for u in base_u.values() if len(u) > 1], [{0.0, repeats}]
                )
                length = sum(
                    math.dist(a, b)
                    for a, b in zip(trunk.points, trunk.points[1:], strict=False)
                )
                self.assertAlmostEqual(min(v for _, v in uv), -length / 2, places=6)

    def test_shared_coordinates_across_tubes_stay_separate(self):
        from vegetation.appearance._mesh import Mesh, gltf, unit
        from vegetation.appearance.materials import (
            BARK_SURFACE,
            bind_vegetation_materials,
        )

        mesh = Mesh()
        bind_vegetation_materials(mesh, BARK_SURFACE)
        uv = ((0, 0), (1, 0), (0, 1))
        a, b = (0, 0, 0), (0, 1, 0)
        mesh.face(
            (a, b, (0, 0, 1)),
            (0.6,) * 3,
            surface=BARK_SURFACE,
            uvs=uv,
            smooth=((0, 0), (0, 1), (0, 2)),
        )
        mesh.face(
            (a, b, (1, 0, 0)),
            (0.9,) * 3,
            surface=BARK_SURFACE,
            uvs=uv,
            smooth=((1, 0), (1, 1), (1, 2)),
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "crossing.glb"
            mesh.write(path)
            doc, payload = read_glb(path)

        (wood,) = doc["meshes"][0]["primitives"]
        normals = values(doc, payload, wood, "NORMAL", 3)
        self.assertEqual(
            normals, (gltf(unit((1, 0, 0))),) * 3 + (gltf(unit((0, 0, -1))),) * 3
        )
        colors = values(doc, payload, wood, "COLOR_0", 4)
        self.assertEqual(
            colors, ((153, 153, 153, 255),) * 3 + ((230, 230, 230, 255),) * 3
        )
