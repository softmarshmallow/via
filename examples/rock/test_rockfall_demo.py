"""Check the delivered mesh and placed stones from both public example builds."""

import json
import struct
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from engines.gltf.export import read_gltf


def terrain_vertices(scene, buffers):
    mesh = next(mesh for mesh in scene["meshes"] if mesh["name"] == "Dry cut")
    index = mesh["primitives"][0]["attributes"]["POSITION"]
    accessor = scene["accessors"][index]
    view = scene["bufferViews"][accessor["bufferView"]]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    data = buffers[view["buffer"]]
    return [xyz for xyz in struct.iter_unpack("<3f", data[offset:offset + accessor["count"] * 12])]


def placed_nodes(scene, group):
    nodes = scene["nodes"]
    parent = next(node for node in nodes if node["name"] == group)
    return {nodes[i]["name"]: nodes[i] for i in parent["children"]}


class RockfallDemoTest(unittest.TestCase):
    def test_relocate_one_source(self):
        with TemporaryDirectory() as temp:
            out = Path(temp)
            subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("rockfall_demo.py")),
                            "--out", temp], check=True)
            before, after = (json.loads((out / f"{phase}.json").read_text()) for phase in ("before", "after"))
            old, new = (read_gltf(out / f"{phase}-natural.glb") for phase in ("before", "after"))

        self.assertEqual(before["recipe"], after["recipe"])
        self.assertEqual(before["unchanged_fall"], after["unchanged_fall"])
        self.assertEqual(placed_nodes(old[0], "Unchanged fall"), placed_nodes(new[0], "Unchanged fall"))
        self.assertLess(before["source"]["wall"][0], 0)
        self.assertGreater(after["source"]["wall"][0], 0)

        # Real wall vertices change on both sides, while the other fall stays intact.
        left = terrain_vertices(*old)
        right = terrain_vertices(*new)
        self.assertEqual(len(left), len(right))
        changed = [xyz for xyz, other in zip(left, right) if xyz != other]
        self.assertTrue(any(x < 0 for x, _, _ in changed))
        self.assertTrue(any(x > 0 for x, _, _ in changed))
        unrelated_y = before["unchanged_fall"]["source"]["wall"][1] / 1000
        self.assertTrue(all(abs(-z - unrelated_y) > 1 for _, _, z in changed))

        distances = []
        for layout, (scene, _) in ((before, old), (after, new)):
            toe_x, toe_y, _ = layout["source"]["toe"]
            nx, ny = layout["source"]["outward"]
            debris = layout["debris"]
            instances = placed_nodes(scene, "Relocated fall")
            self.assertEqual(set(instances), {block["id"] for block in debris})
            pins = {p["id"]: p for p in layout["recipe"]["heroes"]}
            for block in debris:
                x, y = block["x_mm"] - toe_x, block["y_mm"] - toe_y
                node = instances[block["id"]]
                self.assertAlmostEqual(node["translation"][0] * 1000, block["x_mm"])
                self.assertAlmostEqual(-node["translation"][2] * 1000, block["y_mm"])
                if block["hero"]:
                    pin = pins[block["id"]]
                    self.assertAlmostEqual(x * nx + y * ny, pin["distance_mm"], delta=1)
                    self.assertAlmostEqual(-x * ny + y * nx, pin["lateral_mm"], delta=1)
                    self.assertEqual((block["pitch_deg"], block["roll_deg"]),
                                     (pin["pitch_deg"], pin["roll_deg"]))
            distances.append(max((d["x_mm"] - toe_x) * nx + (d["y_mm"] - toe_y) * ny
                                 for d in debris if not d["hero"]))
        self.assertGreater(distances[1], distances[0] + 2000)
