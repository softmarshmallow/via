"""Small standard-library glTF writer and mesh primitives."""

import json
import math
import struct
from array import array
from itertools import pairwise
from pathlib import Path
from sys import byteorder

UP = (0.0, 0.0, 1.0)


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mul(vector, scale):
    return tuple(x * scale for x in vector)


def mix(a, b, t):
    return add(mul(a, 1 - t), mul(b, t))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def unit(a):
    length = math.hypot(*a)
    return mul(a, 1 / length) if length else UP


def shade(color, factor):
    return tuple(min(1, channel * factor) for channel in color)


def gltf(vector):
    x, y, z = vector
    return x, z, -y


def _triangle_frame(positions, texcoords, offset):
    uv_offset = offset // 3 * 2
    a, b, c = (positions[offset + i : offset + i + 3] for i in (0, 3, 6))
    origin, uv_b, uv_c = (
        texcoords[uv_offset + i : uv_offset + i + 2] for i in (0, 2, 4)
    )
    edge_b, edge_c = sub(b, a), sub(c, a)
    u_b, v_b = sub(uv_b, origin)
    u_c, v_c = sub(uv_c, origin)
    det = u_b * v_c - v_b * u_c
    if not det:
        raise ValueError("Normal-mapped triangles need a nondegenerate UV layout.")
    tangent = mul(sub(mul(edge_b, v_c), mul(edge_c, v_b)), 1 / det)
    bitangent = mul(sub(mul(edge_c, u_b), mul(edge_b, u_c)), 1 / det)
    return (a, b, c), tangent, bitangent


def _tangent_frame(normal, tangent, bitangent):
    tangent = sub(tangent, mul(normal, dot(normal, tangent)))
    if not any(tangent):
        # An averaged derivative can cancel on a sharply folded surface.
        axis = min(range(3), key=lambda i: abs(normal[i]))
        tangent = cross(normal, tuple(i == axis for i in range(3)))
    tangent = unit(tangent)
    handedness = -1 if dot(cross(normal, tangent), bitangent) < 0 else 1
    return (*tangent, handedness)


def triangle_tangents(positions, normals, texcoords):
    """Compute a glTF tangent frame per triangle in the flat-shaded stream."""
    tangents = array("f")
    for offset in range(0, len(positions), 9):
        _, tangent, bitangent = _triangle_frame(positions, texcoords, offset)
        normal = normals[offset : offset + 3]
        tangents.extend(_tangent_frame(normal, tangent, bitangent) * 3)
    return tangents


def _smooth_stream(positions, flat_normals, flat_colors, texcoords, triangles):
    """Average each authored corner group across tube side triangles."""
    normals = flat_normals[:]
    colors = flat_colors[:]
    tangents = triangle_tangents(positions, flat_normals, texcoords)
    groups = {}
    for offset, keys in triangles:
        points, tangent, bitangent = _triangle_frame(positions, texcoords, offset)
        face = unit(cross(sub(points[1], points[0]), sub(points[2], points[0])))
        tangent, bitangent = unit(tangent), unit(bitangent)
        for i, key in enumerate(keys):
            point = points[i]
            before = unit(sub(points[i - 1], point))
            after = unit(sub(points[(i + 1) % 3], point))
            angle = math.acos(max(-1.0, min(1.0, dot(before, after))))
            corner = offset + i * 3
            groups.setdefault(key, []).append((corner, angle, face, tangent, bitangent))

    for group in groups.values():
        weight = math.fsum(angle for _, angle, *_ in group)
        if not weight:
            continue
        normal, tangent, bitangent = (
            tuple(
                math.fsum(entry[1] * entry[field][axis] for entry in group)
                for axis in range(3)
            )
            for field in (2, 3, 4)
        )
        if not any(normal):
            continue
        normal = unit(normal)
        frame = _tangent_frame(normal, tangent, bitangent)
        rgb = bytes(
            round(
                math.fsum(flat_colors[entry[0] + axis] * entry[1] for entry in group)
                / weight
            )
            for axis in range(3)
        )
        for corner, *_ in group:
            normals[corner : corner + 3] = array("f", normal)
            colors[corner : corner + 3] = rgb
            tangent_offset = corner // 3 * 4
            tangents[tangent_offset : tangent_offset + 4] = array("f", frame)
    return normals, colors, tangents


class Mesh:
    def __init__(self):
        self.streams = {}
        self.feature = "garden"
        self.materials = {}
        self.uvs = {}
        self._textures = []
        self._smooth = {}

    def embed_png(self, path, *, repeat=False):
        """Register an embedded image and return its texture index."""
        image = Path(path)
        png = image.read_bytes()
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Expected a PNG texture: {image}")
        return self.embed_png_bytes(image.stem, png, repeat=repeat)

    def embed_png_bytes(self, name, png, *, repeat=False):
        """Register an in-memory PNG for an offline texture bake."""
        self._textures.append((name, png, repeat))
        return len(self._textures) - 1

    def face(
        self, vertices, color, foliage=False, *, surface=None, uvs=None, smooth=None
    ):
        """Append a polygon fan with optional authored smooth-corner keys."""
        material = foliage if surface is None else surface
        key = (self.feature, material)
        if uvs is not None and (
            len(uvs) != len(vertices) or any(len(uv) != 2 for uv in uvs)
        ):
            raise ValueError("Each face vertex needs one UV pair.")
        if key in self.streams and (key in self.uvs) != (uvs is not None):
            raise ValueError("All faces in a stream must use the same attributes.")
        positions, normals, colors = self.streams.setdefault(
            key, (array("f"), array("f"), bytearray())
        )
        texcoords = self.uvs.setdefault(key, array("f")) if uvs is not None else None
        encoded = bytes(round(max(0, min(1, component)) * 255) for component in color)
        a = vertices[0]
        for index, (b, c) in enumerate(pairwise(vertices[1:]), 1):
            normal = cross(sub(b, a), sub(c, a))
            if math.hypot(*normal) < 1e-10:
                continue
            if smooth is not None:
                keys = (smooth[0], smooth[index], smooth[index + 1])
                self._smooth.setdefault(key, []).append((len(positions), keys))
            normals.extend(gltf(unit(normal)) * 3)
            for point in (a, b, c):
                positions.extend(gltf(point))
            colors.extend(encoded * 3)
            if texcoords is not None:
                texcoords.extend((*uvs[0], *uvs[index], *uvs[index + 1]))

    def output_streams(self):
        """Yield feature, material, glTF positions, normals, RGB8, UVs and tangents.

        Normals and colours include smoothing. UVs and tangents may be absent.
        Treat the returned buffers as read-only.
        """
        yield from self._output_streams()

    def _output_streams(self):
        for (feature, material), (positions, normals, colors) in self.streams.items():
            key = (feature, material)
            texcoords = self.uvs.get(key)
            tangents = None
            if key in self._smooth:
                normals, colors, tangents = _smooth_stream(
                    positions, normals, colors, texcoords, self._smooth[key]
                )
            yield feature, material, positions, normals, colors, texcoords, tangents

    def write(self, path):
        payload = bytearray()
        views = []
        accessors = []
        primitives = []

        def buffer_view(values):
            while len(payload) % 4:
                payload.append(0)
            raw = memoryview(values).cast("B")
            views.append(
                {"buffer": 0, "byteOffset": len(payload), "byteLength": len(raw)}
            )
            payload.extend(raw)
            return len(views) - 1

        def accessor(values, component, count, kind, **fields):
            if isinstance(values, array) and byteorder == "big":
                values = values[:]
                values.byteswap()
            accessors.append(
                {
                    "bufferView": buffer_view(values),
                    "componentType": component,
                    "count": count,
                    "type": kind,
                    **fields,
                }
            )
            return len(accessors) - 1

        streams = list(self._output_streams())
        extra_materials = {
            surface: index for index, surface in enumerate(self.materials, 2)
        }
        for (
            feature,
            material,
            positions,
            normals,
            colors,
            texcoords,
            tangents,
        ) in streams:
            count = len(positions) // 3
            # RGBA8 keeps each vertex attribute start aligned to four bytes.
            rgba = bytearray()
            for n in range(0, len(colors), 3):
                rgba.extend(colors[n : n + 3])
                rgba.append(255)
            primitives.append(
                {
                    "material": extra_materials[material]
                    if isinstance(material, str)
                    else int(material),
                    "extras": {"feature": feature},
                    "attributes": {
                        "POSITION": accessor(
                            positions,
                            5126,
                            count,
                            "VEC3",
                            min=[min(positions[i::3]) for i in range(3)],
                            max=[max(positions[i::3]) for i in range(3)],
                        ),
                        "NORMAL": accessor(normals, 5126, count, "VEC3"),
                        "COLOR_0": accessor(rgba, 5121, count, "VEC4", normalized=True),
                    },
                }
            )
            if texcoords is not None:
                primitives[-1]["attributes"]["TEXCOORD_0"] = accessor(
                    texcoords, 5126, count, "VEC2"
                )
            if "normalTexture" in self.materials.get(material, {}):
                if texcoords is None:
                    raise ValueError("Normal-mapped surfaces need UVs.")
                primitives[-1]["attributes"]["TANGENT"] = accessor(
                    tangents
                    if tangents is not None
                    else triangle_tangents(positions, normals, texcoords),
                    5126,
                    count,
                    "VEC4",
                )

        images, samplers, textures = [], [], []
        for name, png, repeat in self._textures:
            wrap = 10497 if repeat else 33071
            images.append(
                {"name": name, "mimeType": "image/png", "bufferView": buffer_view(png)}
            )
            samplers.append(
                {"magFilter": 9729, "minFilter": 9987, "wrapS": wrap, "wrapT": wrap}
            )
            textures.append({"source": len(images) - 1, "sampler": len(samplers) - 1})

        descriptor = {
            "asset": {"version": "2.0", "generator": "Via Ruin Garden"},
            "scene": 0,
            "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0}],
            "meshes": [{"primitives": primitives}],
            "buffers": [{"byteLength": len(payload)}],
            "bufferViews": views,
            "accessors": accessors,
            "materials": [
                {
                    "name": name,
                    "doubleSided": two_sided,
                    "pbrMetallicRoughness": {
                        "metallicFactor": 0,
                        "roughnessFactor": 0.93,
                    },
                }
                for name, two_sided in [
                    ("Stone and wood", False),
                    ("Leaves and flowers", True),
                ]
            ]
            + list(self.materials.values()),
        }
        if textures:
            descriptor.update(images=images, samplers=samplers, textures=textures)
        header = json.dumps(descriptor, separators=(",", ":")).encode()
        header += b" " * (-len(header) % 4)
        payload.extend(b"\0" * (-len(payload) % 4))
        with Path(path).open("wb") as output:
            output.write(
                struct.pack("<4sII", b"glTF", 2, 28 + len(header) + len(payload))
            )
            output.write(struct.pack("<I4s", len(header), b"JSON"))
            output.write(header)
            output.write(struct.pack("<I4s", len(payload), b"BIN\0"))
            output.write(payload)


def tube(mesh, points, radii, color, sides=7, *, reference=None):
    rings = []
    for i, point in enumerate(points):
        tangent = unit(sub(points[min(i + 1, len(points) - 1)], points[max(0, i - 1)]))
        up = reference or ((0, 1, 0) if abs(tangent[2]) > 0.8 else UP)
        east = unit(cross(up, tangent))
        north = cross(tangent, east)
        ring = []
        for side in range(sides):
            angle = math.tau * side / sides
            offset = add(mul(east, math.cos(angle)), mul(north, math.sin(angle)))
            ring.append(add(point, mul(offset, radii[i])))
        rings.append(ring)
    for low, high in pairwise(rings):
        for i in range(sides):
            j = (i + 1) % sides
            mesh.face(
                (low[i], low[j], high[j], high[i]),
                shade(color, 0.8 + 0.24 * (i % 3) / 2),
            )
    mesh.face(rings[-1], color)
