"""Walkable stone surfaces for the coast cavern, in Via's east/north/up datum."""

import json
import math
from pathlib import Path

from cavern_shell import PROFILE, floor_edges

CLIMB = 5.0


def read_survey(build_dir):
    """Read the cave's final path and defaults from an ordinary Via build."""
    data = json.loads((Path(build_dir) / "features.json").read_text(encoding="utf-8"))
    features = {row["name"]: row for row in data["features"]}
    cave = features["sea_cave"]
    first, second = cave["points"][:2]
    heading = (second[0] - first[0], second[1] - first[1])
    run = math.hypot(*heading)
    return {
        "mouth": tuple(first[:2]),
        "floor_z": float(cave["attrs"]["z0"]),
        "heading": (heading[0] / run, heading[1] / run),
        "width": float(cave["attrs"]["width"]),
        "ramp_present": "cavern_ramp" in features,
    }


def world_point(survey, x, forward, height=0.0):
    """Transform local right/forward/height into east/north/up metres."""
    east, north = survey["mouth"]
    dx, dy = survey["heading"]
    return (
        east + dy * x + dx * forward,
        north - dx * x + dy * forward,
        survey["floor_z"] + height,
    )


def _strip(survey, cross_sections, thickness=0.0):
    """Build a continuous top between pairs of lower-to-higher forward stations."""
    vertices = [
        world_point(survey, x, forward, height)
        for left, right, forward, height in cross_sections
        for x in (left, right)
    ]
    triangles = []
    for left in range(0, len(vertices) - 2, 2):
        triangles.extend(((left, left + 1, left + 3), (left, left + 3, left + 2)))
    if thickness:
        ring = [*range(0, len(vertices), 2), *range(len(vertices) - 1, 0, -2)]
        count = len(vertices)
        vertices.extend((x, y, z - thickness) for x, y, z in vertices[:count])
        triangles.extend((c + count, b + count, a + count) for a, b, c in triangles[:])
        for a, b in zip(ring, ring[1:] + ring[:1]):
            triangles.extend(((a, b, b + count), (a, b + count, a + count)))
    return vertices, triangles


def _stone_mass(survey, bands, phase):
    """Loft a broken limestone buttress between hand-placed contour bands."""
    outline = (
        (-0.94, -0.56),
        (-0.26, -1.0),
        (0.73, -0.92),
        (1.0, -0.28),
        (0.87, 0.60),
        (0.38, 0.99),
        (-0.57, 0.88),
        (-1.0, 0.37),
    )
    vertices = []
    for layer, (x, forward, half_x, half_forward, z) in enumerate(bands):
        for i, (u, v) in enumerate(outline):
            gain = 1.0 + 0.095 * math.sin(phase + i * 2.3 + layer * 1.5)
            ripple = (
                0.0
                if layer in (0, len(bands) - 1)
                else 0.13 * math.sin(phase + i * 1.7 + layer * 0.9)
            )
            vertices.append(
                world_point(
                    survey,
                    x + u * half_x * gain,
                    forward + v * half_forward * gain,
                    z + ripple,
                )
            )
    count = len(outline)
    triangles = []
    for layer in range(len(bands) - 1):
        for i in range(count):
            a = layer * count + i
            b = layer * count + (i + 1) % count
            c, d = b + count, a + count
            if (i + layer) % 2:
                triangles.extend(((a, b, d), (b, c, d)))
            else:
                triangles.extend(((a, b, c), (a, c, d)))
    top = (len(bands) - 1) * count
    for i in range(1, count - 1):
        triangles.extend(((0, i + 1, i), (top, top + i, top + i + 1)))
    return vertices, triangles


def _join_meshes(meshes):
    vertices, triangles = [], []
    for points, faces in meshes:
        offset = len(vertices)
        vertices.extend(points)
        triangles.extend((a + offset, b + offset, c + offset) for a, b, c in faces)
    return vertices, triangles


def _ramp_footing(survey):
    """Follow the east edge with a steep, fluted stone plinth under the walking surface."""
    stations = (
        (17.25, 0.80, 0.65),
        (19.2, 1.08, 2.15),
        (22.1, 1.30, 3.1),
        (24.4, 1.02, 3.6),
        (27.1, 1.40, 3.9),
        (29.8, 1.16, 3.5),
        (32.0, 1.06, 3.1),
    )
    sections = []
    for forward, rib, base in stations:
        rise = max(0.0, CLIMB * (forward - 17.0) / 15.0 - 0.30)
        sections.append(
            (
                world_point(survey, 8.6, forward, -0.20),
                world_point(survey, 9.0 - 0.17 * rib, forward, rise * 0.63),
                world_point(survey, 9.7, forward, rise),
                world_point(survey, 10.2 + 0.18 * rib, forward, rise),
                world_point(survey, 10.8 + 0.15 * rib, forward, rise * 0.45),
                world_point(survey, 10.6 + base, forward, -0.25),
            )
        )
    vertices = [point for section in sections for point in section]
    count = len(sections[0])
    triangles = []
    for layer in range(len(sections) - 1):
        for i in range(count):
            a = layer * count + i
            b = layer * count + (i + 1) % count
            c, d = b + count, a + count
            triangles.extend(((a, b, c), (a, c, d)))
    end = (len(sections) - 1) * count
    for i in range(1, count - 1):
        triangles.extend(((0, i + 1, i), (end, end + i, end + i + 1)))
    return vertices, triangles


def _limestone_arch(survey):
    """Shape a left bedding shelf and a heavier eastern rock shoulder."""
    # x, undercut height, front crest, front toe, back of the section, crown.
    # The underside climbs in oblique steps then drops sharply into the east root.
    profile = (
        (-12.2, -0.45, 18.7, 19.2, 24.5, 1.05),
        (-10.9, -0.38, 18.4, 19.0, 24.8, 2.65),
        (-9.7, -0.21, 18.9, 19.6, 24.7, 4.08),
        (-8.6, 0.08, 19.2, 20.0, 24.5, 4.39),
        (-7.6, 0.76, 19.45, 20.55, 24.4, 4.74),
        (-6.9, 1.73, 19.34, 20.75, 24.35, 4.96),
        (-6.0, 2.15, 19.65, 21.48, 24.51, 4.92),
        (-5.4, 3.12, 20.05, 21.62, 24.38, 4.95),
        (-4.2, 3.66, 19.94, 21.51, 24.29, 4.97),
        (-3.8, 3.72, 20.25, 22.04, 24.15, 4.87),
        (-2.8, 4.04, 20.38, 22.12, 24.00, 4.96),
        (-1.83, 4.16, 20.04, 21.80, 24.03, 4.96),
        (-1.12, 4.20, 20.38, 22.32, 23.94, 4.96),
        (0.28, 4.30, 20.24, 22.37, 24.08, 4.95),
        (1.17, 4.30, 20.18, 22.03, 24.28, 4.88),
        (1.85, 4.08, 20.04, 21.46, 24.31, 4.95),
        (2.55, 3.86, 19.67, 21.09, 24.36, 4.97),
        (3.2, 3.03, 19.70, 20.47, 24.67, 4.96),
        (4.17, 2.82, 19.37, 20.22, 25.02, 5.04),
        (4.65, 2.06, 19.07, 19.96, 25.18, 5.10),
        (5.46, 1.42, 19.19, 19.89, 25.29, 5.22),
        (6.42, 0.26, 19.42, 20.17, 25.04, 5.01),
        (7.32, -0.35, 19.72, 20.32, 24.80, 4.92),
        (7.78, -0.40, 20.16, 20.62, 24.60, 4.88),
    )
    vertices = []
    for x, low, brow, toe, rear, crest in profile:
        relief = crest - low
        # Two broad bedding breaks turn under the overhanging brow. Their
        # exposed depths follow the different fall of each end of the span.
        ring = (
            (brow + 0.14, crest),
            (brow, crest - 0.12),
            (brow + 0.29, crest - relief * 0.35),
            (brow + 0.58, crest - relief * 0.38),
            (brow + 0.46, crest - relief * 0.57),
            (toe - 0.12, low + relief * 0.24),
            (toe, low + relief * 0.10),
            (toe + 0.34, low),
            (rear - 0.73, low + relief * 0.03),
            (rear - 0.22, low + relief * 0.17),
            (rear, low + relief * 0.56),
            (rear - 0.18, crest - 0.06),
            (22.28, crest - 0.03),
        )
        for forward, height in ring:
            if -7.6 <= x <= 7.78 and 20.32 <= forward <= 23.7:
                height = min(height, 4.96)
            vertices.append(world_point(survey, x, forward, height))
    stride = len(ring)
    triangles = []
    for layer in range(len(profile) - 1):
        for i in range(stride):
            a = layer * stride + i
            b = layer * stride + (i + 1) % stride
            c, d = b + stride, a + stride
            if (i + layer) % 2:
                triangles.extend(((a, b, d), (b, c, d)))
            else:
                triangles.extend(((a, b, c), (a, c, d)))
    for cap in (0, len(profile) - 1):
        offset = cap * stride
        x, low, brow, _, rear, crest = profile[cap]
        center = len(vertices)
        vertices.append(world_point(survey, x, (brow + rear) / 2, (low + crest) / 2))
        for i in range(stride):
            a, b = offset + i, offset + (i + 1) % stride
            triangles.append((center, a, b) if cap else (center, b, a))
    # Offset remnants of the lower eastern beds bury into the main root.
    # Their sloping tops terminate against it, leaving a lee-side recess.
    lower_shoulder = (
        (6.70, 20.77, 0.97, 1.76, -0.25),
        (6.19, 20.00, 1.32, 1.55, 0.46),
        (6.05, 20.23, 1.21, 1.69, 1.24),
        (6.14, 20.49, 1.43, 1.43, 1.91),
        (6.38, 20.79, 1.21, 1.13, 2.09),
    )
    hanging_bed = (
        (5.70, 20.95, 0.60, 0.70, 1.98),
        (5.31, 20.29, 1.17, 1.30, 2.48),
        (5.57, 20.08, 1.34, 1.25, 3.16),
        (5.87, 20.44, 1.37, 1.16, 3.45),
        (6.22, 20.73, 1.04, 0.91, 3.61),
    )
    return _join_meshes(
        (
            (vertices, triangles),
            _stone_mass(survey, lower_shoulder, 2.43),
            _stone_mass(survey, hanging_bed, 4.37),
        )
    )


def _return_ledge(survey):
    """Weathered lateral shelf carrying the upper return above the chamber."""
    # Forward station, weathered lip, undercut face, root, bed and crest.
    # The small recess at the middle turn is cut into the chamber-facing side.
    stations = (
        (22.45, 3.55, 4.52, 7.65, 2.80, 5.13),
        (23.74, 3.26, 4.36, 7.71, 2.99, 5.07),
        (24.85, 3.18, 4.54, 7.75, 3.15, 5.09),
        (25.44, 3.61, 4.91, 7.68, 3.52, 5.12),
        (26.55, 3.79, 5.25, 7.72, 3.56, 5.16),
        (27.11, 4.11, 5.49, 7.67, 3.62, 5.02),
        (28.27, 3.95, 5.21, 7.76, 3.42, 5.10),
        (28.86, 3.59, 4.93, 7.75, 3.07, 5.16),
        (30.16, 3.35, 4.66, 7.76, 2.81, 5.04),
        (31.12, 3.79, 4.93, 7.78, 3.16, 5.08),
        (31.90, 3.66, 4.50, 7.87, 3.01, 5.13),
        (32.64, 3.48, 4.72, 11.34, 2.96, 5.08),
        (33.81, 3.75, 5.06, 11.59, 3.16, 5.06),
        (35.43, 3.97, 4.96, 11.67, 3.15, 5.11),
        (36.73, 4.25, 5.77, 11.55, 3.30, 4.96),
    )
    vertices = []
    for forward, lip, inner, root, low, crest in stations:
        relief = crest - low
        ring = (
            (lip + 0.16, crest),
            (lip, crest - 0.09),
            (lip + 0.19, crest - 0.26),
            (inner - 0.27, crest - relief * 0.39),
            (inner - 0.06, crest - relief * 0.31),
            (inner, crest - relief * 0.48),
            (inner + 0.49, low + relief * 0.19),
            (inner + 0.83, low),
            (root - 0.55, low + relief * 0.15),
            (root, low + relief * 0.52),
            (root - 0.06, crest - 0.15),
            (inner + 0.58, crest - 0.04),
        )
        for x, z in ring:
            if 4.34 < x < 11.1:
                z = min(z, 4.96)
            vertices.append(world_point(survey, x, forward, z))
    stride = len(ring)
    triangles = []
    for layer in range(len(stations) - 1):
        for i in range(stride):
            a = layer * stride + i
            b = layer * stride + (i + 1) % stride
            c, d = b + stride, a + stride
            triangles.extend(((a, c, b), (a, d, c)))
    end = (len(stations) - 1) * stride
    for i in range(1, stride - 1):
        triangles.extend(((0, i, i + 1), (end, end + i + 1, end + i)))
    return vertices, triangles


def _route_support(survey, ramp):
    landing_bands = (
        (11.98, 35.98, 2.31, 2.67, -0.24),
        (11.56, 35.79, 2.36, 2.16, 1.35),
        (10.62, 35.47, 2.20, 1.55, 3.38),
        (8.97, 34.76, 2.09, 1.28, 4.90),
    )
    upper = {
        "upper_buttresses": _join_meshes(
            (
                _limestone_arch(survey),
                _return_ledge(survey),
                _stone_mass(survey, landing_bands, 2.92),
            )
        ),
    }
    if ramp:
        upper["ramp_buttress"] = _ramp_footing(survey)
    return upper


def _floor_sections(width):
    yield -width / 2 - 0.015, width / 2 + 0.015, 0.0, 0.0
    stations = [row[0] for row in PROFILE[1:]] + [43.0]
    for forward in stations:
        left, right = floor_edges(forward, width)
        yield left - 0.12, right + 0.12, forward, 0.0


def build_throat_flanks(survey):
    """Fill beside the narrow Via entrance surface as the wall toes widen."""
    half = survey["width"] / 2
    entry = [
        section for section in _floor_sections(survey["width"]) if section[2] <= 8.0
    ]
    return _join_meshes(
        (
            _strip(
                survey, [(left, -half, forward, z) for left, _, forward, z in entry]
            ),
            _strip(
                survey, [(half, right, forward, z) for _, right, forward, z in entry]
            ),
        )
    )


def build_routes(survey, ramp=True):
    """Build the chamber floor and elevated route in the supplied mouth frame."""
    upper = CLIMB
    chamber_floor = list(_floor_sections(survey["width"]))
    routes = {
        "lower_floor": _strip(survey, chamber_floor),
        "upper_span": _strip(
            survey, [(-7.0, 7.5, 20.5, upper), (-7.0, 7.5, 23.5, upper)], 0.48
        ),
        "upper_east": _strip(
            survey, [(4.5, 7.5, 23.5, upper), (4.5, 7.5, 32.0, upper)], 0.48
        ),
        "upper_landing": _strip(
            survey, [(4.5, 11.0, 32.0, upper), (4.5, 11.0, 36.0, upper)], 0.48
        ),
    }
    if ramp:
        routes["ramp"] = _strip(
            survey, [(8.0, 11.0, 17.0, 0.0), (8.0, 11.0, 32.0, upper)], 0.48
        )
    routes.update(_route_support(survey, ramp))
    return routes
