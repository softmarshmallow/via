"""Caldera. Loft the hull, step three masts, hang canvas and refit the running rigging.

This drawing uses metres, Y up, +X towards the bowsprit. Convert at the Craft boundary.
"""

import argparse
import sys
from itertools import combinations
from math import cos, pi, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, tree
from shapes import Part, disk, pipe, plate, rect, turn

PAINT = {
    "pitch": ("191D22", 0.12, 0.82, None),
    "oak": ("85502B", 0.06, 0.72, "turned"),
    "teak": ("C38952", 0.08, 0.65, "turned"),
    "plank": ("CD9A6C", 0.04, 0.68, "turned"),
    "copper": ("AA5738", 0.48, 0.62, "turned"),
    "rose": ("C06745", 0.46, 0.66, "turned"),
    "marine": ("145057", 0.13, 0.54, "turned"),
    "gilt": ("EDB35D", 0.60, 0.39, "turned"),
    "window": ("216E80", 0.48, 0.21, None),
    "rigging": ("392A1B", 0.02, 0.86, None),
    "hemp": ("AB8250", 0.02, 0.86, None),
    "linen": ("F3DEB3", 0.01, 0.86, "turned"),
    "flax": ("E0BE85", 0.01, 0.90, "turned"),
    "vermilion": ("AD3724", 0.04, 0.78, "turned"),
}


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def patch(name, finish, rows, *, flip=False, both=False, repeats=(1, 1)):
    """Loft a surface. Columns run across a row. Keep separate normals on the back of canvas."""
    grid = np.array(rows, dtype=float)
    h, w, _ = grid.shape
    points = grid.reshape(-1, 3)
    normals = unit(np.cross(np.gradient(grid, axis=1), np.gradient(grid, axis=0))).reshape(-1, 3)
    uv = np.stack(
        np.meshgrid(np.linspace(0, repeats[0], w), np.linspace(0, repeats[1], h)),
        axis=-1,
    ).reshape(-1, 2)
    starts = np.arange(h * w).reshape(h, w)[:-1, :-1].ravel()
    faces = (starts[:, None] + [0, 1, w + 1, 0, w + 1, w]).reshape(-1, 3)
    if flip:
        normals, faces = -normals, faces[:, ::-1]
    if both:
        faces = np.vstack((faces, faces[:, ::-1] + len(points)))
        points = np.vstack((points, points))
        normals = np.vstack((normals, -normals))
        uv = np.vstack((uv, uv))
    return Part(name, finish, points, normals, uv, faces, (0, 0, 0))


def spar(name, finish, path, radius, end=None, sides=8):
    """Taper a spar, rail or rope along a centreline."""
    path = np.asarray(path, float)
    along = unit(np.gradient(path, axis=0))
    ref = np.eye(3)[np.argmin(abs(along[0]))]
    across = unit(np.cross(along, ref))
    up = np.cross(along, across)
    angles = np.linspace(0, tau, sides + 1)[None, :, None]
    normals = across[:, None] * np.cos(angles) + up[:, None] * np.sin(angles)
    widths = np.linspace(radius, end or radius, len(path))
    grid = path[:, None] + normals * widths[:, None, None]
    body = patch(name, finish, grid, repeats=(1, 2))
    body.normals = normals.reshape(-1, 3)
    # Triangulate each flat end separately from the smooth sides.
    for index, sign in [(0, -1), (-1, 1)]:
        first = len(body.points)
        cap = first + np.arange(1, sides - 1)
        faces = np.stack((np.full_like(cap, first), cap, cap + 1), axis=1)[:, ::sign]
        body.faces = np.vstack((body.faces, faces))
        body.points = np.vstack((body.points, grid[index, :sides]))
        body.normals = np.vstack((body.normals, np.tile(sign * along[index], (sides, 1))))
        a = angles.ravel()[:sides]
        body.uv = np.vstack((body.uv, np.stack((np.cos(a), np.sin(a)), axis=1)))
    return body


def line(name, a, b, r=0.028, sag=0, finish="rigging"):
    path = np.linspace(a, b, 7 if sag else 2)
    path[:, 1] -= sag * np.sin(np.linspace(0, pi, len(path)))
    return spar(name, finish, path, r, sides=5)


def block(name, finish, at, length, height, beam):
    return plate(
        name,
        finish,
        rect(0, 0, length, height),
        -beam / 2,
        beam / 2,
        min(length, height, beam) * 0.1,
        pos=at,
        steps=1,
    )


# From stern to bow. Each station gives longitudinal position, half beam,
# height of the sheer and how far the keel lifts at this end.
STATIONS = [
    (-14.4, 2.85, 6.40, 3.08),
    (-13, 3.15, 6.12, 1.56),
    (-11, 3.52, 5.70, 0.60),
    (-8, 3.83, 5.27, 0.16),
    (-5, 3.98, 5.00, 0.08),
    (-1, 4.06, 4.90, 0.08),
    (4, 4.02, 4.96, 0.08),
    (7, 3.83, 5.08, 0.12),
    (9, 3.51, 5.23, 0.22),
    (11, 2.96, 5.40, 0.46),
    (12.5, 2.22, 5.62, 0.78),
    (13.8, 1.28, 5.87, 1.44),
    (14.55, 0.58, 6.08, 2.03),
    (15, 0.11, 6.26, 2.41),
]


def stations():
    # Cubic interpolation keeps the wales continuous around the shoulders.
    v = np.asarray(STATIONS)
    extended = np.vstack((2 * v[0] - v[1], v, 2 * v[-1] - v[-2]))
    result = []
    for i in range(len(v) - 1):
        a, b, c, d = extended[i : i + 4]
        for t in (0, 0.25, 0.5, 0.75):
            result.append(
                b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (-a + 3 * b - 3 * c + d)))
            )
    loft = np.vstack((result, v[-1]))
    loft[:, 3] = np.maximum(loft[:, 3], 0.08)
    return loft


def side(station, f, hand, proud=0):
    x, beam, deck, bottom = np.asarray(station).T
    # The run narrows into the keel and turns back under the rail.
    breadth = (1 - (1 - f) ** 3.25) ** 0.62 * (1 - 0.06 * f**5)
    rake = (1 - f) ** 2 * ((x / 15) ** 5)
    return np.stack(
        (
            x - 2 * rake,
            bottom + f * (deck - bottom),
            hand * (0.10 + (beam - 0.10) * breadth + proud),
        ),
        axis=-1,
    )


def hull():
    frames = stations()
    yield spar("keel", "pitch", side(frames, 0, 0), 0.08)
    yield patch("keel.shoe", "pitch", [side(frames, 0, h) for h in (-1, 1)])
    for hand in (-1, 1):
        tag = f"hull.{hand}"

        # Offset each roll along the actual surface normal, including the rounded bilge.
        def bevel(f, hand=hand):
            level = side(frames, f, hand)
            course = side(frames, f + 0.0001, hand) - side(frames, f - 0.0001, hand)
            return level + 0.017 * hand * unit(np.cross(np.gradient(level, axis=0), course))

        # Raised strakes leave the dark caulking line visible.
        for j in range(20):
            paint = ("rose" if j % 3 == 1 else "copper") if j < 10 else "oak"
            if j >= 13:
                paint = "marine" if j >= 16 or j == 13 else "flax"
            yield patch(
                f"{tag}.strake{j}",
                paint,
                [
                    side(frames, j / 20, hand),
                    bevel((j + 0.12) / 20),
                    bevel((j + 0.84) / 20),
                    side(frames, (j + 0.96) / 20, hand),
                ],
                flip=hand < 0,
                repeats=(8, 0.4),
            )
            yield patch(
                f"{tag}.pitch{j}",
                "pitch",
                [side(frames, (j + 0.96) / 20, hand), side(frames, (j + 1) / 20, hand)],
                flip=hand < 0,
            )
        for j, (level, r, paint) in enumerate(
            [
                (0.5, 0.11, "pitch"),
                (0.535, 0.055, "gilt"),
                (0.64, 0.096, "pitch"),
                (0.69, 0.068, "gilt"),
                (0.81, 0.09, "gilt"),
                (0.94, 0.035, "gilt"),
                (0.995, 0.11, "teak"),
                (1, 0.045, "gilt"),
            ]
        ):
            yield spar(
                f"{tag}.wale{j}",
                paint,
                side(frames, level, hand, 0.12 if j == 7 else 0.04),
                r,
            )
        # Stanchions, handrails and chain plates follow the sheer.
        edge = side(frames, 1, hand)
        for i, p in enumerate(edge[::2]):
            if p[0] < -9.5:
                continue
            yield spar(f"{tag}.post{i}", "teak", [p, p + [0, 0.88, 0]], 0.069)
        for j, h in enumerate((0.45, 0.9)):
            yield spar(
                f"{tag}.rail{j}",
                "gilt" if j else "marine",
                edge[edge[:, 0] >= -9.5] + [0, h, 0],
                0.072 if j else 0.042,
            )
        for j, x in enumerate(np.arange(-12.5, 12, 1.58)):
            station = [np.interp(x, frames[:, 0], value) for value in frames.T]
            p = tuple(side(station, 0.75, hand, 0.072))
            yield disk(f"{tag}.light{j}", "pitch", p, -0.12, 0.12, 0.245, 0.035, steps=12)
            yield turn(
                f"{tag}.rim{j}",
                "gilt",
                p,
                [
                    (hand * z, r)
                    for z, r in [
                        (0.04, 0.21),
                        (0.04, 0.29),
                        (0.11, 0.30),
                        (0.15, 0.27),
                        (0.15, 0.205),
                        (0.04, 0.21),
                    ]
                ][::hand],
                steps=16,
            )
    # Seal the ends with timber transoms.
    for i, hand in [(0, -1), (-1, 1)]:
        yield patch(
            f"transom.{i}",
            "oak",
            [[side(frames[i], f, h) for h in (1, -1)] for f in np.linspace(0, 1, 81)],
            flip=hand < 0,
        )
    yield patch("deck", "pitch", [side(frames, 1, h) for h in (1, -1)])
    for j in range(28):
        edges = [side(frames, 1, 1 - 2 * (j + u) / 28) + [0, 0.018, 0] for u in (0.03, 0.97)]
        yield patch(f"deck.board{j}", "teak" if j % 3 else "plank", edges, repeats=(8, 0.42))


def quarterdeck():
    # Project a paneled gallery aft over the transom.
    yield block("cabin", "marine", (-12, 6.64, 0), 5.8, 2.45, 5.86)
    for j, (y, l, h, w, paint) in enumerate(
        [
            (6.12, 6.02, 0.22, 6.33, "oak"),
            (6.28, 6.12, 0.12, 6.36, "gilt"),
            (7.6, 6.02, 0.12, 6.22, "gilt"),
            (7.82, 6.17, 0.27, 6.41, "teak"),
        ]
    ):
        yield block(f"gallery{j}", paint, (-12, y, 0), l, h, w)
    for j in range(20):
        yield block(
            f"gallery.board{j}",
            "plank" if j % 3 else "teak",
            (-12, 7.948, (j - 9.5) * 0.309),
            6.0,
            0.05,
            0.301,
        )
    for h in (-1, 1):
        for j in range(6):
            x = -14.48 + j * 0.976
            key = f"cabin.{h}.bay{j}"
            yield block(key, "window", (x, 6.98, h * 2.98), 0.78, 0.89, 0.10)
            yield block(key + ".rib", "gilt", (x - 0.43, 6.96, h * 3.06), 0.088, 1.34, 0.19)
            yield block(key + ".mullion", "teak", (x, 6.98, h * 3.05), 0.054, 0.89, 0.1)
        yield block(f"cabin.{h}.lintel", "gilt", (-12, 7.19, h * 3.06), 5.9, 0.052, 0.105)
        for j in range(11):
            x = -14.9 + 0.58 * j
            yield spar(
                f"cabin.{h}.post{j}",
                "teak",
                [(x, 7.88, h * 3), (x, 8.64, h * 3)],
                0.065,
            )
        yield block(f"cabin.{h}.rail", "gilt", (-12, 8.63, h * 3), 5.9, 0.12, 0.12)
        yield block(f"cabin.{h}.door", "oak", (-9.05, 6.5, h * 1.82), 0.2, 1.82, 1.08)
        yield block(f"cabin.{h}.sill", "gilt", (-8.9, 7.48, h * 1.82), 0.24, 0.15, 1.24)
        pos = (-14.82, 8.3, h * 2.94)
        yield turn(
            f"cabin.{h}.lantern",
            "gilt",
            pos,
            [
                (-1.51, 0),
                (-1.14, 0.33),
                (-1.05, 0.32),
                (-1.05, 0.21),
                (-0.58, 0.21),
                (-0.52, 0.26),
                (-0.42, 0.12),
                (0.32, 0.10),
                (0.32, 0),
            ],
            axis="down",
            steps=8,
        )
        yield disk(f"cabin.{h}.light", "flax", pos, -1.05, -0.57, 0.24, axis="down", steps=8)
    for j in range(7):
        z = (j - 3) * 0.817
        yield block(f"stern.glass{j}", "window", (-14.95, 6.97, z), 0.16, 1, 0.72)
        yield block(f"stern.pilaster{j}", "gilt", (-15, 6.96, z - 0.4), 0.22, 1.34, 0.1)
        yield block(f"stern.rail{j}", "marine", (-14.9, 8.23, z), 0.12, 0.73, 0.11)
    yield block("stern.cap", "gilt", (-14.9, 8.63, 0), 0.14, 0.13, 6.1)
    yield block("stern.lintel", "teak", (-15.06, 7.19, 0), 0.115, 0.064, 5.67)
    for i in range(10):
        yield block(
            f"companionway{i}",
            "teak",
            (-6.65 - 0.24 * i, 5.5 + 0.26 * i, 0),
            0.33,
            0.145,
            1.56,
        )
    for hand in (-1, 1):
        for i, t in enumerate((0.04, 0.35, 0.65, 0.96)):
            start = np.array([-6.48 - 2.58 * t, 5.26 + 2.68 * t, 0.78 * hand])
            yield spar(
                f"companionway.{hand}.post{i}",
                "teak",
                [start, start + [0, 0.81, 0]],
                0.055,
            )
        for level in (0, 0.81):
            yield spar(
                f"companionway.{hand}.{level}",
                "oak" if level == 0 else "gilt",
                [
                    (-6.48, 5.26 + level, 0.78 * hand),
                    (-9.06, 7.94 + level, 0.78 * hand),
                ],
                0.085,
            )


BOW = np.array([22.2, 8.8, 0])


def deck_gear():
    # The wheel sits immediately aft of the mizzen. Turn its rim and hub
    # on the same axis, then run spokes through the rim to form the handles.
    centre = np.array([-11.65, 8.99, 0.0])
    yield block("helm.post", "oak", centre + [0.31, -0.55, 0], 0.28, 1.24, 0.37)
    yield disk("helm.hub", "gilt", centre, -0.16, 0.53, 0.193, 0.045, "x", 20)
    yield pipe("helm.rim", "oak", centre, -0.074, 0.074, 0.76, 0.13, 0.024, "x", 40)
    yield pipe("helm.inlay", "gilt", centre, -0.082, -0.068, 0.722, 0.032, 0.005, "x", 40)
    for i in range(10):
        direction = np.array([0, cos(tau * i / 10), sin(tau * i / 10)])
        yield spar(
            f"helm.spoke{i}",
            "teak",
            [centre + 0.15 * direction, centre + 0.93 * direction],
            0.048,
            0.034,
        )
        yield spar(
            f"helm.tip{i}",
            "gilt",
            [centre + 0.87 * direction, centre + 0.958 * direction],
            0.054,
            0.044,
        )
    # Flared capstan between the main hatch and the foremast.
    root = (5.62, 5, 0)
    yield turn(
        "capstan",
        "oak",
        root,
        [
            (-1.38, 0),
            (-1.38, 0.64),
            (-1.26, 0.72),
            (-1.02, 0.68),
            (-0.94, 0.43),
            (-0.29, 0.36),
            (-0.22, 0.53),
            (0.1, 0.55),
            (0.1, 0),
        ],
        axis="down",
        steps=20,
    )
    for i in range(5):
        yield disk(
            f"capstan.hoop{i}",
            "hemp",
            root,
            -0.49 + 0.048 * i,
            -0.431 + 0.048 * i,
            0.428,
            0.026,
            "down",
            18,
        )
    for h in (-1, 1):
        yield spar(
            f"capstan.handle{h}",
            "teak",
            [(5.62, 6.13, 0.55 * h), (5.62, 6.13, 1.73 * h)],
            0.067,
            0.057,
        )
        yield disk(
            f"capstan.bind{h}",
            "gilt",
            (5.62, 6.13, 0.7 * h),
            -0.086,
            0.086,
            0.106,
            0.027,
            steps=10,
        )


def foredeck():
    heel = np.array([11.6, 5.45, 0])
    yield spar("bowsprit", "teak", [heel, BOW], 0.285, 0.105, 12)
    for i, t in enumerate([0.12, 0.24, 0.28, 0.32, 0.36, 0.40, 0.51, 0.59, 0.67, 0.84, 0.96]):
        section = [heel + (BOW - heel) * (t + d) for d in (-0.007, 0.007)]
        yield spar(
            f"bowsprit.binding{i}",
            "hemp" if i % 2 else "pitch",
            section,
            0.31 - t * 0.18,
        )
    stem = [
        (12.65, 1.95, 0),
        (14.22, 3.47, 0),
        (14.9, 5.24, 0),
        (16.04, 6.39, 0),
        (16.82, 6.54, 0),
    ]
    yield spar("knee", "oak", stem, 0.33, 0.19, 10)
    yield line("bobstay", stem[1], BOW, 0.066)
    for hand in (-1, 1):
        yield line(f"whisker{hand}", (11, 5.05, hand * 2.94), BOW, 0.034)
        for j in range(3):
            trail = [
                (11, 4.83 - 0.25 * j, hand * 2.83),
                (13.8, 5.12 - 0.3 * j, hand * 1.38),
                (15.08, 5.44 - 0.21 * j, hand * 0.77),
                (16.8, 6.53, hand * 0.11),
            ]
            yield spar(f"trail.{hand}.{j}", "gilt" if j != 1 else "marine", trail, 0.094, 0.056)
        yield disk(
            f"scroll{hand}",
            "gilt",
            (16.68, 6.48, hand * 0.18),
            -0.105,
            0.105,
            0.35,
            0.08,
            steps=20,
        )
    for i, x in enumerate((-4, 2.4, 11)):
        y = 5.6 if i == 2 else 5.04
        yield block(f"hatch{i}", "pitch", (x, y, 0), 2.16, 0.41, 2.1)
        for j in range(8):
            yield block(
                f"hatch{i}.grate{j}",
                "teak",
                (x - 0.94 + 0.27 * j, y + 0.22, 0),
                0.143,
                0.095,
                2.12,
            )
        for h in (-1, 1):
            yield block(f"hatch{i}.rim{h}", "oak", (x, y + 0.22, h * 1.1), 2.24, 0.16, 0.16)


# Mast positions and heights. Each yard gives its height, full span and sail drop.
MASTS = {
    "main": (-1, 29, 17.9),
    "fore": (8.1, 27.12, 15.9),
    "mizzen": (-9.85, 23.65, 15.6),
}
YARDS = {
    "main": [(17.25, 11.5, 8.45), (23.35, 9.4, 5.7), (27.83, 6.9, 4.1)],
    "fore": [(15.2, 9.4, 7.15), (20.9, 8.2, 5.3), (24.88, 6.1, 3.68)],
    "mizzen": [(19.1, 6.8, 3.27), (21.8, 5.2, 2.36)],
}
SPAN = np.array([-sin(0.51), 0, cos(0.51)])
WIND = np.array([cos(0.51), 0, sin(0.51)])
UP = np.array([0.0, 1.0, 0.0])
HEAD_DROP = 0.095  # From the yard centreline to the top hem, metres.
STORM_FRACTION = 0.34


def lead(name, hand):
    # Fixed locations on the side rails for the lower sheets.
    x, y, z = {
        "main": (-3.4, 5.36, 3.91),
        "fore": (5.84, 5.41, 3.71),
        "mizzen": (-12.1, 8.43, 3),
    }[name]
    return np.array([x, y, z * hand])


def standing_rigging(name):
    x, top, cross = MASTS[name]
    for j, (base, head, r) in enumerate(
        [
            (4.73, cross + 0.78, 0.36),
            (cross - 0.6, top - 3.2, 0.245),
            (top - 4, top, 0.15),
        ]
    ):
        yield spar(f"{name}.stick{j}", "teak", [(x, base, 0), (x, head, 0)], r, r * 0.68, 12)
        for i, t in enumerate((0.06, 0.11, 0.48, 0.78, 0.91)):
            y = base + (head - base) * t
            yield disk(
                f"{name}.hoop{j}.{i}",
                "pitch",
                (x, y, 0),
                -0.099,
                0.099,
                r * (1.08 - 0.32 * t),
                0.02,
                "down",
                12,
            )
    for i, (y, w) in enumerate([(cross, 1.27), (top - 3.5, 0.73)]):
        yield turn(
            f"{name}.top{i}",
            "oak",
            (x, y, 0),
            [(-0.19, 0), (-0.19, w), (0, w), (0.46, 0.38), (0.46, 0)],
            "down",
            16,
        )
        yield disk(
            f"{name}.top{i}.edge",
            "gilt",
            (x, y, 0),
            -0.17,
            -0.06,
            w + 0.036,
            0.024,
            "down",
            16,
        )
    for hand in (-1, 1):
        yield block(f"{name}.lead.{hand}", "oak", lead(name, hand) - UP * 0.13, 0.43, 0.62, 0.24)
        label = f"{name}.shrouds.{hand}"
        width = {"main": 4.06, "fore": 3.73, "mizzen": 3.47}[name]
        bot = 7.84 if name == "mizzen" else 4.77
        yield block(
            label + ".channel",
            "oak",
            (x - 1.08, bot, hand * (width - 0.18)),
            3.32,
            0.24,
            0.86,
        )
        for j, (low, high) in enumerate([(bot, cross), (cross + 0.2, top - 3.48)]):
            deck = j == 0

            def shroud(t, edge, level=low, cap=high, lower=deck, hand=hand, width=width):
                foot = (
                    x + (0.34 - 2.86 * edge if lower else 0.18 - 1.22 * edge),
                    level,
                    hand * (width if lower else 1.09),
                )
                head = (x + 0.08 - 0.57 * edge, cap, hand * 0.24)
                return np.array(foot) * (1 - t) + np.array(head) * t

            for i in range(5):
                first = shroud(0, i / 4)
                key = f"{label}.{j}.{i}"
                yield line(key, first, shroud(1, i / 4), 0.042 if deck else 0.03)
                if deck:
                    yield disk(
                        key + ".deadeye",
                        "teak",
                        tuple(first + [0, 0.28, 0]),
                        -0.12,
                        0.12,
                        0.20,
                        0.045,
                        steps=9,
                    )
                    yield line(key + ".plate", first, first + [0, -0.94, -hand * 0.26], 0.055)
            for i, y in enumerate(np.arange(low + 0.63, high - 0.54, 0.456)):
                t = (y - low) / (high - low)
                yield line(
                    f"{label}.{j}.step{i}",
                    shroud(t, 0),
                    shroud(t, 1),
                    0.026,
                    finish="hemp",
                )
        yield line(
            label + ".backstay",
            (x, top - 0.61, 0),
            (x - 3.39, bot + 0.09, hand * (width - 0.31)),
            0.034,
            0.18,
        )


def set_sail(name, level, storm, miss):
    x, top, _ = MASTS[name]
    y, width, drop = YARDS[name][level]
    key = name + "." + ("course", "topsail", "royal")[level]
    centre = np.array([x, y, 0]) + 0.45 * WIND
    yard = centre + width * 0.545 * SPAN
    yield spar(
        key + ".yard",
        "oak",
        [2 * centre - yard, yard],
        0.14 if not level else 0.10,
        sides=10,
    )
    for h in (-1, 1):
        tip = centre + h * width * 0.54 * SPAN
        yield line(f"{key}.lift.{h}", tip, (x, min(top, y + 2.98), 0), 0.032, 0.05)
        for j in range(3):
            p = tip - (0.11 + 0.106 * j) * h * SPAN
            yield spar(
                f"{key}.tie.{h}.{j}",
                "hemp",
                [p - 0.036 * SPAN, p + 0.036 * SPAN],
                0.15 if not level else 0.11,
            )
    storm_course = storm and key == "main.course"
    panels = 14 if not level else 10

    def cloth(u, v, short=storm_course):
        # u across the yard, v down the sail. Cut a shallow arch at the foot.
        height = drop * (STORM_FRACTION if short else 1)
        ripple = (0.026 if short else 0.017) * cos(2 * pi * panels * u)
        centreline = 4 * u * (1 - u)
        belly = height * (0.22 + 0.08 * centreline) * sin(pi * 0.78 * v)
        if short:
            belly += 0.019 * sin(6 * pi * v)
        depth = 0.11 + belly + ripple
        spread = (u - 0.5) * width * (0.976 + v * (0.028 if short else 0.088) - 0.056 * sin(pi * v))
        cut = height * v * (1 - centreline * (0.08 if short else 0.13) * v**2)
        return centre + SPAN * spread + WIND * depth - UP * (cut + HEAD_DROP)

    def panel(tag, colour, curve, cols, rows):
        return patch(
            key + "." + tag,
            colour,
            [[curve(u, v) for u in np.linspace(0, 1, cols + 1)] for v in np.linspace(0, 1, rows + 1)],
            both=True,
            repeats=(3, 2),
        )

    # The yard stands forward of the mast. A wooden saddle and rope
    # lashings keep the spar and sail attached along the head.
    yield spar(key + ".saddle", "oak", [(x, y, 0), centre], 0.161, 0.135)
    for i in range(panels + 1):
        u = i / panels
        rail = centre + SPAN * (u - 0.5) * width * 0.976
        yield line(f"{key}.lashing{i}", rail + 0.06 * UP, cloth(u, 0), 0.036, finish="hemp")
    yield panel("cloth", "linen", cloth, 4 * panels, 24)
    for i in range(panels + 1):
        seam = [cloth(i / panels, t) for t in np.linspace(0, 1, 25)]
        yield spar(
            f"{key}.seam{i}",
            "hemp" if i in (0, panels) else "flax",
            seam,
            0.047 if i in (0, panels) else 0.018,
            sides=5,
        )
    for j, v in enumerate((0.0, 0.935, 1.0)):
        yield spar(
            f"{key}.hem{j}",
            "hemp" if j != 1 else "flax",
            [cloth(u, v) for u in np.linspace(0, 1, panels * 4 + 1)],
            0.036,
            sides=5,
        )

    if level == 0:

        def border(u, v):
            return cloth(u, 0.026 + v * 0.065) + WIND * 0.028

        yield panel("border", "vermilion", border, 4 * panels, 4)
    if key == "main.course":
        # Both sails carry the same mark, sized for their drop.
        spread = STORM_FRACTION if storm_course else 1

        def sun(u, v):
            angle = 2 * pi * u
            radius = 0.036 + 0.071 * v
            return (
                cloth(
                    0.5 + spread * radius * cos(angle),
                    0.415 + radius * 1.39 * sin(angle),
                )
                + WIND * 0.052
            )

        yield panel("sun", "vermilion", sun, 48, 7)
        for j in range(12):

            def ray(u, v, index=j):
                radius = 0.122 + v * (0.109 if index % 3 == 0 else 0.063)
                angle = tau * index / 12 + (u - 0.5) * (0.357 - 0.332 * v)
                return (
                    cloth(
                        0.5 + spread * radius * cos(angle),
                        0.415 + 1.39 * radius * sin(angle),
                    )
                    + WIND * 0.052
                )

            yield panel(f"ray{j}", "vermilion", ray, 5, 7)
    for h in (-1, 1):
        u = 0 if h < 0 else 1
        clew = cloth(u, 1)
        tie = cloth(u, 1, False) if miss and storm_course and h == 1 else clew
        if level:
            lower, span, _ = YARDS[name][level - 1]
            tail = np.array([x, lower, 0]) + 0.45 * WIND + SPAN * h * span * 0.52
        else:
            tail = lead(name, h)
        yield line(f"{key}.sheet.{h}", tie, tail, 0.043, 0.13, "hemp")
        yield line(f"{key}.leech.{h}", clew, centre + SPAN * h * width * 0.54, 0.032, 0.06)


def staysails():
    for j, (y, t) in enumerate([(27.04, 0.98), (26.94, 0.57)]):
        tag = f"jib{j}"
        a = np.array([8.1, y, 0])
        b = np.array([11.6, 5.45, 0]) * (1 - t) + BOW * t
        yield line(tag + ".stay", a, b, 0.041)
        head = a + (0.13 if not j else 0.36) * (b - a)
        tack = b - 0.071 * (b - a)
        clew = np.array(
            [
                16.74 if not j else 11.35,
                11.35 if not j else 8.43,
                0.21 if not j else 0.56,
            ]
        )

        def cut(u, v, peak=head, foot=tack, corner=clew):
            along = peak * (1 - v) + foot * v
            return along + (corner - foot) * v * u + WIND * 1.42 * v * (1 - v * u) * sin(pi * u)

        yield patch(
            tag,
            "linen",
            [[cut(u, v) for u in np.linspace(0, 1, 17)] for v in np.linspace(0.01, 1, 29)],
            both=True,
            repeats=(2, 3),
        )
        for i, u in enumerate(np.linspace(0, 1, 9)):
            yield spar(
                f"{tag}.seam{i}",
                "hemp",
                [cut(u, v) for v in np.linspace(0.01, 1, 29)],
                0.04 if i in (0, 8) else 0.024,
                sides=5,
            )
        yield spar(tag + ".foot", "hemp", [cut(u, 1) for u in np.linspace(0, 1, 17)], 0.044)
        yield block(
            tag + ".cleat",
            "oak",
            (8.4 + 0.65 * j, 5.5, 3.31 - 0.08 * j),
            0.27,
            0.64,
            0.34,
        )
        yield line(tag + ".sheet", clew, (8.4 + 0.65 * j, 5.63, 3.31 - 0.08 * j), 0.035, 0.18)
    for name, other in [("mizzen", "main"), ("main", "fore")]:
        x, top, _ = MASTS[name]
        xx, head, _ = MASTS[other]
        yield line(name + ".headstay", (x, top - 0.5, 0), (xx, head - 0.44, 0), 0.036, 0.38)
        yield line(name + ".spring", (x, top - 0.62, 0), (xx, head - 3.56, 0), 0.033, 0.28)

    # Aft spanker. Two spars share the luff at the mizzen mast.
    mast = MASTS["mizzen"][0]

    def wing(u, v):
        return np.array(
            [
                mast - 0.38 - u * (6.1 - 0.62 * v),
                10.11 + u * 0.96 + v * (4.58 + 1.44 * u),
                0.92 * sin(pi * u) * sin(pi * v),
            ]
        )

    yield patch(
        "spanker",
        "flax",
        [[wing(u, v) for u in np.linspace(0, 1, 19)] for v in np.linspace(0, 1, 13)],
        both=True,
    )
    for i in range(10):
        yield spar(
            f"spanker.seam{i}",
            "hemp",
            [wing(i / 9, v) for v in np.linspace(0, 1, 13)],
            0.022,
        )
    for j in (0, 1):
        yield spar(f"spanker.boom{j}", "teak", [wing(-0.06, j), wing(1.07, j)], 0.134, 0.083)
    yield line("spanker.lift", wing(1.055, 1), (mast, 19.35, 0), 0.039, 0.24)
    yield line("spanker.pendant", wing(1.055, 0), wing(1.055, 1), 0.039)
    yield line("spanker.sheet", wing(1, 0), (-13, 8, 1.46), 0.054, 0.19)


def flags():
    for name, (x, y, _) in MASTS.items():
        yield disk(name + ".finial", "gilt", (x, y, 0), -0.075, 0.14, 0.143, 0.067, "down", 10)
        length = 4.64 if name == "main" else 3.1

        def fly(t, v, length=length, x=x, y=y):
            return (
                x + 0.05 + t * length - 0.67 * t**4 * sin(pi * v),
                y - 0.18 - 0.76 * v + 0.34 * t * sin(2 * pi * t) - 0.41 * t,
                t * 0.54 * sin(3 * pi * t),
            )

        yield patch(
            name + ".pennant",
            "vermilion",
            [[fly(t, v) for t in np.linspace(0, 1, 25)] for v in np.linspace(0, 1, 7)],
            both=True,
        )


def inspect(model, receipt, storm):
    parts = dict(geometry(model, receipt))
    # A stay through a sail or a mast through the stair can hide in a broadside.
    canvas = {
        name: tree(faces)
        for name, faces in parts.items()
        if name.endswith(".cloth") or name in ("spanker", "jib0", "jib1")
    }
    for a, b in combinations(canvas, 2):
        if canvas[a].overlap(canvas[b]):
            raise ValueError(f"{a} crosses {b}. Adjust the cut or yard spacing.")
    for key, faces in parts.items():
        if key.endswith((".stay", ".headstay", ".spring")):
            stay = tree(faces)
            for name, sail in canvas.items():
                if not key.startswith(name + ".") and stay.overlap(sail):
                    raise ValueError(f"{key} crosses {name}. Lead the stay above the yard.")
    stairs = [faces for name, faces in parts.items() if name.startswith("companionway")]
    if tree(parts["mizzen.stick0"]).overlap(tree(np.concatenate(stairs))):
        raise ValueError("Mizzen crosses the companionway. Step it farther aft.")
    # A clew is the outermost point of the canvas along the yard. At the
    # bottom hem both corners project farther than the head of this sail.
    yard, _, drop = YARDS["main"][0]
    rise_mm = (yard - HEAD_DROP - drop * (STORM_FRACTION if storm else 1)) * 1000
    vertices = parts["main.course.cloth"].reshape(-1, 3)
    for hand in (-1, 1):
        clew = vertices[(vertices @ SPAN * hand).argmax()]
        name = f"main.course.sheet.{hand}"
        sheet = tree(parts[name])
        distance = sheet.find_nearest(clew)[3]
        if distance is None:
            raise ValueError(f"{name} is missing. Restore the sheet.")
        if distance > 0.1:
            raise ValueError(f"{name} misses its corner by {distance:.1f} mm. Retie it at the new clew.")
        if abs(clew[1] - rise_mm) > 0.1:
            raise ValueError("Check the main course drop against the set of the sheets.")
        # The other end is belayed in the fixed wooden chock.
        chock = tree(parts[f"main.lead.{hand}"])
        if not chock.overlap(sheet):
            raise ValueError(f"{name} misses the lead. Run the sheet through its deck chock.")
    print("Both sheets seated on the main course and led into their chocks.")


def draw(folder, storm, miss):
    parts = [*hull(), *quarterdeck(), *deck_gear(), *foredeck(), *staysails(), *flags()]
    for name in MASTS:
        parts.extend(standing_rigging(name))
        for level in range(len(YARDS[name])):
            parts.extend(set_sail(name, level, storm, miss))
    for part in parts:
        part.points *= 1000
        part.at = tuple(float(x) * 1000 for x in part.at)
    x, y, _ = MASTS["main"]
    mounts = {"keel": (0, 0, 0), "main": (x * 1000, y * 1000, 0), "bow": BOW * 1000}
    model, receipt = encode(parts, mounts, "close", palette=PAINT)
    inspect(model, receipt, storm)
    write_pack(folder, "ship", {"close": (model, receipt)})
    print(
        len(parts),
        "parts",
        sum(len(p.faces) for p in parts),
        "triangles",
        receipt["sha256"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--edit",
        action="store_true",
        help="replace the main course with the shorter storm cut",
    )
    parser.add_argument(
        "--miss-sheet",
        action="store_true",
        help="leave one sheet on the old clew when replacing the main course",
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.miss_sheet and not args.edit:
        parser.error("--miss-sheet requires --edit to demonstrate the change of clew.")
    draw(args.folder, args.edit, args.miss_sheet)
