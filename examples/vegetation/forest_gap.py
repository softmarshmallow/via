"""Build a treefall-gap trial with living canopy and the same sapling seed."""

from __future__ import annotations

import argparse
import math
import random
from dataclasses import asdict, dataclass
from itertools import pairwise
from pathlib import Path

import art
import demo
import sky_window
from mesh import Mesh, add, leaf, mix, mul, shade, tube
from vegetation.growth import Box, SkyExposure, tree

SEED = 17
HEIGHT = 4.6
SUN = "180,81"
CAMERA = {
    "id": "understory",
    "eye": (0.0, -7.25, 2.32),
    "target": (0.0, 0.27, 2.62),
    "fov": 52,
}
BARK = (0.21, 0.145, 0.090)
MOSS = (0.17, 0.21, 0.096)
WOOD = (0.42, 0.28, 0.145)
SOILS = ((0.19, 0.124, 0.073), (0.235, 0.173, 0.102), (0.26, 0.191, 0.107))
Vec = tuple[float, float, float]


@dataclass(frozen=True)
class Lobe:
    center: Vec
    radii: Vec


@dataclass(frozen=True)
class Host:
    key: str
    position: tuple[float, float]
    height: float
    width: float
    depth: float
    radius: float
    seed: int
    mirror: int = 1

    def trunk(self):
        x, y = self.position
        return (
            (x, y, ground_height(x, y)),
            (x - self.mirror * self.radius * 0.28, y + 0.09, 1.40),
            (x + self.mirror * self.radius * 0.34, y - 0.18, self.height * 0.48),
            (x + self.mirror * self.radius * 0.11, y + 0.24, self.height * 0.72),
            (x + self.mirror * self.radius * 1.45, y + 0.05, self.height * 0.91),
            (x + self.mirror * self.radius * 1.68, y + 0.30, self.height),
        )

    def crown(self):
        x, y = self.position
        layout = (
            (0.11, 0.00, 0.83, 0.65, 0.65, 0.23),
            (-0.48, -0.08, 0.80, 0.48, 0.59, 0.20),
            (0.54, 0.06, 0.84, 0.52, 0.58, 0.19),
            (-0.12, -0.52, 0.88, 0.58, 0.53, 0.20),
            (0.21, 0.49, 0.90, 0.56, 0.58, 0.20),
            (-0.22, 0.26, 1.00, 0.44, 0.43, 0.17),
        )
        return tuple(
            Lobe(
                (
                    x + self.mirror * self.width * dx,
                    y + self.depth * dy,
                    self.height * dz,
                ),
                (self.width * rx, self.depth * ry, self.height * rz),
            )
            for dx, dy, dz, rx, ry, rz in layout
        )


STANDING = (
    Host("near_left", (-5.4, -4.7), 11.7, 4.3, 3.5, 0.43, 79),
    Host("near_right", (5.1, -5.3), 11.4, 4.0, 3.8, 0.52, 29, -1),
    Host("back_center", (-1.98, 4.43), 10.0, 3.4, 3.5, 0.38, 70),
    Host("back_center_right", (2.95, 8.70), 12.4, 4.0, 4.0, 0.40, 53, -1),
)
SIDES = {
    "left": Host("gap_host_left", (-3.45, 0.28), 8.65, 4.70, 6.40, 0.40, 27, -1),
    "right": Host("gap_host_right", (3.45, 0.28), 8.65, 4.70, 6.40, 0.40, 27),
}
BACKDROP = (
    Host("far_left", (-10.2, 4.2), 11.5, 3.7, 3.7, 0.43, 60),
    Host("far_center_left", (-5.9, 10.1), 12.2, 3.65, 3.5, 0.34, 55, -1),
    Host("far_right", (10.6, 4.8), 12.0, 3.6, 3.8, 0.44, 45, -1),
    Host("far_center_right", (6.3, 10.6), 12.6, 3.8, 3.5, 0.40, 46),
    Host("deep_left", (-13.6, 11.5), 13.3, 3.9, 3.8, 0.43, 71),
    Host("deep_center", (-2.9, 15.1), 13.5, 3.95, 4.0, 0.42, 27),
    Host("deep_right", (12.7, 12.7), 13.7, 4.0, 4.1, 0.40, 68),
    Host("deep_center_right", (3.4, 19.4), 12.9, 4.5, 4.2, 0.40, 28, -1),
    Host("edge_left", (-20, 7.4), 14.7, 4.7, 4.8, 0.60, 30),
    Host("edge_right", (19, 8.4), 14.5, 4.7, 4.8, 0.59, 81, -1),
)


def ground_height(x, y):
    d = math.hypot(x, y)
    t = min(1.0, (d / 6.0) ** 2)
    bank = max(0.0, min(1.0, (y - 5.9) / 14.5))
    flank = max(0.0, min(1.0, (abs(x) - 8.9) / 12.0))
    return t * (
        -0.055
        + 0.12 * math.sin(x * 0.67 + y * 0.39) * math.sin(y * 0.46)
        + 0.13 * math.sin(y * 0.18 - 0.4)
        + bank * (1.4 + 0.5 * math.sin(x * 0.28))
        + flank * (0.33 + 0.41 * math.cos(y * 0.31))
    )


def screening_shrubs():
    rng = random.Random("regrowth")
    lobes = []
    for row, y in enumerate((7.5, 11.4, 16.0, 22.4, 28.0)):
        gap = 2.65 if row == 0 else 2.44
        for index in range(-11, 12):
            x = (index + 0.4 * (row % 2)) * gap + rng.uniform(-0.64, 0.65)
            dy = y + rng.uniform(-0.93, 0.93)
            tall = rng.uniform(0.70, 1.46) + 0.12 * row
            if row < 2 and abs(x) < 4.5:
                tall += rng.uniform(0.20, 0.65)
            center = (x, dy, ground_height(x, dy) + tall * rng.uniform(1.28, 1.63))
            lobes.append(
                Lobe(center, (rng.uniform(0.98, 1.78), rng.uniform(0.73, 1.35), tall))
            )
    return tuple(lobes)


SCRUB = screening_shrubs()


def scrub_boxes():
    return [
        Box(
            f"thicket_{i}",
            add(lobe.center, mul(lobe.radii, -0.47)),
            add(lobe.center, mul(lobe.radii, 0.47)),
        )
        for i, lobe in enumerate(SCRUB)
    ]


def crown_boxes(host):
    """Inscribed boxes approximate the opaque interiors of the drawn lobes."""
    bounds = []
    for index, lobe in enumerate(host.crown()):
        cx, cy, cz = lobe.center
        rx, ry, rz = lobe.radii
        for band, (lo, hi, shoulder) in enumerate(
            (
                (-0.9, -0.52, 0.23),
                (-0.52, 0.52, 0.55),
                (0.52, 0.9, 0.23),
            )
        ):
            dx, dy = rx * shoulder, ry * shoulder
            bounds.append(
                Box(
                    f"{host.key}_lobe{index}_band{band}",
                    (cx - dx, cy - dy, cz + lo * rz),
                    (cx + dx, cy + dy, cz + hi * rz),
                )
            )
    return bounds


def bounds_for_branch(key, points, radii):
    return [
        Box(
            f"{key}_{index}",
            tuple(min(a, b) - r for a, b in zip(start, end)),
            tuple(max(a, b) + r for a, b in zip(start, end)),
        )
        for index, ((start, end), r) in enumerate(zip(pairwise(points), radii))
    ]


def fall_shape(host):
    side = host.mirror
    x, y = host.position
    return tuple(
        (x + side * dx, y + dy, ground_height(x + side * dx, y + dy) + dz)
        for dx, dy, dz in (
            (0.05, -0.10, 0.73),
            (1.08, 0.51, 0.64),
            (2.10, 1.23, 0.45),
            (2.97, 2.21, 0.32),
            (3.85, 3.05, 0.48),
            (4.52, 3.91, 0.43),
        )
    )


def standing_for(gap):
    candidates = tuple(host for side, host in SIDES.items() if side != gap)
    return (*STANDING, *BACKDROP, *candidates)


def obstacles_for(gap):
    obstacles = scrub_boxes()
    for host in standing_for(gap):
        obstacles.extend(crown_boxes(host))
        obstacles.extend(
            bounds_for_branch(host.key + "_bole", host.trunk(), (host.radius,) * 5)
        )
    if gap is None:
        return tuple(obstacles)
    fallen = SIDES[gap]
    root, *_ = fall_shape(fallen)
    x, y, _ = root
    obstacles.extend(
        bounds_for_branch(
            "fallen_bole", fall_shape(fallen), (0.42, 0.34, 0.27, 0.21, 0.13)
        )
    )
    obstacles.append(
        Box("root_plate", (x - 0.65, y - 0.75, 0.0), (x + 0.65, y + 0.75, 1.62))
    )
    return tuple(obstacles)


def crown_point(lobe, latitude, longitude):
    x = math.cos(latitude) * math.cos(longitude)
    y = math.cos(latitude) * math.sin(longitude)
    z = math.sin(latitude)
    wave = 1.0 + 0.038 * math.sin(longitude * 7.0 + latitude * 10.3)
    return add(lobe.center, tuple(wave * a * b for a, b in zip(lobe.radii, (x, y, z))))


def canopy(mesh, lobe, rng, *, dense=True):
    """Facet a dense crown interior and cover it in individual leaf sprays."""
    n, bands = (27, 16) if dense else (11, 7)
    rings = [
        [
            crown_point(lobe, math.pi * (row / bands - 0.5), math.tau * i / n)
            for i in range(n)
        ]
        for row in range(bands + 1)
    ]
    tint = rng.uniform(-0.095, 0.10)
    for row, (bottom, top) in enumerate(pairwise(rings)):
        for i in range(n):
            j = (i + 1) % n
            color = art.canopy_color(
                0.38 + 0.33 * row / bands + tint + rng.uniform(-0.13, 0.13)
            )
            mesh.face((bottom[i], bottom[j], top[j]), shade(color, 0.84))
            mesh.face((bottom[i], top[j], top[i]), shade(color, 0.94))
    for _ in range(425 if dense else 57):
        latitude = math.asin(rng.uniform(-1.0, 1.0))
        yaw = rng.uniform(0, math.tau)
        root = crown_point(lobe, latitude, yaw)
        growth = rng.uniform(0.22, 0.64) if dense else rng.uniform(0.095, 0.27)
        for fan in range(3 if dense else 2):
            angle = yaw + fan * 1.26 + rng.uniform(-0.19, 0.19)
            sway = (math.cos(angle), math.sin(angle), rng.uniform(-0.91, 0.64))
            tip = add(root, mul(sway, growth * rng.uniform(0.65, 1.35)))
            blade = (-sway[1], sway[0], rng.uniform(-0.4, 0.4))
            tone = art.canopy_color(
                0.51 + tint + 0.21 * math.sin(latitude) + rng.uniform(-0.20, 0.2)
            )
            leaf(mesh, root, tip, growth * rng.uniform(0.21, 0.32), blade, tone)


def root_flare(mesh, start, radius, rng):
    x, y, z = start
    for i in range(6):
        angle = i * math.tau / 6 + rng.uniform(-0.25, 0.25)
        run = rng.uniform(2.0, 3.5) * radius
        dx, dy = math.cos(angle) * run, math.sin(angle) * run
        p = (x + dx, y + dy, ground_height(x + dx, y + dy) + 0.016)
        origin = add(start, (dx * 0.055, dy * 0.055, radius * rng.uniform(0.52, 1.01)))
        joint = add(mix(origin, p, 0.56), (0.0, 0.0, -z * 0.17))
        tube(mesh, (origin, joint, p), (radius * 0.43, radius * 0.24, 0.013), BARK, 7)


def mature(mesh, host):
    rng = random.Random(host.seed)
    points = host.trunk()
    mesh.feature = host.key + ".bole"
    art.specimen_wood(
        mesh, points, mul((1.18, 0.83, 0.68, 0.50, 0.25, 0.012), host.radius), rng, 12
    )
    root_flare(mesh, points[0], host.radius, rng)
    mesh.feature = host.key + ".crown"
    for index, lobe in enumerate(host.crown()):
        joint = points[2 if index % 3 else 3]
        end = add(lobe.center, (0, 0, -0.19))
        mid = add(mix(joint, end, 0.53), (0, 0, -0.35))
        tube(mesh, (joint, mid, end), mul((0.43, 0.21, 0.04), host.radius), BARK, 7)
        canopy(mesh, lobe, rng)


def fallen(mesh, host):
    """An uprooted bole, soil plate, and broken scaffolding left by the fall."""
    rng = random.Random(host.seed + 8)
    points = fall_shape(host)
    side = host.mirror
    mesh.feature = "treefall.bole"
    tube(mesh, points, (0.39, 0.32, 0.25, 0.18, 0.12, 0.066), BARK, 13)
    root = points[0]
    plate_center = add(root, (0, 0, 0.19))
    near, far = [], []
    for index in range(22):
        angle = math.tau * index / 22
        size = rng.uniform(0.61, 1.02)
        rim = (
            rng.uniform(-0.19, 0.23),
            math.cos(angle) * 0.79 * size,
            math.sin(angle) * 0.91 * size,
        )
        near.append(add(plate_center, add(rim, (side * -0.17, 0, 0))))
        far.append(add(plate_center, add(rim, (side * 0.24, 0, 0))))
    mesh.feature = "treefall.upturned_roots"
    soil = (0.26, 0.165, 0.093)
    for index in range(len(near)):
        j = (index + 1) % len(near)
        shell = (near[index], near[j], far[j], far[index])
        mesh.face(
            shell if side == 1 else shell[::-1], shade(soil, rng.uniform(0.63, 1.20))
        )
        for ring, facing in ((near, -side), (far, side)):
            middle = add(plate_center, (0.33 * facing, 0, 0))
            triangle = (middle, ring[index], ring[j])
            mesh.face(
                triangle if facing == 1 else triangle[::-1],
                shade(soil, rng.uniform(0.67, 1.25)),
            )
        if index % 2 == 0:
            for face in (near, far):
                a = add(
                    mix(root, face[index], 0.20),
                    (side * (0.23 if face is far else -0.23), 0, 0),
                )
                b = add(face[index], (side * (0.08 if face is far else -0.08), 0, 0))
                reach = rng.uniform(0.07, 0.36)
                c = add(
                    mix(b, plate_center, -reach),
                    (
                        side * rng.uniform(-0.09, 0.15),
                        rng.uniform(-0.24, 0.26),
                        rng.uniform(-0.20, 0.20),
                    ),
                )
                root_color = shade(WOOD, rng.uniform(0.51, 0.84))
                tube(mesh, (a, b, c), (0.065, 0.035, 0.006), root_color, 6)
                fork = add(
                    mix(b, c, 0.42), (side * reach * 0.4, -reach * 0.7, -reach * 0.30)
                )
                tube(
                    mesh,
                    (mix(a, b, 0.73), b, fork),
                    (0.025, 0.018, 0.004),
                    root_color,
                    5,
                )
    mesh.feature = "treefall.broken_limbs"
    for index, (start, dy, dz, dx) in enumerate(
        (
            (points[2], -1.25, 0.46, 0.25),
            (points[3], 0.88, 1.02, 0.71),
            (points[4], -0.91, 0.19, 0.83),
            (points[4], 0.37, 0.64, 1.26),
        )
    ):
        end = add(start, (side * dx, dy, dz))
        elbow = add(mix(start, end, 0.63), (0, 0, 0.075))
        tube(mesh, (start, elbow, end), (0.118, 0.078, 0.027), BARK, 8)
        tip = add(end, (side * 0.12, dy * 0.05, 0.10 + index * 0.01))
        tube(mesh, (end, tip), (0.024, 0.005), WOOD, 5)
    mesh.feature = "treefall.moss"
    for _ in range(114):
        index = rng.randrange(len(points) - 1)
        p = mix(points[index], points[index + 1], rng.random())
        p = add(p, (0, rng.uniform(-0.09, 0.09), 0.415 - index * 0.075))
        end = add(p, (side * rng.uniform(0.04, 0.18), rng.uniform(-0.12, 0.12), 0.018))
        leaf(
            mesh,
            p,
            end,
            rng.uniform(0.022, 0.054),
            (0, 1, 0),
            shade(MOSS, rng.uniform(0.82, 1.24)),
        )


def forest_floor(mesh):
    rng = random.Random(130)
    mesh.feature = "forest_floor"
    step = 0.7
    width, depth = 78, 68
    rows = []
    for iy in range(depth):
        row = []
        for ix in range(width):
            x = (ix - width / 2) * step + rng.uniform(-0.20, 0.20)
            y = iy * step - 16 + rng.uniform(-0.20, 0.20)
            row.append((x, y, ground_height(x, y)))
        rows.append(row)
    for front, back in pairwise(rows):
        for i in range(width - 1):
            for tri in (
                (front[i], front[i + 1], back[i + 1]),
                (front[i], back[i + 1], back[i]),
            ):
                x, y, _ = tri[0]
                fleck = 0.5 + 0.5 * math.cos(x * 1.55 + math.sin(y * 1.08)) * math.cos(
                    y * 1.7
                )
                color = mix(SOILS[0], SOILS[1], fleck)
                if math.hypot(x, y) > 0.95:
                    green = 0.5 + 0.5 * math.sin(
                        x * 0.56 + math.cos(y * 0.73)
                    ) * math.sin(y * 0.66)
                    color = mix(color, MOSS, 0.66 * green * green)
                mesh.face(tri, shade(color, rng.uniform(0.83, 1.20)))

    mesh.feature = "forest_litter"
    for _ in range(3000):
        x, y = rng.uniform(-24, 24), rng.uniform(-11, 25)
        h = ground_height(x, y)
        a = (x, y, h + rng.uniform(0.018, 0.052))
        yaw = rng.uniform(0, math.tau)
        size = rng.uniform(0.055, 0.23)
        b = add(a, (size * math.cos(yaw), size * math.sin(yaw), 0.013))
        color = shade(
            rng.choice((SOILS[1], SOILS[2], WOOD, MOSS)), rng.uniform(0.79, 1.16)
        )
        leaf(
            mesh,
            a,
            b,
            size * 0.27,
            (-math.sin(yaw), math.cos(yaw), 0),
            color,
            fold=0.014,
        )


def understory(mesh):
    rng = random.Random(42)
    mesh.feature = "forest_ferns"
    positions = [
        (-2.85, -3.23, 0.94),
        (2.90, -3.74, 0.98),
        (-4.2, -2.2, 0.52),
        (3.25, -1.42, 0.67),
        (1.85, 1.25, 0.58),
        (-3.02, 1.85, 0.61),
        (-1.8, -1.08, 0.41),
        (2.8, 2.1, 0.45),
    ]
    for _ in range(156):
        x, y = rng.uniform(-20, 20), rng.uniform(-8, 25)
        if math.hypot(x, y) < 2.25:
            continue
        positions.append((x, y, rng.uniform(0.28, 1.04)))
    for x, y, size in positions:
        base = (x, y, ground_height(x, y) + 0.015)
        for _ in range(rng.randint(5, 9)):
            art.fern_frond(mesh, base, size * rng.uniform(0.4, 1.0), rng)
    mesh.feature = "forest_wood_sorrel"
    for _ in range(790):
        x, y = rng.uniform(-19, 19), rng.uniform(-11, 25)
        if math.hypot(x, y) < 1.12:
            continue
        p = (x, y, ground_height(x, y) + 0.027)
        for _ in range(rng.randint(2, 5)):
            art.grass_blade(mesh, p, rng.uniform(0.1, 0.26), rng)


def layout_mesh(folder, gap, fixed_file=None):
    if fixed_file is None:
        fixed = Mesh()
        forest_floor(fixed)
        understory(fixed)
        fixed.feature = "forest_thicket"
        rng = random.Random(77)
        for lobe in SCRUB:
            x, y, _ = lobe.center
            reach = lobe.radii[2]
            root = (x, y, ground_height(x, y))
            for _ in range(3):
                tipped = add(
                    lobe.center,
                    (rng.uniform(-0.57, 0.57), rng.uniform(-0.28, 0.28), -reach * 0.40),
                )
                tube(
                    fixed,
                    (root, mix(root, tipped, 0.55), tipped),
                    (0.045, 0.029, 0.005),
                    BARK,
                    5,
                )
            canopy(fixed, lobe, rng, dense=False)
        for host in (*STANDING, *BACKDROP):
            mature(fixed, host)
        fixed_file = folder / "forest.glb"
        fixed.write(fixed_file)
    else:
        (folder / "forest.glb").hardlink_to(fixed_file)
    mobile = Mesh()
    mature(mobile, SIDES["right" if gap == "left" else "left"])
    fallen(mobile, SIDES[gap])
    mobile.write(folder / "treefall.glb")
    return fixed_file


PACK = """[defaults]
front = "-z"
up = "+y"
pivot = "origin"
solidity = "none"
collision = "none"
sink = -0.31

[material.soil]
colour = [0.18, 0.135, 0.085]

[asset.forest]
file = "forest.glb"

[asset.treefall]
file = "treefall.glb"

[asset.sapling]
file = "sapling.glb"
"""

WORLD = """name = "forest_gap"
extent = [-35, -22, 35, 37]
resolution = 0.5
seed = 17
include = ["review"]
pack = "pack.toml"

[field.height]
role = "surface"
base = "= -0.31"

[field.ground]
role = "material"
type = "weights"

[field.ground.then.soil]
paint = "soil"

[instance.forest]
asset = "forest"
at = [0, 0]
face = 0

[instance.treefall]
asset = "treefall"
at = [0, 0]
face = 0

[instance.sapling]
asset = "sapling"
at = [0, 0]
face = 0
"""

CONTEXT = {
    "id": "canopy",
    "eye": (0.0, -3.65, 1.20),
    "target": (0.0, 0.8, 8.85),
    "fov": 77,
}


class SaplingMesh(sky_window.CrownMesh):
    """Copper foliage separates the focal sapling from the evergreen screen."""

    def add_leaf(self, start, end, width, side, color):
        green = color[1]
        copper = mix((0.28, 0.115, 0.040), (0.68, 0.34, 0.098), min(1.0, green * 3.4))
        mid = mix(start, end, 0.86)
        super().add_leaf(start, mid, width * 0.87, side, copper)


def measure(gap, response, mesh_path=None):
    obstacles = obstacles_for(gap)
    baseline = tree(seed=SEED, height=HEIGHT)
    sky = SkyExposure(obstacles=obstacles, response=response)
    axes = tree(seed=SEED, height=HEIGHT, sky=sky)
    stems = {axis.id: axis.radii for axis in axes}
    tips = {axis.id: axis.points[-1] for axis in axes}
    side_offsets = [
        axis.points[-1][0] - axis.points[0][0]
        for axis in axes
        if axis.parent is not None
    ]
    evidence = {
        "gap": gap,
        "sky_response": response,
        "axes": len(axes),
        "root": axes[0].points[0],
        "tips_m": tips,
        "mean_tip_x_m": math.fsum(point[0] for point in tips.values()) / len(tips),
        "mean_branch_tip_x_from_attachment_m": math.fsum(side_offsets)
        / len(side_offsets),
        "stem_bounds_x_m": [
            min(point[0] for axis in axes for point in axis.points),
            max(point[0] for axis in axes for point in axis.points),
        ],
        "axis_lengths_m": {
            axis.id: math.fsum(math.dist(a, b) for a, b in pairwise(axis.points))
            for axis in axes
        },
        "full_stem_tapers": all(stems.get(axis.id) == axis.radii for axis in baseline),
        "stem_contacts": sky_window.stem_contacts(axes, obstacles),
        "baseline_stem_contacts": sky_window.stem_contacts(baseline, obstacles),
    }
    if mesh_path is not None:
        ground = Box("ground_below_root", (-20, -20, -0.31), (20, 20, -0.02))
        crown = SaplingMesh((ground, *obstacles))
        sky_window.draw_tree(crown, axes)
        crown.write(mesh_path)
        evidence["possible_mesh_contacts"] = sky_window.mesh_contacts(crown)
        evidence["leaves_omitted_for_clearance"] = crown.culled
        evidence["obstacles"] = [asdict(box) for box in obstacles]
    return axes, evidence


def compare(variants):
    left, right = variants["left-gap"], variants["right-gap"]
    left_off, right_off = variants["left-gap-control"], variants["right-gap-control"]
    local_x = "mean_branch_tip_x_from_attachment_m"
    return {
        "right_minus_left_mean_tip_x_m": right["mean_tip_x_m"] - left["mean_tip_x_m"],
        "left_lit_minus_control_mean_tip_x_m": left["mean_tip_x_m"]
        - left_off["mean_tip_x_m"],
        "right_lit_minus_control_mean_tip_x_m": right["mean_tip_x_m"]
        - right_off["mean_tip_x_m"],
        "right_minus_left_branch_tip_x_from_attachment_m": right[local_x]
        - left[local_x],
        "same_axis_ids": all(
            row["tips_m"].keys() == left["tips_m"].keys() for row in variants.values()
        ),
        "root_unchanged": all(row["root"] == left["root"] for row in variants.values()),
        "full_stem_tapers": all(row["full_stem_tapers"] for row in variants.values()),
        "stem_envelopes_clear": all(
            not row["stem_contacts"] for row in variants.values()
        ),
        "rendered_sapling_clear": all(
            not any(row.get("possible_mesh_contacts", {}).values())
            for row in variants.values()
        ),
        "unguided_stems_fit_both_gaps": all(
            not row["baseline_stem_contacts"] for row in variants.values()
        ),
        "collision_only_axes_invariant": left_off["tips_m"] == right_off["tips_m"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New output directory.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--source-only", action="store_true", help="Write GLBs and source TOML only."
    )
    mode.add_argument(
        "--review", action="store_true", help="Capture the fixed native Godot views."
    )
    parser.add_argument(
        "--intact",
        action="store_true",
        help="Measure the site with both candidate hosts standing, without rendering it.",
    )
    args = parser.parse_args(argv)
    output = args.out.resolve()
    output.mkdir(parents=True)
    via = None if args.source_only else demo.executable("VIA_BIN", "via")
    godot = None
    report = {
        "seed": SEED,
        "height_m": HEIGHT,
        "variants": {},
        "cameras": [CAMERA, CONTEXT],
    }
    if args.review:
        godot = demo.executable(
            "GODOT", "godot", ("/Applications/Godot.app/Contents/MacOS/Godot",)
        )
        demo.run_command([godot, "--version"], output / "godot-version.log")
        version = (output / "godot-version.log").read_text(encoding="utf-8").strip()
        pinned = (
            (demo.ROOT / "engines/godot/GODOT_VERSION")
            .read_text(encoding="utf-8")
            .strip()
        )
        if not version.startswith(pinned):
            raise RuntimeError(f"Godot {version} does not match Via's pin ({pinned})")
        report["review"] = {
            "renderer": "Godot Forward+",
            "godot": version,
            "size": demo.SIZE,
            "sun": SUN,
        }
    fixed_file = None
    for gap in SIDES:
        for response in (1.0, 0.0):
            key = f"{gap}-gap" if response else f"{gap}-gap-control"
            folder = output / key
            folder.mkdir()
            fixed_file = layout_mesh(folder, gap, fixed_file)
            _, row = measure(gap, response, folder / "sapling.glb")
            demo.write_text(folder / "pack.toml", PACK)
            demo.write_text(folder / "world.toml", WORLD)
            row["models"] = {
                name: demo.model_metrics(folder / f"{name}.glb")
                for name in ("forest", "treefall", "sapling")
            }
            report["variants"][key] = row
            if via:
                row["build"] = demo.build_variant(folder, via, folder / "logs")
            if godot:
                views = [CAMERA, CONTEXT] if response else [CAMERA]
                row["views"] = demo.capture(
                    folder, godot, views, folder / "logs", sun=SUN
                )
    variants = report["variants"]
    result = compare(variants)
    result["fixed_forest_mesh_invariant"] = (
        len({row["models"]["forest"]["sha256"] for row in variants.values()}) == 1
    )
    result["collision_only_sapling_mesh_invariant"] = (
        variants["left-gap-control"]["models"]["sapling"]["sha256"]
        == variants["right-gap-control"]["models"]["sapling"]["sha256"]
    )
    result["treefall_mesh_matches_control"] = all(
        variants[f"{gap}-gap"]["models"]["treefall"]["sha256"]
        == variants[f"{gap}-gap-control"]["models"]["treefall"]["sha256"]
        for gap in SIDES
    )
    if args.intact:
        _, intact = measure(None, 1.0)
        report["intact_canopy_reference"] = intact
        report["gap_minus_intact"] = {
            gap: {
                "mean_tip_x_m": variants[f"{gap}-gap"]["mean_tip_x_m"]
                - intact["mean_tip_x_m"],
                "mean_branch_tip_x_from_attachment_m": (
                    variants[f"{gap}-gap"]["mean_branch_tip_x_from_attachment_m"]
                    - intact["mean_branch_tip_x_from_attachment_m"]
                ),
            }
            for gap in SIDES
        }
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
