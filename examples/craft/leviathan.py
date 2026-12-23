"""Vesperjaw. Place overlapping scales and fin rays directly on a curved skin.

Draw in metres about the hinge, Y up. Convert to mm at the Craft boundary.
"""

import argparse
import sys
from math import cos, pi, radians, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import grid

# Blue-black bone, a pale throat and the amber filaments of the night displays.
PAINT = {
    "abyss": ("111B33", 0.11, 0.47, "turned"),
    "slate": ("21445B", 0.24, 0.39, "turned"),
    "shell": ("237783", 0.35, 0.34, "turned"),
    "peacock": ("35B6B4", 0.28, 0.36, "turned"),
    "mist": ("A0DCCF", 0.18, 0.42, "turned"),
    "lime": ("AEFFDF", 0.09, 0.30, None),
    "fang": ("FFF3BD", 0.13, 0.30, None),
    "ray": ("F5A748", 0.38, 0.37, "turned"),
    "coral": ("E65024", 0.15, 0.37, "turned"),
    "garnet": ("97233B", 0.19, 0.41, "turned"),
    "throat": ("4B132C", 0.03, 0.42, None),
    "web": ("167D92", 0.14, 0.48, "turned"),
    "obsidian": ("070A1C", 0.10, 0.14, None),
}


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def curve(knots, t):
    """Interpolate the drawing stations. A pair of end guides fixes the end slopes."""
    k = np.array(knots, float)
    points = np.vstack((2 * k[0] - k[1], k, 2 * k[-1] - k[-2]))
    i = np.clip(np.floor(t).astype(int), 0, len(k) - 2)
    u = (np.asarray(t) - i)[..., None]
    a, b, c, d = (points[i + offset] for offset in range(4))
    return b + u * 0.5 * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))


def thread(name, finish, knots, sides=8, steps=5):
    """Sweep a tapered strand. Each knot gives XYZ and radius."""
    values = curve(knots, np.linspace(0, len(knots) - 1, (len(knots) - 1) * steps + 1))
    origin = np.asarray(knots[0][:3])
    centres, radius = values[:, :3] - origin, values[:, 3]
    axis = unit(np.gradient(centres, axis=0))
    # Carry the section around bends without changing the seam.
    across = np.eye(3)[np.argmin(abs(axis[0]))]
    sections = []
    for tangent in axis:
        across = unit(across - np.dot(across, tangent) * tangent)
        sections.append(across)
    a = np.array(sections)
    b = np.cross(axis, a)
    angle = np.linspace(0, tau, sides + 1)[None, :, None]
    radials = a[:, None] * np.cos(angle) + b[:, None] * np.sin(angle)
    rows = centres[:, None] + radials * radius[:, None, None]
    return capped(grid(name, finish, rows, row_first=False, smooth_seams=True), sides).translated(origin)


def bud(name, finish, centre, radii, tilt=0, sides=16):
    t = np.linspace(-1.55, 1.55, sides // 2 + 1)[:, None]
    a = np.linspace(0, tau, sides + 1)[None, :]
    rows = np.stack(np.broadcast_arrays(np.cos(a) * np.cos(t), np.sin(a) * np.cos(t), np.sin(t)), -1)
    c, s = cos(tilt), sin(tilt)
    rows = (rows * radii) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    part = grid(name, finish, rows, row_first=False, smooth_seams=True)
    return capped(part.translated(centre), sides)


# Start in the jaw, rise behind the shoulder and curl the slender tail overhead.
# XYZ, section height and half-width. The edit only affects the front of the trunk.
SPINE = [
    (-0.8, 0.22, 0.36, 0.70, 0.82),
    (0, 0.15, 0, 1.47, 1.31),
    (1.7, 0.51, -0.77, 1.73, 1.47),
    (3.6, 0.87, -1.52, 1.67, 1.37),
    (5.6, 1.18, -2.23, 1.37, 1.12),
    (7.4, 1.57, -3.1, 1.12, 0.96),
    (9.1, 2.31, -3.9, 0.92, 0.81),
    (10.1, 3.64, -4.3, 0.78, 0.65),
    (10.16, 5.34, -4.16, 0.61, 0.54),
    (9.5, 6.62, -3.9, 0.55, 0.45),
    (8.26, 7.44, -3.35, 0.50, 0.40),
    (6.76, 7.87, -2.66, 0.44, 0.36),
    (5.2, 8.12, -2, 0.36, 0.30),
    (3.7, 8.46, -1.5, 0.32, 0.27),
    (2.33, 9.15, -1.1, 0.22, 0.19),
    (1.82, 9.7, -1, 0.05, 0.04),
]


def skin(s, angle, edited, extra=0):
    """Measure around each ring from the dorsal seam towards the near flank."""
    s, angle, extra = np.broadcast_arrays(s, angle, extra)
    shape = curve(SPINE, s)
    spine = shape[..., :3]
    tangent = unit((curve(SPINE, s + 0.001) - curve(SPINE, s - 0.001))[..., :3])
    up = unit(np.cross((0, 0, 1), tangent))
    flank = np.cross(tangent, up)
    if edited:
        waist = np.clip(1 - ((s - 3.6) / 2.15) ** 2, 0, 1) ** 2
        shape[..., 3] -= 0.36 * waist
        shape[..., 4] -= 0.17 * waist
    y = (shape[..., 3] + extra) * np.cos(angle)
    z = (shape[..., 4] + extra) * np.sin(angle)
    return spine + up * y[..., None] + flank * z[..., None]


def rim(name, outer, inner, hand):
    # Return the three exposed edges to the skin. The leading edge tucks
    # under the preceding scale, and the same edge on a gill meets the skull.
    def border(surface):
        return np.concatenate((surface[:-1, -1], surface[-1, ::-1], surface[-2::-1, 0]))

    return grid(name + ".rim", "slate", [border(outer), border(inner)], row_first=True, flip=hand < 0)


def body(edited):
    t = np.linspace(0, 14.05, 337)[:, None]
    a = np.linspace(0, tau, 65)[None, :]
    rows = skin(t, a, edited)
    yield capped(grid("trunk", "abyss", rows, row_first=False, repeats=(3, 20), smooth_seams=True), 64)
    for hand in (-1, 1):
        # A row of long overlapping shields swept back into a keel.
        for row, (angle, finish) in enumerate(
            [
                (0.21, "slate"),
                (0.63, "shell"),
                (1.05, "peacock"),
                (1.47, "shell"),
                (1.89, "slate"),
                (2.31, "peacock"),
                (2.73, "mist"),
                (3.05, "mist"),
            ]
        ):
            t = np.linspace(0, 1, 8)[:, None]
            v = np.linspace(-1, 1, 9)[None, :]
            for i in range(36):
                station = 1.58 + (i + (row % 2) * 0.45) * 0.35
                reach = 0.33 + (0.22 if row < 5 else 0.10) * (1 - v**2)
                s = station + t * reach + 0.06 * v
                width = 0.079 if row == 7 else 0.226
                theta = hand * (angle + width * v + (0.008 if row == 7 else 0.058) * np.sin(pi * t))
                h = np.interp(station, [1, 6, 14], [1, 0.65, 0.24])
                relief = h * (-0.018 + 0.11 * t + (0.025 + 0.05 * t) * (1 - abs(v)))
                name = f"scale.{hand}.{row}.{i}"
                rows = skin(s, theta, edited, relief)
                yield grid(name, finish, rows, row_first=False, flip=hand < 0)
                yield rim(name, rows, skin(s, theta, edited, -0.052 * h), hand)
                if row == 0 and 15 <= i < 33:
                    # Short recurved barbs along the outside of the turn.
                    a, b, c = skin(
                        station + np.array([0.11, 0.32, 0.66]),
                        hand * 0.13,
                        edited,
                        np.array([0.01, 0.28, 0.48]) * (1 - 0.68 * (i - 15) / 18),
                    )
                    yield thread(
                        name + ".barb", "mist", [(*a, h * 0.11), (*b, h * 0.078), (*c, h * 0.006)], 7
                    )
                if row == 3:
                    # Bioluminescent chain with a larger organ every third link.
                    radius = h * (0.085 if i % 3 == 0 else 0.045)
                    yield bud(name + ".organ", "lime", rows[5, 4], np.full(3, radius), sides=10)
                if row == 4 and i % 3 == 0:
                    yield bud(
                        name + ".light", "lime", rows[-2, 4], np.array([0.066, 0.071, 0.068]) * h, sides=10
                    )
                if row in (1, 3):
                    points = rows[-1, ::2]
                    yield thread(
                        name + ".lip", "ray" if row == 1 else "mist", [(*p, h * 0.018) for p in points], 6, 2
                    )


def fan(name, roots, tips, bow, radius, *, warm=False, spots=False):
    """A pleated membrane, scalloped between the long rays. Ribs follow those same folds."""
    t = np.linspace(0, 1, 21)[:, None, None]
    n = len(roots) - 1
    s = np.linspace(0, n, n * 6 + 1)
    start = curve(roots, s)
    end = curve(tips, s)
    wave = np.sin(pi * s) ** 2
    r = t * (0.91 - 0.069 * wave[:, None] * t**2)
    points = start + (end - start) * r + bow * (np.sin(pi * r) + 0.10 * wave[:, None] * r)
    for label, finish, band in [
        ("web", "garnet" if warm else "web", points[:13]),
        ("fringe", "coral" if warm else "peacock", points[12:19]),
        ("edge", "ray" if warm else "mist", points[18:]),
    ]:
        sheet = grid(name + "." + label, finish, band, row_first=False, repeats=(n / 4, 1))
        # Give the underside its own lighting normals.
        sheet.faces = np.vstack((sheet.faces, sheet.faces[:, ::-1] + len(sheet.points)))
        sheet.points = np.vstack((sheet.points, sheet.points))
        sheet.normals = np.vstack((sheet.normals, -sheet.normals))
        sheet.uv = np.vstack((sheet.uv, sheet.uv))
        yield sheet
    for i, tip in enumerate(tips):
        # Both web and rays use the same folded stations. Project the tips
        # beyond the membrane and taper them independently.
        profile = [(*p, radius * (1 - 0.85 * j / 20)) for j, p in enumerate(points[:, i * 6])]
        profile.append((*tip, radius * 0.035))
        yield thread(f"{name}.ray.{i}", "ray" if warm else "mist", profile, 10, 1)
        if spots and i < n:
            centre = points[14 + (i % 2), i * 6 + 3]
            yield bud(f"{name}.spot.{i}", "slate", centre, (0.084, 0.080, 0.080), sides=12)
            yield bud(
                f"{name}.spark.{i}", "lime", points[16 + (i % 2), i * 6 + 3], (0.048, 0.048, 0.048), sides=10
            )
        if i < n:
            for offset in (2, 4):
                rows = points[6::2, i * 6 + offset]
                yield thread(
                    f"{name}.vein.{i}.{offset}",
                    "coral" if warm else "shell",
                    [(*p, radius * (0.14 - k * 0.012)) for k, p in enumerate(rows)],
                    6,
                    2,
                )


def vertebrae(edited):
    """Dorsal segment centres between the shoulder and the turn."""
    return np.linspace(3, 6.5, 16 if edited else 12)


def crest(edited, miss):
    stations = vertebrae(edited)
    # The transverse arches of the dorsal vertebrae break through the
    # armour. Each ray crosses the bone before reaching its skin seat.
    for i, s in enumerate(stations):
        angles = np.linspace(-0.60, 0.60, 11)
        reach = (angles / 0.60) ** 2
        arch = skin(s + 0.12 * reach, angles, edited, 0.112 - 0.14 * reach)
        yield thread(
            f"vertebra.{i}", "ray", [(*p, 0.088 - 0.055 * r) for p, r in zip(arch, reach, strict=True)], 10, 2
        )
    count = len(stations)
    roots = skin(stations, 0, edited, -0.06)
    if miss:
        roots[0] = skin(stations[0], 0, False, -0.06)
    tips = skin(stations, 0, edited)
    for i, u in enumerate(np.linspace(0, 1, count)):
        length = (4.05 if edited else 3.02) * (1 - u) ** 1.47 + 0.51
        tips[i] += np.array([0.74 + 0.88 * (1 - u), length, -0.09 + 0.70 * (1 - u)])
    yield from fan("crest", roots, tips, np.array([-0.31, 0.09, 0.10]), 0.061, warm=True)


def capped(part, sides):
    """Close the two ring ends with flat triangles and separate cap normals."""
    for pts, reverse in [(part.points[:sides], True), (part.points[-sides - 1 : -1], False)]:
        if reverse:
            pts = pts[::-1]
        centre = pts.mean(0)
        normal = unit(np.cross(pts[0] - centre, pts[1] - centre))
        i = np.arange(sides)
        faces = np.column_stack((i, (i + 1) % sides, np.full(sides, sides)))
        part.faces = np.vstack((part.faces, faces + len(part.points)))
        part.points = np.vstack((part.points, pts, centre))
        part.normals = np.vstack((part.normals, np.tile(normal, (sides + 1, 1))))
        part.uv = np.vstack((part.uv, np.zeros((sides + 1, 2))))
    return part


def fins(edited):
    for hand in (-1, 1):
        u = np.linspace(0, 1, 15)
        roots = skin(2.1 + 1.95 * u, hand * (1.81 - 0.06 * u), edited, -0.09)
        tips = curve(
            [
                (5.9, -5.77, 5.47),
                (5.43, -4.52, 5.14),
                (6.2, -3.29, 4.59),
                (7.2, -2.90, 4.30),
                (8.4, -2.66, 3.63),
                (9.77, -2.50, 2.8),
            ],
            u * 5,
        )
        if hand < 0:
            # The far fin banks down. Keep its ray order across the roll.
            tips = curve(
                [
                    (1.78, -5.47, -5.21),
                    (2.37, -4.17, -5.56),
                    (3.8, -3.86, -5.73),
                    (5.47, -3.39, -5.73),
                    (7.7, -2.23, -5.69),
                ],
                u * 4,
            )
        yield from fan(f"wing.{hand}", roots, tips, np.array([-0.71, -0.24, 0.47 * hand]), 0.074, spots=True)
        # Trailing pair on either side of the turn.
        roots = skin(5.5 + np.linspace(0, 0.8, 8), hand * 2.23, edited, -0.07)
        tips = curve(
            [
                (12.8, -1.3, -2.46 + hand * 1.91),
                (12.35, -0.4, -2.76 + hand * 1.54),
                (11.97, 0.6, -3.4 + hand * 1.44),
                (12.06, 1.78, -4.1 + hand * 1.37),
            ],
            np.linspace(0, 3, len(roots)),
        )
        yield from fan(f"rudder.{hand}", roots, tips, np.array([-0.45, -0.43, hand * 0.21]), 0.048)
    u = np.linspace(0, 1, 21)
    roots = skin(13.83 - 0.4 * u, 0, False, -0.045 - 0.34 * u)
    tips = curve(
        [
            (-3.30, 12.6, -1.0),
            (-2.80, 11.8, -0.97),
            (-1.6, 10.53, -0.82),
            (-0.77, 9.20, -0.79),
            (-1.41, 8.35, -1.09),
            (-2.42, 7.64, -1.24),
            (-4.12, 6.95, -1.41),
        ],
        u * 6,
    )
    yield from fan("tail", roots, tips, np.array([-0.35, 0.05, 0.12]), 0.043, warm=True)


# The closed profile of each jaw follows the gum line at its widest chord.
# X, centre height, vertical radius, half-width
SKULL = [
    (-3.97, 0.32, 0.05, 0.08),
    (-3.86, 0.35, 0.19, 0.52),
    (-3.4, 0.39, 0.29, 0.86),
    (-2.85, 0.48, 0.36, 1.02),
    (-2.32, 0.62, 0.47, 1.13),
    (-1.8, 0.78, 0.64, 1.21),
    (-1.25, 0.81, 0.83, 1.42),
    (-0.4, 0.57, 1.19, 1.54),
    (0.6, 0.54, 1.14, 1.56),
    (1.54, 0.66, 0.74, 0.72),
]
JAW = [
    (-3.87, -1.19, 0.028, 0.06),
    (-3.74, -1.35, 0.17, 0.38),
    (-3.31, -1.53, 0.23, 0.72),
    (-2.61, -1.49, 0.255, 0.94),
    (-1.86, -1.31, 0.28, 1.10),
    (-1.20, -1.06, 0.33, 1.30),
    (-0.48, -0.66, 0.49, 1.44),
    (0.08, -0.26, 0.65, 1.52),
    (0.77, -0.12, 0.58, 1.09),
]


def jaw(name, finish, stations):
    t = np.linspace(0, len(stations) - 1, 65)
    x, y, h, w = curve(stations, t).T[..., None]
    a = np.linspace(0, tau, 49)[None, :]
    rows = np.stack(np.broadcast_arrays(x, y + h * np.cos(a), w * np.sin(a)), -1)
    return capped(grid("head." + name, finish, rows, row_first=False, smooth_seams=True), 48)


def teeth(hand, upper):
    stations = SKULL if upper else JAW
    name = "head." + ("upper" if upper else "lower") + f".{hand}"
    side = -1 if upper else 1
    x, y, h, w = curve(stations, np.linspace(1.22, 6, 22)).T
    rim = [(u, v + side * 0.62 * r, hand * 0.76 * d, 0.072) for u, v, r, d in zip(x, y, h, w, strict=True)]
    yield thread(name + ".lip", "shell", rim, 12, 3)
    for i, (u, v, r, d) in enumerate(zip(x, y, h, w, strict=True)):
        tip = 0.31 + 0.065 * cos(3 * i) + (0.49 if i in (4, 9) else 0)
        if not upper:
            tip *= 0.74
        base = v + side * 0.68 * r
        size = 0.108 if i in (4, 9) else 0.059
        z = hand * d * 0.60
        yield thread(
            name + f".tooth.{i}",
            "fang",
            [
                (u, base, z, size),
                (u - 0.008, base + side * tip * 0.36, z * 0.98, size * 0.68),
                (u + 0.084, base + side * tip, z * 0.88, 0.003),
            ],
            9,
            4,
        )


def face(hand):
    # Shape one side along its cheekbone and mirror about the median plane.
    name = f"head.{hand}."
    yield from teeth(hand, True)
    yield from teeth(hand, False)
    for i, a in enumerate(np.linspace(0, tau, 29, endpoint=False)):
        # Amber striations inside the ruby ring.
        x, y = 0.39 * cos(a), 0.26 * sin(a)
        path = [
            (-1.74 + v * (x - 0.2 * y), 0.73 + v * (y + 0.2 * x), hand * z, 0.009)
            for v, z in ((0.65, 1.412), (0.76, 1.394), (0.92, 1.372))
        ]
        yield thread(name + f"glint.{i}", "ray", path, 5, 2)
    # Fixed Z offsets would detach small markings from a changing cheek.
    for kind, t, a, size in [
        ("pore", np.linspace(2.03, 3.12, 6), 1.27, 0.035),
        ("freckle", np.linspace(5.86, 6.68, 7), 1.91, 0.043),
    ]:
        for i, (x, y, h, w) in enumerate(curve(SKULL, t)):
            pos = (x, y + h * cos(a), hand * w * sin(a))
            yield bud(name + f"{kind}.{i}", "lime", pos, (size, 0.93 * size, size), sides=10)
    for tag, finish, offset, radii, tilt in [
        ("orbit", "abyss", (-1.7, 0.74, 1.13), (0.70, 0.52, 0.18), 0.24),
        ("ring", "ray", (-1.73, 0.73, 1.25), (0.49, 0.34, 0.17), 0.20),
        ("iris", "coral", (-1.74, 0.73, 1.30), (0.41, 0.285, 0.148), 0.20),
        ("pupil", "obsidian", (-1.85, 0.72, 1.385), (0.110, 0.245, 0.088), -0.12),
        ("flash", "fang", (-1.90, 0.81, 1.45), (0.045, 0.040, 0.022), 0.15),
        ("hinge", "slate", (-0.2, -0.26, 1.33), (0.72, 0.67, 0.28), 0.64),
        ("nostril", "abyss", (-3.33, 0.52, 0.77), (0.21, 0.100, 0.056), -0.26),
    ]:
        yield bud(name + tag, finish, np.array(offset) * [1, 1, hand], radii, tilt, 32)
    # Collars at the corners of the throat cushion the swept-back spurs.
    for i in range(3):
        x = -0.24 + 0.108 * i
        yield thread(
            name + f"hinge.{i}",
            "shell",
            [
                (x - 0.19, -0.67, 1.47 * hand, 0.022),
                (x + 0.04, -0.43, 1.595 * hand, 0.032),
                (x + 0.09, -0.17, 1.56 * hand, 0.023),
            ],
            8,
            6,
        )
    for tag, finish, knots in [
        (
            "cheek",
            "shell",
            [
                (-2.87, 0.36, 0.92, 0.077),
                (-2.07, 0.27, 1.1, 0.13),
                (-1.20, 0.16, 1.26, 0.18),
                (-0.30, 0.49, 1.48, 0.23),
                (0.96, 0.93, 1.82, 0.023),
            ],
        ),
        (
            "brow",
            "slate",
            [
                (-3.15, 0.65, 0.48, 0.087),
                (-2.46, 0.88, 0.82, 0.172),
                (-1.78, 1.15, 1.13, 0.217),
                (-0.82, 1.5, 1.35, 0.31),
                (0.77, 2.02, 1.41, 0.169),
                (1.98, 2.68, 1.56, 0.008),
            ],
        ),
        (
            "crown",
            "ray",
            [
                (-2.85, 0.805, 0.65, 0.031),
                (-1.86, 1.23, 1.32, 0.056),
                (-0.76, 1.58, 1.65, 0.087),
                (0.52, 1.98, 1.61, 0.073),
                (1.97, 2.68, 1.56, 0.014),
            ],
        ),
        (
            "chin",
            "slate",
            [
                (-3.73, -1.42, 0.38, 0.067),
                (-3.0, -1.62, 0.83, 0.087),
                (-1.6, -1.30, 1.19, 0.15),
                (-0.49, -0.79, 1.39, 0.246),
                (0.93, -0.17, 1.88, 0.028),
            ],
        ),
        (
            "whisker",
            "peacock",
            [
                (-3, -1.57, 0.8, 0.109),
                (-3.37, -2.25, 1.4, 0.091),
                (-3.39, -3.5, 2.45, 0.066),
                (-1.54, -4.38, 3.25, 0.051),
                (0.80, -4.27, 3.16, 0.044),
                (2.7, -4.8, 3.82, 0.017),
            ],
        ),
    ]:
        yield thread(name + tag, finish, [(x, y, z * hand, r) for x, y, z, r in knots], 12, 8)
    # Three displaced, flared gill covers and their raised lips.
    t = np.linspace(0, 1, 13)[:, None]
    v = np.linspace(-1, 1, 21)[None, :]
    for i, colour in enumerate(("shell", "slate", "shell")):
        x = -0.75 + i * 0.46 + t * 1.33 + v * 0.48 - 0.39 * v**2
        y = 0.17 + v * 1.13 + 0.35 * i / 3 + 0.26 * t
        z = 1.25 - 0.48 * v * v + 0.68 * t - 0.047 * i - 0.04 * np.cos(v * 3 * pi)
        rows = np.stack((x, y, z * hand), -1)
        plate = grid(name + f"gill.{i}", colour, rows, row_first=True, flip=hand < 0)
        yield plate
        back = rows.copy()
        back[:, :, 2] = hand * (0.66 - 0.3 * v * v)
        yield rim(plate.name, rows, back, -hand)
        yield thread(plate.name + ".lip", "mist", [(*p, 0.044) for p in rows[-1, ::2]], 8, 3)
    # A folded ridge on each cheek guards the gills from debris.
    for i, (y, lift, reach) in enumerate(((0.74, 1.45, 2.85), (0.25, 0.41, 2.24), (-0.23, -0.38, 1.77))):
        yield thread(
            name + f"spur.{i}",
            "peacock",
            [
                (-0.43, y, 1.24 * hand, 0.11),
                (0.37, y + 0.11, 1.68 * hand, 0.19),
                (1.26, y + 0.19 + 0.12 * lift, 2.01 * hand, 0.13),
                (reach, y + lift, 2.31 * hand, 0.012),
            ],
            10,
            6,
        )


def head():
    yield jaw("skull", "shell", SKULL)
    yield jaw("jaw", "mist", JAW)
    for i in range(3):
        # Raised coronal ridges radiate from the base of the lure.
        path = []
        for j, (x, y, h, w) in enumerate(curve(SKULL, np.linspace(1, 7.6, 18))):
            a = (i - 1) * (0.22 + 0.16 * sin(j * 0.42))
            path.append((x, y + h * cos(a), w * sin(a), 0.021 + 0.066 * j / 17))
        yield thread(f"head.crown.{i}", "peacock" if i == 1 else "slate", path, 10, 3)
    yield bud("head.gullet", "throat", (-0.78, -0.44, 0), (0.87, 0.83, 1.21), 0.3, 32)
    yield bud("head.tongue", "garnet", (-2.12, -1.04, 0), (1.45, 0.21, 0.65), 0.37, 32)
    for hand in (-1, 1):
        yield from face(hand)
        yield thread(
            f"head.feeler.{hand}",
            "ray",
            [
                (-2.21, 1, 0.72 * hand, 0.093),
                (-1.12, 1.84, 0.91 * hand, 0.063),
                (0.26, 2.68, 1.05 * hand, 0.042),
                (2.37, 3.25, 1.71 * hand, 0.029),
                (3.45, 4.21, 2.71 * hand, 0.014),
            ],
            9,
            9,
        )
        yield bud(f"head.feeler.{hand}.tip", "lime", (3.45, 4.21, 2.71 * hand), (0.12, 0.057, 0.07), 0.9)
    yield thread(
        "head.lure",
        "shell",
        [
            (-0.22, 1.28, 0, 0.175),
            (-0.6, 2.98, 0.04, 0.128),
            (-1.73, 4.14, 0.04, 0.085),
            (-3.43, 4.3, -0.02, 0.066),
            (-4.66, 3.50, -0.12, 0.051),
            (-4.82, 2.60, -0.08, 0.057),
        ],
        14,
        8,
    )
    yield bud("head.lamp", "lime", (-4.82, 2.35, -0.08), (0.25, 0.47, 0.25), -0.16, 24)
    # Protective cage over the lure bulb.
    for i, a in enumerate(np.linspace(0, tau, 7, endpoint=False)):
        path = [
            (-4.82 + r * cos(a), y, -0.08 + r * sin(a), width)
            for r, y, width in (
                (0.13, 2.73, 0.032),
                (0.247, 2.44, 0.020),
                (0.22, 2.11, 0.012),
                (0.085, 1.88, 0.009),
            )
        ]
        yield thread(f"head.cage.{i}", "ray", path, 7, 6)
    yield bud("head.socket", "ray", (-4.82, 2.72, -0.08), (0.19, 0.16, 0.19), 0, 24)


def connected(parts, trees):
    """Even a floating lamp with all its cage ribs fitted would fail to reach the trunk."""
    names = sorted(parts)
    bounds = np.array([[parts[k].min((0, 1)), parts[k].max((0, 1))] for k in names])
    pending = [names.index("trunk")]
    free = np.ones(len(names), bool)
    free[pending] = False
    while pending:
        i = pending.pop()
        near = np.all(bounds[i, 0] <= bounds[:, 1], axis=1)
        near &= np.all(bounds[i, 1] >= bounds[:, 0], axis=1)
        for j in np.flatnonzero(near & free):
            if trees[names[i]].overlap(trees[names[j]]):
                pending.append(j)
                free[j] = False
    if free.any():
        missing = [names[i] for i in np.flatnonzero(free)]
        sample = ", ".join(missing[:12])
        raise ValueError(
            f"Detached from the body ({len(missing)} parts) including {sample}. Restore their overlap."
        )


def inspect(model, receipt, edited):
    parts = dict(geometry(model, receipt))
    trees = {name: tree(faces) for name, faces in parts.items()}
    distances = []
    for i, s in enumerate(vertebrae(edited)):
        name = f"crest.ray.{i}"
        start, end = skin(s, 0, edited, np.array([-0.23, 0.44])) * 1000
        hit = probe(trees["trunk"], trees[name], start, end)
        if hit is None:
            raise ValueError(f"{name} seat unknown. Restore the ray and skin inside the sample.")
        if abs(hit.gap + 60) > 10:
            raise ValueError(f"{name} gap {hit.gap:+.1f} mm. Seat the ray 60 mm inside the new trunk.")
        distances.append(hit.gap)
        if not trees[name].overlap(trees[f"vertebra.{i}"]):
            raise ValueError(f"{name} misses vertebra.{i}. Restore the arch across its seat.")
    connected(parts, trees)
    print("Crest insertion (mm)", -max(distances), -min(distances))


def draw(folder, edited, miss, loose):
    angle = radians(24)
    c, s = cos(angle), sin(angle)
    rotation = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
    parts = list(head())
    for part in parts:
        if loose and part.name.startswith(("head.lamp", "head.socket", "head.cage.")):
            part.at = np.array(part.at) + [-0.75, 0, 0]
        part.points = part.points @ rotation
        part.normals = part.normals @ rotation
        part.at = tuple(part.at @ rotation)
    parts.extend(body(edited))
    parts.extend(crest(edited, miss))
    parts.extend(fins(edited))
    for p in parts:
        p.points *= 1000
        p.at = tuple(float(a) * 1000 for a in p.at)
    mounts = {"hinge": (0, 0, 0), "crest": skin(vertebrae(edited)[0], 0, edited) * 1000}
    model, receipt = encode(parts, mounts, "close", palette=PAINT)
    inspect(model, receipt, edited)
    write_pack(folder, "leviathan", {"close": (model, receipt)})
    print(len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", receipt["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="slim the trunk and lengthen the dorsal crest")
    parser.add_argument("--miss-root", action="store_true", help="leave the first ray on the old section")
    parser.add_argument("--loose-lamp", action="store_true", help="slide the lamp and cage off the lure")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.miss_root and not args.edit:
        parser.error("Use --miss-root with --edit.")
    draw(args.folder, args.edit, args.miss_root, args.loose_lamp)
