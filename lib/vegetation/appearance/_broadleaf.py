"""Foliage treatments for metre-based broadleaf axes."""

import math
import random
from itertools import pairwise

from ._bark_collars import Tube, refine_collar
from ._junctions import JunctionMesh
from ._mesh import UP, Mesh, add, cross, mix, mul, shade, sub, unit
from .materials import (
    BARK_ACROSS_M,
    BARK_ALONG_M,
    BARK_SURFACE,
    LEAF_SURFACE,
    NATURAL_BARK_ACROSS_M,
    NATURAL_BARK_ALONG_M,
    NATURAL_BARK_SURFACE,
    bind_vegetation_materials,
    leaf_tile,
)

BARK_DARK = (0.083, 0.057, 0.039)
BARK_LIGHT = (0.266, 0.187, 0.125)
LIVING_BARK = (0.153, 0.184, 0.087)
CROWN_SHADOW = (0.062, 0.148, 0.046)
CROWN_MIDDLE = (0.157, 0.282, 0.074)
CROWN_LIGHT = (0.340, 0.457, 0.137)
CROWN_COOL = (0.078, 0.233, 0.105)


def _clamp(value):
    return min(1.0, max(0.0, value))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _wood(mesh, axis, scale, rng, *, surface=None, collar=False):
    """Follow the axis with continuous longitudinal bark fissures."""
    widest = max(axis.radii) / scale
    sides = 24 if widest > 0.20 else 12 if widest > 0.055 else 6
    bark_widths = [rng.uniform(0.6, 1.40) for _ in range(sides)]
    phase = rng.uniform(0, math.tau)
    points = [axis.points[0]]
    radii = [axis.radii[0]]
    for index, (low, high) in enumerate(pairwise(axis.points)):
        steps = (
            max(1, math.ceil(math.dist(low, high) / (0.22 * scale)))
            if sides == 24
            else 1
        )
        for step in range(1, steps + 1):
            t = step / steps
            points.append(mix(low, high, t))
            radii.append(axis.radii[index] * (1 - t) + axis.radii[index + 1] * t)
    rings = []
    ridge_levels = []
    stations = [0.0]
    natural = surface == NATURAL_BARK_SURFACE
    across_m = NATURAL_BARK_ACROSS_M if natural else BARK_ACROSS_M
    along_m = NATURAL_BARK_ALONG_M if natural else BARK_ALONG_M
    # Fit whole tiles to the mean end circumference. Sharing this repeat count
    # along the axis keeps the texture continuous through both taper and the seam.
    across_repeats = max(
        1, round(math.pi * (axis.radii[0] + axis.radii[-1]) / across_m)
    )
    # Every axis owns its tube keys. Seam duplicates share their ring vertex
    # with the other side of the seam, while the terminal cap has no keys.
    tube = object()
    along = 0
    east = None
    trunk = axis.parent is None
    for index, (point, radius) in enumerate(zip(points, radii)):
        tangent = unit(
            sub(points[min(index + 1, len(points) - 1)], points[max(0, index - 1)])
        )
        if east is None or abs(_dot(east, tangent)) > 0.99:
            east = unit(cross((0, 1, 0) if abs(tangent[2]) > 0.8 else UP, tangent))
        else:
            east = unit(sub(east, mul(tangent, _dot(east, tangent))))
        north = cross(tangent, east)
        if index:
            distance = math.dist(point, points[index - 1])
            along += distance / scale
            stations.append(stations[-1] + distance / along_m)
        ring = []
        levels = []
        for side, width in enumerate(bark_widths):
            angle = math.tau * side / sides + phase
            angle += 0.047 * math.sin(2.13 * along + angle * 3) + 0.024 * math.sin(
                along * 5.6 + angle * 7
            )
            base_lobes = (
                0.15 * math.cos(angle * 5 + phase) * math.exp(-along * 1.8)
                if trunk
                else 0
            )
            furrow = 0.020 + 0.057 * (sides >= 12)
            grain = width + 0.23 * math.sin(along * 3.1 + 4 * angle)
            rib = 1 + base_lobes + furrow * (grain if side % 3 else -grain)
            offset = add(mul(east, math.cos(angle)), mul(north, math.sin(angle)))
            ring.append(add(point, mul(offset, radius * rib)))
            levels.append(
                _clamp(0.27 + 0.43 * width + 0.14 * math.sin(along * 2.37 + angle * 4))
            )
        rings.append(ring)
        ridge_levels.append(levels)

    if collar:
        points, rings, ridge_levels, stations = refine_collar(
            points, rings, ridge_levels, stations, scale
        )

    offsets = []
    for index, (low, high) in enumerate(pairwise(rings)):
        if natural:
            offsets.append(_wood_vertex_count(mesh, surface))
        z = points[index][2] / scale
        for side in range(sides):
            neighbor = (side + 1) % sides
            brightness = (
                ridge_levels[index][side] + ridge_levels[index][neighbor]
            ) * 0.5
            if sides >= 12 and side % 3 == 0:
                brightness *= 0.66
            moss = _clamp((0.96 - z) * (0.48 + 0.39 * math.sin(side * 0.97 + phase)))
            vertices = (low[side], low[neighbor], high[neighbor], high[side])
            if surface is not None:
                u0, u1 = (
                    side * across_repeats / sides,
                    (side + 1) * across_repeats / sides,
                )
                v0, v1 = -stations[index], -stations[index + 1]
                ridge_shade = 0.81 * (0.83 + 0.22 * brightness)
                bark_shade = ridge_shade * (1 - moss) + 0.65 * moss
                mesh.face(
                    vertices,
                    (bark_shade,) * 3,
                    surface=surface,
                    smooth=(
                        (tube, index, side),
                        (tube, index, neighbor),
                        (tube, index + 1, neighbor),
                        (tube, index + 1, side),
                    ),
                    uvs=((u0, v0), (u1, v0), (u1, v1), (u0, v1)),
                )
            else:
                color = mix(BARK_DARK, BARK_LIGHT, brightness)
                mesh.face(vertices, mix(color, LIVING_BARK, moss))
    if natural:
        offsets.append(_wood_vertex_count(mesh, surface))
    cap_color = mix(BARK_DARK, BARK_LIGHT, 0.56)
    if surface is not None:
        center = points[-1]
        uvs = [
            (
                _dot(sub(p, center), east) / across_m,
                _dot(sub(p, center), north) / along_m,
            )
            for p in rings[-1]
        ]
        mesh.face(rings[-1], (0.78, 0.78, 0.78), surface=surface, uvs=uvs)
    else:
        mesh.face(rings[-1], cap_color)
    if natural:
        return Tube(axis, sides, stations, offsets, across_repeats)


def _wood_vertex_count(mesh, surface):
    stream = mesh.streams.get((mesh.feature, surface))
    return len(stream[0]) // 3 if stream is not None else 0


# Each half of the fine blade runs from base to tip across three shallow lobes.
LOBES = (
    (-0.49, 0),
    (-0.22, 0.32),
    (-0.10, 0.24),
    (0.08, 0.44),
    (0.25, 0.30),
    (0.50, 0),
)


def _blade(mesh, center, headings, length, width, color, fine, rng):
    direction, sideways, normal = headings
    fold = length * rng.uniform(0.045, 0.089)
    if fine:
        ridge = add(add(center, mul(direction, -0.06 * length)), mul(normal, fold))
        for sign in (-1, 1):
            edge = [
                add(
                    add(center, mul(direction, along * length)),
                    mul(sideways, sign * half * width * rng.uniform(0.85, 1.15)),
                )
                for along, half in LOBES
            ]
            tint = shade(color, 0.93 if sign < 0 else 1)
            for a, b in pairwise(edge):
                mesh.face(
                    (a, b, ridge) if sign < 0 else (b, a, ridge), tint, foliage=True
                )
        return

    # Two folded faces with a hexagonal perimeter. Variable shoulders soften
    # the outline at distance while the crease carries the light at leaf scale.
    left = add(center, mul(direction, -0.5 * length))
    right = add(center, mul(direction, 0.5 * length))
    for sign in (-1, 1):
        edge = [
            add(
                add(center, mul(direction, along * length)),
                add(
                    mul(sideways, sign * half * width * rng.uniform(0.8, 1.2)),
                    mul(normal, -fold),
                ),
            )
            for along, half in ((-0.22, 0.39), (0.18, 0.44))
        ]
        perimeter = (left, *edge, right)
        mesh.face(
            perimeter if sign < 0 else perimeter[::-1],
            shade(color, 0.92 if sign < 0 else 1),
            foliage=True,
        )


def _cluster_color(point, scale, rng):
    x, y, z = mul(point, 1 / scale)
    accent = 0.5 + 0.5 * math.sin(x * 0.59 + y * 0.72 + 0.60)
    lit = _clamp((z - 3.65) * 0.16 + 0.25 * accent + rng.uniform(-0.08, 0.08))
    middle = mix(CROWN_MIDDLE, CROWN_COOL, 0.46 * (1 - accent))
    return mix(mix(CROWN_SHADOW, middle, 0.82), CROWN_LIGHT, lit)


def _cards(mesh, center, fan, crossfan, size, cross_width, tint, rng):
    # Add steeper sprays between the three flatter fans so the crown
    # retains coverage from below and at eye level.
    for turn, pitch in ((-1, 0), (0, 0), (1, 0), (-0.58, 0.72), (0.58, -0.63)):
        direction = unit(
            add(
                fan,
                add(
                    mul(crossfan, turn * rng.uniform(0.48, 0.92)),
                    mul(UP, pitch + rng.uniform(-0.40, 0.38)),
                ),
            )
        )
        side = unit(add(cross(UP, direction), mul(UP, rng.uniform(-0.42, 0.42))))
        normal = unit(cross(direction, side))
        point = add(
            center,
            add(
                mul(crossfan, turn * cross_width * 0.33),
                mul(UP, size * rng.uniform(-0.20, 0.20)),
            ),
        )
        root = add(point, mul(direction, -size * rng.uniform(0.60, 0.74)))
        tip = add(point, mul(direction, size * rng.uniform(0.66, 0.84)))
        spread = mul(side, cross_width * rng.uniform(0.67, 0.81))
        crease = mul(normal, size * rng.uniform(0.065, 0.13))
        root_crease, tip_crease = add(root, crease), add(tip, crease)
        u0, v0, u1, v1 = leaf_tile(rng.randrange(4))
        mid = (u0 + u1) * 0.5
        # Both folds face the same way and share one continuous atlas image.
        color = shade(mix(tint, (0.34, 0.58, 0.21), 0.52), rng.uniform(0.90, 1.16))
        mesh.face(
            (sub(tip, spread), tip_crease, root_crease, sub(root, spread)),
            color,
            surface=LEAF_SURFACE,
            uvs=((u0, v0), (mid, v0), (mid, v1), (u0, v1)),
        )
        mesh.face(
            (tip_crease, add(tip, spread), add(root, spread), root_crease),
            color,
            surface=LEAF_SURFACE,
            uvs=((mid, v0), (u1, v0), (u1, v1), (mid, v1)),
        )


def _foliage(mesh, axis, scale, seed, fine, *, cards=False):
    placement = random.Random(f"{seed}:{axis.id}:sprays")
    detail = "cards" if cards else "fine" if fine else "stylized"
    leaves = random.Random(f"{seed}:{axis.id}:{detail}")
    span = math.dist(axis.points[0], axis.points[-1]) / scale
    # Sprays follow the rising tips with inner space open around the large forks.
    # Identical spray anchors keep both treatments under the same crown envelope.
    for index, (a, b) in enumerate(pairwise(axis.points)):
        delta = sub(b, a)
        tangent = unit((delta[0], delta[1], delta[2] * 0.39))
        side = unit(cross(UP, tangent))
        size = scale * placement.uniform(0.82, 1.18) * (0.61 + min(span, 1.7) * 0.19)
        spray_width = size * placement.uniform(0.66, 0.95)
        open_fork = index == 0 and placement.random() < 0.43
        anchor = mix(a, b, placement.uniform(0.65, 0.98))
        x, y, z = mul(anchor, 1 / scale)
        # Bring the sprays a short distance toward the rounded crown profile.
        canopy = 7.5 - 0.17 * (x * x + y * y)
        lift = 0.25 * math.tanh(canopy - z)
        color = _cluster_color(anchor, scale, placement)
        if open_fork:
            continue
        for turn in (-1, 1):
            fan = unit(
                add(
                    mul(tangent, placement.uniform(0.62, 1.0)),
                    mul(side, turn * placement.uniform(0.42, 1.16)),
                )
            )
            crossfan = unit(cross(UP, fan))
            center = add(
                anchor,
                add(
                    mul(fan, size * placement.uniform(0.15, 0.40)),
                    mul(UP, size * placement.uniform(-0.14, 0.12) + lift * scale),
                ),
            )
            cross_width = spray_width * placement.uniform(0.58, 1.13)
            tint = shade(color, placement.uniform(0.87, 1.12))
            if cards:
                _cards(mesh, center, fan, crossfan, size, cross_width, tint, leaves)
                continue
            number = 36 if fine else 15
            for _ in range(number):
                angle = leaves.uniform(0, math.tau)
                distance = leaves.random() ** 0.58
                along, lateral = math.cos(angle) * distance, math.sin(angle) * distance
                point = add(
                    center,
                    add(
                        mul(fan, size * along * 0.78),
                        mul(crossfan, cross_width * lateral),
                    ),
                )
                relief = (
                    size * leaves.uniform(-0.23, 0.25)
                    - size * (along * along + lateral * lateral) * 0.19
                )
                point = add(point, mul(UP, relief))
                azimuth = angle + leaves.uniform(-0.8, 0.8)
                vector = unit(
                    add(mul(fan, math.cos(azimuth)), mul(crossfan, math.sin(azimuth)))
                )
                direction = unit(add(vector, mul(UP, leaves.uniform(-0.83, 0.72))))
                across = unit(
                    add(cross(UP, vector), mul(UP, leaves.uniform(-0.7, 0.7)))
                )
                normal = unit(cross(direction, across))
                width = (
                    leaves.uniform(0.56, 0.83) if fine else leaves.uniform(0.79, 1.17)
                )
                length = (
                    leaves.uniform(0.123, 0.224) if fine else leaves.uniform(0.24, 0.45)
                )
                length *= 1.1 - 0.21 * distance
                light = 1.02 + relief * 0.32 / scale
                blade_color = shade(tint, light * leaves.uniform(0.84, 1.17))
                _blade(
                    mesh,
                    point,
                    (direction, across, normal),
                    length * scale,
                    length * scale * width,
                    blade_color,
                    fine,
                    leaves,
                )


def broadleaf_model(axes, *, seed=17, look="natural", bark_tint=None):
    """Build a broadleaf GLB model from authored axes in Z-up metres.

    The natural and leaf-cards looks use spray cards with textured bark. An optional
    sRGB #RRGGBB bark tint applies to either textured look. Write the model with
    ``model.write(path)``.
    """
    if look not in {"natural", "stylized", "fine-leaf", "leaf-cards"}:
        raise ValueError(
            "look must be 'natural', 'stylized', 'fine-leaf' or 'leaf-cards'"
        )
    surface = {"natural": NATURAL_BARK_SURFACE, "leaf-cards": BARK_SURFACE}.get(look)
    cards = surface is not None
    if bark_tint is not None and not cards:
        raise ValueError("bark tint requires look='natural' or look='leaf-cards'")
    axes = tuple(axes)
    scale = max(point[2] for axis in axes for point in axis.points) / 8
    mesh = JunctionMesh(scale) if look == "natural" else Mesh()
    if cards:
        bind_vegetation_materials(mesh, surface, LEAF_SURFACE, bark_tint=bark_tint)
    mesh.feature = "broadleaf-wood"
    leaders = {axis.id for axis in axes if axis.parent is None}
    for axis in axes:
        tube = _wood(
            mesh,
            axis,
            scale,
            random.Random(f"{seed}:{axis.id}:bark"),
            surface=surface,
            collar=look == "natural"
            and axis.parent in leaders
            and axis.radii[0] >= scale * 0.12,
        )
        if tube is not None:
            mesh.tubes[axis.id] = tube

    if isinstance(mesh, JunctionMesh):
        mesh.shape_collars()

    mesh.feature = f"broadleaf-foliage-{look}"
    for axis in axes:
        if "/twig-" in axis.id:
            _foliage(mesh, axis, scale, seed, look == "fine-leaf", cards=cards)
    return mesh
