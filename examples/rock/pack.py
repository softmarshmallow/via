"""Read optional detached-stone bindings from Via pack taxa for the preview."""

from __future__ import annotations

from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path
import re
from struct import unpack_from
import tomllib

from engines.gltf.export import Copier, Gltf

from clasts import ROLES, ROLE_HEIGHT_LIMIT_MM


@dataclass(frozen=True)
class Override:
    id: str
    role: str
    file: Path
    scale: float
    front: str
    bounds_m: tuple[float, ...]


def _read_embedded_glb(file: Path) -> tuple[dict, list[bytes]]:
    data = file.read_bytes()
    if len(data) < 28 or data[:4] != b"glTF":
        raise ValueError(f"{file.name} must be an embedded GLB 2.0 file.")
    version, length, json_size, chunk = unpack_from("<4I", data, 4)
    if version != 2 or length != len(data) or chunk != 0x4E4F534A or json_size + 28 > length:
        raise ValueError(f"{file.name} has an invalid GLB header.")
    doc = json.loads(data[20 : 20 + json_size])
    buffers, images = doc.get("buffers", ()), doc.get("images", ())
    if len(buffers) != 1 or any("uri" in row for row in (*buffers, *images)):
        raise ValueError(f"{file.name} must embed every buffer and texture image.")
    if doc.get("extensionsRequired") or any(
        "bufferView" not in image or image.get("mimeType") not in ("image/jpeg", "image/png")
        for image in images
    ):
        raise ValueError(f"{file.name} needs standard GLB PBR channels and embedded JPEG/PNG textures.")
    start = 20 + json_size
    bin_size, chunk = unpack_from("<2I", data, start)
    if chunk != 0x004E4942 or start + 8 + bin_size != length:
        raise ValueError(f"{file.name} has an invalid embedded binary buffer.")
    return doc, [data[start + 8 :]]


def _box(doc: dict, buffers: list[bytes], mesh: dict) -> tuple[float, ...]:
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    for part in mesh["primitives"]:
        if part.get("mode", 4) != 4 or part.get("extensions") or "targets" in part:
            raise ValueError("Preview rock geometry must be a static triangle mesh.")
        accessor = doc["accessors"][part["attributes"]["POSITION"]]
        if accessor["componentType"] != 5126 or accessor["type"] != "VEC3" or "sparse" in accessor:
            raise ValueError("Preview rock positions must be dense float VEC3 values.")
        view = doc["bufferViews"][accessor["bufferView"]]
        data = buffers[view["buffer"]]
        first = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        stride = view.get("byteStride", 12)
        for i in range(accessor["count"]):
            point = unpack_from("<3f", data, first + stride * i)
            for axis, value in enumerate(point):
                if not isfinite(value):
                    raise ValueError("Preview rock positions must be finite.")
                lo[axis] = min(lo[axis], value)
                hi[axis] = max(hi[axis], value)
    return *lo, *hi


def _mesh(doc: dict) -> dict:
    if len(doc.get("nodes", ())) != 1 or set(doc["nodes"][0]) - {"mesh", "name", "extras"}:
        raise ValueError("Export the override as one mesh with identity node transforms.")
    return doc["meshes"][doc["nodes"][0]["mesh"]]


def _one(asset_id: str, role: str, asset: dict, root: Path) -> Override:
    if not re.fullmatch("[a-z][a-z0-9_]*", asset_id):
        raise ValueError(f"{asset_id!r} is not a Via asset id.")
    relative = Path(asset["file"])
    file = (root / relative).resolve()
    if relative.is_absolute() or not file.is_relative_to(root) or file.suffix.lower() != ".glb":
        raise ValueError(f"{asset_id} must name an embedded GLB under the pack root.")
    if asset.get("up", "+y") != "+y" or asset.get("front", "+z") not in ("+z", "-z"):
        raise ValueError(f"{asset_id} needs +Y up and either +Z or -Z front.")
    if asset.get("pivot", "origin") != "origin":
        raise ValueError(f"{asset_id} must use its origin, at ground level and centred in plan.")
    unscaled = asset.get("scale", 1)
    if type(unscaled) not in (int, float) or not isfinite(unscaled) or unscaled <= 0:
        raise ValueError(f"{asset_id} requires a finite positive model scale.")
    scale = float(unscaled)
    doc, buffers = _read_embedded_glb(file)
    bounds = tuple(value * scale for value in _box(doc, buffers, _mesh(doc)))
    x0, y0, z0, x1, y1, z1 = bounds
    width, height, depth = x1 - x0, y1 - y0, z1 - z0
    height_limit = ROLE_HEIGHT_LIMIT_MM[role] / 1000
    if (
        not 0.70 <= width <= 1.23 or not 0.30 <= depth <= 1.02
        or not 0.17 <= height <= height_limit or abs(y0) > 0.008
        or max(abs(x0 + x1), abs(z0 + z1)) > 0.24
    ):
        raise ValueError(
            f"{asset_id} is outside the {role} fit envelope. "
            f"Scaled model dimensions are {width:.3f} × {depth:.3f} × {height:.3f} m "
            f"and bottom is {y0:.3f} m. Refit it to the role envelope."
        )
    return Override(asset_id, role, file, scale, asset.get("front", "+z"), bounds)


def pick_overrides(path: Path | None) -> dict[str, tuple[Override, ...]]:
    """Find models filed at rock/boulder or rock/fragment. Roles without models fall back."""
    by_role: dict[str, list[Override]] = {role: [] for role in ROLES}
    if path is not None:
        with path.open("rb") as stream:
            document = tomllib.load(stream)
        root_name = Path(document.get("root", "."))
        if root_name.is_absolute():
            raise ValueError("Pack root must be relative to the pack document.")
        root = (path.parent / root_name).resolve()
        for asset_id, asset in sorted(document.get("asset", {}).items()):
            taxon = asset.get("taxon", "")
            role = taxon.removeprefix("rock/") if taxon.startswith("rock/") else ""
            if role in by_role:
                if taxon not in document.get("taxon", {}):
                    raise ValueError(f"{asset_id} needs a declared taxon {taxon}.")
                if "file" not in asset:
                    raise ValueError(f"{asset_id} must be a file-backed rock model.")
                authored = {**document.get("defaults", {}),
                            **document["taxon"][taxon].get("defaults", {}), **asset}
                by_role[role].append(_one(asset_id, role, authored, root))
    return {role: tuple(choices) for role, choices in by_role.items()}


class _TexturedCopier(Copier):
    """Preserve the UVs and texture inputs used by this example's material bindings."""

    def __init__(self, out: Gltf, source: dict, buffers: list[bytes], directory: Path):
        super().__init__(out, source, buffers)
        self.directory = directory

    def _texture(self, info: dict) -> dict:
        source = self.src["textures"][info["index"]]
        image = self.src["images"][source["source"]]
        if "bufferView" not in image:
            raise ValueError(f"{self.directory} has a standalone texture image. Embed it in a GLB.")
        new_image = {"bufferView": self._view(image["bufferView"]), "mimeType": image["mimeType"]}
        images = self.out.doc.setdefault("images", [])
        images.append(new_image)
        textures = self.out.doc.setdefault("textures", [])
        texture = {"source": len(images) - 1}
        if "sampler" in source:
            samplers = self.out.doc.setdefault("samplers", [])
            samplers.append(self.src["samplers"][source["sampler"]])
            texture["sampler"] = len(samplers) - 1
        textures.append(texture)
        return {**info, "index": len(textures) - 1}

    def material(self, i: int, tint: float = 1.0) -> int:
        if (i, tint) not in self.materials:
            index = super().material(i, tint)
            source = self.src["materials"][i]
            target = self.out.doc["materials"][index]
            for key in ("normalTexture", "occlusionTexture", "emissiveTexture"):
                if key in source:
                    target[key] = self._texture(source[key])
            for key in ("baseColorTexture", "metallicRoughnessTexture"):
                pbr = source.get("pbrMetallicRoughness", {})
                if key in pbr:
                    target["pbrMetallicRoughness"][key] = self._texture(pbr[key])
        return self.materials[(i, tint)]

    def mesh(self, i: int, tint: float = 1.0, extras: dict | None = None) -> int:
        index = super().mesh(i, tint, extras)
        for old, new in zip(self.src["meshes"][i]["primitives"], self.out.doc["meshes"][index]["primitives"]):
            for name, accessor in old["attributes"].items():
                if name.startswith("TEXCOORD_") or name == "TANGENT":
                    new["attributes"][name] = self.accessor(accessor)
        return index


def add_model(out: Gltf, asset: Override) -> int:
    doc, buffers = _read_embedded_glb(asset.file)
    return _TexturedCopier(out, doc, buffers, asset.file.parent).mesh(doc["nodes"][0]["mesh"])
