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
from contextlib import redirect_stdout
import hashlib
import io
from itertools import product
import json
import math
import os
from pathlib import Path
import re
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile
import tracemalloc
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

try:
    from pxr import Sdf, Usd, UsdGeom, UsdShade, UsdUtils, UsdValidation
except ImportError:
    Usd = None

EXPORTER = Path(__file__).resolve().parent / "export.py"
usd = SimpleNamespace(**runpy.run_path(str(EXPORTER)))
FORMS = ("usda", "usdc", "usdz")
APPLE_CHECKER = Path("/usr/bin/usdchecker")  # a second reader, on a Mac with its developer tools
BUILDS = []
DIGEST = "ad7a2fd5dc4c85cf66ca9e3e0480e8ccd80396ba46bdc7bdaf1bfaa5732ca0ea"  # of the three forms in turn


# ------------------------------------------------------------------------------ a small build


PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6"
                       "kgAAAABJRU5ErkJggg==")
QUAD = [0, 0, 0, 1, 0, 0, 1, 2, 0, 0, 2, 0]
FACE = [0, 0, 0, 1, 0, 0, 1, 0, -1]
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
    for image in doc.get("images", []):
        if "bufferView" in image:  # given as its bytes
            view(image["bufferView"])
            image["bufferView"] = len(doc["bufferViews"]) - 1
    doc["buffers"] = [{"byteLength": len(data), "uri": data_uri(data)}]
    return json.dumps(doc)


def patches(*colours, **more):
    """A primitive in triangles that share no vertex: a colour for each, and where a picture lies on them."""
    n = len(colours)
    return {"POSITION": ("VEC3", "f", [v for k in range(n) for v in (0, k / n, 0, 1, k / n, 0, 1, (k + 1) / n, 0)]),
            "TEXCOORD_0": ("VEC2", "f", [0, 0, 1, 0, 1, 1] * n),
            "COLOR_0": ("VEC4", "B", [v for rgb in colours for v in (*rgb, 255) * 3], {"normalized": True})}, None, more


CONES = (51, 153, 51), (204, 51, 51), (51, 153, 60)  # the last nearly as the first
PICTURE = {"name": "cone", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}


def fir():
    """A model with what trees bring: a cut-out picture under vertex colours, bark with colours alone, parts of
    several colours under one picture and a white one, nodes that turn, stretch and share a name, and things the
    export has to say it leaves out."""
    leaves = {
        "POSITION": ("VEC3", "f", QUAD),
        "TEXCOORD_0": ("VEC2", "B", [0, 0, 255, 0, 255, 255, 0, 255], {"normalized": True}),
        "COLOR_0": ("VEC4", "f", [0.2, 0.6, 0.2, 1, 0.4, 0.6, 0.2, 0.5] * 2),
        "_SWAY": ("SCALAR", "f", [0, 1, 2]),  # one too few, of what is not carried
    }
    pole = {
        "POSITION": ("VEC3", "f", QUAD),
        "NORMAL": ("VEC3", "f", [0, 0, 1] * 4),
        "COLOR_0": ("VEC3", "f", [0.5, 1, 1] * 4),
    }
    half = math.sqrt(0.5)
    return model(
        [{"name": "fir tree", "children": [1, 2, 3], "rotation": [0, half, 0, half], "translation": [0, 1, 0]},
         {"name": "part", "mesh": 0, "scale": [1, 2, 1]},
         {"name": "part", "mesh": 1, "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 5, 0, 0, 1]},
         {"name": "top", "mesh": 2}],
        [("leaves", [(leaves, [0, 1, 2, 0, 2, 3], {"material": 0})]),
         ("pole", [(pole, None, {"material": 1, "mode": 6, "targets": [{}]}),
                   ({"POSITION": pole["POSITION"]}, [0, 1], {"mode": 1})]),
         ("cones", [patches(*CONES, material=2), patches((255, 255, 255), material=2)])],
        asset={"version": "2.0", "copyright": NOTICE},
        materials=[
            {"name": "leaf", "alphaMode": "MASK", "alphaCutoff": 0.4, "doubleSided": True,
             "occlusionTexture": {"index": 0},
             "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0}},
            {"name": "wood", "pbrMetallicRoughness": {"baseColorFactor": [0.8, 0.5, 0.25, 1]},
             "extensions": {"KHR_materials_sheen": {}}}, PICTURE],
        textures=[{"source": 0}], images=[{"name": "leaf-spray", "uri": "leaf%20%28spray%29.png"}],
        extensionsUsed=["KHR_materials_sheen"], animations=[{}], cameras=[{}], skins=[{}],
        scenes=[{"nodes": [0]}, {"nodes": [2], "extras": {"season": "winter"}}])


def fir_low(picture=PNG + b"lamp"):
    """Its coarser copy, with a material that uses every kind of picture a glTF material may, and a node
    turned about two axes."""
    face = {"POSITION": ("VEC3", "f", FACE), "NORMAL": ("VEC3", "f", [0, 1, 0] * 3)}
    green = {**face, "COLOR_0": ("VEC3", "f", [0.5, 1, 0.25] * 3)}
    lit = {**face, "TEXCOORD_0": ("VEC2", "f", [0, 0, 1, 0, 1, 1]), "TEXCOORD_1": ("VEC2", "f", [0, 0, 2, 0, 2, 2])}
    lamp = {"name": "lamp", "alphaMode": "BLEND", "emissiveFactor": [1, 0.5, 0], "emissiveTexture": {"index": 0},
            "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": 2}},
            "normalTexture": {"index": 0, "scale": 0.5, "texCoord": 1},
            "occlusionTexture": {"index": 0, "strength": 0.25},
            "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 0.5, 0.5], "metallicFactor": 0.5, "roughnessFactor": 0.75,
                                     "metallicRoughnessTexture": {"index": 0}}}
    turned = {"rotation": [0.5, -0.5, 0.5, 0.5], "scale": [1, 2, 3], "translation": [4, 5, 6]}
    return model([{"name": "fir", "mesh": 0}, {"name": "fir", "mesh": 1, **turned}],
                 [("fir", [(green, None, {"material": 0}), (lit, None, {"material": 1})]),
                  ("cones", [patches(*CONES, material=2)])],
                 asset={"version": "2.0", "copyright": NOTICE},
                 materials=[{"name": "leaf"}, lamp, PICTURE], textures=[{"source": 0, "sampler": 0}],
                 samplers=[{"wrapS": 33071, "wrapT": 33648, "magFilter": 9728}],
                 images=[{"bufferView": picture}],
                 extensionsUsed=["KHR_materials_emissive_strength"], scenes=[{"nodes": [0, 1]}])


CHAPTER = Path(__file__).resolve().parents[2] / "spec" / "usd.md"
NOTICE = "\u00a9 2026 Ann, CC BY 4.0"
# What Via passes through unread: a value of every kind.
ATTRS = {
    "big": 5000000000, "days": ["mon", "tue"], "empty": [], "exact": [9007199254740993, 0.5], "gone": None,
    "grade": 0.5, "lit": True, "max-speed": 30, "mixed": [1, "a"], "nested": {"a:b": {"1st": [1, 2]}, "none": {}},
    "note": "say \"hi\"\\\n", "seeds": [(-1) ** k * (2147483647 - 1000003 * k) for k in range(20)], "sizes": [1, 2.5],
    "unnamed": {"in": {"": 7, "x": 1}}, "width": 3, "zero": "a\0b", "zeros": ["a\0b", "c"]}
VIEW = {"eye_height": 1.7, "toward": {"at": [2, 1, 1], "name": "well"}}
THINGS = {  # by name: asset, x and y in millimetres, z, bearing in thousandths of a degree, scale, tint
    "cottage": ("hut", -1000, 1000, 0.5, 0, 1, 1),
    "north.gate": ("north.post", 1000, 2000, 0.1, 270000, 2, 1),
    "old_oak": ("oak", 2500, 3000, 0.25, 30000, 1, 1),
    "town.houses#lot_3": ("shed", -2500, 1, 1.25, 90000, 1.5, 1.25),
    "town.houses#lot_x2_y3": ("fir", -3750, 2000, 0.1, 359999, 0.75, 0.5),
    "trees#s8000_0_n1": ("fir", 3999, 3999, 2, 45000, 1, 1),
    "trees#s8000_1_n1": ("hut", 2000, 500, 3, 180000, 1, 0.305),
    "trees#s8000_2_n1": ("fir", 1000, 3000, 1, 0, 1, 2),
}


def height(i, j):
    """The ground at a post, counted from the origin: a place keeps its height when the world grows."""
    return (i * i + 3 * j) % 7 / 10


def hamlet(root, extent=(-4, 0, 4, 4), things=THINGS):
    """A build that uses every row of spec/usd.md, and its two packs. Posts are 2 m apart and a chunk is
    4 m wide, less at an edge that comes sooner. The land east of the origin has a quad cut away, the land
    west of it water and paint."""
    build, pack, north = root / "build", root / "pack", root / "north"
    for folder in ("fields", "weights", "instances", "meshes", "export/rails", "export/maps.chart/tiles"):
        (build / folder).mkdir(parents=True)
    pack.mkdir()
    north.mkdir()
    (pack / "fir.gltf").write_text(fir())
    (pack / "leaf (spray).png").write_bytes(PNG)
    (pack / "clay.png").write_bytes(PNG + b"clay")
    (pack / "fir_low.gltf").write_text(fir_low())
    face = {"POSITION": ("VEC3", "f", FACE), "NORMAL": ("VEC3", "f", [0, 1, 0] * 3)}
    post = json.loads(model([  # a part, its mirror image, and that one's
        {"name": "post", "mesh": 0, "children": [1]},
        {"name": "back", "mesh": 0, "scale": [-1, 1, 1], "children": [2]},
        {"name": "top", "mesh": 0, "scale": [-1, 1, 1], "translation": [0, 0, -2]}],
        [("post", [(face, [0, 1, 2], {})])], extras={}, cameras=[{}]))
    post["meshes"][0]["primitives"].insert(0, {"attributes": {"NORMAL": 1}})  # which glTF allows, and has no shape
    (north / "post.gltf").write_text(json.dumps(post))

    columns, rows = (range(extent[k] // 2, extent[k + 2] // 2 + 1) for k in (0, 1))
    for name, code, value in (("height", "<f4", height), ("indices", "<f4", lambda i, j: i + j / 2),
                              ("town.wet", "<f4", lambda i, j: i * j / 10),
                              ("water", "<f4", lambda i, j: 0.25 if i < 0 else height(i, j) - 1)):
        npy(build / f"fields/{name}.npy", code, (len(rows), len(columns)), [value(i, j) for j in rows for i in columns])
    npy(build / "fields/height.cut.npy", "|u1", (len(rows) - 1, len(columns) - 1),
        [i == 1 and j == 0 for j in rows[:-1] for i in columns[:-1]])
    npy(build / "fields/pond.deck.npy", "<f4", (2, 2), [1, 1.5, 0, 2])
    npy(build / "fields/pond.deck.cover.npy", "|u1", (2, 2), [1, 1, 0, 1])

    # As a build orders them: the rows by chunk, then asset, then name.
    chunks, order, corners = [], [], [(i, j) for j in rows[:-1:2] for i in columns[:-1:2]]
    for i, j in corners:
        here, first = sorted((row[0], name) for name, row in things.items() if (row[1] // 4000, row[2] // 4000)
                             == (i // 2, j // 2)), len(order)
        order += [name for _, name in here]
        weights = {name: {"file": None, "materials": []} for name in ("mix", "paint")}
        if i < 0:
            weights = {"mix": {"file": f"weights/mix_{i}_{j}.npy", "materials": ["grass.wet", "indices"]},
                       "paint": {"file": f"weights/paint_{i}_{j}.npy", "materials": ["clay", "grass"]}}
            npy(build / weights["mix"]["file"], "|u1", (2, 3, 3), range(0, 180, 10))
            npy(build / weights["paint"]["file"], "|u1", (2, 3, 3),
                [255, 0, 0, 0, 55, 0, 0, 0, 0, 0, 255, 0, 0, 200, 0, 0, 0, 0])
        i0, j0, main = i - columns[0], j - rows[0], (i, j) == (0, 0)
        i1, j1 = min(i0 + 2, len(columns) - 1), min(j0 + 2, len(rows) - 1)
        chunks.append({
            "at": [i0 // 2, j0 // 2], "posts": [i0, j0, i1, j1],
            "bounds": [2 * i, 2 * j, 2 * (i1 + columns[0]), 2 * (j1 + rows[0])],
            "count": len(here), "groups": len({asset for asset, _ in here}), "triangles": 8, "digest": f"of {i} {j}",
            "instances": {asset: [first + k, sum(a == asset for a, _ in here)] for k, (asset, _) in
                          reversed(list(enumerate(here)))},
            "neighbours": [[(a - columns[0]) // 2, (b - rows[0]) // 2] for a, b in corners
                           if max(abs(a - i), abs(b - j)) == 2],
            "features": ["green.a", "lane", "pond", "view", "well"] if main else [], "weights": weights,
            "footprints": ["cottage"] if "cottage" in order[first:] else [],
            "meshes": ["pond.deck", "pond.edge", "pond.rim"] if main else []})
    names = ("x", "y", "z", "face", "scale", "tint")
    for k, key in enumerate(names, 1):
        npy(build / f"instances/{key}.npy", "<i4" if key in ("x", "y", "face") else "<f4", (len(order),),
            [things[name][k] for name in order])
    (build / "instances/names.txt").write_bytes("".join(name + "\n" for name in order).encode())

    for name in ("deck", "edge", "rim"):
        made = json.loads(model([{"name": f"pond.{name}", "mesh": 0, "translation": [3, 1, -2]}],
                                [(name, [(face, [0, 1, 2], {})])]))
        made["meshes"][0]["extras"] = {"via": {"feature": "pond", "surface": name}}  # as every build has it
        (build / f"meshes/pond.{name}.glb").write_text(json.dumps(made))
    ends = {"from": "a.top", "to": "b.top"}
    stretched = [1.5, 0.5, 0, 1, 0.5, 1.5, 0, 2, 0, 0, 1, 3]  # along a diagonal, which glTF needs two nodes for
    (build / "export/rails/spans.json").write_text(json.dumps({
        "format": "via.linear-spans/1", "gaps": ["gate"], "assets": {}, "members": {
            "rail#1": {"kind": "stock", "asset": "fir", "transform": stretched, **ends},
            "rail": {"kind": "cord", "points": [[1, 1, 3], [2, 1, 2.5], [3, 1, 3]], **ends}}}))
    (build / "export/maps.chart/map.json").write_text("{}")
    (build / "export/maps.chart/tiles/a.png").write_bytes(PNG)
    (build / "diagnostics.json").write_text('{"diagnostics": []}')
    (build / "changes.json").write_text('{"from": null}')

    made = {"authority": "made", "layer": "land"}
    region = [{"outer": RING, "holes": [[[1.5, 1.5], [1.5, 2], [2, 2]]]},
              {"outer": [[-3, 1], [-2, 1], [-2, 2]], "holes": [], "storey": 2}]
    (build / "features.json").write_text(json.dumps({
        "features": [
            {"name": "green.a", "kind": None, "shape": "region", "pieces": region, "attrs": {}, **made},
            {"name": "lane", "kind": "path", "shape": "path", "points": [[-5, 1, None], [2, 1, 1.5], [3, 3, 2]],
             "attrs": ATTRS, "mood": "calm", **made},
            {"name": "pond", "kind": "pond", "shape": "region", "pieces": region[:1], "attrs": {}, **made},
            {"name": "view", "kind": "bookmark", "shape": "point", "at": [-1, 3, 0.5], "attrs": VIEW, **made},
            {"name": "well", "kind": "point", "shape": "point", "at": [2, 2, None], "attrs": {}, **made}],
        "footprints": [{"instance": "cottage", "kind": "building", "pieces": [{"outer": RING, "holes": []}],
                        "attrs": {"taxon": "house"}, **made}] if "cottage" in things else []}))
    turns = {"face_a": 90000, "face_b": 270000, "turn": 0, "connector_a": "foot", "connector_b": "foot"}
    (build / "meets.json").write_text(json.dumps({"meets": [
        {"a": "lane.end", "b": "pond.start", "gap": 3, "x": 2.5, "y": 1, "z_a": 0.5, "z_b": 0.503, **turns},
        {"a": "lane.start", "b": "town.houses", "gap": 0, "x": 0, "y": 1, "z_a": 0, "z_b": 0, **turns},
        {"a": "north.gate.top", "b": "well", "gap": 0, "x": 1, "y": 2, "z_a": 1, "z_b": 1, **dict.fromkeys(turns)}],
        "tides": []}))

    whole = {"cover": None, "cut": None, "max": 2, "min": 0, "posts": None, "role": None, "tags": [], "taxon": None,
             "type": "scalar", "unit": "m"}
    asset = {
        "bounds": [0, 0, 0, 1, 1, 2], "collision": "none", "colour": [0.9, 0.5, 0.1], "files": [], "mounts": {},
        "footprint": [[0, 0], [1, 0], [1, 1]], "origin": [0, 0, 0], "params": {}, "primitive": None, "size": None,
        "solidity": "solid", "source": "model", "stand_in": False, "tags": [], "taxon": None,
        "to_asset": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0], "triangles": [1]}
    turned = {"to_asset": [-1, 0, 0, 0.5, 0, 0, 1, 0, 0, 1, 0, -0.25]}
    (build / "manifest.json").write_text(json.dumps({
        "format": "via-build-1", "world": "hamlet", "id": "made up", "seed": "00ff", "weather": "rain",
        "engine": {"epoch": 8, "name": "via"},
        "frame": {"axes": "x east, y north, z up", "bearing": "degrees clockwise from north", "chunk": 4,
                  "chunks": [len(columns) // 2, len(rows) // 2], "datum": "sea", "extent": list(extent),
                  "posts": [len(columns), len(rows)], "resolution": 2, "unit": "m"},
        "chunks": chunks,
        "fields": {
            "height": {**whole, "role": "surface", "taxon": "land", "file": "fields/height.npy",
                       "cut": "fields/height.cut.npy"},
            "indices": {**whole, "file": "fields/indices.npy"},
            "mix": {**whole, "type": "weights", "unit": "ratio"},
            "paint": {**whole, "type": "weights", "role": "material", "unit": "ratio"},
            "pond.deck": {**whole, "file": "fields/pond.deck.npy", "cover": "fields/pond.deck.cover.npy",
                          "posts": [-columns[0], -rows[0], 1 - columns[0], 1 - rows[0]]},
            "town.wet": {**whole, "file": "fields/town.wet.npy", "tags": ["damp", "mapped"]},
            "water": {**whole, "file": "fields/water.npy", "tags": ["water_level"]}},
        "materials": {
            "clay": {"colour": [0.5, 0.3, 0.2], "params": {"": 2}, "file": "clay.png", "digest": "c1a7", "repeat": 2.5},
            "grass": {"colour": [0.1, 0.4, 0.1], "params": {"grain size": 2}},
            "grass.wet": {"colour": None, "params": {}}, "indices": {"colour": None, "params": {}}},
        "assets": {
            "fir": {**asset, **turned, "collision": "hull",
                    "files": [{"digest": "f1", "path": "fir.gltf"},
                              {"digest": "f2", "path": "fir_low.gltf", "season": 1}],
                    "params": ATTRS, "taxon": "flora/fir", "tags": ["tall"], "triangles": [4, 1],
                    "mounts": {"top": {"at": [0.5, 0.25], "face": 90000, "rise": 2, "connector": "wire"},
                               "west side": {"at": [0, 0.5], "face": 270000}}},
            "hut": {**asset, "source": "primitive", "primitive": "cone", "size": [2, 2, 2], "collision": "box",
                    "bounds": [-1.5, -0.5, 0, 0.5, 1.5, 2]},  # a cone, since round shapes need sines
            "bale": {**asset, "source": "engine", "size": [1, 1, 2], "collision": "hull"},
            "north.post": {**asset, "files": [{"digest": "a1", "path": "post.gltf"}], "pack": "north",
                           "collision": "mesh"},
            "oak": {**asset, **turned, "files": [{"digest": "0a", "path": "oak.glb"}], "stand_in": True,
                    "collision": "mesh"},
            "shed": {**asset, "source": "engine", "size": [1, 1, 2]}},
        "instances": {"count": len(order), "names": "instances/names.txt",
                      **{key: f"instances/{key}.npy" for key in names}},
        "features": "features.json", "meets": "meets.json",
        "outputs": {"bookmark": ["view"], "region": ["green.a"], "spawn point": ["well"]},
        "meshes": [{"name": f"pond.{name}", "file": f"meshes/pond.{name}.glb", "feature": "pond", "surface": name,
                    "material": bound, "collides": bool(bound), "triangles": 1}
                   for name, bound in (("deck", "clay"), ("edge", None), ("rim", "grass.wet"))],
        "exports": {"maps.chart": {"output": None, "folder": "export/maps.chart/"},
                    "rails": {"output": "linear_spans", "folder": "export/rails/"}},
        "files": {"fields/height.npy": {}, "sounds/bell.wav": {}}, "run": {},
        "locations": {"pack_root": "../pack", "pack_roots": {"north": "../north"}}}))
    return build


def records(build):
    """Every table of a build's JSON files: which one, as the exporter's KEYS has it, the path spec/usd.md 5
    gives its prim under the world's, and the record."""
    m, features, meets = (json.loads((build / name).read_bytes()) for name in
                          ("manifest.json", "features.json", "meets.json"))

    def path(table, name):
        return "/".join([table, *re.split("[.#]", name)])

    for table, record in (("", m), ("engine", m["engine"]), ("frame", m["frame"])):
        yield table, "", record
    for c in m["chunks"]:
        i0, j0, i1, j1 = c["posts"]
        side, x, y = (f"{1000 * v:.0f}".replace("-", "n") for v in (m["frame"]["resolution"], *c["bounds"][:2]))
        ground = f"chunks/c{i1 - i0}x{j1 - j0}_{side}_{x}_{y}"
        yield "chunks[]", ground, c
        for w in c["weights"].values():
            yield "chunks[].weights.<field>", ground, w
    for table, one in (("fields", "field"), ("materials", "material"), ("assets", "asset"), ("exports", "step")):
        for name, record in m.get(table, {}).items():
            at = "materials/" + usd.prim_name(name) if table == "materials" else path(table, name)
            yield f"{table}.<{one}>", at, record
            for mount, place in record.get("mounts", {}).items():
                yield "assets.<asset>.mounts.<mount>", f"{at}/mounts/{usd.prim_name(mount)}", place
            for file in record.get("files", ()):
                yield "assets.<asset>.files[]", at, file
    yield "instances", "instances", m["instances"]
    for table, key, found in (("meshes", "name", m["meshes"]), ("features", "name", features["features"]),
                              ("footprints", "instance", features["footprints"])):
        for record in found:
            yield f"{table}[]", path(table, record[key]), record
            for piece in record.get("pieces", ()):
                yield f"{table}[].pieces[]", path(table, record[key]), piece
    for record in meets["meets"]:
        name = "{a}+{b}".format(**record)
        yield "meets[]", "meets/" + name.replace(".", "_X2E_").replace("#", "_X23_").replace("+", "_X2B_"), record


def command(folder, *args):
    """What the exporter says to a person who runs it in a folder."""
    return subprocess.run([sys.executable, "-ISB", str(EXPORTER), *map(str, args)], cwd=str(folder),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)


def chapter_tables():
    """What the first column of each table in the chapter names, by the head of that column."""
    return {head: [name for row in body.splitlines() for name in re.findall("`([^`]+)`", row.split(" | ")[0])]
            for head, body in re.findall(r"^\| ([^|\n]+) \|[^\n]*\n\|(?:---\|)+\n((?:\|[^\n]*\n)+)",
                                         CHAPTER.read_text(encoding="utf-8"), re.M)}


# ------------------------------------------------------------------------------ the standard library alone


class ExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.work = Path(folder.name)
        cls.build = hamlet(cls.work)
        cls.said = {form: usd.export(str(cls.build), str(cls.work / f"hamlet.{form}")) for form in FORMS}

    def text(self, *path, part=None, file="hamlet.usda"):
        """The text of one prim, from its first line to the brace that closes it, in the first file or a part."""
        file = self.work / file
        text = ((file.parent / (file.name + ".parts") / part) if part else file).read_text(encoding="utf-8")
        for name in path:
            text = re.search(rf'^( *)(def \w+|class|class \w+|over) "{name}".*?^\1}}$', text, re.M | re.S)[0]
        return text

    def holds(self, text, *lines):
        """Each line of `lines` is one of the text's, whatever its indent."""
        have = {line.strip() for line in text.splitlines()}
        for line in lines:
            self.assertIn(line, have)

    def test_every_key_has_a_row(self):
        tables = chapter_tables()
        rows = {key for head, keys in tables.items() if head.startswith("Key of") for key in keys}
        rows |= set(tables["Left out"]) - {".previous"}
        known = {f"{table}.{key}".lstrip("."): (table, key) for table, keys in usd.KEYS.items() for key in keys}
        for name in known:  # a row of its own, or rows for what is in it
            self.assertTrue(any(re.match(re.escape(name) + "($|[.[])", row) for row in rows), name)
        for row in rows:
            self.assertIn(re.sub(r"\.<\w+>$", "", row), known)
        held = {(table, key) for table, _, record in records(self.build) for key in record}
        self.assertEqual(set(known.values()) - held, set(), "the made-up build has no such key")
        named = chapter_tables()["Case"]
        self.assertEqual([n for n in named if not hasattr(self, n) and not hasattr(OfficialReaderTest, n)], [])

    def test_same_build_same_bytes(self):
        digest = hashlib.sha256()
        with tempfile.TemporaryDirectory() as folder:
            for form in FORMS:
                usd.export(str(self.build), str(Path(folder) / f"hamlet.{form}"))
            files = sorted(p.relative_to(folder).as_posix() for p in Path(folder).rglob("*") if p.is_file())
            for file in files:
                data = (Path(folder) / file).read_bytes()
                self.assertEqual(data, (self.work / file).read_bytes(), file)
                digest.update(f"{file} {len(data)}\n".encode() + data)
        self.assertEqual(digest.hexdigest(), DIGEST,
                         "The files changed. Run the second command at the top of this file, then pin the new digest.")

    def test_a_name_is_a_path(self):
        text = CHAPTER.read_text(encoding="utf-8")
        table = re.findall(r"^\| `([^`]+)` \| `/\w+/instances/([^`]+)` \|$", text, re.M)
        self.assertEqual(table, [("cottage", "cottage"), ("trees#s7000_12_n3", "trees/s7000_12_n3"),
                                 ("town.houses#lot_3", "town/houses/lot_3")])
        for name, path in table:
            self.assertEqual("/".join(usd.steps(name)), path)
        spelled = re.findall(r"`([^`]+)`\s+is\s+`(\w*_X\w+)`", text)
        self.assertEqual([name for name, _ in spelled], ["lane_east.start+ford", "max-speed", "stone.wet"])
        for name, prim in spelled:
            self.assertEqual(usd.prim_name(name), prim)
        names = ["".join(letters) for n in range(1, 8) for letters in product("X2E_.a", repeat=n)]
        prims = {usd.prim_name(name): name for name in names}
        self.assertEqual(len(prims), len(names))  # no two texts share a spelling
        for prim, name in prims.items():
            self.assertRegex(prim, r"\A[A-Za-z_][A-Za-z0-9_]*\Z")
            self.assertEqual(usd.via_name(prim), name)
        for text, prim in (("lot_x2_y3", "lot_x2_y3"), ("1st", "_X31_st"), ("a:b", "a_X3A_b")):
            self.assertEqual(usd.prim_name(text), prim)
        self.assertEqual(usd.file_name("assets", "con.aux.console.com0.com1"), "assets/con-/aux-/console/com0/com1-")
        self.holds(self.text("hamlet", "meets", "lane_X2E_end_X2B_pond_X2E_start"),
                   'displayName = "lane.end+pond.start"', 'custom string via:name = "lane.end+pond.start"')
        self.holds(self.text("hamlet", "meets", "lane_X2E_start_X2B_town_X2E_houses"),  # a placed set has the mount
                   "custom rel via:between = [</hamlet/features/lane>, </hamlet/instances/town/houses>]")
        # Names that are no ids are one step each: `rail#1` is a member beside `rail`, not a thing inside it.
        for path, name in (
                (("exports", "rails", "rail_X23_1"), "rail#1"), (("materials", "grass_X2E_wet"), "grass.wet"),
                (("assets", "fir", "mounts", "west_X20_side"), "west side"),
                (("outputs", "spawn_X20_point"), "spawn point")):
            self.holds(self.text("hamlet", *path), f'displayName = "{name}"')
        for path in (("exports", "rails", "rail"), ("materials", "grass"), ("assets", "fir", "mounts", "top")):
            self.assertNotIn("displayName", self.text("hamlet", *path))

    def test_two_names_on_one_path_are_refused(self):
        for more in ("town.houses.lot_3", "town"):  # the second is a group already
            with self.subTest(more), tempfile.TemporaryDirectory() as folder:
                build = hamlet(Path(folder), things={**THINGS, more: THINGS["cottage"]})
                with self.assertRaisesRegex(usd.Refused, "town"):
                    usd.export(str(build), str(Path(folder) / "x.usdc"))
        with tempfile.TemporaryDirectory() as folder:
            build, out = hamlet(Path(folder)), Path(folder) / "hamlet.usda"
            m = json.loads((build / "manifest.json").read_text())
            m["chunks"][0]["neighbours"] *= 2  # says no more than once
            (build / "manifest.json").write_text(json.dumps(m))
            usd.export(str(build), str(out))
            self.assertEqual(out.read_bytes(), (self.work / "hamlet.usda").read_bytes())
            chunk = m["chunks"][0]
            mix = {**chunk["weights"]["mix"], "materials": ["grass", "grass"]}
            for chunks, path in (([chunk, chunk], "/c2x2_2000_n4000_0"),
                                 ([{**chunk, "weights": {**chunk["weights"], "mix": mix}}],
                                  "/ground.primvars:via:mix:grass")):
                (build / "manifest.json").write_text(json.dumps({**m, "chunks": chunks + m["chunks"][1:]}))
                for form in FORMS:
                    with self.subTest(path, form=form), self.assertRaisesRegex(usd.Refused, "have one path: .*" + path):
                        usd.export(str(build), str(Path(folder) / f"x.{form}"))

    def test_a_chunk_is_named_by_its_ground(self):
        with tempfile.TemporaryDirectory() as folder:
            grown = hamlet(Path(folder), extent=(-8, -4, 4, 4))
            usd.export(str(grown), str(self.work / "grown.usda"))
        for prim, before, after, bounds, file in (
                ("c2x2_2000_n4000_0", "[0, 0]", "[1, 1]", "[-4, 0, 0, 4]", "ground/n1_0.usda"),
                ("c2x2_2000_0_0", "[1, 0]", "[2, 1]", "[0, 0, 4, 4]", "ground/0_0.usda")):
            for world, at in (("hamlet", before), ("grown", after)):
                self.holds(self.text("hamlet", "chunks", prim, file=f"{world}.usda"), f"custom int[] via:at = {at}",
                           f"custom double[] via:bounds = {bounds}",
                           f"prepend payload = @./{world}.usda.parts/{file}@</{prim}>")
        self.holds(self.text("hamlet", "chunks", "c2x2_2000_n8000_n4000", file="grown.usda"),
                   "custom int[] via:at = [0, 0]")
        # Other posts, another name: a narrower chunk at the edge, which then grows, and land in finer squares.
        for extent, frame, names in (
                ((-4, 0, 6, 4), {}, ["c2x2_2000_n4000_0", "c2x2_2000_0_0", "c1x2_2000_4000_0"]),
                ((-4, 0, 8, 4), {}, ["c2x2_2000_n4000_0", "c2x2_2000_0_0", "c2x2_2000_4000_0"]),
                ((-4, 0, 4, 4), {"extent": [-2, 0, 2, 2], "resolution": 1, "chunk": 2},
                 ["c2x2_1000_n2000_0", "c2x2_1000_0_0"])):
            with self.subTest(names[-1]), tempfile.TemporaryDirectory() as folder:
                build = hamlet(Path(folder), extent)
                m = json.loads((build / "manifest.json").read_bytes())
                m["frame"].update(frame)
                (build / "manifest.json").write_text(json.dumps(m))
                usd.export(str(build), str(self.work / "other.usda"))
                chunks = self.text("hamlet", "chunks", file="other.usda")
                self.assertEqual(re.findall(r'def Xform "(c\d\w+)"', chunks), names)

    def test_a_thing_is_a_copy_at_its_place(self):
        for path, name, model, at, turn, scale in (
                (("cottage",), "cottage", "assets/hut", "(-1, 1, 0.5)", 0, 1),
                (("north", "gate"), "north.gate", "assets/north/post", "(1, 2, 0.10000000149011612)", -270, 2),
                (("town", "houses", "lot_3"), "town.houses#lot_3", "tints/shed/t80", "(-2.5, 0.001, 1.25)", -90, 1.5),
                (("town", "houses", "lot_x2_y3"), "town.houses#lot_x2_y3", "tints/fir/t32",
                 "(-3.75, 2, 0.10000000149011612)", -359.999, 0.75)):
            thing = self.text("hamlet", "instances", *path)
            self.holds(thing, f"prepend inherits = </hamlet/{model}>", "instanceable = true",
                       f'custom string via:name = "{name}"', f"double3 xformOp:translate = {at}",
                       f"float3 xformOp:rotateXYZ = (0, 0, {turn})",
                       f"float3 xformOp:scale = ({scale}, {scale}, {scale})")
            self.assertEqual("via:tint" in thing, "tints" in model)

    def test_a_tint_restates_the_colours(self):
        # A colour that is shown is 1 at most. What multiplies a picture may be more.
        for shade, leaves, white, bark, coarse in (
                ("t32", "0.15, 0.3, 0.1", "0.5, 0.5, 0.5", "0.2, 0.25, 0.125", "0.25, 0.5, 0.125"),
                ("t128", "0.6, 1.2, 0.4", "2, 2, 2", "0.8, 1, 0.5", "1, 1, 0.5")):
            tint = "hamlet", "tints", "fir", shade
            self.holds(self.text(*tint), "prepend inherits = </hamlet/assets/fir>",
                       f"color3f[] primvars:displayColor = [({bark})]",  # the finest copy
                       f"color3f[] primvars:displayColor = [({coarse})]")  # and the coarser one
            for look, scale in (("leaf", leaves), ("cone_3", white)):
                self.holds(self.text(*tint, look), f"float4 inputs:scale = ({scale}, 1)")
        self.holds(self.text("hamlet", "tints", "hut", "t20"),  # 0.305 is nearest to 20/64
                   "color3f inputs:diffuseColor = (0.28125, 0.15625, 0.03125)")
        self.holds(self.text("hamlet", "tints", "shed", "t80"),
                   "color3f inputs:diffuseColor = (1, 0.625, 0.125)")

    def test_facts_keep_their_type(self):
        for table, name, under in (("features", "lane", "attrs"), ("assets", "fir", "params")):
            facts = self.text("hamlet", table, name)
            for line in ("int64 {}:big = 5000000000", 'string[] {}:days = ["mon", "tue"]', 'string {}:empty = "[]"',
                         'string {}:exact = "[9007199254740993,0.5]"', "double {}:grade = 0.5", "bool {}:lit = 1",
                         "int {}:max_X2D_speed = 30", 'string {}:mixed = "[1,\\"a\\"]"',
                         "int[] {}:nested:a_X3A_b:_X31_st = [1, 2]", 'string {}:nested:none = "{{}}"',
                         'string {}:note = "say \\"hi\\"\\\\\\x0a"', "double[] {}:sizes = [1, 2.5]",
                         'string {}:unnamed:in = "{{\\"\\":7,\\"x\\":1}}"', 'string {}:zero = "\\"a\\\\u0000b\\""',
                         'string {}:zeros = "[\\"a\\\\u0000b\\",\\"c\\"]"'):
                self.holds(facts, "custom " + line.format(f"via:{under}"))
            self.assertNotIn("gone", facts)
        self.holds(self.text("hamlet", "assets", "fir"),
                   "custom double2[] via:footprint = [(0, 0), (1, 0), (1, 1)]", "custom int[] via:triangles = [4, 1]",
                   f'custom string[] via:copyright = ["{NOTICE}"]')  # its files', once
        self.assertNotIn("copyright", self.text("hamlet", "assets", "north", "post"))
        self.holds(self.text("hamlet", "features", "view"), "custom int[] via:attrs:toward:at = [2, 1, 1]")
        self.holds(self.text("hamlet", "materials", "clay"), 'custom string via:params = "{\\"\\":2}"')

    def test_what_usd_cannot_hold_is_refused(self):
        layer = usd.Crate(io.BytesIO(), "world", "")
        with self.assertRaisesRegex(usd.Refused, "empty name"):
            layer.attr("int", "via:params:", 1)
        with tempfile.TemporaryDirectory() as folder:
            build = hamlet(Path(folder))
            for file, pattern, instead, reason in (
                    ("manifest.json", '"west side": ', '"": ', "has an empty name"),  # a mount
                    ("manifest.json", '"spawn point": ', '"": ', "has an empty name"),  # an output
                    ("manifest.json", '"grass.wet": ', '"": ', "has an empty name"),  # a material
                    ("manifest.json", r'"colour": \[0.9, ', '"colour": [0.9, 0.9, ', ""),  # four numbers
                    ("meets.json", r'"gap": [-0-9]+', '"gap": 2147483648', "")):  # past 32 bits
                text = (build / file).read_text()
                spoiled, n = re.subn(pattern, instead, text)
                self.assertGreater(n, 0)
                (build / file).write_text(spoiled)
                for form in FORMS:
                    with self.subTest(instead, form=form), self.assertRaisesRegex((usd.Refused, struct.error), reason):
                        usd.export(str(build), str(Path(folder) / f"x.{form}"))
                (build / file).write_text(text)
            if os.name != "nt":  # which has no such name
                odd = build / "export/maps.chart/line\nbreak.txt"
                odd.write_text("")
                with self.assertRaisesRegex(usd.Refused, r"holds '\\n': 'exports/maps\.chart/line\\nbreak\.txt'"):
                    usd.export(str(build), str(Path(folder) / "x.usdc"))
                odd.unlink()
            leaf = Path(folder) / "pack/fir.gltf"
            leaf.write_text(leaf.read_text().replace('"name": "leaf"', '"name": "leaf\\u0000"'))
            for form in FORMS:
                with self.subTest(form), self.assertRaisesRegex(usd.Refused, r"'leaf\\x00' holds a zero byte"):
                    usd.export(str(build), str(Path(folder) / f"x.{form}"))
            for name in ("tab\there.usdc", "back\\slash.usdc")[:1 if os.name == "nt" else 2]:
                with self.subTest(name), self.assertRaisesRegex(usd.Refused, "USD follows no path"):
                    usd.export(str(self.build), str(Path(folder) / name))
            usd.export(str(self.build), str(Path(folder) / "a@@@@b.usda"))
            self.assertIn("@@@./a\\@@@@b.usda.parts/assets/fir.usda@@@</fir>",
                          (Path(folder) / "a@@@@b.usda").read_text(encoding="utf-8"))

    def test_the_ground_holds_every_field(self):
        west, east = (self.text(prim, "ground", part=f"ground/{file}_0.usda") for prim, file in
                      (("c2x2_2000_n4000_0", "n1"), ("c2x2_2000_0_0", "0")))
        self.holds(west, "point3f[] points = [(0, 0, 0.4), (2, 0, 0.1), (4, 0, 0), (0, 2, 0), (2, 2, 0.4), "
                         "(4, 2, 0.3), (0, 4, 0.3), (2, 4, 0), (4, 4, 0.6)]",
                   "color3f[] primvars:displayColor = [(0.5, 0.3, 0.2), (0.1, 0.4, 0.1), (0.8, 0.8, 0.8), "
                   "(0.18627451, 0.37843138, 0.12156863)] (",
                   "int[] primvars:displayColor:indices = [0, 1, 2, 2, 3, 2, 2, 2, 2]",
                   "float[] primvars:via:_X69_ndices = [-2, -1, 0, -1.5, -0.5, 0.5, -1, 0, 1] (",
                   "float[] primvars:via:town:wet = [0, 0, 0, -0.2, -0.1, 0, -0.4, -0.2, 0] (",
                   "float[] primvars:via:paint:grass = [0, 1, 0, 0, 0.78431374, 0, 0, 0, 0] (")
        self.assertIn("float[] primvars:via:mix:grass_X2E_wet = [0, 0.039215688, ", west)
        self.assertIn("float[] primvars:via:mix:_X69_ndices = [0.3529412, 0.39215687, ", west)
        west_normals, east_normals = (
            [tuple(map(float, n)) for n in re.findall(r"\(([-\d.e]+), ([-\d.e]+), ([-\d.e]+)\)", text)] for text in
            (re.search(r"normal3f\[\] normals = (.*)", ground)[1] for ground in (west, east)))
        self.assertEqual(west_normals[2::3], east_normals[0::3])  # one shading across the edge of two chunks
        slope = [(height(-1, 1) - height(1, 1)) / 4, (height(0, 0) - height(0, 2)) / 4, 1]  # posts 2 m apart
        self.assertLess(math.dist(east_normals[3], [v / math.hypot(*slope) for v in slope]), 1e-6)
        self.holds(east,  # one quad cut
                   "int[] faceVertexIndices = [0, 1, 4, 0, 4, 3, 3, 4, 7, 3, 7, 6, 4, 5, 8, 4, 8, 7]")
        self.assertNotIn("via:paint", east)
        deck = self.text("hamlet", "fields", "pond", "deck")
        self.holds(deck, "custom float[] via:values = [1, 1.5, 0, 2]", "custom bool[] via:cover = [1, 1, 0, 1]")

    def test_a_feature_is_a_guide(self):
        self.holds(self.text("hamlet", "features"), 'uniform token purpose = "guide"')
        # Two pieces, the first with a hole, on the ground as drawn, about the first point's place.
        green = self.text("hamlet", "features", "green", "a")
        self.holds(green, 'def BasisCurves "a"', "int[] curveVertexCounts = [4, 3, 3]", "custom int[] via:pieces = [2, 1]",
                   'uniform token wrap = "periodic"', 'custom string via:shape = "region"')
        x, y, z = map(float, re.search(r"xformOp:translate = \((.*)\)", green)[1].split(", "))
        points = re.search(r"point3f\[\] points = \[(.*)\]", green)[1]
        points = [tuple(map(float, p.split(", "))) for p in re.findall(r"\(([^()]+)\)", points)]
        self.assertEqual((x, y), (1, 1))
        self.assertAlmostEqual(z, (height(0, 0) + height(1, 1)) / 2, 6)  # in the middle of a quad, on its split
        self.assertAlmostEqual(points[2][2] + z, (height(1, 1) + height(2, 2)) / 2, 6)
        lane = self.text("hamlet", "features", "lane")
        self.holds(lane, 'def BasisCurves "lane"', "int[] curveVertexCounts = [3]")
        self.assertNotIn("periodic", lane)
        self.holds(self.text("hamlet", "features", "well"), 'def Xform "well"')
        self.holds(self.text("hamlet", "footprints", "cottage"), "custom rel via:instance = </hamlet/instances/cottage>",
                   'custom string via:attrs:taxon = "house"')

    def test_water_ends_under_its_shore(self):
        water = self.text("c2x2_2000_n4000_0", "water", part="ground/n1_0.usda")
        # Wet posts stand at 0.25. A dry one is there too where its ground is higher; at (4, 0) it lies lower,
        # and the water ends as far under it as the wet post beside it is deep.
        self.holds(water, "point3f[] points = [(0, 0, 0.25), (2, 0, 0.25), (2, 2, 0.25), (0, 2, 0.25), "
                          "(4, 0, -0.15), (4, 2, 0.25), (2, 4, 0.25), (0, 4, 0.25), (4, 4, 0.25)]",
                   "float[] primvars:displayOpacity = [0.3, 0.48, 0.3, 0.6, 0.3, 0.3, 0.6, 0.3, 0.3] (")
        self.holds(self.text("hamlet", "chunks", "c2x2_2000_n4000_0", "water"),
                   "rel material:binding = </hamlet/looks/water>")
        self.assertNotIn('"water"', self.text("c2x2_2000_0_0", part="ground/0_0.usda"))

    def test_what_things_bump_into(self):
        self.holds(self.text("hamlet", "assets", "hut", "collision"), 'def Cube "collision" (',
                   'prepend apiSchemas = ["PhysicsCollisionAPI"]', "double3 xformOp:translate = (-0.5, 0.5, 1)",
                   "float3 xformOp:scale = (2, 2, 2)", 'uniform token purpose = "guide"')
        self.holds(self.text("fir", "collision", part="assets/fir.usda"),
                   'uniform token physics:approximation = "convexHull"',
                   "float3[] extent = [(0.5, -6, 0.75), (0.5, 0, 4.75)]", 'uniform token purpose = "guide"')
        self.holds(self.text("post", "collision", part="assets/north/post.usda"),  # the mirrored one runs the other way
                   "point3f[] points = [(0, 0, 0), (1, 0, 0), (1, 0, -1), (-1, 0, 0), (-1, 0, -1), (0, 0, -2), "
                   "(1, 0, -2), (1, 0, -3)]", "int[] faceVertexIndices = [0, 1, 2, 4, 3, 0, 5, 6, 7]")
        for shape, how in (("bale", "convexHull"), ("oak", "none")):  # a shape Via draws, and a stand-in
            self.holds(self.text("hamlet", "assets", shape, "collision"),
                       f'uniform token physics:approximation = "{how}"')
        self.assertNotIn("collision\"", self.text("hamlet", "assets", "shed"))
        for text, solid in ((self.text("hamlet", "meshes", "pond", "deck"), True),
                            (self.text("hamlet", "meshes", "pond", "edge"), False),
                            (self.text("c2x2_2000_0_0", "ground", part="ground/0_0.usda"), True)):
            self.assertEqual('"PhysicsCollisionAPI"' in text, solid)

    def test_a_model_carries_what_usd_can_say(self):
        fir = self.text("fir", part="assets/fir.usda")
        self.holds(fir, "float4 inputs:scale = (0.3, 0.6, 0.2, 1)",  # the average of the leaves' own colours
                   'token inputs:sourceColorSpace = "sRGB"', "float inputs:opacityThreshold = 0.4",
                   "float inputs:opacity.connect = </fir/looks/leaf/opacity.outputs:a>",
                   "texCoord2f[] primvars:st = [(0, 1), (1, 1), (1, 0), (0, 0)] (",
                   "color3f[] primvars:displayColor = [(0.4, 0.5, 0.25)] (",  # the wood's colour times the vertices'
                   'string LOD = "LOD0"', 'def Material "leaf_2" (', 'displayName = "leaf"', 'def Xform "fir_2" (')
        self.assertIn("doubleSided = 1", self.text("fir", "model", "lod0", "fir_tree", "part", "leaves",
                                                   part="assets/fir.usda"))
        self.assertNotIn("doubleSided", self.text("fir", "model", "lod0", "fir_tree", "part_2", "pole",
                                                  part="assets/fir.usda"))
        self.assertEqual({p.name.rpartition("_")[0]: p.read_bytes() for p in
                          (self.work / "hamlet.usda.parts/textures").iterdir()},
                         {"clay": PNG + b"clay", "fir": PNG + b"lamp", "leaf_spray": PNG})
        self.assertNotRegex(self.text("fir", "looks", "leaf", "occlusion", part="assets/fir.usda"),
                            "inputs:(scale|bias)")  # no strength given: as strong as the picture has it
        self.holds(self.text("fir", "model", "lod1", part="assets/fir.usda"),  # x turned to z, y to -x and z to -y
                   "matrix4d xformOp:transform = ( (0, 0, 1, 0), (-2, 0, 0, 0), (0, -3, 0, 0), (4, 5, 6, 1) )")
        self.assertLess(fir.index('"LOD0" {'), fir.index('def Xform "lod0"'))
        self.assertLess(fir.index('"LOD1" {'), fir.index('def Xform "lod1"'))
        lamp = self.text("fir", "looks", "lamp", part="assets/fir.usda")
        for node, output, lines in (
                ("metal_rough", "float inputs:metallic.connect = <{}.outputs:b>", ["float4 inputs:scale = (1, 0.75, 0.5, 1)"]),
                ("metal_rough", "float inputs:roughness.connect = <{}.outputs:g>", []),
                ("normal", "normal3f inputs:normal.connect = <{}.outputs:rgb>",
                 ["float4 inputs:scale = (1, 1, 2, 1)", "float4 inputs:bias = (-0.5, -0.5, -1, 0)",
                  "float2 inputs:st.connect = </fir/looks/lamp/st1.outputs:result>"]),
                ("occlusion", "float inputs:occlusion.connect = <{}.outputs:r>",
                 ["float4 inputs:scale = (0.25, 0.25, 0.25, 1)", "float4 inputs:bias = (0.75, 0.75, 0.75, 0)"]),
                ("emission", "color3f inputs:emissiveColor.connect = <{}.outputs:rgb>",
                 ["float4 inputs:scale = (2, 1, 0, 1)", 'token inputs:sourceColorSpace = "sRGB"'])):
            self.holds(lamp, output.format(f"/fir/looks/lamp/{node}"))
            shader = self.text("fir", "looks", "lamp", node, part="assets/fir.usda")
            self.holds(shader, 'token inputs:wrapS = "clamp"', 'token inputs:wrapT = "mirror"', *lines)
            self.assertEqual("raw" in shader, node != "emission")
        self.holds(lamp, "float inputs:opacity = 0.5", "color3f inputs:diffuseColor = (1, 1, 0.5)",
                   'string inputs:varname = "st1"')
        self.holds(self.text("hamlet", "assets", "fir", "mounts", "top"), 'custom string via:connector = "wire"',
                   "double3 xformOp:translate = (0.5, 0.25, 2)", "float3 xformOp:rotateXYZ = (0, 0, -90)")
        self.holds(self.text("hamlet", "assets", "oak"), "custom bool via:stand_in = 1",
                   "custom double[] via:to_asset = [-1, 0, 0, 0.5, 0, 0, 1, 0, 0, 1, 0, -0.25]")

    def test_a_material_is_tiled_across_the_plan(self):
        clay = self.text("hamlet", "materials", "clay")
        self.holds(clay, "float2 inputs:scale = (0.4, 0.4)", "custom double via:repeat = 2.5",  # a tile every 2.5 m
                   "color3f inputs:diffuseColor.connect = </hamlet/materials/clay/picture.outputs:rgb>")
        self.holds(self.text("deck", part="meshes/pond/deck.usda"),
                   "texCoord2f[] primvars:st = [(3, 2), (4, 2), (4, 3)] (")

    def test_a_bookmark_is_a_camera(self):
        self.holds(self.text("hamlet", "outputs", "bookmark", "view"), 'def Camera "view"',
                   "custom rel via:feature = </hamlet/features/view>", "float focalLength = 13.1951")
        view = re.search("xformOp:transform = (.*)", self.text("hamlet", "outputs", "bookmark", "view"))[1]
        right, up, back, at = ([float(v) for v in row.split(",")] for row in re.findall(r"\(([^()]+)\)", view))
        self.assertEqual(at, [-1, 3, 2.2, 1])  # 1.7 m over the ground
        length = math.sqrt(3 * 3 + 2 * 2 + 1.2 * 1.2)  # a camera looks along its own -z: here at (2, 1, 1)
        self.assertLess(math.dist(back[:3], (-3 / length, 2 / length, 1.2 / length)), 1e-9)
        self.assertEqual((right[2], up[2] > 0), (0, True))
        self.holds(self.text("hamlet", "outputs", "spawn_X20_point", "well"), 'def Xform "well"')

    def test_what_is_left_out_is_named(self):
        fir = ["a texture's nearest filter", "animations", "cameras", "extension KHR_materials_sheen", "extras",
               "other scenes", "points and lines", "shades of vertex colours over a texture", "shape keys", "skins",
               "vertex colours' opacity", "vertex data _SWAY"]
        post = ["a part without positions", "cameras"]
        lost = sorted(["assets.<asset>.files[].season", "features[].mood", "features[].pieces[].storey", "sounds/",
                       "meets.json: tides", "weather", "a part without positions (models: 1, first north.post)",
                       *(f"{what} (models: {1 + (what in post)}, first fir)" for what in fir)])
        packed = sorted([*lost, "the build's reports", "the files of export step maps.chart",
                         "the files of export step rails"])
        self.assertEqual([self.said[form]["not_carried"] for form in FORMS], [lost, lost, packed])
        for path, named in (((), lost), (("assets", "fir"), fir), (("assets", "north", "post"), post)):
            last = [line.strip() for line in self.text("hamlet", *path).splitlines() if "via:not_carried" in line][-1]
            self.assertEqual(last, "custom string[] via:not_carried = [" + ", ".join(f'"{k}"' for k in named) + "]")
        self.assertNotIn("via:not_carried", self.text("hamlet", "assets", "hut"))

    def test_faces_are_grouped_by_colour(self):
        for path, looks in ((("fir", "model", "lod0", "cones"), ("cone", "cone_2")),
                            (("fir", "model", "lod1", "cones"), ("cone_4", "cone_5"))):
            cones, *groups = self.text(*path, part="assets/fir.usda").split('def GeomSubset "')
            self.assertEqual([group.partition('"')[0] for group in groups], list(looks))
            self.holds(cones, f"rel material:binding = </fir/looks/{looks[0]}>",
                       'uniform token subsetFamily:materialBind:familyType = "partition"',  # each face in one of them
                       "color3f[] primvars:displayColor = [(0.2, 0.6, 0.2), (0.8, 0.2, 0.2), (0.2, 0.6, 0.23529412)] (")
            for look, faces, colour, dark, light in (
                    (looks[0], [0, 2], "0.2, 0.6, 0.2", "0.1, 0.3, 0.1", "0.4, 1.2, 0.4"),
                    (looks[1], [1], "0.8, 0.2, 0.2", "0.4, 0.1, 0.1", "1.6, 0.4, 0.4")):
                self.holds(self.text(*path, look, part="assets/fir.usda"),
                           'prepend apiSchemas = ["MaterialBindingAPI"]', f"rel material:binding = </fir/looks/{look}>",
                           'uniform token elementType = "face"',
                           'uniform token familyName = "materialBind"', f"int[] indices = {faces}")
                self.holds(self.text("fir", "looks", look, "base_colour", part="assets/fir.usda"),
                           f"float4 inputs:scale = ({colour}, 1)")
                for shade, tinted in (("t32", dark), ("t128", light)):
                    self.holds(self.text("hamlet", "tints", "fir", shade, look), f"float4 inputs:scale = ({tinted}, 1)")
        self.assertNotIn("GeomSubset",  # one part, whose colours shade
                         self.text("fir", "model", "lod0", "leaves", part="assets/fir.usda"))
        self.assertNotIn("displayColor",  # one that is white, which changes nothing
                         self.text("fir", "model", "lod0", "cones_2", part="assets/fir.usda"))

    def test_flat_colours_are_exact(self):
        """Parts of flat colours under a picture, and a mesh of one: nothing is lost."""
        with tempfile.TemporaryDirectory() as folder:
            build = hamlet(Path(folder))
            for file in ("fir.gltf", "fir_low.gltf"):
                (Path(folder) / "pack" / file).write_text(model(
                    [{"children": [1, 2]}, {"mesh": 0}, {"mesh": 1}],
                    [("some", [patches(*CONES[:2], (51, 51, 204), CONES[0], material=0)]),
                     ("one", [patches(*[(102, 204, 255)] * 3, material=0)])],
                    materials=[PICTURE], textures=[{"source": 0}], images=[{"bufferView": PNG}]))
            usd.export(str(build), str(self.work / "flat.usda"))
        self.assertNotIn("via:not_carried", self.text("hamlet", "assets", "fir", file="flat.usda"))
        fir = self.text("fir", part="assets/fir.usda", file="flat.usda")
        self.assertEqual(re.findall(r"int\[\] indices = (.*)", fir), ["[0, 3]", "[1]", "[2]"] * 2)
        self.assertEqual(sorted(re.findall(r"float4 inputs:scale = \((.*), 1\)", fir)), sorted(
            2 * ["0.2, 0.6, 0.2", "0.8, 0.2, 0.2", "0.2, 0.2, 0.8", "0.4, 0.8, 1"]))

    def test_a_part_is_in_the_nearest_group(self):
        def groups(*parts):
            """Of triangles that share no vertex, one for each colour, whose numbers are given as square roots: which
            one gave a group its colour, and those in it."""
            colours, every = [tuple(array("f", (v * v for v in rgb))) for rgb in parts], range(len(parts))
            made, exact = usd.by_colour(colours, [k for k in every for _ in range(3)], range(3 * len(parts)))
            self.assertEqual(exact, len(made) == len(parts))
            return {colours.index(rgb): list(faces) for rgb, faces in made}

        for r, g, b in ((0.15, 0.15, 0.15), (0.3, 0.6, 0.2), (0.8, 0.7, 0.8)):  # alike in the dark and in the light
            for x, y, z, near in ((0.099, 0.099, 0.099, True), (0.101, 0.101, 0.101, False),
                                  (0.099, 0.05, 0.06, True), (0.099, 0.05, 0.048, False),  # another hue
                                  (0, 0.049, 0, True), (0, 0.026, -0.025, False)):
                held = {0: [0, 1]} if near else {0: [0], 1: [1]}
                self.assertEqual(groups((r, g, b), (r + x, g + y, b + z)), held)
                self.assertEqual(groups((r, g, b), (r - x, g - y, b - z)), held)
        # The second is near enough to the first, but nearer to a group that opens later. The last is as near to both.
        self.assertEqual(groups(*((v, v, v) for v in (0, 0.08, 0.125, 0.0625))), {0: [0, 3], 2: [1, 2]})
        red, blue, white = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (1.0, 1.0, 1.0)
        for corners, colour in (([0, 1, 2, 3, 4, 5, 2, 6, 3], (4 / 7, 0, 3 / 7)),  # the last joins the two before
                                ([0, 1, 2, 2, 1, 3], (3 / 4, 0, 1 / 4)), ([], red)):  # white is in no face
            made, exact = usd.by_colour([red, blue, white], [0, 0, 0, 1, 1, 1, 0 if 6 in corners else 2], corners)
            self.assertEqual([rgb for rgb, _ in made], [colour])
            self.assertEqual(exact, not corners)

    def test_a_picture_is_png_or_jpeg(self):
        with tempfile.TemporaryDirectory() as folder:
            images = usd.Images(folder)
            self.assertRegex(images.add("a (b) c", b"\xff\xd8\xff\xe0"), r"\Atextures/a_b_c_[0-9a-f]{12}\.jpg\Z")
            self.assertRegex(images.add("long" * 80, PNG), r"\Atextures/(long){16}_[0-9a-f]{12}\.png\Z")
            self.assertIsNone(images.add("c", b"GIF89a"))
            build = hamlet(Path(folder))
            (Path(folder) / "pack/clay.png").write_bytes(b"GIF89a")
            said = usd.export(str(build), str(self.work / "gif.usda"))
        self.assertIn("a picture that is not PNG or JPEG (materials: 1, first clay)", said["not_carried"])
        self.holds(self.text("hamlet", "materials", "clay", file="gif.usda"),
                   "color3f inputs:diffuseColor = (0.5, 0.3, 0.2)",
                   'custom string[] via:not_carried = ["a picture that is not PNG or JPEG"]')

    def test_what_models_share_is_read_once(self):
        """And so are one's own colours. The summary has no more to say of three than of one."""
        pictures, numbers = [], []

        def add(images, name, data, of=usd.Images.add):
            pictures.append(name)
            return of(images, name, data)

        def read(model, index, of=usd.Model.numbers):
            numbers.append((os.path.basename(model.path), index))
            return of(model, index)

        with tempfile.TemporaryDirectory() as folder:
            build, pack = hamlet(Path(folder)), Path(folder) / "pack"
            (pack / "far").mkdir()
            for file, text in (("pine.gltf", fir()), ("far/yew.gltf", fir()), ("far/low.gltf", fir_low(PNG + b"yew"))):
                (pack / file).write_text(text)
            (pack / "far/leaf (spray).png").write_bytes(PNG + b"far")  # another picture, by the same name
            m = json.loads((build / "manifest.json").read_bytes())
            for name, files in (("pine", ["pine.gltf"]), ("yew", ["far/yew.gltf", "far/low.gltf"])):
                m["assets"][name] = {**m["assets"]["fir"], "collision": "none",
                                     "files": [{"digest": "", "path": file} for file in files]}
            (build / "manifest.json").write_text(json.dumps(m))
            with patch.object(usd.Images, "add", add), patch.object(usd.Model, "numbers", read):
                said, parts = usd.export(str(build), str(Path(folder) / "x.usda")), Path(folder) / "x.usda.parts"
            shown = {name: {(parts / file).read_bytes() for file in re.findall(
                r"@\.\./(textures/[^@]+)@", (parts / f"assets/{name}.usda").read_text(encoding="utf-8"))}
                for name in ("fir", "pine", "yew")}
        self.assertEqual(shown, {"fir": {PNG, PNG + b"lamp"}, "pine": {PNG}, "yew": {PNG + b"far", PNG + b"yew"}})
        self.assertEqual(sorted(pictures), ["clay", "fir", "leaf-spray", "leaf-spray", "yew"])
        colours = [p["attributes"]["COLOR_0"] for mesh in json.loads(fir())["meshes"] for p in mesh["primitives"]
                   if "COLOR_0" in p["attributes"]]
        self.assertEqual(sorted(index for name, index in numbers if name == "pine.gltf" and index in colours), colours)
        self.assertEqual(*([re.sub(r"models: \d", "", what) for what in one["not_carried"]]
                           for one in (said, self.said["usda"])))
        self.assertIn("skins (models: 3, first fir)", said["not_carried"])

    def test_the_command_line(self):
        with tempfile.TemporaryDirectory() as folder:
            build, out = hamlet(Path(folder)), Path(folder) / "out"
            m = json.loads((build / "manifest.json").read_bytes())
            root = os.path.join(str(build), m["locations"].pop("pack_root"))  # built on another machine

            def run(*args, **more):
                (build / "manifest.json").write_text(json.dumps({**m, **more}))
                return command(out, build, "--out", "hamlet.usda", *args)

            out.mkdir()
            for args, more, reason in (
                    ((), {}, "root is not known (--pack)"),
                    (("--pack", root), {"format": "via-build-2"}, "'via-build-2' is not via-build-1")):
                refused = run(*args, **more)
                self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                self.assertIn(reason, refused.stderr)
            written = run("--pack", root)
            self.assertEqual((written.returncode, written.stderr), (0, ""))
            self.assertEqual(json.loads(written.stdout), self.said["usda"])
            for file in (p.relative_to(out) for p in out.rglob("*") if p.is_file()):
                self.assertEqual((out / file).read_bytes(), (self.work / file).read_bytes(), file)

    def test_files_of_steps_and_reports_come_along(self):
        for form in ("usda", "usdc"):
            for name in ("exports/maps.chart/map.json", "exports/maps.chart/tiles/a.png", "exports/rails/spans.json",
                         "reports/changes.json", "reports/diagnostics.json"):
                source = self.build / name.replace("exports/", "export/").replace("reports/", "")
                self.assertEqual((self.work / f"hamlet.{form}.parts" / name).read_bytes(), source.read_bytes())
                self.assertIn(f"@./hamlet.usda.parts/{name}@", self.text("hamlet"))

    def test_a_package_is_one_file(self):
        path = self.work / "hamlet.usdz"
        data = path.read_bytes()
        with zipfile.ZipFile(path) as z:
            entries = z.infolist()
            self.assertIsNone(z.testzip())
        self.assertEqual([re.sub("_[0-9a-f]{12}", "", e.filename) for e in entries],
                         ["hamlet.usdc", "textures/clay.png", "textures/fir.png", "textures/leaf_spray.png"])
        for e in entries:  # whole, each at a multiple of 64 bytes, so a program can read it in place
            name, extra = struct.unpack_from("<HH", data, e.header_offset + 26)
            self.assertEqual(e.compress_type, zipfile.ZIP_STORED)
            self.assertEqual((e.header_offset + 30 + name + extra) % 64, 0)
        self.assertFalse((self.work / "hamlet.usdz.parts").exists())
        self.assertEqual(self.said["usdz"]["bytes"], len(data))
        parts = sum(p.stat().st_size for p in (self.work / "hamlet.usdc.parts").rglob("*") if p.is_file())
        self.assertEqual(self.said["usdc"]["bytes"], (self.work / "hamlet.usdc").stat().st_size + parts)

    def test_a_refusal_leaves_the_earlier_export(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            build = hamlet(folder)
            usd.export(str(build), str(folder / "x.usdc"))
            (folder / "y.usdc.parts").write_text("")
            for name, said in (("y", r"y\.usdc\.parts is not a folder"),
                               ("none/x", "none is not a folder: make it first")):
                with self.assertRaisesRegex(usd.Refused, said):
                    usd.export(str(build), str(folder / f"{name}.usdc"))
            before = {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}

            def held(source, target, replace=os.replace):  # as Windows refuses while another program reads x.usdc
                if str(target) == str(folder / "x.usdc"):
                    raise PermissionError("in use")
                replace(source, target)

            (folder / "later").mkdir()
            later = hamlet(folder / "later", extent=(-8, -4, 4, 4))
            with patch("os.replace", held), self.assertRaisesRegex(PermissionError, "in use"):
                usd.export(str(later), str(folder / "x.usdc"))
            shutil.rmtree(folder / "later")
            self.assertEqual({p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}, before)

            def run(*args, said=""):
                got = command(folder, build, *args)
                self.assertIn("export.py: " + said, got.stderr)  # a reason, and no traceback
                return got.returncode

            low, post = folder / "pack/fir_low.gltf", folder / "north/post.gltf"
            for file, mesh, part, counts, said in (
                    (low, 1, 0, {"COLOR_0": 8}, "fir: a part has 9 vertices and 8 values of COLOR_0"),  # with a picture
                    (low, 0, 0, {"COLOR_0": 2}, "fir: a part has 3 vertices and 2 values of COLOR_0"),  # without one
                    (low, 0, 0, {"NORMAL": 4}, "fir: a part has 3 vertices and 4 values of NORMAL"),
                    (low, 0, 1, {"TEXCOORD_1": 2}, "fir: a part has 3 vertices and 2 values of TEXCOORD_1"),
                    (post, 0, 1, {"POSITION": 2, "NORMAL": 2}, "north.post: a part has 2 vertices and an index of 2")):
                odd = json.loads(before[file])
                for name, count in counts.items():
                    odd["accessors"][odd["meshes"][mesh]["primitives"][part]["attributes"][name]]["count"] = count
                file.write_text(json.dumps(odd))
                self.assertEqual(run("--out", "x.usdc", said=f"model {said}"), 1)
                file.write_bytes(before[file])
            low.write_bytes(before[low].replace(b'"strength": 0.25', b'"strength": 1e99'))  # more than a float holds
            self.assertEqual(run("--out", "x.usdc", said="float too large"), 1)
            low.write_bytes(before[low])
            (folder / "pack/fir.gltf").unlink()
            del before[folder / "pack/fir.gltf"]
            self.assertEqual([run("--out", "x.usdc"), run("--out", "x.usdz")], [1, 1])
            self.assertEqual([run("--out", "x.glb"), run()], [2, 2])
            self.assertEqual({p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}, before)

    def test_a_persons_work_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            build = hamlet(folder)

            def files():
                return {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}

            (folder / "x.usdz.parts").mkdir()  # no part of a package, so no export's business
            (folder / "x.usdz.parts/mine.usda").write_text("")
            for form in FORMS:
                usd.export(str(build), str(folder / f"x.{form}"))
            before, other, more = files(), io.BytesIO(), io.BytesIO((folder / "x.usdz").read_bytes())
            with zipfile.ZipFile(folder / "x.usdz") as ours, zipfile.ZipFile(other, "w") as z:
                for entry in ours.infolist():  # a file changed in the package, and one put into it
                    z.writestr(entry, ours.read(entry) + b"an edit")
                z.comment = ours.comment
            with zipfile.ZipFile(more, "a") as z:
                z.writestr("mine.png", PNG)
            for name, work in (("x.usdc", before[folder / "x.usdc"] + b"an edit saved into the stage"),
                               ("x.usda.parts/ground/0_0.usda", b"or into a part"),
                               ("x.usdc.parts/assets/mine.usdc", b"a model put among ours, under a name we could use"),
                               ("x.usdz", other.getvalue()), ("x.usdz", more.getvalue()),
                               ("y.usda", b"#usda 1.0"), ("y.usdz", b"no package at all")):
                with self.subTest(name):
                    (folder / name).write_bytes(work)
                    mine, out = files(), str(folder / name.partition(".parts")[0])
                    late = AssertionError("it wrote before it looked")
                    with self.assertRaisesRegex(usd.Refused, rf"since:\n  {re.escape(str(folder / name))}\nMove what"
                                                ), patch.object(usd.World, "write", side_effect=late):
                        usd.export(str(build), out)
                    self.assertEqual(files(), mine)
                    (folder / name).unlink()  # moved away: the rest is ours to replace
                    usd.export(str(build), out)
                    self.assertIn(folder / "x.usdz.parts/mine.usda", files())
            (folder / "x.usdc.parts/written.json").unlink()
            every = len([p for p in (folder / "x.usdc.parts").rglob("*") if p.is_file()]) + 1
            with self.assertRaisesRegex(usd.Refused, rf"since:\n  .*x\.usdc\n(  .*\n){{9}}  and {every - 10} more\nM"):
                usd.export(str(build), str(folder / "x.usdc"))

            def write(world, of=usd.World.write):  # a person saves while the export runs
                (folder / "x.usda.parts/late.usda").write_text("mine")
                return of(world)

            before = files()
            with patch.object(usd.World, "write", write), self.assertRaisesRegex(usd.Refused, "since:\n.*late.usda\n"):
                usd.export(str(build), str(folder / "x.usda"))
            self.assertEqual(files(), {**before, folder / "x.usda.parts/late.usda": b"mine"})

    def test_an_export_replaces_the_one_before(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "larger").mkdir()
            larger, build = hamlet(folder / "larger", extent=(-8, -4, 4, 4)), hamlet(folder)
            for form in FORMS:
                usd.export(str(larger), str(folder / f"x.{form}"))
            # What systems and programs leave in any folder is no one's work.
            for name in (".DS_Store", "ground/._0_0.usdc", "textures/Thumbs.db", "assets/.thumbs/256x256/fir.usdc.png"):
                (folder / "x.usdc.parts" / name).parent.mkdir(parents=True, exist_ok=True)
                (folder / "x.usdc.parts" / name).write_text("")
            for form in FORMS:
                usd.export(str(build), str(folder / f"x.{form}"))
            ours, theirs = (sorted(p.relative_to(top).as_posix() for p in top.rglob("*")) for top in
                            (folder / "x.usdc.parts", self.work / "hamlet.usdc.parts"))
            self.assertEqual(ours, theirs)
            self.assertEqual((folder / "x.usdz").read_bytes(), (self.work / "hamlet.usdz").read_bytes())
            self.assertEqual(sorted(p.name for p in folder.iterdir()), ["build", "larger", "north", "pack", *sorted(
                f"x.{form}{rest}" for form in FORMS for rest in ("", ".parts") if form + rest != "usdz.parts")])

    def test_a_world_too_large_for_a_package(self):
        with patch("zipfile.ZIP64_LIMIT", 1000), self.assertRaisesRegex(usd.Refused, "write .usdc"):
            usd.export(str(self.build), str(self.work / "large.usdz"))
        self.assertEqual(list(self.work.glob("*large*")), [])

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
                    "count": 1, "indices": {"bufferView": 1, "componentType": 5123}, "values": {"bufferView": 2}}},
                {"bufferView": 1, "componentType": 5123, "count": 1, "type": "SCALAR"}]}
        # Other data lies between the first accessor's rows. The second gives one row, and the rest are 0.
        self.assertEqual(file.numbers(0), array("f", [1, 0, -1, 0, 16384 / 32767, 1 / 32767]))
        self.assertEqual(file.numbers(1), array("f", [0, 0, 0, 4, 5, 6, 0, 0, 0]))
        # As a colour, a number is 0 to 1, whatever is stored.
        self.assertEqual(file.read_colours(0)[0][0], (1, 0, 0))
        self.assertEqual(file.read_colours(1), ([(0, 0, 0), (1, 1, 1)], array("i", [0, 1, 0])))
        self.assertEqual(list(file.corners({"mode": 5}, 5)), [0, 1, 2, 1, 3, 2, 2, 3, 4])  # a strip
        self.assertEqual(list(file.corners({"mode": 6}, 4)), [0, 1, 2, 0, 2, 3])  # a fan
        self.assertIsNone(file.corners({"mode": 1}, 4))
        self.assertEqual(list(file.corners({"indices": 2}, 2)), [1])
        with self.assertRaisesRegex(usd.Refused, "model: a part has 1 vertices and an index of 1"):
            file.corners({"indices": 2}, 1)

    def test_files_and_data_a_model_names(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "leaf (old) 5%.png").write_bytes(b"\x01\x02")
            for uri in ("leaf%20%28old%29%205%25.png", "data:;base64,AQI=", "data:;base64,AQI", "data:,%01%02"):
                self.assertEqual(usd.gltf._uri(str(Path(folder) / "model.gltf"), uri), b"\x01\x02", uri)

    def read_ints(self, data, count):
        """The numbers packed_ints wrote."""
        # One LZ4 block: how many literals there are, 255 to a byte and the rest in the last, then they.
        body = data[2 if data[1] < 0xF0 else data.index(next(b for b in data[2:] if b != 255), 2) + 1:]
        common, = struct.unpack_from("<i", body)
        at, last, read = 4 + (count + 3) // 4, 0, []
        for k in range(count):
            size = (0, 1, 2, 4)[body[4 + k // 4] >> 2 * (k % 4) & 3]  # two bits for each number, then the numbers
            last += int.from_bytes(body[at:at + size], "little", signed=True) if size else common
            last = (last + (1 << 31)) % (1 << 32) - (1 << 31)  # in 32 bits, as the library adds
            at += size
            read.append(last)
        self.assertEqual(at, len(body))
        return read

    def test_packed_numbers_read_back(self):
        for values in ([7], [0] * 5, [3, -1, 300, -70000, 70000, 70001, 70002], list(range(50)), [2**31 - 1, 0, 5],
                       [-2**31, 2**31 - 1, -1, 2**31 - 1, -2**31, 5], ATTRS["seeds"]):
            self.assertEqual(self.read_ints(usd.packed_ints(array("i", values)), len(values)), values)
        values = array("i", (k * k % 1000003 for k in range(200000)))  # few steps twice, as a large world's tables
        tracemalloc.start()
        try:
            data, (_, most) = usd.packed_ints(values), tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(self.read_ints(data, len(values)), list(values))
        self.assertLess(most, 200 * len(values))  # a million things pack ten million numbers at once
        values = array("f", [0.5, -0.0, 0.0, 1e9] * 8)  # floats that repeat: each once, then where each stands
        data = usd.packed_floats(values)
        self.assertEqual(data[:5], b"t" + struct.pack("<I", 4))
        table, places = struct.unpack_from("<4f", data, 5), self.read_ints(data[29:], len(values))
        self.assertEqual(usd.raw(array("f", (table[k] for k in places))), usd.raw(values))
        self.assertIsNone(usd.packed_floats(array("f", range(32))))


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
    doc, buffers = usd.gltf.read_gltf(str(path))
    nodes, scene = doc["nodes"], {}

    def values(index):
        a = doc["accessors"][index]
        view, size = doc["bufferViews"][a["bufferView"]], usd.Model.SIZES[a["type"]]
        row = struct.Struct("<" + {5123: "H", 5125: "I", 5126: "f"}[a["componentType"]] * size)
        start, step = view.get("byteOffset", 0) + a.get("byteOffset", 0), view.get("byteStride", row.size)
        rows = [row.unpack_from(buffers[0], start + step * k) for k in range(a["count"])]
        return rows if size > 1 else [value for value, in rows]

    def local(n):
        if "matrix" in n:
            return [[n["matrix"][4 * c + r] for c in range(4)] for r in range(4)]
        m = usd.trs(n.get("translation", (0, 0, 0)), n.get("rotation", (0, 0, 0, 1)), n.get("scale", (1, 1, 1)))
        return [m[0:4], m[4:8], m[8:12], [0, 0, 0, 1]]

    def corners(node, m):
        out = []
        for p in doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
            if "POSITION" not in p["attributes"]:
                continue
            mode, points = p.get("mode", 4), [moved(m, q) for q in values(p["attributes"]["POSITION"])]
            order = values(p["indices"]) if "indices" in p else range(len(points))
            if mode == 6:
                order = [v for k in range(1, len(order) - 1) for v in (0, k, k + 1)]
            out += [points[k] for k in order] if mode > 3 else []
        for c in node.get("children", []):
            out += corners(nodes[c], times(m, local(nodes[c])))
        return out

    root = nodes[doc["scenes"][0]["nodes"][0]]
    for branch in (nodes[c] for c in root.get("children", [])):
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
            if p.IsA(UsdGeom.Mesh) and p.GetName() != "water" and UsdGeom.Imageable(p).ComputePurpose() == "default":
                # Through their memory: the library hands out an array's items one by one very slowly.
                m, points, order = matrix(p), *(memoryview(a.Get()).tolist() for a in (
                    UsdGeom.Mesh(p).GetPointsAttr(), UsdGeom.Mesh(p).GetFaceVertexIndicesAttr()))
                points = [moved(m, q) for q in points]
                out += [points[k] for k in order]
        return out

    for table, group in (("chunks", "ground"), ("instances", "instances"), ("exports", "spans"), ("meshes", "meshes")):
        for prim in Usd.PrimRange(world.GetChild(table)) if world.GetChild(table) else ():
            name, ground = prim.GetAttribute("via:name").Get(), UsdGeom.Mesh(prim.GetChild("ground"))
            # glTF has no ground that shows nothing: one that is all cut away, or that only holds fields.
            if ground and ground.GetFaceVertexIndicesAttr().Get() and ground.ComputePurpose() == "default":
                name = "c_{}_{}".format(*prim.GetAttribute("via:at").Get())
            if name and (table != "exports" or prim.HasAttribute("via:from")):
                scene[group, name] = matrix(prim), lambda prim=prim: corners(prim)
    return scene


def chapter_section(number):
    return CHAPTER.read_text(encoding="utf-8").split(f"\n## {number}. ")[1].split("\n## ")[0]


def chapter_code(section):
    """The code of one section of the chapter, about the made-up build and one of its chunks."""
    blocks = re.findall(r"^```\w*\n(.*?)^```", chapter_section(section), re.M | re.S)
    for theirs, ours in (("ford", "hamlet"), ("c128x128_500_64000_128000", "c2x2_2000_0_0"), ("house_low", "hut")):
        blocks = [block.replace(theirs, ours) for block in blocks]
    return blocks


def findings(stage):
    validators = UsdValidation.ValidationRegistry().GetOrLoadAllValidators()
    return [e.GetMessage() for e in UsdValidation.ValidationContext(validators).Validate(stage)]


def position(stage, path):
    return tuple(UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath(path)).ExtractTranslation())


def look(stage, path):
    """The material a thing's first mesh is drawn with."""
    prims = Usd.PrimRange(stage.GetPrimAtPath(path), Usd.TraverseInstanceProxies())
    mesh = next(p for p in prims if p.IsA(UsdGeom.Mesh) and UsdGeom.Imageable(p).ComputePurpose() == "default")
    return str(UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()[0].GetPath())


@unittest.skipIf(Usd is None, "usd-core is not installed")
class OfficialReaderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def open(self, name, *how):
        """A stage, checked as others will check it: official validators, Apple's checker, no file missing."""
        path = self.work / name
        stage = Usd.Stage.Open(str(path), *how)
        # A model's own strength for its normal map is kept, though a validator would rather have 1.
        self.assertEqual([m for m in findings(stage) if "Normal Map" not in m], [])
        self.assertEqual(UsdUtils.ComputeAllDependencies(str(path))[2], [])
        if APPLE_CHECKER.exists():
            run = subprocess.run([APPLE_CHECKER, path], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        return stage

    def check(self, build, forms):
        """Export a build as OpenUSD and as glTF. Find each value of the build in the stage, and compare every
        transform, and the triangles of the ground, the spans, the generated meshes and one copy of each model."""
        world = json.loads((build / "manifest.json").read_bytes())["world"]
        for form in forms:
            said = usd.export(str(build), str(self.work / f"{world}.{form}"))
            stage = self.open(f"{world}.{form}")
            self.assertEqual((UsdGeom.GetStageUpAxis(stage), UsdGeom.GetStageMetersPerUnit(stage)), ("Z", 1))
            self.find(build, stage)

        usd.gltf.export(str(build), str(self.work / "world.glb"))
        ours, theirs, seen = usd_scene(stage), gltf_scene(self.work / "world.glb"), set()
        self.assertEqual(ours.keys(), theirs.keys())
        self.assertEqual(sum(group == "instances" for group, _ in ours), said["instances"])
        for (group, name), (matrix, corners) in ours.items():
            others, their_corners = theirs[group, name]
            if group == "instances":  # of the rest the triangles tell: glTF divides their places in other ways
                for a, b in zip(matrix, others):
                    self.assertLess(math.dist(a, b), 1e-6, name)
                path = "/".join(["", world, "instances", *re.split("[.#]", name)])
                shape = str(stage.GetPrimAtPath(path).GetPrototype().GetPath())
                if shape in seen:
                    continue
                seen.add(shape)
            corners, their_corners = corners(), their_corners()
            self.assertEqual(len(corners), len(their_corners), name)
            self.assertLess(max(map(math.dist, corners, their_corners), default=0), 1e-5, name)
        return stage

    def find(self, build, stage):
        """Each value of a build where spec/usd.md puts it, and each relationship leading where it says."""
        world, m = stage.GetDefaultPrim().GetPath().pathString, json.loads((build / "manifest.json").read_bytes())

        def prim(path):
            found = stage.GetPrimAtPath(f"{world}/{path}".rstrip("/"))
            self.assertTrue(found, path)
            return found

        def plain(value):
            if isinstance(value, (bool, int, float, str)):
                return value
            return [list(v) if hasattr(v, "__len__") and not isinstance(v, str) else v for v in value]

        def passed(owner, name, value):
            if isinstance(value, dict) and value and "" not in value:
                for key, inner in value.items():
                    passed(owner, f"{name}:{usd.prim_name(key)}", inner)
                return
            found = owner.GetAttribute(name)
            self.assertEqual(bool(found), value is not None, name)
            if found:
                held = plain(found.Get())
                self.assertEqual(json.loads(held) if isinstance(held, str) and held != value else held, value, name)

        def leads(owner, name, table, names):
            paths = ["/".join([world, *([table] if table else []), *re.split("[.#]", n)]) for n in names]
            self.assertEqual([str(t) for t in owner.GetRelationship(f"via:{name}").GetTargets()], paths)
            self.assertTrue(all(map(stage.GetPrimAtPath, paths)), paths)

        for table, path, record in records(build):
            under = f"via:{table}:" if table in ("engine", "frame") else "via:"
            for key, kind in usd.KEYS[table].items():
                if kind == "*":
                    passed(prim(path), under + key, record.get(key) or None)
                elif kind:
                    found = prim(path).GetAttribute(under + key)
                    self.assertEqual(plain(found.Get()) if found else None, record.get(key), (path, key))
            if table == "footprints[]":
                leads(prim(path), "instance", "instances", [record["instance"]])
            if table == "meshes[]":
                leads(prim(path), "feature", "features", [record["feature"]])
        for output, names in m["outputs"].items():
            for name in names:
                at = "/".join(["outputs", usd.prim_name(output), *re.split("[.#]", name)])
                leads(prim(at), "feature", "features", [name])

        def primvar(field, *material):
            name = ":".join(["primvars:via", *re.split("[.#]", field), *map(usd.prim_name, material)])
            return re.sub(":indices$", ":_X69_ndices", name)

        inst, fields, (nx, _) = m["instances"], m["fields"], m["frame"]["posts"]
        names = (build / inst["names"]).read_text().split("\n") if inst["count"] else []
        tints = usd.gltf.read_npy(str(build / inst["tint"]))[1] if inst["count"] else []
        whole = {k: usd.gltf.read_npy(str(build / f["file"]))[1] for k, f in fields.items()
                 if f.get("file") and not f.get("posts") and f["role"] != "surface"}
        paths = {tuple(c["at"]): path for table, path, c in records(build) if table == "chunks[]"}
        for c in m["chunks"]:
            chunk = prim(paths[tuple(c["at"])])
            leads(chunk, "neighbours", None, [paths[tuple(at)] for at in c["neighbours"]])
            leads(chunk, "instances", "instances", [n for a, k in c["instances"].values() for n in names[a : a + k]])
            for asset, (first, count) in c["instances"].items():
                for name, tint in zip(names[first : first + count], tints[first : first + count]):
                    thing = prim("/".join(["instances", *re.split("[.#]", name)]))
                    self.assertEqual([thing.GetAttribute(f"via:{k}").Get() for k in ("name", "asset", "tint")],
                                     [name, asset, tint])
            for key in ("meshes", "features", "footprints"):
                leads(chunk, key, key, c[key])
            i0, j0, i1, j1 = c["posts"]
            held, ground = {}, chunk.GetChild("ground")
            for name, values in whole.items():
                held[primvar(name)] = b"".join(values[j * nx + i0 : j * nx + i1 + 1].tobytes()
                                               for j in range(j0, j1 + 1))
            for name, w in c["weights"].items():
                size = (i1 - i0 + 1) * (j1 - j0 + 1)
                planes = (build / w["file"]).read_bytes()[-len(w["materials"]) * size:] if w["file"] else b""
                for k, material in enumerate(w["materials"]):
                    part = (b / 255 for b in planes[k * size : (k + 1) * size])
                    held[primvar(name, material)] = array("f", part).tobytes()
            shown = {a.GetName(): memoryview(a.Get()).tobytes() for a in ground.GetAttributes()
                     if a.GetName().startswith("primvars:via:")} if ground else {}
            self.assertEqual(shown, held)

    def test_the_validators_can_fail(self):
        stage = Usd.Stage.CreateInMemory()
        UsdGeom.Mesh.Define(stage, "/mesh")
        self.assertTrue(findings(stage))

    def test_a_made_up_build(self):
        stage = self.check(hamlet(self.work), FORMS)
        for prim in stage.Traverse(Usd.TraverseInstanceProxies()):
            if prim.IsA(UsdGeom.Mesh) and UsdGeom.Imageable(prim).ComputePurpose() == "default":
                self.assertTrue(UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0], prim.GetPath())
        between = [[str(t) for t in stage.GetRelationshipAtPath(f"/hamlet/meets/{name}.via:between").GetTargets()]
                   for name in ("lane_X2E_end_X2B_pond_X2E_start", "lane_X2E_start_X2B_town_X2E_houses",
                                "north_X2E_gate_X2E_top_X2B_well")]
        self.assertEqual(between, [["/hamlet/features/lane", "/hamlet/features/pond"],
                                   ["/hamlet/features/lane", "/hamlet/instances/town/houses"],  # a set, placed as one
                                   ["/hamlet/instances/north/gate", "/hamlet/features/well"]])

        def faces(purpose):  # one post's triangles in the world, each from its lowest corner on, the outside kept
            out = []
            for p in Usd.PrimRange(stage.GetPrimAtPath("/hamlet/instances/north/gate"), Usd.TraverseInstanceProxies()):
                if p.IsA(UsdGeom.Mesh) and UsdGeom.Imageable(p).ComputePurpose() == purpose:
                    m, shape = UsdGeom.XformCache().GetLocalToWorldTransform(p), UsdGeom.Mesh(p)
                    points = [tuple(round(v, 5) for v in m.Transform(q)) for q in shape.GetPointsAttr().Get()]
                    order = list(shape.GetFaceVertexIndicesAttr().Get())
                    for k in range(0, len(order), 3):
                        face = [points[v] for v in order[k : k + 3][:: -1 if m.GetDeterminant() < 0 else 1]]
                        out.append(face[face.index(min(face)):] + face[:face.index(min(face))])
            return sorted(out)

        self.assertEqual(len(faces("default")), 3)
        self.assertEqual(faces("guide"), faces("default"))  # what things bump into faces the way it is drawn

        def layers(form):  # each file of a form as text, whichever way it was written
            files = [self.work / f"hamlet.{form}", *(self.work / f"hamlet.{form}.parts").rglob(f"*.{form}")]
            return {p.stem: re.sub(rf"\.{form}\b", ".usd", Sdf.Layer.FindOrOpen(str(p)).ExportToString())
                    for p in files}

        self.assertEqual(layers("usda"), layers("usdc"))

    def test_a_world_with_little_in_it(self):
        build = hamlet(self.work)
        whole = json.loads((build / "manifest.json").read_bytes())
        bare = [{**c, "weights": {}, "instances": {}, "meshes": [], "features": [], "footprints": []}
                for c in whole["chunks"]]
        empty = {"instances": {"count": 0}, "assets": {}, "materials": {}, "outputs": {}, "meshes": [], "exports": {}}
        (build / "nothing.json").write_text('{"features": [], "footprints": [], "meets": []}')
        nothing = {"features": "nothing.json", "meets": "nothing.json"}
        height, wet = whole["fields"]["height"], whole["fields"]["town.wet"]
        for name, fields, grounds, purpose in (
                ("no_fields", {}, 0, None), ("a_field_alone", {"town.wet": wet}, 2, "guide"),
                ("ground_alone", {"height": height}, 2, "default")):
            (build / "manifest.json").write_text(json.dumps(
                {**whole, **empty, **nothing, "world": name, "chunks": bare, "fields": fields}))
            usd.export(str(build), str(self.work / f"{name}.usdc"))
            stage = self.open(f"{name}.usdc")
            meshes = [p for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)]
            self.assertEqual([p.GetName() for p in meshes], ["ground"] * grounds)
            self.assertEqual({UsdGeom.Imageable(p).ComputePurpose() for p in meshes}, {purpose} - {None})
        unbound = {k: {"colour": None, "params": {}} for k in whole["materials"]}  # painted, and in no pack
        (build / "manifest.json").write_text(json.dumps({**whole, "world": "unbound", "materials": unbound}))
        usd.export(str(build), str(self.work / "unbound.usdc"))
        stage = self.open("unbound.usdc")
        ground = UsdGeom.Mesh(stage.GetPrimAtPath("/unbound/chunks/c2x2_2000_n4000_0/ground"))
        self.assertEqual({tuple(round(v, 6) for v in c) for c in ground.GetDisplayColorAttr().Get()}, {(0.8, 0.8, 0.8)})

    def rebuild(self, later, name="hamlet.usdc"):
        """Export the made-up world, or a later build of it: the cottage stands in other ground, the old oak is
        gone, and the land has grown to the west and the south."""
        things = {k: v for k, v in THINGS.items() if k != "old_oak"}
        things["cottage"] = ("hut", 2000, 3500, 0.25, 90000, 1, 1)
        with tempfile.TemporaryDirectory() as folder:
            build = hamlet(Path(folder), (-8, -4, 4, 4), things) if later else hamlet(Path(folder))
            usd.export(str(build), str(self.work / name))

    def edits(self):
        """Section 7's layer, and two more edits written through the library: on the ground, and on the oak."""
        (self.work / "edits.usda").write_text(chapter_code(7)[0], encoding="utf-8")
        stage = Usd.Stage.Open(str(self.work / "edits.usda"))
        ground = stage.GetPrimAtPath("/hamlet/chunks/c2x2_2000_0_0")
        UsdShade.MaterialBindingAPI.Apply(ground).Bind(UsdShade.Material(stage.GetPrimAtPath("/hamlet/red")),
                                                       UsdShade.Tokens.strongerThanDescendants)
        stage.GetPrimAtPath("/hamlet/instances/old_oak").SetActive(False)
        stage.GetRootLayer().Save()

    def lost(self):
        """What section 7's script prints of those edits."""
        with redirect_stdout(io.StringIO()) as said:
            exec(chapter_code(7)[2].replace("edits.usda", str(self.work / "edits.usda")), {})
        return said.getvalue().split()

    def test_edits_outlive_a_rebuild(self):
        for later, cottage, chunk, lost in ((False, (-1, 7, 0.5), [0, 0], []),
                                            (True, (2, 9.5, 0.25), [2, 1], ["/hamlet/instances/old_oak"])):
            self.rebuild(later)
            if not later:
                self.edits()
            with self.subTest(later=later):
                stage = self.open("edits.usda")
                self.assertEqual(position(stage, "/hamlet/instances/cottage"), cottage)  # 6 m north of Via's place
                self.assertEqual(look(stage, "/hamlet/instances/cottage"), "/hamlet/red")
                self.assertNotEqual(look(stage, "/hamlet/instances/trees/s8000_1_n1"), "/hamlet/red")  # the same model
                self.assertEqual(look(stage, "/hamlet/chunks/c2x2_2000_0_0"), "/hamlet/red")
                self.assertEqual(position(stage, "/hamlet/chunks/c2x2_2000_0_0"), (0, 0, 0))  # the same ground
                self.assertNotEqual(look(stage, "/hamlet/chunks/c2x2_2000_n4000_0"), "/hamlet/red")
                self.assertEqual(self.lost(), lost)
                del stage

    def test_an_edit_of_the_ground_fits_or_is_named(self):
        edge = "/hamlet/chunks/c1x2_2000_4000_0"
        for width, lost in ((6, []), (8, [edge, f"{edge}/ground"])):  # the world ends half a chunk on, then a whole one
            with tempfile.TemporaryDirectory() as folder:
                usd.export(str(hamlet(Path(folder), (-4, 0, width, 4))), str(self.work / "hamlet.usdc"))
            if not lost:
                stage = Usd.Stage.CreateNew(str(self.work / "edits.usda"))
                stage.GetRootLayer().subLayerPaths.append("./hamlet.usdc")
                points = UsdGeom.Mesh(stage.GetPrimAtPath(f"{edge}/ground")).GetPointsAttr()
                points.Set([(x, y, z + 1) for x, y, z in points.Get()])  # a person raises the edge by a metre
                stage.GetRootLayer().Save()
                del points, stage
            stage = Usd.Stage.Open(str(self.work / "edits.usda"))
            for prim in stage.GetPrimAtPath("/hamlet/chunks").GetChildren():
                ground = UsdGeom.Mesh(prim.GetChild("ground"))
                if prim.IsDefined():
                    fits, why = UsdGeom.Mesh.ValidateTopology(
                        ground.GetFaceVertexIndicesAttr().Get(), ground.GetFaceVertexCountsAttr().Get(),
                        len(ground.GetPointsAttr().Get()))
                    self.assertTrue(fits, why)
            self.assertEqual(sorted(self.lost()), lost)
            del prim, ground, stage

    def test_each_kind_of_edit(self):
        self.rebuild(False)
        stage = Usd.Stage.CreateNew(str(self.work / "mine.usda"))
        stage.GetRootLayer().subLayerPaths.append("./hamlet.usdc")
        prim = stage.GetPrimAtPath
        prim("/hamlet/instances/cottage").GetAttribute("xformOp:translate").Set((5, 1, 0))  # one place for good
        self.assertEqual(position(stage, "/hamlet/instances/cottage"), (5, 1, 0))
        prim("/hamlet/instances/town").SetActive(False)  # a whole group
        self.assertFalse(prim("/hamlet/instances/town/houses/lot_3"))

        colour = "/looks/colour/surface.inputs:diffuseColor"
        stage.GetAttributeAtPath(f"/hamlet/assets/hut{colour}").Set((0, 0, 1))  # every copy of a model
        self.assertEqual(stage.GetAttributeAtPath(f"/hamlet/instances/cottage{colour}").Get(), (0, 0, 1))
        self.assertNotEqual(stage.GetAttributeAtPath(f"/hamlet/instances/trees/s8000_1_n1{colour}").Get(), (0, 0, 1))

        fir, copy = "/hamlet/assets/fir", "/hamlet/instances/trees/s8000_0_n1"
        prim(f"{fir}/model").GetVariantSet("LOD").SetVariantSelection("LOD1")  # a coarser copy
        self.assertEqual([p.GetName() for p in prim(f"{copy}/model").GetChildren()], ["lod1"])
        prim(copy).SetInstanceable(False)
        prim(f"{copy}/model").GetVariantSet("LOD").SetVariantSelection("LOD0")  # and on one thing alone
        self.assertEqual([p.GetName() for p in prim(f"{copy}/model").GetChildren()], ["lod0"])

        look = UsdShade.MaterialBindingAPI.Apply(prim(copy))  # paint, over a mesh with groups of its own
        look.Bind(UsdShade.Material.Define(stage, "/hamlet/red"), UsdShade.Tokens.strongerThanDescendants)
        groups = prim(f"{copy}/model/lod0/fir_tree/top/cones").GetChildren()
        self.assertEqual([str(UsdShade.MaterialBindingAPI(group).ComputeBoundMaterial()[0].GetPath())
                          for group in groups], ["/hamlet/red"] * 2)

    def test_a_model_of_ones_own(self):
        mine = Usd.Stage.CreateNew(str(self.work / "my_house.usdc"))
        UsdGeom.SetStageUpAxis(mine, "Z")
        UsdGeom.SetStageMetersPerUnit(mine, 1)
        mine.SetDefaultPrim(UsdGeom.Xform.Define(mine, "/house").GetPrim())
        UsdGeom.Cube.Define(mine, "/house/finished")
        mine.GetRootLayer().Save()
        _, layer, _ = chapter_code(7)
        for form in FORMS:
            self.rebuild(False, f"hamlet.{form}")
            for asset, thing, collides in (("hut", "cottage", "Cube"), ("fir", "trees/s8000_0_n1", "Mesh"),
                                           ("oak", "old_oak", "Mesh")):  # a shape Via draws, a model, a stand-in
                with self.subTest(form=form, asset=asset):
                    (self.work / f"{form}_{asset}.usda").write_text(
                        f'#usda 1.0\n(\n    defaultPrim = "hamlet"\n    metersPerUnit = 1\n    upAxis = "Z"\n'
                        f'    subLayers = [@./hamlet.{form}@]\n)\n' + layer.replace('"hut"', f'"{asset}"'))
                    stage = self.open(f"{form}_{asset}.usda")
                    copy = Usd.PrimRange(stage.GetPrimAtPath(f"/hamlet/instances/{thing}"), Usd.TraverseInstanceProxies())
                    self.assertEqual([(p.GetName(), p.GetTypeName(), UsdGeom.Imageable(p).ComputePurpose()) for p in copy
                                      if p.IsA(UsdGeom.Gprim)],
                                     [("collision", collides, "guide"), ("finished", "Cube", "default")])

    def test_a_part_of_a_world(self):
        self.rebuild(False)
        stage = Usd.Stage.Open(str(self.work / "hamlet.usdc"), Usd.Stage.LoadNone)
        self.assertEqual({str(p.GetPath()).split("/")[3] for p in stage.Traverse(Usd.PrimAllPrimsPredicate)
                          if p.IsA(UsdGeom.Mesh) and p.GetAttribute("points").Get()},
                         {"bale", "hut", "oak", "shed"})  # the shapes Via draws are in the first file
        usual, wide = re.findall(r"`(stage\.Traverse\([^`]*)`", chapter_section(8))

        def found(loop, stage=stage):
            return {str(p.GetPath()) for p in eval(loop, {"Usd": Usd, "stage": stage})}

        things = {"/".join(["/hamlet/instances", *usd.steps(name)]): thing[0] for name, thing in THINGS.items()}
        every = {*things, "/hamlet/chunks/c2x2_2000_n4000_0", "/hamlet/chunks/c2x2_2000_0_0"}
        self.assertEqual(found(usual) & every,
                         {path for path, asset in things.items() if asset not in ("fir", "north.post")})
        whole = found(wide)
        self.assertEqual(whole & every, every)
        self.assertLessEqual(whole, found(usual, self.open("hamlet.usdc")))  # no class, as with all loaded
        self.assertEqual([(way, len(getattr(stage.GetPrimAtPath("/hamlet/chunks"), way)())) for way in
                          re.findall(r"`(Get\w*Children)\(\)`", chapter_section(8))],
                         [("GetAllChildren", 2), ("GetChildren", 0)])
        box = UsdGeom.BBoxCache(0, ["default"], useExtentsHint=True).ComputeWorldBound(
            stage.GetPrimAtPath("/hamlet/instances/trees/s8000_0_n1")).ComputeAlignedRange()
        self.assertGreater(box.GetSize()[2], 1.9)  # how large each thing is, before its model is read
        stage.SetEditTarget(stage.GetSessionLayer())
        stage.GetPrimAtPath("/hamlet/instances/cottage").SetActive(False)  # what a person hides stays hidden,
        stage.OverridePrim("/hamlet/instances/gone")  # and an edit of nothing is no thing
        self.assertEqual(whole ^ found(wide), {"/hamlet/instances/cottage"})
        names, (script, cut) = {"Usd": Usd}, chapter_code(8)
        exec(script.replace("hamlet.usdc", str(self.work / "hamlet.usdc")), names)
        loaded = sorted(str(p) for p in names["stage"].GetLoadSet() if "Prototype" not in str(p))
        self.assertIn("/hamlet/chunks/c2x2_2000_0_0", loaded)
        self.assertNotIn("/hamlet/chunks/c2x2_2000_n4000_0", loaded)
        self.assertIn("/hamlet/meshes/pond/deck", loaded)
        self.assertIn("/hamlet/instances/north/gate", loaded)
        self.assertNotIn("/hamlet/instances/town/houses/lot_x2_y3", loaded)

        def part(world, chunk="c2x2_2000_0_0"):
            """A chunk as a file of its own."""
            code = cut.replace("c2x2_2000_0_0", chunk).replace("hamlet.usdc", str(self.work / world))
            exec(code.replace("part.usdc", str(self.work / f"part_{chunk}.usdc")), {"Usd": Usd})
            return self.open(f"part_{chunk}.usdc")

        def drawn(stage, *paths):
            """Each mesh below some prims: where it stands, its points, and its material."""
            return {str(p.GetPath()): (UsdGeom.XformCache().GetLocalToWorldTransform(p),
                                       list(UsdGeom.Mesh(p).GetPointsAttr().Get()),
                                       str(UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0].GetPath()))
                    for path in paths for p in Usd.PrimRange(stage.GetPrimAtPath(path), Usd.TraverseInstanceProxies())
                    if p.IsA(UsdGeom.Mesh)}

        chunk = part("hamlet.usdc")
        shown = drawn(chunk, "/hamlet")
        self.assertEqual(shown, drawn(self.open("hamlet.usdc"), *names["wanted"]))
        self.assertLessEqual({"/hamlet/meshes/pond/deck", "/hamlet/chunks/c2x2_2000_0_0/ground"}, shown.keys())
        pictures = [a.Get().path for p in chunk.TraverseAll() for a in p.GetAttributes()
                    if a.GetName() == "inputs:file"]
        self.assertTrue(pictures and all(map(os.path.isabs, pictures)), pictures)
        (self.work / "edits.usda").write_text(chapter_code(7)[0], encoding="utf-8")
        self.assertEqual(look(part("edits.usda", "c2x2_2000_n4000_0"), "/hamlet/instances/cottage"), "/hamlet/red")

    def test_worlds_joined_and_chosen(self):
        head = '#usda 1.0\n(\n    defaultPrim = "{}"\n    metersPerUnit = 1\n    upAxis = "Z"\n)\n'
        island, choice = chapter_code(9)
        self.rebuild(False)
        self.edits()
        (self.work / "edits.usda").rename(self.work / "harbour_edits.usda")
        self.rebuild(True, "north.usdc")
        (self.work / "island.usda").write_text(head.format("island") + island)
        stage = self.open("island.usda")
        self.assertEqual(position(stage, "/island/harbour/instances/cottage"), (-1, -1993, 0.5))  # with its edits
        self.assertEqual(look(stage, "/island/harbour/instances/cottage"), "/island/harbour/red")
        self.assertEqual(position(stage, "/island/north/instances/cottage"), (2, 3.5, 0.25))
        colour = "looks/colour/surface.inputs:diffuseColor"  # an edit of one world's model, from the joining layer
        stage.GetAttributeAtPath(f"/island/north/assets/hut/{colour}").Set((0, 0, 1))
        self.assertEqual(stage.GetAttributeAtPath(f"/island/north/instances/cottage/{colour}").Get(), (0, 0, 1))
        self.assertNotEqual(stage.GetAttributeAtPath(f"/island/harbour/instances/cottage/{colour}").Get(), (0, 0, 1))
        stage.Unload("/island/harbour")
        self.assertFalse(stage.GetPrimAtPath("/island/harbour/instances"))
        stage.Load("/island/harbour", Usd.LoadWithoutDescendants)  # names, places and facts, and no model
        tree = "/island/harbour/instances/trees/s8000_0_n1"
        self.assertEqual(position(stage, tree), (3.999, -1996.001, 2))
        self.assertEqual(stage.GetPrimAtPath(tree).GetAttribute("via:asset").Get(), "fir")
        self.assertFalse(stage.GetPrimAtPath(f"{tree}/model/lod0"))
        stage.Load("/island/harbour")
        self.assertTrue(stage.GetPrimAtPath(f"{tree}/model/lod0"))

        self.rebuild(True, "hamlet_downstream.usdc")
        (self.work / "choice.usda").write_text(head.format("hamlet") + choice)
        stage = self.open("choice.usda")
        stage.OverridePrim("/hamlet/instances/cottage").CreateAttribute("mine", Sdf.ValueTypeNames.String).Set("kept")
        for change, at in (("none", (-1, 1, 0.5)), ("downstream", (2, 3.5, 0.25))):
            stage.GetDefaultPrim().GetVariantSet("change").SetVariantSelection(change)
            self.assertEqual(position(stage, "/hamlet/instances/cottage"), at)
            self.assertEqual(stage.GetPrimAtPath("/hamlet/instances/cottage").GetAttribute("mine").Get(), "kept")

    @unittest.skipUnless(os.environ.get("VIA"), "VIA does not name the via program")
    def test_ford_rebuilt_under_edits(self):
        """The chapter's own example, on the real world it is about: Ford as it is, with its change
        `downstream`, and grown by a chunk to the west and the south."""
        world, chunk = self.work / "ford", "/ford/chunks/c128x128_500_64000_128000"
        shutil.copytree(CHAPTER.parents[1] / "examples" / "ford", world, ignore=shutil.ignore_patterns(".via"))
        text = (world / "world.toml").read_text(encoding="utf-8")
        (self.work / "edits.usda").write_text(chapter_code(7)[0].replace("hamlet", "ford"), encoding="utf-8")
        for name, extent, args in (("as it is", "[0, 0, 256, 256]", []),
                                   ("downstream", "[0, 0, 256, 256]", ["--change", "downstream"]),
                                   ("grown", "[-64, -64, 256, 256]", [])):
            (world / "world.toml").write_text(text.replace("[0, 0, 256, 256]", extent, 1), encoding="utf-8")
            run = [os.environ["VIA"], "build", str(world / "world.toml"), "--out", str(self.work / "build"), *args]
            subprocess.run(run, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            usd.export(str(self.work / "build"), str(self.work / "ford.usdc"))
            if name == "as it is":
                stage = Usd.Stage.Open(str(self.work / "edits.usda"))
                ground = stage.GetPrimAtPath(chunk)
                UsdShade.MaterialBindingAPI.Apply(ground).Bind(UsdShade.Material(stage.GetPrimAtPath("/ford/red")),
                                                               UsdShade.Tokens.strongerThanDescendants)
                stage.GetRootLayer().Save()
            with self.subTest(name):
                stage, plain = self.open("edits.usda"), Usd.Stage.Open(str(self.work / "ford.usdc"))
                self.assertEqual(plain.GetDefaultPrim().GetAttribute("via:frame:extent").Get(), json.loads(extent))
                x, y, z = position(plain, "/ford/instances/cottage")
                self.assertLess(math.dist(position(stage, "/ford/instances/cottage"), (x, y + 6, z)), 1e-6)
                self.assertEqual(look(stage, "/ford/instances/cottage"), "/ford/red")
                self.assertEqual(look(stage, chunk), "/ford/red")
                self.assertEqual(position(stage, chunk), (64, 128, 0))
                self.assertEqual(self.lost(), [])
            stage = plain = None

    def test_given_builds(self):
        for build in BUILDS:
            with self.subTest(build):
                self.check(Path(build), ["usdc"])


if __name__ == "__main__":
    BUILDS = sys.argv[1:]
    if BUILDS and Usd is None:
        sys.exit("Comparing builds needs usd-core: use the second command at the top of this file.")
    unittest.main(argv=sys.argv[:1])
