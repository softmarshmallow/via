"""The geometry gate must catch changes in the binary, even with unchanged JSON."""

import json
import struct
import tempfile
import unittest
from pathlib import Path

import art
from verify_geometry import verify


def replace_first_triangle(path, feature, points, foliage=False):
    raw = bytearray(path.read_bytes())
    json_size = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20 : 20 + json_size])
    for mesh in gltf["meshes"]:
        for primitive in mesh["primitives"]:
            if primitive["extras"]["feature"] != feature or primitive[
                "material"
            ] != int(foliage):
                continue
            accessor = gltf["accessors"][primitive["attributes"]["POSITION"]]
            view = gltf["bufferViews"][accessor["bufferView"]]
            start = (
                28
                + json_size
                + view.get("byteOffset", 0)
                + accessor.get("byteOffset", 0)
            )
            for i, (x, y, z) in enumerate(points):
                struct.pack_into("<fff", raw, start + i * 12, x, z, -y)
            path.write_bytes(raw)
            return
    raise ValueError(f"Missing fixture group {feature}")


class GeometryTest(unittest.TestCase):
    def test_leaf_binary_corruption_is_caught_despite_unchanged_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "garden.glb"
            art.generate(folder, "base")
            metrics = verify(path, "base")
            self.assertEqual(metrics["protected_upper_reveal_leaf_triangle_count"], 0)
            replace_first_triangle(
                path,
                "slope-tree.crown",
                [(0.0, 2.0, 3.3), (0.1, 2.1, 3.45), (0.0, 2.1, 3.5)],
                foliage=True,
            )
            with self.assertRaisesRegex(ValueError, "leaf triangles intrude"):
                verify(path, "base")

    def test_binary_rock_intrusion_is_caught_despite_unchanged_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "garden.glb"
            art.generate(folder, "base")
            replace_first_triangle(
                path,
                "rock-east",
                [(-2.65, -2.51, 0.511), (-2.35, -2.49, 0.52), (-2.49, -2.39, 0.525)],
            )
            with self.assertRaisesRegex(ValueError, "falls within the rock clearance"):
                verify(path, "base")

    def test_a_rock_flake_outside_the_stem_clearance_still_changes_the_throat(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "garden.glb"
            art.generate(folder, "base")
            replace_first_triangle(
                path,
                "rock-west",
                [(-2.61, -2.63, 0.40), (-2.61, -2.47, 0.40), (-2.61, -2.56, 0.60)],
            )
            with self.assertRaisesRegex(ValueError, "missing planar rock throat"):
                verify(path, "base")


if __name__ == "__main__":
    unittest.main()
