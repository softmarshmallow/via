"""Sol 35. Build the body around its film gate and fit a rotating bayonet."""

import argparse
import sys
from itertools import pairwise
from math import cos, radians, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import Joints, geometry, tree
from shapes import Frame, Part, disk, pipe, plate, rect, roundpath, turn

# Millimetres. The lens is drawn in its own seat frame.
SEAT = (4, 32, 26)
HINGE = (58, 0, -19.1)
WIND = (-50, 87.6, 0)
# Round stock per tier. Hold 24 sides at the bayonet for the tab checks.
LEVELS = {"close": 96, "play": 36, "far": 16}
PAINT = {
    "body": ("333844", 0.48, 0.38, "turned"),
    "black": ("12151B", 0.22, 0.51, None),
    "tyre": ("363D43", 0.35, 0.42, None),
    "brass": ("E3B16B", 0.78, 0.34, "turned"),
    "light": ("FFE1A4", 0.90, 0.29, "turned"),
    "chrome": ("CEC6B3", 0.87, 0.34, "turned"),
    "grip": ("364443", 0.09, 0.57, "grip"),
    "red": ("ED4020", 0.29, 0.27, None),
    "cream": ("FFF4D9", 0.11, 0.50, None),
    "pupil": ("040915", 0.18, 0.12, None),
    "blue": ("245777", 0.16, 0.20, None),
    "aqua": ("55EACA", 0.12, 0.15, None),
    "coat": ("2F91B3", 0.32, 0.14, None, 0.19),
    "glint": ("BDEEFF", 0.13, 0.12, None, 0.66),
    "amber": ("FFB652", 0.12, 0.35, None),
    "violet": ("685AB4", 0.12, 0.21, None),
    "film": ("D48122", 0.26, 0.46, None),
}


def box(name, finish, at, w, h, depth, fillet=0, b=0.15):
    part = plate(
        name,
        finish,
        rect(0, 0, w, h, fillet),
        -depth / 2,
        depth / 2,
        min(b, depth * 0.4, w * 0.3, h * 0.3),
        pos=at,
        steps=1,
    )
    if finish == "grip":
        part.uv *= 5.5
    return part


def circle(x, y, radius, n):
    return [(x + radius * cos(t), y + radius * sin(t)) for t in np.arange(n) * tau / n]


def deck(parts):
    """An XY drawing, turned flat on the camera top."""
    return Frame.turn("x", -90).carry(parts)


def radial(parts, angle, radius, z=0):
    a = radians(angle)
    return Frame.turn("z", angle, (radius * cos(a), radius * sin(a), z)).carry(parts)


# Draw the inlaid legends as short strokes. Each pair of digits is a pen station.
LETTERS = {
    "0": "103041443515040110",
    "1": "142520 1030",
    "2": "0415354443020040",
    "3": "053544433342413000",
    "4": "150242 3530",
    "5": "4505033342413000",
    "6": "4535150401103041423303",
    "7": "054520",
    "8": "13334435150413334230100113",
    "9": "10304144351504031242",
    "L": "050040",
    "M": "0005224540",
    "O": "103041443515040110",
    "S": "451504031332413000",
    ":": "2423 2120",
}


def letter(glyph):
    """Unite strokes on the five-unit grid before bending the inscription."""
    from mathutils import Vector, geometry

    corners = []
    for line in LETTERS[glyph].split():
        run = np.array(list(line), float).reshape(-1, 2) - [2, 2.5]
        for p, q in pairwise(run):
            v = (q - p) / np.linalg.norm(q - p) * 0.38
            w = np.array([-v[1], v[0]])
            corners.extend((p - v - w, q + v - w, q + v + w, p - v + w))
    strokes = [list(range(j, j + 4)) for j in range(0, len(corners), 4)]
    corners, _, cells, _, _, ink = geometry.delaunay_2d_cdt(
        [Vector(pt) for pt in corners], [], strokes, 1, 0.004, True
    )
    # Each cell belongs to zero or more strokes. Keep the ink only once.
    return np.array(corners), np.array([cell for cell, owner in zip(cells, ink) if owner])


def legend(name, text, at, size, finish="cream", radius=None):
    """Flat enamel strokes or a circular inscription centred on the top of a bezel."""
    corners, faces = [], []
    for i, glyph in enumerate(text):
        if glyph == " ":
            continue
        x = (i - (len(text) - 1) / 2) * 6 * size / 5
        a = -x / radius if radius else 0
        rot = np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])
        points, cells = letter(glyph)
        faces.extend(cells + len(corners))
        corners.extend((points * size / 5 + ([0, radius] if radius else [x, 0])) @ rot)
    n = len(corners)
    return Part(
        name,
        finish,
        np.column_stack((corners, np.zeros(n))),
        np.tile([0, 0, 1.0], (n, 1)),
        np.zeros((n, 2)),
        np.array(faces),
        at,
    )


def milled(name, finish, at, lo, hi, radius, teeth, rows, height):
    """Cut a faceted grip on the rim, leaving narrow smooth lands at the ends."""
    triangles = []
    pitch = tau / teeth
    step = (hi - lo) / (rows + 1)

    def point(a, z, lift=0):
        return ((radius + lift) * cos(a), (radius + lift) * sin(a), z)

    for j in range(rows):
        z = lo + (j + 1) * step
        for i in range(teeth):
            a = (i + 0.5 * (j % 2)) * pitch
            rim = [point(a, z - step), point(a + pitch / 2, z), point(a, z + step), point(a - pitch / 2, z)]
            for left, right in zip(rim, rim[1:] + rim[:1]):
                triangles.append((left, right, point(a, z, height)))
    points = np.asarray(triangles)
    a, b, c = points.transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    n = len(points) * 3
    return Part(
        name,
        finish,
        points.reshape(-1, 3),
        normals.repeat(3, axis=0),
        np.zeros((n, 2)),
        np.arange(n).reshape(-1, 3),
        at,
    )


def stud(name, pos, radius, n):
    yield disk(name, "chrome", pos, -0.3, 0.24, radius, 0.14, steps=n // 2)
    if n >= 48:
        yield box(
            name + ".slot", "black", (pos[0], pos[1], pos[2] + 0.24), 1.3 * radius, 0.21, 0.055, b=0.017
        )


def knob(name, x, z, r, lo, hi, n):
    at = (x, z, 0)
    yield disk(name + ".washer", "black", at, lo, lo + 1, r + 0.3, steps=n)
    yield disk(name, "brass", at, lo + 0.9, hi, r, 0.45, steps=n)
    yield disk(name + ".index", "body", at, hi - 0.25, hi + 0.15, r - 1, 0.1, steps=n)
    if n >= 36:
        yield milled(
            name + ".cut", "light", at, lo + 1.4, hi - 0.35, r - 0.04, n // 2, 5 if n == 96 else 2, 0.33
        )


def top(n):
    # Speed drum and rewind wheel, both lying on the flat top deck.
    yield from knob("dial", -17, 0, 12, 77, 85, n)
    yield from knob("rewind", 50, 0, 11, 77, 86, n)
    yield from knob("shutter", -35, -5, 5, 77, 82, n)
    yield disk("shutter.red", "red", (-35, -5, 0), 82.12, 83.1, 3.9, steps=n // 2)
    yield disk("dial.rim", "brass", (-17, 0, 0), 85.13, 85.35, 5, 0.08, steps=n // 2)
    yield from stud("dial.hub", (-17, 0, 85.44), 2, n)
    yield box("dial.pointer", "red", (-17, -13.55, 77.11), 1, 2, 0.16, b=0.04)
    if n >= 48:
        for i, speed in enumerate(["1", "2", "4", "8", "15", "30", "60", "125", "250", "500"]):
            yield from Frame.turn("z", i * 36, (-17, 0, 85.23)).carry(
                [legend(f"dial.mark{i}", speed, (0, 8.7, 0), 1.45, "red" if i == 6 else "cream")]
            )
    yield box("rewind.fold", "chrome", (50, 0, 86.63), 18, 4, 1.22, 1)
    yield disk("rewind.handle", "body", (56, 0, 0), 86.9, 88.2, 2, steps=n // 2)
    yield from stud("rewind.hub", (44, 0, 87.3), 1.3, n)
    # Stepped shoe with a real open end and isolated centre contact.
    yield box("shoe.base", "body", (9, 2, 77.7), 24, 20, 1.9, 1.5)
    for sign in (-1, 1):
        yield box(f"shoe.rail{sign}", "chrome", (9 + 10 * sign, 2, 79.8), 2.8, 18, 3)
        yield box(f"shoe.lip{sign}", "chrome", (9 + 9 * sign, 2, 81.55), 5.2, 17.4, 1.3, 0.7)
    yield box("shoe.spring", "black", (9, 2, 78.8), 15, 17, 0.6, 1.4)
    yield disk("shoe.pin", "light", (9, 2, 0), 79, 79.8, 2.4, steps=n // 2)
    if n == 96:
        yield legend("serial", "07316", (30, 11, 77.06), 1.8, "body")
        for x in (-58, 58):
            for y in (-10, 10):
                yield from stud(f"cap.screw{x}.{y}", (x, y, 77.01), 1.4, n)


def advance(n):
    yield disk("wind.centre", "body", (0, 0, 0), -1, 2.8, 9, steps=n)
    path = roundpath([(-5, 5), (-8, -3), (1, -6), (23, 7), (34, 10), (34, 15), (20, 15)], 1.6)
    yield plate("wind.lever", "light", path, 0.3, 2.5, 0.3)
    yield box("wind.tab", "black", (30, 12.6, 1.6), 16, 7.7, 3.65, 1.9, 0.5)
    if n >= 48:
        for i in range(6):
            yield box(f"wind.rib{i}", "tyre", (25 + i * 2, 12.6, 3.5), 0.8, 6, 0.52, 0.25)
    yield disk("wind.coin", "brass", (0, 0, 0), 2.7, 3.1, 7.3, 0.13, steps=n)
    yield from stud("wind.pin", (0, 0, 3.1), 2.3, n)


def windows(n):
    for key, x, w, h in [("eye", 43, 24, 14.7), ("frame", 19, 14, 12), ("meter", -48, 16, 11)]:
        y = 67
        yield box(key + ".reveal", "body", (x, y, 18.25), w + 2, h + 2, 2.5, 2.9, 0.55)
        yield plate(
            key + ".bezel",
            "chrome",
            rect(0, 0, w, h, 1.8),
            19.3,
            20.55,
            0.2,
            holes=[rect(0, 0, w - 2.6, h - 2.6, 1)],
            pos=(x, y, 0),
            steps=1,
        )
        yield box(key + ".glass", "blue" if key != "frame" else "cream", (x, y, 19.65), w - 3, h - 3, 0.85, 1)
        if key == "frame":
            for i in range(8 if n >= 48 else 4):
                yield box(
                    f"frame.line{i}",
                    "chrome",
                    (x + (i - (3.5 if n >= 48 else 1.5)) * (1.3 if n >= 48 else 2.6), y, 20.12),
                    0.48,
                    8.2,
                    0.22,
                    b=0.07,
                )
        else:
            yield box(key + ".pupil", "pupil", (x, y, 20.18), w - 6, h - 5, 0.46, 2.1)
            if n >= 48:
                yield box(key + ".edge", "aqua", (x, y + 1.5 - h / 2 + 1, 20.45), w - 8, 0.34, 0.17, b=0.05)
                yield disk(key + ".spot", "blue", (x + 2, y + 1, 0), 20.3, 20.5, 1.4, 0.08, steps=12)
            yield box(key + ".coat", "coat", (x, y, 20.54), w - 3.5, h - 3.2, 0.2, 1, 0.04)

    # Bright red setting sun over two rules on an inset maker's plate.
    yield box("name", "body", (-15, 67, 18.4), 36, 11, 2.2, 2, 0.45)
    yield disk("name.sun", "red", (-27, 67.2, 0), 19.4, 19.83, 3.6, 0.14, steps=n // 2)
    yield box("name.rule", "amber", (-27, 66.2, 19.86), 9.5, 0.65, 0.22, b=0.08)
    yield legend("name.sol", "SOL", (-14.65, 67, 19.62), 4.3)
    yield legend("name.35", "35", (-3.6, 67, 19.62), 3.2, "amber")
    # Finder eyepiece on the back.
    yield box("viewer", "body", (43, 68, -18.7), 25, 14, 2.2, 2)
    yield plate(
        "viewer.cup", "black", rect(43, 68, 23, 13, 2), -23, -19.5, 0.65, holes=[rect(43, 68, 16, 8, 2)]
    )
    yield box("viewer.glass", "blue", (43, 68, -20), 15, 7, 2, 1.7)


def case(n):
    for name, finish, low, high, width, depth in [
        ("shoe", "body", 0, 2, 133, 34),
        ("sole", "brass", 1.9, 6.6, 136, 36),
        ("belt", "body", 6.5, 8.2, 135, 35),
        ("collar", "body", 55.5, 57.2, 135, 35),
        ("line", "light", 57.1, 58.7, 136, 36),
        ("roof", "brass", 58.6, 77, 136, 36),
    ]:
        yield from deck(
            [
                plate(
                    "body." + name,
                    finish,
                    rect(0, 0, width, depth, 13),
                    low,
                    high,
                    min(0.65, (high - low) * 0.29),
                )
            ]
        )
    # A U-shaped channel leaves both film chambers open at the rear.
    channel = [(-66, 11), (-66, -15.9), (66, -15.9), (66, 11), (61, 11), (61, -10), (-61, -10), (-61, 11)]
    yield from deck([plate("body.cast", "body", roundpath(channel, 3, 4), 8, 56, 0.38)])
    skin = plate(
        "body.skin",
        "grip",
        rect(0, 32, 113, 46.8, 1.2),
        15.8,
        17.6,
        0.44,
        holes=[circle(4, 32, 20, n)],
        steps=1,
    )
    skin.uv *= 2
    yield skin
    for sign in (-1, 1):
        x = sign * 64
        # Leather wraps around a rounded end post.
        corners = roundpath(
            [
                (55.8, -17.6),
                (68, -17.6),
                (68, 16.7),
                (55.8, 16.7),
                (55.8, 14),
                (62, 14),
                (62, -14),
                (55.8, -14),
            ],
            3.9,
            4 if n >= 48 else 2,
        )
        end = plate(
            f"side{sign}.leather", "grip", [(u * sign, v) for u, v in corners], 8.62, 55.42, 0.31, steps=1
        )
        end.uv *= 2
        yield from deck([end])
        lug = (x + sign * 4, 48, 0)
        yield disk(f"side{sign}.stud", "chrome", lug, -3, 3, 4, 0.4, "x", n // 2)
        yield pipe(f"side{sign}.eye", "light", (sign * 72, 48, 0), -1.4, 1.4, 4, 1.45, 0.25, steps=n // 2)
        if n >= 48:
            yield from Frame.turn("y", 90, (73 * sign, 41.6, 0)).carry(
                [pipe(f"side{sign}.ring", "chrome", (0, 0, 0), -0.7, 0.7, 6.5, 1, 0.4, steps=n // 2)]
            )
    yield disk("body.stem", "body", (-50, 0, 0), -86.6, -76, 7, 0.3, "down", n // 2)
    yield pipe("body.wind.ring", "chrome", (-50, 0, 0), -84, -81, 7.55, 1, axis="down", steps=n // 2)
    yield box("clasp", "chrome", (-60, 32, -16.6), 6, 14, 2, 1.2)
    yield box("clasp.push", "body", (-60, 32, -17.9), 4, 10, 1.2, 1.1)
    yield from deck(top(n))
    yield from windows(n)
    yield pipe("body.tripod", "chrome", (0, 0, 0), -0.5, 0.45, 6, 2.8, axis="down", steps=n // 2)
    yield disk("body.thread", "black", (0, 0, 0), -0.35, 0.1, 3.3, axis="down", steps=n // 2)
    # A spring-delay lever on the front panel.
    yield disk("timer", "brass", (-41, 37, 0), 17.4, 20.8, 5, steps=n // 2)
    yield from Frame.turn("z", -35, (-41, 37, 21)).carry(
        [
            plate(
                "timer.arm",
                "chrome",
                roundpath([(-4, 0), (-2, -16), (2, -16), (4, 0), (0, 4)], 1.5),
                -0.7,
                0.9,
                0.3,
            ),
            box("timer.end", "black", (0, -15, 0.4), 7, 9, 3.5, 2, 0.6),
        ]
    )
    yield disk("timer.pivot", "red", (-41, 37, 0), 21.8, 22.6, 2.6, steps=n // 2)
    yield pipe("sync", "chrome", (-48, 47, 0), 17, 21, 3.8, 1.25, steps=n // 2)
    yield disk("sync.pin", "brass", (-48, 47, 0), 17.4, 20.1, 1, steps=12)
    if n >= 48:
        for sign in (-1, 1):
            yield from stud(f"body.front{sign}", (sign * 57, 57.7, 17.94), 1.3, n)
    # Flat lands support the film axle without closing its loading path.
    for x in (-43, 46):
        yield disk(f"body.well{x}", "black", (x, 0, -2), -10, -8, 7.5, 0.18, "down", n // 2)
        yield disk(f"body.roof{x}", "black", (x, 0, -2), -56, -54, 7.5, 0.18, "down", n // 2)
    # Gate, guides and take-up spool visible through the open back.
    yield plate("gate", "black", rect(4, 32, 61, 45, 2), -8, 12, 0.4, holes=[rect(4, 32, 36, 24, 0.55)])
    yield box("gate.curtain", "body", (4, 32, -6), 38, 26, 1, 0.5)
    if n >= 48:
        for j in range(4):
            yield box(f"gate.slit{j}", "black", (4, 23 + 6 * j, -6.5), 37, 0.32, 0.2, b=0.08)
        for x in (-17, 25):
            yield box(f"gate.flange{x}", "chrome", (x, 32, -8.45), 2, 23, 1)
        for y in (15, 48):
            yield disk(f"takeup.gear{y}", "brass", (46, 0, -2), -y - 2, -y, 10, 0.2, "down", n // 2)
            for i in range(12):
                yield from Frame.turn("y", 30 * i, (46, y + 1, -2)).carry(
                    [box(f"takeup.tooth{y}.{i}", "chrome", (0, 0, -10), 2.3, 1.6, 1.2)]
                )
    for sign in (-1, 1):
        yield box(f"guide{sign}", "chrome", (4, 32 + sign * 14, -8.7), 60, 1.65, 1.9, 0.6)
    yield disk("takeup", "body", (46, 0, -2), -54, -10, 9.5, 0.5, "down", n)
    if n >= 48:
        for i in range(8):
            yield from Frame.turn("y", 45 * i, (46, 0, -2)).carry(
                [box(f"takeup.slot{i}", "black", (0, 32, -9.5), 1.2, 30, 0.5)]
            )
    for i, (lo, hi) in enumerate([(8, 16), (28, 36), (48, 56)]):
        yield disk(f"hinge.{i}", "body", HINGE, -hi, -lo, 2.2, 0.25, "down", n // 2)
        yield box(f"hinge.leaf{i}", "body", (59, (lo + hi) / 2, -16.5), 3.2, hi - lo - 0.8, 5.8, 0.5)


def cover(n):
    yield box("back.lid", "body", (-58, 32, 0), 110, 46, 4.2, 2, 0.7)
    yield box("back.pad", "grip", (-58, 32, -2.5), 107, 43, 1.4, 1)
    yield box("back.pressure", "tyre", (-54, 32, 4.6), 53, 34, 5.1, 2)
    for j in range(4 if n >= 36 else 0):
        yield box(f"back.spring{j}", "body", (-54, 22 + j * 6.6, 7.22), 48, 0.8, 0.32, 0.2, b=0.12)
    if n >= 48:
        for x in (-108, -8):
            yield box(f"back.seal{x}", "chrome", (x, 32, 2.35), 1.6, 41, 0.8)
            for y in (15, 49):
                yield from stud(f"back.rivet{x}.{y}", (x, y, 2.9), 1.4, n)
        for y in (11, 53):
            yield box(f"back.lightTrap{y}", "tyre", (-58, y, 2.4), 96, 1.8, 1)
    for i in (16.2, 36.2):
        yield disk(f"back.hinge{i}", "brass", (0, 0, 0), -i - 11.6, -i, 2.2, 0.22, "down", n // 2)
        yield box(f"back.bracket{i}", "chrome", (-2.6, i + 5.8, 0), 4.2, 10.8, 2.6, 0.5)
    # Memo frame with a speed reminder.
    yield plate(
        "back.memo",
        "chrome",
        rect(-54, 32, 31, 30, 1.5),
        -4.65,
        -3.06,
        0.28,
        holes=[rect(-54, 32, 27, 26, 1.1)],
    )
    yield box("back.card", "film", (-54, 32, -3.6), 27, 26, 1, 0.5)
    yield from Frame.turn("y", 180, (-54, 32, -4.2)).carry(
        [
            legend("back.speed", "200", (0, 0, 0), 5.0, "black"),
            box("back.strip", "red", (0, -6, 0), 25, 3, 0.2, b=0.05),
        ]
    )


def cartridge(n):
    at = (-43, 0, -2)
    yield disk("film.can", "film", at, -50, -14, 11.5, 0.5, "down", n)
    yield disk("film.axle", "chrome", at, -54, -10, 4, 0.4, "down", n // 2)
    for i in (12, 50):
        yield disk(f"film.lip{i}", "black", at, -i - 2, -i, 11.9, 0.25, "down", n)
    yield disk("film.band", "red", at, -23, -18, 11.65, 0.2, "down", n)
    if n >= 48:
        yield from Frame.turn("y", 180, (-43, 0, -13.59)).carry(
            [
                legend("film.mark", "35", (0, 38, 0), 3.8, "black"),
                legend("film.speed", "200", (0, 31, 0), 2.6, "black"),
            ]
        )


def socket(n, jam):
    centre = (0, 0, 0)
    yield pipe("body.shoulder", "body", centre, -9.3, -2.9, 26.2, 6.15, 0.68, steps=n)
    yield pipe("body.seat", "chrome", centre, -3.1, 0, 24.8, 4.75, 0.31, steps=n)
    for i in range(3):
        yield from radial(
            [box(f"body.tab{i}", "brass", (0, 0, 0), 4, 10, 2.3, 1, 0.18)], 120 * i, 18.8, -2.05
        )
    for i in range(6):
        yield from radial(stud(f"body.bolt{i}", (0, 0, 0), 0.86, n), 60 * i + 20, 25.23, -2.95)
    # Thumb clearance is local to this body. An over-tall replacement can foul the lug turn.
    yield disk("body.release.rim", "brass", (33.7, 0, 0), -9, -3.4, 4.7, 0.42, steps=n // 2)
    yield disk("body.release", "red", (33.7, 0, 0), -3.6, 5 if jam else 0.65, 3.2, 0.4, steps=n // 2)


def coupling(n, missing):
    at = (0, 0, 0)
    yield pipe("lens.flange", "chrome", at, 0, 2.55, 23.8, 9.4, 0.36, steps=n)
    yield pipe("lens.throat", "black", at, -7.35, 0.4, 16.42, 2.4, 0.18, steps=n)
    for i in range(3):
        if missing and i == 1:
            continue
        yield from radial([box(f"lens.lug{i}", "brass", (0, 0, 0), 3.6, 5.6, 3.1, 0.5)], 120 * i, 17.8, -5.2)
    yield from radial(
        [
            box("lens.lever", "chrome", (0, 0, 0), 14, 6, 4, 1.45, 0.45),
            box("lens.touch", "body", (4, 0, 2.5), 7, 7, 2, 1.4, 0.35),
        ],
        25,
        28.4,
        4.2,
    )
    if n >= 48:
        yield from radial(stud("lens.thumb", (0, 0, 0), 1.6, n), 25, 32.4, 7.69)


def optics(n, wide, long):
    at = (0, 0, 0)
    front = 39 + 34 * long
    r = 25 + 4 * wide + 1.5 * long
    # Barrel with a fixed neck behind a wider focusing helical and filter seat.
    yield turn(
        "barrel",
        "body",
        at,
        [
            (2.1, 14),
            (2.1, 21.5),
            (2.7, 22.1),
            (10, 22.1),
            (12, r - 1),
            (13, r - 0.7),
            (front - 4.4, r - 0.7),
            (front - 4.3, r - 0.9),
            (front - 4.3, r - 1.8),
            (front - 5.7, r - 1.8),
            (front - 6, r - 8),
            (18 if not long else 33, 14),
            (2.1, 14),
        ],
        steps=n,
    )
    yield pipe("index", "brass", at, 7.5, 9.4, 22.45, 0.85, 0.17, steps=n)
    yield pipe("stop", "chrome", at, 12.7, 14.2, r, 1.8, steps=n)
    yield pipe("band", "black", at, 14.15, 21, r + 0.12, 1.3, 0.28, steps=n)
    for j in range(0, 8, 2 if n < 36 else 1):
        # Smooth relieved scallops break the grip into broad flutes.
        yield from radial([box(f"finger{j}", "body", (0, 0, 0), 2, 8, 6, 0.92, 0.6)], 45 * j, r, 17.5)
    yield pipe("rim", "light", at, 21, 22.4, r, 1.4, steps=n)
    if long:
        yield pipe("shade", "black", at, 24, 50, r - 0.4, 0.9, steps=n)
        yield pipe("trim", "red", at, 49, 50.5, r, 0.9, steps=n)
        yield pipe("depth", "chrome", at, 31, 34, r, 1, steps=n)
        yield pipe("scale", "tyre", at, 34, 42, r, 1, steps=n)
        if n >= 48:
            for j, mark in enumerate(("1", "2", "4", "8", "16", "32")):
                yield from Frame.turn("z", j * 22 - 55).carry(
                    deck([legend(f"range{j}", mark, (0, -38, r + 0.11), 2.4)])
                )
            for j in range(31):
                angle = j * 4.4 + 35
                length = 2.3 if j % 5 == 0 else 1.2
                yield from radial(
                    [box(f"tick{j}", "black", (0, 0, 0), 0.28, 0.23, length, b=0.05)],
                    angle,
                    r,
                    31.5 + length / 2,
                )
    yield pipe("knob", "tyre", at, front - 14, front - 6, r - 0.24, 1.3, 0.5, steps=n)
    if n >= 36:
        yield milled("knurl", "tyre", at, front - 13.6, front - 6.4, r - 0.27, n, 7 if n == 96 else 3, 0.65)
        for i in range(30 if n == 96 else 15):
            a = (i - 7) * 4.5 if n == 96 else (i - 3) * 9
            length = 3.1 if i % 4 == 0 else 1.5
            yield from radial(
                [box(f"stop{i}", "cream" if i != 8 else "red", (0, 0, 0), 0.25, 0.23, length, b=0.05)],
                60 + a,
                22.15,
                7.5 - length / 2,
            )
        yield disk("datum", "red", (0, r, 17.6), -1.7, 0.8, 1.65, 0.2, "down", n // 2)
        # Figures on tangential faces around the focus sleeve.
        for i, f in enumerate(["2", "4", "8", "16", "22"]):
            yield from Frame.turn("z", i * 26 - 52).carry(
                deck([legend(f"aperture{i}", f, (0, -23.67, r - 0.49), 1.79, "amber")])
            )
    yield pipe("bead", "chrome", at, front - 6, front - 4, r, 1.5, steps=n)
    yield pipe("lip", "black", at, front - 4.15, front, r, 1.25, 0.19, steps=n)
    yield pipe("edge", "light", at, front - 0.2, front + 0.11, r - 0.2, 0.52, 0.075, steps=n)
    yield pipe("nameplate", "body", at, front - 5, front - 0.65, r - 1.05, 5.6, steps=n)
    a = r - 6.5
    yield pipe("fillet", "chrome", at, front - 2.6, front - 0.9, a + 0.35, 0.73, steps=n)
    if n >= 36:
        words = "SOL 90 MM" if long else "SOL 45 MM"
        yield legend("legend", words, (0, 0, front - 0.55), 2.2, radius=r - 4.1)
        yield from Frame.turn("z", 180).carry(
            [legend("numbers", "1:2   07316", (0, 0, front - 0.56), 1.84, "amber", r - 4.1)]
        )
        for x in (-1, 1):
            yield disk(f"dot{x}", "red", (x * (r - 4), 0, 0), front - 0.7, front - 0.49, 0.93, 0.06, steps=12)
    # Three concentric baffles sit behind the inscription ring.
    for i in range(3 if n >= 36 else 1):
        yield pipe(
            f"baffle{i}",
            "black" if i % 2 == 0 else "tyre",
            at,
            front - 8 + i * 0.7,
            front - 2.3 - i * 1.4,
            a - i * 0.8,
            1.25,
            0.14,
            steps=n,
        )
    glass = a - 2.4
    z = front - 5
    yield disk("well", "pupil", at, z - 4.2, z - 3.2, glass, steps=n)
    # Faceted aperture and concentric coatings behind the convex outer element.
    yield pipe("iris", "blue", at, z - 3.3, z - 2.6, glass - 0.4, glass * 0.39, steps=n)
    yield pipe("iris.edge", "aqua", at, z - 2.8, z - 2.55, glass * 0.89, 0.48, 0.08, steps=n)
    if n >= 36:
        # The blade tips form an octagon. A second coating around the pupil
        # and two short enamel reflections make the static inset readable.
        yield pipe("violet", "violet", at, z - 3.04, z - 2.48, glass * 0.58, 1.65, 0.22, steps=n)
        blade = [
            (rho * glass * cos(radians(angle)), rho * glass * sin(radians(angle)))
            for rho, angle in [(0.37, 0), (0.74, -21), (0.74, 23), (0.37, 44)]
        ]
        for i in range(8):
            yield from Frame.turn("z", 45 * i).carry(
                [plate(f"blade{i}", "body" if i % 2 == 0 else "tyre", blade, z - 2.5, z - 2.1, 0.07)]
            )
        for i, (start, end, radius, width) in enumerate([(39, 101, 0.72, 0.74), (211, 273, 0.75, 0.34)]):
            arc = np.linspace(radians(start), radians(end), 18)
            edge = [
                (u * cos(a), u * sin(a))
                for u, angles in [(glass * radius, arc), (glass * radius - width, arc[::-1])]
                for a in angles
            ]
            yield plate(f"reflection{i}", "aqua", edge, z - 2.08, z - 1.68, 0.11, steps=1)
        yield disk("catch", "glint", (glass * 0.3, glass * 0.34, 0), z - 1.7, z - 1.32, 1.42, 0.13, steps=24)
        yield disk(
            "catch.blue", "aqua", (glass * 0.14, glass * 0.36, 0), z - 1.7, z - 1.32, 0.58, 0.13, steps=16
        )
    yield turn(
        "element",
        "coat",
        at,
        [
            (z - 1.4, glass),
            (z - 0.42, glass * 0.73),
            (z + 0.2, glass * 0.45),
            (z + 0.48, glass * 0.22),
            (z + 0.56, 0),
        ],
        steps=n,
        smooth=True,
    )


def body(n, args):
    yield from case(n)
    yield from Frame(at=SEAT).carry(socket(max(n, 24), args.jam))
    yield from Frame.turn("y", -105 if args.open else 0, HINGE).carry(cover(n))
    if not args.empty:
        yield from Frame(at=(0, 0, -28 if args.load else 0)).carry(cartridge(n))
    yield from Frame.turn("y", 65 if args.wind else 0, WIND).carry(deck(advance(n)))


def lock_path(faces, level):
    """Use the locked triangles as the reference for an insertion followed by a twist."""
    joints = Joints(faces, level)
    for a in (0, 90, 180, 270):
        x, y = 22 * cos(radians(a)), 22 * sin(radians(a))
        joints.require_gap(
            "body.seat",
            "lens.flange",
            (x, y, -2),
            (x, y, 2),
            target=0,
            tolerance=0.02,
            remedy="Bring the flange to the ring.",
        )
    for i in range(3):
        a = radians(120 * i)
        x, y = 18.5 * cos(a), 18.5 * sin(a)
        joints.require_gap(
            f"lens.lug{i}",
            f"body.tab{i}",
            (x, y, -5.9),
            (x, y, -1.5),
            target=0.45,
            tolerance=0.02,
            remedy="Keep the lugs behind the tabs.",
        )
    lugs = [f"lens.lug{i}" for i in range(3)]
    tabs = [f"body.tab{i}" for i in range(3)]
    for key in ("body.shoulder", "body.release", "lens.lever", "lens.throat"):
        if key not in faces:
            raise ValueError(f"{level} fit unknown. Restore {key}.")
    # Check only the declared opposing surfaces. Deliberate flange contact is separate.
    fixed = {k: tree(faces[k]) for k in tabs + ["body.seat", "body.shoulder", "body.release"]}
    steps = [(-45, z) for z in (8, 6, 4, 2, 0)] + [(a, 0) for a in range(-40, 1, 5)]
    hits = []
    for angle, travel in steps:
        rotation = Frame.turn("z", angle).rotation
        for key in lugs + ["lens.throat", "lens.lever"]:
            moved = faces[key]
            if rotation is not None:
                moved = moved @ np.array(rotation).T
            probe = tree(moved + [0, 0, travel])
            targets = ["body.release"] if key == "lens.lever" else tabs + ["body.seat", "body.shoulder"]
            for partner in targets:
                if probe.overlap(fixed[partner]):
                    hits.append(((angle, travel), key, partner))
    if hits:
        pose, part, partner = hits[0]
        ends = "clear" if not any(hit[0] in [steps[0], (-45, 0), steps[-1]] for hit in hits) else "blocked"
        raise ValueError(
            f"{level} {part} crosses {partner} at {pose[0]} deg, {pose[1]} mm forward. "
            f"Entry, seated start and lock {ends}. Shorten the release or refit the lugs."
        )
    print(level, len(steps), "poses, 7 seat and tab samples")


def draw(args):
    copies = {}
    for level, n in LEVELS.items():
        parts = []
        mounts = {}
        if args.part != "lens":
            parts.extend(body(n, args))
            mounts.update(seat=SEAT, tripod=(0, 0, 0))
        if args.part != "body":
            angle, shift = (-45, 8) if args.entry else (-20, 0) if args.turn else (0, 0)
            at = (0, 0, 0) if args.part == "lens" else (SEAT[0], SEAT[1], SEAT[2] + shift)
            frame = Frame.turn("z", angle, at)
            parts.extend(frame.carry(coupling(max(n, 24), args.missing)))
            outer = list(optics(n, args.edit, args.swap))
            for part in outer:
                part.name = "lens.front." + part.name
            parts.extend(frame.carry(outer))
            mounts["flange"] = at
        paint = dict(PAINT)
        if level != "close":
            paint["grip"] = (*PAINT["grip"][:3], None)
        model, record = encode(parts, mounts, level, palette=paint)
        if not args.part:
            faces = dict(geometry(model, record))
            # Return the displayed state to the locked seat for the full sequence.
            for key, tri in faces.items():
                if key.startswith("lens."):
                    faces[key] = tri - at
                    if angle:
                        faces[key] = faces[key] @ np.array(frame.rotation)
                else:
                    faces[key] = tri - SEAT
            lock_path(faces, level)
        print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles")
        copies[level] = (model, record)
    write_pack(args.folder, args.part or "camera", copies)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--part", choices=("lens", "body"), help="export a separate component")
    p.add_argument("--edit", action="store_true", help="widen the front by 8 mm")
    p.add_argument("--swap", action="store_true", help="replace the compact lens with a telephoto")
    p.add_argument("--open", action="store_true", help="swing the rear cover open")
    p.add_argument("--load", action="store_true", help="show the cartridge on approach")
    p.add_argument("--empty", action="store_true", help="remove the film cartridge with the back open")
    p.add_argument("--wind", action="store_true", help="throw the winding lever")
    view = p.add_mutually_exclusive_group()
    view.add_argument("--entry", action="store_true", help="show the start of the insertion")
    view.add_argument("--turn", action="store_true", help="show the lens mid-turn")
    p.add_argument("--jam", action="store_true", help="fit a release that blocks the twist")
    p.add_argument("--missing", action="store_true", help="remove a required lug")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.empty and args.load:
        p.error("Choose either a removed cartridge or one on approach.")
    if (args.load or args.empty) and not args.open:
        p.error("Open the back with --open to remove the cartridge.")
    if args.part == "body" and (args.edit or args.swap):
        p.error("Export the lens or the complete camera to refit the barrel.")
    if args.part == "lens" and (args.open or args.wind):
        p.error("Include the body to swing the back or wind the camera.")
    if args.part and (args.jam or args.missing or args.entry or args.turn):
        p.error("Use the complete camera to inspect a lock or failure.")
    draw(args)
