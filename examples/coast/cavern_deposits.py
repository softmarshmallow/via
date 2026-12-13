"""Authored limestone talus and calcite deposits in the coast cave's mouth frame."""

from math import cos, pi, sin
from random import Random

from cavern_routes import world_point

TALUS_FIELDS = (
    # Center east and forward, spread east and forward, block count.
    (-7.6, 17.5, 2.0, 3.6, 17),
    (-9.9, 24.0, 2.1, 3.8, 24),
    (-9.4, 32.1, 2.1, 3.8, 20),
    (11.9, 25.8, 0.65, 5.0, 15),
    (1.0, 38.8, 5.5, 1.3, 12),
)
HERO_BLOCKS = (
    # Center east and forward, horizontal radii, relief, bedding angle.
    (-7.25, 17.2, 1.24, 0.78, 0.78, -0.58),
    (-6.45, 18.4, 0.73, 0.44, 0.42, -0.81),
    (-9.35, 22.6, 1.24, 0.83, 1.14, -0.18),
    (-10.5, 24.0, 1.11, 0.73, 0.79, -0.39),
    (-8.7, 31.1, 1.29, 0.85, 1.30, 0.25),
    (-6.2, 23.0, 1.71, 0.92, 0.40, -0.34),
    (-4.4, 24.4, 1.52, 0.97, 0.20, -0.28),
    (-1.4, 24.3, 1.87, 0.72, 0.14, -0.20),
    (1.3, 26.5, 2.92, 1.12, 0.16, -0.10),
    (3.1, 28.1, 1.78, 0.88, 0.14, 0.19),
    (-10.0, 32.5, 0.78, 0.6, 0.58, -0.16),
    (12.05, 28.8, 0.61, 0.98, 0.79, 0.18),
    (5.6, 38.3, 1.50, 0.91, 0.83, -0.37),
)


def _append(mesh, patch):
    vertices, triangles = mesh
    base = len(vertices)
    vertices.extend(patch[0])
    triangles.extend((a + base, b + base, c + base) for a, b, c in patch[1])


def _boulder(rng, east, forward, radius_x, radius_y, relief, angle, count=8):
    """A broken prism with a buried foot, a bevel and a tilted bedding face."""
    points = []
    corners = [
        (2 * pi * (i + rng.uniform(-0.23, 0.23)) / count, rng.uniform(0.76, 1.16))
        for i in range(count)
    ]
    lean_x = rng.uniform(-0.29, 0.29)
    lean_y = rng.uniform(-0.19, 0.19)
    for height, width in ((-0.2, 0.72), (0.28, 1.0), (0.83, 0.86), (1.0, 0.59)):
        for azimuth, ruggedness in corners:
            x = width * ruggedness * cos(azimuth) + lean_x * height
            y = width * ruggedness * sin(azimuth) + lean_y * height
            z = height + 0.19 * x - 0.11 * y + rng.uniform(-0.075, 0.075)
            x *= radius_x
            y *= radius_y
            points.append(
                (
                    east + x * cos(angle) - y * sin(angle),
                    forward + x * sin(angle) + y * cos(angle),
                    relief * z,
                )
            )
    triangles = []
    for ring in range(3):
        for i in range(count):
            a = ring * count + i
            b = ring * count + (i + 1) % count
            triangles.extend(((a, b, b + count), (a, b + count, a + count)))
    triangles.extend((0, i + 1, i) for i in range(1, count - 1))
    top = 3 * count
    triangles.extend((top, top + i, top + i + 1) for i in range(1, count - 1))
    return points, triangles


def _compact(points, faces):
    used = sorted({index for face in faces for index in face})
    remap = {index: target for target, index in enumerate(used)}
    return [points[index] for index in used], [
        tuple(remap[index] for index in face) for face in faces
    ]


def _terrace(center, radii, sweep, profile, phase):
    """Lay adjoining sediment flats and eroded dams down one flowstone slope."""
    points = []
    faces = ([], [])
    slices = 48
    stride = len(profile)
    for index in range(slices + 1):
        t = index / slices
        angle = sweep[0] + (sweep[1] - sweep[0]) * t
        fade = min(1.0, sin(pi * t) * 4.6)
        easing = fade * fade * (3.0 - 2.0 * fade)
        for radius, crest, kind in profile:
            # Erosion eats into several beds at once and opens a low outlet on
            # one side, with shorter diagonal ribs in the individual crests.
            soft_bay = 0.10 * sin(3.2 * angle - 1.9 * radius + phase)
            scallop = 0.044 * sin(8.4 * angle + 2.4 * radius - phase)
            scallop += 0.019 * sin(15.5 * angle - 7 * radius)
            reach = radius * (1 + soft_bay + scallop)
            ridge = 1.0 + 0.09 * sin(angle * 7.7 + radius * 9.3 + phase)
            embayment = 0.43 * max(0.0, sin(3.9 * angle - 3.4 + phase)) ** 8
            drift = 0.13 * radius * sin(2.2 * angle + phase)
            z = -0.015 + easing * (crest + 0.015) * ridge * (1.0 - embayment * kind)
            z += easing * 0.009 * sin(angle * 19.3 + radius * 31) * (0.7 + 0.3 * kind)
            points.append(
                (
                    center[0] + radii[0] * reach * cos(angle + drift),
                    center[1] + radii[1] * reach * sin(angle + drift),
                    z,
                )
            )
        if index:
            for col, (_, _, kind) in enumerate(profile[:-1]):
                a = (index - 1) * stride + col
                b = a + 1
                c = b + stride
                d = a + stride
                if (index + col) % 2:
                    faces[kind].extend(((a, b, d), (b, c, d)))
                else:
                    faces[kind].extend(((a, b, c), (a, c, d)))
    return tuple(_compact(points, triangles) for triangles in faces)


# The rough dams (1) bound continuous sediment beds (0), with an outer foot
# that disappears into the limestone beside the exposed pond edge.
HERO_TERRACES = (
    (0.25, 0.38, 0),
    (0.35, 0.35, 0),
    (0.43, 0.32, 1),
    (0.47, 0.40, 1),
    (0.49, 0.37, 1),
    (0.54, 0.24, 1),
    (0.56, 0.21, 0),
    (0.64, 0.19, 0),
    (0.70, 0.18, 1),
    (0.74, 0.25, 1),
    (0.76, 0.22, 1),
    (0.81, 0.12, 1),
    (0.84, 0.105, 0),
    (0.94, 0.097, 0),
    (1.00, 0.079, 1),
    (1.035, 0.122, 1),
    (1.06, 0.106, 1),
    (1.115, 0.035, 1),
    (1.17, 0.017, 0),
    (1.24, -0.032, 0),
)

WALL_TERRACES = (
    (0.16, 0.29, 0),
    (0.29, 0.27, 0),
    (0.40, 0.22, 1),
    (0.45, 0.31, 1),
    (0.50, 0.20, 1),
    (0.54, 0.15, 0),
    (0.68, 0.13, 0),
    (0.76, 0.11, 1),
    (0.82, 0.17, 1),
    (0.90, 0.08, 1),
    (0.96, 0.052, 0),
    (1.08, -0.025, 0),
)


def _silt_fan(center, radii, phase):
    """An irregular shallow sediment fan with coarse facets and a buried edge."""
    points = [(center[0], center[1], 0.075)]
    count = 15
    for depth, z in ((0.39, 0.070), (0.72, 0.045), (1.0, -0.022)):
        for i in range(count):
            angle = 2 * pi * i / count + 0.06 * sin(i * 4.0 + depth * 8)
            reach = depth * (
                1 + 0.23 * sin(3.1 * angle + phase) + 0.14 * sin(7.0 * angle)
            )
            points.append(
                (
                    center[0] + radii[0] * reach * cos(angle) + depth * 0.29,
                    center[1] + radii[1] * reach * sin(angle) - depth * 0.16,
                    z + 0.017 * sin(i * 4.52 + depth * 9 + phase),
                )
            )
    triangles = [(0, 1 + i, 1 + (i + 1) % count) for i in range(count)]
    for row in (1, 1 + count):
        for i in range(count):
            a = row + i
            b = row + (i + 1) % count
            triangles.extend(((a, a + count, b), (b, a + count, b + count)))
    return points, triangles


# Low banks break up the exposed floor at the approach and at the skylight.
# The lowered center of each scour still lies above the continuous route surface.
SCOUR_APRONS = (
    # East, forward, east radius, forward radius, bedding angle, rim relief.
    (-4.25, 15.85, 1.72, 2.13, -0.64, 0.15),
    (3.16, 16.71, 1.75, 2.71, 0.49, 0.17),
    (4.31, 20.20, 1.31, 2.32, -0.37, 0.19),
    (1.28, 27.47, 2.68, 1.34, -0.13, 0.12),
)

APRON_SHELVES = (
    # Favor broad, flat fragments with different bedding angles along each bank.
    (-4.72, 14.94, 1.05, 0.73, 0.22, -0.54),
    (-4.38, 15.65, 1.00, 0.51, 0.16, -0.48),
    (-3.71, 16.92, 0.89, 0.46, 0.13, 0.13),
    (3.38, 15.87, 1.31, 0.61, 0.19, 0.32),
    (3.70, 16.68, 1.72, 0.66, 0.22, 0.24),
    (4.51, 17.60, 1.17, 0.57, 0.21, 0.15),
    (4.10, 18.56, 0.81, 0.36, 0.13, -0.24),
    (4.65, 20.17, 0.98, 0.62, 0.22, -0.30),
    (3.82, 21.08, 0.73, 0.48, 0.14, -0.68),
    (3.03, 26.94, 1.10, 0.55, 0.15, 0.05),
    (1.90, 28.46, 1.30, 0.40, 0.10, 0.10),
    (-0.93, 27.74, 0.77, 0.32, 0.09, -0.34),
)


def _scour_apron(east, forward, width, depth, angle, relief):
    """Build a low, breached bedrock rim with an irregular inner hollow."""
    count = 19
    points = [(east, forward, 0.018)]
    # Use the same angular stations across a few unequal beds. Drains cut
    # portions of the crest back to the hollow and soften the outer contact.
    for reach, elevation, shift in (
        (0.34, 0.032, 0.05),
        (0.55, 0.042, 0.08),
        (0.63, relief, 0.01),
        (0.78, relief * 0.81, -0.07),
        (0.87, relief * 0.32, -0.05),
        (1.06, -0.035, 0.0),
    ):
        for index in range(count):
            turn = index * 2 * pi / count + 0.043 * sin(index * 3.17 + angle)
            broken_rim = max(0.0, cos(2.0 * turn + angle - 0.8)) ** 4
            ripple = 1.0 + 0.13 * cos(3 * turn + angle) + 0.09 * sin(7 * turn - angle)
            x = width * reach * ripple * cos(turn + shift)
            y = depth * reach * ripple * sin(turn + shift)
            z = elevation - max(elevation - 0.026, 0.0) * broken_rim
            z += 0.011 * cos(5 * turn + reach * 6)
            points.append(
                (
                    east + cos(angle) * x - sin(angle) * y,
                    forward + sin(angle) * x + cos(angle) * y,
                    z,
                )
            )
    triangles = [(0, 1 + i, 1 + (i + 1) % count) for i in range(count)]
    for row in range(1, len(points) - count, count):
        for i in range(count):
            a = row + i
            b = row + (i + 1) % count
            triangles.extend(((a, a + count, b), (b, a + count, b + count)))
    return points, triangles


def _add_floor_aprons(blocks, fans, shards):
    rng = Random(661094)
    for apron in SCOUR_APRONS:
        _append(fans, _scour_apron(*apron))
    for dimensions in APRON_SHELVES:
        _append(blocks, _boulder(rng, *dimensions, count=7))
    for east, forward, width, depth, count in (
        (-3.85, 16.3, 0.95, 1.31, 17),
        (3.01, 17.47, 0.94, 1.92, 23),
        (4.10, 20.81, 0.99, 1.26, 16),
        (2.49, 28.25, 1.80, 0.75, 19),
    ):
        for i in range(count):
            x = east + rng.triangular(-width, width)
            y = forward + rng.triangular(-depth, depth)
            radius = rng.uniform(0.06, 0.44) * (1.0 - i / (2 * count))
            slab = (
                radius,
                radius * rng.uniform(0.34, 0.67),
                radius * rng.uniform(0.32, 0.65),
            )
            _append(
                shards,
                _boulder(rng, x, y, *slab, rng.uniform(-0.8, 0.74), count=5),
            )


def build_deposits(survey):
    """Return named deposit meshes as world-space vertices and triangle lists."""
    rng = Random(661002)
    blocks = ([], [])
    scree = ([], [])
    rimstone = ([], [])
    calcite = ([], [])
    silts = ([], [])
    fans = ([], [])
    shards = ([], [])
    for dimensions in HERO_BLOCKS:
        _append(blocks, _boulder(rng, *dimensions))
    for east, forward, spread_x, spread_y, count in TALUS_FIELDS:
        for i in range(count):
            x = east + rng.triangular(-spread_x, spread_x)
            y = forward + rng.triangular(-spread_y, spread_y)
            size = rng.uniform(0.09, 0.58) * (1 - 0.54 * i / count)
            _append(
                scree,
                _boulder(
                    rng,
                    x,
                    y,
                    size,
                    size * rng.uniform(0.45, 0.95),
                    size * rng.uniform(0.35, 0.80),
                    rng.uniform(-0.78, 0.42),
                    count=6,
                ),
            )

    beds, crests = _terrace(
        (-5.71, 26.56),
        (3.32, 4.13),
        (-1.69, 2.75),
        HERO_TERRACES,
        0.45,
    )
    _append(silts, beds)
    _append(rimstone, crests)
    beds, crests = _terrace(
        (-8.63, 31.0),
        (2.02, 2.68),
        (-1.7, 1.42),
        WALL_TERRACES,
        2.05,
    )
    _append(silts, beds)
    _append(calcite, crests)

    for index, (east, forward, width, depth, count) in enumerate(
        (
            (-4.90, 14.55, 1.9, 2.9, 26),
            (-5.43, 18.3, 1.8, 2.9, 23),
            (-3.30, 21.6, 1.35, 1.65, 15),
            (1.25, 28.05, 1.50, 1.22, 12),
            (-6.95, 30.65, 1.8, 2.8, 30),
            (-5.85, 34.1, 2.3, 2.7, 25),
            (4.48, 36.2, 2.3, 2.9, 24),
            (7.13, 28.7, 0.75, 2.9, 14),
        )
    ):
        _append(fans, _silt_fan((east, forward), (width, depth), index * 1.81))
        for i in range(count):
            x = east + rng.triangular(-width, width)
            y = forward + rng.triangular(-depth, depth)
            size = rng.uniform(0.047, 0.32) * (1 - 0.38 * i / count)
            _append(
                shards,
                _boulder(
                    rng,
                    x,
                    y,
                    size,
                    size * rng.uniform(0.36, 0.86),
                    rng.uniform(0.07, 0.14) + size * 0.14,
                    rng.uniform(-1.4, 0.9),
                    count=5,
                ),
            )

    _add_floor_aprons(blocks, fans, shards)

    groups = {
        "Angular Limestone Talus": blocks,
        "Limestone Scree": scree,
        "Terraced Rimstone Dams": rimstone,
        "Pale Calcite Runnels": calcite,
        "Terrace Silt Beds": silts,
        "Limestone Silt Fans": fans,
        "Limestone Shards": shards,
    }
    return {
        name: ([world_point(survey, *point) for point in vertices], triangles)
        for name, (vertices, triangles) in groups.items()
    }
