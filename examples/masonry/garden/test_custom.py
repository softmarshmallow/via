"""The custom insert probe reads actual scene triangles and mount empties."""

import json
import struct
import tempfile
import unittest
from pathlib import Path

import ornament
from custom import read_insert
from garden import Mesh
from masonry.curve import solid_intervals
from stonework import insert_mounts


def triangle_scene(index_type=5123, *, interleaved=False):
    vertex = "<3f4x" if interleaved else "<3f"
    vertices = ((0, 0, 0), (0.125, 0, 0), (0, 0, -0.125))
    positions = b"".join(struct.pack(vertex, *xyz) for xyz in vertices)
    indices = struct.pack("<3" + {5121: "B", 5123: "H", 5125: "I"}[index_type], 0, 1, 2)
    body = positions + indices
    position_view = {"buffer": 0, "byteLength": len(positions)}
    if interleaved:
        position_view["byteStride"] = struct.calcsize(vertex)
    doc = {
        "asset": {"version": "2.0"},
        "scene": 1,
        "scenes": [{"nodes": [4]}, {"nodes": [0]}],
        "nodes": [
            {"translation": [0.125, 0, -0.25], "children": [1, 2, 3]},
            {"mesh": 0},
            {"name": "mount_foot"},
            {"name": "mount_crown", "translation": [0, 0.68, 0]},
            {"name": "mount_foot", "mesh": 0},
        ],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "buffers": [{"byteLength": len(body)}],
        "bufferViews": [
            position_view,
            {"buffer": 0, "byteOffset": len(positions), "byteLength": len(indices)},
        ],
        "accessors": [
            {"bufferView": 0, "count": 3, "type": "VEC3", "componentType": 5126},
            {
                "bufferView": 1,
                "count": 3,
                "type": "SCALAR",
                "componentType": index_type,
            },
        ],
    }
    return doc, body


def glb_bytes(doc, body):
    text = json.dumps(doc).encode()
    text += b" " * (-len(text) % 4)
    body += b"\0" * (-len(body) % 4)
    return b"".join(
        (
            struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(body)),
            struct.pack("<I4s", len(text), b"JSON"),
            text,
            struct.pack("<I4s", len(body), b"BIN\0"),
            body,
        )
    )


class CustomTests(unittest.TestCase):
    def read(self, doc, body):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "insert.glb"
            path.write_bytes(glb_bytes(doc, body))
            return read_insert(path)

    def test_active_scene_and_within_scene_translations(self):
        for index_type in (5121, 5123, 5125):
            with self.subTest(index_type=index_type):
                triangles, mounts = self.read(
                    *triangle_scene(index_type, interleaved=index_type == 5123)
                )
                self.assertEqual(
                    triangles, (((125, 250, 0), (250, 250, 0), (125, 375, 0)),)
                )
                self.assertEqual(
                    mounts["foot"],
                    {
                        "at": [125, 250],
                        "rise": 0,
                        "connector": "tracery_foot",
                    },
                )
                self.assertEqual(
                    mounts["crown"],
                    {
                        "at": [125, 250],
                        "rise": 680,
                        "connector": "tracery_crown",
                    },
                )

    def test_generated_panel_round_trips_with_its_real_mount_nodes(self):
        panel = Mesh()
        ornament.make(panel, "oculus")
        expected_mounts = insert_mounts()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "insert.glb"
            panel.write(path, mounts=expected_mounts)
            triangles, mounts = read_insert(path)
            self.assertEqual(triangles, tuple(panel.triangles_mm()))
            self.assertEqual(mounts, expected_mounts)

            # Move the foot mount into the ornament's open centre.
            expected_mounts["foot"]["rise"] = 340
            panel.write(path, mounts=expected_mounts)
            triangles, mounts = read_insert(path)
            self.assertEqual(mounts["foot"]["rise"], 340)
            spans = solid_intervals(triangles, at=mounts["foot"]["at"])
            self.assertTrue(spans)
            self.assertFalse(any(low <= 340 <= high for low, high in spans))

    def test_sparse_nonfinite_and_external_data_are_rejected(self):
        for error in ("sparse", "finite", "embed the geometry", "embed the model"):
            doc, body = triangle_scene()
            if error == "sparse":
                doc["accessors"][0]["sparse"] = {}
            if error == "finite":
                body = struct.pack("<f", float("nan")) + body[4:]
            if error == "embed the geometry":
                doc["buffers"][0]["uri"] = "outside.bin"
            if error == "embed the model":
                doc["images"] = [{"uri": "outside.png"}]
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                self.read(doc, body)

    def test_actions_for_shapes_that_need_baking(self):
        for changes, error in (
            ({"rotation": [0.5, 0.5, 0.5, 0.5]}, "apply transforms"),
            ({"scale": [-1, 1, 1]}, "apply transforms"),
            ({"skin": 0}, "skin"),
        ):
            with (
                self.subTest(changes=changes),
                self.assertRaisesRegex(ValueError, error),
            ):
                doc, body = triangle_scene()
                doc["nodes"][1].update(changes)
                self.read(doc, body)
        with self.assertRaisesRegex(ValueError, "morph"):
            doc, body = triangle_scene()
            doc["meshes"][0]["primitives"][0]["targets"] = [{"POSITION": 0}]
            self.read(doc, body)

    def test_mounts_must_be_unique_empties_in_active_scene(self):
        for changes, error in (
            ({"name": "crown"}, "mount_crown.*missing"),
            ({"name": "mount_foot"}, "mount_foot.*once"),
            ({"mesh": 0}, "mount_crown.*empty"),
        ):
            with (
                self.subTest(changes=changes),
                self.assertRaisesRegex(ValueError, error),
            ):
                doc, body = triangle_scene()
                doc["nodes"][3].update(changes)
                self.read(doc, body)

    def test_reject_truncated_view_and_out_of_range_indices(self):
        doc, body = triangle_scene()
        doc["bufferViews"][0]["byteLength"] = 24
        with self.assertRaisesRegex(ValueError, "accessor 0.*bufferView"):
            self.read(doc, body)
        doc, body = triangle_scene()
        body = body[:-2] + struct.pack("<H", 3)
        with self.assertRaisesRegex(ValueError, "index.*outside"):
            self.read(doc, body)


if __name__ == "__main__":
    unittest.main()
