"""Bake an intact garden boundary and its breached state into a Via scene."""

import argparse
import json
from dataclasses import asdict, replace
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

from grade_world import STONE, StoneSurface, glb_bytes
from masonry.curve import CuttableStock, PolylinePath, SupportPolicy, plan_courses
from masonry.loss import (
    Breach,
    CourseOpening,
    CourseStone,
    RubblePlacement,
    check_damage,
    plan_damage,
    solid_part,
)

COURSES = 6
MIN_REMNANT_MM = 110
STATE_SPACING_M = 16
EDGE_JITTER_MM = 26
WALLS = (("west", 0, 2400), ("east", 3700, 9800))
POLICY = SupportPolicy(
    min_coverage=0.84, max_overhang_mm=125, gap_tolerance_mm=7, sample_mm=35
)


def stock_layout(east_pitch_mm):
    stones = []
    for span, first, last in WALLS:
        stones.append(
            CourseStone(
                f"{span}_bed", "foundation", (first, -110, -120, last, 550, 0), True
            )
        )
        schedule = plan_courses(
            PolylinePath(((first, 0), (last, 0))),
            section_offsets_mm=(0, 440),
            stock=CuttableStock(800 if span == "west" else east_pitch_mm, 265),
            course_count=COURSES,
        )
        for row, pieces in enumerate(schedule.courses):
            for i, piece in enumerate(pieces):
                x0, x1 = round(first + piece.from_mm), round(first + piece.to_mm)
                bed = row * 355
                stones.append(
                    CourseStone(
                        f"{span}_{row}_{i}",
                        f"course_{row}",
                        (x0 + 5, 0, bed, x1 - 5, 440, bed + 348),
                    )
                )
    stones.append(
        CourseStone("fall_bed", "foundation", (5200, -1350, -110, 7100, -115, 0), True)
    )
    return tuple(stones)


def breach_for_course(stock, row, left, right):
    """Let a weak exposed edge break back to its next full head joint."""
    course = f"course_{row}"
    jitter = EDGE_JITTER_MM
    for stone in stock:
        if stone.course != course:
            continue
        start, _, _, stop, _, _ = stone.bounds_mm
        if -jitter < left - start < MIN_REMNANT_MM + jitter:
            left = min(left, start)
            jitter = 0
        if -jitter < stop - right < MIN_REMNANT_MM + jitter:
            right = max(right, stop)
            jitter = 0
    return Breach(f"break_{row}", course, (left, right), jitter_mm=jitter)


def make_plans(width_mm, seed, pitch_mm, retain_rubble):
    if not 400 <= width_mm <= 850:
        raise ValueError("use a breach width between 400 and 850 mm")
    if not 740 <= pitch_mm <= 940:
        raise ValueError("use an east pitch between 740 and 940 mm")
    stock = stock_layout(pitch_mm)
    openings = tuple(
        CourseOpening(f"gate_{i}", f"course_{i}", (2400, 3700)) for i in range(COURSES)
    )
    cuts = [Breach("weathered_face", "course_1", (4070, 4390), facing_depth_mm=90)]
    for row in range(2, COURSES):
        left = 6470 - 420 * (row - 2)
        right = left + width_mm + 775 * (row - 2)
        cuts.append(breach_for_course(stock, row, left, right))
    intact = plan_damage(stock, (), openings=openings, policy=POLICY)
    options = {
        "openings": openings,
        "policy": POLICY,
        "seed": seed,
        "min_remnant_mm": MIN_REMNANT_MM,
    }
    damaged = plan_damage(stock, cuts, **options)
    if not retain_rubble:
        return intact, damaged
    rubble = []
    for row, bounds in (
        (3, (5540, -970, 0, 6050, -625, 175)),
        (5, (6310, -650, 0, 6670, -340, 140)),
    ):
        loss = max(
            (item for item in damaged.losses if item.breach_id == f"break_{row}"),
            key=lambda item: item.bounds_mm[3] - item.bounds_mm[0],
        )
        rubble.append(RubblePlacement(f"fallen_{row}", loss.id, bounds, "fall_bed"))
    return intact, plan_damage(stock, cuts, rubble=rubble, **options)


def dressed_part(name, boxes, *, fixed=False):
    part = solid_part(name, boxes)
    # Preserve the stock profiles with a recessed facing. Ordinary blocks
    # have a small chamfer and keep their flat beds at the original heights.
    if fixed or len(boxes) != 1:
        return part
    x0, y0, z0, x1, y1, z1 = boxes[0]
    bevel = 9
    rings = []
    for z, inset, corner in (
        (z0, bevel, 3),
        (z0 + bevel, 0, bevel),
        (z1 - bevel, 0, bevel),
        (z1, bevel, 3),
    ):
        a, b, c, d = x0 + inset, y0 + inset, x1 - inset, y1 - inset
        outline = (
            (a + corner, b),
            (c - corner, b),
            (c, b + corner),
            (c, d - corner),
            (c - corner, d),
            (a + corner, d),
            (a, d - corner),
            (a, b + corner),
        )
        rings.append(tuple((x, y, z) for x, y in outline))
    bottom, top = rings[0], rings[-1]
    triangles = [
        (bottom[0], bottom[i + 1], bottom[i]) for i in range(1, len(bottom) - 1)
    ]
    for low, high in pairwise(rings):
        for i in range(len(low)):
            j = (i + 1) % len(low)
            triangles.extend(((low[i], low[j], high[j]), (low[i], high[j], high[i])))
    triangles.extend((top[0], top[i], top[i + 1]) for i in range(1, len(top) - 1))
    return replace(part, triangles=tuple(triangles))


def export_plan(plan, name, out):
    members = [
        (
            stone.source_id,
            dressed_part(stone.id, stone.boxes_mm, fixed=stone.fixed),
            stone.fixed,
        )
        for stone in plan.survivors
    ]
    members.extend(
        (item.loss_id, dressed_part(item.id, (item.bounds_mm,)), False)
        for item in plan.rubble
    )
    observed = check_damage(plan, (part for _, part, _ in members))
    colours = [StoneSurface() for _ in STONE]
    for source, part, fixed in members:
        # The buried support proxies share their top with the visible terrain.
        if fixed:
            continue
        colour = colours[sha256(source.encode("ascii")).digest()[0] % len(colours)]
        for triangle in part.triangles:
            colour.face(tuple((x / 1000, z / 1000, -y / 1000) for x, y, z in triangle))
    (out / "meshes" / f"{name}.glb").write_bytes(glb_bytes(name, colours))
    return {
        "openings": [asdict(item) for item in plan.openings],
        "effective_breaches": [asdict(item) for item in plan.breaches],
        "survivors": [asdict(item) for item in plan.survivors],
        "losses": [asdict(item) for item in plan.losses],
        "rubble": [asdict(item) for item in plan.rubble],
        "support": {
            name: [asdict(item) for item in results]
            for name, results in observed.items()
        },
    }


PACK = """[defaults]
front = "-z"
up = "+y"
pivot = "origin"
collision = "mesh"

[material.gravel]
colour = [0.255, 0.217, 0.172]

[asset.intact]
file = "meshes/intact.glb"

[asset.intact.mount.overview]
at = [4.9, 0]
rise = 1.05

[asset.damaged]
file = "meshes/damaged.glb"

[asset.damaged.mount.overview]
at = [4.9, 0]
rise = 1.05

[asset.damaged.mount.detail]
at = [6.4, 0]
rise = 1.05

[asset.damaged.mount.chip]
at = [4.23, 0]
rise = 0.55
"""

WORLD = f"""name = "garden_boundary_breach"
extent = [-9, -16, 34, 15]
resolution = 0.25
seed = 7
include = ["review"]
pack = "pack.toml"

[field.height]
role = "surface"
base = 0

[field.cover]
role = "material"
type = "weights"

[field.cover.then.gravel]
paint = "gravel"

[instance.intact_wall]
asset = "intact"
at = [0, 0]
face = 0

[instance.damaged_wall]
asset = "damaged"
at = [{STATE_SPACING_M}, 0]
face = 0
"""


def bookmark(name, eye, target, eye_height):
    return f"""
[feature.{name}]
kind = "bookmark"
at = [{eye[0]:g}, {eye[1]:g}]
toward = "{target}"
eye_height = {eye_height:g}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width-mm", type=int, default=570)
    parser.add_argument("--seed", type=int, default=12)
    parser.add_argument(
        "--pitch-mm", type=int, default=840, help="stock length on the east run"
    )
    parser.add_argument(
        "--carted-away", action="store_true", help="leave the fall site empty"
    )
    args = parser.parse_args()
    try:
        intact, damaged = make_plans(
            args.width_mm, args.seed, args.pitch_mm, not args.carted_away
        )
    except ValueError as error:
        parser.error(str(error))
    (args.out / "meshes").mkdir(parents=True, exist_ok=True)
    report = {
        name: export_plan(plan, name, args.out)
        for name, plan in (("intact", intact), ("damaged", damaged))
    }
    views = bookmark("intact", (4.2, -8.7), "intact_wall.overview", 1.68)
    views += bookmark(
        "damaged", (STATE_SPACING_M + 4.2, -8.7), "damaged_wall.overview", 1.68
    )
    views += bookmark(
        "detail", (STATE_SPACING_M + 5.7, -5.05), "damaged_wall.detail", 1.63
    )
    views += bookmark("chip", (STATE_SPACING_M + 2.4, -2.6), "damaged_wall.chip", 1.05)
    (args.out / "pack.toml").write_text(PACK, encoding="utf-8", newline="\n")
    (args.out / "world.toml").write_text(WORLD + views, encoding="utf-8", newline="\n")
    (args.out / "damage.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(args.out / "world.toml")


if __name__ == "__main__":
    main()
