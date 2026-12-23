"""Bake a static inventory copy, retaining named local parts and face ranges for review."""

import json
from hashlib import sha256

import numpy as np
from binary import glb
from changes import digest, verify
from finishes import material, png
from fit import check_area
from shapes import rotation_rows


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


def encode(parts, mounts, level, *, palette=None):
    groups = {}
    records = {}
    for part in parts:
        if not isinstance(part.name, str) or not part.name.strip():
            raise ValueError("Give every part a nonempty name before grouping.")
        if part.name in records:
            raise ValueError(f"Repeated part {part.name}. Give each fitting its own name.")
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
            or len(part.at) != 3
        ):
            raise ValueError(
                f"{part.name} needs XYZ positions, matching normals and UVs, and an XYZ offset."
            )
        records[part.name] = {
            "shape": fingerprint(part.points, part.faces),
            "shading": fingerprint(part.normals, part.uv),
            "at_mm": list(part.at),
            "finish": part.finish,
        }
        groups.setdefault(part.finish, []).append(part)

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
    images = {}

    def texture(name):
        if name not in textures:
            data = png(name)
            images[name] = {"sha256": sha256(data).hexdigest()}
            image = add("images", {"name": name, "bufferView": view(data), "mimeType": "image/png"})
            textures[name] = add("textures", {"source": image})
        return {"index": textures[name]}

    ranges = {}
    for finish, group in sorted(groups.items()):
        paint = add("materials", material(finish, level, texture, palette))
        # The same binding with image digests in place of build-local texture indices.
        appearance = digest(material(finish, level, images.__getitem__, palette))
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
        (folder / (name + ".json")).write_text(json.dumps(receipt, indent=2) + "\n")
    files = [level + ".glb" for level in details if level in copies]
    detail = f"detail = {json.dumps(files)}\n" if files else ""
    (folder / "pack.toml").write_text(f'[asset.{asset}]\nfile = "close.glb"\n{detail}pivot = "origin"\n')
