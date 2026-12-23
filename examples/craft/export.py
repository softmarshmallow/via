"""Bake a static inventory copy, retaining named local parts and face ranges for review."""

import json
from hashlib import sha256

import numpy as np
from binary import glb
from finishes import material, png


def encode(parts, mounts, level, *, palette=None):
    groups = {}
    records = {}
    for part in parts:
        if part.name in records:
            raise ValueError(f"Repeated part {part.name}. Give each fitting its own name.")
        shape = sha256()
        for values in (part.points, part.normals, part.uv, part.faces):
            shape.update(np.asarray(values, "<f8").tobytes())
        records[part.name] = {"shape": shape.hexdigest(), "at_mm": part.at, "finish": part.finish}
        groups.setdefault(part.finish, []).append(part)

    buf = bytearray()
    doc = {
        key: [] for key in ("accessors", "bufferViews", "images", "textures", "materials", "meshes", "nodes")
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

    def texture(name):
        if name not in textures:
            image = add("images", {"name": name, "bufferView": view(png(name)), "mimeType": "image/png"})
            textures[name] = add("textures", {"source": image})
        return {"index": textures[name]}

    ranges = {}
    for finish, group in sorted(groups.items()):
        paint = add("materials", material(finish, level, texture, palette))
        points = []
        normals = []
        uv = []
        faces = []
        vertex_count = face_count = 0
        for part in sorted(group, key=lambda p: p.name):
            ranges[part.name] = {"mesh": len(doc["meshes"]), "first": face_count, "count": len(part.faces)}
            points.append(part.points + part.at)
            normals.append(part.normals)
            uv.append(part.uv)
            faces.append(part.faces + vertex_count)
            vertex_count += len(part.points)
            face_count += len(part.faces)
        attrs = {
            "POSITION": stream(np.concatenate(points) * 0.001, "VEC3"),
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
    model = glb(doc, buf)
    return model, {"sha256": sha256(model).hexdigest(), "parts": records, "triangles": ranges}


def write_pack(folder, asset, copies):
    """Write one static object, with optional play and far copies, after all checks pass."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, (model, receipt) in copies.items():
        (folder / (name + ".glb")).write_bytes(model)
        (folder / (name + ".json")).write_text(json.dumps(receipt, indent=2) + "\n")
    detail = 'detail = ["play.glb", "far.glb"]\n' if "play" in copies else ""
    (folder / "pack.toml").write_text(
        f'[asset.{asset}]\nfile = "close.glb"\n{detail}pivot = "origin"\n'
    )
