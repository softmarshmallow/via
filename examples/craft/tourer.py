"""Aster Vale. Coachwork in longitudinal stations, in millimetres. Positive Z is the nose."""

import argparse
import sys
from dataclasses import replace
from functools import cache
from itertools import pairwise
from math import cos, pi, sin, sqrt, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, tree
from shapes import Part, disk, pipe, plate, rect, turn

PAINT = {
    "ruby": ("D61F2B", 0.40, 0.225, None),
    "ivory": ("FFE8BD", 0.16, 0.30, None),
    "chrome": ("E1EBEF", 0.94, 0.22, None),
    "satin": ("AEB8C2", 0.84, 0.45, "turned"),
    "rubber": ("26252A", 0.025, 0.79, None),
    "tread": ("16181C", 0.02, 0.81, None),
    "black": ("0A0D10", 0.03, 0.74, None),
    "hide": ("BB5928", 0.04, 0.54, "turned"),
    "piping": ("F6B971", 0.04, 0.48, None),
    "glass": ("77C1CC", 0.24, 0.12, None, 0.33),
    "lamp": ("FFF2C3", 0.54, 0.22, None),
    "amber": ("F58919", 0.24, 0.29, None),
    "brake": ("D20A19", 0.26, 0.20, None),
}

AXLES = {"rear": -1270, "front": 1320}
HUB = 346
ARCH = 391
SEAT = 842
SOCKETS = {"seat_l": (508, SEAT, -870), "seat_r": (-508, SEAT, -870)}

# Z, half beam, inner deck, wing crest. Run from the boot to the grille.
STATIONS = np.array(
    [
        (-2130, 654, 668, 737),
        (-1920, 821, 754, 854),
        (-1530, 893, 822, 929),
        (-1270, 897, 844, 946),
        (-870, 851, 824, 893),
        (-504, 823, 759, 812),
        (-112, 818, 745, 784),
        (430, 850, 816, 845),
        (900, 875, 811, 928),
        (1340, 880, 767, 954),
        (1690, 868, 718, 907),
        (1960, 835, 674, 824),
        (2160, 711, 639, 756),
    ],
    float,
)
BOOT, NOSE = STATIONS[0, 0], STATIONS[-1, 0]
WELL = 580


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def surface(name, paint, rows, reverse=False):
    """Skin a grid. Match the tangent at a closed seam before finding the normals."""
    points = np.array(rows, float)
    m, n = points.shape[:2]
    u, v = np.gradient(points, axis=(0, 1))
    if np.allclose(points[0], points[-1]):
        u[0] = u[-1] = points[1] - points[-2]
    if np.allclose(points[:, 0], points[:, -1]):
        v[:, 0] = v[:, -1] = points[:, 1] - points[:, -2]
    normals = unit(np.cross(u, v))
    i = np.arange(m * n).reshape(m, n)[:-1, :-1].reshape(-1, 1)
    faces = (i + [0, n, n + 1, 0, n + 1, 1]).reshape(-1, 3)
    if reverse:
        faces = faces[:, ::-1]
        normals *= -1
    uv = np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m)), axis=-1)
    return Part(
        name, paint, points.reshape(-1, 3), normals.reshape(-1, 3), uv.reshape(-1, 2), faces, (0, 0, 0)
    )


def bead(name, paint, path, radius, guide=(0, 1, 0), sides=8):
    """Sweep trim along the coach lines, using the guide to orient the section."""
    points = np.array(path, float)
    tangent = np.gradient(points, axis=0)
    if np.allclose(points[0], points[-1]):
        tangent[0] = tangent[-1] = points[1] - points[-2]
    a = unit(np.cross(tangent, guide))
    b = unit(np.cross(a, tangent))
    angle = np.linspace(0, tau, sides + 1)[None, :, None]
    return surface(
        name,
        paint,
        points[:, None, :] + radius * (a[:, None, :] * np.cos(angle) + b[:, None, :] * np.sin(angle)),
    )


def pair(parts):
    for part in parts:
        yield replace(part, name=part.name + ".l")
        x, y, z = part.at
        yield replace(
            part,
            name=part.name + ".r",
            at=(-x, y, z),
            points=part.points * [-1, 1, 1],
            normals=part.normals * [-1, 1, 1],
            faces=part.faces[:, ::-1],
        )


def slopes():
    # Nonuniform Hermite slopes at the stations keep highlights continuous.
    differences = np.diff(STATIONS[:, 1:], axis=0) / np.diff(STATIONS[:, 0])[:, None]
    return np.vstack((differences[0], (differences[1:] + differences[:-1]) / 2, differences[-1]))


SLOPES = slopes()


@cache
def section(z):
    index = max(0, min(len(STATIONS) - 2, np.searchsorted(STATIONS[:, 0], z) - 1))
    left, right = STATIONS[index : index + 2]
    length = right[0] - left[0]
    t = (z - left[0]) / length
    return (
        left[1:]
        + (right[1:] - left[1:]) * t * t * (3 - 2 * t)
        + length * t * (1 - t) * ((1 - t) * SLOPES[index] - t * SLOPES[index + 1])
    )


def end_curve(x, z):
    # Sweep the front and rear edges back from the centreline.
    return (
        z
        - 104 * (x / 800) ** 2 * (max(z - 1670, 0) / 490) ** 2
        + 154 * (x / 800) ** 2 * (max(-z - 1600, 0) / 530) ** 2
    )


def deck(x, z):
    return np.array([x, section(z)[1] + 23 * (1 - (x / WELL) ** 2), end_curve(x, z)])


def wall(y, z):
    width, _, crest = section(z)
    x = width - 68 * ((crest - 127 - y) / (crest - 127 - 152)) ** 2
    return np.array([x, y, end_curve(x, z)])


def wing(t, z):
    width, height, crest = section(z)
    ridge = (width + WELL) / 2
    if t < 1:
        x = WELL + (ridge - WELL) * t
        y = height + (crest - height) * t * t * (3 - 2 * t) - 10 * t * (1 - t) ** 2
    else:
        a = (t - 1) * pi / 2
        x = ridge + (width - ridge) * sin(a)
        y = crest - 127 * (1 - cos(a))
    return np.array([x, y, end_curve(x, z)])


def cutline(z):
    for axle in AXLES.values():
        if abs(z - axle) <= ARCH:
            return HUB + sqrt(max(0, ARCH**2 - (z - axle) ** 2))
    return 152


def coach():
    # Include arch extremities, the two cockpit bulkheads and both end stations.
    stations = {
        z for z in np.linspace(BOOT, NOSE, 145) if all(abs(z - a) > ARCH + 5 for a in AXLES.values())
    } | {-787, 400}
    for axle in AXLES.values():
        for angle in np.linspace(0, pi, 53):
            stations.add(axle + ARCH * cos(angle))
        for side in (-1, 1):
            stations.add(axle + side * (ARCH + 3))
    stations = sorted(stations)
    for tag, edge in [
        ("bonnet", [z for z in stations if z >= 400]),
        ("boot", [z for z in stations if z <= -787]),
    ]:
        yield surface(tag, "ruby", [[deck(x, z) for x in np.linspace(-WELL, WELL, 33)] for z in edge])

    def half():
        yield surface("wing", "ruby", [[wing(t, z) for t in np.linspace(0, 2, 31)] for z in stations])
        # Sample the longitudinal derivative at constant height across the arch steps.
        skin = surface(
            "flank",
            "ruby",
            [[wall(y, z) for y in np.linspace(section(z)[2] - 127, cutline(z), 24)] for z in stations],
        )
        for i, z in enumerate(stations):
            for j, y in enumerate(np.linspace(section(z)[2] - 127, cutline(z), 24)):
                along = wall(y, z + 0.1) - wall(y, z - 0.1)
                down = wall(y - 0.1, z) - wall(y + 0.1, z)
                skin.normals[i * 24 + j] = unit(np.cross(along, down))
        yield skin
        inside = [[wall(cutline(z), z) - [depth, 0, 0] for depth in (0, 18, 220)] for z in stations]
        yield surface("return", "black", inside)
        for tag, axle in AXLES.items():
            edge = [wall(cutline(z), z) for z in stations if abs(z - axle) <= ARCH + 3]
            # The depth of the arch return conceals the inner tub.
            yield bead(tag + ".arch", "ruby", [pt + [2, 0, 0] for pt in edge], 11, (1, 0, 0))
            yield surface(
                tag + ".tub",
                "black",
                [[(580, cutline(z) + 24, z), (580, 152, z)] for z in stations if abs(z - axle) <= ARCH],
            )
        yield bead("sill", "chrome", [wall(192, z) for z in np.linspace(-855, 905, 50)], 14, (1, 0, 0))
        for tag, leg in [("front", (400, 2060)), ("rear", (-2050, -787))]:
            yield bead(tag + ".shut", "black", [deck(551, z) for z in np.linspace(*leg, 68)], 4)
        # Door reveals trace the body rather than a planar rectangle.
        door = rect(-142, 437, 1196, 404, 78)
        line = [wall(y, z) + [3, 0, 0] for z, y in door + [door[0]]]
        yield bead("door", "black", line, 5, (1, 0, 0))
        for z, tag in [(-740, "aft"), (456, "fore")]:
            end = [wall(y, z) + [2, 0, 0] for y in np.linspace(635, section(z)[2] - 127, 6)]
            end.extend(wing(t, z) for t in np.linspace(1.95, 0, 21))
            yield bead("shut." + tag, "black", end, 4, (0, 0, 1))
        yield bead("coachline", "chrome", [wing(1.74, z) + [1, 0, 0] for z in stations], 5)

    yield from pair(half())
    for tag, z in [("nose", NOSE), ("stern", BOOT)]:
        end = [wing(t, z) for t in np.linspace(2, 0, 31)]
        rim = [pt * [-1, 1, 1] for pt in end[:-1]] + [deck(x, z) for x in np.linspace(-WELL, WELL, 33)]
        rim.extend(end[-2::-1])

        def cap(x, y, t, z=z):
            width = section(z)[0]
            edge = wall(152 + (section(z)[2] - 279) * t, z)[0]
            ratio = x / width
            roll = sin(pi * t) * max(0, 1 - ratio**6)
            return (
                ratio * edge,
                152 + (y - 152) * t,
                end_curve(ratio * edge, z) + (-48 if z < 0 else 2) * roll,
            )

        yield surface(
            tag, "ruby", [[cap(x, y, v) for v in np.linspace(0, 1, 24)] for x, y, _ in rim], reverse=z < 0
        )
    yield plate("pan", "black", rect(0, 342, 1190, 376, 32), -2050, 2090, 8)


def wheels():
    for tag, z in AXLES.items():
        key = tag + ".wheel."
        center = (758, HUB, z)

        def radial(x, r, a, center=center, z=z):
            return np.array([center[0] + x, HUB + r * cos(a), z + r * sin(a)])

        def tyre_band(label, finish, profile, center=center, key=key):
            return turn(key + label, finish, center, profile, "x", 80, smooth=True)

        tyre = [
            (-65, 219),
            (-81, 241),
            (-94, 287),
            (-87, 317),
            (-78, 332),
            (-60, HUB),
            (-46, HUB),
            (-41, 341),
            (-36, HUB),
            (-21, HUB),
            (-16, 341),
            (-11, HUB),
            (11, HUB),
            (16, 341),
            (21, HUB),
            (36, HUB),
            (41, 341),
            (46, HUB),
            (60, HUB),
            (78, 332),
            (87, 317),
            (94, 287),
            (81, 241),
            (65, 219),
            (-65, 219),
        ]
        yield tyre_band("case", "rubber", tyre)
        yield tyre_band("stripe", "ivory", [(94, 290), (96.6, 286), (95.8, 275), (91, 257), (87, 255)])
        yield tyre_band("lip", "tread", [(92, 298), (96, 295), (93, 292)])
        yield tyre_band(
            "rim",
            "chrome",
            [
                (-75, 188),
                (-75, 227),
                (77, 227),
                (86, 223),
                (86, 215),
                (66, 209),
                (46, 197),
                (41, 188),
                (-75, 188),
            ],
        )
        yield tyre_band("edge", "ruby", [(84, 214), (77, 210), (71, 210)])
        yield disk(key + "well", "tread", center, -74, -53, 202, 6, "x", 54)
        yield pipe(key + "brake", "satin", center, -48, -39, 164, 68, 3, "x", 54)
        yield disk(key + "drum", "satin", center, -65, 63, 63, 9, "x", 44)
        # Two crossed ranks of stainless spokes, laced to alternate holes.
        for rank in (-1, 1):
            for i in range(30):
                a = tau * (i + 0.25 * rank) / 30
                head = radial(55 + 12 * rank, 57, a + 0.58 * rank)
                hole = radial(21 - 13 * rank, 193, a)
                yield bead(key + f"spoke{rank}.{i}", "chrome", [head, hole], 3.8, (1, 0, 0), 6)
        yield tyre_band(
            "nut", "chrome", [(56, 0), (56, 71), (68, 70), (79, 55), (102, 45), (110, 39), (110, 0)]
        )
        for i in range(3):
            a = i * tau / 3
            yield bead(
                key + f"ear{i}",
                "chrome",
                [radial(86, 42, a), radial(93, 82, a + 0.22), radial(88, 106, a + 0.29)],
                14,
                (1, 0, 0),
                10,
            )
        yield disk(key + "roundel", "ruby", center, 109, 113, 33, 2, "x", 40)
        yield disk(key + "stud", "honey", center, 112, 115, 13, 1, "x", 28)


def grille():
    # The grille follows the leading edge in plan. Cushion the vertical bars in a dark recess.
    def roll(part):
        x = part.points[:, 0]
        part.points[:, 2] -= 104 * (x / 800) ** 2
        part.normals[:, 0] += part.normals[:, 2] * 208 * x / 800**2
        part.normals = unit(part.normals)
        return part

    def mouth(width, height, r):
        return rect(0, 439, width, height, r)

    yield roll(plate("intake", "black", mouth(930, 394, 205), NOSE - 9, NOSE + 9, 6))
    yield roll(
        plate("grille.rim", "chrome", mouth(941, 408, 209), NOSE - 11, NOSE + 45, 7, [mouth(881, 348, 176)])
    )
    for i in range(-13, 14):
        x = i * 32
        h = 2 * sqrt(174**2 - max(0, abs(x) - 268) ** 2)
        yield roll(plate(f"bar{i}", "satin", rect(x, 439, 8, h + 6), NOSE + 6, NOSE + 26, 2, steps=1))
    yield roll(plate("grille.rail", "chrome", rect(0, 430, 894, 26, 8), NOSE + 18, NOSE + 37, 3))
    yield disk("crest.frame", "chrome", (0, 430, NOSE), 28, 55, 80, 6)
    yield disk("crest.field", "ruby", (0, 430, NOSE), 54, 59, 67, 3)
    yield plate(
        "crest.sail", "honey", [(-49, -27), (2, 55), (13, -2), (48, -27)], 58, 65, 2, pos=(0, 430, NOSE)
    )


def bonnet():
    # Crown the bonnet between two quiet valleys, with a thin scoop and a rolled mouth.
    def scoop(t, u):
        width = 231 + 55 * sin(pi * t)
        h = 93 * sin(t * 2.03)
        return deck(u * width, 639 + t * 1084) + [0, h * (1 - u**4) - 8, 0]

    across = np.linspace(-1, 1, 39)
    yield surface("scoop", "ruby", [[scoop(t, u) for u in across] for t in np.linspace(0, 1, 35)])
    yield surface("scoop.intake", "black", [[scoop(0.985, u), deck(231 * u, 1707)] for u in across], True)
    yield bead("scoop.bead", "chrome", [scoop(1, u) for u in across], 8, (0, 0, 1))
    yield bead("scoop.spine", "chrome", [scoop(t, 0) + [0, 3, 0] for t in np.linspace(0, 1, 30)], 5)
    for j in range(-8, 9):
        top = scoop(0.99, j / 10)
        yield bead(f"scoop.bar{j}", "satin", [deck(top[0], top[2]), top], 4, (0, 0, 1), 6)
    for side in (-1, 1):
        for j in range(9):
            z = 684 + j * 44
            a = deck(side * 325, z)
            b = deck(side * 490, z)
            yield bead(f"slot{side}.{j}", "black", [a, b], 9, (0, 1, 0), 6)
            yield bead(f"slot{side}.{j}.cowl", "ruby", [a + [0, 1, -14], b + [0, 1, -14]], 13)
    yield bead("boot.spine", "chrome", [deck(0, z) for z in np.linspace(-2100, -865, 41)], 6)
    for name, z in [("nose", 1979), ("boot", -1897)]:
        p = tuple(deck(0, z))
        yield disk(name + ".badge", "chrome", p, -15, 4, 50, 4, "down")
        yield disk(name + ".mark", "ruby", p, -18, -13, 40, 2, "down")
        yield disk(name + ".star", "honey", p, -21, -17, 19, 1, "down", 6)


def boot_lid():
    # Twin wooden runners stand off the deck on curved chrome rails.
    for x in [-285, 285]:
        for z in (-1640, -1160):
            point = tuple(deck(x, z))
            yield disk(f"shoe{x}.{z}", "chrome", point, -35, 12, 29, 6, "down")
        spine = [deck(x, z) + [0, 37, 0] for z in np.linspace(-1655, -1145, 27)]
        yield bead(f"rail{x}", "chrome", spine, 20)
        yield bead(f"inlay{x}", "wood", [p + [0, 12, 0] for p in spine], 13)
        yield plate(f"latch{x}", "satin", rect(x, 565, 25, 64, 11), -2160, -2110, 5)
    # Registration numerals are raised strokes, independent of installed fonts.
    plate_z = -2197
    yield plate("number.rim", "chrome", rect(0, 428, 401, 158, 36), plate_z, -2140, 7)
    yield plate("number.face", "ink", rect(0, 428, 378, 139, 26), plate_z - 6, plate_z + 4, 3)
    digits = [[(42, 0), (-35, 0), (-1, 48)], [(17, 31), (17, -48)], [(195, 47), (264, 47), (218, -47)]]
    for i, path in enumerate(digits):
        for j, ((x, y), (u, v)) in enumerate(pairwise(path)):
            yield bead(
                f"number{i}.{j}",
                "ivory",
                [(115 - x, 428 + y, plate_z - 7), (115 - u, 428 + v, plate_z - 7)],
                9,
                (0, 0, 1),
            )
    ring = rect(-4, 428, 65, 95, 29)
    yield bead("number.zero", "ivory", [(x, y, plate_z - 7) for x, y in ring + [ring[0]]], 9, (0, 0, 1))
    yield bead(
        "lid.pull",
        "chrome",
        [(x, 577, -2164 + 24 * (x / 289) ** 2) for x in np.linspace(-309, 309, 24)],
        14,
    )
    yield disk("lid.lock", "chrome", (0, 578, -2161), -25, 7, 38, 5)
    yield disk("key", "black", (0, 578, -2161), -27, -21, 12, 2)


def brightwork():
    # Lamp bowls are recessed behind the raised bezels. Mount smaller fog lights below.
    for label, x, y, z, r in [("lamp", 602, 608, 2114, 120), ("fog", 530, 369, 2141, 67)]:
        p = (x, y, z)
        yield turn(
            label + ".bezel",
            "chrome",
            p,
            [
                (-135, 0),
                (-135, r - 17),
                (-61, r - 5),
                (-26, r),
                (6, r),
                (16, r - 6),
                (18, r - 14),
                (11, r - 20),
                (-10, r - 20),
                (-10, 0),
            ],
            steps=56,
            smooth=True,
        )
        yield disk(label + ".seal", "black", p, 0, 10, r - 13, 3)
        glass = r - 22
        yield turn(
            label + ".lens",
            "lamp" if label == "lamp" else "amber",
            p,
            [(7, 0), (7, glass), (14, glass), (21, 0.84 * glass), (29, 0.5 * glass), (33, 0)],
            smooth=True,
        )
        for j in range(-6, 7):
            u = j / 7
            line = []
            for t in np.linspace(-1, 1, 11):
                v = t * sqrt(1 - u * u)
                line.append((x + u * glass, y + v * glass, z + 34 - 19 * (u * u + v * v)))
            yield bead(label + f".reed{j}", "lamp" if label == "lamp" else "honey", line, 2.7, (1, 0, 0), 5)

    # Split blade bumpers wrap around the nose and both rear corners.
    for tag, z, sign in [("nose", NOSE, 1), ("stern", BOOT, -1)]:
        start = 436 if sign > 0 else 45
        line = [(x, 258, end_curve(x, z) + sign * 70) for x in np.linspace(start, 710, 14)]
        line.extend(
            [
                (748, 262, end_curve(748, z) + sign * 46),
                (783, 266, end_curve(783, z) - sign * 14),
                (790, 273, end_curve(790, z) - sign * 110),
            ]
        )
        blade = bead(tag + ".bumper", "chrome", line, 32, sides=12)
        blade.points[:, 1] = (blade.points[:, 1] - 258) * 1.23 + 258
        blade.normals = unit(blade.normals / [1, 1.23, 1])
        yield blade
        yield plate(
            tag + ".stop",
            "satin",
            rect(604, 277, 53, 128, 20),
            end_curve(604, z) - 22,
            end_curve(604, z) + 65,
            9,
        )
        tip = end_curve(604, z) + sign * 70
        yield plate(tag + ".guard", "rubber", rect(604, 274, 39, 111, 13), tip - 38, tip + 38, 5)

    # Stacked rear lights and twin downpipes.
    for i, paint in enumerate(("brake", "amber")):
        tail = (592, 620 - i * 133, BOOT + 84)
        yield disk(f"tail{i}.ring", "chrome", tail, -26, 40, 63, 7)
        yield disk(f"tail{i}.lens", paint, tail, -44, -19, 52, 10)
        yield pipe(f"tail{i}.bead", "satin", tail, -46, -42, 42, 4)
    yield pipe("exhaust", "chrome", (450, 147, BOOT), -46, 412, 47, 8, 3)
    yield disk("bore", "black", (450, 147, BOOT), -11, 0, 41, 3)
    yield disk("handle.cup", "black", tuple(wall(590, -612)), -16, 12, 31, 4, "x", 32)
    yield bead(
        "handle",
        "chrome",
        [wall(590, z) + [offset, 0, 0] for z, offset in [(-629, 0), (-606, 33), (-512, 37), (-493, 0)]],
        12,
        sides=12,
    )

    # Taper the enamel insert into a fine chrome line along the doors.
    def inset_line(t, u):
        z = -698 + 1532 * t
        half = 13 + 72 * t**2
        y = 467 + 69 * t + u * half
        return wall(y, z) + [5, 0, 0]

    ts = np.linspace(0, 1, 70)
    yield surface("sweep", "ivory", [[inset_line(t, u) for u in (1, 0, -1)] for t in ts])
    for side in (-1, 1):
        yield bead(f"sweep.bead{side}", "chrome", [inset_line(t, side) for t in ts], 5, (1, 0, 0))
    for t in [0, 1]:
        yield bead(
            f"sweep.end{t}", "chrome", [inset_line(t, u) for u in np.linspace(-1, 1, 8)], 5, (1, 0, 0)
        )
    for i in range(5):
        z = 554 + i * 55
        a = wall(486 - i * 3, z - 33) + [7, 0, 0]
        b = wall(559 + i * 8, z) + [7, 0, 0]
        yield bead(f"louvre{i}", "black", [a, (a + b) * 0.5 + [4, 0, 0], b], 18, (1, 0, 0), 12)
        yield bead(
            f"louvre{i}.lip",
            "chrome",
            [a + [13, 0, 11], (a + b) * 0.5 + [17, 0, 11], b + [13, 0, 11]],
            6,
            (1, 0, 0),
        )
    yield bead("mirror.arm", "chrome", [wing(1.36, 221), (897, 854, 211), (942, 866, 208)], 12, (0, 0, 1))
    yield turn(
        "mirror.cowl",
        "ruby",
        (942, 917, 199),
        [(-16, 0), (-16, 62), (8, 60), (40, 45), (64, 0)],
        smooth=True,
    )
    yield disk("mirror.glass", "chrome", (942, 917, 199), -24, -13, 61, 4)


def upholstery():
    for side in (-1, 1):
        x = 298 * side
        name = f"seat{side}"
        yield plate(name + ".base", "hide", rect(x, 577, 456, 113, 49), -618, -97, 18, steps=4)

        def recline(part):
            part.points[:, 2] -= 0.27 * (part.points[:, 1] - 577)
            part.normals[:, 1] += 0.27 * part.normals[:, 2]
            part.normals = unit(part.normals)
            return part

        yield recline(plate(name + ".back", "hide", rect(x, 766, 444, 475, 104), -613, -479, 42, steps=4))
        for edge in [-1, 1]:
            bolster = [
                (x + edge * (185 - 13 * t * t), 763 + 173 * t, -483 + 37 * t)
                for t in np.linspace(-1, 1, 18)
            ]
            yield recline(bead(name + f".bolster{edge}", "hide", bolster, 36, (1, 0, 0), 14))
        for i in range(-4, 5):
            yield recline(
                plate(name + f".flute{i}", "hide", rect(x + i * 41, 780, 41, 345, 19), -505, -448, 8)
            )
        edge = rect(x, 792, 385, 381, 90)
        yield recline(
            bead(name + ".pipe", "piping", [(a, b, -473) for a, b in edge + [edge[0]]], 6, (0, 0, 1))
        )
        yield bead(
            name + ".side",
            "hide",
            [(side * (WELL - 19), deck(WELL, z)[1] - 44, z) for z in np.linspace(-787, 400, 22)],
            46,
            (1, 0, 0),
            12,
        )
        # Tangent line across the door and raised stitching.
        yield bead(
            name + ".welt",
            "piping",
            [(side * (WELL - 14), deck(WELL, z)[1] - 3, z) for z in np.linspace(-787, 400, 22)],
            6,
            (1, 0, 0),
        )
        yield plate(name + ".panel", "ebony", rect(side * WELL, 643, 43, 250, 15), -787, 400, 6)

    yield plate("shelf", "hide", rect(0, 663, 1182, 337, 26), -792, -748, 9)
    yield plate("console", "wood", rect(0, 566, 158, 135, 24), -570, 240, 10)
    yield disk("stick", "chrome", (0, 613, -18), -119, 0, 12, 3, "down", 20)
    yield disk("shift", "ebony", (0, 722, -18), -43, 0, 31, 18, "down", 30)
    yield plate("dashboard", "wood", rect(0, 677, 1190, 279, 35), 239, 448, 12)
    yield plate("dash.rail", "black", rect(0, 798, 1179, 50, 22), 200, 435, 8)
    for i, x in enumerate([-80, 45, 206, 382]):
        r = 78 if x > 100 else 54
        yield disk(f"clock{i}.lip", "chrome", (x, 686, 222), -5, 20, r, 4)
        yield disk(f"clock{i}.face", "black", (x, 686, 222), -8, -3, r - 9, 2)
        for j in range(11):
            angle = (j - 5) * pi / 7
            yield disk(
                f"clock{i}.tick{j}",
                "ivory",
                (x + (r - 20) * sin(angle), 686 + (r - 20) * cos(angle), 214),
                -3,
                1,
                4,
                1,
                steps=8,
            )
        yield bead(f"clock{i}.hand", "brake", [(x, 686, 209), (x + r * 0.46, 686 + r * 0.42, 209)], 3)
    wheel = (304, 780, 95)
    yield disk("column", "black", wheel, -14, 179, 34, 6)
    for i in range(3):
        a = (0.5 + i) * tau / 3
        yield bead(
            f"steering.spoke{i}",
            "satin",
            [(304, 780, 74), (304 + 168 * sin(a), 780 + 168 * cos(a), 70)],
            10,
            (0, 0, 1),
        )
    ring = [(304 + 171 * sin(t), 780 + 171 * cos(t), 68) for t in np.linspace(0, tau, 53)]
    yield bead("steering.rim", "wood", ring, 17, (0, 0, 1), 12)
    yield disk("horn", "chrome", wheel, -49, -18, 48, 9)
    yield disk("horn.button", "ruby", wheel, -54, -45, 34, 4)


def screen(u, v):
    # Across the windshield from left to right, then up to the common header.
    bottom = deck(u * WELL, 403 + 83 * (1 - u * u))
    top = np.array([u * 552, 1239 - 57 * u * u, 167 - 91 * u * u])
    return bottom * (1 - v) + top * v + [0, 0, 32 * v * (1 - v)]


def glazing():
    across = np.linspace(-1, 1, 51)
    face = [[screen(u, v) for v in np.linspace(0, 1, 12)] for u in across]
    yield surface("windshield", "glass", face)
    yield surface("windshield.inner", "glass", np.array(face) - [0, 0, 5], True)
    yield bead("mirror.strut", "chrome", [(0, 1239, 167), (0, 1160, 118)], 8, (1, 0, 0))
    yield plate("mirror.housing", "chrome", rect(0, 1144, 230, 68, 30), 83, 119, 12)
    yield plate("mirror.inside", "satin", rect(0, 1144, 213, 53, 27), 78, 94, 6)
    yield bead("screen.gasket", "black", [screen(u, 0) for u in across], 21, (0, 0, 1))
    yield bead("screen.base", "chrome", [screen(u, 0) + [0, 12, 5] for u in across], 16, (0, 0, 1))
    yield bead("header", "chrome", [screen(u, 1) for u in across], 20, (0, 0, 1), 12)
    for side in (-1, 1):
        yield bead(f"post{side}", "chrome", [screen(side, v) for v in np.linspace(0, 1, 12)], 23, (1, 0, 0))
        wiper = [screen(u, 0.093) + [0, 0, 11] for u in np.linspace(side * 0.8, side * 0.15, 13)]
        yield bead(f"wiper{side}", "black", wiper, 8, (0, 0, 1))
        yield bead(
            f"wiper{side}.arm",
            "satin",
            [screen(side * 0.83, 0) + [0, 0, 18], wiper[7] + [0, 0, 4]],
            7,
            (0, 0, 1),
        )
    for key, p in SOCKETS.items():
        yield disk(key + ".socket", "chrome", p, 0, 24, 48, 5, "down")


def hardtop(lift):
    def crown(u, v):
        # Start at the upper edge of the backlight. Arrive at the existing chrome header.
        back = np.array([u * 547, 1259 - 60 * u * u, -508 + 58 * u * u])
        point = (1 - v) * back + v * screen(u, 1)
        return point + [0, 10 + lift + 163 * v * (1 - v), 0]

    def tail(u, v):
        low = np.array([u * 549, SEAT + 38 + lift, -907 + 42 * u * u])
        return (1 - v) * low + v * crown(u, 0)

    across = np.linspace(-1, 1, 49)
    span = np.linspace(0, 1, 21)
    lid = [[crown(u, v) for u in across] for v in span]
    glass = [[tail(u, v) for u in across] for v in span]
    yield surface("roof.crown", "ivory", lid)
    yield surface("roof.lining", "hide", np.array(lid) - [0, 18, 0], True)
    yield surface("roof.backlight", "glass", glass)
    yield surface("roof.backlight.inner", "glass", np.array(glass) + [0, 0, 5], True)
    for v in [0, 1]:
        yield bead(f"roof.rail{v}", "ivory", [crown(u, v) for u in across], 24, (0, 0, 1), 14)
    yield bead("roof.heel", "ivory", [tail(u, 0) for u in across], 31, (0, 0, 1), 14)
    for side in (-1, 1):
        key = f"roof.{side}."
        yield bead(key + "gutter", "ivory", [crown(side, v) for v in span], 24, (1, 0, 0), 14)
        yield bead(
            key + "trim", "chrome", [crown(side, v) + [side * 18, -14, 0] for v in span], 9, (1, 0, 0)
        )
        # Feather each rear pillar into the roof rail.
        pillar = [tail(side, v) for v in span]
        fillet = [crown(side, v) for v in span[1:7]]
        radii = np.r_[np.interp(span, [0, 0.22, 1], [42, 58, 37]), np.linspace(35, 22, len(fillet))]
        yield bead(key + "pillar", "ivory", pillar + fillet, radii[:, None, None], (1, 0, 0), 16)
        yield bead(
            key + "lining", "black", [tail(side * (0.88 + 0.056 * v), v) for v in span], 9, (1, 0, 0)
        )
    for key, (x, y, z) in SOCKETS.items():
        yield disk("roof." + key, "satin", (x, y + lift, z), -49, 0, 43, 5, "down")


def check(model, receipt, closed):
    parts = dict(geometry(model, receipt))
    for name, triangles in parts.items():
        if name.startswith("roof.") and triangles[:, :, 1].min() < SEAT - 0.01:
            raise ValueError(f"{name} must clear the seat plane.")
        if triangles[:, :, 1].min() < -0.01:
            raise ValueError(f"{name} crosses the ground. Lift it above y = 0 mm.")
    if closed:
        deck_skin = tree(parts["boot"])
        for key, (x, y, z) in SOCKETS.items():
            pad = tree(parts[key + ".socket"])
            foot = tree(parts["roof." + key])
            for dx, dz in [(25, 0), (-25, 0), (0, -25), (0, 25)]:
                a = pad.ray_cast((x + dx, y + 40, z + dz), (0, -1, 0))[0]
                b = foot.ray_cast((x + dx, y - 40, z + dz), (0, 1, 0))[0]
                if a is None or b is None:
                    raise ValueError(f"{key} has no roof bearing. Restore the seat and foot.")
                support = deck_skin.ray_cast((x + dx, y + 40, z + dz), (0, -1, 0))[0]
                if support is None or not y - 24 < support.y < y:
                    raise ValueError(f"{key} needs a socket embedded in the deck.")
                if max(abs(a.y - y), abs(b.y - y), abs(a.y - b.y)) > 0.01:
                    raise ValueError(f"{key} roof gap {b.y - a.y:.2f} mm. Remove the lift to seat the top.")
        # The lip intentionally wraps the header. Probe the overlap at three sections.
        header = tree(parts["header"])
        lip = tree(parts["roof.rail1"])
        for u in (-0.75, 0, 0.75):
            x, y, z = screen(u, 1)
            high = header.ray_cast((x, y + 80, z), (0, -1, 0))[0]
            low = lip.ray_cast((x, y - 80, z), (0, 1, 0))[0]
            if high is None or low is None or high.y - low.y < 18:
                raise ValueError("Fit the front roof rail over the windscreen header.")
    for side in ("l", "r"):
        arch = tree(parts["return." + side])
        for tag, z in AXLES.items():
            tyre = parts[tag + ".wheel.case." + side]
            if abs(tyre[:, :, 1].min()) > 0.01:
                raise ValueError(f"Set {tag} axle height to the tyre radius.")
            wheel = tree(tyre)
            x = 758 if side == "l" else -758
            for a in np.linspace(-1.4, 1.4, 13):
                direction = (0, cos(a), sin(a))
                outer = wheel.ray_cast(
                    (x, HUB + 400 * cos(a), z + 400 * sin(a)), tuple(-u for u in direction)
                )[0]
                inner = arch.ray_cast((x, HUB, z), direction)[0]
                if outer is None or inner is None:
                    raise ValueError(f"Missing {tag} tyre or arch return.")
                if (inner - outer).dot(direction) < 25:
                    raise ValueError(f"{tag} arch too tight. Increase its radius.")


def draw(folder, closed, lift):
    parts = [
        *coach(),
        *pair(wheels()),
        *grille(),
        *bonnet(),
        *boot_lid(),
        *pair(brightwork()),
        *upholstery(),
        *glazing(),
    ]
    if closed:
        parts.extend(hardtop(lift))
    mounts = {name: (0, HUB, z) for name, z in AXLES.items()} | SOCKETS
    model, receipt = encode(parts, mounts, "close", palette=PAINT)
    check(model, receipt, closed)
    write_pack(folder, "tourer", {"close": (model, receipt)})
    print(len(parts), "parts", receipt["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true")
    parser.add_argument("--lift", type=int, choices=(0, 6), default=0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.lift and not args.edit:
        parser.error("--lift moves the optional roof. Include --edit.")
    draw(args.folder, args.edit, args.lift)
