"""Build the same dry cut with one rockfall attached to either bank."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from functools import cache
from itertools import pairwise
from math import atan, cos, degrees, radians, sin, sqrt, tau
from pathlib import Path

from clasts import BOULDER, FRAGMENT, draw, stone
from land.rockfall import RockfallHero, RockfallRecipe, RockfallSite, build_rockfall

from build import BREAKS, _noise, _rock_mesh, _rough_material
from engines.gltf.export import Gltf, gl

GRID = 200
X_EXTENT = (-23000, 23000)
Y_EXTENT = (-40400, 46600)
PINS = (
    RockfallHero("split_slab", 2050, -2050, 2750, -27, 9, -13),
    RockfallHero("crown_slab", 2550, 1800, 3050, 21, -7, 17),
)


def _profile(value, points):
    for (lo, bottom), (hi, top) in pairwise(points):
        if value < hi:
            return bottom + (top - bottom) * (value - lo) / (hi - lo)
    return points[-1][1]


WEST = (
    (0, 0), (2800, 50), (3450, 160), (4370, 1885), (4690, 1580),
    (8200, 1290), (9000, 2050), (9850, 4750),
    (11200, 7550), (11700, 8490), (13400, 8870), (16000, 8950),
    (20000, 8810), (23000, 9210),
)
EAST = (
    (0, 0), (5300, 40), (7200, 130), (8100, 370), (9270, 2220),
    (10200, 4840), (11400, 7700), (12300, 8300), (13900, 8700),
    (18000, 9280), (23000, 8850),
)


@cache
def _post(x, y):
    bank = WEST if x < 0 else EAST
    bend = 630 * sin(y / 4150) + 250 * sin(y / 1720)
    reach = max(0, abs(x) + bend * min(1, abs(x) / 6200))
    raw = _profile(reach, bank)
    bed = raw + x * .14 + y * .09
    steep = min(1, max(0, (raw - 1600) / 2400))
    ribs = sum(weight * (_noise(x, y, length, seed) - .5) for weight, length, seed in
               ((2300, 5700, 28), (870, 2100, 14), (490, 950, 63), (330, 400, 92)))
    bedding = (.5 - .5 * cos(tau * bed / 1140)) ** 2
    bedding_depth = 510 if x < 0 else 390
    joint = abs(((y - x * .12) % 2380) / 2380 - .5)
    relief = steep * (ribs + bedding_depth * bedding - 340 * max(0, 1 - joint / .11))
    wash = 265 * (_noise(x, y, 1850, 403) - .5) + y * .014
    return round(raw + relief + wash)


def _grade(x, y):
    if not (X_EXTENT[0] <= x <= X_EXTENT[1] and Y_EXTENT[0] <= y <= Y_EXTENT[1]):
        return None
    a, i = divmod(x, GRID)
    b, j = divmod(y, GRID)
    px, py = a * GRID, b * GRID
    sw, ne = _post(px, py), _post(px + GRID, py + GRID)
    if i >= j:
        se = _post(px + GRID, py)
        return round((sw * (GRID - i) + se * (i - j) + ne * j) / GRID)
    nw = _post(px, py + GRID)
    return round((sw * (GRID - j) + nw * (j - i) + ne * i) / GRID)


def _ground(points):
    return tuple(_grade(x, y) for x, y in points)


def _site(wall_x, toe_x, y, width, height, depth, block):
    outward = (1, 0) if wall_x < 0 else (-1, 0)
    return RockfallSite(
        (wall_x, y, _grade(wall_x, y)), (toe_x, y, _grade(toe_x, y)),
        outward, width, height, depth, block,
    )


SITES = {
    "bench_bank": _site(-10100, -8350, 1700, 5600, 7350, 2350, 440),
    "open_bank": _site(10300, 8160, 1700, 6750, 8550, 3300, 440),
    "lower_bank": _site(10100, 7900, -10700, 3800, 4900, 1600, 370),
}
MOVABLE = RockfallRecipe("crossing_fall", seed=82, count=108, runout_mm=8800, heroes=PINS)
PERSISTENT = RockfallRecipe("lower_bank", seed=391, count=49, runout_mm=4350)


def _terrain_color(x, y, z):
    strata = ((z + x * .14 + y * .09) % 920) / 920
    patches = .68 + .45 * _noise(x, y, 1700, 161) + .22 * _noise(x, y, 460, 27)
    bed = .79 + .38 * strata + .26 * strata ** 6
    rock = (.225, .171, .122) if x < 0 else (.187, .164, .143)
    earth = (.177, .146, .108)
    stone = min(1, max(0, (z - 1100) / 2100))
    return tuple((soil + (layer * bed - soil) * stone) * patches
                 for soil, layer in zip(earth, rock))


def _terrain(g, falls):
    @cache
    def point(x, y):
        original = (x, y, _post(x, y))
        return max(
            ((fall.deform(*original), fall.scar_depth_mm(*original)) for fall in falls),
            key=lambda item: item[1],
        )

    xs = range(X_EXTENT[0], X_EXTENT[1] + GRID, GRID)
    ys = range(Y_EXTENT[0], Y_EXTENT[1] + GRID, GRID)
    pos, normals, colors, indices = [], [], [], []
    for y in ys:
        for x in xs:
            xyz, _ = point(x, y)
            a, b = point(x - GRID, y)[0], point(x + GRID, y)[0]
            c, d = point(x, y - GRID)[0], point(x, y + GRID)[0]
            u, v = (tuple(q - p for p, q in zip(*edge)) for edge in ((a, b), (c, d)))
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
                 u[0] * v[1] - u[1] * v[0])
            norm = sqrt(sum(q * q for q in n))
            pos.extend(gl(*(q / 1000 for q in xyz)))
            normals.extend(gl(*(q / norm for q in n)))
            colors.extend(_terrain_color(x, y, _post(x, y)))
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            a = j * len(xs) + i
            b = a + len(xs)
            indices.extend((a, a + 1, b + 1, a, b + 1, b))
    mesh = g.mesh("Dry cut", [{
        "attributes": {"POSITION": g.vec3(pos, True), "NORMAL": g.vec3(normals),
                       "COLOR_0": g.vec3(colors)},
        "indices": g.indices(indices, len(xs) * len(ys)),
        "material": _rough_material(g, "terrain_stratified_cut", .91),
    }])
    g.node("Dry cut", mesh=mesh)


def _rotation(yaw_deg, pitch_deg, roll_deg):
    y, p, r = (radians(v) / 2 for v in (yaw_deg, pitch_deg, roll_deg))
    # Via Z yaw, Y pitch, X roll composed in that order; rotate the axes to glTF.
    xyz = (cos(y) * cos(p) * sin(r) - sin(y) * sin(p) * cos(r),
           cos(y) * sin(p) * cos(r) + sin(y) * cos(p) * sin(r),
           sin(y) * cos(p) * cos(r) - cos(y) * sin(p) * sin(r))
    return (*gl(*xyz), cos(y) * cos(p) * cos(r) + sin(y) * sin(p) * sin(r))


def _debris_rotation(piece):
    if piece.hero:
        return _rotation(piece.yaw_deg, piece.pitch_deg, piece.roll_deg)
    gx, gy = piece.support_gradient
    yaw = radians(piece.yaw_deg)
    # Express the ground plane rise in the rubble mesh's yawed X/Y axes.
    rise_x = gx * cos(yaw) + gy * sin(yaw)
    rise_y = gy * cos(yaw) - gx * sin(yaw)
    pitch = -atan(rise_x)
    roll = atan(rise_y * cos(pitch))
    return _rotation(piece.yaw_deg, degrees(pitch), degrees(roll))


def _clast_mesh(g, name, seed, role, proportions):
    model = stone(role, seed, dip_permille=160, breaks_permille=BREAKS)
    vertices = tuple(tuple(round(q * s) for q, s in zip(vertex, proportions))
                     for vertex in model.vertices_mm)
    return _rock_mesh(g, name, vertices, model.faces, "natural", detached=True)


def _write_scene(path, moveable, persistent):
    g = Gltf()
    _terrain(g, (moveable, persistent))
    hero_meshes = {
        "split_slab": _clast_mesh(g, "Split slab", 4261, BOULDER, (1.38, .72, .65)),
        "crown_slab": _clast_mesh(g, "Crown slab", 88, BOULDER, (1.03, .94, .96)),
    }
    gravel_meshes = [
        _clast_mesh(g, f"Rubble {i + 1}", 237 + i, BOULDER if i < 3 else FRAGMENT,
                    (1, 1, 1))
        for i in range(8)
    ]
    for name, fall in (("Relocated fall", moveable), ("Unchanged fall", persistent)):
        parent = g.node(name)
        for piece in fall.debris:
            size = piece.size_mm / 1000
            mesh = (hero_meshes[piece.id] if piece.hero
                    else gravel_meshes[draw(835, piece.id) % len(gravel_meshes)])
            g.node(
                piece.id, parent=parent, mesh=mesh,
                translation=gl(piece.x_mm / 1000, piece.y_mm / 1000,
                               piece.z_mm / 1000 - size * (.14 if piece.hero else .07)),
                rotation=_debris_rotation(piece),
                scale=[size] * 3,
            )
    g.write(path)


def build_variant(bank):
    sources = {MOVABLE.source: SITES[bank], PERSISTENT.source: SITES[PERSISTENT.source]}
    return tuple(build_rockfall(recipe, sources.get, _ground) for recipe in (MOVABLE, PERSISTENT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    for phase, bank in (("before", "bench_bank"), ("after", "open_bank")):
        fall, persistent = build_variant(bank)
        _write_scene(args.out / f"{phase}-natural.glb", fall, persistent)
        layout = {"bank": bank, "recipe": asdict(MOVABLE), "source": asdict(fall.site),
                  "debris": [asdict(piece) for piece in fall.debris],
                  "unchanged_fall": {"recipe": asdict(PERSISTENT),
                                     "source": asdict(persistent.site),
                                     "debris": [asdict(piece) for piece in persistent.debris]}}
        (args.out / f"{phase}.json").write_text(json.dumps(layout, indent=2) + "\n",
                                                encoding="utf-8")


if __name__ == "__main__":
    main()
