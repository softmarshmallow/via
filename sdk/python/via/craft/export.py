"""Bake a static inventory copy, retaining named local parts and face ranges for review."""

import json
import re
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import numpy as np

from .binary import glb
from .changes import digest, verify
from .fit import check_area
from .shapes import rotation_rows


def fingerprint(*arrays):
    result = sha256()
    for values in arrays:
        data = np.asarray(values, "<f8")
        result.update(str(data.shape).encode())
        result.update(data.tobytes())
    return result.hexdigest()


def check_winding(part, rotation, vertices):
    """Compare oriented double areas in placed axes, in square millimetres."""
    # Translation cancels from the source edges. Shading normals can be custom.
    a, b, c = part.points[part.faces].astype(float).transpose(1, 0, 2)
    source = np.cross(b - a, c - a)
    if rotation is not None:
        source = source @ np.asarray(rotation).T
    delivered = vertices[part.faces].astype(float)
    a, b, c = delivered.transpose(1, 0, 2)
    result = np.cross(b - a, c - a) * 1e6
    alignment = np.sum(source * result, axis=1)
    failed = ~np.isfinite(alignment) | (alignment <= 0)
    if failed.any():
        check_area(part.name, delivered, "GLB float32 metres")
        i = int(np.argmax(failed))
        issue = "reversed" if np.isfinite(alignment[i]) and alignment[i] < 0 else "unknown"
        raise ValueError(
            f"{part.name} triangle {i} winding {issue} in GLB float32 metres. "
            "Move the part nearer the origin or refit the triangle."
        )


def _position(name, xyz):
    values = np.asarray(xyz)
    if values.shape != (3,) or values.dtype.kind not in "fiu" or not np.isfinite(values).all():
        raise ValueError(f"{name} needs a finite XYZ position in mm.")
    # Keep individual integer coordinates intact in mixed integer/float records.
    return [x.item() if isinstance(x, np.generic) else x for x in xyz]


def encode(parts, mounts, level="close", *, material=None, image=None):
    """Encode named parts in mm. Bind supplied glTF materials and PNGs, if any."""
    if not isinstance(level, str) or not level.strip():
        raise ValueError("Name the detail level before export.")
    for key in mounts:
        if not isinstance(key, str) or not re.fullmatch("[a-z][a-z0-9_]{0,47}", key):
            raise ValueError(f"Invalid mount {key!r}. Use a simple Via id.")
        if key in ("start", "end", "ground"):
            raise ValueError(f"Mount {key} is reserved. Choose another name such as tip.")
    mounts = {key: _position(key, pos) for key, pos in mounts.items()}
    groups = {}
    records = {}
    for part in parts:
        if not isinstance(part.name, str) or not part.name.strip():
            raise ValueError("Give every part a nonempty name before grouping.")
        if part.name in records:
            raise ValueError(f"Repeated part {part.name}. Give each fitting its own name.")
        if not isinstance(part.finish, str) or not part.finish.strip():
            raise ValueError(f"{part.name} needs a nonempty finish name.")
        # A bad index can otherwise reach a neighbour after grouping or wrap on uint conversion.
        faces = part.faces
        if (
            faces.ndim != 2
            or faces.shape[1] != 3
            or not faces.size
            or faces.dtype.kind not in "iu"
            or faces.min() < 0
            or faces.max() >= len(part.points)
        ):
            raise ValueError(f"{part.name} needs triangles with each index inside its own vertex array.")
        if (
            part.points.shape != (len(part.points), 3)
            or part.normals.shape != part.points.shape
            or part.uv.shape != (len(part.points), 2)
        ):
            raise ValueError(
                f"{part.name} needs XYZ positions, matching normals and UVs, and an XYZ offset."
            )
        for label, attr in (("normals", part.normals), ("UVs", part.uv)):
            if not np.isfinite(attr).all() or np.abs(attr).max() > np.finfo(np.float32).max:
                raise ValueError(f"{part.name} needs finite float32 {label}.")
        records[part.name] = {
            "shape": fingerprint(part.points, part.faces),
            "shading": fingerprint(part.normals, part.uv),
            "at_mm": _position(part.name, part.at),
            "finish": part.finish,
        }
        groups.setdefault(part.finish, []).append(part)

    if not records:
        raise ValueError("Supply at least one part with triangles.")
    buf = bytearray()
    doc = {
        key: []
        for key in ("accessors", "bufferViews", "images", "textures", "materials", "meshes", "nodes")
    }

    def add(key, row):
        doc[key].append(row)
        return len(doc[key]) - 1

    def view(raw):
        index = add("bufferViews", {"buffer": 0, "byteOffset": len(buf), "byteLength": len(raw)})
        buf.extend(raw)
        buf.extend(bytes(-len(raw) % 4))
        return index

    def stream(data, kind, dtype="<f4"):
        a = np.ascontiguousarray(data, dtype)
        return add(
            "accessors",
            {
                "bufferView": view(a.tobytes()),
                "type": kind,
                "count": len(a),
                "componentType": {"<f4": 5126, "<u2": 5123, "<u4": 5125}[dtype],
                "min": a.min(axis=0).tolist(),
                "max": a.max(axis=0).tolist(),
            },
        )

    textures = {}
    image_hashes = []

    def texture(name):
        if name not in textures:
            if image is None:
                raise ValueError(f"{name} needs a PNG. Supply image(key) when binding a texture.")
            data = image(name)
            if not isinstance(data, bytes) or not data.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError(f"{name} needs PNG bytes.")
            image_hashes.append(sha256(data).hexdigest())
            index = add("images", {"name": name, "bufferView": view(data), "mimeType": "image/png"})
            textures[name] = add("textures", {"source": index})
        return {"index": textures[name]}

    def binding(value, key=""):
        # Derive the comparison from the actual material. Never evaluate the
        # callback twice or treat a change of texture slot as an art edit.
        if isinstance(value, dict):
            if key.endswith("Texture"):
                index = value.get("index")
                if type(index) is not int or not 0 <= index < len(image_hashes):
                    raise ValueError("Bind textures with texture(key) from the material callback.")
                return {"sha256": image_hashes[index], **{k: v for k, v in value.items() if k != "index"}}
            return {k: v if k == "extras" else binding(v, k) for k, v in value.items()}
        return value

    ranges = {}
    for finish, group in sorted(groups.items()):
        row = {"name": finish} if material is None else material(finish, level, texture)
        if not isinstance(row, dict):
            raise ValueError(f"{finish} needs a glTF material dictionary.")
        # The next callback may reuse the same nested template.
        paint = add("materials", deepcopy(row))
        appearance = digest(binding(row))
        points = []
        normals = []
        uv = []
        faces = []
        vertex_count = face_count = 0
        for part in sorted(group, key=lambda p: p.name):
            ranges[part.name] = {"mesh": len(doc["meshes"]), "first": face_count, "count": len(part.faces)}
            records[part.name]["material"] = appearance
            local, directions = part.points, part.normals
            rotation = rotation_rows(part.rotation)
            if rotation is not None:
                records[part.name]["rotation"] = [list(row) for row in rotation]
                axes = np.asarray(rotation).T
                local, directions = local @ axes, directions @ axes
            vertices = np.asarray((local + part.at) * 0.001, "<f4")
            if not np.isfinite(vertices).all():
                bad = ~np.isfinite(vertices[part.faces]).all(axis=(1, 2))
                where = f" triangle {np.argmax(bad)}" if bad.any() else ""
                raise ValueError(f"{part.name}{where} has non-finite positions. Check the frame and units.")
            check_winding(part, rotation, vertices)
            points.append(vertices)
            normals.append(directions)
            uv.append(part.uv)
            faces.append(part.faces.astype(np.int64, copy=False) + vertex_count)
            vertex_count += len(part.points)
            face_count += len(part.faces)
        attrs = {
            "POSITION": stream(np.concatenate(points), "VEC3"),
            "NORMAL": stream(np.concatenate(normals), "VEC3"),
            "TEXCOORD_0": stream(np.concatenate(uv), "VEC2"),
        }
        indices = stream(
            np.concatenate(faces).reshape(-1, 1), "SCALAR", "<u2" if vertex_count < 65536 else "<u4"
        )
        primitive = {"attributes": attrs, "indices": indices, "material": paint}
        mesh = add("meshes", {"name": finish, "primitives": [primitive]})
        add("nodes", {"name": finish, "mesh": mesh})
    for name, pos in mounts.items():
        add("nodes", {"name": "mount_" + name, "translation": [x * 0.001 for x in pos]})
    # Optional glTF collections must contain at least one item when present.
    if not textures:
        del doc["images"], doc["textures"]
    doc["scenes"] = [{"nodes": list(range(len(doc["nodes"])))}]
    records = {
        "level": level,
        "parts": records,
        "mounts": {k: {"at_mm": list(v)} for k, v in mounts.items()},
        "triangles": ranges,
    }
    doc["extras"] = {"craft": digest(records)}
    model = glb(doc, buf)
    return model, {"sha256": sha256(model).hexdigest(), **records}


def write_pack(folder, asset, copies):
    """Write one static object, with optional play and far copies, after all checks pass."""
    folder = Path(folder)
    if not isinstance(asset, str) or not re.fullmatch("[a-z][a-z0-9_]{0,47}", asset):
        raise ValueError(
            "Use an asset id of up to 48 lowercase letters, digits or underscores starting with a letter."
        )
    details = ("play", "far")
    if "close" not in copies:
        raise ValueError(f"{asset} needs a close copy. Export it with any lower levels.")
    for level, (model, receipt) in copies.items():
        if level != "close" and level not in details:
            raise ValueError(f"{asset} has unknown level {level}. Use close, play or far.")
        try:
            verify(model, receipt)
        except ValueError as error:
            raise ValueError(f"{asset} {level} copy. {error}") from error
        if receipt["level"] != level:
            raise ValueError(f"{asset} expected {level}. Re-export the matching copy.")
    folder.mkdir(parents=True, exist_ok=True)
    for name, (model, receipt) in copies.items():
        (folder / (name + ".glb")).write_bytes(model)
        (folder / (name + ".json")).write_text(
            json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    files = [level + ".glb" for level in details if level in copies]
    detail = f"detail = {json.dumps(files)}\n" if files else ""
    (folder / "pack.toml").write_text(
        f'[asset.{asset}]\nfile = "close.glb"\n{detail}pivot = "origin"\n', encoding="utf-8", newline="\n")
