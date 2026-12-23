"""The gate fig. Draw the scaffold in metres, +Y up. Export Craft parts in millimetres."""

import argparse
import sys
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, tree
from shapes import Part

PAINT = {
    "bark": ("A48467", 0, 0.94, "turned"),
    "ridge": ("CDAC81", 0, 0.92, "turned"),
    "root": ("95725A", 0, 0.96, "turned"),
    "fibre": ("C89C64", 0, 0.86, "turned"),
    "crease": ("866049", 0, 0.91, "turned"),
    "strand": ("CC8548", 0, 0.90, "turned"),
    "lichen": ("8B854D", 0, 0.86, "turned"),
    "sprig": ("7E833B", 0, 0.91, None),
    "deep": ("164943", 0, 0.85, None),
    "green": ("427C45", 0, 0.82, None),
    "fern": ("7FA945", 0, 0.76, None),
    "lime": ("BED358", 0, 0.73, None),
    "fig": ("C44239", 0, 0.6, None),
    "gold": ("F69F2E", 0, 0.57, None),
    "bud": ("F29045", 0, 0.70, None),
}
UP = np.array([0.0, 1.0, 0.0])


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def curve(stations, steps):
    """Interpolate the centres and radii together, keeping each original station."""
    if steps == 1:
        return np.asarray(stations)
    controls = np.array([stations[0], *stations, stations[-1]])
    a, b, c, d = (controls[i : i + len(stations) - 1] for i in range(4))
    t = np.arange(steps)[None, :, None] / steps
    samples = b[:, None] + 0.5 * t * (
        (c - a)[:, None] + t * ((2 * a - 5 * b + 4 * c - d)[:, None] + t * (3 * (b - c) + d - a)[:, None])
    )
    return np.vstack((samples.reshape(-1, 4), stations[-1]))


def wood(name, path, sides=12, ribs=3, finish="bark", steps=3):
    """Carry the same ridges around each bend, closing both ends."""
    stations = curve(path, steps)
    centres = stations[:, :3]
    tangent = unit(np.gradient(centres, axis=0))
    if centres[0, 1] == 0:
        tangent[0] = UP
    if centres[-1, 1] == 0:
        tangent[-1] = -UP
    # Ease the cut planes across the elbow to avoid folding the inner bark.
    for _ in range(steps * 2):
        tangent[1:-1] = unit(tangent[:-2] + 2 * tangent[1:-1] + tangent[2:])
    side = np.zeros_like(centres)
    normal = np.eye(3)[np.argmin(abs(tangent[0]))]
    for i, axis in enumerate(tangent):
        normal = unit(normal - normal.dot(axis) * axis)
        side[i] = normal
    other = np.cross(tangent, side)
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(centres, axis=0), axis=1))]
    t = length[:, None] / length[-1]
    angle = np.arange(sides)[None, :] * tau / sides
    sweep = angle + 0.63 * t
    radius = stations[:, 3, None]
    if ribs:
        radius = radius * (
            1
            + 0.158 * np.cos(ribs * sweep)
            + 0.064 * np.sin((ribs - 1) * angle + 5 * t)
            + 0.051 * np.sin(3 * angle + 8 * t)
            + 0.035 * np.cos(11 * angle + 5 * t)
        )
    spokes = side[:, None] * np.cos(angle)[:, :, None] + other[:, None] * np.sin(angle)[:, :, None]
    surface = centres[:, None] + spokes * radius[:, :, None]
    across = np.roll(surface, -1, axis=1) - np.roll(surface, 1, axis=1)
    normals = unit(np.cross(across, np.gradient(surface, axis=0)))
    # Blend toward radial normals where the bark rolls sharply into a buttress.
    normals = unit(normals + spokes * 0.55)
    vertices = surface.reshape(-1, 3)
    normals = normals.reshape(-1, 3)
    uv = np.stack(np.broadcast_arrays(angle / tau, length[:, None] / 1.6), axis=2).reshape(-1, 2)
    k = np.arange(len(vertices) - sides)
    j = np.where((k + 1) % sides == 0, k + 1 - sides, k + 1)
    faces = np.vstack((np.c_[k, j, j + sides], np.c_[k, j + sides, k + sides]))
    # Separate the cut ends from the bark at the foot and graft.
    for ring, direction in [(0, -1), (-1, 1)]:
        base = len(vertices)
        vertices = np.vstack((vertices, surface[ring], centres[ring]))
        normals = np.vstack((normals, np.tile(tangent[ring] * direction, (sides + 1, 1))))
        uv = np.vstack((uv, np.c_[np.cos(angle[0]), np.sin(angle[0])], (0, 0)))
        a = np.arange(sides)
        faces = np.vstack((faces, base + np.c_[a, (a + direction) % sides, np.full(sides, sides)]))
    shaft = Part(name, finish, vertices * 1000, normals, uv, faces, (0, 0, 0))
    if sides < 15:
        return shaft

    # Short raised lips follow the actual flutes, tapering back into the wood.
    ridges = [shaft]
    rng = Random(name)
    for k in range(0, sides, 3):
        first = rng.randrange(1, len(surface) // 2)
        last = rng.randrange(len(surface) // 2 + 1, len(surface))
        if last - first < 4:
            continue
        trace = []
        for i in range(first, last + 1):
            width = min(0.033, stations[i, 3] * 0.117)
            width *= 0.22 + 0.78 * sin(pi * (i - first) / (last - first))
            edge = surface[i, k]
            center = edge + 0.25 * width * (centres[i] - edge) / stations[i, 3]
            trace.append((*center, width))
        ridges.append(wood("lip", trace, 5, 0, finish, 1))
    return combine(name, finish, ridges)


def combine(name, finish, pieces):
    # Resolve child offsets in the spray's local frame before carrying the spray.
    offset = 0
    faces = []
    for p in pieces:
        faces.append(p.faces + offset)
        offset += len(p.points)
    return Part(
        name,
        finish,
        np.vstack([p.points + p.at for p in pieces]),
        np.vstack([p.normals for p in pieces]),
        np.vstack([p.uv for p in pieces]),
        np.vstack(faces),
        (0, 0, 0),
    )


def carried(parts, x_mm):
    """Move a group on the X axis, keeping each attachment's own offset."""
    for part in parts:
        yield part.translated((x_mm, 0, 0))


def roots(name, foot, radius, height, count, seed, *, east=False):
    """Winding roots fuse into a column, then diverge again at ground level."""
    rng = Random(seed)
    for i in range(count):
        angle = tau * i / count + rng.uniform(-0.22, 0.22)
        distance = radius * rng.uniform(1.75, 3.19)
        if east and cos(angle) < -0.64:
            distance = min(distance, 1.22)
        if cos(angle) > 0.64:
            distance = min(distance, 1.89)
        twist = rng.uniform(0.45, 2.46)
        root_radius = radius * rng.uniform(0.12, 0.29)
        path = []
        for y, spread, size in [
            (0, distance, 0.25),
            (0.04, distance * 0.94, 0.39),
            (0.1, distance * 0.74, 0.70),
            (0.24, 1.05 * radius, 1.03),
            (0.44, 0.80 * radius, 1),
            (0.63, 0.76 * radius, 0.91),
            (0.84, 0.71 * radius, 0.68),
            (1, 0.38 * radius, 0.28),
        ]:
            phase = angle + y * twist + 0.18 * sin(y * 9 + i)
            x, z = spread * cos(phase), spread * sin(phase)
            # The two outer columns have contrasting lean and growth habits.
            lean = sin(pi * y) * ((-0.34 if east else 0.16) + 0.22 * sin(i + 6 * y))
            path.append((foot + x + lean, y * height, z + 0.13 * sin(i + 7 * y), root_radius * size))
        colour = ("root", "ridge", "bark", "bark")[i % 4]
        yield wood(f"{name}.root{i}", path, 15, 3, colour)
        # Sister roots trace the outer edge of each buttress.
        for k in [-1, 1]:
            trail = []
            for j, (x, y, z, r) in enumerate(path):
                turn = angle + 0.31 * j + k * 0.55
                trail.append((x + r * cos(turn), y, z + r * sin(turn), r * (0.32 + 0.10 * cos(j + k))))
            yield wood(f"{name}.root{i}.vein{k}", trail, 7, 0, "crease" if k == -1 else "lichen", 2)


def curtain(name, start, end, count, depth, seed, *, spreading=False):
    """On a stretching bough each strand follows its own attachment along X."""
    rng = Random(seed)
    for n in range(count):
        u = rng.random()
        x, y, z = np.array(start) + (np.array(end) - start) * u
        origin = x if spreading else 0
        drop = depth * rng.uniform(0.28, 1.0) * (0.82 + 0.18 * cos(4 * pi * u))
        size = rng.uniform(0.022, 0.060)
        path = []
        for i in range(7):
            t = i / 6
            path.append(
                (
                    x - origin + 0.13 * sin(6 * t + n) * min(1, t * 3) + 0.18 * t * cos(n),
                    y - drop * t,
                    z + (0.11 * sin(n) + 0.05 * sin(t * 6 + n)) * min(1, t * 3),
                    size * (1 - 0.91 * t),
                )
            )
        strands = [wood(f"{name}.cord{n}", path, 7, 0, "fibre" if n % 2 else "root", 2)]
        if n % 3 == 0:
            trail = [
                (x + 0.064 * sin(j * 2.5), y, z + 0.06 * cos(j * 2.5), r * 0.62)
                for j, (x, y, z, r) in enumerate(path)
            ]
            strands.append(wood(f"{name}.trace{n}", trail, 5, 0, "strand", 2))
        yield from carried(strands, origin * 1000)


def pendant(name, path):
    """Carry a band of bark around a fork with finer strands at the edges."""
    yield wood(name + ".fold", path, 16, 4, "bark", 4)
    for j in range(5):
        strand = []
        for i, (x, y, z, r) in enumerate(path):
            a = i * 1.85 + j * tau / 5
            strand.append((x + r * 0.84 * cos(a), y, z + r * sin(a), r * (0.27 + 0.13 * sin(j + i))))
        yield wood(f"{name}.fold{j}", strand, 8, 0, ("root", "ridge", "crease", "lichen", "bark")[j])


def rosette(name, start, size, seed):
    """A fan of epiphytic leaves takes root in a fork."""
    rng = Random(seed)
    greens = {"fern": [], "green": [], "lime": []}
    for i in range(31):
        a = 2.40 * i
        length = size * rng.uniform(0.6, 1.2)
        angle = 1.3 - i * 0.057
        direction = unit(np.array((cos(a) * cos(angle), sin(angle), sin(a) * cos(angle))))
        greens[("fern", "green", "lime")[i % 3]].append(
            (start, direction, length, rng.uniform(-0.52, 0.52))
        )
    for colour, group in greens.items():
        yield blades(f"{name}.{colour}", colour, group, narrow=0.4)


def fruit(name, centre, seed):
    """A ripening cluster on a short stem, tucked under the branch."""
    rng = Random(seed)
    x, y, z = centre
    yield wood(
        name + ".stem",
        [(x, y, z, 0.043), (x, y - 0.22, z + 0.06, 0.03), (x, y - 0.46, z + 0.06, 0.013)],
        8,
        0,
        "sprig",
    )
    for i in range(11):
        a = i * 2.40
        level = y - 0.44 + i * 0.021
        lean = 0.11 * rng.uniform(0.73, 1.25)
        tip = np.array([x + lean * cos(a), level - 0.035, z + 0.06 + lean * sin(a)])
        neck = np.array([x, level, z + 0.06])
        axis = tip - neck
        size = rng.uniform(0.031, 0.063)
        path = [
            (*neck, 0.009),
            (*(neck + axis * 0.57), 0.015),
            (*(tip - axis * 0.19), size * 0.78),
            (*tip, size),
            (*(tip + axis * 0.25), size * 0.75),
            (*(tip + axis * 0.34), size * 0.35),
        ]
        yield wood(f"{name}.fig{i}", path, 9, 0, "gold" if i % 4 == 0 else "fig", 1)


def heart():
    yield wood(
        "trunk",
        [
            (-1.85, 0, 0, 1.16),
            (-1.94, 0.64, 0.03, 0.96),
            (-1.78, 1.76, -0.1, 0.76),
            (-1.92, 2.84, -0.02, 0.8),
            (-1.61, 3.73, 0.04, 0.81),
            (-1.9, 4.89, -0.2, 0.60),
            (-1.62, 5.86, -0.35, 0.46),
            (-1.88, 6.64, -0.19, 0.32),
            (-1.69, 7.6, -0.46, 0.18),
        ],
        64,
        10,
        steps=5,
    )
    yield from roots("heart", -1.85, 1.06, 4.34, 19, 11)
    yield from pendant(
        "trunk",
        [
            (-1.83, 4.9, -0.13, 0.13),
            (-2.05, 4.43, 0.66, 0.17),
            (-1.76, 3.75, 0.91, 0.18),
            (-1.28, 2.9, 0.58, 0.175),
            (-1.24, 2.35, 0.25, 0.15),
            (-1.55, 1.78, 0.73, 0.13),
            (-1.65, 0.75, 1.1, 0.14),
            (-1.49, 0.35, 1.44, 0.089),
            (-1.02, 0, 2.26, 0.016),
        ],
    )
    yield from fruit("gallery.crop", (-0.96, 6.28, 1.32), 11)
    yield from fruit("trunk.crop", (-1.25, 4.14, 0.83), 5)
    yield from fruit("west.crop", (-3.97, 4.47, 1.52), 8)
    yield from rosette("crotch", (-1.85, 4.3, 0.59), 0.93, 32)
    yield from pendant(
        "gallery",
        [
            (-0.93, 6.32, 1.2, 0.055),
            (-1.12, 5.92, 0.83, 0.093),
            (-1.42, 5.44, 0.48, 0.134),
            (-1.51, 4.84, 0.40, 0.15),
            (-1.66, 4.27, 0.83, 0.15),
            (-1.93, 3.51, 0.71, 0.086),
            (-1.91, 2.96, 0.24, 0.05),
        ],
    )
    yield from rosette("saddle", (-1.07, 6.24, 1.1), 0.84, 82)
    yield from curtain("gallery", (-0.96, 6.28, 1.26), (-0.85, 6.63, 2.47), 8, 1.92, 28)
    yield from rosette("heart.toe", (-2.43, 0.38, 1.25), 0.69, 48)
    yield from rosette("west.toe", (-4.77, 0.42, 0.26), 0.74, 66)
    yield from rosette("heart.sprout", (-0.78, 0.32, 0.69), 0.46, 76)
    yield from rosette("hollow", (-1.35, 1.74, 0.51), 0.56, 34)
    yield wood(
        "west.arm",
        [
            (-1.6, 3.73, 0.05, 0.64),
            (-2.74, 3.47, 0.25, 0.52),
            (-3.61, 3.82, 0.42, 0.42),
            (-4.68, 4.04, 0.13, 0.35),
            (-5.93, 4.58, -0.37, 0.21),
            (-6.18, 5.10, -0.44, 0.14),
        ],
        29,
        7,
    )
    yield wood(
        "west.prop",
        [
            (-4.64, 0, 0.04, 0.42),
            (-4.69, 0.65, 0.13, 0.24),
            (-4.59, 1.75, 0.05, 0.22),
            (-4.73, 3.03, 0.12, 0.22),
            (-4.48, 3.94, 0.21, 0.36),
        ],
        24,
        6,
    )
    yield from roots("west", -4.64, 0.35, 3.85, 7, 77)
    yield from pendant(
        "west.arm",
        [
            (-5.48, 4.41, -0.26, 0.076),
            (-4.76, 4.21, 0.37, 0.127),
            (-4.16, 3.82, 0.54, 0.104),
            (-3.48, 3.47, 0.64, 0.11),
            (-2.84, 3.2, 0.58, 0.18),
            (-2.36, 2.65, 0.48, 0.167),
            (-2.09, 1.72, 0.65, 0.145),
            (-2.41, 0.62, 1.04, 0.25),
            (-2.81, 0.32, 1.38, 0.13),
            (-2.82, 0, 2.27, 0.051),
        ],
    )
    yield from rosette("west.nest", (-4.63, 4.18, 0.33), 0.78, 45)
    yield from curtain("west.lace", (-3.97, 4.58, 1.39), (-4.85, 4.94, 2.15), 17, 2.84, 43)
    yield from pendant(
        "west",
        [
            (-3.48, 3.80, 0.36, 0.08),
            (-3.79, 3.2, 0.63, 0.16),
            (-4.08, 2.40, 0.41, 0.10),
            (-4.04, 1.33, 0.23, 0.1),
            (-4.16, 0.61, 0.29, 0.14),
            (-4.5, 0.28, 0.43, 0.11),
            (-4.45, 0, 1.45, 0.035),
        ],
    )
    yield from curtain("west", (-4.7, 4.05, 0.14), (-5.91, 4.57, -0.36), 18, 3.44, 22)
    yield from curtain("heart", (-3.60, 3.82, 0.42), (-2.80, 3.48, 0.25), 13, 2.26, 23)


def arch(span, obstruct):
    spring = (0.26, 4.69, 0.13)
    crest = (span * 0.54, 5.16, -0.28)
    crop_fraction = 0.53
    yield wood(
        "east.arch",
        [
            (-1.65, 3.49, 0, 0.63),
            (-0.87, 4.24, 0.14, 0.59),
            (*spring, 0.5),
            (*crest, 0.41),
            (span - 0.68, 4.77, -0.08, 0.37),
            (span, 4.56, 0, 0.38),
            (span + 0.7, 4.78, 0.13, 0.27),
            (span + 1.4, 5.3, 0.19, 0.13),
        ],
        48,
        7,
        steps=4,
    )
    yield from pendant(
        "east",
        [
            (-1.42, 3.63, 0.55, 0.18),
            (-0.89, 4.10, 0.61, 0.17),
            (0.21, 4.54, 0.63, 0.145),
            (span * crop_fraction, 5.31, 0.08, 0.13),
            (span - 0.44, 4.92, 0.36, 0.15),
            (span - 0.14, 4.35, 0.39, 0.14),
            (span - 0.47, 3.35, 0.28, 0.13),
            (span - 0.31, 2.67, 0.28, 0.12),
            (span - 0.57, 1.56, 0.44, 0.15),
            (span - 0.37, 0.65, 0.31, 0.21),
            (span - 0.85, 0, 0.48, 0.07),
        ],
    )
    yield from pendant(
        "east.brace",
        [
            (span * 0.5, 5.08, -0.23, 0.09),
            (span * 0.65, 4.68, -0.013, 0.137),
            (span - 0.78, 4.37, 0.165, 0.16),
            (span - 0.48, 3.99, 0.22, 0.157),
            (span - 0.33, 3.46, 0.11, 0.144),
            (span - 0.05, 3.1, -0.06, 0.082),
        ],
    )
    yield from carried(prop(), span * 1000)
    yield from rosette("east.brow", (spring[0], 4.99, 0.23), 0.78, 72)
    yield from carried(fruit("east.crop", (0, 5.25, 0.14), 72), span * 1000 * crop_fraction)
    yield from curtain("east.inner", spring, crest, 16, 4 if obstruct else 2.15, 20, spreading=True)


def blades(name, finish, leaves, narrow=1):
    """Cup each leaf along its midrib. The reverse carries its own outward normals."""
    origins, axes, length, roll = map(np.asarray, zip(*leaves))
    left = unit(np.cross(UP, axes))
    face = np.cross(axes, left)
    pitch = roll[:, None]
    across = left * np.cos(pitch) + face * np.sin(pitch)
    top = face * np.cos(pitch) - left * np.sin(pitch)
    outline = np.array(
        [
            (0, 0, 0),
            (0.28, 0.22, 0.14),
            (0.64, 0.21, 0.10),
            (1, 0, -0.13),
            (0.64, -0.21, 0.10),
            (0.28, -0.22, 0.14),
            (0.48, 0, 0.08),
        ]
    )
    u, v, h = outline.T
    v *= narrow
    offsets = axes[:, None] * u[:, None] + across[:, None] * v[:, None] + top[:, None] * h[:, None]
    points = (origins[:, None] + offsets * length[:, None, None]).reshape(-1, 3) * 1000
    normals = unit(
        top[:, None] + axes[:, None] * (u - 0.4)[:, None] - across[:, None] * v[:, None]
    ).reshape(-1, 3)
    uv = np.tile(outline[:, :2], (len(leaves), 1))
    ring = np.arange(6)
    faces = (
        np.c_[(ring + 1) % 6, ring, np.full(6, 6)][None] + np.arange(len(leaves))[:, None, None] * 7
    ).reshape(-1, 3)
    return Part(
        name,
        finish,
        np.vstack((points, points)),
        np.vstack((normals, -normals)),
        np.vstack((uv, uv)),
        np.vstack((faces, faces[:, ::-1] + len(points))),
        (0, 0, 0),
    )


def crown(name, path):
    """Turn successive twigs around each bough. Give the outermost leaves new growth."""
    yield wood(name, path, 24, 5, steps=5)
    rng = Random(name)
    sprays = []
    leaves = {k: [] for k in ("deep", "green", "fern", "lime", "bud")}
    for i in range(7):
        a = i * 2.4 + rng.random()
        start = np.array(path[-1 - i % 3][:3])
        offset = np.array([cos(a) * 1.24, rng.uniform(0.20, 1.34), sin(a) * 1.17])
        joint = start + offset * 0.49 + np.array([0.12 * sin(a), -0.12, 0.09 * cos(a)])
        tip = start + offset
        sprays.append(wood("fork", [(*start, 0.09), (*joint, 0.053), (*tip, 0.024)], 8, 0, steps=2))
        for j in range(6):
            b = (j + rng.random()) * tau / 6
            shoot = tip + np.array([0.68 * cos(b), rng.uniform(-0.4, 0.68), 0.68 * sin(b)])
            sprays.append(wood("shoot", [(*tip, 0.026), (*shoot, 0.015)], 6, 0, steps=1))
            for k in range(4):
                c = (k + rng.random()) * pi / 2
                end = shoot + np.array([0.44 * cos(c), rng.uniform(-0.32, 0.55), 0.44 * sin(c)])
                sprays.append(wood("twig", [(*shoot, 0.012), (*end, 0.004)], 4, 0, steps=1))
                colour = rng.choices(["deep", "green", "fern"], [3, 5, 2])[0]
                for leaf in range(8):
                    t = (leaf + 1) / 8
                    heading = c + leaf * 2.4
                    direction = unit(
                        np.array(
                            [
                                cos(heading) + cos(c) * 0.68,
                                rng.uniform(-0.38, 0.71) + end[1] - shoot[1],
                                sin(heading) + sin(c) * 0.68,
                            ]
                        )
                    )
                    paint = colour
                    if t > 0.71 and rng.random() < 0.5:
                        paint = rng.choices(["green", "fern", "lime", "bud"], [3, 5, 2, 0.32])[0]
                    leaves[paint].append(
                        (
                            shoot + (end - shoot) * t,
                            direction,
                            rng.uniform(0.21, 0.37),
                            rng.uniform(-0.78, 0.78),
                        )
                    )
    yield combine(name + ".sprays", "sprig", sprays)
    for finish, group in leaves.items():
        if group:
            yield blades(f"{name}.{finish}", finish, group)


def canopy(span):
    # Addresses are branch names. Adding one crown leaves its neighbours' seeds alone.
    yield from crown(
        "west.shelf",
        [
            (-5.84, 4.56, -0.36, 0.22),
            (-6.28, 5.22, -0.23, 0.17),
            (-6.36, 5.65, 0.35, 0.12),
            (-6.9, 5.9, 0.58, 0.06),
        ],
    )
    yield from crown(
        "west.fore",
        [
            (-3.6, 3.85, 0.42, 0.31),
            (-3.97, 4.58, 1.39, 0.22),
            (-4.85, 4.94, 2.15, 0.14),
            (-5.0, 5.35, 2.76, 0.07),
        ],
    )
    yield from crown(
        "west.upper",
        [
            (-1.86, 4.78, -0.16, 0.47),
            (-2.78, 5.54, -0.28, 0.38),
            (-3.48, 5.7, -0.14, 0.33),
            (-4.15, 6.95, -0.83, 0.23),
            (-4.99, 7.6, -0.73, 0.17),
            (-5.17, 7.76, -1.55, 0.09),
        ],
    )
    yield from crown(
        "west.front",
        [
            (-1.74, 5.78, -0.36, 0.31),
            (-2.11, 6.5, 0.87, 0.25),
            (-2.82, 7.09, 1.53, 0.22),
            (-3.23, 7.56, 2.56, 0.12),
            (-3.8, 7.32, 3.04, 0.08),
        ],
    )
    yield from crown(
        "west.rear",
        [
            (-2.91, 5.56, -0.26, 0.28),
            (-3.41, 5.92, -1.64, 0.21),
            (-3.27, 6.58, -3.09, 0.16),
            (-3.8, 6.99, -3.85, 0.08),
        ],
    )
    yield from crown(
        "spire",
        [
            (-1.7, 7.53, -0.49, 0.21),
            (-1.25, 8.2, -0.82, 0.18),
            (-1.67, 8.94, -1.41, 0.12),
            (-1.38, 9.15, -1.48, 0.08),
        ],
    )
    yield from crown(
        "tower",
        [
            (-1.61, 5.86, -0.35, 0.35),
            (-0.31, 6.5, -0.57, 0.24),
            (-0.09, 7.76, 0.22, 0.18),
            (0.41, 8.35, 0.36, 0.13),
            (1.2, 8.48, 0.84, 0.08),
        ],
    )
    yield from crown(
        "gallery",
        [
            (-1.64, 5.73, -0.32, 0.28),
            (-1.18, 6.19, 0.55, 0.255),
            (-0.96, 6.28, 1.26, 0.199),
            (-0.85, 6.63, 2.47, 0.15),
            (-0.21, 7.17, 3.23, 0.1),
        ],
    )
    yield from crown(
        "east.rear",
        [
            (0.26, 4.69, 0.13, 0.31),
            (0.63, 5.36, -1.07, 0.23),
            (0.7, 6.45, -2.1, 0.18),
            (span * 0.57, 7.12, -2.98, 0.16),
            (span * 0.68, 7.28, -3.73, 0.09),
        ],
    )
    yield from crown(
        "east.spire",
        [
            (span * 0.54, 5.16, -0.28, 0.32),
            (span * 0.63, 5.92, 0.11, 0.27),
            (span * 0.79, 6.64, 0.11, 0.21),
            (span * 0.85, 7.35, -0.24, 0.14),
            (span, 7.89, -0.47, 0.08),
        ],
    )


def prop():
    """Draw the supporting column and everything it carries at local X = 0."""
    yield wood(
        "east.prop",
        [
            (0, 0, 0, 0.61),
            (0.07, 0.37, -0.07, 0.5),
            (-0.13, 1.20, 0.02, 0.38),
            (0.02, 2.66, 0.03, 0.29),
            (-0.18, 3.61, 0.02, 0.34),
            (0, 4.56, 0, 0.47),
        ],
        32,
        8,
    )
    yield from roots("east", 0, 0.46, 4.56, 11, 60, east=True)
    yield from pendant(
        "east.fork",
        [
            (-0.37, 5.69, 1.34, 0.089),
            (-0.16, 5.3, 1.01, 0.14),
            (0.07, 4.88, 0.44, 0.148),
            (0.19, 4.17, 0.36, 0.184),
            (0.071, 3.53, 0.17, 0.127),
            (-0.17, 2.94, 0.34, 0.104),
            (-0.05, 2.18, 0.12, 0.067),
        ],
    )
    yield from curtain("east.fore", (-0.18, 5.48, 0.98), (-0.7, 6.1, 2.05), 9, 2.13, 36)
    yield from rosette("east.perch", (-0.4, 4.95, 0.24), 0.88, 75)
    yield from fruit("east.harvest", (-0.15, 5.4, 1.07), 79)
    yield from rosette("east.knee", (0.04, 1.14, 0.39), 0.66, 33)
    yield from rosette("east.toe", (-0.41, 0.42, 0.39), 0.65, 30)
    yield from rosette("east.ankle", (0.3, 0.64, 0.26), 0.49, 73)
    yield from curtain("east.tassel", (0.7, 4.78, 0.13), (1.4, 5.3, 0.19), 18, 3.61, 49)
    yield from curtain("east.outer", (0, 4.56, 0), (0.7, 4.78, 0.13), 14, 3.98, 33)
    yield from crown(
        "east.fan",
        [
            (0.61, 4.73, 0.08, 0.24),
            (1.46, 5.32, 0.17, 0.17),
            (1.61, 5.71, -0.41, 0.14),
            (2.18, 5.94, -0.32, 0.07),
        ],
    )
    yield from crown(
        "east.fore",
        [
            (-0.47, 4.76, -0.08, 0.28),
            (-0.18, 5.48, 0.98, 0.22),
            (-0.7, 6.1, 2.05, 0.16),
            (-0.14, 6.36, 2.89, 0.09),
        ],
    )


def inspect(model, receipt, span):
    """Check the exported triangles in millimetres, before writing a pack."""
    parts = dict(geometry(model, receipt))
    foot = parts["east.prop"]
    if min(mesh[:, :, 1].min() for mesh in parts.values()) < -0.01:
        raise ValueError("A root crosses below the ground plane.")
    if abs(foot[:, :, 1].min()) > 0.01:
        raise ValueError("Seat the east prop on the foot plane.")
    branch = tree(parts["east.arch"])
    prop = tree(foot)
    if not branch.overlap(prop) or not branch.overlap(tree(parts["trunk"])):
        raise ValueError("Extend the arch into both the trunk and the prop.")
    # Check the front and back of the graft, in addition to the crossing.
    centre = span * 1000
    for side in (-1, 1):
        start = (centre, 4440, side * 1500)
        ray = (0, 0, -side)
        for surface in (branch, prop):
            hit = surface.ray_cast(start, ray)[0]
            if hit is None or hit.z * side < 120:
                raise ValueError("Rejoin the arch and east prop at the neck.")
    # Keep the intended lane open. Reject even a triangle bound entering it.
    low = np.array([300, 0, -1800])
    high = np.array([centre - 1400, 2200, 1800])
    for key, triangles in parts.items():
        if np.any(np.all((triangles.max(1) >= low) & (triangles.min(1) <= high), axis=1)):
            raise ValueError(f"{key} blocks the passage. Shorten this root or bring it outside the path.")
    print("Passage clear", int(high[0] - low[0]), "mm wide by 2200 mm high")


def draw(folder, edit, obstruct):
    span = 5.7 if edit else 3.7
    parts = [*heart(), *arch(span, obstruct), *canopy(span)]
    mounts = {"origin": (0, 0, 0), "prop": (round(span * 1000), 0, 0)}
    model, receipt = encode(parts, mounts, "close", palette=PAINT)
    inspect(model, receipt, span)
    print(len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", receipt["sha256"])
    write_pack(folder, "banyan", {"close": (model, receipt)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="extend the east arch two metres")
    parser.add_argument("--obstruct", action="store_true", help="demonstrate a root blocking the path")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    draw(args.folder, args.edit, args.obstruct)
