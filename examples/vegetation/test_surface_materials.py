"""Contracts for UV-authored vegetation models and standalone materials."""

import json
import math
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from broadleaf_art import model
from mesh import Mesh
from plant_surfaces import (
    BARK_ALONG_M,
    BARK_NORMAL,
    BARK_NORMAL_SCALE,
    BARK_SURFACE,
    DEFAULT_BARK_TINT,
    LEAF_SURFACE,
    LEAF_TISSUE_SURFACE,
    MATERIAL_DIR,
    bark_tint_factor,
    bind_vegetation_materials,
)
from vegetation.appearance.materials import (
    MEADOW_BLADE,
    MOSS_COLOR,
    MOSS_NEUTRAL,
    MOSS_NORMAL,
    MOSS_NORMAL_SCALE,
    MOSS_ROUGHNESS,
    MOSS_SURFACE,
)
from vegetation.growth.broadleaf import broadleaf


def read_glb(mesh):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "specimen.glb"
        mesh.write(path)
        return decode_glb(path)


def decode_glb(path):
    raw = path.read_bytes()
    size, chunk_type = struct.unpack_from("<I4s", raw, 12)
    assert chunk_type == b"JSON"
    payload_size, chunk_type = struct.unpack_from("<I4s", raw, 20 + size)
    assert chunk_type == b"BIN\0"
    payload = raw[28 + size :]
    assert len(payload) == payload_size
    return json.loads(raw[20 : 20 + size]), payload


class SurfaceMaterials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.axes = broadleaf()
        cls.cards = model(cls.axes, look="leaf-cards")
        cls.glb, cls.payload = read_glb(cls.cards)

    def test_glb_embeds_uvs_pngs_and_distinct_sampler_contracts(self):
        glb = self.glb
        self.assertEqual(len(glb["images"]), 3)
        surfaces = {material["name"]: material for material in glb["materials"]}
        self.assertEqual(surfaces[LEAF_SURFACE]["alphaMode"], "MASK")
        self.assertEqual(surfaces[LEAF_SURFACE]["alphaCutoff"], 0.5)
        self.assertTrue(surfaces[LEAF_SURFACE]["doubleSided"])
        self.assertFalse(surfaces[BARK_SURFACE]["doubleSided"])
        self.assertNotIn("alphaMode", surfaces[BARK_SURFACE])
        self.assertNotIn("normalTexture", surfaces[LEAF_SURFACE])

        normal = surfaces[BARK_SURFACE]["normalTexture"]
        self.assertEqual(normal["scale"], BARK_NORMAL_SCALE)
        texture = glb["textures"][normal["index"]]
        image = glb["images"][texture["source"]]
        sampler = glb["samplers"][texture["sampler"]]
        self.assertEqual(image["name"], BARK_NORMAL)
        self.assertEqual(image["mimeType"], "image/png")
        self.assertEqual((sampler["wrapS"], sampler["wrapT"]), (10497, 10497))
        view = glb["bufferViews"][image["bufferView"]]
        start, size = view["byteOffset"], view["byteLength"]
        png = self.payload[start : start + size]
        self.assertEqual(png, (MATERIAL_DIR / f"{BARK_NORMAL}.png").read_bytes())
        self.assertEqual(struct.unpack_from(">IIBB", png, 16), (512, 512, 8, 2))

        for primitive in glb["meshes"][0]["primitives"]:
            attributes = primitive["attributes"]
            position = glb["accessors"][attributes["POSITION"]]
            texcoords = glb["accessors"][attributes["TEXCOORD_0"]]
            self.assertEqual(texcoords["count"], position["count"])
            self.assertEqual(texcoords["type"], "VEC2")
            material = glb["materials"][primitive["material"]]
            if material["name"] == BARK_SURFACE:
                tangent = glb["accessors"][attributes["TANGENT"]]
                self.assertEqual(tangent["count"], position["count"])
                self.assertEqual(
                    (tangent["type"], tangent["componentType"]), ("VEC4", 5126)
                )
                normal = glb["accessors"][attributes["NORMAL"]]
                tangent_offset = glb["bufferViews"][tangent["bufferView"]]["byteOffset"]
                normal_offset = glb["bufferViews"][normal["bufferView"]]["byteOffset"]
                for vertex in range(tangent["count"]):
                    x, y, z, handedness = struct.unpack_from(
                        "<4f", self.payload, tangent_offset + vertex * 16
                    )
                    nx, ny, nz = struct.unpack_from(
                        "<3f", self.payload, normal_offset + vertex * 12
                    )
                    self.assertAlmostEqual(math.hypot(x, y, z), 1.0, places=6)
                    self.assertAlmostEqual(nx * x + ny * y + nz * z, 0, places=6)
                    self.assertIn(handedness, (-1.0, 1.0))
            else:
                self.assertNotIn("TANGENT", attributes)
            index = material["pbrMetallicRoughness"]["baseColorTexture"]["index"]
            texture = glb["textures"][index]
            image = glb["images"][texture["source"]]
            sampler = glb["samplers"][texture["sampler"]]
            self.assertEqual(
                sampler["wrapS"], 33071 if material["doubleSided"] else 10497
            )
            self.assertEqual(sampler["wrapT"], sampler["wrapS"])
            self.assertEqual(image["mimeType"], "image/png")
            self.assertNotIn("uri", image)
            view = glb["bufferViews"][image["bufferView"]]
            start, size = view["byteOffset"], view["byteLength"]
            self.assertEqual(start % 4, 0)
            self.assertEqual(
                self.payload[start : start + size],
                (MATERIAL_DIR / f"{material['name']}.png").read_bytes(),
            )

    def test_moss_binds_to_an_existing_face_and_keeps_its_colour_with_bark_tint(self):
        mesh = Mesh()
        mesh.face(
            ((0, 0, 0), (1, 0, 0), (0, 0, 1)),
            (1, 1, 1),
            surface=MOSS_SURFACE,
            uvs=((0, 0), (1, 0), (0, 1)),
        )
        bind_vegetation_materials(mesh, MOSS_SURFACE, BARK_SURFACE, bark_tint="#880011")
        glb, _ = read_glb(mesh)
        (primitive,) = glb["meshes"][0]["primitives"]
        self.assertEqual(
            glb["accessors"][primitive["attributes"]["POSITION"]]["count"], 3
        )
        material = glb["materials"][primitive["material"]]
        pbr = material["pbrMetallicRoughness"]
        self.assertEqual(pbr["roughnessFactor"], MOSS_ROUGHNESS)
        self.assertEqual(pbr.get("baseColorFactor", [1, 1, 1, 1]), [1, 1, 1, 1])
        self.assertEqual(material["normalTexture"]["scale"], MOSS_NORMAL_SCALE)
        for slot, name in (
            (pbr["baseColorTexture"], MOSS_COLOR),
            (material["normalTexture"], MOSS_NORMAL),
        ):
            texture = glb["textures"][slot["index"]]
            self.assertEqual(glb["images"][texture["source"]]["name"], name)
            sampler = glb["samplers"][texture["sampler"]]
            self.assertEqual((sampler["wrapS"], sampler["wrapT"]), (10497, 10497))

    def test_moss_tint_exports_neutral_albedo_and_the_same_normal_and_uvs(self):
        def export(tint):
            mesh = Mesh()
            mesh.face(
                ((0, 0, 0), (1, 0, 0), (0, 0, 1)),
                (1, 1, 1),
                surface=MOSS_SURFACE,
                uvs=((0, 0), (1, 0), (0, 1)),
            )
            bind_vegetation_materials(
                mesh, MOSS_SURFACE, BARK_SURFACE, moss_tint=tint
            )
            document, payload = read_glb(mesh)
            primitive = document["meshes"][0]["primitives"][0]
            materials = {entry["name"]: entry for entry in document["materials"]}
            return document, payload, primitive, materials

        def data(document, payload, view_index):
            view = document["bufferViews"][view_index]
            start = view["byteOffset"]
            return payload[start : start + view["byteLength"]]

        natural, natural_bin, natural_primitive, natural_materials = export(None)
        tinted, tinted_bin, tinted_primitive, tinted_materials = export("#800aff")
        self.assertEqual(natural_primitive, tinted_primitive)
        self.assertEqual(
            natural_materials[BARK_SURFACE], tinted_materials[BARK_SURFACE]
        )
        for accessor in natural_primitive["attributes"].values():
            natural_view = natural["accessors"][accessor]["bufferView"]
            tinted_view = tinted["accessors"][accessor]["bufferView"]
            self.assertEqual(
                data(natural, natural_bin, natural_view),
                data(tinted, tinted_bin, tinted_view),
            )
        for document, payload, material, color_name, factor in (
            (
                natural, natural_bin, natural_materials[MOSS_SURFACE],
                MOSS_COLOR, [1.0, 1.0, 1.0, 1.0],
            ),
            (
                tinted, tinted_bin, tinted_materials[MOSS_SURFACE],
                MOSS_NEUTRAL, [0.21586050011389926, 0.003035269835488375, 1.0, 1.0],
            ),
        ):
            pbr = material["pbrMetallicRoughness"]
            self.assertEqual(pbr.get("baseColorFactor", [1.0] * 4), factor)
            self.assertEqual(pbr["roughnessFactor"], MOSS_ROUGHNESS)
            self.assertEqual(material["normalTexture"]["scale"], MOSS_NORMAL_SCALE)
            for slot, name in (
                (pbr["baseColorTexture"], color_name),
                (material["normalTexture"], MOSS_NORMAL),
            ):
                texture = document["textures"][slot["index"]]
                image = document["images"][texture["source"]]
                sampler = document["samplers"][texture["sampler"]]
                self.assertEqual(image["name"], name)
                self.assertEqual((sampler["wrapS"], sampler["wrapT"]), (10497, 10497))
                self.assertEqual(
                    data(document, payload, image["bufferView"]),
                    (MATERIAL_DIR / f"{name}.png").read_bytes(),
                )

    def test_moss_tint_validation(self):
        for tint in ("#abc", "A5BB69", "#GG0000", "#010203FF", (1, 1, 1)):
            with self.subTest(tint=tint), self.assertRaisesRegex(
                ValueError, "moss tint must be an sRGB color written as #RRGGBB"
            ):
                bind_vegetation_materials(Mesh(), MOSS_SURFACE, moss_tint=tint)
        with self.assertRaisesRegex(ValueError, "moss tint requires the moss-mat surface"):
            bind_vegetation_materials(Mesh(), BARK_SURFACE, moss_tint="#FFFFFF")

    def test_bark_tint_changes_only_the_bark_factor(self):
        tinted = model(self.axes, look="leaf-cards", bark_tint="#800AFF")
        glb, payload = read_glb(tinted)
        self.assertEqual(payload, self.payload)

        def bark_pbr(document):
            bark = next(m for m in document["materials"] if m["name"] == BARK_SURFACE)
            return bark["pbrMetallicRoughness"]

        factor = bark_pbr(glb)["baseColorFactor"]
        self.assertAlmostEqual(factor[0], 0.21586050011389926)
        self.assertAlmostEqual(factor[1], 0.003035269835488375)
        self.assertEqual(factor[2:], [1.0, 1.0])
        default_factor = bark_pbr(self.glb)["baseColorFactor"]
        self.assertEqual(default_factor, bark_tint_factor(DEFAULT_BARK_TINT))
        self.assertNotEqual(factor, default_factor)
        bark_pbr(glb)["baseColorFactor"] = default_factor
        self.assertEqual(glb, self.glb)

        colors = tinted.streams["broadleaf-wood", BARK_SURFACE][2]
        self.assertEqual(colors[::3], colors[1::3])
        self.assertEqual(colors[::3], colors[2::3])

    def test_bark_tint_cli(self):
        cli = Path(__file__).with_name("standard_tree.py")
        with tempfile.TemporaryDirectory() as directory:
            command = [
                sys.executable,
                "-B",
                str(cli),
                "--out",
                directory,
                "--source-only",
            ]
            result = subprocess.run(
                [*command, "--look", "leaf-cards", "--bark-tint", "#800aff"],
                check=True,
                capture_output=True,
                text=True,
            )
            run = Path(result.stdout.strip())
            report = json.loads((run / "report.json").read_text())
            self.assertEqual(report["bark_tint_srgb"], "#800AFF")
            glb, _ = decode_glb(run / "leaf-cards" / "tree_oak.glb")
            bark = next(m for m in glb["materials"] if m["name"] == BARK_SURFACE)
            self.assertEqual(
                bark["pbrMetallicRoughness"]["baseColorFactor"],
                bark_tint_factor("#800AFF"),
            )
            for look, color, error in (
                ("leaf-cards", "#123", "written as #RRGGBB"),
                ("stylized", "#800AFF", "requires a single --look leaf-cards"),
            ):
                with self.subTest(look=look, color=color):
                    result = subprocess.run(
                        [*command, "--look", look, "--bark-tint", color],
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(error, result.stderr)

    def test_same_wood_geometry_and_continuous_bark_wrap(self):
        core = "broadleaf-wood"
        stylized = model(self.axes)
        self.assertEqual(stylized.uvs, {})
        self.assertEqual(
            self.cards.streams[core, BARK_SURFACE][:2],
            stylized.streams[core, False][:2],
        )
        uv = self.cards.uvs[core, BARK_SURFACE]
        positions = self.cards.streams[core, BARK_SURFACE][0]
        # The trunk begins with 24 quads. Their seam has coincident positions
        # and differs by an integer number of horizontal texture periods.
        last_seam_vertex = 23 * 6 + 1
        self.assertEqual(
            positions[:3], positions[last_seam_vertex * 3 : last_seam_vertex * 3 + 3]
        )
        self.assertAlmostEqual(uv[last_seam_vertex * 2] % 1.0, uv[0] % 1.0)
        first_distance = min(0.22 * 7 / 8, math.dist(*self.axes[0].points[:2]))
        self.assertLessEqual(-uv[5], first_distance / BARK_ALONG_M + 1e-7)
        self.assertLess(uv[5], uv[1])

    def test_card_fold_windings_and_atlas_bounds(self):
        key = ("broadleaf-foliage-leaf-cards", LEAF_SURFACE)
        positions, normals, _ = self.cards.streams[key]
        uv = self.cards.uvs[key]
        self.assertLess(len(positions) // 9, 10_000)
        for i in range(0, len(normals), 36):
            left, right = normals[i : i + 3], normals[i + 18 : i + 21]
            self.assertGreater(sum(a * b for a, b in zip(left, right)), 0.5)
        for i in range(0, len(uv), 24):
            u, v = uv[i : i + 24 : 2], uv[i + 1 : i + 24 : 2]
            self.assertIn(min(u), (0, 0.5))
            self.assertIn(min(v), (0, 0.5))
            self.assertEqual(max(u) - min(u), 0.5)
            self.assertEqual(max(v) - min(v), 0.5)

    def test_opaque_leaf_surface_can_be_bound_without_tree(self):
        mesh = Mesh()
        bind_vegetation_materials(mesh, LEAF_TISSUE_SURFACE)
        mesh.face(
            ((0, 0, 0), (1, 0, 0), (1, 1, 0)),
            (0.3, 0.6, 0.15),
            surface=LEAF_TISSUE_SURFACE,
            uvs=((0, 0), (1, 0), (1, 1)),
        )
        glb, _ = read_glb(mesh)
        self.assertEqual(len(glb["textures"]), 1)
        self.assertEqual(glb["images"][0]["name"], LEAF_TISSUE_SURFACE)
        material = glb["materials"][2]
        self.assertNotIn("alphaMode", material)
        self.assertNotIn("normalTexture", material)
        self.assertTrue(material["doubleSided"])

    def test_meadow_blade_clamps_one_opaque_tile(self):
        mesh = Mesh()
        bind_vegetation_materials(mesh, MEADOW_BLADE)
        mesh.face(
            ((0, 0, 0), (1, 0, 0), (0.5, 0, 5)),
            (0.3, 0.6, 0.15),
            surface=MEADOW_BLADE,
            uvs=((0, 1), (1, 1), (0.5, 0)),
        )
        glb, payload = read_glb(mesh)
        self.assertEqual(len(glb["textures"]), 1)
        material = next(m for m in glb["materials"] if m["name"] == MEADOW_BLADE)
        self.assertTrue(material["doubleSided"])
        self.assertNotIn("alphaMode", material)
        self.assertNotIn("normalTexture", material)
        sampler = glb["samplers"][0]
        self.assertEqual((sampler["wrapS"], sampler["wrapT"]), (33071, 33071))
        view = glb["bufferViews"][glb["images"][0]["bufferView"]]
        start = view["byteOffset"]
        png = payload[start : start + view["byteLength"]]
        self.assertEqual(png, (MATERIAL_DIR / "meadow-blade.png").read_bytes())
        self.assertEqual(struct.unpack_from(">IIBB", png, 16), (64, 256, 8, 2))
