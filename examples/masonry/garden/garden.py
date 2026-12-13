"""Bake a stone garden cloister into an original Via world and model pack."""

import argparse
import json
import struct
import sys
from array import array
from dataclasses import asdict
from math import cos, hypot, radians, sin
from pathlib import Path

import grove
import stonework

# A level platform gives the masonry a shared datum. The outer ground rolls
# away from it, then rises toward the far side of the garden.
ISLAND_RADIUS = 5.0
BANK_RADIUS = 7.5
BANK_DROP = 1.5
ROLL_RADIUS = 28.0
NORTH_RISE_START = 12.0
NORTH_GRADE = 0.045
GROUND = (
    f"-{BANK_DROP} * smoothstep({ISLAND_RADIUS}, {BANK_RADIUS}, sqrt(x * x + y * y))"
    f" + smoothstep({BANK_RADIUS}, {ROLL_RADIUS}, sqrt(x * x + y * y))"
    " * (1.10 * cos(5 * x + 3 * y) + 0.46 * sin(7 * x - 6 * y)"
    " + 0.28 * cos(12 * x + 15 * y))"
    f" + {NORTH_GRADE} * max(0, y - {NORTH_RISE_START})"
)

PATH_POINTS = (
    (0.23, -5.8),
    (1.00, -5.12),
    (1.35, -4.6),
    (1.44, -3.40),
    (1.35, -1.64),
    (1.35, 0.88),
    (1.35, 2.25),
    (1.52, 3.47),
    (1.87, 4.64),
    (1.64, 5.35),
    (1.49, 6.25),
)
APPROACH_EYE = (1.35, -4.6)
APPROACH_TARGET = (1.35, 5.35)
APPROACH_HEIGHT = 1.66
PATH_MASK = (
    "0.97 * (1 - smoothstep(0.19, 0.78,"
    " dist('garden_walk', 1.2) + 0.32 * fbm(1.9, 3)))"
    " * (0.98 - 0.79 * smoothstep(0.02, 0.28, fbm(1.55, 3, seed = 'regrowth')))"
    " * smoothstep(-5.8, -4.35, y) * (1 - smoothstep(4.5, 6.45, y))"
)


def smoothstep(low, high, value):
    t = max(0.0, min(1.0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def ground(x, y):
    """Evaluate the Via height formula in metres for fitting model geometry."""
    radius = hypot(x, y)
    roll = (
        1.10 * cos(radians(5 * x + 3 * y))
        + 0.46 * sin(radians(7 * x - 6 * y))
        + 0.28 * cos(radians(12 * x + 15 * y))
    )
    return (
        -BANK_DROP * smoothstep(ISLAND_RADIUS, BANK_RADIUS, radius)
        + smoothstep(BANK_RADIUS, ROLL_RADIUS, radius) * roll
        + NORTH_GRADE * max(0, y - NORTH_RISE_START)
    )


def gltf_vector(x, y, z):
    """Rotate from Via's east/north/up to glTF's right/up/back."""
    return x, z, 0.0 - y


class Mesh:
    """Indexed outward-facing polygons with flat normals and linear colours."""

    def __init__(self):
        self.vertices = array("f")
        self.colours = bytearray()
        self.indices = array("I")

    def face(self, rgb, points):
        points = tuple(points)
        if len(points) < 3:
            raise ValueError("A mesh face needs at least three points")
        start = len(self.vertices) // 6
        origin = points[0]
        vectors = [(x - origin[0], y - origin[1], z - origin[2]) for x, y, z in points[1:]]
        first_index = len(self.indices)
        nx = ny = nz = 0.0
        for i, ((ax, ay, az), (bx, by, bz)) in enumerate(zip(vectors, vectors[1:]), 1):
            cross_x = ay * bz - az * by
            cross_y = az * bx - ax * bz
            cross_z = ax * by - ay * bx
            if cross_x or cross_y or cross_z:
                nx += cross_x
                ny += cross_y
                nz += cross_z
                self.indices.extend((start, start + i, start + i + 1))
        length = hypot(nx, ny, nz)
        if not length:
            if len(self.indices) != first_index:
                raise ValueError("A mesh face has inconsistent winding")
            return
        normal = gltf_vector(nx / length, ny / length, nz / length)
        for point in points:
            self.vertices.extend((*gltf_vector(*point), *normal))
        rgb_bytes = tuple(round(255 * max(0.0, min(1.0, channel))) for channel in rgb)
        self.colours.extend((*rgb_bytes, 255) * len(points))

    def append(self, other, *, offset=(0, 0, 0)):
        """Append a prepared member and optionally translate its positions."""
        start = len(self.vertices) // 6
        vertices = other.vertices
        if any(offset):
            vertices = array("f", vertices)
            for axis, delta in enumerate(gltf_vector(*offset)):
                if delta:
                    vertices[axis::6] = array("f", (value + delta for value in vertices[axis::6]))
        self.vertices.extend(vertices)
        self.colours.extend(other.colours)
        self.indices.extend(index + start for index in other.indices)

    def triangles_mm(self, start=0, stop=None):
        """Read the quantized model positions in Via's world axes and millimetres."""
        for i in range(start, len(self.indices) if stop is None else stop, 3):
            triangle = []
            for index in self.indices[i : i + 3]:
                x, z, back = self.vertices[index * 6 : index * 6 + 3]
                triangle.append((x * 1000, -back * 1000, z * 1000))
            yield tuple(triangle)

    def write(self, path, *, double_sided=False, mounts=None, host_mounts=False):
        """Write a glTF 2.0 binary with one material and interleaved vertices."""
        vertices, indices = self.vertices, self.indices
        if not indices:
            raise ValueError(f"{path.name} has no triangles")
        count = len(vertices) // 6
        mins = [min(vertices[axis::6]) for axis in range(3)]
        maxs = [max(vertices[axis::6]) for axis in range(3)]
        if sys.byteorder != "little":
            vertices = array("f", vertices)
            indices = array("I", indices)
            vertices.byteswap()
            indices.byteswap()
        vertex_data, index_data = vertices.tobytes(), indices.tobytes()
        colour_start = len(vertex_data)
        index_start = colour_start + len(self.colours)
        binary_size = index_start + len(index_data)
        doc = {
            "asset": {"version": "2.0", "generator": "Via stone garden"},
            "scene": 0,
            "scenes": [{"nodes": [0]}],
            "nodes": [{"name": path.stem, "mesh": 0}],
            "meshes": [
                {
                    "name": path.stem,
                    "primitives": [
                        {
                            "attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2},
                            "indices": 3,
                            "material": 0,
                        }
                    ],
                }
            ],
            "materials": [
                {
                    "name": path.stem,
                    "doubleSided": double_sided,
                    "pbrMetallicRoughness": {
                        "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                        "metallicFactor": 0.0,
                        "roughnessFactor": 0.92,
                    },
                }
            ],
            "buffers": [{"byteLength": binary_size}],
            "bufferViews": [
                {
                    "buffer": 0,
                    "byteOffset": 0,
                    "byteLength": len(vertex_data),
                    "byteStride": 24,
                    "target": 34962,
                },
                {"buffer": 0, "byteOffset": colour_start, "byteLength": len(self.colours), "target": 34962},
                {"buffer": 0, "byteOffset": index_start, "byteLength": len(index_data), "target": 34963},
            ],
            "accessors": [
                {
                    "bufferView": 0,
                    "componentType": 5126,
                    "count": count,
                    "type": "VEC3",
                    "min": mins,
                    "max": maxs,
                },
                {"bufferView": 0, "byteOffset": 12, "componentType": 5126, "count": count, "type": "VEC3"},
                {
                    "bufferView": 1,
                    "componentType": 5121,
                    "normalized": True,
                    "count": count,
                    "type": "VEC4",
                },
                {"bufferView": 2, "componentType": 5125, "count": len(indices), "type": "SCALAR"},
            ],
        }
        for name, mount in (mounts or {}).items():
            x, y = mount["at"]
            node = {
                "name": f"mount_{name}",
                "translation": gltf_vector(x / 1000, y / 1000, mount["rise"] / 1000),
            }
            if host_mounts:
                node["rotation"] = (0, 1, 0, 0)
            doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
            doc["nodes"].append(node)
        text = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode("utf-8")
        text += b" " * (-len(text) % 4)
        with path.open("wb") as file:
            file.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + binary_size))
            file.write(struct.pack("<I4s", len(text), b"JSON"))
            file.write(text)
            file.write(struct.pack("<I4s", binary_size, b"BIN\0"))
            file.write(vertex_data)
            file.write(self.colours)
            file.write(index_data)


def bookmark(name, eye, target, eye_height):
    return f"""
[feature.{name}_target]
at = [{target[0]:g}, {target[1]:g}]

[feature.{name}]
kind = "bookmark"
at = [{eye[0]:g}, {eye[1]:g}]
toward = "{name}_target"
eye_height = {eye_height:g}
"""


def world_text(window_rise_mm=stonework.DEFAULT_RISE_MM):
    path = [list(point) for point in PATH_POINTS]
    x, y = stonework.INSERT_X_MM, stonework.MAIN_Y_MM
    # The footing mesh lies inside the guaranteed material at the insert's base.
    width, depth = stonework.INSERT_FOOTPRINT_HALF_MM
    seat_region = [
        [(x + dx) / 1000, (y + dy) / 1000]
        for dx, dy in ((-width, -depth), (width, -depth), (width, depth), (-width, depth))
    ]
    seat_level = stonework.insert_base_mm(window_rise_mm) / 1000
    world = f"""# Generated by examples/masonry/garden/garden.py.
name = "stone_garden"
extent = [-45, -45, 45, 60]
resolution = 0.25
seed = 315
include = ["review", "building"]
pack = "pack.toml"

[field.height]
role = "surface"
base = "= {GROUND}"

[field.cover]
role = "material"
type = "weights"

[field.cover.then.meadow]
paint = "meadow"

[field.cover.then.fresh_grass]
order = 1
paint = "fresh_grass"
mask = "= smoothstep(-0.32, 0.26, fbm(7.4, 4))"

[field.cover.then.moss]
order = 2
paint = "moss"
mask = "= 0.85 * smoothstep(-0.04, 0.32, fbm(2.9, 3) + 0.37 * fbm(12.8, 2, seed = 'moss_patches'))"

[field.cover.then.earth]
order = 3
paint = "earth"
mask = "= 0.75 * smoothstep(0.14, 0.45, fbm(4.9, 4) + 0.58 * fbm(1.2, 2, seed = 'earth_flecks'))"

[field.cover.then.path]
order = 4
paint = "path"
mask = "= {PATH_MASK}"

[feature.garden_walk]
path = {path}

[instance.cloister]
asset = "cloister"
at = [0, 0]
face = 0

# The assembled insert's pivot stands at the lower seat.
[feature.window_insert]
kind = "footing"
region = {seat_region}
level = {seat_level:g}

[instance.insert]
asset = "insert"
at = [{x / 1000:g}, {y / 1000:g}]
surface = "window_insert.top"
face = 0

[instance.grove]
asset = "grove"
at = [0, 0]
face = 0
"""
    eye = (10, -29)
    world += bookmark("overview", eye, (-1.0, 2.76), 17 - ground(*eye))
    world += bookmark("approach", APPROACH_EYE, APPROACH_TARGET, APPROACH_HEIGHT)
    return world


def pack_text():
    pack = """# Generated by examples/masonry/garden/garden.py.
[defaults]
front = "-z"
up = "+y"
pivot = "origin"
# The compound models' rectangular footprints do not describe their walkable gaps.
solidity = "none"

[material.meadow]
colour = [0.085, 0.159, 0.046]

[material.fresh_grass]
colour = [0.142, 0.248, 0.072]

[material.moss]
colour = [0.094, 0.216, 0.089]

[material.earth]
colour = [0.186, 0.149, 0.073]

[material.path]
colour = [0.356, 0.255, 0.135]

[asset.cloister]
file = "meshes/cloister.glb"
collision = "mesh"

[asset.grove]
file = "meshes/grove.glb"
collision = "none"

[asset.insert]
file = "meshes/insert.glb"
collision = "mesh"
"""
    width, depth = (size / 1000 for size in stonework.INSERT_FOOTPRINT_HALF_MM)
    footprint = [[-width, -depth], [width, -depth], [width, depth], [-width, depth]]
    pack += f"footprint = {footprint}\n"
    for asset in ("cloister", "insert"):
        for name, mount in stonework.insert_mounts().items():
            pack += f'\n[asset.{asset}.mount.{name}]\nconnector = "{mount["connector"]}"\n'
    return pack


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--out", type=Path, default=Path("runs/stone-garden"))
    parser.add_argument(
        "--window-rise-mm",
        type=int,
        default=stonework.DEFAULT_RISE_MM,
        help="window height from spring to crown in mm",
    )
    parser.add_argument(
        "--window-width-mm",
        type=int,
        default=stonework.DEFAULT_WIDTH_MM,
        help="full clear window span at spring in mm",
    )
    parser.add_argument(
        "--block-pitch-mm",
        type=int,
        default=stonework.DEFAULT_PITCH_MM,
        help="stock length for main wall courses in mm",
    )
    parser.add_argument(
        "--stone-seed", type=int, default=stonework.DEFAULT_SEED, help="stone dressing seed"
    )
    inserts = parser.add_mutually_exclusive_group()
    inserts.add_argument("--insert", choices=("quatrefoil", "oculus"), default="quatrefoil")
    inserts.add_argument("--insert-glb", type=Path, help="fit an authored insert with the same local sockets")
    parser.add_argument("--bearing-report", type=Path, help="write the crest and insert measurements as JSON")
    args = parser.parse_args()
    out = args.out
    meshes = out / "meshes"
    insert_out = meshes / "insert.glb"
    cloister, insert = Mesh(), Mesh()
    authored_insert = None
    authored_bytes = None
    try:
        if args.insert_glb is not None:
            from custom import read_insert

            source = args.insert_glb.resolve()
            other_outputs = [meshes / "cloister.glb", meshes / "grove.glb", out / "world.toml", out / "pack.toml"]
            if args.bearing_report is not None:
                other_outputs.append(args.bearing_report)
            if any(
                path.resolve() == source or (path.exists() and path.samefile(source))
                for path in other_outputs
            ):
                raise ValueError("--insert-glb must be separate from the generated host, grove, and reports")
            authored_insert = read_insert(source)
            if source != insert_out.resolve() and not (insert_out.exists() and insert_out.samefile(source)):
                authored_bytes = source.read_bytes()
        bearing = stonework.build(
            cloister,
            ground,
            window_rise_mm=args.window_rise_mm,
            window_width_mm=args.window_width_mm,
            block_pitch_mm=args.block_pitch_mm,
            seed=args.stone_seed,
            insert_variant=args.insert,
            insert_mesh=insert,
            authored_insert=authored_insert,
        )
    except (ValueError, OSError) as error:
        parser.error(str(error))
    meshes.mkdir(parents=True, exist_ok=True)
    cloister.write(
        meshes / "cloister.glb",
        mounts=stonework.host_mounts(args.window_rise_mm),
        host_mounts=True,
    )
    if args.insert_glb is None:
        insert.write(insert_out, mounts=stonework.insert_mounts())
    elif authored_bytes is not None:
        insert_out.write_bytes(authored_bytes)

    greenery = Mesh()
    grove.build(greenery, ground)
    greenery.write(meshes / "grove.glb", double_sided=True)

    (out / "pack.toml").write_text(pack_text(), encoding="utf-8", newline="\n")
    (out / "world.toml").write_text(world_text(args.window_rise_mm), encoding="utf-8", newline="\n")
    if args.bearing_report is not None:
        args.bearing_report.parent.mkdir(parents=True, exist_ok=True)
        args.bearing_report.write_text(
            json.dumps(
                {
                    "stone_seed": args.stone_seed,
                    "insert_source": args.insert if authored_insert is None else "custom",
                    "window_width_mm": args.window_width_mm,
                    "window_rise_mm": args.window_rise_mm,
                    "block_pitch_mm": args.block_pitch_mm,
                    **asdict(bearing),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
            newline="\n",
        )
    print(out / "world.toml")


if __name__ == "__main__":
    main()
