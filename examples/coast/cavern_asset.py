"""Rebuild the glTF model placed at the coast's cave mouth."""

import argparse
import json
import math
import struct
from pathlib import Path

from cavern_deposits import build_deposits
from cavern_relief import bedding, expose
from cavern_routes import build_routes, build_throat_flanks
from cavern_shell import build_shell

MATERIAL_COLORS = {
    "Coast Throat": (0.27, 0.25, 0.22),
    "Fluted Chamber Walls": (0.30, 0.28, 0.24),
    "Chamber Vault": (0.29, 0.27, 0.24),
    "Scoured Skylight Vault": (0.35, 0.32, 0.27),
    "Open Solution Shaft": (0.45, 0.42, 0.36),
    "Rear Bedding Closure": (0.27, 0.25, 0.22),
    "Coastal Cliff Collar": (0.45, 0.43, 0.40),
    "Skylight Flowstone": (0.58, 0.51, 0.40),
    "West Scoured Piers": (0.28, 0.26, 0.22),
    "Hanging Stone Drapery": (0.32, 0.28, 0.23),
    "Rear Water Table Mass": (0.32, 0.28, 0.24),
    "Terraced Rimstone Dams": (0.46, 0.40, 0.34),
    "Pale Calcite Runnels": (0.49, 0.44, 0.35),
    "Terrace Silt Beds": (0.37, 0.34, 0.29),
    "Limestone Silt Fans": (0.33, 0.31, 0.27),
    "Limestone Shards": (0.34, 0.32, 0.29),
    "Angular Limestone Talus": (0.31, 0.29, 0.25),
    "Limestone Scree": (0.35, 0.32, 0.29),
    "Upper Stone Span": (0.42, 0.39, 0.34),
    "Upper Return": (0.40, 0.37, 0.32),
    "Upper Landing": (0.41, 0.38, 0.33),
    "Stone Buttresses": (0.34, 0.31, 0.27),
    "Entrance Floor Shoulders": (0.45, 0.43, 0.40),
    "Ramp Stone": (0.42, 0.39, 0.34),
    "Ramp Plinth": (0.34, 0.31, 0.27),
}
# Maximum relief scale and minimum split edge in metres. Unlisted primitives
# include the small loose fragments, ramp and entrance sill.
RELIEF = {
    "Fluted Chamber Walls": (0.29, 0.43),
    "Chamber Vault": (0.24, 0.45),
    "Scoured Skylight Vault": (0.17, 0.46),
    "Open Solution Shaft": (0.13, 0.54),
    "Rear Bedding Closure": (0.19, 0.56),
    "Skylight Flowstone": (0.14, 0.37),
    "West Scoured Piers": (0.18, 0.43),
    "Rear Water Table Mass": (0.12, 0.48),
    "Upper Stone Span": (0.13, 0.45),
    "Upper Return": (0.10, 0.45),
    "Stone Buttresses": (0.20, 0.43),
}

LOCAL_SURVEY = {
    "mouth": (0, 0),
    "heading": (0, 1),
    "floor_z": 0,
    "cliff_top_z": 20,
    "width": 4,
}


def _stone_color(x, y, z, exposed):
    # Restrained bed orientation and tone carried through the welded shell.
    bed = 0.055 * math.sin(4.3 * z + 0.19 * x - 0.083 * y)
    limestone = 0.06 * math.sin(0.8 * x + 0.88 * z + 0.32 * y)
    speckle = 0.035 * math.sin(8.29 * x + 9.7 * z - 5.1 * y)
    factor = 0.81 + bed + limestone + speckle
    wet = 0.0
    if exposed:
        strike = bedding(x, y, z)
        broken_bed = 0.5 + 0.5 * math.cos(10.8 * strike)
        exposure = 0.5 + 0.5 * math.sin(0.79 * x + 0.62 * y - 0.41 * z)
        factor += 0.09 * (0.34 - broken_bed**5) * (0.2 + 0.8 * exposure)
        runoff = 0.5 + 0.5 * math.sin(1.21 * x - 0.52 * y + 0.09 * z)
        chamber = min(1.0, max(0.0, (y - 17.0) / 8.0))
        wet = chamber * (0.36 * runoff**3 + 0.64 * broken_bed**5)
        factor -= 0.08 * wet
    return factor - 0.026 * wet, factor, min(1, factor + 0.02 + 0.03 * wet)


def _crease_normals(points, triangles, angle=0.84):
    """Split glTF vertices into smooth face fans separated by hard edges."""
    parents = list(range(3 * len(triangles)))
    edge_faces = {}
    normals = []

    def root(corner):
        while parents[corner] != corner:
            parents[corner] = parents[parents[corner]]
            corner = parents[corner]
        return corner

    for face, (a, b, c) in enumerate(triangles):
        u = [points[b][axis] - points[a][axis] for axis in range(3)]
        v = [points[c][axis] - points[a][axis] for axis in range(3)]
        normals.append(
            tuple(u[j] * v[k] - u[k] * v[j] for j, k in ((1, 2), (2, 0), (0, 1)))
        )
        for i, j in ((0, 1), (1, 2), (2, 0)):
            ends = triangles[face][i], triangles[face][j]
            if ends[0] > ends[1]:
                ends = ends[::-1]
                i, j = j, i
            edge_faces.setdefault(ends, []).append((face, 3 * face + i, 3 * face + j))

    limit = math.cos(angle)
    areas = [math.hypot(*normal) for normal in normals]
    for uses in edge_faces.values():
        if len(uses) != 2:
            continue
        (f, a, b), (g, c, d) = uses
        area = areas[f] * areas[g]
        dot = sum(x * y for x, y in zip(normals[f], normals[g], strict=True))
        if area > 0 and dot >= limit * area:
            parents[root(c)] = root(a)
            parents[root(d)] = root(b)

    split_points = []
    split_indices = []
    split_sums = []
    vertices = {}
    for face, triangle in enumerate(triangles):
        remapped = []
        for corner, index in enumerate(triangle):
            fan = root(3 * face + corner)
            if fan not in vertices:
                vertices[fan] = len(split_points)
                split_points.append(points[index])
                split_sums.append([0.0, 0.0, 0.0])
            target = vertices[fan]
            remapped.append(target)
            for axis in range(3):
                split_sums[target][axis] += normals[face][axis]
        split_indices.append(tuple(remapped))

    split_normals = []
    for total in split_sums:
        length = math.hypot(*total)
        normal = tuple(value / length for value in total) if length else (0.0, 1.0, 0.0)
        split_normals.append(normal)
    return split_points, split_indices, split_normals


def _under_walk(mesh):
    # The Via kind surface already owns the walkable top and its collision.
    points, triangles = mesh
    top_count = len(points) // 2
    return points, [triangle for triangle in triangles if max(triangle) >= top_count]


def shell_meshes():
    routes = build_routes(LOCAL_SURVEY, ramp=False)
    return {
        **build_shell(LOCAL_SURVEY),
        **build_deposits(LOCAL_SURVEY),
        "Entrance Floor Shoulders": build_throat_flanks(LOCAL_SURVEY),
        "Upper Stone Span": _under_walk(routes["upper_span"]),
        "Upper Return": _under_walk(routes["upper_east"]),
        "Upper Landing": _under_walk(routes["upper_landing"]),
        "Stone Buttresses": routes["upper_buttresses"],
    }


def ramp_meshes():
    routes = build_routes(LOCAL_SURVEY)
    return {
        "Ramp Stone": _under_walk(routes["ramp"]),
        "Ramp Plinth": routes["ramp_buttress"],
    }


def write_glb(path, meshes):
    """Emit a deterministic, self-contained model with a mouth-local origin."""
    document = {
        "asset": {"version": "2.0", "generator": "Via coast cavern"},
        "scene": 0,
        "scenes": [{"nodes": []}],
        "nodes": [],
        "materials": [],
        "meshes": [],
        "accessors": [],
        "bufferViews": [],
    }
    binary = bytearray()

    def channel(values, format_code, component, kind, target, bounds=False):
        count = len(values)
        flat = (
            [element for row in values for element in row] if kind == "VEC3" else values
        )
        data = struct.pack(f"<{len(flat)}{format_code}", *flat)
        view = len(document["bufferViews"])
        document["bufferViews"].append(
            {
                "buffer": 0,
                "byteOffset": len(binary),
                "byteLength": len(data),
                "target": target,
            }
        )
        binary.extend(data)
        accessor = {
            "bufferView": view,
            "componentType": component,
            "count": count,
            "type": kind,
        }
        if bounds:
            axes = tuple(zip(*values, strict=True))
            accessor.update(
                min=[min(axis) for axis in axes], max=[max(axis) for axis in axes]
            )
        index = len(document["accessors"])
        document["accessors"].append(accessor)
        return index

    for group, (local_vertices, triangles) in meshes.items():
        # The proper rotation preserves triangle winding. The pack declares model front -Z.
        if group in RELIEF:
            local_vertices, triangles = expose(
                local_vertices, triangles, *RELIEF[group]
            )
        local_vertices, triangles, normals = _crease_normals(local_vertices, triangles)
        points = [(x, z, -y) for x, y, z in local_vertices]
        normals = [(x, z, -y) for x, y, z in normals]
        attributes = {
            "POSITION": channel(points, "f", 5126, "VEC3", 34962, bounds=True),
            "NORMAL": channel(normals, "f", 5126, "VEC3", 34962),
            "COLOR_0": channel(
                [_stone_color(*point, group in RELIEF) for point in local_vertices],
                "f",
                5126,
                "VEC3",
                34962,
            ),
        }
        indices = channel(
            [i for triangle in triangles for i in triangle], "I", 5125, "SCALAR", 34963
        )
        index = len(document["meshes"])
        document["scenes"][0]["nodes"].append(index)
        document["nodes"].append({"mesh": index, "name": group})
        document["meshes"].append(
            {
                "name": group,
                "primitives": [
                    {"attributes": attributes, "indices": indices, "material": index},
                ],
            }
        )
        document["materials"].append(
            {
                "name": group,
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [*MATERIAL_COLORS[group], 1.0],
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.94,
                },
            }
        )

    document["buffers"] = [{"byteLength": len(binary)}]
    data = json.dumps(document, separators=(",", ":"), ensure_ascii=True).encode()
    data += b" " * (-len(data) % 4)
    header = struct.pack("<4sII", b"glTF", 2, 28 + len(data) + len(binary))
    path.write_bytes(
        header
        + struct.pack("<I4s", len(data), b"JSON")
        + data
        + struct.pack("<I4s", len(binary), b"BIN\0")
        + binary
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).with_name("assets") / "cavern.glb",
        help="model output path",
    )
    path = parser.parse_args().out
    write_glb(path, shell_meshes())
    write_glb(path.with_name("cavern_ramp.glb"), ramp_meshes())
