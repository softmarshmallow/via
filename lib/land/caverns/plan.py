"""Derive local rock meshes, walk surfaces and sockets from one cavern plan."""

from bisect import bisect_left, bisect_right
from itertools import pairwise
from math import isfinite
from random import Random

LAYOUTS = ("low_entry_chamber", "opposed_ledges")

# Forward distance, left toe, right toe, springline height, crown height.
CHAMBER = (
    (0, -2, 2, 2.3, 3.25),
    (2, -2.15, 2.10, 2.25, 3.2),
    (5, -2.35, 2.24, 2.4, 3.35),
    (8, -3.25, 2.7, 2.75, 3.6),
    (10, -5.1, 4.1, 3.5, 5.2),
    (12, -7.6, 5.9, 4.3, 7.3),
    (15, -10.1, 7.2, 5.6, 9.2),
    (18, -11.5, 8.4, 6.4, 10.5),
    (21, -12.8, 9.5, 7.6, 11.3),
    (24, -11.9, 11.7, 8.1, 12.4),
    (27, -11.1, 11.9, 8.4, 12.9),
    (31, -10.7, 10.9, 8.2, 12.25),
    (34, -9.4, 9.7, 7.7, 11.1),
    (37, -7.8, 7.2, 7.0, 9.55),
    (40, -6.1, 5.8, 6.4, 8.55),
)

# Forward distance, left and right walk edges, and the back of each ledge.
SLOT = (
    (0, -2, 2, -5.4, 5.0),
    (3, -2.5, 3.1, -6.6, 6.5),
    (6, -4.3, 4.6, -8.6, 7.7),
    (10, -6.2, 5.8, -10.9, 9.6),
    (14, -7.4, 6.7, -12.7, 10.1),
    (17, -7.4, 7.7, -12.1, 12.5),
    (20, -7.4, 7.3, -13.1, 13.3),
    (24, -8.4, 7.1, -13.8, 12.5),
    (28, -8.7, 6.2, -12.8, 11.8),
    (32, -7.7, 6.6, -12.0, 10.8),
    (36, -6.9, 5.8, -10.5, 9.2),
    (40, -5.3, 4.2, -9.1, 8.3),
)


class Mesh:
    def __init__(self):
        self.vertices = []
        self.triangles = []
        self.indices = {}

    def face(self, *points, reverse=False):
        indices = []
        for point in points:
            point = tuple(point)
            if point not in self.indices:
                self.indices[point] = len(self.vertices)
                self.vertices.append(point)
            indices.append(self.indices[point])
        for index in range(1, len(indices) - 1):
            triangle = (indices[0], indices[index], indices[index + 1])
            self.triangles.append(triangle[::-1] if reverse else triangle)

    def strip(self, near, far, *, reverse=False):
        for (a, b), (c, d) in zip(pairwise(near), pairwise(far), strict=True):
            self.face(a, c, d, b, reverse=reverse)

    def export(self):
        return self.vertices, self.triangles


def _number(name, value, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(
            f"{name} must be a number between {minimum} and {maximum} metres"
        )
    if not minimum <= value <= maximum or not isfinite(value):
        raise ValueError(f"{name} must be between {minimum} and {maximum} metres")
    return float(value)


def _widen(stations, width, distance):
    half_delta = (width - 4.0) / 2
    widened = []
    for y, left, right, a, b in stations:
        delta = half_delta * max(0.0, 1.0 - y / distance)
        widened.append((y, left - delta, right + delta, a, b))
    return widened


def _walk(identifier, bounds, level):
    polygon = [[right, y] for y, _, right in bounds]
    polygon.extend([left, y] for y, left, _ in reversed(bounds))
    return {"id": identifier, "polygon": polygon, "level": level}


def _floor(mesh, bounds, level):
    for (y, left, right), (next_y, next_left, next_right) in pairwise(bounds):
        mesh.face(
            (left, y, level),
            (right, y, level),
            (next_right, next_y, level),
            (next_left, next_y, level),
        )


def _ramp(start, finish, level, *, width=2.6):
    x0, y0 = start
    x1, y1 = finish
    length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    right_x, right_y = (y1 - y0) / length, (x0 - x1) / length
    half_width = width / 2
    mesh = Mesh()

    def point(t, offset, height):
        return (
            x0 + (x1 - x0) * t + right_x * offset,
            y0 + (y1 - y0) * t + right_y * offset,
            height,
        )

    # The clear walking strip follows a straight, constant grade. Each flank
    # has a thin top shoulder, a battered middle bench and a spreading toe.
    # Widths change along the run while the last cross-section meets the shelf.
    stations = (
        (0.00, 0.10, 0.18),
        (0.14, 0.29, 0.42),
        (0.34, 0.66, 0.52),
        (0.53, 0.55, 0.96),
        (0.71, 1.04, 0.69),
        (0.87, 0.77, 1.18),
        (1.00, 0.61, 0.88),
    )
    rings = []
    for t, left, right in stations:
        z = level * t
        rings.append(
            [
                point(t, -half_width - 1.35 * left, 0),
                point(t, -half_width - 0.72 * left, z * 0.39),
                point(t, -half_width - 0.4 * left, z * 0.84),
                point(t, -half_width, z),
                point(t, half_width, z),
                point(t, half_width + 0.42 * right, z * 0.92),
                point(t, half_width + 0.73 * right, z * 0.52),
                point(t, half_width + 1.32 * right, 0),
            ]
        )
    for near, far in pairwise(rings):
        mesh.strip(near, far, reverse=True)
    landing = rings[-1]
    for left, right in pairwise(landing):
        if not right[2]:
            mesh.face(left, (*left[:2], 0), right, reverse=True)
        elif left[2]:
            mesh.face(left, (*left[:2], 0), (*right[:2], 0), right, reverse=True)
        else:
            mesh.face(left, (*right[:2], 0), right, reverse=True)
    return (
        mesh.export(),
        {"id": "ramp", "path": [start, finish], "width": width, "z0": 0.0, "z1": level},
    )


def _arch(station, rng, offset):
    y, left, right, spring, crown = station
    span = right - left
    relief = rng.uniform(-1, 1) if y > 5 else 0.0
    center = left + span * (0.43 + 0.035 * relief)
    opening = {
        18: (-0.55, 1.05),
        21: (-0.9, 1.8),
        24: (0.0, 2.0),
        27: (0.8, 1.45),
        31: (-0.1, 0.9),
    }
    shift, opening_half_width = opening.get(y, (0.0, span * 0.12))
    opening_center = offset - 2.0 + shift if y in opening else center
    shoulder = {
        8: 0.7,
        10: 1.3,
        12: 1.15,
        15: 0.75,
        18: -0.75,
        21: -1.2,
        24: 0.4,
        27: 0.9,
        31: 0.5,
        34: -0.5,
    }.get(y, 0.0)
    alcove = {
        12: 0.8,
        15: 1.3,
        18: 1.2,
        21: -0.6,
        24: -0.6,
        27: 1.25,
        31: 1.05,
        34: -0.6,
    }.get(y, 0.0)
    opening_left = opening_center - opening_half_width
    opening_right = opening_center + opening_half_width
    return [
        (left, y, 0.0),
        (left - 0.035 * span, y, spring * 0.34),
        (left - 0.075 * span + shoulder, y, spring * 0.61),
        (left - 0.038 * span + 1.35 * shoulder, y, spring * 0.93),
        ((left + opening_left) / 2 + 0.45 * shoulder, y, 0.42 * spring + 0.58 * crown),
        (opening_left, y, crown - 0.18),
        (opening_right, y, crown),
        ((right + opening_right) / 2 - 0.45 * alcove, y, 0.25 * spring + 0.75 * crown),
        (right + 0.04 * span + alcove, y, spring * 0.97),
        (right + 0.08 * span + 0.75 * alcove, y, spring * 0.64),
        (right + 0.04 * span, y, spring * 0.32),
        (right, y, 0.0),
    ]


def _exterior(ring):
    center = (ring[0][0] + ring[-1][0]) / 2
    skirt = max(0.0, 1.0 - ring[0][1] / 5.0)
    flare = (0.0, 0.0, 0.7, 1.6, 2.0, 2.2, 1.95, 1.5, 1.1, 0.45, 0.0, 0.0)
    return [
        (
            x + (1.8 + 1.15 * skirt) * (1 if x > center else -1)
            if index in (0, 1, 2, 3, 8, 9, 10, 11)
            else x,
            y,
            z
            + (1.45 if index in (4, 5, 6, 7) else 0.3 if z else 0.0)
            + skirt * flare[index],
        )
        for index, (x, y, z) in enumerate(ring)
    ]


def _wall_at_height(ring, level):
    for a, b in pairwise(ring):
        if a[2] <= level <= b[2]:
            fraction = (level - a[2]) / (b[2] - a[2])
            return a[0] + fraction * (b[0] - a[0])
    raise ValueError(f"wall profile does not reach {level} metres")


def _chamber(width, level, offset, rng):
    shell = Mesh()
    mouth = Mesh()
    end = Mesh()
    stations = _widen(CHAMBER, width, 10.0)
    rings = [_arch(station, rng, offset) for station in stations]
    outside = [_exterior(ring) for ring in rings]
    for near, far, outer_near, outer_far in zip(
        rings[:-1], rings[1:], outside[:-1], outside[1:], strict=True
    ):
        section = mouth if far[0][1] <= 5 else shell
        if 18 <= near[0][1] < 31:
            for left, right in ((0, 6), (6, len(near))):
                shell.strip(near[left:right], far[left:right])
                shell.strip(outer_near[left:right], outer_far[left:right], reverse=True)
            shell.face(near[5], outer_near[5], outer_far[5], far[5], reverse=True)
            shell.face(near[6], far[6], outer_far[6], outer_near[6], reverse=True)
        else:
            section.strip(near, far)
            section.strip(outer_near, outer_far, reverse=True)
    mouth.strip(rings[0], outside[0], reverse=True)
    for index, reverse in ((0, True), (-1, False)):
        for near, far, outer_near, outer_far in zip(
            rings[:-1], rings[1:], outside[:-1], outside[1:], strict=True
        ):
            section = mouth if far[0][1] <= 5 else shell
            section.face(
                near[index],
                far[index],
                outer_far[index],
                outer_near[index],
                reverse=reverse,
            )
    for y, reverse in ((18, False), (31, True)):
        index = next(i for i, ring in enumerate(rings) if ring[0][1] == y)
        inner, outer = rings[index], outside[index]
        shell.face(inner[5], outer[5], outer[6], inner[6], reverse=reverse)
    bounds = [(y, left, right) for y, left, right, _, _ in stations]
    shelf_start = 27
    shelf_edges = {27: -4.2, 31: -6.1, 34: -4.5, 37: -3.2, 40: -3.0}
    floor = [
        (y, left, min(right, shelf_edges[y] + 0.6))
        if y in shelf_edges and y != shelf_start
        else (y, left, right)
        for y, left, right in bounds
    ]
    shelf = [
        (ring[0][1], shelf_edges[ring[0][1]], _wall_at_height(ring[::-1], level))
        for ring in rings
        if ring[0][1] >= shelf_start
    ]
    # The lower surface continues around the offset shelf. Split its right edge
    # at the shelf nose to retain the apron shared with the ramp.
    shelf_toe = shelf_edges[shelf_start] + 0.6
    first_shelf = next(
        index for index, bound in enumerate(floor) if bound[0] == shelf_start
    )
    lower_apron = floor[: first_shelf + 1]
    lower_bypass = [
        (shelf_start, floor[first_shelf][1], shelf_toe),
        *floor[first_shelf + 1 :],
    ]
    lower_outline = [
        *[[right, y] for y, _, right in lower_apron],
        *[[right, y] for y, _, right in lower_bypass],
        *[[left, y] for y, left, _ in reversed(floor)],
    ]
    _floor(mouth, [bound for bound in lower_apron if bound[0] <= 5], 0.0)
    _floor(shell, [bound for bound in lower_apron if bound[0] >= 5], 0.0)
    _floor(shell, lower_bypass, 0.0)
    _floor(shell, shelf, level)
    for (y, left, _), (next_y, next_left, _) in pairwise(shelf):
        shell.face(
            (left + 0.6, y, 0),
            (left, y, level),
            (next_left, next_y, level),
            (next_left + 0.6, next_y, 0),
        )
    _, _, toe_right = lower_apron[-1]
    _, lip_left, lip_right = shelf[0]
    # One broad basal block carries the nose. Its battered face exposes the
    # shelf edge and leaves the left-hand bypass in shadow.
    middle = (lip_left + lip_right) / 2
    shell.face(
        (shelf_toe, shelf_start, 0),
        (middle, shelf_start - 0.22, 0),
        (middle, shelf_start, level),
        (lip_left, shelf_start, level),
    )
    shell.face(
        (middle, shelf_start - 0.22, 0),
        (toe_right, shelf_start, 0),
        (lip_right, shelf_start, level),
        (middle, shelf_start, level),
    )
    # The end cap is replaceable against this aperture. The shell ends at its rim.
    rear = rings[-1]
    center = ((rear[0][0] + rear[-1][0]) / 2, rear[0][1], level + 1.0)
    for a, b in pairwise([*rear, rear[0]]):
        end.face(center, a, b, reverse=True)
    end.strip(rings[-1], outside[-1])
    aperture = [ring[5][:2] for ring in rings if 18 <= ring[0][1] <= 31]
    aperture += [ring[6][:2] for ring in reversed(rings) if 18 <= ring[0][1] <= 31]
    return {
        "meshes": {
            "shell": shell.export(),
            "mouth": mouth.export(),
            "end": end.export(),
        },
        "walks": [
            {"id": "floor", "polygon": lower_outline, "level": 0.0},
            _walk("shelf", shelf, level),
        ],
        "terrain_bands": [
            {
                "polygon": _walk("band", [a, b], 0.0)["polygon"],
                "ceiling": max(
                    point[2] for ring in (inner_a, inner_b) for point in ring
                ),
            }
            for (a, b), (inner_a, inner_b) in zip(
                pairwise(bounds), pairwise(rings), strict=True
            )
        ],
        "skylight": aperture,
        "mouth_profile": rings[0],
        "mouth_headroom": max(z for _, _, z in rings[0]),
        "approach_cut": _walk("approach", bounds[:3], 0.0)["polygon"],
        "section_depth": 5.0,
        "section_profile": rings[2],
        "section_outer_profile": outside[2],
        "end_profile": rings[-1],
        "mounts": {
            "mouth": [0, 0, 0],
            "landmark": [2.5, 33, level],
            "shelf": [0, 30, level],
            "end": [0, 40, level],
            "left_jamb": list(rings[0][0]),
            "right_jamb": list(rings[0][-1]),
            "crown": list(max(rings[0], key=lambda point: point[2])),
            "seam_left": list(rings[2][0]),
            "seam_right": list(rings[2][-1]),
            "seam_crown": list(max(rings[2], key=lambda point: point[2])),
        },
        "views": {
            "entry": {"eye": [0, -7, 1.65], "target": [0, 7, 1.85]},
            "reveal": {"eye": [0.4, 11, 1.65], "target": [1.5, 33, level + 1.35]},
            "section": {"eye": [30, 10, 25], "target": [0, 22, 2]},
        },
        "ramp_endpoints": ([-2.3, 14.0], [-2.3, shelf_start]),
    }


def _slot(width, level, rng):
    shell = Mesh()
    mouth = Mesh()
    end = Mesh()
    stations = _widen(SLOT, width, 8.0)
    overhang = {10: 0.6, 14: 2.2, 17: 2.7, 20: 2.5, 24: 2.0, 28: 0.75}
    floor = [
        (y, left - overhang.get(y, 0.0), right) for y, left, right, _, _ in stations
    ]
    left_walk = [(y, mound, left) for y, left, _, mound, _ in stations]
    right_walk = [(y, right, mound) for y, _, right, _, mound in stations]
    other_level = level + 0.95
    for bounds, height in ((floor, 0.0), (left_walk, level), (right_walk, other_level)):
        _floor(mouth, bounds[:3], height)
        _floor(shell, bounds[2:], height)

    # Each wall follows a different sequence of spurs and bays. Offsets
    # describe movement toward the valley at the waist and brow.
    left_masses = (
        (7.1, 0.0, -1.1),
        (8.4, 0.9, -0.4),
        (10.2, 1.4, 0.2),
        (12.9, 2.3, 1.4),
        (14.1, 2.2, 0.5),
        (13.0, 0.6, -1.2),
        (10.8, -1.45, -1.7),
        (9.0, -1.8, -2.5),
        (10.8, 0.3, -1.1),
        (13.7, 2.4, 1.35),
        (12.7, 1.6, 0.9),
        (11.1, -0.3, -0.6),
    )
    right_masses = (
        (9.1, 0.6, -0.1),
        (10.6, 1.2, 1.4),
        (9.1, 0.4, -0.9),
        (7.1, -1.6, -2.4),
        (8.1, -1.25, -1.25),
        (10.1, 0.4, -0.3),
        (12.8, 2.3, 1.2),
        (14.5, 3.1, 2.2),
        (13.6, 1.1, 2.4),
        (10.9, -0.95, -0.3),
        (8.8, -1.6, -1.5),
        (10.3, 0.3, -0.4),
    )
    for walk, side, shelf_level, masses in (
        (left_walk, -1, level, left_masses),
        (right_walk, 1, other_level, right_masses),
    ):
        rings = []
        toes = []
        for (y, left, right), (height, waist, brow) in zip(walk, masses, strict=True):
            edge, back = (right, left) if side == -1 else (left, right)
            height += rng.uniform(-0.35, 0.35)
            foot = edge - overhang.get(y, 0.0) if side == -1 else edge
            toes.append([(foot, y, 0), (foot, y, shelf_level)])
            rings.append(
                [
                    (back, y, shelf_level),
                    (back - side * waist * 0.27, y, shelf_level + 0.17 * height),
                    (back - side * waist, y, shelf_level + 0.39 * height),
                    (back - side * brow, y, shelf_level + 0.67 * height),
                    (back + side * (1.3 - 0.5 * brow), y, shelf_level + 0.91 * height),
                    (back + side * (4.75 + 0.4 * brow), y, shelf_level + height),
                ]
            )
        for near, far in [*pairwise(rings), *pairwise(toes)]:
            section = mouth if far[0][1] <= 6 else shell
            section.strip(near, far, reverse=side == 1)
        for ring, toe, section, front in (
            (rings[0], toes[0], mouth, True),
            (rings[-1], toes[-1], end, False),
        ):
            # These collars carry both the shelf and outer wall down to the sill.
            y = ring[0][1]
            podium = (ring[0][0], y, 0)
            skirt = (ring[-1][0], y, 0)
            reverse = (side == 1) == front
            section.face(toe[0], toe[1], ring[0], podium, reverse=reverse)
            section.face(podium, ring[0], skirt, reverse=reverse)
            for a, b in pairwise(ring):
                section.face(skirt, a, b, reverse=reverse)

    for (y, back, edge), (next_y, next_back, next_edge) in pairwise(left_walk):
        depth, next_depth = overhang.get(y, 0.0), overhang.get(next_y, 0.0)
        if depth or next_depth:
            # Taper at the ends while keeping a level underside above the lower passage.
            bottom = level - 0.4
            inner = (edge, y, bottom)
            next_inner = (next_edge, next_y, bottom)
            base = (edge - depth, y, level)
            next_base = (next_edge - next_depth, next_y, level)
            shell.face(base, inner, next_inner, next_base, reverse=True)
            shell.face(
                inner,
                (edge, y, level),
                (next_edge, next_y, level),
                next_inner,
                reverse=True,
            )

    _, left, right = floor[-1]
    end.face(
        (left, 40, 0),
        (left, 40, level),
        (right, 40, other_level),
        (right, 40, 0),
        reverse=True,
    )
    return {
        "meshes": {
            "shell": shell.export(),
            "mouth": mouth.export(),
            "end": end.export(),
        },
        "walks": [
            _walk("floor", floor, 0.0),
            _walk("shelf", left_walk, level),
            _walk("opposed", right_walk, other_level),
        ],
        "skylight": [],
        "mouth_profile": [(-width / 2, 0, 0), (width / 2, 0, 0)],
        "mouth_headroom": max(point[2] for point in mouth.vertices),
        "approach_cut": _walk("approach", floor[:3], 0.0)["polygon"],
        "section_depth": 6.0,
        "section_profile": [(floor[2][1], 6, 0), (floor[2][2], 6, 0)],
        "section_outer_profile": [],
        "stacked_walk_probe": [-8.8, 20.0],
        "end_profile": [(left, 40, 0), (right, 40, 0)],
        "mounts": {
            "mouth": [0, 0, 0],
            "landmark": [-10.4, 24, level],
            "shelf": [-10, 21, level],
            "opposed": [9.5, 24, other_level],
            "end": [0, 40, 0],
            "left_jamb": [-width / 2, 0, 0],
            "right_jamb": [width / 2, 0, 0],
        },
        "views": {
            "entry": {"eye": [0, 1.1, 1.65], "target": [-0.5, 20, 4.5]},
            "reveal": {"eye": [-10.25, 15.5, level + 1.65], "target": [4, 26, 2.0]},
            "section": {"eye": [27, 2, 24], "target": [0, 21, 3]},
        },
        "ramp_endpoints": ([4.1, 17.0], [-7.4, 17.0]),
    }


def _profile_controls(layout, edits, ramp):
    if not isinstance(edits, list):
        raise TypeError("profile_edits must be an array of tables")
    chamber = layout == "low_entry_chamber"
    join = 5 if chamber else 6
    names = ("ceiling_drop", "left_inset", "right_inset")
    result = []
    for index, edit in enumerate(edits):
        field = f"profile_edits[{index}]"
        if not isinstance(edit, dict):
            raise TypeError(f"{field} must be a table")
        unknown = edit.keys() - {"at", "radius", *names}
        if unknown:
            raise ValueError(
                f"{field} has unknown fields: {', '.join(sorted(map(str, unknown)))}"
            )
        if not {"at", "radius"} <= edit.keys():
            raise ValueError(f"{field} requires at and radius")
        center = _number(f"{field}.at", edit["at"], join, 40)
        radius = _number(f"{field}.radius", edit["radius"], 0.01, 40)
        start, stop = center - radius, center + radius
        if start < join:
            raise ValueError(f"{field} crosses the fixed {join} metre entrance join")
        if stop > 40:
            raise ValueError(f"{field} crosses the fixed 40 metre rear profile")
        amounts = tuple(
            _number(f"{field}.{name}", edit.get(name, 0), 0, 40) for name in names
        )
        if not any(amounts):
            raise ValueError(f"{field} requires a positive profile displacement")
        if not chamber and amounts[0]:
            raise ValueError(
                f"{field}.ceiling_drop requires a roof; opposed_ledges is open"
            )
        if not chamber and ramp and start < 20 and stop > 14:
            raise ValueError(
                f"{field} crosses the fixed cleft ramp and landing (14–20 metres)"
            )
        result.append((start, stop, center, radius, amounts, field))
    result.sort()
    for first, second in pairwise(result):
        if first[1] > second[0]:
            raise ValueError(f"{first[-1]} and {second[-1]} overlap")
    return result


def _at_plane(a, b, y):
    if a[1] > b[1]:
        a, b = b, a
    weight = (y - a[1]) / (b[1] - a[1])
    x = a[0] + weight * (b[0] - a[0])
    if len(a) == 2:
        return (x, y)
    return (x, y, a[2] + weight * (b[2] - a[2]))


def _slice_triangle(triangle, start, stop):
    """Clip against two forward planes, intersecting only original edges."""
    polygon = []
    for a, b in pairwise([triangle[-1], *triangle]):
        cuts = (start, stop) if a[1] < b[1] else (stop, start)
        for y in cuts:
            if min(a[1], b[1]) < y < max(a[1], b[1]):
                polygon.append(_at_plane(a, b, y))
        if start <= b[1] <= stop:
            polygon.append(b)
    return polygon


def _edit_shell(shell, cuts, transform):
    vertices, triangles = shell
    mesh = Mesh()
    for indices in triangles:
        triangle = [vertices[index] for index in indices]
        ys = [point[1] for point in triangle]
        first, last = min(ys), max(ys)
        crossings = cuts[bisect_right(cuts, first) : bisect_left(cuts, last)]
        if crossings:
            for start, stop in pairwise([first, *crossings, last]):
                polygon = _slice_triangle(triangle, start, stop)
                mesh.face(*(transform(point) for point in polygon))
        else:
            mesh.face(*(transform(point) for point in triangle))
    return mesh.export()


def _region_cuts(cuts, start, stop):
    # Via regions hold integer millimetres after world-frame rotation. Two
    # points under 2 mm apart can round to the same XY and collapse a band.
    previous = start
    for y in cuts[bisect_right(cuts, start) : bisect_left(cuts, stop)]:
        if y - previous >= 0.002 and stop - y >= 0.002:
            yield y
            previous = y


def _edit_outline(outline, cuts, transform):
    edited = []
    for a, b in pairwise([*outline, outline[0]]):
        edited.append(transform(a))
        ys = list(_region_cuts(cuts, min(a[1], b[1]), max(a[1], b[1])))
        for y in ys if a[1] <= b[1] else reversed(ys):
            edited.append(transform(_at_plane(a, b, y)))
    return edited


def _side_bounds(outline, y):
    intersections = []
    for a, b in pairwise([*outline, outline[0]]):
        if a[1] == b[1] == y:
            intersections.extend((a[0], b[0]))
        elif min(a[1], b[1]) <= y <= max(a[1], b[1]):
            intersections.append(_at_plane(a, b, y)[0])
    return min(intersections), max(intersections)


def _clip_minimum(polygon, axis, limit, direction):
    clipped = []
    if not polygon:
        return clipped
    for a, b in pairwise([polygon[-1], *polygon]):
        da, db = direction * (a[axis] - limit), direction * (b[axis] - limit)
        if da * db < 0:
            t = da / (da - db)
            clipped.append(tuple(v + t * (w - v) for v, w in zip(a, b, strict=True)))
        if db >= 0:
            clipped.append(b)
    return clipped


def _check_chamber_ramp(plan, cuts, level):
    (x, start), (_, stop) = plan["ramp_endpoints"]
    floor, shelf = (walk["polygon"] for walk in plan["walks"])
    for y in sorted({start, stop, *(y for y in cuts if start < y < stop)}):
        left, right = _side_bounds(floor, y)
        if not (left <= x - 1.3 and x + 1.3 <= right):
            raise ValueError(f"profile_edits obstruct the fixed ramp at {y:g} metres")
    left, right = _side_bounds(shelf, stop)
    if not (left <= x - 1.3 and x + 1.3 <= right):
        raise ValueError("profile_edits obstruct the fixed ramp landing")
    vertices, triangles = plan["meshes"]["shell"]
    # Stop at the start of the shelf nose, which deliberately meets the ramp.
    bounds = ((0, x - 1.3, 1), (0, x + 1.3, -1), (1, start, 1), (1, stop - 0.22, -1))
    for triangle in triangles:
        polygon = [vertices[index] for index in triangle]
        if all(not point[2] for point in polygon):
            continue
        for axis, limit, direction in bounds:
            polygon = _clip_minimum(polygon, axis, limit, direction)
        for _, y, z in polygon:
            if z - level * (y - start) / (stop - start) < 2.1:
                raise ValueError(
                    f"profile_edits leave insufficient ramp clearance at {y:g} metres"
                )


def _apply_profile_edits(plan, layout, width, level, ramp, edits):
    chamber = layout == "low_entry_chamber"
    stations = _widen(CHAMBER if chamber else SLOT, width, 10.0 if chamber else 8.0)
    forwards = [station[0] for station in stations]
    shell = plan["meshes"]["shell"]
    fixed_sections = set(forwards)
    fixed_sections.update(y for _, y, _ in shell[0])
    for walk in plan["walks"]:
        fixed_sections.update(y for _, y in walk["polygon"])
    if chamber:
        fixed_sections.add(22)
    sections = {}
    for start, stop, center, radius, amounts, field in edits:
        samples = {
            start,
            center,
            stop,
            *(center + radius * i / 4 for i in (-3, -2, -1, 1, 2, 3)),
        }
        samples.update(y for y in fixed_sections if start < y < stop)
        for y in sorted(samples):
            if y == start or y == stop:
                sections[y] = None
                continue
            index = bisect_right(forwards, y)
            near, far = stations[index - 1 : index + 1]
            t = (y - near[0]) / (far[0] - near[0])
            left, right, _spring, crown = [
                a + t * (b - a) for a, b in zip(near[1:], far[1:], strict=True)
            ]
            u = 1 - abs(y - center) / radius
            drop, inset_l, inset_r = (
                amplitude * u * u * (3 - 2 * u) for amplitude in amounts
            )
            if right - left - inset_l - inset_r < 2.5:
                raise ValueError(
                    f"{field} leaves insufficient horizontal clearance at {y:g} metres"
                )
            if chamber:
                # Keep the raised walk elevation fixed as the roof approaches
                # the shelf. The throat only has a lower floor.
                floor = level * min(1.0, max(0.0, (y - 22) / 5))
                if drop and crown - floor - drop < 2.1:
                    raise ValueError(
                        f"{field} leaves insufficient roof clearance at {y:g} metres"
                    )
                sections[y] = (
                    left,
                    right,
                    inset_l,
                    inset_r,
                    floor,
                    drop / (crown - floor),
                )
            else:
                sections[y] = (left, right, inset_l, inset_r, 0.0, 0.0)

    cuts = sorted(sections)

    def transform(point):
        x, y = point[:2]
        section = sections.get(y)
        if section is None:
            return point
        left, right, inset_l, inset_r, floor, drop_ratio = section
        if chamber:
            weight = min(1.0, max(0.0, (x - left) / (right - left)))
            x += inset_l - weight * (inset_l + inset_r)
        else:
            x += inset_l if x < 0 else -inset_r
        if len(point) == 2:
            return (x, y)
        z = point[2]
        return (x, y, z - drop_ratio * max(0.0, z - floor))

    # Slice existing triangles, including their diagonals. Recreating strips
    # from interpolated rings can change the surface beyond the edit boundary
    # whenever the original quad's corners are non-coplanar.
    plan["meshes"]["shell"] = _edit_shell(plan["meshes"]["shell"], cuts, transform)
    for walk in plan["walks"]:
        outline = walk["polygon"]
        walk["polygon"] = _edit_outline(outline, cuts, transform)
        if chamber:
            first = min(y for _, y in outline)
            last = max(y for _, y in outline)
            for y in cuts[bisect_left(cuts, first) : bisect_right(cuts, last)]:
                left, right = _side_bounds(walk["polygon"], y)
                old_left, old_right = _side_bounds(outline, y)
                if right - left + 1e-10 < min(2.5, old_right - old_left):
                    raise ValueError(
                        f"profile_edits narrow the {walk['id']} below its walking clearance at {y:g} metres"
                    )

    for mount in ("landmark", "shelf", "opposed"):
        if mount in plan["mounts"]:
            x, y, _ = plan["mounts"][mount]
            walk_id = "shelf" if mount == "landmark" else mount
            polygon = next(
                walk["polygon"] for walk in plan["walks"] if walk["id"] == walk_id
            )
            left, right = _side_bounds(polygon, y)
            if not left < x < right:
                raise ValueError(
                    f"profile_edits displace the fixed {mount} fitting at {y:g} metres"
                )
    if ramp and chamber:
        _check_chamber_ramp(plan, cuts, level)

    if chamber:
        plan["skylight"] = _edit_outline(plan["skylight"], cuts, transform)
        bands = []
        for band, near, far in zip(
            plan["terrain_bands"], stations[:-1], stations[1:], strict=True
        ):
            a, b = near[0], far[0]
            ys = [a, *_region_cuts(cuts, a, b), b]
            for start, stop in pairwise(ys):
                matching = any(
                    edit_start <= start and stop <= edit_stop
                    for edit_start, edit_stop, *_ in edits
                )
                if len(ys) == 2 and not matching:
                    bands.append(band)
                    continue
                bounds, caps = [], []
                for y in (start, stop):
                    t = (y - a) / (b - a)
                    left, right, _, crown = [
                        v + t * (w - v) for v, w in zip(near[1:], far[1:], strict=True)
                    ]
                    bounds.append(
                        (y, transform((left, y))[0], transform((right, y))[0])
                    )
                    caps.append(transform((0.0, y, crown))[2])
                bands.append(
                    {
                        "polygon": _walk("band", bounds, 0.0)["polygon"],
                        "ceiling": max(caps) if matching else band["ceiling"],
                    }
                )
        plan["terrain_bands"] = bands
    else:
        plan["stacked_walk_probe"] = list(transform(plan["stacked_walk_probe"]))


def build_plan(
    layout,
    *,
    width=4.0,
    ledge_height=3.0,
    skylight_offset=0.0,
    ramp=True,
    seed=0,
    profile_edits=None,
):
    """Return a deterministic cavern in metres along the right, forward and up axes.

    Walk polygons use XY coordinates. A sloping walk uses a centerline with
    endpoint heights and full width. The 'end' mesh is replaceable against
    the terminal profile. Only the chamber has an adjustable skylight.
    """
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of {', '.join(LAYOUTS)}")
    width = _number("width", width, 2.5, 8)
    level = _number("ledge_height", ledge_height, 1.5, 4)
    offset = _number("skylight_offset", skylight_offset, -3.5, 3.5)
    if layout == "opposed_ledges" and offset:
        raise ValueError(
            "skylight_offset applies to low_entry_chamber only; opposed_ledges is open"
        )
    if not isinstance(ramp, bool):
        raise TypeError("ramp must be true or false")
    if type(seed) is not int:
        raise TypeError("seed must be an integer")
    edits = (
        [] if profile_edits is None else _profile_controls(layout, profile_edits, ramp)
    )
    rng = Random(seed)
    plan = (
        _chamber(width, level, offset, rng)
        if layout == "low_entry_chamber"
        else _slot(width, level, rng)
    )
    if edits:
        _apply_profile_edits(plan, layout, width, level, ramp, edits)
    endpoints = plan.pop("ramp_endpoints")
    plan.update(mouth_width=width, links=[])
    if ramp:
        mesh, walk = _ramp(*endpoints, level)
        plan["meshes"]["ramp"] = mesh
        plan["walks"].append(walk)
        plan["links"] = [("floor", "ramp"), ("ramp", "shelf")]
    return plan
