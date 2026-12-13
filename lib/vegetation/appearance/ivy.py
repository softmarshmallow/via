"""Surface-attached ivy stems and blades for offline, Z-up metre-scale baking."""

import math
import random
from itertools import pairwise

from ..growth.climbing import Climber
from ._mesh import UP, Mesh, add, cross, dot, mix, mul, shade, sub, tube, unit
from .materials import (
    IVY_COLOR,
    IVY_NEUTRAL,
    LEAF_TISSUE_SURFACE,
    bind_vegetation_materials,
    leaf_tile,
)

STAGES = ("baseline", "foliage", "branched", "final")
LEAF_FINISHES = ("matte", "flat-control", "balanced-tissue", "scanned", "tintable")
SURFACES = {
    "legacy-tissue": LEAF_TISSUE_SURFACE,
    "balanced-tissue": LEAF_TISSUE_SURFACE,
    "scanned": IVY_COLOR,
    "tintable": IVY_NEUTRAL,
}
X, Y = (1, 0, 0), (0, 1, 0)


def stem(mesh, axis, sides=10):
    """Transport a ring frame without rotating the bark at heading changes."""
    east, previous = X, None
    for i, (point, radius) in enumerate(zip(axis.points, axis.radii)):
        tangent = unit(
            sub(
                axis.points[min(i + 1, len(axis.points) - 1)],
                axis.points[max(i - 1, 0)],
            )
        )
        if abs(dot(tangent, east)) > 0.99:
            east = min((X, Y, UP), key=lambda e: abs(dot(e, tangent)))
        east = unit(sub(east, mul(tangent, dot(east, tangent))))
        north = cross(tangent, east)
        ring = [
            add(
                point,
                add(mul(east, radius * math.cos(t)), mul(north, radius * math.sin(t))),
            )
            for t in (math.tau * j / sides for j in range(sides))
        ]
        color = (0.096, 0.046, 0.021) if axis.parent is None else (0.129, 0.062, 0.028)
        if previous is None:
            mesh.face(ring[::-1], color)
        else:
            for j in range(sides):
                mesh.face(
                    (previous[j - 1], previous[j], ring[j], ring[j - 1]),
                    shade(color, 0.81 + 0.08 * (j % 4)),
                )
        previous = ring
    mesh.face(previous, color)


def blade(mesh, base, normal, side, length, rgb, rng):
    """A palmate, folded lamina with two shorter basal lobes and three long tips."""
    across = cross(UP, normal)
    angle = side * rng.uniform(-0.64, 1.95)
    mid = add(mul(across, math.sin(angle)), mul(UP, -math.cos(angle)))
    lateral = cross(mid, normal)
    width = rng.uniform(0.81, 1.26)
    curl = rng.uniform(-0.18, 0.35)

    def point(x, y, fold):
        return add(
            base,
            mul(
                add(
                    add(mul(mid, y), mul(lateral, width * x)),
                    mul(normal, fold + curl * y * y),
                ),
                length,
            ),
        )

    center = point(0, 0.32, 0.115)
    contour = [
        (0, 0, 0),
        (0.17, -0.09, 0.025),
        (0.44, -0.04, 0.04),
        (0.31, 0.18, 0.07),
        (0.56, 0.41, -0.03),
        (0.28, 0.44, 0.02),
        (0.19, 0.64, 0.06),
        (0, 1, 0),
    ]
    for sign in (-1, 1):
        outline = [point(sign * x, y, z) for x, y, z in contour]
        for i, (a, b) in enumerate(pairwise(outline)):
            mesh.face(
                (center, a, b) if sign == 1 else (center, b, a),
                shade(rgb, (0.88 + 0.035 * i) * (1 + 0.06 * sign)),
                foliage=True,
            )
    vein = shade(rgb, 1.68)
    for v in (base, point(0, 0.94, 0.025)):
        mesh.face(
            (point(-0.013, 0.32, 0.12), point(0.013, 0.32, 0.12), v), vein, foliage=True
        )


class Leaf:
    """Stage the petiole and blade together, so a cutout never leaves a stub."""

    def __init__(self):
        self.faces = []

    def face(self, vertices, color, foliage=False, **attributes):
        self.faces.append((vertices, color, foliage, attributes))

    def emit(self, mesh, exclusions):
        # Conservative polygon bounds, evaluated in the author's Z-up frame.
        # Dropping the whole leaf leaves the random stream of its neighbours intact.
        for vertices, *_ in self.faces:
            bounds = [(min(axis), max(axis)) for axis in zip(*vertices)]
            for box in exclusions:
                if all(
                    low <= b and high >= a
                    for (a, b), low, high in zip(bounds, box.low, box.high)
                ):
                    return False
        for vertices, color, foliage, attributes in self.faces:
            mesh.face(vertices, color, foliage=foliage, **attributes)
        return True


def baseline(plant, autumn=False, *, exclusions=()):
    wood, foliage = Mesh(), Mesh()
    counts = {}
    for axis in plant.axes:
        counts[axis.id] = 0
        if len(axis.points) < 2:
            continue
        wood.feature = foliage.feature = axis.id
        stem(wood, axis)
        rng = random.Random(f"leaves-{axis.id}")
        contacts = plant.contacts[axis.id]
        side = 1
        offset = 0.17 if axis.parent is None else 0.04
        for i, (a, b) in enumerate(pairwise(axis.points)):
            span = math.dist(a, b)
            contact = contacts[i + 1] or contacts[i]
            normal = contact.normal
            while offset < span:
                p = mix(a, b, offset / span)
                side *= -1
                size = rng.uniform(0.090, 0.175)
                if i == len(axis.points) - 2:
                    size *= 0.72
                tip = add(
                    p,
                    add(
                        mul(normal, rng.uniform(0.043, 0.103)),
                        mul(cross(UP, normal), side * rng.uniform(-0.008, 0.118)),
                    ),
                )
                leaf = Leaf()
                tube(leaf, (p, tip), (0.0023, 0.0016), (0.114, 0.145, 0.028), 5)
                young = rng.random() < 0.18 or i == len(axis.points) - 2
                rgb = (0.070, 0.215, 0.041) if young else (0.015, 0.092, 0.040)
                if autumn:
                    rgb = (0.52, 0.132, 0.022) if young else (0.29, 0.042, 0.014)
                blade(
                    leaf,
                    tip,
                    normal,
                    side,
                    size,
                    shade(rgb, rng.uniform(0.68, 1.45)),
                    rng,
                )
                counts[axis.id] += leaf.emit(foliage, exclusions)
                offset += rng.uniform(0.018, 0.052)
            offset -= span
    return wood, foliage, counts


def leaf_color(rgb, finish):
    """Compensate sRGB texture means in linear light before RGBA8 encoding."""
    if finish == "balanced-tissue":
        return shade(rgb, 1 / 0.513)
    if finish in ("tintable", "atlas"):
        return shade(rgb, 1 / 0.50443)
    if finish == "scanned":
        # Preserve the scan hue. Only the scalar exposure varies with the fan.
        luminance = dot(rgb, (0.2126, 0.7152, 0.0722))
        return (luminance / 0.24577,) * 3
    return rgb


def lamina(
    leaf, base, normal, side, size, rgb, rng, finish, tile, game, blade_width, lobed
):
    """A cupped, three- or five-lobed blade with a continuous ridge from petiole to tip."""
    angle = side * rng.uniform(-0.36, 1.62)
    mid = add(mul(cross(UP, normal), math.sin(angle)), mul(UP, -math.cos(angle)))
    lateral = cross(mid, normal)
    width = rng.uniform(0.89, 1.18) * blade_width
    pitch = rng.uniform(-0.14, 0.32)
    roll = rng.uniform(-0.37, 0.37)
    curl = rng.uniform(-0.14, 0.30)
    twist = rng.uniform(-0.32, 0.32)
    # Deeply cut blades carry another pair of lobes near the stalk.
    five = rng.random() < 0.44 or lobed
    cut = rng.uniform(0.07, 0.17) if five else rng.uniform(0.01, 0.09)
    sweep = rng.uniform(-0.13, 0.13)

    def point(x, y, height):
        z = height + pitch * y + roll * x + curl * y * y + twist * x * y
        offset = add(mul(mid, y), mul(lateral, width * x + sweep * y * y))
        position = add(base, mul(add(offset, mul(normal, z)), size))
        u, v = 0.5 + 0.72 * x, 0.88 - 0.86 * y
        if finish in ("scanned", "tintable", "atlas"):
            u0, v0, u1, v1 = leaf_tile(tile)
            u, v = u0 + u * (u1 - u0), v0 + v * (v1 - v0)
        return position, (u, v)

    # Model the vein as part of the blade so it cannot float or z-fight.
    # Smooth together only corners sharing the same position and tissue.
    root, ridge, tip = point(0, 0, 0), point(0, 0.32, 0.109), point(0, 1, 0)
    for sign in (-1, 1):
        half = sign * rng.uniform(0.90, 1.09)
        shoulder = rng.uniform(0.30, 0.40)
        notch = cut * rng.uniform(0.72, 1.11)
        edge = [
            root,
            point(half * 0.13, -0.09, 0.032),
            point(half * 0.27, -0.11, 0.036),
            point(half * 0.40, -0.06, 0.018),
            point(half * (0.51 if five else 0.47), 0.02, -0.015),
            point(half * (0.51 - notch if five else 0.51), 0.14, 0.026),
            point(half * 0.56, 0.23, 0.018),
            point(half * 0.61, shoulder, -0.025),
            point(half * 0.54, 0.42, 0.018),
            point(half * (0.47 - notch), 0.49, 0.045),
            point(half * (0.37 - notch * 0.52), 0.61, 0.064),
            point(half * 0.22, 0.76, 0.054),
            point(half * 0.10, 0.88, 0.023),
            tip,
        ]
        if game:
            # Keep the basal lobe and its inward cut together on the wider fan.
            indices = (0, 4, 5, 7, 9, -1) if lobed else (0, 3, 7, 9, -1)
            arc = [edge[i] for i in indices]
            for a, b in pairwise(arc):
                vertices, uvs = zip(ridge, a, b) if sign == 1 else zip(ridge, b, a)
                leaf.face(
                    vertices,
                    leaf_color(rgb, finish),
                    foliage=True,
                    surface=SURFACES.get(finish),
                    uvs=uvs,
                    smooth=[(v, sign) for v in vertices],
                )
            continue
        center = point(sign * 0.013, 0.32, 0.105)
        ring = [ridge, *edge, ridge]
        for i, (a, b) in enumerate(pairwise(ring)):
            rib = i in (0, len(edge))
            # Keep the split normal on the physical ridge in every treatment.
            # The study controls omit the old painted stripe on that ridge.
            gain = 0.83 + 0.026 * i
            if rib:
                gain = 1.95 if finish in ("matte", "legacy-tissue") else 1.0
            vertices, uvs = zip(center, a, b) if sign == 1 else zip(center, b, a)
            leaf.face(
                vertices,
                leaf_color(shade(rgb, gain), finish),
                foliage=True,
                surface=SURFACES.get(finish),
                uvs=uvs,
                smooth=[(v, rib) for v in vertices],
            )


def patches(axis, contacts, seed, density):
    """Scatter connected fans along arclength, with a thinning terminal run."""
    rng = random.Random(f"patches-{seed}-{axis.id}")
    spans = [math.dist(a, b) for a, b in pairwise(axis.points)]
    length = sum(spans)
    # Reserve a bare collar at the root. Keep the runner proportional on short shoots.
    start = min(length * 0.2, 0.21 if axis.parent is None else 0.06)
    runner = min(length * 0.42, rng.uniform(0.24, 0.49))
    mature = length - start - runner
    # One leaf budget per shoot. Gaps redistribute its leaves into neighbouring
    # fans instead of increasing the density of the whole plant.
    groups = max(1, round(mature / rng.uniform(0.56, 0.92)))
    cell = mature / groups
    count = round(length * 28 * density)
    tips = min(count, round(runner * 15 * density))
    i, distance = 0, 0.0
    normal = contacts[0].normal
    for index in range(groups + 1):
        young = index == groups
        if young:
            low, width, number = length - runner, runner, tips
        else:
            width = cell * rng.uniform(0.41, 0.83)
            low = start + index * cell + rng.random() * (cell - width)
            number = round((index + 1) * (count - tips) / groups) - round(
                index * (count - tips) / groups
            )
        scale = rng.uniform(0.81, 1.18)
        bias = rng.uniform(-0.61, 0.61)
        tone = rng.random()
        for j in range(number):
            t = (j + rng.uniform(0.12, 0.88)) / number
            position = low + width * t
            while i + 1 < len(spans) and position >= distance + spans[i]:
                distance += spans[i]
                i += 1
                if contacts[i]:
                    normal = contacts[i].normal
            a, b = axis.points[i : i + 2]
            origin = mix(a, b, (position - distance) / spans[i])
            # Fan out across the *shoot*, including where it runs horizontally.
            transverse = unit(cross(sub(b, a), normal))
            side = 1 if j % 2 else -1
            fullness = 0.61 - 0.37 * t if young else scale * (0.73 + 1.26 * t * (1 - t))
            spread = fullness * (side * rng.uniform(0.01, 0.155) + bias * 0.095)
            standoff = fullness * rng.uniform(0.048, 0.144)
            tip = add(origin, add(mul(transverse, spread), mul(normal, standoff)))
            size = fullness * rng.uniform(0.116, 0.211)
            yield origin, tip, normal, side, size, tone, t if young else 0.0


def resolve_finish(stage, autumn, leaf_surface, leaf_finish):
    if leaf_surface and leaf_finish is not None:
        raise ValueError("Choose either --leaf-surface or --leaf-finish")
    if stage != "final" and (leaf_surface or leaf_finish is not None):
        flag = "--leaf-surface" if leaf_surface else "--leaf-finish"
        raise ValueError(f"{flag} requires --stage final")
    if leaf_finish is not None and leaf_finish not in (*LEAF_FINISHES, "atlas"):
        raise ValueError(f"Unknown leaf finish: {leaf_finish}")
    if autumn and leaf_finish == "scanned":
        raise ValueError("Use --leaf-finish tintable for autumn scan pigments")
    if stage != "final":
        return None
    return "legacy-tissue" if leaf_surface else leaf_finish or "tintable"


def dress(
    plant,
    autumn=False,
    *,
    exclusions=(),
    stage="final",
    leaf_surface=False,
    leaf_finish=None,
    seed=1,
    detail="full",
    density=1.0,
    blade_scale=1.0,
    blade_width=1.0,
    lobed=False,
    _combined=None,
):
    """Build independent wood and foliage meshes and per-axis leaf counts."""
    if detail not in ("full", "game") or stage not in STAGES:
        raise ValueError("Unknown detail or stage")
    if not 0 < density <= 1:
        raise ValueError("Density must be in (0, 1]")
    if not all(
        math.isfinite(value) and value > 0 for value in (blade_scale, blade_width)
    ):
        raise ValueError("Blade dimensions must be positive and finite")
    game = detail == "game"
    if stage != "final" and (
        game or density != 1 or blade_scale != 1 or blade_width != 1 or lobed
    ):
        raise ValueError("Blade and density controls require the final stage")
    finish = resolve_finish(stage, autumn, leaf_surface, leaf_finish)
    if stage == "baseline":
        return baseline(plant, autumn, exclusions=exclusions)
    wood, foliage = (Mesh(), Mesh()) if _combined is None else (_combined, _combined)
    surface = SURFACES.get(finish)
    if surface and surface not in foliage.materials:
        bind_vegetation_materials(foliage, surface)
        if finish != "legacy-tissue":
            # Match the untextured Mesh foliage material for the study.
            foliage.materials[surface]["pbrMetallicRoughness"]["roughnessFactor"] = 0.93
    counts = {}
    for axis in plant.axes:
        counts[axis.id] = 0
        if len(axis.points) < 2:
            continue
        wood.feature = foliage.feature = axis.id if _combined is None else "ivy"
        stem(wood, axis, 4 if game else 10)
        rng = random.Random(f"blades-{seed}-{axis.id}")
        sites = patches(axis, plant.contacts[axis.id], seed, density)
        tiles = random.Random(f"atlas-{seed}-{axis.id}")
        for p, tip, normal, side, size, tone, flush in sites:
            leaf = Leaf()
            radius = min(0.0023, size * 0.021)
            if game:
                edge = mul(unit(cross(normal, UP)), radius)
                leaf.face(
                    (sub(p, edge), add(p, edge), add(tip, edge), sub(tip, edge)),
                    (0.114, 0.145, 0.028),
                )
            else:
                tube(leaf, (p, tip), (radius, radius * 0.7), (0.114, 0.145, 0.028), 5)
            if autumn:
                dark, light = (0.29, 0.042, 0.014), (0.52, 0.132, 0.022)
            elif stage == "final":
                # Shaded green through olive across a fan, lime at the tip.
                dark = mix((0.008, 0.052, 0.023), (0.035, 0.108, 0.023), tone)
                light = (0.112, 0.236, 0.052)
            else:
                dark, light = (0.015, 0.092, 0.040), (0.070, 0.215, 0.041)
            if stage == "final":
                rgb = shade(mix(dark, light, flush), rng.uniform(0.69, 1.23))
                lamina(
                    leaf,
                    tip,
                    normal,
                    side,
                    size * blade_scale,
                    rgb,
                    rng,
                    finish,
                    tiles.randrange(4),
                    game,
                    blade_width,
                    lobed,
                )
            else:
                rgb = light if flush or rng.random() < 0.18 else dark
                blade(
                    leaf,
                    tip,
                    normal,
                    side,
                    size,
                    shade(rgb, rng.uniform(0.68, 1.45)),
                    rng,
                )
            counts[axis.id] += leaf.emit(foliage, exclusions)
    return wood, foliage, counts


def ivy_model(
    plants,
    *,
    seed=1,
    exclusions=(),
    detail="game",
    density=1.0,
    blade_scale=1.0,
    blade_width=1.0,
    lobed=False,
    leaf_finish="tintable",
    autumn=False,
):
    """Return a single exportable mesh and counts for one or more climbers."""
    mesh, counts = Mesh(), {}
    exclusions = tuple(exclusions)
    for plant in (plants,) if isinstance(plants, Climber) else plants:
        if any(axis.id in counts for axis in plant.axes):
            raise ValueError("Climbers need distinct axis IDs")
        _, _, batch = dress(
            plant,
            seed=seed,
            exclusions=exclusions,
            detail=detail,
            density=density,
            blade_scale=blade_scale,
            blade_width=blade_width,
            lobed=lobed,
            leaf_finish=leaf_finish,
            autumn=autumn,
            _combined=mesh,
        )
        counts.update(batch)
    if not mesh.streams:
        raise ValueError("Expected at least one nonempty climber")
    return mesh, counts
