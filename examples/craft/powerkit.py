"""Kiln 24. An open service case and two tools with one sliding battery.
Lengths in mm. Each tool starts at its battery seat and points along X.
"""

import argparse
import sys
from dataclasses import dataclass, replace
from math import cos, pi, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import Frame, disk, grid, plate, rect, roundpath, turn

PAINT = {
    "shell": ("F35416", 0.16, 0.34, None),
    "hot": ("FF9524", 0.12, 0.30, None),
    "grip": ("1B2430", 0.04, 0.59, None),
    "tread": ("414C5C", 0.12, 0.54, None),
    "trim": ("11161F", 0.23, 0.39, None),
    "steel": ("ADBDD1", 0.84, 0.29, "turned"),
    "stove": ("4C5767", 0.67, 0.31, "turned"),
    "indicator": ("AFFC47", 0.09, 0.18, None),
    "white": ("F5F5E8", 0.16, 0.31, None),
    "foam": ("79828D", 0.03, 0.81, None),
    "trunk": ("1F394D", 0.13, 0.38, None),
}
HAMMER = (-164, 67, 0)
IMPACT = (-162, -215, 0)
CHARGER = (157, -156, 0)
STANDARD = 48
PAD = 6


@dataclass(frozen=True)
class Copy:
    sides: int
    roll: int
    fine: bool
    coarse: bool = False


LEVELS = {
    "close": Copy(48, 3, True),
    "play": Copy(24, 1, False),
    "far": Copy(12, 1, False, True),
}


def panel(name, finish, xy, lo, hi, b=1, radius=0, holes=()):
    path = roundpath(xy, radius, 3) if radius else xy
    return plate(name, finish, path, lo, hi, b, holes=holes, steps=1)


def bolt(name, x, y, z, radius=3):
    yield disk(name, "stove", (x, y, z), -1, 1, radius, steps=12)
    yield disk(name + ".key", "trim", (x, y, z), 0.9, 1.1, radius * 0.58, steps=6)


def mark(name, x, y, z, scale=1):
    """Three slashes cast into each mould."""
    for i in range(3):
        outline = [
            (x + (a + i * 7) * scale, y + b * scale) for a, b in [(-11, -7), (-7, -7), (0, 7), (-4, 7)]
        ]
        yield panel(name + str(i), "white" if i else "hot", outline, z, z + 1, 0.14)


def socket(copy):
    # Two runners bearing on the battery deck. The key slides between them.
    yield plate("shoe", "shell", rect(0, 0, 102, 13, 5), -31, 31, 3, pos=(0, 13.5, 0), steps=copy.roll)
    for i, z in enumerate((-30, 17.5)):
        yield panel(f"runner{i}", "trim", rect(0, 4, 92, 8), z, z + 12.5, 1)
    if not copy.coarse:
        yield panel("sole", "grip", rect(0, 14, 82, 7, 3), 30, 32, 0.6)
        yield panel("lamp", "white", rect(47, 15, 8, 6, 2), -9, 9, 1)
        if copy.fine:
            for i in range(5):
                yield panel(f"sole.rib{i}", "tread", rect(-32 + i * 5, 14, 2, 4), 32, 33, 0.3)


def cell(copy, depth, jam=False):
    yield panel("deck", "tread", rect(0, -4, 105, 8), -32, 32, 2)
    yield panel("key", "ink", rect(0, 3, 83, 6), -17, 17, 0.8).translated((0, 0, 2 if jam else 0))
    contour = [(-57, -10), (-50, -6), (45, -6), (57, -15), (57, 6 - depth), (-57, 6 - depth)]
    yield plate("body", "grip", roundpath(contour, 5, 3), -35, 35, 2, steps=copy.roll)
    yield panel("bumper", "trim", rect(0, 4, 114, 8, 3), -36, 36, 2).translated((0, -depth, 0))
    yield panel("catch", "shell", rect(54, -13, 11, 16, 4), -21, 21, 2)
    for hand in (-1, 1):
        yield panel("skid" + str(hand), "tread", rect(hand * 48, 8, 15, 12, 3), -37, 37, 2).translated(
            (0, -depth, 0)
        )
    yield panel("tab", "shell", [(-39, -13), (15, -13), (3, -32), (-39, -32)], 34, 36, 0.5)
    yield from mark("slash", -19, -22, 36, 0.84)
    if not copy.coarse:
        for i in range(4):
            yield panel(
                "gauge" + str(i), "indicator" if i < 3 else "tread", rect(19 + 6 * i, -21, 4, 8), 35, 36, 0.3
            )
        for i in range(4):
            yield panel(f"vent{i}", "trim", rect(-46, -14 - 4 * i, 11, 2), 35, 35.9, 0.3)
    if depth > STANDARD:
        yield panel("extra", "shell", rect(0, -46, 109, 5), -36, 36, 1)
        for i in range(4 if copy.coarse else 10):
            yield panel(
                "rib" + str(i), "tread", rect(-36 + i * (24 if copy.coarse else 8), -54, 4, 10), 34, 37, 0.8
            )


def handle(copy):
    outline = [
        (-49, 133),
        (-42, 103),
        (-29, 41),
        (-44, 16),
        (43, 16),
        (15, 34),
        (-1, 97),
        (11, 120),
        (12, 140),
    ]
    yield plate("grip", "shell", roundpath(outline, 13), -25, 25, 1, steps=copy.roll)
    rubber = [(-47, 113), (-42, 86), (-29, 36), (-37, 24), (-14, 24), (-3, 43), (-17, 91), (-9, 107)]
    yield plate("palm", "grip", roundpath(rubber, 7), -27, 27, 1.6, steps=copy.roll)
    yield panel("trigger", "trim", [(-7, 91), (13, 87), (21, 115), (-13, 118)], -16, 16, 1.5, 6)
    yield panel("reverse", "grip", rect(-11, 115, 27, 11, 4), -28, 28, 2)
    yield panel("tongue", "hot", rect(-11, 115, 15, 5, 2), 28, 29, 0.3)
    if not copy.coarse:
        for i in range(7):
            x, y = -18 - i * 2, 40 + i * 8
            yield panel("grip.line" + str(i), "tread", rect(0, 0, 16, 2.6), 26.6, 28, 0.4).translated(
                (x, y, 0)
            )
        yield panel("toe", "grip", [(-30, 17), (28, 17), (17, 30), (-17, 30)], 24, 27, 1)
        if copy.fine:
            for i in (-1, 1):
                yield from bolt(f"toe{i}", i * 13, 23, 27)


def housing(copy, hammer):
    """Deep shoulder bevel, a soft end cap, and punched slots over an inner liner."""
    left, right, h = (-82, 60, 42) if hammer else (-72, 23, 35)
    outline = [
        (left, -19),
        (left + 14, -h),
        (right - 29, -h),
        (right, -h + 10),
        (right, h - 9),
        (right - 18, h),
        (left + 24, h),
        (left, h - 18),
    ]
    yield plate("motor", "shell", roundpath(outline, 18), -36, 36, 8, steps=copy.roll)
    cap = [
        (left - 5, -14),
        (left + 7, -h + 9),
        (left + 21, -h + 5),
        (left + 11, 15),
        (left + 26, h - 3),
        (left + 12, h - 4),
        (left - 5, 21),
    ]
    yield panel("heel", "grip", cap, -37, 37, 0.9, 5)
    roof = rect(left + 42, h, 36, 7, 3)
    yield panel("shield", "grip", roof, -19, 19, 1.5)
    # Recessed switch pod in front of the motor shell.
    end = 37 if hammer else 13
    face = [(-63, -17), (-48, -26), (end - 15, -26), (end, -8), (end, 19), (-46, 26), (-65, 15)]
    yield panel("liner", "trim", face, 32, 37, 1, 6)
    cuts = [rect(-53 + 5 * i, -11 + 6 * i, 14, 3.4, 1.5) for i in range(5)]
    yield panel("cheek", "tread", face, 37, 40, 0.65, 6, [] if copy.coarse else cuts)
    shield = [(-29, -21), (end - 16, -21), (end - 4, -6), (end - 4, 15), (-12, 16)]
    yield panel("inlay", "grip", shield, 39, 41, 0.6, 4)
    yield from mark("badge", 2 if hammer else -9, 0, 41, 1.37 if hammer else 0.86)
    if not copy.coarse:
        for i in range(3):
            yield panel(f"gill{i}", "trim", rect(left + 7, -10 + i * 8, 10, 3), 37, 38, 0.35)
        if copy.fine:
            for i, (a, b) in enumerate([(-59, 9), (end - 7, 13), (-34, -18)]):
                yield from bolt("head" + str(i), a, b, 40, 2.5)
    if hammer:
        yield disk("dial", "trim", (48, -8, 0), 29, 41, 17, steps=copy.sides)
        yield disk("dial.wheel", "hot", (48, -8, 0), 41, 45, 13, steps=copy.sides)
        yield panel("dial.tab", "grip", rect(0, 0, 7, 27, 3), 44, 50, 1).translated((48, -8, 0))
        yield panel("dial.arrow", "white", [(47, 0), (49, 0), (48, 4)], 50, 50.6, 0.1)
        if copy.fine:
            for i in range(7):
                angle = i * pi / 6
                yield disk(
                    f"dial.click{i}",
                    "white",
                    (48 + 16 * cos(angle), -8 + 16 * sin(angle), 0),
                    41,
                    41.5,
                    0.75,
                    steps=8,
                )


def flutes(key, copy, x, length, radius, count):
    """Axial ribs on a turned sleeve."""
    if copy.coarse:
        return
    for i in range(count if copy.fine else count // 2):
        angle = 360 * i / (count if copy.fine else count // 2)
        rib = panel(f"{key}{i}", "tread", rect(x, 0, length, 2.1), radius - 1, radius + 1, 0.45)
        yield from Frame.turn("x", angle).carry([rib])


def barrel(copy):
    yield turn(
        "gear",
        "steel",
        (0, 0, 0),
        [(49, 0), (49, 30), (51, 34), (64, 34), (66, 35), (86, 35), (95, 29), (111, 29), (114, 26), (114, 0)],
        "x",
        copy.sides,
    )
    yield turn(
        "collar",
        "grip",
        (0, 0, 0),
        [(108, 0), (108, 32), (114, 35), (125, 35), (127, 32), (128, 27), (154, 24), (157, 23), (157, 0)],
        "x",
        copy.sides,
    )
    yield disk("band", "hot", (0, 0, 0), 130, 136, 28, 1, "x", copy.sides)
    yield disk("lock", "stove", (0, 0, 0), 145, 152, 27, 1.2, "x", copy.sides)
    yield from flutes("chill", copy, 77, 16, 35, 22)
    if not copy.coarse:
        for i, x in enumerate((69, 86, 98, 103)):
            yield disk(f"ring{i}", "stove", (0, 0, 0), x, x + 2, 36 if x < 90 else 30, 0.5, "x", copy.sides)
    yield disk("socket", "shell", (118, 0, 0), 28, 54, 19, 2, "down", copy.sides)
    grip = [
        (51, 0),
        (51, 24),
        (55, 25),
        (58, 22),
        (62, 17),
        (124, 15),
        (130, 18),
        (136, 18),
        (141, 14),
        (141, 0),
    ]
    yield turn("steady", "grip", (118, 0, 0), grip, "down", copy.sides, smooth=True)
    yield disk("stop", "shell", (118, 0, 0), 133, 137, 18.5, 1, "down", copy.sides)
    if not copy.coarse:
        for i in range(9):
            yield disk(
                "steady.rib" + str(i),
                "tread",
                (118, 0, 0),
                66 + i * 7,
                69 + i * 7,
                18 - i * 0.24,
                1,
                "down",
                copy.sides // 2,
            )
        yield disk("clamp", "steel", (118, -42, 0), 15, 22, 7, 0.8, steps=6)


def nose(copy, paddle):
    """Both replacement heads start on the same shoulder."""
    yield disk("land", "steel", (0, 0, 0), 157, 163, 22, 0.7, "x", copy.sides)
    if paddle:
        yield turn(
            "jaw",
            "stove",
            (0, 0, 0),
            [(163, 0), (163, 25), (166, 28), (198, 28), (209, 23), (225, 17), (227, 15), (227, 0)],
            "x",
            copy.sides,
        )
        yield disk("rack", "steel", (0, 0, 0), 189, 205, 29, 1, "x", copy.sides)
        yield from flutes("tooth", copy, 197, 13, 29, 32)
        for i in range(3):
            tooth = panel("tang" + str(i), "steel", [(219, -3), (234, -3), (238, 3), (219, 3)], 5, 10)
            yield from Frame.turn("x", 120 * i).carry([tooth])
        yield disk("shank", "steel", (0, 0, 0), 227, 277, 6, 0.6, "x", 6)
        path = [
            (266, -6),
            (276, -20),
            (314, -20),
            (320, -16),
            (309, -11),
            (312, -5),
            (328, 0),
            (312, 5),
            (309, 11),
            (320, 16),
            (314, 20),
            (276, 20),
            (266, 6),
        ]
        hole = [] if copy.coarse else [rect(290, 0, 12, 8, 3)]
        yield panel("paddle", "honey", path, -3, 3, 0.5, 0, hole)
        for i in (-1, 1):
            yield panel("lip" + str(i), "steel", [(309, i * 11), (312, i * 6), (318, i * 15)], 3, 4, 0.2)
    else:
        yield turn(
            "sleeve",
            "grip",
            (0, 0, 0),
            [(163, 0), (163, 23), (166, 25), (189, 25), (193, 21), (193, 17), (202, 17), (204, 14), (204, 0)],
            "x",
            copy.sides,
        )
        yield from flutes("rib", copy, 177, 18, 25, 24)
        yield disk("cuff", "shell", (0, 0, 0), 192, 197, 21, 1, "x", copy.sides)
        yield disk("bit", "steel", (0, 0, 0), 204, 277, 5, 0.5, "x", copy.sides // 2)
        if not copy.coarse:
            # Fold the flutes over an unbroken core. Each crest meets it on both sides.
            for j in (0, 1):
                run = []
                steps = 84 if copy.fine else 42
                for i in range(steps + 1):
                    t = i / steps
                    a = (j + 6 * t) * pi
                    run.append(
                        [
                            (216 + 55 * t + dx, r * cos(a), r * sin(a))
                            for dx, r in [(-3, 4.5), (-1, 7), (1, 7), (3, 4.5)]
                        ]
                    )
                yield grid(f"spiral{j}", "stove", run, row_first=True)
        yield panel("tip", "steel", [(272, -5), (277, -8), (281, 0), (277, 8), (272, 5)], -3, 3, 0.6)


def anvil(copy):
    profile = [
        (14, 0),
        (14, 30),
        (20, 33),
        (36, 33),
        (43, 30),
        (50, 27),
        (55, 23),
        (64, 23),
        (68, 20),
        (68, 0),
    ]
    yield turn("case", "steel", (0, 0, 0), profile, "x", copy.sides)
    yield disk("rim", "trim", (0, 0, 0), 21, 27, 35, 1.4, "x", copy.sides)
    yield disk("clutch", "grip", (0, 0, 0), 66, 87, 20, 2, "x", copy.sides)
    yield from flutes("clutch.knurl", copy, 76, 15, 20, 20)
    yield disk("release", "hot", (0, 0, 0), 86, 91, 17, 1, "x", copy.sides)
    yield disk("hex", "steel", (0, 0, 0), 91, 126, 7, 0.8, "x", 6)
    yield turn("tip", "stove", (0, 0, 0), [(123, 0), (123, 5), (133, 5), (143, 2), (143, 0)], "x", 6)
    if not copy.coarse:
        for i in range(6):
            screw = disk("screw" + str(i), "stove", (0, 27, 0), 40, 45, 4, 0.5, "x", 6)
            yield from Frame.turn("x", 60 * i).carry([screw])


def named(prefix, parts):
    for part in parts:
        yield replace(part, name=prefix + part.name)


def tool(copy, hammer, depth, paddle, jam=False):
    yield from socket(copy)
    yield from named("cell.", cell(copy, depth, jam))
    yield from handle(copy)
    axis = Frame(at=(0, 158 if hammer else 141, 0))
    yield from axis.carry(housing(copy, hammer))
    if hammer:
        yield from axis.carry(barrel(copy))
        yield from axis.carry(named("nose.", nose(copy, paddle)))
    else:
        yield from axis.carry(named("anvil.", anvil(copy)))


def charger(copy):
    yield panel("base", "grip", rect(0, 24, 174, 193, 20), -44, -40, 1)
    yield panel("plinth", "tread", rect(0, 24, 173, 186, 18), -40, -38, 0.6)
    yield panel("control", "shell", rect(0, 69, 163, 98, 12), -38, 26, 5)
    yield panel("window", "trim", rect(0, 71, 141, 68, 10), 25, 30, 1.5)
    yield panel("display", "ink", rect(-31, 73, 52, 36, 6), 29, 32, 1)
    for i in range(4):
        yield panel(
            f"status{i}", "indicator" if i < 3 else "grip", rect(-47 + 10 * i, 73, 7, 18), 32, 33, 0.35
        )
    yield from mark("logo", 36, 73, 30, 1.68)
    if not copy.coarse:
        for hand in (-1, 1):
            yield panel(f"guard{hand}", "tread", rect(hand * 71, -28, 19, 66, 5), -38, -4, 2)
            for i in range(4):
                yield panel(f"cool{hand}.{i}", "trim", rect(hand * 71, -18 - i * 10, 15, 5), -4, -2, 0.6)
    yield from socket(copy)
    yield from named("cell.", cell(copy, STANDARD))


def pocket(at, boundary):
    x, y, _ = at
    return roundpath([(x + u, y + v) for u, v in boundary], 6, 3)


def well(depth, paddle):
    # Cut the shell by the insertion silhouette. The base pad and the
    # removable nose have separate allowances and do not move the seat.
    foot = -depth - PAD
    back = [
        (-64, foot),
        (-64, 27),
        (-41, 49),
        (-50, 107),
        (-90, 129),
        (-95, 183),
        (-65, 208),
        (63, 208),
        (102, 196),
        (151, 196),
    ]
    if paddle:
        bit = [
            (203, 196),
            (241, 182),
            (241, 172),
            (258, 172),
            (275, 188),
            (337, 188),
            (337, 128),
            (275, 128),
            (258, 144),
            (241, 144),
            (241, 134),
            (203, 120),
        ]
    else:
        bit = [(196, 190), (214, 172), (290, 172), (290, 144), (214, 144), (196, 126)]
    front = [(153, 120), (150, 10), (86, 10), (86, 113), (29, 113), (8, 80), (27, 43), (64, 24), (64, foot)]
    return pocket(HAMMER, back + bit + front)


def case(copy, depth, paddle, pinch):
    h = STANDARD if pinch else depth
    driver = pocket(
        IMPACT,
        [
            (-64, -54),
            (-64, 27),
            (-41, 46),
            (-52, 97),
            (-85, 110),
            (-85, 165),
            (-55, 185),
            (45, 185),
            (70, 173),
            (101, 166),
            (106, 155),
            (151, 155),
            (151, 127),
            (106, 127),
            (96, 116),
            (72, 109),
            (55, 97),
            (24, 97),
            (9, 83),
            (27, 40),
            (64, 25),
            (64, -54),
        ],
    )
    recesses = [
        well(h, paddle and not pinch),
        driver,
        rect(157, -132, 190, 210, 23),
        rect(138, 85, 245, 123, 13),
        rect(225, 221, 83, 100, 12),
        rect(22, -146, 46, 220, 12),
    ]
    lining = rect(0, 0, 555, 565, 18)
    yield panel("back", "trunk", rect(0, 0, 602, 608, 33), -54, -44, 4)
    yield panel("rim", "trunk", rect(0, 0, 601, 607, 30), -44, -4, 3, holes=[lining])
    yield panel("tray", "foam", lining, -44, -10, 2, holes=recesses)
    for k, at, rise in [("hammer", HAMMER, 158), ("impact", IMPACT, 141)]:
        x, y, _ = at
        yield panel(k + ".head", "grip", rect(x - 15, y + rise, 36, 28), -44, -36)
        yield panel(k + ".rest", "grip", rect(x, y - 24, 60, 20), -44, -35)
    yield panel("lip", "grip", rect(0, 0, 597, 603, 31), -4, 0, 1, holes=[rect(0, 0, 575, 581, 22)])
    yield panel("handle", "trim", rect(0, -313, 212, 96, 27), -50, -10, 6, holes=[rect(0, -320, 162, 47, 10)])
    yield panel("strap", "grip", rect(0, -352, 145, 22, 8), -52, -8, 4)
    if not copy.coarse:
        for j in range(8):
            yield panel(f"handle.rib{j}", "tread", rect(17 * j - 59, -352, 6, 18), -8, -6, 0.6)
    for hand in (-1, 1):
        x = hand * 186
        heading = str(hand)
        yield disk(heading + "hinge", "trim", (x, 305, -30), -55, 55, 12, 3, "x", copy.sides)
        yield panel(heading + "clasp", "trim", rect(x, -300, 77, 39, 7), -48, 4, 4)
        yield panel(heading + "lever", "shell", rect(x, -307, 66, 28, 6), 2, 10, 2)
        yield disk(heading + "pin", "stove", (x, -291, 7), -39, 39, 5, 1, "x", copy.sides // 2)
        if not copy.coarse:
            for i in range(4):
                yield panel(heading + f"rib{i}", "hot", rect(x - 21 + 14 * i, -309, 6, 13), 10, 12, 0.7)
            for i in range(5):
                yield disk(
                    heading + f"lock{i}",
                    "steel" if i % 2 else "trunk",
                    (x, 305, -30),
                    -50 + 21 * i,
                    -34 + 21 * i,
                    12.8,
                    1.5,
                    "x",
                    copy.sides // 2,
                )
        for sign in (-1, 1):
            key = heading + "." + str(sign)
            yield panel(key + "heel", "grip", rect(hand * 283, sign * 268, 50, 78, 15), -53, 3, 4)
            if copy.fine:
                yield from bolt(key + "fix", hand * 283, sign * 279, 3, 5)
        if copy.fine:
            for i in range(5):
                yield from bolt(heading + f"bolt{i}", hand * 288, -200 + i * 100, 0, 4)


def inserts(copy):
    # Six stepped sockets on spring pegs. The long steel extension has its own recess.
    yield panel("block", "grip", rect(138, 85, 234, 110, 10), -44, -26, 3)
    for i in range(6):
        r = 10 + 1.6 * i
        x = 42 + 37 * i
        origin = (x, 75, 0)
        yield turn(
            f"nut{i}",
            "steel",
            origin,
            [
                (-48, 0),
                (-48, 9),
                (-46, 10),
                (-27, 10),
                (-21, r),
                (24, r),
                (26, r - 2),
                (26, r - 4),
                (19, r - 4),
                (19, 0),
            ],
            "down",
            copy.sides // 2,
        )
        yield disk(f"seat{i}", "trim", origin, 19, 27, r - 4, 1, "down", 6)
        yield disk(f"collar{i}", "shell", origin, -17, -9, r + 0.5, 1, "down", copy.sides // 2)
        yield disk(f"foot{i}", "stove", origin, 26, 36, 7, 1, "down", 6)
        if not copy.coarse:
            for j in range(i + 1):
                yield panel(f"size{i}.{j}", "white", rect(x + 4 * j - 2 * i, 14, 2, 7), -10, -9, 0.24)
        yield panel(f"peg{i}", "tread", rect(x, 80, 15, 54), -26, -7)
    for i in (-1, 1):
        yield panel("clamp" + str(i), "grip", rect(22, -134 + i * 56, 34, 19, 5), -44, -6, 2)
    yield panel("bed", "grip", rect(225, 221, 76, 93, 11), -44, -6, 2)
    yield disk("extension", "steel", (22, -144, 0), -91, 91, 8, 1, "down", 6)
    yield disk("join", "stove", (22, -144, 0), 42, 98, 14, 2, "down", copy.sides // 2)
    for i in (-1, 1):
        yield disk("chisel" + str(i), "steel", (225 + i * 18, 220, 0), -43, 40, 8, 1, "down", 6)
        yield panel("point" + str(i), "stove", rect(225 + i * 18, 190, 22, 18), -4, 6, 1.5)
    yield panel("keeper", "shell", rect(225, 236, 99, 13, 4), 8, 13, 1.5)


def check(model, data, depth, kit):
    faces = dict(geometry(model, data))
    readings = []

    def check_gap(first, second, start, end, expected, label, action):
        hit = probe(tree(faces[first]), tree(faces[second]), start, end)
        if hit is None or abs(hit.gap - expected) > 0.01:
            gap = "unknown" if hit is None else f"{hit.gap:.2f} mm"
            raise ValueError(f"{first} {label} {gap}. {action}")
        readings.append(hit.gap)

    for name in ["hammer", "impact", "charger"] if kit else [""]:
        key = name + "." if name else ""
        x, y, z = data["mounts"][key.replace(".", "_") + "cell"]["at_mm"]
        for i, hand in enumerate((-1, 1)):
            runner = key + f"runner{i}"
            for offset in (-23, 23):
                check_gap(
                    key + "cell.key",
                    runner,
                    (x + offset, y + 3, z),
                    (x + offset, y + 3, z + hand * 25),
                    0.5,
                    "rail clearance",
                    "Centre the key with 0.5 mm on each side.",
                )
                station = (x + offset, y, z + hand * 23)
                check_gap(
                    key + "cell.deck",
                    runner,
                    (station[0], y - 3, station[2]),
                    (station[0], y + 4, station[2]),
                    0,
                    "bearing gap",
                    "Seat both runners on the battery deck.",
                )
    # The two chucks share the same axial seat, also in the standalone hammer.
    prefix = "hammer." if kit else ""
    if prefix + "collar" in faces:
        x, y, z = HAMMER if kit else (0, 0, 0)
        for v in (-12, 12):
            check_gap(
                prefix + "collar",
                prefix + "nose.land",
                (x + 153, y + 158 + v, z),
                (x + 160, y + 158 + v, z),
                0,
                "chuck gap",
                "Seat the replacement at the shoulder.",
            )
    if kit:
        x, y, _ = HAMMER
        for dx in (-33, 33):
            check_gap(
                "case.tray",
                "hammer.cell.bumper",
                (x + dx, y - depth - 35, -22),
                (x + dx, y - depth + 30, -22),
                PAD,
                "pad gap",
                f"Recut to leave {PAD} mm below the hammer battery.",
            )
        for tool_name, (x, y, _), rise in [("hammer", HAMMER, 158), ("impact", IMPACT, 141)]:
            for pad, part, u, v in [("head", "motor", x - 15, y + rise), ("rest", "cell.body", x, y - 24)]:
                check_gap(
                    "case." + tool_name + "." + pad,
                    tool_name + "." + part,
                    (u, v, -40),
                    (u, v, -31),
                    0,
                    "support gap",
                    "Refit the pad under the tool.",
                )
        wall = tree(faces["case.tray"])
        for key, points in faces.items():
            if key.startswith(("hammer.", "impact.", "charger.")) and wall.overlap(tree(points)):
                raise ValueError(f"{key} crosses case.tray. Widen its pocket.")
    print(data["level"], len(readings), "fit samples")


def draw(args):
    copies = {}
    kit = args.tool is None
    depth = STANDARD + 24 if args.edit else STANDARD
    if args.tool == "impact" and (args.edit or args.swap):
        raise ValueError("Use the hammer for a deep battery or jaw chuck.")
    for level, copy in LEVELS.items():
        parts = []
        mounts = {}
        for kind, at in [("hammer", HAMMER), ("impact", IMPACT), ("charger", CHARGER)]:
            if not kit and args.tool != kind:
                continue
            frame = Frame(at=at if kit else (0, 0, 0))
            key = kind + "." if kit else ""
            if kind == "charger":
                unit = charger(copy)
            else:
                hammer = kind == "hammer"
                unit = tool(copy, hammer, depth if hammer else STANDARD, args.swap, args.jam)
                tip = ((328 if args.swap else 281), 158, 0) if hammer else (143, 141, 0)
                mounts[key.replace(".", "_") + "tip"] = frame.point(tip)
            parts.extend(frame.carry(named(key, unit)))
            mounts[key.replace(".", "_") + "cell"] = frame.at
        if kit:
            parts.extend(named("case.", case(copy, depth, args.swap, args.pinch)))
            parts.extend(named("bits.", inserts(copy)))
        model, data = encode(parts, mounts, level, palette=PAINT)
        check(model, data, depth, kit)
        print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", data["sha256"])
        copies[level] = (model, data)
    write_pack(args.folder, args.tool or "powerkit", copies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="install a deeper battery and recut the tray")
    parser.add_argument("--swap", action="store_true", help="fit a jaw chuck and paddle bit")
    parser.add_argument("--tool", choices=["hammer", "impact"], help="export one tool independently")
    parser.add_argument("--jam", action="store_true", help="offset the key inside its fixed runner")
    parser.add_argument("--pinch", action="store_true", help="keep the old pocket under the refitted hammer")
    draw(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
