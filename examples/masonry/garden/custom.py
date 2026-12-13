"""Read the simple static GLB profile used by the garden's custom insert."""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

from stonework import insert_mounts

_INDEX_FORMAT = {5121: "<B", 5123: "<H", 5125: "<I"}
_ORIGIN = (0, 0, 0)


def read_insert(path: str | Path):
    """Return indexed triangles and named mount facts in local Via millimetres."""
    path = Path(path)
    try:
        doc, body = _read_glb(path.read_bytes())
        triangles, mounts = _scene(doc, body)
    except (
        OSError,
        KeyError,
        TypeError,
        ValueError,
        OverflowError,
        struct.error,
    ) as error:
        raise ValueError(f"{path}: custom insert: {error}") from error
    return tuple(triangles), mounts


def _read_glb(raw):
    if len(raw) < 28 or struct.unpack_from("<4sII", raw) != (b"glTF", 2, len(raw)):
        raise ValueError("export a complete binary glTF 2.0 file (.glb)")
    json_length, kind = struct.unpack_from("<I4s", raw, 12)
    at = 20 + json_length
    if kind != b"JSON" or json_length % 4 or at + 8 > len(raw):
        raise ValueError("GLB needs a JSON chunk followed by an embedded BIN chunk")
    bin_length, kind = struct.unpack_from("<I4s", raw, at)
    if kind != b"BIN\0" or bin_length % 4 or at + 8 + bin_length != len(raw):
        raise ValueError("GLB needs one complete embedded BIN chunk")
    doc = json.loads(raw[20:at])
    if doc["asset"]["version"] != "2.0":
        raise ValueError("export binary glTF 2.0")
    buffers = doc["buffers"]
    if len(buffers) != 1 or "uri" in buffers[0]:
        raise ValueError("embed the geometry in the GLB's single binary buffer")
    length = _natural(buffers[0]["byteLength"], "buffer byteLength")
    if not length <= bin_length <= length + 3:
        raise ValueError("GLB buffer byteLength does not match the embedded BIN chunk")
    if any(
        "uri" in image and not str(image["uri"]).startswith("data:")
        for image in doc.get("images", [])
    ):
        raise ValueError("embed the model's textures in the GLB")
    if doc.get("extensionsRequired"):
        raise ValueError(
            "disable required glTF extensions when exporting the custom insert"
        )
    return doc, memoryview(raw)[at + 8 : at + 8 + length]


def _scene(doc, body):
    if doc.get("animations"):
        raise ValueError("bake the final static shape and remove animation")
    scene = _item(doc["scenes"], doc.get("scene", 0), "default scene")
    pending = [(index, _ORIGIN) for index in reversed(scene["nodes"])]
    seen = set()
    triangles = []
    mounts = insert_mounts()
    missing = set(mounts)
    while pending:
        index, parent = pending.pop()
        node = _item(doc["nodes"], index, "node")
        label = f"node {index} ({node.get('name', 'unnamed')})"
        if index in seen:
            raise ValueError(
                f"{label} appears more than once; export a tree of scene nodes"
            )
        seen.add(index)
        offset = _translation(node, parent, label)
        name = node.get("name", "")
        if isinstance(name, str) and name.startswith("mount_") and name[6:] in mounts:
            mount = name.removeprefix("mount_")
            if mount not in missing:
                raise ValueError(f"mount_{mount} must appear once in the active scene")
            if any(field in node for field in ("mesh", "camera", "skin")):
                raise ValueError(f"mount_{mount} must be an empty")
            x, y, z = (round(value) for value in _via_mm(offset, label))
            mounts[mount].update(at=[x, y], rise=z)
            missing.remove(mount)
        if "mesh" in node:
            mesh = _item(doc["meshes"], node["mesh"], f"{label} mesh")
            if "weights" in mesh:
                raise ValueError(f"{label}: bake and remove morph targets")
            for prim in mesh["primitives"]:
                triangles.extend(_primitive(doc, body, prim, offset, label))
        pending.extend((child, offset) for child in reversed(node.get("children", [])))
    if missing:
        names = ", ".join(f"mount_{name}" for name in sorted(missing))
        raise ValueError(f"{names} missing; add the named empties to the active scene")
    if not triangles:
        raise ValueError("the active scene has no indexed mesh triangles")
    return triangles, mounts


def _translation(node, parent, label):
    if (
        "matrix" in node
        or node.get("rotation", [0, 0, 0, 1]) != [0, 0, 0, 1]
        or node.get("scale", [1, 1, 1]) != [1, 1, 1]
    ):
        raise ValueError(
            f"{label}: apply transforms to bake rotations and scale before exporting"
        )
    if "skin" in node or "weights" in node or node.get("extensions"):
        raise ValueError(
            f"{label}: bake or remove skin, morph weights, and node extensions"
        )
    local = node.get("translation", _ORIGIN)
    if len(local) != 3 or not all(
        type(value) in (int, float) and math.isfinite(value) for value in local
    ):
        raise ValueError(f"{label}: supply a finite xyz translation")
    return tuple(parent[i] + local[i] for i in range(3))


def _primitive(doc, body, prim, offset, label):
    if prim.get("mode", 4) != 4 or "indices" not in prim:
        raise ValueError(f"{label}: triangulate and export indexed triangles")
    if prim.get("extensions") or "targets" in prim:
        raise ValueError(
            f"{label}: bake morph targets and disable mesh compression and extensions"
        )
    attributes = prim["attributes"]
    if any(key.startswith(("JOINTS_", "WEIGHTS_")) for key in attributes):
        raise ValueError(f"{label}: bake and remove skinning attributes")
    positions = [
        _via_mm(tuple(point[i] + offset[i] for i in range(3)), label)
        for point in _accessor(doc, body, attributes["POSITION"], "VEC3", {5126: "<3f"})
    ]
    indices = [
        index
        for (index,) in _accessor(doc, body, prim["indices"], "SCALAR", _INDEX_FORMAT)
    ]
    if len(indices) % 3:
        raise ValueError(f"{label}: triangle index count must be a multiple of three")
    if max(indices) >= len(positions):
        raise ValueError(f"{label}: index outside the POSITION accessor")
    return (
        (positions[indices[i]], positions[indices[i + 1]], positions[indices[i + 2]])
        for i in range(0, len(indices), 3)
    )


def _accessor(doc, body, index, shape, formats):
    label = f"accessor {index}"
    item = _item(doc["accessors"], index, "accessor")
    component = item["componentType"]
    if (
        item["type"] != shape
        or component not in formats
        or item.get("normalized", False)
    ):
        raise ValueError(
            f"{label}: export {shape} with supported unnormalized components"
        )
    if "sparse" in item:
        raise ValueError(f"{label}: bake sparse accessors into the embedded GLB buffer")
    view = _item(doc["bufferViews"], item["bufferView"], f"{label} bufferView")
    if view["buffer"] != 0 or view.get("extensions"):
        raise ValueError(f"{label}: disable compression and embed the bufferView")
    reader = struct.Struct(formats[component])
    stride = _natural(view.get("byteStride", reader.size), f"{label} byteStride")
    base = _natural(view.get("byteOffset", 0), f"{label} bufferView byteOffset")
    length = _natural(view["byteLength"], f"{label} bufferView byteLength")
    start = _natural(item.get("byteOffset", 0), f"{label} byteOffset")
    count = _natural(item["count"], f"{label} count")
    if not count or stride < reader.size:
        raise ValueError(
            f"{label}: bufferView stride and accessor count must fit the elements"
        )
    if base + length > len(body) or start + (count - 1) * stride + reader.size > length:
        raise ValueError(f"{label}: accessor extends beyond its bufferView")
    return (reader.unpack_from(body, base + start + i * stride) for i in range(count))


def _natural(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer")
    return value


def _item(items, index, label):
    if _natural(index, label) >= len(items):
        raise ValueError(f"{label} index {index} is outside the GLB")
    return items[index]


def _via_mm(point, label):
    x, y, z = point
    converted = (x * 1000, -z * 1000, y * 1000)
    if not all(abs(value) <= 1_000_000_000 for value in converted):
        raise ValueError(
            f"{label}: export finite positions in metres within the measurement range"
        )
    return converted
