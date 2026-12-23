"""Relay 12. Two switchback flights and a caged drop ladder in drawing millimetres."""

import argparse
import sys
from dataclasses import dataclass
from itertools import pairwise
from math import cos, pi, sin
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import Joints, geometry, integer_mm, tree
from shapes import Frame, disk, plate, rect, spar

PAINT = {
    "iron": ("173039", 0.48, 0.54, "turned"),
    "enamel": ("23777B", 0.41, 0.47, "turned"),
    "edge": ("4EA8A0", 0.45, 0.38, "turned"),
    "zinc": ("A5B3B5", 0.72, 0.51, "turned"),
    "yellow": ("FFAA24", 0.24, 0.37, "turned"),
    "signal": ("D24B23", 0.26, 0.48, "turned"),
    "pane": ("255071", 0.39, 0.26, None),
    "glint": ("548898", 0.36, 0.27, None),
    "brick": ("A45339", 0, 0.84, None),
    "burnt": ("7A3F35", 0, 0.87, None),
    "kiln": ("C16C47", 0, 0.78, None),
    "slate": ("475969", 0.07, 0.8, None),
    "sand": ("CAA985", 0.04, 0.73, None),
    "lime": ("FFE3B1", 0.01, 0.71, None),
    "lamp": ("FFD577", 0.03, 0.26, None),
}


# A wall profile is selected before fitting a thing to it. The outer run
# advances out of the first landing. The return is nearer the glazing.
@dataclass(frozen=True)
class Wall:
    material: str
    rise: int
    plane: int
    hand: int


EXCHANGE = Wall("brick", 180, -335, 1)
FOUNDRY = Wall("sand", 198, -640, 1)
WORKS = Wall("slate", 180, -472, -1)
SILL, GOING, COUNT, BREAK = 2400, 280, 10, 1120
END = COUNT * GOING // 2
INNER, OUTER, SPAN, GRIP = 730, 1930, 1050, 1030


def bar(key, colour, pos, width, height, depth, b=3, angle=0):
    bevel = min(b, min(width, height, depth) * 0.21)
    return plate(
        key, colour, rect(0, 0, width, height), -depth / 2, depth / 2, bevel, pos=pos, yaw=angle, steps=1
    )


def beam(key, paint, p, q, height, depth):
    """A rolled channel web with parallel vertical ends."""
    x, y, z = p
    dx, dy = q[0] - x, q[1] - y
    # The rolled flange stops short of the channel end and wraps its web.
    t = 7 / abs(dx) if depth > 44 else 0
    shape = [(u * dx, u * dy - h) for u, h in [(t, 0), (1 - t, 0), (1 - t, height), (t, height)]]
    return plate(key, paint, shape, -depth / 2, depth / 2, 2, pos=(x, y, z), steps=1)


def bolt(key, pos):
    return disk(key, "zinc", pos, -2, 10, 15, 1.6, steps=6)


def deck(key, pos, width, depth, detail):
    """A standing strip, bent nosing and open transverse grate, in local axes."""
    x, y, z = pos
    yield bar(key + ".spine", "zinc", (x, y - 22, z), width, 44, 140, 2)
    for hand in [-1, 1]:
        yield bar(key + f".lip{hand}", "iron", (x, y - 32, z + hand * (depth - 36) / 2), width, 64, 36)
    count = max(2, round(width / (174, 111, 56)[detail]))
    pitch = width / count
    for i in range(count):
        u = x - width / 2 + (i + 0.5) * pitch
        for side in (-1, 1):
            yield bar(
                key + f".blade{i}.{side}",
                "zinc",
                (u, y - 24, z + side * (depth + 68) / 4),
                pitch * (0.72, 0.49, 0.32)[detail],
                42,
                (depth - 212) / 2,
                1.5,
            )
    if detail:
        for side in (-1, 1):
            yield bar(key + f".tie{side}", "iron", (x, y - 52, z + side * depth * 0.28), width, 14, 22)


def rail(key, start, end, detail, *, short=False, post=True):
    """Rail segments share endpoints. Posts attach to the web at each division."""
    p, q = np.array(start, float), np.array(end, float)
    above = np.array([0, GRIP, 0])
    end_cut = 0.84 if short else 1
    count = max(1, round(np.linalg.norm(q - p) / 880))
    yield spar(
        key + ".cap", "yellow", [p + above, p + end_cut * (q - p) + above], 32, sides=(6, 8, 12)[detail]
    )
    yield spar(key + ".knee", "enamel", [p + above / 2, q + above / 2], 20)
    for i in range(count):
        base = p + (q - p) * (i / count)
        post_key = key + f".post{i}"
        if post or i:
            yield spar(post_key, "enamel", [base - [0, 132, 0], base + above], 26)
            if detail:
                yield spar(post_key + ".socket", "iron", [base + [0, 12, 0], base + [0, 122, 0]], 43)
                yield spar(
                    post_key + ".ferrule",
                    "yellow",
                    [base + above - [0, 104, 0], base + above - [0, 8, 0]],
                    34,
                )
                if detail == 2:
                    yield spar(post_key + ".band", "zinc", [base + [0, 81, 0], base + [0, 99, 0]], 47)
                    yield bar(post_key + ".flange", "enamel", base - [0, 39, 0], 98, 146, 68, 8)
        if detail and np.linalg.norm(q - p) > 150:
            for j in range(1, 4):
                a = base + (q - p) / count * j / 4
                yield spar(
                    post_key + f".picket{j}", "iron", [a - [0, 15, 0], a + above - [0, 17, 0]], 9, sides=6
                )


def route(wall, edit):
    """Name the two slopes and the optional horizontal return insert."""
    sign = wall.hand
    rise = COUNT * wall.rise
    start = (-sign * END, SILL, OUTER)
    turn = (sign * END, SILL + rise, OUTER)
    runs = [("first", start, turn)]
    start = (*turn[:2], INNER)
    tip = (-sign * (END + BREAK * edit), SILL + rise * 2, INNER)
    if edit:
        lower = (0, SILL + rise * 3 // 2, INNER)
        upper = (-sign * BREAK, lower[1], INNER)
        runs.extend([("return", start, lower), ("pause", lower, upper), ("last", upper, tip)])
    else:
        runs.append(("return", start, tip))
    return runs


def flight(wall, runs, detail, short):
    for key, a, b in runs:
        sign = 1 if b[0] > a[0] else -1
        if key == "pause":
            yield from deck("return.rest", ((a[0] + b[0]) / 2, a[1], INNER), BREAK, SPAN, detail)
        else:
            steps = (b[1] - a[1]) // wall.rise
            for i in range(steps):
                name = (
                    ("first" if key == "first" else "return") + ".step" + str(i + (5 if key == "last" else 0))
                )
                x = a[0] + sign * (i + 0.5) * GOING
                y, z = a[1] + (i + 1) * wall.rise, a[2]
                yield from deck(name, (x, y, z), GOING, SPAN, detail)
                yield bar(name + ".nose", "yellow", (x - sign * 132, y - 40, z), 30, 66, SPAN - 80)
                if detail:
                    yield bar(name + ".cleat", "iron", (x, y - 83, z), 204, 42, SPAN + 34)
                if detail == 2:
                    for j in [-1, 1]:
                        yield bolt(name + f".stud{j}", (x + 60 * j, y - 139, z + SPAN / 2 + 43))
        for hand in [-1, 1]:
            z = a[2] + hand * (SPAN / 2 + 22)
            side = key + (".outer" if hand > 0 else ".inner")
            yield beam(side + ".web", "enamel", (a[0], a[1] - 12, z), (b[0], b[1] - 12), 199, 44)
            if detail:
                for i in [0, 202]:
                    yield beam(side + f".fold{i}", "edge", (a[0], a[1] - i, z), (b[0], b[1] - i), 21, 82)
            yield from rail(side, (a[0], a[1], z), (b[0], b[1], z), detail, short=short and key == "first")
    # The high end of the loose flight has its own terminal posts.
    for i in [-1, 1]:
        x, y, z = runs[0][2]
        yield spar(f"first.end{i}", "enamel", [(x, y + h, z + i * (SPAN / 2 + 22)) for h in (-60, GRIP)], 30)


def platforms(runs, wall):
    a, b = runs[0][1:]
    for name, p, side in [
        ("start", a, -wall.hand),
        ("turn", b, wall.hand),
        ("exit", runs[-1][2], -wall.hand),
    ]:
        yield name, p[0] + side * 640, p[1], side


def landing(key, x, y, side, wall, detail, loose):
    # Two grates meet over a common girder. The transverse strip turns
    # across both at the middle of the landing.
    for i, z in enumerate([INNER, OUTER]):
        yield from deck(key + f".grid{i}", (x, y, z), 1280, 1200, detail)
    yield bar(key + ".cross", "zinc", (x, y + 4, 1330), 130, 8, 2380)
    for i, z in enumerate((174, 1330, 2486)):
        yield bar(key + f".rim{i}", "enamel", (x, y - 147, z), 1264, 168, 85)
        if detail:
            yield bar(key + f".rim{i}.lip", "edge", (x, y - 227, z), 1284, 15, 106)
    # An upper and lower shoe hold each cantilever. The web length
    # changes with the wall setback. The heel is checked after grouping.
    for i in [-1, 1]:
        u = x + i * 536
        shoe = key + f".shoe{i}"
        contact = wall.plane + 65
        if loose and key == "turn" and i == 1:
            contact += 72
        yield bar(shoe, "iron", (u, y - 680, contact + 18), 218, 1030, 36, 7)
        yield bar(shoe + ".beam", "iron", (u, y - 292, (contact + 2596) / 2), 98, 139, 2524 - contact)
        yield spar(shoe + ".prop", "enamel", [(u, y - 1095, contact + 35), (u, y - 350, 2295)], 73)
        if detail:
            for h in [-990, -450]:
                for j in [-1, 1]:
                    yield bolt(shoe + f".bolt{h}.{j}", (u + j * 76, y + h, contact + 36))
            triangle = plate(shoe + ".gusset", "edge", [(0, 0), (0, 246), (-237, 246)], -10, 10, 3)
            yield from Frame.turn("y", 90, (u + 57, y - 550, 1820)).carry([triangle])
            for h in [0, 78, 156]:
                yield bolt(shoe + f".face{h}", (u + (h - 78) * 0.56, y - 148, 2528))
    a, b = x - side * 640, x + side * 640
    yield from rail(key + ".front", (b, y, 2477), (a, y, 2477), detail)
    if key == "turn":
        yield from rail(key + ".rear", (b, y, 183), (a, y, 183), detail, post=False)
        yield spar("turn.bridge", "yellow", [(a, y + GRIP, u) for u in [1277, 1383]], 35)
    else:
        low, high = (183, 1383) if key == "start" else (2477, 1277)
        yield from rail(key + ".return", (a, y, low), (a, y, high), detail)
        # A deeper reveal needs a longer threshold. Leave the flight in its own frame.
        at = wall.plane + 136
        yield bar(key + ".threshold", "zinc", (x, y - 21, (at + 130) / 2), 1270, 42, 130 - at)
        for j, u in enumerate([a, b]):
            yield spar(key + f".return.grip{j}", "yellow", [(u, y + GRIP, v) for v in (at, 183)], 32)
            yield bar(key + f".return.plate{j}", "iron", (u, y + GRIP, at - 51), 166, 177, 104, 7)
    if detail:
        for i, (u, v) in enumerate([(a, 183), (a, 2477), (b, 183), (b, 2477)]):
            yield disk(key + f".elbow{i}", "yellow", (u, y + GRIP, v), -48, 48, 46, 18, "down", 12)
    # A gate in the bottom landing opens onto the ladder head.
    stop = 1480 if key == "start" else 2477
    yield from rail(key + ".end", (b, y, 183), (b, y, stop), detail)
    if key == "start":
        yield spar("start.stile", "yellow", [(b, h, stop) for h in (y, y + GRIP)], 32)
    if key == "exit":
        yield spar("exit.post", "enamel", [(a, h, 183) for h in (y, y + GRIP)], 30)
    # Folded toe board on the outer edge and a striped warning panel.
    yield bar(key + ".toe", "iron", (x, y + 60, 2510), 1275, 106, 15)
    yield bar(key + ".warning", "yellow", (x, y + 60, 2523), 640, 98, 10)
    if detail:
        for i in range(-3, 4):
            yield bar(key + f".stripe{i}", "iron", (x + i * 84, y + 60, 2532), 45, 105, 9, angle=28)


def ladder(hand, stow, detail):
    x = -hand * (END + 1280)
    yield bar("ladder.jaw", "iron", (x, 2224, OUTER), 107, 179, 860)
    for name, u, y, w, count in [
        ("sliding", x - hand * 292, 0 if stow else -1200, 550, 6),
        ("guide", x - hand * 185, 0, 708, 5),
    ]:
        for j in [-1, 1]:
            yield bar(f"ladder.{name}.side{j}", "yellow", (u, 2010 + y, OUTER + w * j / 2), 71, 1610, 48)
        for i in range(count):
            rung = spar(f"ladder.{name}.rung{i}", "zinc", [(0, 0, w * j / 2) for j in (-1, 1)], 21)
            yield rung.translated((u, 1340 + y + i * 240, OUTER))
    # Slotted guides retain the moving rails. The ladder slides outside the fixed rungs.
    for j in (-1, 1):
        yield bar(f"ladder.cage.edge{j}", "enamel", (x, 2630, OUTER + 437 * j), 62, 1695, 65)
        yield bar(f"ladder.cage.tie{j}", "yellow", (x, 3418, OUTER + 492 * j), 60, 70, 128)
        yield bar(f"ladder.guide.clip{j}", "enamel", (x - hand * 233, 1460, OUTER + j * 322), 227, 175, 138)
        yield bar(f"ladder.guide.tie{j}", "iron", (x - hand * 96, 2224, OUTER + j * 354), 217, 97, 83)
    angles = np.linspace(-pi / 2, pi / 2, (9, 13, 21)[detail])
    for i in range(4):
        h = 1810 + 547 * i
        bend = [(x - hand * (156 + 828 * cos(a)), h, OUTER + 437 * sin(a)) for a in angles]
        yield spar(
            f"ladder.hoop{i}",
            "yellow",
            [(x, h, OUTER - 437), *bend, (x, h, OUTER + 437)],
            27,
            start=(0, 1, 0),
        )
    for i, a in enumerate(np.linspace(-pi / 2, pi / 2, 7)):
        yield bar(
            f"ladder.rib{i}",
            "enamel",
            (x - hand * (156 + 828 * cos(a)), 2629, OUTER + 437 * sin(a)),
            32,
            1640,
            35,
        )


def casement(key, x, y, z, width, height, detail):
    """Steel lights sit in front of the backing and behind a projecting reveal."""
    yield bar(key + ".reveal", "iron", (x, y, z + 64), width - 18, height - 22, 130)
    yield bar(key + ".glass", "pane", (x, y, z + 132), width - 85, height - 65, 14)
    for s in [-1, 1]:
        yield bar(
            key + f".sill{s}", "sand", (x, y + s * (height + 105) / 2, z + 67), width + 188, 112, 266, 10
        )
        yield bar(key + f".frame{s}", "enamel", (x + s * (width - 33) / 2, y, z + 124), 54, height, 139)
    for i in range(-2, 3):
        yield bar(
            key + f".upright{i}", "enamel", (x + i * width / 6, y, z + 147), 64 if i == 0 else 27, height, 51
        )
    for j in [-1, 0, 1]:
        yield bar(key + f".sash{j}", "enamel", (x, y + j * height / 4, z + 154), width, 39, 62)
    if detail:
        for i in range(6):
            for j in range(4):
                if (i + 3 * j) % 5 == 2:
                    yield bar(
                        key + f".reflection{i}.{j}",
                        "glint",
                        (x + width * (i - 2.5) / 6, y + height * (j - 1.5) / 4, z + 144),
                        width / 6 - 36,
                        height / 4 - 42,
                        5,
                        1,
                    )
            yield bar(
                key + f".cap{i}",
                "lime",
                (x + width * (i - 2.5) / 6, y + height / 2 + 69, z + 178),
                width / 6 - 12,
                93,
                78,
            )
        # Small top-hung hoppers stand proud of the centre sash.
        for s in [-1, 1]:
            u = x + s * width / 4
            parts = [bar(key + f".hopper{s}", "glint", (0, -170, 0), width / 2 - 38, 350, 34)]
            for j in [-1, 0, 1]:
                parts.append(bar(key + f".bar{s}.{j}", "iron", (width * j / 6.75, -170, 22), 32, 376, 29))
            parts.append(bar(key + f".edge{s}", "edge", (0, -342, 16), width / 2 - 18, 30, 49))
            yield from Frame.turn("x", -21, (u, y + height / 2, z + 196)).carry(parts)


def door(key, x, y, wall, detail):
    z = wall.plane
    yield bar(key + ".portal", "iron", (x, y + 1108, z + 60), 1190, 2160, 151)
    yield bar(key + ".leaf", "signal", (x, y + 1083, z + 137), 1040, 2166, 38)
    yield bar(key + ".light", "pane", (x, y + 1571, z + 173), 728, 763, 27)
    yield bar(key + ".trim", "yellow", (x, y + 1571, z + 159), 788, 823, 21)
    yield bar(key + ".kick", "zinc", (x, y + 93, z + 163), 974, 141, 14)
    for side in [-1, 1]:
        yield bar(key + f".jamb{side}", "sand", (x + side * 575, y + 1095, z + 119), 110, 2190, 204)
    yield bar(key + ".head", "lime", (x, y + 2267, z + 90), 1370, 166, 329, 11)
    yield bar(key + ".lever", "zinc", (x, y + 1025, z + 252), 803, 78, 64, 12)
    if detail:
        for j in [-1, 1]:
            yield bar(key + f".handle{j}", "iron", (x + 375 * j, y + 1025, z + 202), 91, 141, 94)
            yield bar(key + f".sash{j}", "iron", (x + j * 124, y + 1570, z + 201), 35, 797, 27)
        for i in range(7):
            yield bar(key + f".slot{i}", "iron", (x, y + 285 + 58 * i, z + 169), 601, 31, 38)
        for i in range(3):
            yield spar(
                key + f".hinge{i}", "zinc", [(x - 511, y + 252 + 798 * i + u, z + 166) for u in (0, 133)], 28
            )
    yield bar(key + ".fixture", "iron", (x, y + 2360, z + 246), 508, 118, 221)
    yield bar(key + ".fixture.lens", "lamp", (x, y + 2340, z + 354), 396, 55, 38, 7)


def services(wall, top, detail):
    sign, z = wall.hand, wall.plane
    x = sign * 3550
    height = top + 3310
    yield spar(
        "duct.stack", "zinc", [(x, 150, z + 396), (x, height, z + 396)], 198, sides=(10, 18, 30)[detail]
    )
    yield spar("duct.rim", "iron", [(x, height - 46, z + 396), (x, height + 24, z + 396)], 260, sides=18)
    for j in [-1, 1]:
        yield bar(f"duct.hood{j}", "iron", (x + j * 154, height + 104, z + 396), 40, 204, 49)
    yield disk("duct.cap", "enamel", (x, height + 236, z + 396), -41, 41, 341, 19, "down", 24)
    for i in range(7):
        y = 428 + 1300 * i
        yield bar(f"duct.clip{i}", "iron", (x, y, z + 157), 244, 132, 276)
        yield disk(f"duct.band{i}", "enamel", (x, y, z + 396), -56, 56, 236, 6, "down", 18)
        if detail:
            for j in [-1, 1]:
                yield disk(f"duct.ridge{i}.{j}", "zinc", (x, y + j * 46, z + 396), -9, 9, 243, 2, "down", 18)
    for i in range(3):
        x = sign * (2800 + i * 105)
        line = [
            (x, 1420, z + 169),
            (x, top - 840 + i * 92, z + 169),
            (x - sign * 110, top - 704 + i * 92, z + 169),
            (x - sign * 698, top - 704 + i * 92, z + 169),
        ]
        yield spar(f"services.line{i}", "yellow" if i == 1 else "iron", line, 37, start=(0, 0, 1))
    yield bar("services.board", "iron", (sign * 2790, 954, z + 134), 666, 1066, 244)
    yield bar("services.cover", "enamel", (sign * 2790, 954, z + 266), 628, 1012, 26)
    yield disk("services.gauge", "iron", (sign * 2790, 1197, z), 280, 331, 131, 7, steps=16)
    yield disk("services.scale", "lime", (sign * 2790, 1197, z), 320, 338, 104, 3, steps=16)
    yield bar("services.pointer", "signal", (sign * 2790 + 21, 1220, z + 346), 18, 100, 14, angle=-39)
    for i in range(5):
        yield bar(f"services.lip{i}", "iron", (sign * 2790, 599 + 56 * i, z + 290), 374, 26, 33)
    # A projecting clock dial over the mezzanine.
    x, y = sign * 1885, top - 719
    yield bar("dial.plinth", "iron", (x, y, z + 93), 482, 685, 192)
    for i, (colour, r, front) in enumerate([("iron", 424, 224), ("yellow", 376, 268), ("iron", 357, 292)]):
        yield disk(f"dial.base{i}", colour, (x, y, z), front - 144, front, r, 11, steps=36)
    for i in range(12):
        angle = pi * i / 6
        yield bar(
            f"dial.index{i}",
            "lime",
            (x + 290 * sin(angle), y + 290 * cos(angle), z + 306),
            25,
            62,
            26,
            angle=-30 * i,
        )
    for i, (angle, length) in enumerate([(52, 256), (-68, 185)]):
        yield bar(
            f"dial.hand{i}",
            "yellow",
            (
                x - length * sin(angle * pi / 180) / 2,
                y + length * cos(angle * pi / 180) / 2,
                z + 319 + i * 22,
            ),
            42,
            length,
            20,
            angle=angle,
        )
    yield disk("dial.hub", "signal", (x, y, z), 354, 392, 62, 6, steps=12)


def facade(wall, runs, detail):
    z, s = wall.plane, wall.hand
    top = runs[-1][2][1]
    roof = top + 2660
    yield bar(
        "wall.back",
        "burnt" if wall == EXCHANGE and detail == 2 else wall.material,
        (0, (roof + 150) / 2, z - 263),
        8250,
        roof - 150,
        526,
        8,
    )
    yield bar("wall.socle", "slate", (0, 185, z + 68), 8260, 370, 186, 9)
    # The anchor plates bear on dedicated masonry courses under each landing.
    for name, x, y, side in platforms(runs, wall):
        yield bar(name + ".bed", "sand", (x, y - 691, z + 20), 1334, 1066, 90)
    if detail:
        # Running-bond accents and corner returns. Leave clear pockets around the beds.
        courses = list(platforms(runs, wall))
        for i in range(4, roof // 100 - 1):
            for j in range(28):
                hue = ((i * 17 + 131) * (j * 199 + 3) ^ i * 7 ^ j * 59) % 29
                if detail == 1 and hue > 4:
                    continue
                x, y = s * (-3700 + 268 * j + i % 2 * 134), i * 100 + 50
                if any(abs(x - u) < 801 and abs(y - h + 691) < 600 for _, u, h, _ in courses):
                    continue
                if (
                    abs(x - s * 30) < 980
                    and SILL + 400 < y < SILL + 2920
                    or abs(x - s * 290) < 1280
                    and top + 360 < y < top + 2100
                    or abs(x + s * 1240) < 1300
                    and y < 2000
                ):
                    continue
                finish = "burnt" if hue < 3 else "kiln" if hue < 7 else "brick"
                colour = finish if wall == EXCHANGE else wall.material
                yield bar(f"wall.brick{i}.{j}", colour, (x, y, z + 8), 260, 92, 24, 4)
    for j in [-1, 1]:
        x = j * 3960
        yield bar(f"wall.pier{j}", wall.material, (x, (roof + 112) / 2, z + 42), 362, roof - 144, 170)
        for i in range(0, roof - 270, 525):
            yield bar(f"wall.bond{j}.{i}", "sand", (x, i + 168, z + 114), 420, 228, 147, 8)
    for i, y in enumerate([SILL, top, roof]):
        yield bar(f"wall.band{i}", "sand", (0, y - 86, z + 54), 8510, 130, 140)
        yield bar(f"wall.coping{i}", "lime", (0, y - 24, z + 62), 8520, 54, 158)
    yield bar("wall.roof", "iron", (0, roof + 74, z - 159), 8580, 150, 928, 16)
    for j in range(-17, 18):
        yield bar(f"wall.dentil{j}", "sand", (j * 235, roof - 172, z + 115), 128, 214, 188)
    for i, (x, y) in enumerate([(-s * 2040, SILL), (runs[-1][2][0] - s * 640, top)]):
        yield from door(f"portal{i}", x, y, wall, detail)
    yield from casement("middle", s * 30, SILL + 1680, z, 2180, 2560, detail)
    yield from casement("top", s * 290, top + 1250, z, 2710, 1920, detail)
    yield from casement("east", s * 2345, top + 1250, z, 928, 1920, detail)
    yield from casement("alley", s * 1380, 1300, z, 1650, 1360, detail)
    # A corrugated loading door on the street.
    yield bar("dock.frame", "iron", (-s * 1240, 1028, z + 121), 2840, 1984, 316)
    for i in range(18 if detail else 6):
        h = 103 if detail else 309
        yield bar(f"dock.slats{i}", "enamel", (-s * 1240, 85 + i * h + h / 2, z + 302), 2470, h - 6, 72)
    # Cast plate on the uninterrupted corner strip.
    u, h = -s * 3320, SILL + 1150
    yield bar("number.frame", "yellow", (u, h, z + 65), 763, 1026, 112, 20)
    yield bar("number.blue", "enamel", (u, h, z + 129), 706, 970, 20)
    for i, (a, b, width, height) in enumerate(
        [
            (-172, 0, 69, 560),
            (-242, 217, 65, 100),
            (135, 248, 244, 72),
            (220, 126, 68, 158),
            (135, 0, 244, 72),
            (50, -125, 68, 156),
            (135, -248, 244, 72),
            (0, -372, 534, 18),
            (0, 372, 534, 18),
        ]
    ):
        yield bar(f"number.stroke{i}", "lime", (u + a, h + b, z + 154), width, height, 31)
    yield from services(wall, top, detail)


def walk(runs, wall):
    """Foot samples on the centre strip, ordered by ascent."""
    for key, a, b in runs:
        if key == "pause":
            yield "return.rest", ((a[0] + b[0]) // 2, a[1], INNER)
            continue
        n = (b[1] - a[1]) // wall.rise
        dx = (b[0] - a[0]) // n
        for j in range(n):
            i = j + (5 if key == "last" else 0)
            label = ("first" if key == "first" else "return") + f".step{i}"
            yield label, (a[0] + (2 * j + 1) * dx // 2, a[1] + (j + 1) * wall.rise, a[2])


def inspect(model, record, wall, runs, detail, module):
    parts = dict(geometry(model, record))
    joints = Joints(parts, record["level"])
    if not module:
        for name, x, y, _ in platforms(runs, wall):
            for i in [-1, 1]:
                u = x + i * 536
                for h in (-409, -973):
                    joints.require_gap(
                        name + ".bed",
                        name + f".shoe{i}",
                        (u, y + h, wall.plane - 84),
                        (u, y + h, 281),
                        target=0,
                        tolerance=0.1,
                        label="wall gap",
                        remedy="Seat both heels on the masonry.",
                    )

    # The centroid of each flat stock cap must reach the declared rail join.
    n = (6, 8, 12)[detail] - 2
    for key, a, b in runs:
        for hand, face in [(-1, "inner"), (1, "outer")]:
            name = key + "." + face + ".cap"
            strip = parts[name]
            for end, (x, y, z) in zip([strip[-2 * n : -n], strip[-n:]], (a, b), strict=True):
                centre = np.unique(end.reshape(-1, 3), axis=0).mean(axis=0)
                target = (x, y + GRIP, z + hand * (SPAN / 2 + 22))
                gap = np.linalg.norm(centre - target)
                if gap > 0.1:
                    raise ValueError(f"{name} rail gap {gap:.1f} mm. Extend the cap to {target}.")

    scene = tree(np.concatenate(list(parts.values())))
    samples = list(walk(runs, wall))
    if not module:
        for name, x, y, _ in platforms(runs, wall):
            for z in (INNER, 1330, OUTER):
                samples.append((name, (x, y + 8, z)))
    for name, (x, y, z) in samples:
        floor = scene.ray_cast((x, y + 30, z), (0, -1, 0), 60)[0]
        if floor is None or abs(floor.y - y) > 0.1:
            raise ValueError(f"{name} misses the walking line. Restore the bearing strip at {y} mm.")
        hit, _, _, _ = scene.ray_cast((x, y + 5, z), (0, 1, 0), 2045)
        if hit is not None:
            raise ValueError(f"{name} headroom {hit.y - y:.1f} mm. Raise the service over the run.")
    print(record["level"], len(samples), "foot and overhead samples")


def review(geo, pieces, record):
    """Drive the host review from delivered mounts. Convert to right, front, up."""
    marks = {k: v["at_mm"] for k, v in record["mounts"].items()}
    rise = (marks["head"][1] - marks["foot"][1]) // COUNT

    def point(k):
        x, y, z = marks[k]
        return -x, -z, y + (2 if k in ("porch", "turn", "exit") else 10)

    route = [point("foot"), point("head")]
    if "turn" in marks:
        # Stop beside the closed doors. Test the turn across the two grates.
        left, _, floor = point("porch")
        right, _, middle = point("turn")
        end, _, top = point("exit")
        hand = 1 if right < 0 else -1
        route.insert(0, (left, -OUTER, floor))
        route.extend([(right, -OUTER, middle), (right, -INNER, middle), (route[-1][0], -INNER, middle)])
        if "rest" in marks:
            x, z, y = point("rest")
            route.extend([(x - hand * BREAK // 2, z, y), (x + hand * BREAK // 2, z, y)])
        route.extend([(end - hand * 640, -INNER, top), (end, -INNER, top)])

    # Clip only candidates for each straight segment. The centre strip
    # bridges the holes between bars. The stair profile may rise into a
    # sloped envelope by one riser, so keep the treads as support only.
    boxes = {k: (v.min(axis=(0, 1)), v.max(axis=(0, 1))) for k, v in pieces.items()}
    for a, b in pairwise(route):
        body = geo.Envelope(260, 2050, 1450, rise if a[2] != b[2] else 12)
        bounds = np.array([a, b])[:, [0, 2, 1]] * [-1, 1, -1]
        low = bounds.min(0) - [260, rise, 260]
        high = bounds.max(0) + [260, body.height_mm, 260]
        parts, support = [], []
        for name, (lo, hi) in boxes.items():
            if (lo > high).any() or (hi < low).any():
                continue
            is_floor = name.endswith((".spine", ".cross"))
            if not is_floor and name.startswith(("first.step", "return.step")):
                continue
            if not is_floor and hi[1] < min(a[2], b[2]):
                continue
            mm = integer_mm(name, pieces[name][:, :, [0, 2, 1]] * [-1, -1, 1])
            triangles = tuple(tuple(map(tuple, tri)) for tri in mm.tolist())
            if is_floor:
                support.append(geo.Support(name, triangles))
            else:
                parts.append(geo.Part(name, triangles))
        hit = geo.clearance([a, b], body, parts, support)
        if hit:
            raise ValueError(
                f"{record['level']} {hit.part} {hit.reason} at {hit.at_mm}, {hit.deficit_mm} mm. "
                "Restore the walking strip or move the obstruction."
            )
    print(record["level"], len(route) - 1, "clear segments")


def draw(args):
    wall = FOUNDRY if args.swap else WORKS if args.works else EXCHANGE
    runs = route(wall, args.edit)
    if args.flight:
        runs = runs[:1]
    mounts = {"foot": runs[0][1], "head": runs[0][2]}
    copies = {}
    for level, detail in [("close", 2), ("play", 1), ("far", 0)]:
        parts = list(flight(wall, runs, detail, args.short))
        if not args.flight:
            parts.extend(facade(wall, runs, detail))
            parts.extend(ladder(wall.hand, args.stow, detail))
            for key, x, y, side in platforms(runs, wall):
                parts.extend(landing(key, x, y, side, wall, detail, args.loose))
                mounts["porch" if key == "start" else key] = (x, y + 8, 1330)
            if args.edit:
                mounts["rest"] = (-wall.hand * BREAK // 2, SILL + COUNT * wall.rise * 3 // 2, INNER)
        if args.low:
            parts.append(
                bar("low.duct", "iron", (140 * wall.hand, SILL + 6 * wall.rise + 1920, 1190), 207, 120, 2340)
            )
        model, record = encode(parts, mounts, level, palette=PAINT)
        inspect(model, record, wall, runs, detail, args.flight)
        print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles")
        copies[level] = (model, record)
    write_pack(args.folder, "flight" if args.flight else "escape", copies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    skins = parser.add_mutually_exclusive_group()
    skins.add_argument("--swap", action="store_true", help="higher concrete foundry, deeper setback")
    skins.add_argument("--works", action="store_true", help="reverse the approach on the slate works")
    parser.add_argument("--edit", action="store_true", help="insert a rest in the return run")
    parser.add_argument("--stow", action="store_true", help="retract the ladder")
    parser.add_argument("--flight", action="store_true", help="export the independent first flight")
    parser.add_argument("--loose", action="store_true", help="pull one shoe away from the wall")
    parser.add_argument("--short", action="store_true", help="cut the rail short")
    parser.add_argument("--low", action="store_true", help="obstruct the sixth tread")
    parser.add_argument("--review", action="store_true", help="inspect an existing export with libvia")
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    args = parser.parse_args(argv)
    if args.review:
        import via
        from changes import load

        for level in ("close", "play", "far"):
            record = load(args.folder, level)
            data = (args.folder / (level + ".glb")).read_bytes()
            review(via.library("review.geometry"), dict(geometry(data, record)), record)
        sys.exit(0)
    if args.flight and (args.loose or args.stow or args.edit):
        parser.error("A loose flight has no landing brackets, ladder or return run.")
    draw(args)
