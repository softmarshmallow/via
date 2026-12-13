"""Check the exported glTF of the public linear-spans example, including source model nodes."""

import json
import math
from pathlib import Path
import struct
import sys
import tempfile
import unittest


def transform(matrix, point):
    return tuple(sum(matrix[4 * col + row] * v for col, v in enumerate((*point, 1))) for row in range(3))


def world_point(doc, parents, node, point):
    while node is not None:
        entry = doc["nodes"][node]
        if "matrix" in entry:
            point = transform(entry["matrix"], point)
        else:
            if "scale" in entry or "rotation" in entry:
                raise AssertionError("fixture model or wire has unexpected TRS")
            point = tuple(a + b for a, b in zip(point, entry.get("translation", (0, 0, 0))))
        node = parents.get(node)
    return point


class LinearSpanTests(unittest.TestCase):
    def test_diagonal_stock_is_two_decomposable_transforms(self):
        from export import span_matrices

        # Stretch a 45 degree stock axis twice. A single matrix here would shear a glTF node.
        matrices = span_matrices([1.5, 0.5, 0, 1, 0.5, 1.5, 0, 2, 0, 0, 1, 3])
        self.assertEqual(len(matrices), 2)
        for matrix in matrices:
            axes = [matrix[4*i:4*i+3] for i in range(3)]
            for i, j in ((0, 1), (1, 2), (2, 0)):
                self.assertAlmostEqual(sum(x*y for x, y in zip(axes[i], axes[j])), 0)
        point = (1, 3, -2)
        for matrix in reversed(matrices):
            point = transform(matrix, point)
        self.assertLess(math.dist(point, (3.5, 6, -5.5)), 1e-8)

    def test_exported_bearings_and_wire(self):
        from export import export, read_gltf

        if len(BUILDS) != 2:
            self.skipTest("pass BASE_BUILD RAISED_BUILD for linear-spans")
        for build in BUILDS:
            build = Path(build)
            with tempfile.TemporaryDirectory() as work:
                path = Path(work) / "world.glb"
                export(build, path)
                gltf, buffers = read_gltf(path)
            self.check_scene(build, gltf, buffers)

    def check_scene(self, build, gltf, buffers, prefix=""):
        """Also exercise already exported scenes without importing the source exporter."""
        manifest = json.loads((build / "manifest.json").read_bytes())
        self.assertNotIn("rail", manifest["assets"])
        attrs = {f["name"]: f["attrs"] for f in json.loads((build / "features.json").read_bytes())["features"]}
        nodes = gltf["nodes"]
        parents = {child: i for i, node in enumerate(nodes) for child in node.get("children", [])}
        group = next(node for node in nodes if node["name"] == "LinearSpans")
        items = {nodes[i]["name"]: i for i in group["children"]}
        expected = ["rail_ab", "rail_bc", "upper_ab", "upper_bc", "wire_bc", "wire_cd"]
        self.assertCountEqual([nodes[i]["name"] for i in group["children"]], [prefix + k for k in expected])
        entry, = [e for e in manifest["exports"].values() if e["output"] == "linear_spans"]
        assembly = json.loads((build / entry["folder"] / "spans.json").read_bytes())
        self.assertEqual(assembly["gaps"], [prefix + "opening", prefix + "upper_opening"])
        self.assertEqual(assembly["members"].keys(), items.keys())
        if prefix:
            self.assertEqual(assembly["assets"]["rail"]["pack"], prefix.removesuffix("."))
            self.assertIn(prefix.removesuffix("."), manifest["locations"]["pack_roots"])
        for key, i in items.items():
            meta = nodes[i]["extras"]["via"]
            self.assertEqual(meta["instance"], key)
            endpoints = []
            for field, name in (("start", "from"), ("end", "to")):
                self.assertEqual(meta[name], attrs[key][field]["name"])
                x, y, z = attrs[key][field]["at"]
                endpoints.append((x, z, -y))
            if not key.startswith(prefix + "wire_"):
                self.assertEqual(meta["asset"], "rail")
                # An off-axis point checks roll and scale as well as the two bearings.
                t = assembly["members"][key]["transform"]
                x, y, z = (sum(t[j + k] * v for k, v in enumerate((1, 0.05, 0.12, 1))) for j in (0, 4, 8))
                probe = world_point(gltf, parents, i, (1, 0.12, -0.05))
                self.assertLess(math.dist(probe, (x, z, -y)), 0.001)
                source = nodes[nodes[i]["children"][0]]
                actual = {nodes[j]["name"]: j for j in source["children"]}
                for marker, want in zip(("mount_near", "mount_far"), endpoints):
                    p = world_point(gltf, parents, actual[marker], (0, 0, 0))
                    self.assertLess(math.dist(p, want), 0.001)
                model = nodes[actual["timber"]]
                primitive = gltf["meshes"][model["mesh"]]["primitives"][0]
                self.assertIn("POSITION", primitive["attributes"])
                self.assertIn("material", primitive)
                continue
            prim = gltf["meshes"][nodes[i]["mesh"]]["primitives"][0]
            self.assertEqual(prim["mode"], 3)
            accessor = gltf["accessors"][prim["attributes"]["POSITION"]]
            self.assertEqual(accessor["count"], 3)
            view = gltf["bufferViews"][accessor["bufferView"]]
            start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
            buf = buffers[view["buffer"]]
            actual = [world_point(gltf, parents, i, struct.unpack_from("<3f", buf, start+12*j)) for j in range(3)]
            mid = [(a+b)*0.5 for a,b in zip(*endpoints)]
            mid[1] -= attrs[key]["sag"]
            for p, want in zip(actual, (endpoints[0], mid, endpoints[1])):
                self.assertLess(math.dist(p, want), 0.001)


BUILDS = []
if __name__ == "__main__":
    BUILDS = sys.argv[1:]
    unittest.main(argv=sys.argv[:1])
