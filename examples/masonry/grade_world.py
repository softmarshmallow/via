"""Bake three masonry treatments over one hill into a Via world and model pack."""

import argparse
import json
import struct
import sys
from array import array
from bisect import bisect_right
from hashlib import sha256
from itertools import pairwise
from math import cos, radians, sqrt
from pathlib import Path

from masonry.curve import (
    ArcPath,
    CuttableStock,
    Reservation,
    plan_grade_courses,
    sample_terrain,
)


PATH = ArcPath((10000, 40000), 40000, 260.8, 18.4)
OFFSETS = (-280, 280)
OPENING = Reservation("passage", 5300, 6700)
ORIGIN_X_MM = 10000
HILL_START = 3
HILL_END = 17
HILL_BASE = 0.35
HILL_RISE = 1.84
BANK_RISE = 0.085
FIRST_LANE = 4
BANK_PERIOD = 6
MODES = ("embedded", "stepped", "raked")
LANES = tuple((mode, FIRST_LANE + i * BANK_PERIOD) for i, mode in enumerate(MODES))
GROUND = (
    f"{HILL_BASE} + {HILL_RISE} * smoothstep({HILL_START}, {HILL_END}, x)"
    f" + {BANK_RISE} * cos({360 / BANK_PERIOD:g} * (y - {FIRST_LANE}))"
)
STONE = (
    (0.265, 0.179, 0.116),
    (0.320, 0.220, 0.145),
    (0.282, 0.204, 0.150),
    (0.215, 0.160, 0.112),
    (0.343, 0.257, 0.177),
    (0.266, 0.200, 0.142),
    (0.340, 0.260, 0.178),  # coping
)


def ground_mm(x, y):
    """Same hill as the terrain field, sampled in a wall's local lane."""
    x, y = x / 1000, y / 1000
    s = max(0, min(1, (x - HILL_START) / (HILL_END - HILL_START)))
    return 1000 * (
        HILL_BASE + HILL_RISE * s * s * (3 - 2 * s)
        + BANK_RISE * cos(radians(360 * y / BANK_PERIOD))
    )


def lerp(a, b, t):
    return a + (b - a) * t


def rails_and_levels(piece, a, b, t):
    left_rail, right_rail = (
        tuple(lerp(c, d, t) for c, d in zip(first, second))
        for first, second in zip(
            piece.piece.sections[a].points_mm, piece.piece.sections[b].points_mm
        )
    )
    bottom = lerp(piece.bottom_mm[a], piece.bottom_mm[b], t)
    top = lerp(piece.top_mm[a], piece.top_mm[b], t)
    return left_rail, right_rail, bottom, top


def stone_rings(piece, coping, origin_z):
    """Sweep beveled cross sections through the plan with narrow masonry joints."""
    stations = tuple(section.station_mm for section in piece.piece.sections)
    # The outer ring tapers near each end. The head joint stays within the piece.
    start, end = stations[0] + 5, stations[-1] - 5
    bevel = 12
    cuts = (
        (start, bevel),
        (start + bevel, 0),
        *((s, 0) for s in stations if start + bevel < s < end - bevel),
        (end - bevel, 0),
        (end, bevel),
    )
    half_width = OFFSETS[-1] if coping else 223
    rings = []
    for s, taper in cuts:
        i = bisect_right(stations, s) - 1
        t = (s - stations[i]) / (stations[i + 1] - stations[i])
        left_rail, right_rail, low, high = rails_and_levels(piece, i, i + 1, t)
        low += 3 + taper
        high -= 3 + taper
        left, right = -half_width + taper, half_width - taper
        # Counterclockwise in cross section, viewed from the far end of the stone.
        outline = (
            (left + bevel, low), (right - bevel, low),
            (right, low + bevel), (right, high - bevel),
            (right - bevel, high), (left + bevel, high),
            (left, high - bevel), (left, low + bevel),
        )
        ring = []
        for across, h in outline:
            u = (across - OFFSETS[0]) / (OFFSETS[-1] - OFFSETS[0])
            x, y = (lerp(a, b, u) for a, b in zip(left_rail, right_rail))
            # The pack asset is anchored on the terrain at the lane origin.
            ring.append(((x - ORIGIN_X_MM) / 1000, (h - origin_z) / 1000, -y / 1000))
        rings.append(ring)
    return rings


class StoneSurface:
    """Accumulate positions, flat normals and triangle indices for one colour."""

    def __init__(self):
        self.vertices = array("f")
        self.indices = array("I")

    def face(self, points):
        a, b, c = points[:3]
        ux, uy, uz = (q - p for p, q in zip(a, b))
        vx, vy, vz = (q - p for p, q in zip(a, c))
        normal = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        length = sqrt(sum(value * value for value in normal))
        normal = tuple(value / length for value in normal)
        start = len(self.vertices) // 6
        for point in points:
            self.vertices.extend((*point, *normal))
        for i in range(1, len(points) - 1):
            self.indices.extend((start, start + i, start + i + 1))

    def stone(self, piece, coping, origin_z):
        rings = stone_rings(piece, coping, origin_z)
        for first, second in pairwise(rings):
            for i in range(len(first)):
                j = (i + 1) % len(first)
                self.face((first[i], first[j], second[j], second[i]))
        self.face(rings[0][::-1])
        self.face(rings[-1])


def stable_colour(piece):
    """Vary the dressed units by level and station without changing their geometry."""
    key = f"{piece.bottom_mm[0]:g}/{piece.piece.from_mm:g}".encode("ascii")
    return sha256(key).digest()[0] % (len(STONE) - 1)


def glb_bytes(mode, surfaces):
    """One glTF 2.0 mesh using interleaved positions and normals."""
    binary = bytearray()
    doc = {
        "asset": {"version": "2.0", "generator": "Via masonry on grade"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": mode, "mesh": 0}],
        "meshes": [{"name": mode, "primitives": []}],
        "materials": [],
        "buffers": [],
        "bufferViews": [],
        "accessors": [],
    }
    for surface, colour in zip(surfaces, STONE):
        if not surface.indices:
            continue
        vertices, indices = surface.vertices, surface.indices
        mins = [min(vertices[k::6]) for k in range(3)]
        maxs = [max(vertices[k::6]) for k in range(3)]
        count = len(vertices) // 6
        view = len(doc["bufferViews"])
        accessor = len(doc["accessors"])
        material = len(doc["materials"])
        if sys.byteorder != "little":
            vertices.byteswap()
            indices.byteswap()
        vertex_data, index_data = vertices.tobytes(), indices.tobytes()
        doc["bufferViews"].extend((
            {"buffer": 0, "byteOffset": len(binary), "byteLength": len(vertex_data),
             "byteStride": 24, "target": 34962},
            {"buffer": 0, "byteOffset": len(binary) + len(vertex_data),
             "byteLength": len(index_data), "target": 34963},
        ))
        binary.extend(vertex_data)
        binary.extend(index_data)
        doc["accessors"].extend((
            {"bufferView": view, "componentType": 5126, "count": count,
             "type": "VEC3", "min": mins, "max": maxs},
            {"bufferView": view, "byteOffset": 12, "componentType": 5126,
             "count": count, "type": "VEC3"},
            {"bufferView": view + 1, "componentType": 5125, "count": len(indices),
             "type": "SCALAR"},
        ))
        doc["materials"].append({"pbrMetallicRoughness": {
            "baseColorFactor": [*colour, 1], "metallicFactor": 0, "roughnessFactor": 0.9,
        }})
        doc["meshes"][0]["primitives"].append({
            "attributes": {"POSITION": accessor, "NORMAL": accessor + 1},
            "indices": accessor + 2,
            "material": material,
        })
    doc["buffers"].append({"byteLength": len(binary)})
    text = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode("utf-8")
    text += b" " * (-len(text) % 4)
    header = struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(binary))
    return header + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack(
        "<I4s", len(binary), b"BIN\0"
    ) + binary


def bake_wall(mode, terrain):
    plan = plan_grade_courses(
        PATH,
        profile=terrain,
        section_offsets_mm=OFFSETS,
        stock=CuttableStock(1100, 280),
        reservations=(OPENING,),
        course_height_mm=230,
        wall_height_mm=940,
        embedment_mm=100,
        coping_height_mm=100,
        min_coping_height_mm=65,
        max_section_step_mm=160,
        mode=mode,
    )
    for diagnostic in plan.diagnostics:
        print(
            f"{mode}: {diagnostic.code} at {diagnostic.station_mm:g} mm: {diagnostic.message}",
            file=sys.stderr,
        )
    surfaces = [StoneSurface() for _ in STONE]
    origin_z = ground_mm(ORIGIN_X_MM, 0)
    for course in plan.courses:
        for piece in course:
            surfaces[stable_colour(piece)].stone(piece, False, origin_z)
    for piece in plan.coping:
        surfaces[-1].stone(piece, True, origin_z)
    return glb_bytes(mode, surfaces)


def bookmark(name, eye, target, eye_height):
    return f"""
[feature.{name}_target]
at = [{target[0]:g}, {target[1]:g}]

[feature.{name}]
kind = "bookmark"
at = [{eye[0]:g}, {eye[1]:g}]
toward = "{name}_target"
eye_height = {eye_height}
"""


def ground_guides(terrain):
    """Terrain paint follows the sampled wall line and the passage between lanes."""
    centre = terrain.offsets_mm.index(0)
    samples = (*terrain.samples[:-1:8], terrain.samples[-1])
    opening_station = (OPENING.from_mm + OPENING.to_mm) / 2
    opening_sample = min(
        terrain.samples, key=lambda sample: abs(sample.section.station_mm - opening_station)
    )
    opening_x = round(opening_sample.section.points_mm[centre][0] / 1000, 3)
    guides = []
    for mode, lane in LANES:
        points = [
            [round(x / 1000, 3), round(y / 1000 + lane, 3)]
            for x, y in (sample.section.points_mm[centre] for sample in samples)
        ]
        guides.append(f"[feature.{mode}_line]\npath = {points}")
    guides.append(
        f"[feature.passage_line]\npath = [[{opening_x}, 0], [{opening_x}, 20]]"
    )
    return opening_x, "\n\n".join(guides)


def world_text(terrain):
    opening_x, guides = ground_guides(terrain)
    contact = ", ".join(f"dist('{mode}_line', 1.1)" for mode in MODES)
    world = f"""# Generated by examples/masonry/grade_world.py.
name = "masonry_on_grade"
extent = [-18, -18, 38, 38]
resolution = 0.25
seed = 7
include = ["review"]
pack = "pack.toml"

[field.height]
role = "surface"
base = "= {GROUND}"

[field.cover]
role = "material"
type = "weights"

[field.cover.then.meadow]
paint = "meadow"

[field.cover.then.dry_grass]
order = 1
paint = "dry_grass"
mask = "= smoothstep(-0.18, 0.38, fbm(5, 4))"

[field.cover.then.earth]
order = 2
paint = "earth"
mask = "= 0.82 * (1 - smoothstep(0.26, 0.85, min({contact}) + 0.24 * fbm(1.8, 3)))"

[field.cover.then.path]
order = 3
paint = "path"
mask = "= 0.9 * (1 - smoothstep(0.25, 0.56, dist('passage_line', 0.9) + 0.14 * fbm(1, 3)))"

{guides}
"""
    for mode, lane in LANES:
        world += f"""
[instance.{mode}_wall]
asset = "{mode}"
at = [{ORIGIN_X_MM / 1000:g}, {lane}]
face = 0
"""
    world += bookmark("overview", (6, -8), (10, 9), 13.15)
    world += bookmark("passage", (opening_x, 1.0), (opening_x, 19.5), 1.7)
    for mode, lane in LANES:
        world += bookmark(mode, (6.4, lane - 3.4), (7.6, lane + 1.95), 1.7)
    return world


def pack_text():
    pack = """# Generated by examples/masonry/grade_world.py.
[defaults]
front = "-z"
up = "+y"
pivot = "origin"
collision = "mesh"

[material.meadow]
colour = [0.105, 0.175, 0.075]

[material.dry_grass]
colour = [0.164, 0.218, 0.113]

[material.earth]
colour = [0.15, 0.103, 0.057]

[material.path]
colour = [0.229, 0.162, 0.104]
"""
    for mode in MODES:
        pack += f"""
[asset.{mode}]
file = "meshes/{mode}.glb"
"""
    return pack


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("runs/grade-world"))
    out = parser.parse_args().out
    terrain = sample_terrain(
        PATH,
        section_offsets_mm=OFFSETS,
        sample_heights_mm=lambda points: [ground_mm(x, y) for x, y in points],
        max_section_step_mm=140,
        max_grade=0.35,
    )
    meshes = out / "meshes"
    meshes.mkdir(parents=True, exist_ok=True)
    for mode in MODES:
        (meshes / f"{mode}.glb").write_bytes(bake_wall(mode, terrain))
    (out / "pack.toml").write_text(pack_text(), encoding="utf-8", newline="\n")
    (out / "world.toml").write_text(world_text(terrain), encoding="utf-8", newline="\n")
    print(out / "world.toml")


if __name__ == "__main__":
    main()
