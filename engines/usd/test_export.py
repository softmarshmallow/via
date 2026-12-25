"""Check the OpenUSD export on a small made-up build, and on any builds given as arguments.

    python3 engines/usd/test_export.py
    uv run --no-project --with usd-core==26.11 python engines/usd/test_export.py [BUILD ...]

The first form needs only the standard library. The second also opens every stage with the official
USD library, runs its validators and compares the scene with the glTF export of the same build.
usd-core has no Windows ARM64 build, so the made-up build's files are pinned by a digest: what every
system must write is what the official library has read.
"""

import base64
from array import array
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

try:
    from pxr import Usd, UsdGeom, UsdShade, UsdValidation
except ImportError:
    Usd = None

EXPORTER = Path(__file__).resolve().parent / "export.py"
usd = SimpleNamespace(**runpy.run_path(str(EXPORTER)))
FORMS = ("usda", "usdc", "usdz")
APPLE_CHECKER = Path("/usr/bin/usdchecker")  # a second reader, on a Mac with its developer tools
BUILDS = []
DIGEST = "f3a4f6440d52fc6b93c3aaf12b134fea08aeaa21069098a90338af9a6e93f19e"  # of the three forms in turn


# ------------------------------------------------------------------------------ a small build


PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6"
                       "kgAAAABJRU5ErkJggg==")
QUAD = [0, 0, 0, 1, 0, 0, 1, 2, 0, 0, 2, 0]
RING = [[1, 1], [3, 1], [3, 3], [1, 3]]


def npy(path, descr, shape, values):
    head = f"{{'descr': '{descr}', 'fortran_order': False, 'shape': {tuple(shape)}, }}"
    head += " " * (-(len(head) + 11) % 64) + "\n"
    values = array({"<f4": "f", "<i4": "i", "|u1": "B"}[descr], values)
    path.write_bytes(b"\x93NUMPY\x01\x00" + struct.pack("<H", len(head)) + head.encode() + usd.raw(values))


def data_uri(data):
    return "data:;base64," + base64.b64encode(data).decode()


def model(nodes, meshes, **extra):
    """A glTF file as text. A mesh is a list of (attributes, indices, extra keys), an attribute
    (type, array code, values, extra keys)."""
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": nodes,
           "accessors": [], "bufferViews": [], **extra}
    data = bytearray()

    def view(packed, **more):
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(data), "byteLength": len(packed), **more})
        data.extend(packed + bytes(-len(packed) % 4))

    def accessor(at, kind, code, values, more=None):
        """Over the last view, from byte `at`."""
        doc["accessors"].append({
            "bufferView": len(doc["bufferViews"]) - 1, "byteOffset": at, "type": kind,
            "componentType": {"f": 5126, "H": 5123, "B": 5121}[code],
            "count": len(values) // usd.Model.SIZES[kind], **(more or {})})
        return len(doc["accessors"]) - 1

    def primitive(attributes, indices, more):
        """Its attributes share one view, vertex after vertex, as many programs write them."""
        rows, starts = [b""] * (len(attributes["POSITION"][2]) // 3), []
        for _, code, values, *_ in attributes.values():
            starts.append(len(rows[0]))
            packed = usd.raw(array(code, values))
            size = len(packed) // len(rows)
            rows = [row + packed[k * size:(k + 1) * size] + bytes(-size % 4) for k, row in enumerate(rows)]
        view(b"".join(rows), byteStride=len(rows[0]))
        out = {"attributes": {k: accessor(at, *v) for at, (k, v) in zip(starts, attributes.items())}, **more}
        if indices:
            view(usd.raw(array("H", indices)))
            out["indices"] = accessor(0, "SCALAR", "H", indices)
        return out

    doc["meshes"] = [{"name": name, "primitives": [primitive(*p) for p in rows]} for name, rows in meshes]
    doc["buffers"] = [{"byteLength": len(data), "uri": data_uri(data)}]
    return json.dumps(doc)


def fir():
    """A model with what trees bring: a cut-out picture under vertex colours, bark with colours alone,
    nodes that turn, stretch and share a name, and things the export has to say it leaves out."""
    leaves = {
        "POSITION": ("VEC3", "f", QUAD),
        "TEXCOORD_0": ("VEC2", "B", [0, 0, 255, 0, 255, 255, 0, 255], {"normalized": True}),
        "COLOR_0": ("VEC4", "f", [0.2, 0.6, 0.2, 1, 0.4, 0.6, 0.2, 0.5] * 2),
        "_SWAY": ("SCALAR", "f", [0, 1, 2, 3]),
    }
    pole = {
        "POSITION": ("VEC3", "f", QUAD),
        "NORMAL": ("VEC3", "f", [0, 0, 1] * 4),
        "COLOR_0": ("VEC3", "f", [0.5, 1, 1] * 4),
    }
    half = math.sqrt(0.5)
    return model(
        [{"name": "fir tree", "children": [1, 2], "rotation": [0, half, 0, half], "translation": [0, 1, 0]},
         {"name": "part", "mesh": 0, "scale": [1, 2, 1]},
         {"name": "part", "mesh": 1, "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 5, 0, 0, 1]}],
        [("leaves", [(leaves, [0, 1, 2, 0, 2, 3], {"material": 0})]),
         ("pole", [(pole, None, {"material": 1, "mode": 6}),
                   ({"POSITION": pole["POSITION"]}, [0, 1], {"mode": 1})])],
        materials=[
            {"name": "leaf", "alphaMode": "MASK", "alphaCutoff": 0.4, "doubleSided": True,
             "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0}},
            {"name": "wood", "pbrMetallicRoughness": {"baseColorFactor": [0.8, 0.5, 0.25, 1]},
             "extensions": {"KHR_materials_sheen": {}}}],
        textures=[{"source": 0}], images=[{"name": "leaf-spray", "uri": "leaf%20%28spray%29.png"}],
        extensionsUsed=["KHR_materials_sheen"])


def hamlet(root):
    """A build with a little of everything, and its pack: two chunks of ground, five placements, two
    spans, a generated mesh, a path, a region with a hole, a point and a footprint."""
    build, pack = root / "build", root / "pack"
    (build / "spans").mkdir(parents=True)
    pack.mkdir()
    (pack / "fir.gltf").write_text(fir())
    (pack / "leaf (spray).png").write_bytes(PNG)
    npy(build / "height.npy", "<f4", (3, 5), [0, 1, 2, 1, 0, 1, 2, 3, 2, 1, 0, 1, 4, 1, 0.1])
    npy(build / "cut.npy", "|u1", (2, 4), [0, 0, 0, 1, 0, 0, 0, 0])
    npy(build / "paint.npy", "|u1", (2, 3, 3), [255, 0, 0, 0, 55, 0, 0, 0, 0, 0, 255, 0, 0, 200, 0, 0, 0, 0])

    # Rows by chunk, then asset, as a build orders them. Two of the names differ only in their marks.
    rows = [("lots.r1", 4250, 2000, 0.1, 359999, 0.75, 0.5), ("lots#r1", 1000, 1000, 0.5, 0, 1, 1),
            ("lots#r1.a", 2500, 1, 1.25, 90000, 1.5, 1), ("fir", 7999, 3999, 2, 45000, 1, 1),
            ("lots_x23_r1", 6000, 500, 3, 180000, 1, 0.25)]
    columns = ("x", "y", "z", "face", "scale", "tint")
    for k, key in enumerate(columns, 1):
        npy(build / f"{key}.npy", "<i4" if key in ("x", "y", "face") else "<f4", (5,), [row[k] for row in rows])
    (build / "names.txt").write_bytes("".join(row[0] + "\n" for row in rows).encode())

    triangle = {"POSITION": ("VEC3", "f", [0, 0, 0, 1, 0, 0, 1, 0, -1]), "NORMAL": ("VEC3", "f", [0, 1, 0] * 3)}
    (build / "pond.glb").write_text(model([{"name": "pond", "mesh": 0, "translation": [3, 1, -2]}],
                                          [("pond", [(triangle, [0, 1, 2], {})])]))
    ends = {"from": "a.top", "to": "b.top"}
    stretched = [1.5, 0.5, 0, 1, 0.5, 1.5, 0, 2, 0, 0, 1, 3]  # along a diagonal, which glTF needs two nodes for
    (build / "spans/spans.json").write_text(json.dumps({
        "format": "via.linear-spans/1", "gaps": ["gate"], "assets": {}, "members": {
            "rail#1": {"kind": "stock", "asset": "fir", "transform": stretched, **ends},
            "wire": {"kind": "cord", "points": [[1, 1, 3], [2, 1, 2.5], [3, 1, 3]], **ends}}}))

    made = {"authority": "made", "layer": "land"}
    region = [{"outer": RING, "holes": [[[1.5, 1.5], [1.5, 2], [2, 2]]]}]
    (build / "features.json").write_text(json.dumps({
        "features": [
            {"name": "lane", "kind": "path", "shape": "path", "points": [[-1, 1, None], [2, 1, 1.5], [6, 3, 2]],
             "attrs": {"note": "say \"hi\"\\\n", "width": 3}, **made},
            {"name": "green.a", "kind": None, "shape": "region", "pieces": region, "attrs": {}, **made},
            {"name": "well", "kind": "point", "shape": "point", "at": [2, 2, None], "attrs": {}, **made}],
        "footprints": [{"instance": "lots#r1", "pieces": [{"outer": RING, "holes": []}]}]}))

    plain = {"collision": "none", "files": []}
    (build / "manifest.json").write_text(json.dumps({
        "format": "via-build-1", "world": "hamlet", "id": "made up", "seed": "00ff",
        "frame": {"extent": [0, 0, 8, 4], "posts": [5, 3], "resolution": 2},
        "chunks": [
            {"at": [0, 0], "posts": [0, 0, 2, 2], "instances": {"fir": [0, 1], "hut": [1, 1], "north.shed": [2, 2]},
             "weights": {"paint": {"file": "paint.npy", "materials": ["grass", "clay"]}}},
            {"at": [1, 0], "posts": [2, 0, 4, 2], "instances": {"hut": [4, 1]},
             "weights": {"paint": {"file": None, "materials": []}}}],
        "fields": {"height": {"role": "surface", "file": "height.npy", "cut": "cut.npy"},
                   "paint": {"role": "material", "type": "weights"}, "wet": {"role": "keep_out"}},
        "materials": {"grass": {"colour": [0.1, 0.4, 0.1]}, "clay": {"file": "clay.png"}},
        "assets": {
            "fir": {"source": "model", "files": [{"path": "fir.gltf"}, {"path": "fir_low.gltf"}], "collision": "hull",
                    "bounds": [0, 0, 0, 1, 1, 1], "to_asset": [-1, 0, 0, 0.5, 0, 0, 1, 0, 0, 1, 0, -0.25]},
            "hut": {"source": "primitive", "primitive": "cone", "bounds": [-1, -1, 0, 1, 1, 2],  # round: it needs sines
                    "colour": [0.9, 0.5, 0.1], **plain},
            "north.shed": {"source": "engine", "bounds": [0, 0, 0, 1, 2, 3], **plain}},
        "instances": {"count": len(rows), "names": "names.txt", **{k: f"{k}.npy" for k in columns}},
        "exports": {"rails": {"output": "linear_spans", "folder": "spans/"},
                    "chart": {"output": None, "folder": "chart/"}},
        "outputs": {"bookmark": ["well", "green.a"]}, "locations": {"pack_root": "../pack"},
        "meshes": [{"name": "pond.top", "file": "pond.glb", "feature": "pond", "surface": "top", "collides": False,
                    "triangles": 1}]}))
    return build


# ------------------------------------------------------------------------------ the standard library alone


class ExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.work = Path(folder.name)
        cls.build = hamlet(cls.work)
        cls.said = {form: usd.export(str(cls.build), str(cls.work / f"hamlet.{form}")) for form in FORMS}
        cls.text = (cls.work / "hamlet.usda").read_text(encoding="utf-8")

    def prim(self, *path):
        """The text of one prim, from its first line to the brace that closes it."""
        text = self.text
        for name in path:
            text = re.search(rf'^( *)(def \w+|class) "{name}".*?^\1}}$', text, re.M | re.S)[0]
        return text

    def test_no_two_names_share_a_prim(self):
        names = ["".join(letters) for n in range(1, 8) for letters in product("x2e_.#", repeat=n)]
        prims = {usd.prim_name(name): name for name in names}
        self.assertEqual(len(prims), len(names))
        for prim, name in prims.items():
            self.assertRegex(prim, r"\A[A-Za-z_][A-Za-z0-9_]*\Z")
            self.assertEqual(usd.via_name(prim), name)
        self.assertEqual(usd.prim_name("bays#r3"), "bays_x23_r3")

    def test_every_placement_keeps_its_name_and_place(self):
        for name, prim, at, turn, scale in (
                ("lots#r1", "lots_x23_r1", "(1, 1, 0.5)", 0, 1),
                ("lots#r1.a", "lots_x23_r1_x2e_a", "(2.5, 0.001, 1.25)", -90, 1.5),
                ("lots.r1", "lots_x2e_r1", "(4.25, 2, 0.10000000149011612)", -359.999, 0.75),
                ("lots_x23_r1", "lots_x5f_x23_r1", "(6, 0.5, 3)", -180, 1),
                ("fir", "fir", "(7.999, 3.999, 2)", -45, 1)):
            body = self.prim("hamlet", "instances", prim)
            self.assertIn(f'custom string via:instance = "{name}"\n', body)
            self.assertIn(f"double3 xformOp:translate = {at}\n", body)
            self.assertIn(f"float3 xformOp:rotateXYZ = (0, 0, {turn})\n", body)
            self.assertIn(f"float3 xformOp:scale = ({scale}, {scale}, {scale})\n", body)
            self.assertIn("instanceable = true", body)
            self.assertEqual(f'displayName = "{name}"' in body, name != prim)
        self.assertEqual(self.text.count("instanceable = true"), 6)  # five placements and the stock span
        self.assertEqual(self.said["usdc"]["prototypes"], 5)  # the shed, and two tints each of fir and hut

    def test_a_material_carries_what_usd_can_say(self):
        fir = self.prim("_prototypes", "fir")
        self.assertIn("float4 inputs:scale = (0.3, 0.6, 0.2, 1)", fir)  # the average of the leaves' own colours
        self.assertIn('token inputs:sourceColorSpace = "sRGB"', fir)
        self.assertIn("float inputs:opacityThreshold = 0.4", fir)
        self.assertRegex(fir, r"inputs:opacity\.connect = <.*/looks/leaf/opacity\.outputs:a>")
        self.assertIn("texCoord2f[] primvars:st = [(0, 1), (1, 1), (1, 0), (0, 0)]", fir)
        self.assertIn("primvars:displayColor = [(0.4, 0.5, 0.25), ", fir)  # the wood's colour times the vertices'
        self.assertIn("primvars:displayColor = [(0.2, 0.25, 0.125), ", self.prim("_prototypes", "fir_x2a_0_x2e_5"))

    def test_what_is_left_out_is_named(self):
        lost = [
            "collision shapes",
            "field wet",
            "lower-detail copies",
            "material clay: its texture",
            "model fir: extension KHR_materials_sheen",
            "model fir: points and lines",
            "model fir: vertex colours over a texture, drawn as their average",
            "model fir: vertex colours' opacity",
            "model fir: vertex data _SWAY",
            "step output chart",
        ]
        self.assertEqual([self.said[form]["not_carried"] for form in FORMS], [lost] * 3)
        listed = ", ".join(f'"{what}"' for what in lost)
        self.assertIn(f"custom string[] via:not_carried = [{listed}]\n", self.text)

    def test_text_keeps_quotes_and_line_ends(self):
        lane = self.prim("hamlet", "features", "lane")
        self.assertIn(r'via:attrs = "{\"note\":\"say \\\"hi\\\"\\\\\\n\",\"width\":3}"', lane)

    def test_same_build_same_bytes(self):
        digest = hashlib.sha256()
        for form in FORMS:
            again = self.work / f"again.{form}"
            usd.export(str(self.build), str(again))
            self.assertEqual(again.read_bytes(), (self.work / f"hamlet.{form}").read_bytes())
            digest.update(again.read_bytes())
        self.assertEqual(digest.hexdigest(), DIGEST,
                         "The files changed. Run the second command at the top of this file, then pin the new digest.")

    def test_a_package_can_be_read_in_place(self):
        path = self.work / "hamlet.usdz"
        data = path.read_bytes()
        with zipfile.ZipFile(path) as z:
            entries = z.infolist()
            self.assertIsNone(z.testzip())
        self.assertEqual([re.sub("_[0-9a-f]{12}", "", e.filename) for e in entries],
                         ["hamlet.usdc", "textures/leaf_spray.png"])
        for e in entries:
            name, extra = struct.unpack_from("<HH", data, e.header_offset + 26)
            self.assertEqual(e.compress_type, zipfile.ZIP_STORED)
            self.assertEqual((e.header_offset + 30 + name + extra) % 64, 0)
        self.assertEqual((self.work / entries[1].filename).read_bytes(), PNG)

    def test_a_refusal_leaves_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            build = hamlet(Path(folder))
            (Path(folder) / "pack/fir.gltf").unlink()
            for args, code in ((["--out", "x.usdc"], 1), (["--out", "x.usdz"], 1), (["--out", "x.glb"], 2), ([], 2)):
                run = subprocess.run([sys.executable, "-ISB", str(EXPORTER), str(build), *args], cwd=folder,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
                self.assertEqual(run.returncode, code, run.stderr)
                self.assertIn("export.py: ", run.stderr)
            self.assertEqual(sorted(p.name for p in Path(folder).iterdir()), ["build", "pack"])

    def test_a_world_too_large_for_a_package(self):
        with patch("zipfile.ZIP64_LIMIT", 1000), self.assertRaisesRegex(usd.Refused, "write .usdc"):
            usd.export(str(self.build), str(self.work / "large.usdz"))
        self.assertEqual(list(self.work.glob("large*")), [])

    def test_the_ways_gltf_stores_numbers(self):
        file = usd.Model.__new__(usd.Model)
        file.title = "model"
        file.buffers = [struct.pack("<3hH3hHH2x3f", 32767, 0, -32768, 7, 0, 16384, 1, 7, 1, 4, 5, 6)]
        file.doc = {
            "bufferViews": [{"buffer": 0, "byteStride": 8}, {"buffer": 0, "byteOffset": 16},
                            {"buffer": 0, "byteOffset": 20}],
            "accessors": [
                {"bufferView": 0, "componentType": 5122, "normalized": True, "count": 2, "type": "VEC3"},
                {"componentType": 5126, "count": 3, "type": "VEC3", "sparse": {
                    "count": 1, "indices": {"bufferView": 1, "componentType": 5123}, "values": {"bufferView": 2}}}]}
        # Other data lies between the first accessor's rows. The second gives one row, and the rest are 0.
        self.assertEqual(file.numbers(0), array("f", [1, 0, -1, 0, 16384 / 32767, 1 / 32767]))
        self.assertEqual(file.numbers(1), array("f", [0, 0, 0, 4, 5, 6, 0, 0, 0]))
        self.assertEqual(list(file.corners({"mode": 5}, 5)), [0, 1, 2, 1, 3, 2, 2, 3, 4])  # a strip
        self.assertEqual(list(file.corners({"mode": 6}, 4)), [0, 1, 2, 0, 2, 3])  # a fan
        self.assertIsNone(file.corners({"mode": 1}, 4))

    def test_files_and_data_a_model_names(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "leaf (old) 5%.png").write_bytes(b"\x01\x02")
            for uri in ("leaf%20%28old%29%205%25.png", "data:;base64,AQI=", "data:;base64,AQI", "data:,%01%02"):
                self.assertEqual(usd.gltf._uri(str(Path(folder) / "model.gltf"), uri), b"\x01\x02", uri)

    def test_packed_integers_read_back(self):
        for values in ([7], [0] * 5, [3, -1, 300, -70000, 70000, 70001, 70002], list(range(50)), [2**31 - 1, 0, 5]):
            data = usd.packed_ints(array("i", values))
            body = data[2 if data[1] < 0xF0 else 3:]  # after the chunk count and the length of one literal run
            common, = struct.unpack_from("<i", body)
            at, last, read = 4 + (len(values) + 3) // 4, 0, []
            for k in range(len(values)):
                size = (0, 1, 2, 4)[body[4 + k // 4] >> 2 * (k % 4) & 3]
                last += int.from_bytes(body[at:at + size], "little", signed=True) if size else common
                at += size
                read.append(last)
            self.assertEqual((read, at), (values, len(body)))


# ------------------------------------------------------------------------------ with the official USD library


def times(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def moved(m, p):
    return tuple(m[r][0] * p[0] + m[r][1] * p[1] + m[r][2] * p[2] + m[r][3] for r in range(3))


Y_UP = [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]]  # Via's axes to glTF's
Z_UP = [list(row) for row in zip(*Y_UP)]


def gltf_scene(path):
    """What the glTF export holds, by group and name: a transform in Via's axes, and a function giving
    the triangles' corners in the world."""
    doc, (data,) = usd.gltf.read_gltf(str(path))
    nodes, scene = doc["nodes"], {}

    def values(index):
        a = doc["accessors"][index]
        view, size = doc["bufferViews"][a["bufferView"]], usd.Model.SIZES[a["type"]]
        row = struct.Struct("<" + {5123: "H", 5125: "I", 5126: "f"}[a["componentType"]] * size)
        start, step = view.get("byteOffset", 0) + a.get("byteOffset", 0), view.get("byteStride", row.size)
        rows = [row.unpack_from(data, start + step * k) for k in range(a["count"])]
        return rows if size > 1 else [value for value, in rows]

    def local(n):
        if "matrix" in n:
            return [[n["matrix"][4 * c + r] for c in range(4)] for r in range(4)]
        m = usd.trs(n.get("translation", (0, 0, 0)), n.get("rotation", (0, 0, 0, 1)), n.get("scale", (1, 1, 1)))
        return [m[0:4], m[4:8], m[8:12], [0, 0, 0, 1]]

    def corners(node, m):
        out = []
        for p in doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
            mode, points = p.get("mode", 4), [moved(m, q) for q in values(p["attributes"]["POSITION"])]
            order = values(p["indices"]) if "indices" in p else range(len(points))
            if mode == 6:
                order = [v for k in range(1, len(order) - 1) for v in (0, k, k + 1)]
            out += [points[k] for k in order] if mode > 3 else []
        for c in node.get("children", []):
            out += corners(nodes[c], times(m, local(nodes[c])))
        return out

    root = nodes[doc["scenes"][0]["nodes"][0]]
    for branch in (nodes[c] for c in root["children"]):
        above = times(Z_UP, times(local(root), local(branch)))
        for node in (nodes[c] for c in branch.get("children", [])):
            m, via = times(above, local(node)), node.get("extras", {}).get("via", {})
            group = "spans" if "from" in via else "instances" if "instance" in via else branch["name"]
            key = ("ground", branch["name"]) if group.startswith("c_") else (group, node["name"])
            scene[key] = times(m, Y_UP), lambda node=node, m=m: corners(node, m)
    return {key: value for key, value in scene.items() if key[0] in ("ground", "instances", "spans", "meshes")}


def usd_scene(stage):
    """The same, of the OpenUSD export."""
    cache, world, scene = UsdGeom.XformCache(), stage.GetDefaultPrim(), {}

    def matrix(prim):
        return [list(row) for row in zip(*cache.GetLocalToWorldTransform(prim))]

    def corners(prim):
        out = []
        for p in Usd.PrimRange(prim, Usd.TraverseInstanceProxies()):
            if p.IsA(UsdGeom.Mesh):
                # Through their memory: the library hands out an array's items one by one very slowly.
                m, points, order = matrix(p), *(memoryview(a.Get()).tolist() for a in (
                    UsdGeom.Mesh(p).GetPointsAttr(), UsdGeom.Mesh(p).GetFaceVertexIndicesAttr()))
                points = [moved(m, q) for q in points]
                out += [points[k] for k in order]
        return out

    for group in ("ground", "instances", "spans", "meshes"):
        for prim in world.GetChild(group).GetChildren() if world.GetChild(group) else ():
            scene[group, usd.via_name(prim.GetName())] = matrix(prim), lambda prim=prim: corners(prim)
    return scene


def findings(stage):
    validators = UsdValidation.ValidationRegistry().GetOrLoadAllValidators()
    return [e.GetMessage() for e in UsdValidation.ValidationContext(validators).Validate(stage)]


@unittest.skipIf(Usd is None, "usd-core is not installed")
class OfficialReaderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def check(self, build, forms):
        """Export a build as OpenUSD and as glTF, and compare every transform, and the triangles of the
        ground, the spans, the generated meshes and one placement of each prototype."""
        world = json.loads((build / "manifest.json").read_bytes())["world"]
        for form in forms:
            path = self.work / f"{world}.{form}"
            said = usd.export(str(build), str(path))
            stage = Usd.Stage.Open(str(path))
            # A model's own strength for its normal map is kept, though a validator would rather have 1.
            self.assertEqual([m for m in findings(stage) if "Normal Map" not in m], [])
            if APPLE_CHECKER.exists():
                run = subprocess.run([APPLE_CHECKER, path], capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual((UsdGeom.GetStageUpAxis(stage), UsdGeom.GetStageMetersPerUnit(stage)), ("Z", 1))

        usd.gltf.export(str(build), str(self.work / "world.glb"))
        ours, theirs, seen = usd_scene(stage), gltf_scene(self.work / "world.glb"), set()
        self.assertEqual(ours.keys(), theirs.keys())
        self.assertEqual(sum(group == "instances" for group, _ in ours), said["instances"])
        for (group, name), (matrix, corners) in ours.items():
            others, their_corners = theirs[group, name]
            if group != "spans":  # glTF needs two nodes for a stretched span: there the triangles decide
                for a, b in zip(matrix, others):
                    self.assertLess(math.dist(a, b), 1e-6, name)
            prim = stage.GetDefaultPrim().GetChild(group).GetChild(usd.prim_name(name))
            shape = str(prim.GetPrototype().GetPath()) if group == "instances" else name
            if shape in seen:
                continue
            seen.add(shape)
            corners, their_corners = corners(), their_corners()
            self.assertEqual(len(corners), len(their_corners), name)
            self.assertLess(max(map(math.dist, corners, their_corners), default=0), 1e-5, name)
        return stage

    def test_the_validators_can_fail(self):
        stage = Usd.Stage.CreateInMemory()
        UsdGeom.Mesh.Define(stage, "/mesh")
        self.assertTrue(findings(stage))

    def test_a_made_up_build(self):
        stage = self.check(hamlet(self.work), FORMS)
        fir = stage.GetPrimAtPath("/hamlet/instances/lots_x2e_r1")
        about = [fir.GetAttribute(f"via:{key}").Get() for key in ("instance", "asset", "tint")]
        self.assertEqual(about, ["lots.r1", "fir", 0.5])
        for prim in stage.Traverse(Usd.TraverseInstanceProxies()):
            if prim.IsA(UsdGeom.Mesh):
                self.assertTrue(UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0], prim.GetPath())
        text, binary = (Usd.Stage.Open(str(self.work / f"hamlet.{form}")) for form in ("usda", "usdc"))
        self.assertEqual(text.GetRootLayer().ExportToString(), binary.GetRootLayer().ExportToString())

    def test_a_layer_over_the_export(self):
        """An edit kept in a file of its own finds a thing by its name, or reaches every copy of an asset."""
        self.check(hamlet(self.work), ["usdc"])
        stage = Usd.Stage.CreateNew(str(self.work / "edits.usda"))
        stage.GetRootLayer().subLayerPaths.append("./hamlet.usdc")
        hut, shed = (stage.GetPrimAtPath(f"/hamlet/instances/{prim}") for prim in ("lots_x23_r1", "lots_x23_r1_x2e_a"))
        hut.GetAttribute("xformOp:translate").Set((5, 1, 0))
        UsdGeom.Mesh(stage.GetPrimAtPath("/_prototypes/hut/cone")).CreateDisplayColorAttr([(1, 0, 0)])
        self.assertEqual(tuple(UsdGeom.XformCache().GetLocalToWorldTransform(hut).ExtractTranslation()), (5, 1, 0))
        self.assertEqual(UsdGeom.Mesh(hut.GetChild("cone")).GetDisplayColorAttr().Get()[0], (1, 0, 0))
        self.assertIsNone(UsdGeom.Mesh(shed.GetChild("box")).GetDisplayColorAttr().Get())

    def test_given_builds(self):
        for build in BUILDS:
            with self.subTest(build):
                self.check(Path(build), ["usdc"])


if __name__ == "__main__":
    BUILDS = sys.argv[1:]
    if BUILDS and Usd is None:
        sys.exit("Comparing builds needs usd-core: use the second command at the top of this file.")
    unittest.main(argv=sys.argv[:1])
