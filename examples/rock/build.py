#!/usr/bin/env python3
"""Build layered rock, talus, and optional pack replacements into reviewable GLBs."""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import asdict, replace
from functools import lru_cache
import json
from math import sqrt
from pathlib import Path

from engines.gltf.export import Gltf, gl, quat_face
from land.rock import RockStation, plan_rock, round_ratio
from land.rock_surface import RockSurfaceOptions, build_rock_surface

from clasts import ROLES, Placement, Vec3, draw, place_talus, stone
from pack import Override, add_model, pick_overrides

MODES = ("continuous", "jointed", "hybrid", "finite")
STYLES = ("natural", "illustrated")
BREAKS = (190, 390, 600, 799)
DIP = 120
GRID_MM = 800
EXTENT_MM = (-102400, -51200, 102400, 109600)

# Crest, rise, face width, back width, and face-to-back direction. The steep
# side turns back twice and opens into a broad bench at the west end.
_CREST = (
    (-34700, 5700, 550, 800, 1450, (1, 6)),
    (-30900, 4200, 3750, 2600, 5600, (1, 4)),
    (-26700, 2200, 5750, 4200, 7400, (1, 3)),
    (-21800, 400, 6350, 5000, 9900, (1, 4)),
    (-16600, -250, 4830, 3700, 10700, (0, 1)),
    (-11700, 940, 7050, 3300, 9800, (-1, 5)),
    (-7200, 2420, 9650, 3250, 12800, (-1, 5)),
    (-2400, 3520, 11120, 3700, 15400, (-1, 6)),
    (2600, 3800, 9000, 4220, 14700, (0, 1)),
    (7200, 3180, 9250, 4900, 12900, (1, 4)),
    (11800, 1920, 10100, 3800, 10100, (1, 4)),
    (16000, 800, 7680, 3400, 9500, (1, 5)),
    (20400, -180, 6350, 3100, 8650, (1, 9)),
    (24700, -500, 5260, 3400, 6680, (0, 1)),
    (29200, -220, 3290, 2200, 4830, (-1, 9)),
    (34900, 1100, 400, 800, 1220, (-1, 6)),
)
STATIONS = tuple(
    RockStation(f"crest_{i:02}", (x, y), rise, face, back, across)
    for i, (x, y, rise, face, back, across) in enumerate(_CREST)
)

_LAYERS = {
    "natural": ((.160, .145, .121), (.176, .162, .142), (.206, .194, .170),
                (.178, .169, .155), (.217, .208, .191)),
    "illustrated": ((.139, .065, .117), (.202, .102, .128), (.396, .164, .112),
                    (.318, .075, .127), (.568, .299, .137)),
}
_EARTH = {"natural": ((.110, .108, .079), (.183, .167, .125), (.257, .223, .156)),
          "illustrated": ((.045, .102, .114), (.072, .178, .174), (.153, .258, .204))}


def _mix(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


@lru_cache(maxsize=65536)
def _lattice(seed: int, x: int, y: int) -> int:
    return draw(seed, "terrain", x, y) % 1000


def _noise(x: int, y: int, size: int, seed: int) -> float:
    a, i = divmod(x, size)
    b, j = divmod(y, size)
    s, t = i / size, j / size
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    low = _mix(_lattice(seed, a, b), _lattice(seed, a + 1, b), s)
    high = _mix(_lattice(seed, a, b + 1), _lattice(seed, a + 1, b + 1), s)
    return _mix(low, high, t) / 999


@lru_cache(maxsize=90000)
def _height_post(x: int, y: int) -> int:
    hills = min(1, max(0, (y - 19200) / 29000))
    return (
        round_ratio(y * 27 + x * 8, 1000)
        + round(890 * (_noise(x, y, 16000, 19) - 0.5))
        + round(295 * (_noise(x, y, 6600, 37) - 0.5))
        + round(75 * (_noise(x, y, 3900, 99) - 0.5))
        + _hill(x, y, -35800, 67500, 48900, 42200, 10400)
        + _hill(x, y, 28000, 68100, 62200, 41000, 12800)
        + _hill(x, y, 50900, 87200, 32700, 28100, 5400)
        + round(hills * (3200 * _noise(x, y, 17400, 522)
                         + 1670 * _noise(x, y, 7900, 150)))
    )


def _hill(x: int, y: int, cx: int, cy: int, rx: int, ry: int, height: int) -> int:
    u, v = (x - cx) / rx, (y - cy) / ry
    inner = max(0, 1 - u * u - v * v)
    return round(height * inner * inner)


def _height_mm(x: int, y: int) -> int:
    return _sample_height(x, y, _height_post)


def _sample_height(x: int, y: int, post) -> int:
    # Sample the same piecewise planar field the exported terrain draws.
    a, i = divmod(x, GRID_MM)
    b, j = divmod(y, GRID_MM)
    px, py = a * GRID_MM, b * GRID_MM
    sw = post(px, py)
    ne = post(px + GRID_MM, py + GRID_MM)
    if i >= j:
        se = post(px + GRID_MM, py)
        weighted = sw * (GRID_MM - i) + se * (i - j) + ne * j
    else:
        nw = post(px, py + GRID_MM)
        weighted = sw * (GRID_MM - j) + nw * (j - i) + ne * i
    return round_ratio(weighted, GRID_MM)


def ground(points: tuple[tuple[int, int], ...]) -> tuple[int, ...]:
    return tuple(_height_mm(x, y) for x, y in points)


def survey(seed: int, *, finite: bool = False):
    groups = (STATIONS,)
    if finite:
        groups = []
        for subset in (STATIONS[:5], STATIONS[5:10], STATIONS[11:]):
            first, *middle, last = subset
            # These are genuinely separate, anchored outcrops with short tapered ends.
            def end(station):
                return replace(station, rise_mm=650, face_mm=1100, back_mm=1700)
            groups.append((end(first), *middle, end(last)))
    results = []
    for stations in groups:
        plan = plan_rock(stations, ground, seed=seed, dip_permille=DIP,
                         layer_breaks_permille=BREAKS, embed_mm=180,
                         gap_tolerance_mm=180, burial_tolerance_mm=180)
        if not plan.passed:
            failures = "\n".join(f"{d.subject}: {d.message}" for d in plan.diagnostics)
            raise ValueError(f"Footprint survey refused:\n{failures}")
        results.append(plan)
    return tuple(results)


def _metres(point: Vec3) -> tuple[float, float, float]:
    return tuple(value / 1000 for value in point)


def _normal(a: Vec3, b: Vec3, c: Vec3) -> tuple[float, float, float] | None:
    ux, uy, uz = (dest - origin for origin, dest in zip(a, b))
    vx, vy, vz = (dest - origin for origin, dest in zip(a, c))
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    length = sqrt(sum(value * value for value in n))
    return tuple(value / length for value in n) if length else None


def _smoothed_normal(normal, neighbors):
    blend = [other for other in neighbors if sum(a * b for a, b in zip(normal, other)) > .92]
    mean = tuple(sum(axis) for axis in zip(*blend))
    length = sqrt(sum(value * value for value in mean))
    return tuple(value / length for value in mean)


def _rough_material(g: Gltf, name: str, roughness: float) -> int:
    for index, existing in enumerate(g.doc["materials"]):
        if existing["name"] == name:
            return index
    material = g.material(name, (1, 1, 1))
    g.doc["materials"][material]["pbrMetallicRoughness"]["roughnessFactor"] = roughness
    return material


def _rock_color(point: Vec3, normal, face, style: str, *, detached: bool, strata: int | None):
    x, y, z = point
    level = face.layer * 1000 if strata is None else strata
    layer = min(level // 1000, len(BREAKS))
    base = _LAYERS[style][layer]
    if layer < len(BREAKS):
        following = _LAYERS[style][layer + 1]
        blend = level % 1000 / 1000
        base = tuple(_mix(a, b, blend) for a, b in zip(base, following))
    broad = _noise(x, y + z, 3350 if not detached else 275, 351)
    seam = _noise(x, z - round_ratio(y * DIP, 1000), 470 if not detached else 80, 24)
    crease = getattr(face, "crevice", 0)
    amount = 0.90 + .27 * broad + .16 * seam - .29 * crease / 1000
    amount += .11 * face.bedding / 1000 + .08 * face.fracture / 1000
    amount -= .14 * face.ground_contact / 1000
    if style == "illustrated":
        amount += .20 * max(0, normal[2]) - .08
    return tuple(max(.02, min(.92, channel * amount)) for channel in base)


def _rock_mesh(g: Gltf, name: str, vertices, faces, style: str, *, detached: bool = False,
               strata: tuple[int, ...] | None = None):
    data = defaultdict(lambda: ([], [], []))
    smooth = style == "natural" and not detached
    vertex_normals = defaultdict(list)
    surface = []
    for face in faces:
        if not detached and face.kind == "bottom":
            continue
        points = tuple(vertices[i] for i in face.indices)
        normal = _normal(*points)
        if normal is None:
            continue
        surface.append((face, points, normal))
        if smooth:
            for i in face.indices:
                vertex_normals[i].append(normal)
    for face, points, normal in surface:
        role = "bedding" if face.bedding >= 510 else "fracture" if face.fracture >= 510 else "stone"
        pos, nor, color = data[role]
        for i, point in zip(face.indices, points):
            pos.extend(gl(*_metres(point)))
            vertex_normal = _smoothed_normal(normal, vertex_normals[i]) if smooth else normal
            nor.extend(gl(*vertex_normal))
            color.extend(_rock_color(point, normal, face, style, detached=detached,
                                     strata=strata[i] if strata else None))
    primitives = []
    for role, (pos, nor, color) in sorted(data.items()):
        name_prefix = "clast" if detached else "rock"
        roughness = {"bedding": .76, "fracture": .91, "stone": .86}[role]
        primitives.append({
            "attributes": {"POSITION": g.vec3(pos, True), "NORMAL": g.vec3(nor),
                           "COLOR_0": g.vec3(color)},
            "material": _rough_material(g, f"{name_prefix}_{role}", roughness),
        })
    return g.mesh(name, primitives)


def _earth_color(x: int, y: int, style: str):
    dark, mid, light = _EARTH[style]
    noise = (.50 * _noise(x, y, 2900, 840) + .35 * _noise(x, y, 7800, 701)
             + .15 * _noise(x, y, 1050, 133))
    low, high = (dark, mid) if noise < .5 else (mid, light)
    fringe = max(0, 1 - (abs(y + 5400) / 14500 + max(0, abs(x) - 32000) / 14000))
    return tuple(_mix(a, b, 2 * noise % 1) + .028 * fringe for a, b in zip(low, high))


def _terrain_mesh(g: Gltf, style: str, *, post=_height_post, earth_color=_earth_color) -> int:
    lo_x, lo_y, hi_x, hi_y = EXTENT_MM
    xs = range(lo_x, hi_x + GRID_MM, GRID_MM)
    ys = range(lo_y, hi_y + GRID_MM, GRID_MM)
    nx, ny = len(xs), len(ys)
    pos, nor, color, indices = [], [], [], []
    for y in ys:
        for x in xs:
            height = post(x, y)
            dx = post(x + GRID_MM, y) - post(x - GRID_MM, y)
            dy = post(x, y + GRID_MM) - post(x, y - GRID_MM)
            n = (-dx, -dy, GRID_MM * 2)
            norm = sqrt(sum(value * value for value in n))
            pos.extend(gl(x / 1000, y / 1000, height / 1000))
            nor.extend(gl(*(value / norm for value in n)))
            color.extend(earth_color(x, y, style))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            indices.extend((a, a + 1, a + nx + 1, a, a + nx + 1, a + nx))
    return g.mesh("survey_ground", [{
        "attributes": {"POSITION": g.vec3(pos, True), "NORMAL": g.vec3(nor),
                       "COLOR_0": g.vec3(color)},
        "indices": g.indices(indices, nx * ny),
        "material": _rough_material(g, "terrain_loam", .95),
    }])


def binding(row: Placement, overrides: dict[str, tuple[Override, ...]]) -> Override | None:
    assets = overrides[row.role]
    return assets[row.variant % len(assets)] if assets else None


def _add_talus(g: Gltf, rows, overrides, seed: int, style: str):
    meshes: dict[tuple[str, str | int], int] = {}
    parent = g.node("talus")
    for row in rows:
        asset = binding(row, overrides)
        key = (row.role, asset.id if asset else row.variant)
        if key not in meshes:
            if asset:
                meshes[key] = add_model(g, asset)
            else:
                generated = stone(row.role, draw(seed, "prototype", row.role, row.variant),
                                  dip_permille=DIP, breaks_permille=BREAKS)
                meshes[key] = _rock_mesh(g, f"{row.role}_{row.variant:02}", generated.vertices_mm,
                                          generated.faces, style, detached=True)
        size = row.size_mm / 1000 * (asset.scale if asset else 1)
        face = row.face_md + (180_000 if asset and asset.front == "+z" else 0)
        g.node(row.id, parent, mesh=meshes[key], translation=gl(*_metres(row.xyz_mm)),
               rotation=quat_face(face), scale=[size] * 3,
               extras={"role": row.role, "section": row.section, "size_mm": row.size_mm,
                       "binding": asset.id if asset else f"generated_{row.variant:02}"})


def _write_scene(out: Path, surfaces, rows, overrides, *, seed: int, mode: str, style: str):
    g = Gltf()
    g.node("ground", mesh=_terrain_mesh(g, style))
    for i, surface in enumerate(surfaces):
        name = f"outcrop_{i + 1}" if mode == "finite" else "bedrock"
        g.node(name, mesh=_rock_mesh(g, name, surface.vertices, surface.faces, style,
                                     strata=surface.vertex_strata),
               extras={"mode": mode, "style": style})
    _add_talus(g, rows, overrides, seed, style)
    g.write(out)


def _json_file(path: Path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def run(out: Path, *, modes, styles, seed: int, boulders: int, fragments: int, orientation: str,
        step_mm: int, pack: Path | None, bedding_continuity: int = 0):
    overrides = pick_overrides(pack)
    (plan,) = survey(seed)
    rows = place_talus(plan, ground, seed=seed, boulders=boulders, fragments=fragments,
                       orientation=orientation)
    out.mkdir(parents=True, exist_ok=True)
    _json_file(out / "layout.json", {
        "axes": "Via world X east, Y north, Z up",
        "units": "millimetres and millidegrees",
        "crest": [asdict(station) for station in STATIONS],
        "dip_permille": DIP,
        "breaks_permille": BREAKS,
        "footprint_mm": plan.footprint_mm,
        "sites": [asdict(row) for row in rows],
        "seed": seed,
    })
    _json_file(out / "bindings.json", {
        row.id: asset.id if (asset := binding(row, overrides)) else f"generated_{row.variant:02}"
        for row in rows
    })
    stats = {}
    for mode in modes:
        plans = survey(seed, finite=True) if mode == "finite" else (plan,)
        surface_mode = "hybrid" if mode == "finite" else mode
        options = RockSurfaceOptions(mode=surface_mode, seed=seed, sample_step_mm=step_mm,
                                     ledge_depth_mm=510, ledge_length_mm=3500,
                                     joint_spacing_mm=2800, joint_width_mm=580,
                                     joint_depth_mm=570, bedding_continuity_permille=bedding_continuity)
        surfaces = tuple(build_rock_surface(p, options=options, heights=ground) for p in plans)
        failures = [d.message for surface in surfaces if not surface.passed for d in surface.diagnostics]
        if failures:
            raise ValueError(f"{mode} surface refused:\n" + "\n".join(failures))
        stats[mode] = {"outcrops": len(surfaces), "vertices": sum(len(s.vertices) for s in surfaces),
                       "faces": sum(len(s.faces) for s in surfaces)}
        for style in styles:
            path = out / f"{mode}-{style}.glb"
            _write_scene(path, surfaces, rows, overrides, seed=seed, mode=mode, style=style)
            print(path)
    _json_file(out / "surfaces.json", stats)


def _write_stone(out: Path, role: str, styles, seed: int, pack: Path | None):
    overrides = pick_overrides(pack)
    variant = draw(seed, "solo", role) % 12
    sample = Placement(f"{role}_sample", role, ("", ""), (0, 0, 0), 0,
                       "global", 1000, variant, ())
    out.mkdir(parents=True, exist_ok=True)
    for style in styles:
        scene = Gltf()
        _add_talus(scene, (sample,), overrides, seed, style)
        path = out / f"{role}-{style}.glb"
        scene.write(path)
        print(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("runs/rock"))
    parser.add_argument("--mode", choices=(*MODES, "all"), default="hybrid")
    parser.add_argument("--stone", choices=ROLES, help="export one detached stock model")
    parser.add_argument("--style", choices=(*STYLES, "both"), default="natural")
    parser.add_argument("--seed", type=int, default=23)
    parser.add_argument("--boulders", type=int, default=42)
    parser.add_argument("--fragments", type=int, default=950)
    parser.add_argument("--orientation", choices=("local", "global"), default="local")
    parser.add_argument("--step-mm", type=int, default=490)
    parser.add_argument("--bedding-continuity", type=int, default=0, metavar="PERMILLE")
    parser.add_argument("--pack", type=Path)
    args = parser.parse_args()
    try:
        styles = STYLES if args.style == "both" else (args.style,)
        if args.stone:
            _write_stone(args.out, args.stone, styles, args.seed, args.pack)
        else:
            run(args.out, modes=MODES if args.mode == "all" else (args.mode,), styles=styles,
                seed=args.seed, boulders=args.boulders, fragments=args.fragments,
                orientation=args.orientation, step_mm=args.step_mm, pack=args.pack,
                bedding_continuity=args.bedding_continuity)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"rock: {error}\n")


if __name__ == "__main__":
    main()
