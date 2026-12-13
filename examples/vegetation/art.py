"""Procedural Ruin Garden, authored in Via's metre-based Z-up frame."""

import hashlib
import json
import math
import random
from dataclasses import asdict
from itertools import pairwise
from pathlib import Path

from mesh import Mesh, add, cross, leaf, mix, mul, prism, shade, stone, sub, tube, unit
from vegetation.growth import (
    Box,
    Face,
    Triangle,
    raycast,
    route,
    tree,
    vine,
)

LIMESTONE = (
    (0.27, 0.24, 0.18),
    (0.34, 0.32, 0.25),
    (0.40, 0.37, 0.30),
    (0.30, 0.32, 0.27),
    (0.23, 0.26, 0.23),
    (0.36, 0.30, 0.24),
)
ARCH = ((0.46, 0.40, 0.29), (0.41, 0.36, 0.28), (0.37, 0.33, 0.26), (0.43, 0.38, 0.30))
LEAVES = (
    (0.041, 0.13, 0.058),
    (0.066, 0.20, 0.077),
    (0.11, 0.25, 0.084),
    (0.17, 0.32, 0.097),
    (0.26, 0.39, 0.13),
    (0.37, 0.48, 0.18),
)
GRASS = (
    (0.072, 0.13, 0.052),
    (0.12, 0.21, 0.075),
    (0.17, 0.26, 0.082),
    (0.24, 0.32, 0.105),
)
BARK = (0.115, 0.077, 0.047)
VINE = (0.116, 0.087, 0.059)
WALL_FRONT, WALL_BACK = 1.57, 2.48
ARCH_RADIUS, SPRING = 1.32, 2.87
SILL = 1.10
PANE_FRONT, PANE_BACK = 1.91, 1.936
BENT = (-4.8, -0.5)
CONTROL = (5.2, 2.7)
GRADE_RADIUS = 0.60
MIN_SWEEP_GRADE = 10.0


def height(x, y):
    # A local slope at the bent specimen with an exactly planar control bed.
    dx, dy = x - BENT[0], y - BENT[1]
    hill = (0.53 - math.tan(math.radians(22)) * dx) * math.exp(
        -((dx / 2.7) ** 4 + (dy / 3.1) ** 4)
    )
    swell = 0.085 * math.sin(x * 0.57 + y * 0.32) * math.cos(y * 0.46)
    fade = min(1.0, math.hypot(x - CONTROL[0], y - CONTROL[1]) / 2.7) ** 2
    slope_fade = min(1.0, math.hypot(dx, dy) / 1.4) ** 2
    # Beyond the garden the floor gathers into a horseshoe of wooded banks.
    # The near fixtures and camera stations retain their exact terrain.
    north = max(0, min(1, (y - 6.2) / 10.8))
    flank = max(0, min(1, (abs(x) - 8.4) / 8.0))
    flank *= max(0, min(1, (y + 2.8) / 6.2))
    break_line = 1.22 + 0.38 * math.sin(x * 0.29 + y * 0.15)
    bank = (
        break_line * north * north + (0.92 + 0.22 * math.cos(y * 0.57)) * flank * flank
    )
    return hill + swell * fade * slope_fade + bank


def flat_basal_height(x, y):
    """Flatten just the anchorage for the matched slope review."""
    distance = math.hypot(x - BENT[0], y - BENT[1])
    z = height(x, y)
    t = max(0.0, min(1.0, (distance - 1.24) / 0.69))
    return 0.53 + (z - 0.53) * t * t * (3 - 2 * t) if t < 1 else z


def ground_point(x, y, z=0, *, height_at=height):
    return x, y, height_at(x, y) + z


def path_x(y):
    return 0.95 * math.sin(y * 0.36) - 0.36


def ground(mesh, rng, height_at=height):
    step = 0.38
    rows = []
    for iy in range(49):
        row = []
        for ix in range(65):
            x = -12.16 + ix * step + rng.uniform(-0.13, 0.13)
            y = -9.12 + iy * step + rng.uniform(-0.13, 0.13)
            row.append(ground_point(x, y, height_at=height_at))
        rows.append(row)

    def triangle(a, b, c):
        x, y, _ = mul(add(add(a, b), c), 1 / 3)
        canopy = 0.5 + 0.5 * math.sin(x * 0.53 + y * 0.32) * math.cos(y * 0.69)
        grain = 0.5 + 0.5 * math.sin(x * 2.3 + math.sin(y * 1.8)) * math.cos(y * 2.06)
        width = 0.99 + 0.19 * math.sin(y * 0.73) + 0.09 * math.sin(y * 2.1)
        tread = path_x(y) + 0.16 * math.sin(y * 0.91 + 0.5)
        path = abs(x - tread) / width
        edge = max(0, min(1, (path - 0.63) / 0.74 + (grain - 0.5) * 0.32))
        edge = edge * edge * (3 - 2 * edge)
        loam = mix(
            (0.17, 0.145, 0.093), (0.29, 0.247, 0.163), 0.65 * canopy + 0.35 * grain
        )
        sward = mix(
            (0.052, 0.088, 0.051), (0.126, 0.171, 0.082), 0.79 * canopy + 0.21 * grain
        )
        foot = math.exp(-(((y - 1.34) / 0.76) ** 2)) * min(1, abs(x) / 2)
        sward = mix(sward, (0.086, 0.103, 0.058), foot * 0.56)
        boundary = max(0, min(1, max((abs(x) - 10.5) / 1.6, (abs(y) - 7.8) / 1.2)))
        sward = mix(sward, (0.124, 0.184, 0.081), boundary)
        exposed = math.exp(-(((x - BENT[0]) / 1.66) ** 4 + ((y - BENT[1]) / 1.12) ** 4))
        soil = mix((0.132, 0.103, 0.064), (0.196, 0.151, 0.093), grain)
        sward = mix(sward, soil, exposed * 0.78)
        mesh.face((a, b, c), shade(mix(loam, sward, edge), rng.uniform(0.965, 1.035)))

    for row, next_row in pairwise(rows):
        for i in range(len(row) - 1):
            triangle(row[i], row[i + 1], next_row[i + 1])
            triangle(row[i], next_row[i + 1], next_row[i])

    # Fragments of paving survive in broken groups along the worn tread.
    for center, side, count in [
        (-7.5, 0.15, 7),
        (-5.45, 0.26, 12),
        (-3.2, -0.02, 9),
        (-1.35, -0.32, 11),
        (0.60, 0.03, 8),
        (4.2, 0.12, 10),
        (6.8, 0.30, 8),
    ]:
        for i in range(count):
            y = center + rng.uniform(-0.46, 0.46)
            x = path_x(y) + side + rng.uniform(-0.74, 0.74)
            scale = rng.uniform(0.11, 0.28) if i < 3 else rng.uniform(0.025, 0.105)
            clay = mix(
                (0.185, 0.142, 0.088), rng.choice(LIMESTONE), rng.uniform(0.32, 0.83)
            )
            gravel(mesh, x, y, scale, clay, rng)

    # Dark leaf litter extends from each bank into the soft edge of the path.
    for center, side in [
        (-6.6, 1),
        (-5.7, -1),
        (-3.95, 1),
        (-2.28, -1),
        (-0.95, 1),
        (0.21, -1),
        (3.82, -1),
        (5.1, 1),
    ]:
        for _ in range(25):
            y = rng.gauss(center, 0.34)
            x = path_x(y) + side * rng.uniform(0.67, 1.31)
            extent = rng.uniform(0.023, 0.063)
            color = rng.choice(
                ((0.17, 0.115, 0.052), (0.24, 0.16, 0.079), (0.12, 0.102, 0.071))
            )
            fan = direction(rng)
            end = (x + fan[0] * extent * 2, y + fan[1] * extent * 2)
            leaf(
                mesh,
                ground_point(x, y, 0.025),
                ground_point(*end, 0.023),
                extent * 0.44,
                (-fan[1], fan[0], 0),
                color,
                fold=0.008,
            )


def gravel(mesh, x, y, radius, color, rng):
    count = rng.randint(5, 7)
    turn = rng.random() * math.tau
    xy = [
        (
            math.cos(a) * radius * rng.uniform(0.75, 1.25),
            math.sin(a) * radius * rng.uniform(0.48, 0.84),
        )
        for a in (turn + math.tau * i / count for i in range(count))
    ]
    bottom = [ground_point(x + u, y + v, -0.014) for u, v in xy]
    top = [
        ground_point(x + u * 0.76, y + v * 0.76, radius * rng.uniform(0.12, 0.22))
        for u, v in xy
    ]
    for i, a in enumerate(top):
        j = (i + 1) % count
        mesh.face((bottom[i], bottom[j], top[j], a), shade(color, 0.82))
    mesh.face(top, color)


def masonry(mesh, rng, closed, height_at=height):
    # Mortar core is recessed behind the exposed ashlar courses and has the same void.
    core = (0.117, 0.112, 0.086)
    beds = (-0.16, 0.24, 0.63, 1.10, 1.52, 1.93, 2.36, 2.77, 3.23, 3.61, 4.02)
    for side, cap in [(-1, 4.65), (1, 4.13)]:
        for row, (bottom, top) in enumerate(pairwise(beds)):
            inner = (
                0
                if bottom < SILL - 0.20
                else ARCH_RADIUS + (0 if bottom < SPRING else 0.38)
            )
            if row >= 8 and side == 1:
                cap -= 0.34
            if row >= 8 and side == -1:
                cap -= 0.19
            if row == 9:
                cap -= 0.46
            outer = cap - rng.uniform(0.02, 0.19)
            if inner >= outer:
                continue
            a, b = sorted((side * inner, side * outer))
            if inner == 0:
                a, b = sorted((side * 0.04, side * outer))
            stone(
                mesh,
                (a, WALL_FRONT + 0.11, bottom - 0.013),
                (b, WALL_BACK - 0.065, top + 0.012),
                core,
                rng,
                bevel=0.03,
            )
            x = inner
            while x < outer - 0.09:
                following = min(outer, x + rng.uniform(0.41, 1.09))
                if outer - following < 0.23:
                    following = outer
                left, right = sorted((side * x, side * following))
                front = WALL_FRONT + rng.uniform(-0.065, 0.044)
                color = rng.choice(LIMESTONE)
                if row < 3:
                    color = mix(color, (0.15, 0.16, 0.101), 0.16 * (3 - row))
                if inner == 0:
                    # Bridge the origin of the two sill courses with a single stone.
                    if side < 0 and x == inner and row in (0, 2):
                        right += 0.11
                    if side > 0 and x == inner and row in (0, 2):
                        left += 0.13
                worn_block(
                    mesh,
                    (left + 0.009, front, bottom + 0.018),
                    (right - 0.010, WALL_BACK + rng.uniform(-0.04, 0.07), top - 0.014),
                    color,
                    rng,
                )
                x = following

    # Dressed jambs, sill and wedge-shaped voussoirs give the hole a deep reveal.
    for side in (-1, 1):
        for i in range(5):
            x0, x1 = sorted((side * ARCH_RADIUS, side * (ARCH_RADIUS + 0.44)))
            z = SILL + i * (SPRING - SILL) / 5
            # The inner faces remain aligned with the passage.
            worn_block(
                mesh,
                (x0, WALL_FRONT - 0.055, z + 0.007),
                (x1, WALL_BACK + 0.05, z + 0.337),
                rng.choice(ARCH),
                rng,
                dressed=True,
            )

    stone(
        mesh,
        (-1.72, WALL_FRONT - 0.11, SILL - 0.20),
        (1.72, WALL_BACK + 0.09, SILL),
        ARCH[0],
        rng,
        bevel=0.055,
    )
    for i in range(15):
        a = math.pi * i / 15 + 0.008
        b = math.pi * (i + 1) / 15 - 0.008
        outer = ARCH_RADIUS + 0.44 + (0.10 if i == 7 else rng.uniform(-0.048, 0.054))
        polygon = [
            (radius * math.cos(angle), SPRING + radius * math.sin(angle))
            for radius, angle in [
                (ARCH_RADIUS, a),
                (ARCH_RADIUS, b),
                (outer, b),
                (outer, a),
            ]
        ]
        front = WALL_FRONT - 0.065 - (0.044 if i == 7 else rng.uniform(-0.023, 0.023))
        color = rng.choice(ARCH)
        arch_wedge(mesh, polygon, front, WALL_BACK + 0.06, color, rng)

    # Collapsed wall returns lend the ruin weight and show the depth from either angle.
    for sign in (-1, 1):
        for col in range(5):
            y = 2.40 + col * 0.59
            x = sign * (4.02 - col * 0.04)
            for row in range(5 - col):
                worn_block(
                    mesh,
                    (x - rng.uniform(0.29, 0.41), y, row * 0.39 - 0.09),
                    (
                        x + rng.uniform(0.31, 0.41),
                        y + rng.uniform(0.55, 0.62),
                        row * 0.39 + 0.275,
                    ),
                    rng.choice(LIMESTONE),
                    rng,
                )
        for _ in range(16):
            x = sign * rng.uniform(3.75, 5.55)
            y = rng.uniform(0.80, 1.46)
            if 3.18 < x < 4.78:
                continue
            z = height_at(x, y)
            w, d = rng.uniform(0.07, 0.32), rng.uniform(0.06, 0.25)
            worn_block(
                mesh,
                (x - w, y - d, z - 0.045),
                (x + w, y + d, z + rng.uniform(0.07, 0.28)),
                rng.choice(LIMESTONE),
                rng,
            )
    # Fallen courses form a ledge where moss can spread over separate blocks.
    for low, high, tone in [
        ((3.12, 0.63, -0.06), (4.23, 1.52, 0.27), LIMESTONE[0]),
        ((3.15, 0.65, 0.21), (4.28, 1.47, 0.62), LIMESTONE[1]),
        ((4.24, 0.78, -0.04), (4.83, 1.44, 0.37), LIMESTONE[2]),
    ]:
        worn_block(mesh, low, high, tone, rng)
    if closed:
        window_glazing(mesh)


def worn_block(mesh, low, high, color, rng, *, dressed=False):
    """A chipped arris, recessed shoulders and an uneven split face."""
    x0, y0, z0 = low
    x1, y1, z1 = high
    w, d, h = x1 - x0, y1 - y0, z1 - z0
    chamfer = min(w, d, h) * (0.18 if dressed else rng.uniform(0.23, 0.38))
    cuts = [chamfer * rng.uniform(0.57, 1.38) for _ in range(4)]
    rings = []
    for rise, inset in [(0, 0.48), (chamfer, 0), (h - chamfer, 0), (h, 0.56)]:
        u, v = x0 + chamfer * inset, x1 - chamfer * inset
        s, t = y0 + chamfer * inset, y1 - chamfer * inset
        a, b, c, e = cuts
        xy = [
            (u + a, s),
            (v - b, s),
            (v, s + b),
            (v, t - c),
            (v - c, t),
            (u + e, t),
            (u, t - e),
            (u, s + a),
        ]
        rings.append(
            [
                (
                    x,
                    y + rng.uniform(-0.15, 0.16) * chamfer,
                    z0 + rise + rng.uniform(-0.27, 0.27) * chamfer,
                )
                for x, y in xy
            ]
        )
    for row, (lower, upper) in enumerate(pairwise(rings)):
        for i in range(8):
            j = (i + 1) % 8
            face = (lower[i], lower[j], upper[j], upper[i])
            tone = shade(color, rng.uniform(0.90, 1.08))
            if row == 1 and i == 0:
                x, y, z = mix(
                    mix(face[0], face[1], rng.uniform(0.30, 0.68)),
                    mix(face[3], face[2], rng.uniform(0.30, 0.68)),
                    0.52,
                )
                swell = (x, y - chamfer * rng.uniform(0.17, 0.48), z)
                for a, b in zip(face, face[1:] + face[:1]):
                    mesh.face((swell, a, b), shade(tone, rng.uniform(0.93, 1.04)))
            else:
                mesh.face(face, tone)
    mesh.face(rings[-1], shade(color, 1.08))
    mesh.face(rings[0][::-1], shade(color, 0.78))


def arch_wedge(mesh, polygon, front, back, color, rng):
    center = mul(tuple(map(sum, zip(*polygon))), 0.25)
    outer = [(x, front + 0.044, z) for x, z in polygon]
    arris = [(x, front, z) for x, z in (mix(p, center, 0.12) for p in polygon)]
    rear = [(x, back, z) for x, z in polygon]
    mesh.face(arris[::-1], color)
    mesh.face(rear, shade(color, 0.83))
    for i in range(len(polygon)):
        j = (i + 1) % len(polygon)
        mesh.face(
            (arris[i], arris[j], outer[j], outer[i]),
            shade(color, rng.uniform(0.82, 1.08)),
        )
        mesh.face((outer[i], outer[j], rear[j], rear[i]), shade(color, 0.88))


def window_glazing(mesh):
    mesh.feature = "window-infill"
    mesh.materials["glazing"] = {
        "name": "Weathered blue-green glass",
        "alphaMode": "BLEND",
        "pbrMetallicRoughness": {
            "baseColorFactor": [1.0, 1.0, 1.0, 0.38],
            "metallicFactor": 0,
            "roughnessFactor": 0.24,
        },
    }

    def outline(radius, sill):
        polygon = [(-radius, sill), (-radius, SPRING)]
        polygon.extend(
            (radius * math.cos(a), SPRING + radius * math.sin(a))
            for a in (math.pi * i / 24 for i in range(23, 0, -1))
        )
        polygon.extend([(radius, SPRING), (radius, sill)])
        return polygon

    outer = outline(ARCH_RADIUS, SILL)
    inner = outline(ARCH_RADIUS - 0.047, SILL + 0.047)
    prism(mesh, inner, PANE_FRONT, PANE_BACK, (0.16, 0.52, 0.56), surface="glazing")
    for i in range(len(outer)):
        j = (i + 1) % len(outer)
        polygon = (outer[i], outer[j], inner[j], inner[i])
        prism(mesh, polygon, PANE_FRONT, PANE_BACK, (0.10, 0.17, 0.151))


def wall_receivers(mesh):
    """Index exposed masonry faces for the front and overhead probes."""
    positions, _, _ = mesh.streams["masonry", False]
    fronts, ledges = {}, {}
    for i in range(0, len(positions), 9):
        points = [
            (positions[j], -positions[j + 2], positions[j + 1])
            for j in range(i, i + 9, 3)
        ]
        a, b, c = points
        _, depth, up = cross(sub(b, a), sub(c, a))
        if depth >= -1e-8 and up <= 1e-8:
            continue
        receiver = Triangle(f"ruin.stone-triangle-{i // 9}", a, b, c)
        projections = []
        if depth < -1e-8:
            projections.append((fronts, 2))
        if up > 1e-8:
            projections.append((ledges, 1))
        for index, across in projections:
            lx, lv = (math.floor(min(p[j] for p in points) * 2) for j in (0, across))
            hx, hv = (math.floor(max(p[j] for p in points) * 2) for j in (0, across))
            for column in range(lx, hx + 1):
                for row in range(lv, hv + 1):
                    index.setdefault((column, row), []).append(receiver)
    return fronts, ledges


def moss_mat(mesh, probe, center, radius, rng, contacts, *, relief=0.025):
    """Grow a low uneven sheet with enough bare stone to show the edge."""
    sx, sy = radius
    nx, ny = (max(3, math.ceil(r / 0.028)) for r in radius)
    phase = rng.random() * math.tau
    nodes = {}
    accepted = {}
    for row in range(-ny, ny + 1):
        for col in range(-nx, nx + 1):
            u, v = col / nx, row / ny
            edge = (
                0.85
                + 0.14 * math.sin(v * 11 + u * 3 + phase)
                + 0.095 * math.cos(u * 17 + phase)
            )
            fraction = math.hypot(u, v) / edge
            if fraction > 1:
                continue
            hit = probe(center[0] + u * sx, center[1] + v * sy)
            if hit is None:
                continue
            tips = (
                0.46
                + 0.29 * math.sin(u * 15 + v * 6 + phase)
                + 0.25 * math.cos(v * 19 - u * 8)
            )
            contour = (1 - fraction**2) ** 0.68
            lift = 0.004 + contour * relief * (0.72 + tips * 0.38)
            nodes[col, row] = add(hit.point, mul(hit.normal, lift)), tips, hit
    for row in range(-ny, ny):
        for col in range(-nx, nx):
            corners = (
                nodes.get((col, row)),
                nodes.get((col + 1, row)),
                nodes.get((col + 1, row + 1)),
                nodes.get((col, row + 1)),
            )
            for triangle in (
                (corners[0], corners[1], corners[2]),
                (corners[0], corners[2], corners[3]),
            ):
                if any(node is None for node in triangle):
                    continue
                a, b, c = (node[0] for node in triangle)
                if max(math.dist(a, b), math.dist(b, c), math.dist(c, a)) > 0.13:
                    continue
                tips = sum(node[1] for node in triangle) / 3
                color = mix((0.038, 0.073, 0.022), (0.111, 0.154, 0.041), tips)
                mesh.face(
                    (a, b, c), shade(color, rng.uniform(0.89, 1.11)), foliage=True
                )
                accepted.update(dict.fromkeys(node[2] for node in triangle))
    contacts.extend(asdict(hit) for hit in accepted)
    if relief > 0.045:
        for p, tips, hit in nodes.values():
            if hit not in accepted or rng.random() < 0.11:
                continue
            normal = hit.normal
            axis = (0, 1, 0) if abs(normal[2]) > 0.8 else (0, 0, 1)
            side = unit(cross(normal, axis))
            across = cross(normal, side)
            tone = mix((0.049, 0.089, 0.024), (0.113, 0.161, 0.042), tips)
            turn = rng.random() * math.tau
            for i in range(4):
                a = turn + i * math.tau / 4
                blade = add(mul(side, math.cos(a)), mul(across, math.sin(a)))
                tip = add(
                    p,
                    add(
                        mul(blade, rng.uniform(0.004, 0.018)),
                        mul(normal, rng.uniform(0.005, 0.016)),
                    ),
                )
                fringe = mul(cross(normal, blade), 0.005)
                mesh.face(
                    (add(p, fringe), sub(p, fringe), tip),
                    shade(tone, rng.uniform(0.81, 1.22)),
                    foliage=True,
                )


def moss_cushion(mesh, receivers, center, span, crest, rng, contacts):
    """Probe around a stone's lip to seat a continuous, rounded cushion."""
    columns = {}
    for surface in receivers:
        for (column, _), triangles in surface.items():
            if column not in range(6, 10):
                continue
            for triangle in triangles:
                points = triangle.a, triangle.b, triangle.c
                if (
                    max(p[1] for p in points) <= 1.53
                    and max(p[2] for p in points) <= 0.69
                ):
                    columns.setdefault(column, {})[triangle.id] = triangle
    columns = {
        column: tuple(triangles.values()) for column, triangles in columns.items()
    }
    phase = rng.random() * math.tau
    width, wrap, pitch = span
    supported = {}

    def sample(radius, angle):
        rim = 0.94 + 0.075 * math.sin(angle * 3 + phase) + 0.039 * math.cos(angle * 5)
        x = center[0] + math.cos(angle) * width * radius * rim
        around = pitch + math.sin(angle) * wrap * radius * rim
        outward = (0, math.sin(around), math.cos(around))
        pivot = (x, center[1], center[2])
        hit = raycast(
            add(pivot, mul(outward, 0.66)),
            mul(outward, -1),
            columns.get(math.floor(x * 2), ()),
            0.71,
        )
        if hit is None:
            return None
        tuft = 0.46 + 0.25 * math.sin(x * 24 + around * 7 + phase) * math.sin(
            around * 17
        )
        tuft += 0.16 * math.cos(x * 47 + around * 24)
        knoll = 0.85 + 0.15 * math.sin(x * 23 + around * 8 + phase)
        relief = crest * max(0, 1 - radius**2) ** 0.78 * knoll
        surface = add(hit.point, mul(outward, relief + 0.003))
        return surface, hit, tuft, outward

    def face(*vertices):
        if any(vertex is None for vertex in vertices):
            return
        a, b, c = (vertex[0] for vertex in vertices)
        if max(math.dist(a, b), math.dist(b, c), math.dist(c, a)) > 0.14:
            return
        tint = sum(vertex[2] for vertex in vertices) / 3
        color = mix((0.032, 0.071, 0.024), (0.100, 0.165, 0.043), tint)
        mesh.face((a, b, c), color, foliage=True)
        supported.update(dict.fromkeys(vertex[1] for vertex in vertices))

    sides, rings = 56, 13
    center_vertex = sample(0, 0)
    rows = [
        [sample(i / rings, math.tau * j / sides) for j in range(sides)]
        for i in range(1, rings + 1)
    ]
    for j, first in enumerate(rows[0]):
        face(center_vertex, first, rows[0][(j + 1) % sides])
    for inside, outside in pairwise(rows):
        for i, inner in enumerate(inside):
            j = (i + 1) % sides
            face(inner, outside[i], outside[j])
            face(inner, outside[j], inside[j])
    contacts.extend(asdict(hit) for hit in supported)
    for row in rows:
        for vertex in row:
            if vertex is None:
                continue
            p, hit, tint, outward = vertex
            if hit not in supported or rng.random() > 0.25:
                continue
            across = (rng.uniform(0.0035, 0.007), 0, 0)
            wisps = (rng.uniform(-0.012, 0.012), rng.uniform(-0.009, 0.009), 0)
            tip = add(add(p, wisps), mul(outward, rng.uniform(0.003, 0.009)))
            color = mix((0.055, 0.093, 0.029), (0.122, 0.169, 0.052), tint)
            mesh.face((add(p, across), sub(p, across), tip), color, foliage=True)


def moss_and_ivy(mesh, receivers):
    rng = random.Random(307)
    fronts, ledges = receivers
    west = -4.55
    front = Face(
        "ruin.front",
        (west, WALL_FRONT - 0.058, 0.06),
        (1, 0, 0),
        (0, 0, 1),
        (9.1, 4.11),
    )

    def stone_hit(x, z, ahead=WALL_FRONT - 0.30, reach=0.47):
        cell = math.floor(x * 2), math.floor(z * 2)
        return raycast((x, ahead, z), (0, 1, 0), fronts.get(cell, ()), reach)

    def ledge_hit(x, y, above=4.72):
        cell = math.floor(x * 2), math.floor(y * 2)
        return raycast((x, y, above), (0, 0, -1), ledges.get(cell, ()), 4.75)

    mesh.feature = "wall-moss"
    moss_contacts = []
    for x, z, w, h in [
        (-3.91, 0.24, 0.64, 0.29),
        (-2.91, 0.36, 0.52, 0.22),
        (-3.31, 1.13, 0.64, 0.18),
        (-3.87, 2.03, 0.31, 0.16),
        (-1.56, 0.46, 0.45, 0.15),
        (-0.41, 0.24, 0.43, 0.23),
        (1.44, 0.28, 0.68, 0.23),
        (2.56, 0.34, 0.79, 0.31),
        (3.49, 0.45, 0.57, 0.28),
        (2.46, 0.96, 0.54, 0.13),
        (3.52, 1.55, 0.45, 0.15),
        (3.23, 2.40, 0.36, 0.13),
        (-3.86, 3.53, 0.31, 0.18),
        (3.24, 3.52, 0.42, 0.21),
    ]:
        moss_mat(mesh, stone_hit, (x, z), (w, h), rng, moss_contacts)
    for x, y, w, d in [
        (-3.43, 1.84, 0.46, 0.26),
        (-2.44, 1.97, 0.36, 0.17),
        (-4.04, 2.68, 0.35, 0.34),
        (-4.07, 3.73, 0.27, 0.33),
        (2.58, 1.87, 0.40, 0.28),
        (3.50, 1.83, 0.31, 0.27),
        (4.02, 2.86, 0.34, 0.36),
        (4.10, 3.51, 0.26, 0.38),
    ]:
        moss_mat(mesh, ledge_hit, (x, y), (w, d), rng, moss_contacts)

    def low_front(x, z):
        return stone_hit(x, z, 0.37, 0.49)

    for x, y, w, d, relief in [
        (3.39, 0.87, 0.26, 0.24, 0.091),
        (3.76, 0.90, 0.22, 0.25, 0.072),
        (3.85, 1.22, 0.22, 0.18, 0.067),
        (4.19, 1.14, 0.17, 0.16, 0.055),
        (4.47, 1.01, 0.19, 0.19, 0.063),
    ]:
        moss_mat(mesh, ledge_hit, (x, y), (w, d), rng, moss_contacts, relief=relief)
    for x, z, w, h, relief in [
        (3.40, 0.52, 0.20, 0.18, 0.063),
        (3.81, 0.55, 0.22, 0.13, 0.061),
        (4.46, 0.29, 0.15, 0.10, 0.049),
    ]:
        moss_mat(mesh, low_front, (x, z), (w, h), rng, moss_contacts, relief=relief)
    ledge_rng = random.Random(214)
    for center, span, crest in [
        ((3.58, 0.92, 0.42), (0.42, 1.09, -0.60), 0.145),
        ((3.94, 0.91, 0.44), (0.30, 0.99, -0.47), 0.117),
        ((4.45, 1.01, 0.23), (0.23, 1.04, -0.47), 0.076),
    ]:
        moss_cushion(mesh, receivers, center, span, crest, ledge_rng, moss_contacts)

    mesh.feature = "wall-fern"
    for x, y, z, scale in [
        (-3.82, 1.62, 1.55, 0.26),
        (3.63, 1.65, 1.53, 0.30),
        (4.05, 2.83, 4.72, 0.39),
        (-4.10, 3.31, 4.72, 0.34),
        (4.30, 1.05, 0.43, 0.39),
        (3.12, 1.04, 0.31, 0.24),
    ]:
        hit = ledge_hit(x, y, z)
        if hit is not None:
            for _ in range(5):
                fern_frond(mesh, hit.point, scale * rng.uniform(0.55, 1.15), rng)

    mesh.feature = "wall-ivy"
    attachments = []
    # Runners share the dense shoulder growth and trail into the open stone beds.
    tracks = [
        (
            (-3.82, 0.48),
            (-3.59, 1.17),
            (-3.69, 1.98),
            (-3.43, 2.63),
            (-3.51, 3.49),
            (-3.31, 3.93),
        ),
        (
            (-2.71, 3.91),
            (-3.01, 3.64),
            (-2.90, 3.37),
            (-2.71, 3.09),
            (-2.84, 2.76),
            (-2.73, 2.32),
            (-2.86, 1.71),
        ),
        ((-3.29, 3.94), (-3.39, 3.56), (-3.22, 3.20), (-3.48, 2.78), (-3.43, 2.37)),
        ((-3.69, 3.94), (-3.61, 3.53), (-3.85, 3.18), (-3.76, 2.84), (-4.02, 2.31)),
        ((2.18, 3.94), (2.38, 3.71), (2.26, 3.31), (2.40, 2.89), (2.25, 2.61)),
        (
            (2.43, 3.97),
            (2.62, 3.62),
            (2.55, 3.26),
            (2.78, 2.87),
            (2.67, 2.47),
            (2.82, 2.05),
            (2.68, 1.68),
            (2.75, 1.18),
        ),
        (
            (2.76, 3.97),
            (2.92, 3.66),
            (3.08, 3.35),
            (2.91, 2.99),
            (3.10, 2.72),
            (3.11, 2.30),
            (3.30, 1.96),
            (3.22, 1.61),
        ),
        ((2.87, 3.88), (3.14, 3.64), (3.42, 3.33), (3.32, 2.88), (3.62, 2.49)),
        ((3.05, 3.56), (3.45, 3.48), (3.60, 3.14), (3.74, 2.76)),
    ]
    # On the shoulders, short spreading runners curl the curtain over real caps.
    for left, right in [(-3.75, -2.70), (2.24, 3.26)]:
        for i in range(13):
            x = left + (right - left) * (i + 0.5) / 13 + rng.uniform(-0.04, 0.04)
            for j in range(rng.randrange(2, 5)):
                y = WALL_FRONT + 0.09 + j * rng.uniform(0.035, 0.095)
                hit = ledge_hit(x, y)
                if hit is None or hit.point[2] < 3.30:
                    continue
                attachments.append(asdict(hit))
                p = add(hit.point, (0, -0.02, rng.uniform(0.025, 0.085)))
                tube(mesh, (hit.point, p), (0.006, 0.004), VINE, sides=4)
                ivy_leaf(mesh, p, rng.choice((-1, 1)), rng.uniform(0.13, 0.23), rng)
    for i, track in enumerate(tracks):
        sampled = [track[0]]
        for a, b in pairwise(track):
            count = math.ceil(math.dist(a, b) / 0.077)
            sampled.extend(mix(a, b, j / count) for j in range(1, count + 1))
        uv = [(x - west, z - front.origin[2]) for x, z in sampled]
        radius = 0.014 if i in (0, 5, 6) else 0.009
        axis, support = vine(f"ivy-{i}", front, uv, free_tip=0.25, radius=radius)
        points = list(axis.points)
        holdfasts = {}
        for index, item in enumerate(support):
            x, _, z = item.point
            hit = stone_hit(x, z)
            if hit is not None:
                attachments.append(asdict(hit))
                holdfasts[index] = hit.point
                points[index] = add(hit.point, (0, -radius - 0.018, 0))
        # Rosettes and petioles grow out into the air. Pull runners over
        # adjacent proud stones while fine holdfasts reach back to their hits.
        seated = list(points)
        for index in range(len(support)):
            x, y, z = seated[index]
            edge = max(0, index - 1)
            shoulder = min(y, *(p[1] + 0.024 for p in seated[edge : index + 2]))
            points[index] = (x, shoulder, z)
        delta = sub(points[len(support) - 1], axis.points[len(support) - 1])
        for index in range(len(support), len(points)):
            points[index] = add(points[index], delta)
        tube(mesh, points, axis.radii, shade(VINE, 0.67), sides=5)
        for index, contact in holdfasts.items():
            tube(
                mesh,
                (points[index], contact),
                (0.004, 0.0015),
                shade(VINE, 0.62),
                sides=3,
            )
        for a, b in pairwise(points):
            p = mix(a, b, rng.uniform(0.24, 0.83))
            density = max(0.02, min(1, (p[2] - 2.43) / 1.23))
            if rng.random() > 0.34 + density * 0.66:
                continue
            turn = rng.choice((-1, 1))
            reach = rng.uniform(0.058, 0.138) * (1 + density * 0.91)
            ivy_leaf(mesh, p, turn, reach, rng)
            if rng.random() < density:
                ivy_leaf(mesh, p, -turn, reach * rng.uniform(0.62, 1.12), rng)
            if rng.random() < density * density:
                lifted = add(
                    p,
                    (
                        rng.uniform(-0.075, 0.075),
                        -rng.uniform(0.06, 0.14),
                        rng.uniform(-0.11, 0.09),
                    ),
                )
                tube(mesh, (p, lifted), (0.004, 0.0024), VINE, sides=3)
                ivy_leaf(mesh, lifted, turn, reach * rng.uniform(0.65, 1.03), rng)
    return attachments, moss_contacts


def ivy_leaf(mesh, p, turn, reach, rng):
    blade = unit(
        (
            turn * rng.uniform(0.45, 1.0),
            rng.uniform(-0.62, 0.05),
            rng.uniform(-1.2, 0.33),
        )
    )
    side = unit(cross(blade, (0, -1, 0)))
    start = add(
        p,
        (
            turn * reach * 0.52,
            -rng.uniform(0.048, 0.125),
            reach * rng.uniform(-0.44, 0.15),
        ),
    )
    color = rng.choice(
        (
            (0.023, 0.071, 0.031),
            (0.033, 0.098, 0.038),
            (0.046, 0.123, 0.045),
            (0.066, 0.154, 0.050),
            (0.096, 0.180, 0.057),
        )
    )
    tube(mesh, (p, start), (0.004, 0.0024), shade(color, 0.75), sides=3)
    width = reach * rng.uniform(0.77, 1.05)
    lobes = [
        (0, 0),
        (0.10, -0.28),
        (0.34, -0.57),
        (0.52, -0.36),
        (0.70, -0.27),
        (0.92, -0.14),
        (1.08, 0.01),
        (0.92, 0.18),
        (0.68, 0.28),
        (0.51, 0.34),
        (0.35, 0.54),
        (0.10, 0.28),
    ]
    outline = [
        add(start, add(mul(blade, reach * s), mul(side, width * t))) for s, t in lobes
    ]
    center = add(start, add(mul(blade, reach * 0.47), (0, -reach * 0.14, 0)))
    for j, (a, b) in enumerate(zip(outline, outline[1:] + outline[:1])):
        mesh.face((center, a, b), shade(color, 0.91 if j < 6 else 1.07), foliage=True)


def direction(rng):
    angle = rng.random() * math.tau
    return math.cos(angle), math.sin(angle), 0


def flower(mesh, p, size, color, rng):
    turn = rng.random() * math.tau
    tilt = rng.uniform(-0.58, 0.58)
    for i in range(7):
        angle = turn + math.tau * i / 7
        ray = (math.cos(angle), math.sin(angle), 0.16 + tilt * math.cos(angle))
        wing = (-ray[1], ray[0], -tilt * ray[1])
        tip = add(p, mul(ray, size * rng.uniform(0.84, 1.08)))
        shoulder = mix(p, tip, 0.76)
        ridge = add(shoulder, (0, 0, size * 0.10))
        left, right = (
            add(shoulder, mul(wing, size * 0.19)),
            add(shoulder, mul(wing, -size * 0.19)),
        )
        tone = shade(color, rng.uniform(0.86, 1.08))
        mesh.face((p, right, tip, ridge), tone, foliage=True)
        mesh.face((p, ridge, tip, left), shade(tone, 0.82), foliage=True)
    center = add(p, (0, 0, size * 0.16))
    ring = [
        add(p, (size * 0.24 * math.cos(a), size * 0.24 * math.sin(a), 0))
        for a in (math.tau * i / 7 for i in range(7))
    ]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        mesh.face((center, a, b), (0.70, 0.41, 0.071), foliage=True)


def underplanting(mesh, height_at=height):
    mesh.feature = "underplanting"
    rng = random.Random(431)
    # Beds taper into the path and leave the slope roots and rock route in open soil.
    banks = [
        (-7.1, -2.75, 1.36, 0.91, 67),
        (-5.83, -1.17, 0.76, 0.55, 59),
        (-4.4, -3.82, 0.76, 0.53, 53),
        (-2.1, -4.68, 0.57, 0.43, 41),
        (-3.7, 0.69, 1.01, 0.38, 84),
        (-2.45, -0.29, 0.59, 0.62, 71),
        (2.75, -3.55, 0.72, 0.79, 51),
        (1.2, -1.9, 0.58, 0.65, 44),
        (3.12, 0.74, 1.02, 0.43, 89),
        (5.47, 0.67, 0.81, 0.59, 63),
        (6.71, -1.5, 1.28, 0.91, 55),
        (7.5, -5.3, 1.36, 1.05, 34),
        (-6.9, 4.35, 1.34, 1.18, 80),
        (-3.34, 3.85, 1.08, 0.62, 72),
        (4.6, 4.70, 1.48, 1.08, 72),
        (1.34, 6.61, 1.47, 0.95, 54),
        (-8.78, -5.6, 1.18, 0.86, 34),
        (8.1, 3.57, 1.16, 0.86, 66),
    ]
    for cx, cy, sx, sy, count in banks:
        for _ in range(count):
            x, y = rng.gauss(cx, sx), rng.gauss(cy, sy)
            if not planting_space(x, y):
                continue
            p = ground_point(x, y, -0.021, height_at=height_at)
            span = rng.uniform(0.10, 0.30) * (0.77 if y < -4 else 1)
            scale = ledge_understory_scale(x, y)
            for _ in range(rng.randrange(4, 8)):
                grass_blade(mesh, p, scale * span * rng.uniform(0.55, 1.26), rng)
            if rng.random() < 0.28:
                rosette(mesh, p, scale * rng.uniform(0.09, 0.22), rng)

    for cx, cy, length in [
        (-6.89, -2.22, 0.87),
        (-6.75, -1.48, 0.71),
        (-5.77, 0.17, 0.67),
        (-6.27, 0.40, 0.71),
        (-3.98, 0.37, 0.87),
        (-3.09, 0.37, 0.74),
        (-4.12, -3.42, 0.49),
        (-2.29, -0.7, 0.56),
        (1.97, -0.23, 0.55),
        (3.45, 0.39, 0.82),
        (4.33, 0.38, 0.79),
        (5.08, 1.18, 0.58),
        (2.6, -3.71, 0.52),
        (5.8, 3.5, 0.91),
        (6.49, 2.49, 0.93),
        (-4.67, 4.1, 1.01),
        (-4.23, 4.85, 0.74),
        (5.16, 4.82, 0.89),
        (-6.2, 4.7, 0.72),
        (-7.8, 3.8, 0.83),
    ]:
        scale = ledge_understory_scale(cx, cy)
        for _ in range(rng.randrange(6, 10)):
            fern_frond(
                mesh,
                ground_point(cx, cy, -0.012, height_at=height_at),
                scale * length * rng.uniform(0.57, 1.22),
                rng,
            )

    white = (0.78, 0.76, 0.61)
    blue = (0.37, 0.29, 0.60)
    for cx, cy, sx, sy, count, color in [
        (-5.51, -2.33, 0.32, 0.30, 18, white),
        (-4.1, -3.53, 0.34, 0.29, 12, white),
        (-2.63, -0.82, 0.37, 0.24, 24, white),
        (-3.72, 0.54, 0.54, 0.25, 26, blue),
        (-1.78, -3.62, 0.29, 0.42, 13, blue),
        (0.93, -2.52, 0.36, 0.42, 16, white),
        (2.61, -0.20, 0.42, 0.28, 26, blue),
        (3.31, 0.72, 0.46, 0.22, 29, white),
        (4.88, 0.93, 0.46, 0.30, 20, blue),
        (4.11, 3.89, 0.66, 0.37, 23, white),
        (-2.99, 4.15, 0.57, 0.61, 27, white),
    ]:
        for _ in range(count):
            x, y = rng.gauss(cx, sx), rng.gauss(cy, sy)
            if not planting_space(x, y):
                continue
            p = ground_point(x, y, -0.015, height_at=height_at)
            wildflower(mesh, p, color, color == blue, rng)


def ledge_understory_scale(x, y):
    distance = math.hypot((x - 3.98) / 1.14, (y - 0.58) / 0.89)
    return 0.21 + 0.79 * max(0, min(1, (distance - 0.67) / 0.44))


def planting_space(x, y):
    if abs(x) > 11.7 or abs(y) > 8.7 or abs(x - path_x(y)) < 0.91:
        return False
    if abs(x) < 5.0 and 1.31 < y < 2.96:
        return False
    if -3.88 < x < -1.26 and -3.15 < y < -1.62:
        return False
    if abs(x + 2.48) < 0.39 and -3.86 < y < -1.05:
        return False
    # Keep low plants out of the slope tree's exposed basal sweep.
    basal_x = (x - BENT[0] - 0.20) / 1.91
    basal_y = (y - BENT[1] + 0.43) / 1.36
    if math.hypot(basal_x, basal_y) < 1:
        return False
    return all(
        math.hypot(x - u, y - v) > radius
        for (u, v), radius in [(BENT, 0.84), (CONTROL, 0.76)]
    )


def grass_blade(mesh, p, span, rng):
    ray = direction(rng)
    base = add(p, mul(ray, rng.uniform(0.0, 0.078)))
    knee = add(base, (ray[0] * span * 0.42, ray[1] * span * 0.42, span * 0.72))
    tip = add(
        knee,
        (ray[0] * span * 0.78, ray[1] * span * 0.78, span * rng.uniform(0.10, 0.39)),
    )
    edge = mul((-ray[1], ray[0], 0), rng.uniform(0.041, 0.091) * span)
    color = rng.choice(GRASS)
    left, right = add(knee, edge), sub(knee, edge)
    vein = add(knee, (0, 0, span * 0.045))
    mesh.face((base, right, tip, vein), color, foliage=True)
    mesh.face((base, vein, tip, left), shade(color, 1.15), foliage=True)


def rosette(mesh, p, span, rng):
    for _ in range(rng.randrange(3, 7)):
        ray = direction(rng)
        reach = span * rng.uniform(0.55, 1.05)
        start = add(p, (ray[0] * reach * 0.25, ray[1] * reach * 0.25, reach * 0.37))
        tip = add(
            start, (ray[0] * reach, ray[1] * reach, reach * rng.uniform(0.13, 0.57))
        )
        color = rng.choice(
            ((0.057, 0.135, 0.067), (0.083, 0.19, 0.082), (0.127, 0.236, 0.092))
        )
        leaf(
            mesh,
            p,
            start,
            reach * 0.056,
            (-ray[1], ray[0], 0),
            shade(color, 0.75),
            fold=0.002,
        )
        leaf(
            mesh,
            start,
            tip,
            reach * 0.32,
            (-ray[1], ray[0], 0),
            color,
            fold=reach * 0.13,
        )


def fern_frond(mesh, base, length, rng):
    ray = direction(rng)
    wing = (-ray[1], ray[0], rng.uniform(-0.28, 0.28))
    rise, bend = rng.uniform(0.52, 0.81), rng.uniform(1.82, 2.6)
    count = 13
    points = []
    for j in range(count):
        t = j / (count - 1)
        reach = length * t**1.23
        points.append(
            add(
                base,
                (ray[0] * reach, ray[1] * reach, length * rise * math.sin(t * bend)),
            )
        )
    color = rng.choice(
        ((0.084, 0.208, 0.074), (0.11, 0.27, 0.079), (0.15, 0.32, 0.091))
    )
    tube(
        mesh,
        points,
        tuple(0.002 + 0.008 * (1 - j / count) for j in range(count)),
        shade(color, 1.27),
        sides=4,
    )
    for j, p in enumerate(points[2:-1], 2):
        width = length * 0.22 * math.sin((j + 1) * math.pi / count) ** 1.21
        for side in (-1, 1):
            start = add(p, mul(ray, length * 0.013 * side))
            end = add(add(start, mul(wing, width * side)), mul(ray, 0.54 * width))
            leaf(
                mesh,
                start,
                end,
                width * rng.uniform(0.16, 0.24),
                ray,
                shade(color, rng.uniform(0.83, 1.22)),
                fold=width * 0.072,
            )
    leaf(
        mesh,
        points[-3],
        add(points[-1], mul(ray, length * 0.057)),
        length * 0.031,
        wing,
        color,
        fold=0.006,
    )


def wildflower(mesh, p, color, spire, rng):
    ray = direction(rng)
    span = rng.uniform(0.22, 0.44) if spire else rng.uniform(0.15, 0.31)
    end = add(p, (ray[0] * 0.098, ray[1] * 0.098, span))
    knee = mix(p, end, 0.56)
    tube(mesh, (p, knee, end), (0.006, 0.004, 0.0025), GRASS[2], sides=4)
    leaf(
        mesh,
        knee,
        add(knee, (ray[0] * 0.075, ray[1] * 0.075, 0.048)),
        0.022,
        (-ray[1], ray[0], 0),
        GRASS[2],
        fold=0.006,
    )
    if spire:
        for j in range(5):
            t = j / 4
            ray = direction(rng)
            stalk = add(mix(knee, end, 0.23 + 0.77 * t), mul(ray, 0.028 * (1 - t)))
            flower(mesh, stalk, 0.038 - 0.018 * t, shade(color, 0.83 + 0.24 * t), rng)
    else:
        flower(mesh, end, rng.uniform(0.038, 0.062), color, rng)


def canopy_color(exposure):
    shadow = (0.033, 0.084, 0.065)
    middle = (0.079, 0.156, 0.086)
    sun = (0.208, 0.274, 0.122)
    exposure = max(0, min(1, exposure))
    if exposure < 0.52:
        return mix(shadow, middle, exposure / 0.52)
    return mix(middle, sun, (exposure - 0.52) / 0.48)


def canopy_leaf(mesh, base, heading, size, width, color, rng):
    x, y, _ = heading
    spine = mul((x, y, rng.uniform(-0.53, 0.44)), size)
    blade = mul((-y, x, rng.uniform(-0.46, 0.46)), size * width)
    shoulder = add(base, mul(spine, 0.38))
    tip = add(base, spine)
    ridge = add(shoulder, (0, 0, size * 0.046))
    left, right = add(shoulder, blade), sub(shoulder, blade)
    mesh.face((base, right, ridge), color, foliage=True)
    mesh.face((ridge, right, tip), color, foliage=True)
    mesh.face((base, ridge, left), shade(color, 0.87), foliage=True)
    mesh.face((ridge, tip, left), shade(color, 0.91), foliage=True)


def natural_cluster(mesh, center, axis, rng, scale, count=7):
    for index in range(count):
        fan = direction(rng)
        start = mix(axis, center, rng.uniform(0.42, 0.91))
        tip = add(
            center,
            mul((fan[0] * 0.38, fan[1] * 0.38, rng.uniform(-0.16, 0.25)), scale),
        )
        elbow = add(mix(start, tip, 0.54), (0, 0, -0.037 * scale))
        tube(mesh, (start, elbow, tip), mul((0.011, 0.006, 0.002), scale), BARK, 4)
        tone = canopy_color(rng.uniform(0.33, 0.71))
        for step in range(5):
            side = (-1) ** (index + step)
            base = mix(elbow, tip, 0.28 + step * 0.17)
            heading = unit((fan[0] - side * fan[1], fan[1] + side * fan[0], 0))
            canopy_leaf(
                mesh,
                base,
                heading,
                rng.uniform(0.10, 0.22) * scale,
                rng.uniform(0.23, 0.36),
                shade(tone, rng.uniform(0.85, 1.12)),
                rng,
            )


def crown_lobes(center, axis, scale, rng):
    """Overlap an uneven shoulder and interior canopy in either treatment."""
    x, y, _ = sub(center, axis)
    forward = unit((x, y, 0)) if x or y else (1, 0, 0)
    across = (-forward[1], forward[0], 0)
    bias = rng.uniform(-0.13, 0.115)
    lobes = []
    for along, lateral, height, size, light in (
        (0.28, 0.09, 0.13, 1.06, 0.60),
        (-0.08, -0.37, -0.02, 0.87, 0.41),
        (-0.13, 0.29, 0.20, 0.95, 0.60),
        (-0.46, -0.08, 0.12, 0.87, 0.39),
        (0.00, -0.11, 0.47, 0.82, 0.71),
    ):
        p = add(center, mul(forward, (along + rng.uniform(-0.10, 0.10)) * scale))
        p = add(p, mul(across, (lateral + rng.uniform(-0.12, 0.12)) * scale))
        p = add(p, (0, 0, (height + rng.uniform(-0.08, 0.12)) * scale))
        lobes.append(
            (p, forward, across, size * scale * rng.uniform(0.88, 1.12), light + bias)
        )
    return lobes


def crown_mass(mesh, lobes, rng):
    for center, forward, across, scale, light in lobes:
        for _ in range(min(58, 15 + round(scale * 34))):
            yaw = rng.random() * math.tau
            z = rng.uniform(-1, 1)
            depth = math.sqrt(1 - z * z) * rng.uniform(0.15, 1)
            along = mul(forward, math.cos(yaw) * depth * 0.53 * scale)
            lateral = mul(across, math.sin(yaw) * depth * 0.46 * scale)
            base = add(add(center, along), add(lateral, (0, 0, z * 0.39 * scale)))
            heading = unit(add(mul(direction(rng), 0.81), mul(forward, 0.41)))
            color = canopy_color(light + 0.26 * z + rng.uniform(-0.068, 0.068))
            canopy_leaf(
                mesh,
                base,
                heading,
                rng.uniform(0.14, 0.28) * scale,
                rng.uniform(0.30, 0.45),
                color,
                rng,
            )


def mosaic_cluster(mesh, center, axis, rng, scale):
    lobes = crown_lobes(center, axis, scale, rng)
    golden_angle = 2.399963
    for lobe, forward, across, size, light in lobes:
        rake = unit(add(forward, mul(across, rng.uniform(-1.3, 1.3))))
        for index in range(min(35, 13 + round(size * 15))):
            turn = index * golden_angle + rng.uniform(-0.29, 0.29)
            z = rng.uniform(-0.88, 1)
            depth = math.sqrt(1 - z * z) * rng.uniform(0.17, 1)
            along = mul(forward, math.cos(turn) * depth * 0.53 * size)
            lateral = mul(across, math.sin(turn) * depth * 0.46 * size)
            p = add(add(lobe, along), add(lateral, (0, 0, z * 0.37 * size)))
            yaw = unit(add(rake, mul(direction(rng), 0.64)))
            length = size * rng.uniform(0.15, 0.27)
            width = length * rng.uniform(0.56, 0.83)
            right = mul((yaw[0], yaw[1], rng.uniform(-0.47, 0.47)), length)
            up = mul((-yaw[1], yaw[0], rng.uniform(-0.74, 0.74)), width)
            color = canopy_color(light + 0.25 * z + rng.uniform(-0.085, 0.085))
            loop = (
                sub(sub(p, mul(right, 0.73)), mul(up, 0.06)),
                sub(p, add(mul(right, 0.31), mul(up, 0.81))),
                add(p, sub(mul(right, 0.45), mul(up, 0.48))),
                add(p, add(mul(right, 0.66), mul(up, 0.18))),
                add(p, sub(mul(up, 0.89), mul(right, 0.18))),
            )
            if index % 4 == 0:
                mesh.face((loop[0], loop[2], loop[4]), color, foliage=True)
                continue
            mesh.face(loop[:3], shade(color, 0.91), foliage=True)
            mesh.face((loop[0], *loop[2:]), color, foliage=True)


def specimen_wood(mesh, points, radii, rng, sides):
    rings = []
    grooves = [rng.uniform(0.91, 1.09) for _ in range(sides)]
    palette = [mix(BARK, (0.144, 0.125, 0.108), rng.random()) for _ in grooves]
    for i, (point, radius) in enumerate(zip(points, radii)):
        tangent = unit(sub(points[min(i + 1, len(points) - 1)], points[max(0, i - 1)]))
        reference = (0, 1, 0) if sides > 6 or abs(tangent[2]) > 0.8 else (0, 0, 1)
        east = unit(cross(reference, tangent))
        north = cross(tangent, east)
        ring = []
        for side, depth in enumerate(grooves):
            angle = math.tau * side / sides + i * 0.055
            offset = add(mul(east, math.cos(angle)), mul(north, math.sin(angle)))
            ring.append(add(point, mul(offset, radius * depth)))
        rings.append(ring)
    for row, (low, high) in enumerate(pairwise(rings)):
        sections = [low]
        if sides > 6 and row < 7:
            for station in (0.29, 0.64):
                broken_ring = []
                for a, b in zip(low, high):
                    t = station + rng.uniform(-0.11, 0.11)
                    center = mix(points[row], points[row + 1], t)
                    relief = sub(mix(a, b, t), center)
                    broken_ring.append(
                        add(center, mul(relief, rng.uniform(0.96, 1.04)))
                    )
                sections.append(broken_ring)
        sections.append(high)
        for lower, upper in pairwise(sections):
            for i, bark in enumerate(palette):
                j = (i + 1) % sides
                bark = shade(bark, rng.uniform(0.83, 1.10))
                if row < 3 and grooves[i] < 0.985:
                    bark = mix(bark, (0.113, 0.135, 0.080), (3 - row) * 0.105)
                mesh.face((lower[i], lower[j], upper[j], upper[i]), bark)
    mesh.face(rings[-1], BARK)


def specimen(mesh, name, axes, origin, style, seed, scale=1, *, axis_styles=None):
    """Draw the same axes with a default crown treatment and optional overrides."""
    axis_styles = {} if axis_styles is None else axis_styles
    crown_ids = {axis.id for axis in axes if axis.parent is not None}
    unknown = axis_styles.keys() - crown_ids
    if unknown:
        raise ValueError(f"Unknown crown axis IDs: {sorted(unknown)}")
    styles = {"natural", "mosaic"}
    if style not in styles or set(axis_styles.values()) - styles:
        raise ValueError("Crown treatments must be natural or mosaic")

    def paint_crown(center, parent, treatment, rng, spread):
        mesh.feature = f"{name}.crown"
        if treatment == "mosaic":
            mosaic_cluster(mesh, center, parent, rng, spread)
        else:
            crown_mass(mesh, crown_lobes(center, parent, spread, rng), rng)

    interior_fans = {"limb-1": 1, "limb-3": -1, "limb-5": 1, "limb-6": -1}
    for axis in axes:
        points = tuple(add(origin, p) for p in axis.points)
        mesh.feature = f"{name}.trunk" if axis.parent is None else f"{name}.axes"
        specimen_wood(
            mesh,
            points,
            axis.radii,
            random.Random(f"{seed}:{axis.id}:bark"),
            sides=16 if axis.parent is None else 6,
        )
        treatment = axis_styles.get(axis.id, style)
        rng = random.Random(f"{seed}:{axis.id}")
        if axis.parent is None:
            if scale > 1:
                paint_crown(points[-1], points[-2], treatment, rng, scale * 0.75)
            continue
        is_twig = "/twig-" in axis.id
        spread = scale * (0.99 if is_twig else 1.30)
        paint_crown(points[-1], points[-2], treatment, rng, spread)
        if treatment == "natural":
            natural_cluster(mesh, points[-1], points[-2], rng, scale)
        turn = interior_fans.get(axis.id)
        if scale > 1 and turn is not None:
            joint = mix(points[0], points[1], 0.86)
            x, y, _ = unit(sub(points[1], points[0]))
            offset = (0.29 * x - turn * 0.33 * y, 0.29 * y + turn * 0.33 * x, 0.48)
            tip = add(joint, mul(offset, scale))
            elbow = add(mix(joint, tip, 0.57), (0, 0, -0.035 * scale))
            mesh.feature = f"{name}.axes"
            tube(mesh, (joint, elbow, tip), mul((0.029, 0.017, 0.004), scale), BARK, 5)
            twig_rng = random.Random(f"{seed}:{axis.id}:fan")
            paint_crown(tip, elbow, treatment, twig_rng, scale * 0.91)


def terrain_grade(site, height_at=height):
    """Estimate the grade and downhill aspect over the root footprint."""
    x, y = site
    r = GRADE_RADIUS
    dx = (height_at(x - r, y) - height_at(x + r, y)) / (2 * r)
    dy = (height_at(x, y - r) - height_at(x, y + r)) / (2 * r)
    steepness = math.hypot(dx, dy)
    aspect = (dx / steepness, dy / steepness) if steepness else (0.0, 0.0)
    return math.degrees(math.atan(steepness)), aspect


def site_specimen_axes(grade, aspect):
    """Apply this selected specimen's basal sweep on a sufficiently sloped site."""
    if grade <= MIN_SWEEP_GRADE:
        return tree(seed=17, height=5.8)

    sweep = min(1.0, (grade - MIN_SWEEP_GRADE) / (22.0 - MIN_SWEEP_GRADE))
    dx, dy = aspect
    profile = (
        (0.00, 0.00, 0.00),
        (0.24, 0.00, 0.085),
        (0.48, -0.009, 0.18),
        (0.70, -0.016, 0.34),
        (0.86, -0.026, 0.57),
        (0.96, -0.037, 0.84),
        (1.02, -0.045, 1.16),
        (1.03, -0.051, 1.58),
        (1.00, -0.058, 2.23),
        (1.05, -0.082, 3.00),
        (1.01, -0.076, 3.78),
        (1.02, -0.082, 4.56),
        (1.03, -0.094, 5.30),
        (1.03, -0.094, 5.80),
    )
    trunk = tuple(
        (sweep * (down * dx - across * dy), sweep * (down * dy + across * dx), z)
        for down, across, z in profile
    )
    return tree(seed=17, height=5.8, guides={"trunk": trunk})


def curved_guide(anchors):
    """Sample the bend before routing, so the visible axis uses the tested path."""
    points = []
    for i, (a, b) in enumerate(pairwise(anchors)):
        incoming = mul(sub(b, anchors[max(0, i - 1)]), 0.5)
        outgoing = mul(sub(anchors[min(i + 2, len(anchors) - 1)], a), 0.5)
        count = math.ceil(math.dist(a, b) / 0.085)
        for step in range(count):
            t = step / count
            k = t * t * (3 - 2 * t)
            points.append(
                add(
                    mix(a, b, k),
                    add(
                        mul(incoming, t * (1 - t) ** 2), mul(outgoing, t * t * (t - 1))
                    ),
                )
            )
    return (*points, anchors[-1])


def route_inputs(variant):
    rock_right = -2.56 if variant == "rock-moved" else -2.34
    rocks = (
        Box("rock-west", (-3.53, -2.81, -0.16), (-2.64, -1.91, 0.98)),
        Box("rock-east", (rock_right, -2.77, -0.18), (rock_right + 0.91, -1.87, 0.66)),
    )
    rock_path = curved_guide(
        (
            ground_point(-2.52, -3.64),
            (-2.57, -3.47, 0.14),
            (-2.61, -3.29, 0.33),
            (-2.57, -3.11, 0.45),
            (-2.50, -2.89, 0.49),
            (-2.49, -2.48, 0.51),
            (-2.50, -2.16, 0.56),
            (-2.43, -1.91, 0.68),
            (-2.31, -1.68, 0.93),
            (-2.17, -1.49, 1.19),
            (-2.00, -1.31, 1.44),
            (-1.98, -1.24, 1.65),
        )
    )
    frame = (
        Box(
            "arch-west",
            (-4.69, WALL_FRONT - 0.10, -0.23),
            (-ARCH_RADIUS, WALL_BACK + 0.10, 4.3),
        ),
        Box(
            "arch-east",
            (ARCH_RADIUS, WALL_FRONT - 0.10, -0.23),
            (4.35, WALL_BACK + 0.10, 4.3),
        ),
        Box(
            "arch-sill",
            (-ARCH_RADIUS, WALL_FRONT - 0.11, -0.23),
            (ARCH_RADIUS, WALL_BACK + 0.09, SILL),
        ),
        # The guided route stays far below the curved crown.
        Box(
            "arch-crown",
            (-ARCH_RADIUS, WALL_FRONT - 0.10, SPRING + ARCH_RADIUS - 0.08),
            (ARCH_RADIUS, WALL_BACK + 0.10, 4.8),
        ),
    )
    if variant == "window-closed":
        frame += (
            Box(
                "window-infill",
                (-ARCH_RADIUS, PANE_FRONT, SILL),
                (ARCH_RADIUS, PANE_BACK, SPRING + ARCH_RADIUS),
            ),
        )
    window_path = curved_guide(
        (
            ground_point(0.66, -0.68),
            (0.57, -0.50, 0.28),
            (0.49, -0.23, 0.53),
            (0.42, 0.14, 0.78),
            (0.34, 0.52, 1.04),
            (0.24, 0.90, 1.26),
            (0.10, 1.32, 1.36),
            (0.01, 1.74, 1.39),
            (0.00, 2.15, 1.43),
            (-0.02, 2.48, 1.58),
            (-0.07, 2.73, 1.90),
            (-0.12, 2.87, 2.31),
            (-0.16, 2.97, 2.73),
            (-0.11, 3.13, 3.06),
        )
    )
    return rock_path, rocks, window_path, frame


def rock_stratum(mesh, facet, flank, color):
    """Cut the same mineral seam into both halves of the split stone."""

    def geology(p):
        x, y, z = p
        return z - 0.27 * (y + 2.44) + 0.19 * (x - flank) + 0.02 * math.sin(y * 12)

    def clip(points, edge, direction):
        result = []
        for (a, sa), (b, sb) in zip(points, points[1:] + points[:1]):
            u, v = direction * (sa - edge), direction * (sb - edge)
            if u >= 0:
                result.append((a, sa))
            if (u < 0) != (v < 0):
                result.append((mix(a, b, u / (u - v)), edge))
        return result

    profile = [(p, geology(p)) for p in facet]
    for low, high, tone in [
        (-1.0, 0.340, color),
        (0.340, 0.351, shade(color, 0.64)),
        (0.351, 0.378, mix(color, (0.24, 0.235, 0.21), 0.50)),
        (0.378, 2.0, color),
    ]:
        polygon = clip(clip(profile, low, 1), high, -1)
        if len(polygon) >= 3:
            mesh.face([p for p, _ in polygon], tone)


def rock_lichen(mesh, receivers, center, rng, *, feature="rock-moss"):
    def onto_rock(x, y):
        hit = raycast((x, y, 1.3), (0, 0, -1), receivers, max_distance=1.5)
        return add(hit.point, (0, 0, 0.004)) if hit else None

    tones = ((0.065, 0.115, 0.088), (0.115, 0.166, 0.132), (0.17, 0.20, 0.165))
    mesh.feature = feature
    for i in range(26):
        angle = rng.random() * math.tau
        drift = math.sqrt(rng.random())
        x = center[0] + math.cos(angle) * drift * 0.13
        y = center[1] + math.sin(angle) * drift * 0.14
        spot = onto_rock(x, y)
        if spot is None:
            continue
        radius = rng.uniform(0.027, 0.061) * (1 - drift * 0.57)
        rim = []
        for j in range(7):
            theta = math.tau * j / 7 + i
            r = radius * rng.uniform(0.67, 1.14)
            rim.append(onto_rock(x + math.cos(theta) * r, y + math.sin(theta) * r))
        tone = rng.choice(tones)
        for a, b in zip(rim, rim[1:] + rim[:1]):
            if a is not None and b is not None:
                mesh.face((spot, a, b), shade(tone, rng.uniform(0.88, 1.12)))


def boulder(mesh, bounds, rng):
    """Build the two weathered blocks on opposite sides of a planar fracture."""
    west = bounds.id == "rock-west"
    x0, y0, z0 = bounds.low
    x1, y1, _ = bounds.high
    flank = x1 if west else x0
    dx = (x0 - x1) if west else (x1 - x0)
    dy = y1 - y0
    granite = (0.195, 0.213, 0.222)
    cleavage = (0.151, 0.171, 0.181)
    # Each ring gives inset from the split, fraction along the rock, and height.
    # The paired zero-inset edges are the exposed faces in the working throat.
    contours = (
        (
            (0.28, 0.06, z0),
            (0.07, 0.23, z0),
            (0.11, 0.82, z0),
            (0.35, 0.94, z0),
            (0.78, 0.87, z0),
            (0.96, 0.63, z0),
            (0.93, 0.26, z0),
            (0.64, 0.02, z0),
        ),
        (
            (0.20, 0.02, 0.32),
            (0, 0.12, 0.20),
            (0, 0.89, 0.29),
            (0.27, 1.00, 0.39),
            (0.82, 0.84, 0.22),
            (0.98, 0.61, 0.15),
            (1.00, 0.24, 0.19),
            (0.61, 0.00, 0.28),
        ),
    )
    if west:
        contours += (
            (
                (0.22, 0.05, 0.57),
                (0, 0.15, 0.64),
                (0, 0.85, 0.65),
                (0.26, 0.96, 0.74),
                (0.80, 0.81, 0.62),
                (0.99, 0.55, 0.40),
                (0.84, 0.22, 0.52),
                (0.51, 0.12, 0.73),
            ),
            (
                (0.26, 0.18, 0.77),
                (0.05, 0.29, 0.80),
                (0.11, 0.63, 0.87),
                (0.28, 0.81, 0.96),
                (0.54, 0.73, 0.98),
                (0.71, 0.55, 0.79),
                (0.65, 0.33, 0.73),
                (0.42, 0.25, 0.84),
            ),
        )
    else:
        contours += (
            (
                (0.20, 0.06, 0.48),
                (0, 0.14, 0.60),
                (0, 0.85, 0.63),
                (0.25, 0.95, 0.53),
                (0.77, 0.84, 0.39),
                (0.94, 0.51, 0.36),
                (0.77, 0.16, 0.40),
                (0.60, 0.07, 0.45),
            ),
            (
                (0.24, 0.18, 0.57),
                (0.13, 0.28, 0.66),
                (0.17, 0.65, 0.65),
                (0.34, 0.78, 0.59),
                (0.61, 0.70, 0.55),
                (0.77, 0.47, 0.47),
                (0.66, 0.30, 0.54),
                (0.49, 0.14, 0.58),
            ),
        )
    rings = [
        [(flank + dx * inset, y0 + dy * along, z) for inset, along, z in contour]
        for contour in contours
    ]
    facets = []
    for level, (lower, upper) in enumerate(pairwise(rings)):
        for i in range(len(lower)):
            j = (i + 1) % len(lower)
            tone = cleavage if i == 1 else granite
            light = rng.uniform(0.78, 1.18) * (0.81 if level == 0 else 1)
            facets.extend(
                [
                    ((lower[i], lower[j], upper[i]), shade(tone, light)),
                    (
                        (lower[j], upper[j], upper[i]),
                        shade(tone, light * rng.uniform(0.90, 1.13)),
                    ),
                ]
            )
    rim = rings[-1]
    ridge = (
        flank + dx * (0.43 if west else 0.38),
        y0 + dy * 0.51,
        0.92 if west else 0.61,
    )
    facets.extend(
        ((ridge, a, b), shade(granite, rng.uniform(0.86, 1.21)))
        for a, b in zip(rim, rim[1:] + rim[:1])
    )
    mesh.face(rings[0][::-1] if west else rings[0], shade(granite, 0.66))
    receivers = []
    for i, (points, color) in enumerate(facets):
        a, b, c = points if west else points[::-1]
        rock_stratum(mesh, (a, b, c), flank, color)
        normal = unit(cross(sub(b, a), sub(c, a)))
        if normal[2] > 0.14:
            receivers.append(Triangle(f"{bounds.id}/{i}", a, b, c))
    center = (flank + dx * (0.65 if west else 0.38), y0 + dy * 0.38)
    rock_lichen(mesh, receivers, center, rng)


def shoot_sprig(mesh, base, offset, radius, rng, colors):
    tip = add(base, offset)
    bend = add(mix(base, tip, 0.44), (0, -0.035, 0.035))
    bark = (0.10, 0.12, 0.046)
    tube(mesh, (base, bend, tip), (radius, radius * 0.54, 0.002), bark, sides=5)
    length = math.hypot(*offset)
    forward = unit(offset)
    across = unit(cross((0, 0, 1), forward))
    for i in range(6):
        t = (i + 2) / 8
        at = (
            mix(base, bend, t / 0.44) if t < 0.44 else mix(bend, tip, (t - 0.44) / 0.56)
        )
        leaf_size = min(0.185, length * 0.42) * (1 - t * 0.44)
        fan = add(mul(across, (-1) ** i * rng.uniform(0.73, 1.02)), mul(forward, 0.56))
        fan = unit(add(fan, (0, 0, rng.uniform(-0.23, 0.36))))
        leaf_base = add(at, mul(fan, leaf_size * 0.24))
        tube(mesh, (at, leaf_base), (0.0031, 0.0017), bark, sides=4)
        leaf(
            mesh,
            leaf_base,
            add(at, mul(fan, leaf_size)),
            leaf_size * rng.uniform(0.24, 0.39),
            add(cross((0, 0, 1), fan), (0, 0, rng.uniform(-0.5, 0.5))),
            shade(rng.choice(colors), rng.uniform(0.90, 1.10)),
            fold=leaf_size * 0.13,
        )
    leaf(
        mesh, tip, add(tip, mul(forward, 0.072)), 0.023, across, colors[-1], fold=0.013
    )
    return bend


def shoot_roots(mesh, root, collar, size, *, rock):
    """Draw a continuous buttressed crown from the buried roots into the stem."""
    x, y, _ = root
    sides = 28
    buttresses = (
        ((2.68, 0.32, 0.58), (-1.71, 0.24, 0.53), (-0.23, 0.18, 0.61))
        if rock
        else ((2.77, 0.45, 0.33), (-1.39, 0.28, 0.40), (-0.21, 0.22, 0.42))
    )
    rings = [[], [], [], []]
    grain = []
    for i in range(sides):
        angle = i * math.tau / sides
        dx, dy = math.cos(angle), math.sin(angle)
        ridge = sum(
            spread
            * math.exp(-0.5 * (math.remainder(angle - axis, math.tau) / width) ** 2)
            for axis, spread, width in buttresses
        )
        fluting = 0.006 * math.sin(i * 3.8) + 0.005 * math.cos(i * 1.67)
        foot = size * 1.24 + ridge + fluting
        rings[0].append(ground_point(x + dx * foot, y + dy * foot, -0.035))
        for j, (fraction, relief) in enumerate(((0.79, 0.022), (0.45, 0.081)), 1):
            run = size + (foot - size) * fraction
            rings[j].append(
                ground_point(x + dx * run, y + dy * run, relief + ridge * 0.11)
            )
        rings[3].append(add(collar, (dx * size * 0.74, dy * size * 0.74, 0)))
        grain.append(0.92 + 0.073 * math.sin(i * 3.22) + 0.065 * math.cos(i * 1.74))
    bark = (0.073, 0.061, 0.047)
    for row, (lower, upper) in enumerate(pairwise(rings)):
        for i in range(sides):
            j = (i + 1) % sides
            tone = shade(bark, grain[i] * (0.82 + row * 0.078))
            mesh.face((lower[i], lower[j], upper[j], upper[i]), tone)


def rock_root_bed(mesh, root):
    """The flared base fits a weathered seam upstream of the two test rocks."""
    mesh.feature = "rock-shoot.bed"
    x, y, _ = root
    granite = (0.110, 0.135, 0.139)
    for sign, lip, depth in [(-1, 0.067, 1.35), (1, 0.095, 1.18)]:
        shoulder = 1.28 if sign < 0 else 0.88
        contours = (
            (lip + 0.09, -0.37, 0.021),
            (lip, -0.18, 0.093),
            (lip + 0.033, 0.11, 0.153),
            (lip + 0.13, 0.40, 0.118),
            (0.33, 0.39, 0.185),
            (0.48, 0.17, 0.096),
            (0.61, -0.16, 0.034),
            (0.44, -0.35, 0.012),
        )
        rim = [
            ground_point(x + sign * dx * depth, y + dy, z * shoulder)
            for dx, dy, z in contours
        ]
        if sign > 0:
            rim.reverse()
        foot = [ground_point(u, v, -0.035) for u, v, _ in rim]
        crest = ground_point(x + sign * 0.29 * depth, y + 0.06, 0.183 * shoulder)
        surfaces = []
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            tone = shade(granite, (0.75, 1.17, 0.92, 1.08)[i % 4])
            mesh.face((crest, rim[i], rim[j]), tone)
            mesh.face((foot[i], foot[j], rim[j], rim[i]), shade(tone, 0.71))
            surfaces.append(Triangle(f"root-bed/{sign}/{i}", crest, rim[i], rim[j]))
        rock_lichen(
            mesh,
            surfaces,
            (x + sign * 0.27 * depth, y + 0.045),
            random.Random(f"root-bed:{sign}"),
            feature="rock-shoot.bed",
        )


def route_sapling(mesh, name, grown, size, sprigs, young_sprigs):
    if len(grown.points) < 2:
        return
    root = grown.points[0]
    is_window = name == "window-limb"
    if not is_window:
        rock_root_bed(mesh, root)
    mesh.feature = f"{name}.roots"
    collar = grown.points[min(3, len(grown.points) - 1)]
    shoot_roots(mesh, root, collar, size, rock=not is_window)
    mesh.feature = name
    tip = grown.points[-1]
    radii = []
    for point in grown.points:
        _, y, _ = point
        if is_window:
            profile = max(0.24, 1 - (y - root[1]) * 0.21)
        else:
            profile = min(1.0, max(0.27, 1 - (y + 1.98) * 1.13))
        tip_taper = min(1.0, math.dist(point, tip) / (0.25 if is_window else 0.15))
        flare_length = 0.38 if is_window else 0.34
        flare = 1 + max(0, 1 - math.dist(point, root) / flare_length) ** 1.35
        radii.append(size * flare * profile * (0.19 + 0.81 * tip_taper))
    points = (add(root, (0, 0, -0.053)), *grown.points)
    radii.insert(0, radii[0])
    tube(mesh, points, radii, (0.082, 0.062, 0.046), sides=12, reference=(1, 0, 0))

    mesh.feature = f"{name}.foliage"
    growth_segments = list(pairwise(grown.points))
    accent = ((0.13, 0.30, 0.075), (0.20, 0.40, 0.095), (0.34, 0.51, 0.13))
    for sprig_set, colors in [(sprigs, LEAVES[1:5]), (young_sprigs, accent)]:
        for y, offset in sprig_set:
            for a, b in growth_segments:
                if a[1] <= y < b[1]:
                    base = mix(a, b, (y - a[1]) / (b[1] - a[1]))
                    rng = random.Random(f"{name}:{y}")
                    width = size * min(0.42, max(0.23, math.hypot(*offset) * 0.52))
                    fork = shoot_sprig(mesh, base, offset, width, rng, colors)
                    side = (-1 if offset[0] > 0 else 1) * 0.089
                    shoot_sprig(
                        mesh,
                        fork,
                        add(mul(offset, 0.52), (side, -0.035, 0.096)),
                        size * 0.115,
                        rng,
                        colors,
                    )
                    break
    if not grown.complete:
        base = grown.points[-1]
        offset = (-0.066, -0.076, 0.14) if is_window else (0.048, -0.074, 0.106)
        shoot_sprig(mesh, base, offset, 0.006, random.Random(name), accent)


def trail_specimens(mesh, rocks, rock, window):
    for bounds in rocks:
        mesh.feature = bounds.id
        boulder(mesh, bounds, random.Random(bounds.id))

    route_sapling(
        mesh,
        "rock-shoot",
        rock,
        0.06,
        (
            (-3.55, (-0.29, -0.14, 0.39)),
            (-3.47, (0.25, -0.21, 0.28)),
            (-3.29, (0.40, -0.09, 0.28)),
            (-3.05, (-0.31, -0.13, 0.25)),
        ),
        (
            (-1.77, (-0.51, 0.13, 0.55)),
            (-1.60, (0.31, 0.12, 0.28)),
            (-1.45, (-0.28, 0.11, 0.38)),
            (-1.32, (0.24, 0.13, 0.34)),
        ),
    )
    route_sapling(
        mesh,
        "window-limb",
        window,
        0.102,
        (
            (-0.56, (-0.44, -0.17, 0.59)),
            (-0.36, (0.32, -0.27, 0.42)),
            (0.13, (-0.42, -0.18, 0.43)),
            (0.51, (0.40, -0.22, 0.37)),
            (0.94, (-0.38, -0.01, 0.39)),
            (1.48, (0.31, -0.16, 0.27)),
        ),
        (
            (2.67, (-0.65, 0.13, 0.68)),
            (2.80, (0.47, 0.12, 0.44)),
            (2.88, (-0.46, 0.13, 0.44)),
            (2.97, (0.48, 0.08, 0.30)),
            (3.08, (-0.30, 0.17, 0.23)),
        ),
    )


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


CAMERAS = [
    {"id": "overview", "eye": (8, -13, 5.8), "target": (0, 1, 2.3), "fov": 46},
    {
        "id": "downhill",
        "eye": (-8.0, -5.6, height(-8.0, -5.6) + 1.65),
        "target": (-2.4, 1.0, 2.5),
        "fov": 53,
    },
    {
        "id": "basal_side",
        "eye": ground_point(-4.85, -4.93, 1.33),
        "target": (-4.15, -0.50, 1.20),
        "fov": 41,
    },
    {
        "id": "slope_profile",
        "eye": (-4.36, -5.42, 1.43),
        "target": (-4.36, -0.50, 1.43),
        "fov": 38,
    },
    {"id": "aperture", "eye": (3.5, -5.7, 2.9), "target": (0, 2, 2.43), "fov": 40},
    {
        "id": "rock_gap",
        "eye": (-4.27, -5.80, 1.33),
        "target": (-2.50, -2.39, 0.67),
        "fov": 32,
    },
    {
        "id": "rock_throat",
        "eye": (-2.85, -4.8, 3.65),
        "target": (-2.51, -2.25, 0.43),
        "fov": 33,
    },
    {
        "id": "rock_growth",
        "eye": (-2.86, -5.37, 2.12),
        "target": (-2.48, -2.31, 0.58),
        "fov": 52,
    },
    {
        "id": "rock_root",
        "eye": (-1.53, -4.75, 0.72),
        "target": (-2.53, -3.51, 0.19),
        "fov": 35,
    },
    {
        "id": "aperture_growth",
        "eye": (2.65, -4.80, 2.70),
        "target": (0.09, 1.16, 1.55),
        "fov": 45,
    },
    {
        "id": "aperture_exit",
        "eye": (3.52, 5.88, 2.89),
        "target": (0.08, 1.91, 1.99),
        "fov": 41,
    },
    {
        "id": "wall_growth",
        "eye": (4.87, -2.12, 3.05),
        "target": (2.79, 1.72, 2.28),
        "fov": 50,
    },
    {
        "id": "moss_ledge",
        "eye": (4.72, -0.27, 1.08),
        "target": (3.80, 1.02, 0.52),
        "fov": 43,
    },
]


def generate(directory, variant, *, diagnostic=False, height_at=height):
    """Write deterministic local GLBs and return review facts about the growth."""
    if variant not in ("base", "rock-moved", "window-closed", "mosaic"):
        raise ValueError(f"Unknown garden variant {variant!r}")
    directory = Path(directory)
    rock_path, rocks, window_path, frame = route_inputs(variant)
    rock = route("rock-shoot", [rock_path], 0.06, 0.010, rocks)
    window = route(
        "window-limb", [window_path], 0.102, 0.035, frame, required=not diagnostic
    )

    garden = Mesh()
    ground(garden, random.Random(97), height_at)
    garden.feature = "masonry"
    masonry(garden, random.Random(31), variant == "window-closed", height_at)
    receivers = wall_receivers(garden)
    attachments, moss_contacts = moss_and_ivy(garden, receivers)
    underplanting(garden, height_at)
    trail_specimens(garden, rocks, rock, window)

    bent_origin = ground_point(*BENT, height_at=height_at)
    control_origin = ground_point(*CONTROL, height_at=height_at)
    grade, aspect = terrain_grade(BENT, height_at)
    bent_axes = site_specimen_axes(grade, aspect)
    control_axes = site_specimen_axes(*terrain_grade(CONTROL, height_at))
    style = "mosaic" if variant == "mosaic" else "natural"
    specimen(garden, "slope-tree", bent_axes, bent_origin, style, 17, 1.28)
    specimen(garden, "flat-control", control_axes, control_origin, style, 23, 1.21)
    for name, origin in [("slope-tree", bent_origin), ("flat-control", control_origin)]:
        garden.feature = f"{name}.roots"
        collar = (0, 0, 0.22)
        if name == "slope-tree" and grade > MIN_SWEEP_GRADE:
            collar = add(mul(bent_axes[0].points[1], 0.40), (0, 0, 0.046))
        for i in range(7):
            angle = math.tau * i / 7
            ray = math.cos(angle), math.sin(angle), 0
            mid = add(origin, mul(ray, 0.27))
            end = add(origin, mul(ray, 0.64 + 0.14 * (i % 3)))
            points = (
                add(origin, collar),
                ground_point(*mid[:2], 0.065, height_at=height_at),
                ground_point(*end[:2], -0.025, height_at=height_at),
            )
            tube(garden, points, (0.095, 0.067, 0.01), BARK, sides=6)

    grove = Mesh()
    specimen(
        grove, "grove-tree", tree(seed=27, height=3.40), (0, 0, 0), "natural", 27, 0.75
    )
    # The loose foreground clumps frame a pocket of meadow behind the arch.
    grove_layout = (
        (-8.5, 0.6, 1.22),
        (-10.8, 2.5, 1.63),
        (-8.7, 4.0, 1.38),
        (-11.8, 6.1, 1.44),
        (-7.1, 7.2, 1.07),
        (-10.1, 8.2, 1.58),
        (-5.0, 8.9, 0.98),
        (-8.3, 11.4, 1.42),
        (-6.2, 12.3, 1.19),
        (-10.9, 12.8, 1.73),
        (-13.7, 10.5, 1.67),
        (-15.1, 7.3, 1.30),
        (8.2, 2.4, 1.35),
        (10.7, 3.7, 1.63),
        (9.1, 6.6, 1.09),
        (12.9, 7.5, 1.62),
        (7.1, 8.4, 1.07),
        (10.3, 9.8, 1.69),
        (7.6, 12.3, 1.56),
        (12.7, 12.0, 1.73),
        (15.1, 10.4, 1.64),
        (-17.2, 17.8, 1.71),
        (-13.7, 17.1, 1.83),
        (-10.2, 18.4, 2.01),
        (-7.5, 17.0, 1.77),
        (-4.6, 16.3, 1.52),
        (-2.7, 19.6, 1.98),
        (0.9, 21.9, 2.15),
        (3.9, 18.9, 1.76),
        (6.6, 17.0, 1.93),
        (10.2, 17.6, 1.75),
        (14.6, 17.4, 2.11),
        (18.4, 14.6, 1.70),
        (-16.8, 22.4, 2.09),
        (-11.1, 23.2, 2.21),
        (-5.9, 24.9, 2.13),
        (4.7, 24.6, 2.19),
        (11.8, 22.7, 2.02),
        (17.6, 22.0, 2.07),
    )
    placements = [ground_point(x, y, height_at=height_at) for x, y, _ in grove_layout]
    scales = [scale for _, _, scale in grove_layout]
    directory.mkdir(parents=True, exist_ok=True)
    garden.write(directory / "garden.glb")
    grove.write(directory / "grove_tree.glb")

    bent_skeleton = [asdict(axis) for axis in bent_axes]
    control_skeleton = [asdict(axis) for axis in control_axes]
    return {
        "models": [
            {"id": "garden", "file": "garden.glb", "position": (0, 0, 0)},
            {
                "id": "grove_tree",
                "file": "grove_tree.glb",
                "placements": placements,
                "scales": scales,
            },
        ],
        "cameras": CAMERAS,
        "growth": {
            "foliage_style": style,
            "skeleton_digest": digest([bent_skeleton, control_skeleton]),
            "flat_control_digest": digest(control_skeleton),
            "ivy_digest": digest(attachments),
            "ivy_attachments": attachments,
            "moss_attachments": moss_contacts,
            "slope_tree": {
                "origin": bent_origin,
                "trunk": bent_skeleton[0],
                "slope_degrees": round(grade, 6),
                "downhill_xy": [round(component, 6) for component in aspect],
                "guide_applied": grade > MIN_SWEEP_GRADE,
            },
            "flat_control": {"origin": control_origin, "trunk": control_skeleton[0]},
            "rock": {
                "route": asdict(rock),
                "obstacles": [asdict(box) for box in rocks],
                "paths": [rock_path],
                "radius": 0.06,
                "clearance": 0.010,
                "gap_m": round(rocks[1].low[0] - rocks[0].high[0], 3),
            },
            "window": {
                "route": asdict(window),
                "obstacles": [asdict(box) for box in frame],
                "paths": [window_path],
                "radius": 0.102,
                "clearance": 0.035,
            },
        },
    }
