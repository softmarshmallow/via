"""Compose inclined strata, separate spurs and talus in a dry ravine."""

from __future__ import annotations

import argparse
from dataclasses import asdict, replace
from functools import lru_cache
from pathlib import Path

from engines.gltf.export import Gltf
from land.rock import RockStation, plan_rock
from land.rock_surface import RockSurfaceOptions, build_rock_surface

from build import (
    BREAKS, _add_talus, _earth_color, _height_post, _hill, _json_file, _noise,
    _rock_mesh, _sample_height, _terrain_mesh, binding,
)
from clasts import draw, place_talus
from pack import pick_overrides

# Each exposure has its own direction, bedding dip, ledge size and angular joint rhythm.
# Rows within an exposure specify crest x/y, rise, face width, and back width in metres.
EXPOSURES = (
    ("west_spur", (-1, 2), -270, .43, 1.9, (
        (-24.0, -4.5, .46, .75, .83),
        (-20.8, -3.8, 2.85, 1.90, 2.70),
        (-18.5, -2.8, 4.10, 2.35, 3.40),
        (-16.2, -.4, 3.55, 2.80, 3.80),
        (-13.6, 1.1, 4.90, 3.10, 4.50),
        (-10.8, 2.8, 3.00, 2.45, 2.55),
        (-8.9, 3.95, .80, 1.05, 1.60),
    )),
    ("east_crown", (1, 3), 320, .58, 2.6, (
        (4.0, 7.9, .64, 1.25, 1.55),
        (6.5, 7.25, 2.65, 2.80, 3.10),
        (8.8, 6.55, 5.40, 2.50, 4.80),
        (11.4, 5.4, 7.20, 3.10, 6.80),
        (14.6, 5.0, 6.15, 2.40, 5.10),
        (17.3, 4.6, 3.95, 2.60, 4.00),
        (20.1, 3.9, 2.20, 1.70, 2.70),
        (23.7, 3.6, .38, .90, 1.50),
    )),
    ("near_flakes", (-1, 5), -330, .21, 1.6, (
        (5.8, -6.2, .25, .50, .64),
        (7.3, -5.96, 1.12, 1.15, 1.60),
        (9.2, -5.4, 1.35, 1.40, 1.72),
        (11.0, -4.78, .32, .51, .62),
    )),
    ("middle_terrace", (0, 1), 155, .30, 1.8, (
        (-6.6, 8.15, .29, .55, .88),
        (-4.8, 8.0, 1.19, 1.45, 2.20),
        (-2.1, 7.75, 1.55, 1.55, 2.60),
        (.2, 7.8, .96, 1.40, 1.92),
        (2.2, 7.95, .30, .70, .85),
    )),
    ("upper_fins", (-1, 7), -195, .58, 2.2, (
        (-13.3, 22.2, 1.20, 1.40, 2.55),
        (-9.25, 22.8, 3.22, 2.60, 4.20),
        (-5.9, 23.7, 7.80, 3.10, 6.00),
        (-1.4, 25.0, 8.55, 3.55, 8.00),
        (3.2, 26.5, 4.00, 3.50, 6.00),
        (5.9, 27.9, 5.45, 2.90, 5.70),
        (9.6, 29.4, 3.60, 2.90, 4.90),
        (13.8, 30.8, 1.35, 1.30, 2.50),
    )),
)
EAST_PROFILE = (
    (0, 0), (130, 200), (240, 405), (490, 430),
    (610, 660), (760, 700), (835, 885), (1000, 1000),
)


@lru_cache(maxsize=90000)
def _ravine_post(x: int, y: int) -> int:
    return (_height_post(x, y)
            + _hill(x, y, -17900, 4100, 15500, 17000, 1770)
            + _hill(x, y, 17100, 11300, 16900, 17900, 2490)
            + _hill(x, y, -7300, 28500, 23400, 17600, 3900)
            + _hill(x, y, 26400, 35100, 22300, 20600, 4100))


def _ground(points):
    return tuple(_sample_height(x, y, _ravine_post) for x, y in points)


def _terrain_color(x, y, style):
    color = _earth_color(x, y, style)
    paint = _noise(x, y, 9500, 662)
    mottles = _noise(x, y, 1200, 852)
    if style == "natural":
        return (color[0] * (.84 + .18 * mottles),
                color[1] * (.95 + .24 * paint),
                color[2] * (.95 + .12 * paint))
    return color


def _contains(footprint, xy):
    x, y = xy
    hit = False
    for (ax, ay), (bx, by) in zip(footprint, (*footprint[1:], footprint[0])):
        if (ay > y) != (by > y):
            cross = (x - ax) * (by - ay) - (y - ay) * (bx - ax)
            if cross == 0:
                return True
            if (cross < 0) == (by > ay):
                hit = not hit
    return hit


def _make_surfaces(seed, bedding_continuity=0, lower_beds=False, east_shelves=False):
    surfaces, placements, footprints = [], [], []
    breaks = (130, 275, 460, 670) if lower_beds else BREAKS
    for name, across, dip, ledge, spacing, rows in EXPOSURES:
        shelved = east_shelves and name == "east_crown"
        # Keep the authored crest and give the exposed benches enough lateral run.
        width_factor = 1.45 if shelved else 1
        points = tuple(RockStation(f"{name}_{i}", (round(x * 1000), round(y * 1000)),
                                   round(rise * 1000), round(face * 1000 * width_factor),
                                   round(back * 1000), across)
                       for i, (x, y, rise, face, back) in enumerate(rows))
        local_seed = draw(seed, name)
        plan = plan_rock(points, _ground, seed=local_seed,
                         dip_permille=round(dip * 1.42) if lower_beds else dip,
                         layer_breaks_permille=breaks, embed_mm=210,
                         gap_tolerance_mm=270, burial_tolerance_mm=310)
        if not plan.passed:
            raise ValueError(f"{name} survey refused: {plan.diagnostics}")
        ledge_depth = round(ledge * 1620 + 110) if lower_beds else round(ledge * 1000)
        options = RockSurfaceOptions(mode="hybrid", seed=local_seed, sample_step_mm=270,
                                     ledge_depth_mm=ledge_depth,
                                     ledge_length_mm=3700 if lower_beds else 2300,
                                     joint_spacing_mm=round(spacing * 1000), joint_width_mm=390,
                                     joint_depth_mm=510 if name != "near_flakes" else 210,
                                     bedding_continuity_permille=bedding_continuity)
        if shelved:
            options = replace(options, cross_profile=EAST_PROFILE, cross_profile_sides=("face",))
        shell = build_rock_surface(plan, options=options, heights=_ground)
        if not shell.passed:
            raise ValueError(f"{name} surface refused: {shell.diagnostics}")
        surfaces.append((name, shell))
        footprints.append(plan.footprint_mm)
        low = name in ("near_flakes", "middle_terrace")
        talus = place_talus(plan, _ground, seed=local_seed, boulders=5 if low else 12,
                            fragments=150 if low else 260)
        placements.extend(replace(row, id=f"{name}_{row.id}") for row in talus)
    exposed = [row for row in placements
               if not any(_contains(footprint, row.xyz_mm[:2]) for footprint in footprints)]
    return surfaces, exposed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("runs/rock-ravine"))
    parser.add_argument("--seed", type=int, default=23)
    parser.add_argument("--style", choices=("natural", "illustrated"), default="natural")
    parser.add_argument("--pack", type=Path)
    parser.add_argument("--bedding-continuity", type=int, default=0, metavar="PERMILLE")
    parser.add_argument("--lower-beds", action="store_true", help="use lower, steeper bedding interfaces")
    parser.add_argument("--east-shelves", action="store_true", help="shape broad benches on the east crown")
    args = parser.parse_args()
    try:
        overrides = pick_overrides(args.pack)
        surfaces, placements = _make_surfaces(
            args.seed, args.bedding_continuity, args.lower_beds, args.east_shelves,
        )
        scene = Gltf()
        scene.doc["scenes"][0]["extras"] = {
            "bedding_continuity_permille": args.bedding_continuity,
            "lower_beds": args.lower_beds,
            "east_cross_profile": EAST_PROFILE if args.east_shelves else None,
        }
        scene.node("ravine_floor", mesh=_terrain_mesh(scene, args.style, post=_ravine_post,
                                                      earth_color=_terrain_color))
        for name, shell in surfaces:
            scene.node(name, mesh=_rock_mesh(scene, name, shell.vertices, shell.faces, args.style,
                                            strata=shell.vertex_strata))
        _add_talus(scene, placements, overrides, args.seed, args.style)
        args.out.mkdir(parents=True, exist_ok=True)
        path = args.out / f"ravine-{args.style}.glb"
        scene.write(path)
        _json_file(args.out / "layout.json", {
            "exposures": EXPOSURES, "seed": args.seed,
            "sites": [asdict(row) for row in placements],
        })
        _json_file(args.out / "bindings.json", {
            row.id: picked.id if (picked := binding(row, overrides)) else f"generated_{row.variant:02}"
            for row in placements
        })
        print(path)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"ravine: {error}\n")


if __name__ == "__main__":
    main()
