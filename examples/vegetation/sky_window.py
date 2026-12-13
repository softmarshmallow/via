"""Build a matched indoor tree trial and optionally capture its native Godot views."""

from __future__ import annotations

import argparse
import math
import random
from dataclasses import asdict
from itertools import pairwise
from pathlib import Path

import art
import demo
from mesh import Mesh, add, cross, leaf, mix, mul, shade, sub, unit
from vegetation.growth import Box, SkyExposure, route, tree

SEED = 17
HEIGHT = 4.6
SUN = "180,78"
CAMERA = {
    "id": "room",
    "eye": (0.0, -6.7, 2.55),
    "target": (0.0, 0.0, 2.64),
    "fov": 52,
}
SIDE = 2.65
OUTER = 3.01
REAR = 2.95
FRONT = -7.65
CEILING = 5.24
OPEN_Y = (-1.85, 2.38)
OPEN_Z = (1.26, 4.84)
FLOOR = Box("floor", (-OUTER, FRONT - 0.35, -0.26), (OUTER, REAR + 0.35, 0.0))
PLASTER = (0.48, 0.43, 0.37)
SANDSTONE = (0.53, 0.47, 0.39)
SHUTTER = (0.21, 0.30, 0.33)
SLATE = (0.36, 0.32, 0.26)
SOIL = (0.20, 0.14, 0.094)


def room(shutters):
    """These volume bounds are shared by the room mesh and the growth pass."""
    solids = [
        Box(
            "roof",
            (-OUTER, FRONT - 0.35, CEILING),
            (OUTER, REAR + 0.35, CEILING + 0.33),
        ),
        Box("back", (-OUTER, REAR, 0.0), (OUTER, REAR + 0.35, CEILING)),
        Box("front", (-OUTER, FRONT - 0.35, 0.0), (OUTER, FRONT, CEILING)),
    ]
    lo, hi = OPEN_Y
    sill, head = OPEN_Z
    for side, x in (("left", (-OUTER, -SIDE)), ("right", (SIDE, OUTER))):
        parts = [
            ("sill", FRONT, REAR, 0, sill),
            ("head", FRONT, REAR, head, CEILING),
            ("near_jamb", FRONT, lo, sill, head),
            ("far_jamb", hi, REAR, sill, head),
        ]
        if side in shutters:
            parts.append(("shutter", lo, hi, sill, head))
        for part, y0, y1, z0, z1 in parts:
            solids.append(Box(f"{side}_{part}", (x[0], y0, z0), (x[1], y1, z1)))
    return tuple(solids)


def face_tiles(mesh, quad, color, rows, cols, rng, *, mortar=0.014, relief=0.085):
    """Lay out courses entirely on the box face, including the mortar."""
    a, b, c, d = quad

    def point(u, v):
        return mix(mix(a, b, u), mix(d, c, u), v)

    for row in range(rows):
        v0, v1 = row / rows, (row + 1) / rows
        edges = [0.0]
        edges.extend((col + 0.5 * (row % 2)) / cols for col in range(1, cols))
        edges.append(1.0)
        for u0, u1 in pairwise(edges):
            du = min(mortar / math.dist(a, b), (u1 - u0) * 0.18)
            dv = min(mortar / math.dist(a, d), (v1 - v0) * 0.18)
            seams = [
                (u0, v0, u1, v0 + dv),
                (u0, v1 - dv, u1, v1),
                (u0, v0 + dv, u0 + du, v1 - dv),
                (u1 - du, v0 + dv, u1, v1 - dv),
            ]
            for x0, y0, x1, y1 in seams:
                mesh.face(
                    (point(x0, y0), point(x1, y0), point(x1, y1), point(x0, y1)),
                    shade(color, 0.64),
                )
            mesh.face(
                (
                    point(u0 + du, v0 + dv),
                    point(u1 - du, v0 + dv),
                    point(u1 - du, v1 - dv),
                    point(u0 + du, v1 - dv),
                ),
                shade(color, rng.uniform(1 - relief, 1 + relief)),
            )


def draw_solid(mesh, box):
    x0, y0, z0 = box.low
    x1, y1, z1 = box.high
    a, b, c, d = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
    e, f, g, h = (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)
    mesh.feature = box.id
    part = box.id.removeprefix("left_").removeprefix("right_")
    rng = random.Random(part)
    faces = (
        ((a, d, c, b), 0.79),
        ((e, f, g, h), 1.12),
        ((a, b, f, e), 1.0),
        ((c, d, h, g), 1.0),
        ((d, a, e, h), 0.93),
        ((b, c, g, f), 0.93),
    )
    color = PLASTER
    if part in {"sill", "head", "near_jamb", "far_jamb"}:
        color = SANDSTONE
    elif part == "shutter":
        color = SHUTTER
    elif part == "floor":
        color = SLATE
    for index, (quad, value) in enumerate(faces):
        width = math.dist(quad[0], quad[1])
        height = math.dist(quad[0], quad[3])
        # Identical window panel pattern and palette on both inside faces.
        if part == "shutter" and index in (4, 5):
            face_tiles(
                mesh, quad, color, 1, 14, random.Random(part), mortar=0.007, relief=0.14
            )
        elif part in {"floor", "back", "sill"} and width > 1.0 and height > 0.5:
            face_tiles(
                mesh,
                quad,
                shade(color, value),
                max(1, round(height / 0.62)),
                max(1, round(width / 0.94)),
                rng,
            )
        else:
            mesh.face(quad, shade(color, value))


def overlaps_bounds(points, obstacles):
    """Conservative triangle/box broad phase, sufficient to prove clearance."""
    lows = tuple(min(coordinates) for coordinates in zip(*points))
    highs = tuple(max(coordinates) for coordinates in zip(*points))
    return any(
        all(a <= d and c <= b for a, b, c, d in zip(lows, highs, box.low, box.high))
        for box in obstacles
    )


class CrownMesh(Mesh):
    """Omit an entire leaf if any of its vertices could enter a room solid."""

    def __init__(self, obstacles):
        super().__init__()
        self.obstacles = obstacles
        self.culled = 0

    def add_leaf(self, start, end, width, side, color):
        mid = mix(start, end, 0.46)
        edge = mul(unit(side), width)
        ridge = add(mid, (0, 0, 0.021))
        hull = (start, end, add(mid, edge), sub(mid, edge), ridge)
        if overlaps_bounds(hull, self.obstacles):
            self.culled += 1
            return
        leaf(self, start, end, width, side, color, fold=0.021)


def draw_tree(mesh, axes):
    for axis in axes:
        rng = random.Random(f"{SEED}:{axis.id}:wood")
        mesh.feature = "specimen.trunk" if axis.parent is None else "specimen.axes"
        art.specimen_wood(
            mesh, axis.points, axis.radii, rng, sides=14 if axis.parent is None else 7
        )
        mesh.feature = "specimen.leaves"
        rng = random.Random(f"{SEED}:{axis.id}:sprays")
        tip = axis.points[-1]
        start = axis.points[-2]
        if not math.dist(start, tip):
            continue
        forward = unit(sub(tip, start))
        side = unit(cross(forward, (0, 0, 1)))
        upward = unit(cross(side, forward))
        if axis.parent is None:
            stations, count = (0.7, 0.93), 9
        elif "/twig-" in axis.id:
            stations, count = (0.02, 0.31, 0.61, 0.92), 16
        else:
            stations, count = (0.28, 0.63, 0.93), 13
        for station in stations:
            node = mix(start, tip, station)
            for number in range(count):
                angle = number * 2.399963 + rng.uniform(-0.3, 0.3)
                radial = add(mul(side, math.cos(angle)), mul(upward, math.sin(angle)))
                size = rng.uniform(0.18, 0.45)
                heading = unit(
                    add(mul(radial, 0.84), mul(forward, rng.uniform(-0.24, 0.62)))
                )
                end = add(node, mul(heading, size))
                spread = unit(
                    cross(heading, add(upward, mul(side, rng.uniform(-0.8, 0.8))))
                )
                color = art.canopy_color(
                    0.51 + 0.29 * heading[2] + rng.uniform(-0.21, 0.21)
                )
                mesh.add_leaf(
                    node,
                    end,
                    size * rng.uniform(0.18, 0.27),
                    spread,
                    shade(color, 1.30),
                )


def planting_patch(mesh):
    """A soil margin painted just above the continuous floor."""
    mesh.feature = "planting_soil"
    rng = random.Random("planting")
    edge = []
    for i in range(30):
        yaw = math.tau * i / 30
        radius = rng.uniform(0.67, 0.77)
        edge.append((math.cos(yaw) * radius, math.sin(yaw) * radius, 0.003))
    for a, b in pairwise([*edge, edge[0]]):
        mesh.face(((0, 0, 0.003), a, b), shade(SOIL, rng.uniform(0.92, 1.08)))


PACK = """[defaults]
front = "-z"
up = "+y"
pivot = "origin"
solidity = "none"
collision = "none"
sink = -0.28

[material.meadow]
colour = [0.12, 0.21, 0.12]

[asset.room]
file = "room.glb"

[asset.tree]
file = "tree.glb"
"""

WORLD = """name = "sky_window"
extent = [-24, -24, 24, 24]
resolution = 0.5
seed = 17
include = ["review"]
pack = "pack.toml"

[field.height]
role = "surface"
base = "= -0.28"

[field.ground]
role = "material"
type = "weights"

[field.ground.then.meadow]
paint = "meadow"

[instance.room]
asset = "room"
at = [0, 0]
face = 0

[instance.tree]
asset = "tree"
at = [0, 0]
face = 0
"""


def stem_contacts(axes, obstacles):
    hits = []
    for axis in axes:
        spans = zip(pairwise(axis.points), pairwise(axis.radii))
        for index, ((a, b), (ra, rb)) in enumerate(spans):
            span = route(axis.id, ((a, b),), max(ra, rb), 0.0, obstacles)
            if not span.complete:
                hits.append(
                    {"axis": axis.id, "segment": index, "solid": span.blocked_by}
                )
    return hits


def mesh_contacts(mesh):
    """Count triangles whose bounds touch any collision solid."""
    hits = {"wood": 0, "leaves": 0}
    for (_, material), (positions, _, _) in mesh.streams.items():
        kind = "leaves" if material else "wood"
        obstacles = mesh.obstacles if material else mesh.obstacles[1:]
        for index in range(0, len(positions), 9):
            points = [
                (positions[i], -positions[i + 2], positions[i + 1])
                for i in range(index, index + 9, 3)
            ]
            hits[kind] += overlaps_bounds(points, obstacles)
    return hits


def author(folder, shutters, *, response):
    obstacles = room(shutters)
    baseline = tree(seed=SEED, height=HEIGHT)
    axes = tree(
        seed=SEED,
        height=HEIGHT,
        sky=SkyExposure(obstacles=obstacles, response=response),
    )
    hits = stem_contacts(axes, obstacles)
    neutral_hits = stem_contacts(baseline, obstacles)
    radii_by_axis = {axis.id: axis.radii for axis in axes}
    altered_stem_tapers = [
        axis.id for axis in baseline if radii_by_axis.get(axis.id) != axis.radii
    ]

    folder.mkdir(parents=True)
    shell = Mesh()
    for box in (FLOOR, *obstacles):
        draw_solid(shell, box)
    planting_patch(shell)
    shell.write(folder / "room.glb")
    crown = CrownMesh((FLOOR, *obstacles))
    draw_tree(crown, axes)
    crown.write(folder / "tree.glb")
    demo.write_text(folder / "pack.toml", PACK)
    demo.write_text(folder / "world.toml", WORLD)
    models = {
        key: demo.model_metrics(folder / f"{key}.glb") for key in ("room", "tree")
    }
    endpoints = {
        axis.id: {
            "start": axis.points[0],
            "tip": axis.points[-1],
            "length": sum(math.dist(a, b) for a, b in pairwise(axis.points)),
            "points": len(axis.points),
        }
        for axis in axes
    }
    lateral = [point[0] for axis in axes for point in axis.points]
    branches = [axis for axis in axes if axis.parent is not None]
    return {
        "sky_response": response,
        "closed_shutters": list(shutters),
        "solids": [asdict(box) for box in obstacles],
        "floor": asdict(FLOOR),
        "axes": len(axes),
        "root": axes[0].points[0],
        "endpoints_m": endpoints,
        "mean_tip_x_m": sum(axis.points[-1][0] for axis in axes) / len(axes),
        "mean_branch_tip_x_relative_to_attachment_m": sum(
            axis.points[-1][0] - axis.points[0][0] for axis in branches
        )
        / len(branches),
        "stem_bounds_x_m": [min(lateral), max(lateral)],
        "stem_contacts": hits,
        "altered_or_missing_stem_tapers": altered_stem_tapers,
        "unguided_stem_contacts": neutral_hits,
        "possible_mesh_contacts": mesh_contacts(crown),
        "leaves_omitted_for_clearance": crown.culled,
        "models": models,
    }


def comparison(variants):
    left, right = variants["left-open"], variants["right-open"]
    left_off, right_off = variants["left-open-control"], variants["right-open-control"]
    shared = left["endpoints_m"].keys() & right["endpoints_m"].keys()
    deltas = {
        key: right["endpoints_m"][key]["tip"][0] - left["endpoints_m"][key]["tip"][0]
        for key in sorted(shared)
    }
    local_x = "mean_branch_tip_x_relative_to_attachment_m"
    common_solids = [
        [box for box in row["solids"] if not box["id"].endswith("_shutter")]
        for row in (left, right)
    ]
    return {
        "right_minus_left_mean_tip_x_m": right["mean_tip_x_m"] - left["mean_tip_x_m"],
        "left_lit_minus_control_mean_tip_x_m": left["mean_tip_x_m"]
        - left_off["mean_tip_x_m"],
        "right_lit_minus_control_mean_tip_x_m": right["mean_tip_x_m"]
        - right_off["mean_tip_x_m"],
        "right_minus_left_branch_tip_x_from_attachment_m": right[local_x]
        - left[local_x],
        "right_minus_left_tip_x_m": deltas,
        "same_axis_ids": all(
            row["endpoints_m"].keys() == shared for row in variants.values()
        ),
        "root_unchanged": all(row["root"] == left["root"] for row in variants.values()),
        "stem_envelopes_clear": all(
            not row["stem_contacts"] for row in variants.values()
        ),
        "full_stem_tapers": all(
            not row["altered_or_missing_stem_tapers"] for row in variants.values()
        ),
        "paired_fixed_solids_identical": common_solids[0] == common_solids[1],
        "rendered_mesh_clear": all(
            not any(row["possible_mesh_contacts"].values()) for row in variants.values()
        ),
        "unguided_stems_fit_both_rooms": not (
            left["unguided_stem_contacts"] or right["unguided_stem_contacts"]
        ),
        "collision_only_control_mesh_invariant": (
            left_off["models"]["tree"]["sha256"]
            == right_off["models"]["tree"]["sha256"]
        ),
        "left_control_room_identical": (
            left_off["models"]["room"]["sha256"] == left["models"]["room"]["sha256"]
        ),
        "right_control_room_identical": (
            right_off["models"]["room"]["sha256"] == right["models"]["room"]["sha256"]
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New output directory.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--source-only", action="store_true", help="Write GLBs and source TOML only."
    )
    mode.add_argument(
        "--review", action="store_true", help="Capture four matched Godot renders."
    )
    args = parser.parse_args(argv)
    output = args.out.resolve()
    output.mkdir(parents=True)
    report = {
        "camera": CAMERA,
        "seed": SEED,
        "height_m": HEIGHT,
        "variants": {},
    }
    cases = (
        ("left-open", ("right",), 1.0),
        ("right-open", ("left",), 1.0),
        ("left-open-control", ("right",), 0.0),
        ("right-open-control", ("left",), 0.0),
    )
    via = None if args.source_only else demo.executable("VIA_BIN", "via")
    godot = None
    if args.review:
        godot = demo.executable(
            "GODOT", "godot", ("/Applications/Godot.app/Contents/MacOS/Godot",)
        )
        demo.run_command([godot, "--version"], output / "godot-version.log")
        version = (output / "godot-version.log").read_text().strip()
        pinned = (demo.ROOT / "engines/godot/GODOT_VERSION").read_text().strip()
        if not version.startswith(pinned):
            raise RuntimeError(f"Godot {version} does not match Via's pin ({pinned})")
        report["review"] = {
            "renderer": "Godot Forward+",
            "godot": version,
            "size": demo.SIZE,
            "sun": SUN,
        }
    for key, shutters, response in cases:
        folder = output / key
        row = author(folder, shutters, response=response)
        report["variants"][key] = row
        if via:
            row["build"] = demo.build_variant(folder, via, folder / "logs")
        if godot:
            row["views"] = demo.capture(
                folder, godot, [CAMERA], folder / "logs", sun=SUN
            )
    result = comparison(report["variants"])
    report["comparison"] = result
    report["passed"] = (
        all(value for value in result.values() if isinstance(value, bool))
        and result["left_lit_minus_control_mean_tip_x_m"] < 0
        and result["right_lit_minus_control_mean_tip_x_m"] > 0
        and result["right_minus_left_branch_tip_x_from_attachment_m"] > 0
    )
    demo.write_json(output / "report.json", report)
    print(output / "report.json")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
