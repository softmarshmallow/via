"""The Cartographer's Room. Static stages of a cutaway, in millimetres, +Y up."""

import argparse
import sys
from itertools import pairwise
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import Joints, geometry, tree
from shapes import Frame, disk, grid, pipe, plate, rect, spar, turn

PAINT = {
    "jade": ("22605C", 0.02, 0.72, None),
    "night": ("113639", 0.03, 0.54, None),
    "sage": ("54897A", 0, 0.69, None),
    "ivory": ("FFE2B1", 0, 0.61, "turned"),
    "chalk": ("F7CF9A", 0, 0.88, None),
    "clay": ("B9714B", 0, 0.82, None),
    "oak": ("AC6537", 0, 0.69, "turned"),
    "cedar": ("D89250", 0, 0.79, "turned"),
    "ash": ("75442C", 0, 0.56, None),
    "walnut": ("50261C", 0, 0.42, "turned"),
    "henna": ("AB3631", 0, 0.76, None),
    "berry": ("73202A", 0, 0.66, None),
    "lapis": ("20364D", 0, 0.65, None),
    "sun": ("F2A437", 0.08, 0.49, None),
    "glass": ("91D9EA", 0.12, 0.19, None, 0.28),
    "fern": ("609657", 0, 0.64, None),
    "copper": ("DA7849", 0.73, 0.33, "turned"),
    "lamp": ("368667", 0.16, 0.3, None),
}
HEIGHT = 3330
WINDOW = Frame.turn("y", 90, at=(-2400, 0, 1710))
RETURN = Frame.turn("y", 90, at=(2400, 0, 760))
DOOR = 900, 1900, 2110


def box(key, paint, x, y, z, w, h, d, bevel=3, yaw=0):
    b = min(bevel, min(w, h, d) * 0.23)
    board = plate(key, paint, rect(0, 0, w, h), -d / 2, d / 2, b, steps=1)
    return next(Frame.turn("y", yaw, at=(x, y, z)).carry([board]))


def flat(key, paint, plan, lo, hi, bevel=1):
    piece = plate(key, paint, [(x, -z) for x, z in plan], lo, hi, bevel, steps=1)
    return next(Frame.turn("x", -90).carry([piece]))


def rod(key, paint, a, b, radius, sides=8):
    return spar(key, paint, [a, b], radius, sides=sides)


def vertical(key, paint, x, z, profile, sides):
    return turn(key, paint, (x, 0, z), [(-y, r) for y, r in reversed(profile)], "down", sides)


# The two edges of the same broken corner. Stations are (height, remaining width).
EDGE = [
    (0, 2400),
    (228, 2400),
    (292, 2204),
    (337, 2240),
    (370, 2025),
    (474, 2011),
    (551, 1697),
    (601, 1747),
    (665, 1372),
    (714, 1330),
    (751, 1104),
    (832, 1150),
    (905, 868),
    (1017, 823),
    (1092, 937),
    (1226, 749),
    (1298, 825),
    (1472, 680),
    (1584, 746),
    (1717, 629),
    (1786, 768),
    (1863, 713),
    (1916, 910),
    (2044, 815),
    (2151, 921),
    (2215, 852),
    (2261, 1086),
    (2317, 1132),
    (2352, 1068),
    (2416, 1241),
    (2511, 1235),
    (2576, 1596),
    (2659, 1511),
    (2692, 1806),
    (2766, 1870),
    (2811, 2180),
    (2862, 2234),
    (2905, 2400),
    (HEIGHT, 2400),
]
PEEL = [
    (766, 834),
    (1201, 900),
    (1530, 738),
    (1559, 831),
    (2020, 894),
    (1885, 1394),
    (2118, 1530),
    (2007, 1950),
    (2045, 2245),
    (1580, 2389),
    (1440, 2260),
    (1260, 2500),
    (930, 2380),
    (823, 2110),
    (714, 2065),
    (782, 1920),
    (577, 1583),
    (655, 1119),
]


def edge(y, returning):
    x = np.interp(y, *zip(*EDGE))
    return 760 - (2400 - x) * 0.36 if returning else x


def wallpaper(state, d):
    """A block-printed diamond centred in each bay of the repeat."""
    for row in range(8):
        y = 286 + row * 356
        for col in range(5):
            x = 775 + col * 312 + 124 * (row % 2)
            # Drop the entire stamp near a cut. Fragments belong to the plaster.
            if state == "strip" and 624 < y < 2600:
                continue
            if state == "cut" and 732 < x < 2078 and y < 2350:
                continue
            if state == "broken" and x + 120 > min(edge(h, False) for h in (y - 129, y, y + 129)):
                continue
            key = f"bay.ink{row}.{col}"
            if d:
                yield plate(
                    key,
                    "night",
                    [(0, -132), (78, 0), (0, 132), (-78, 0)],
                    -1,
                    2,
                    0.45,
                    holes=[[(0, -110), (64, 0), (0, 110), (-64, 0)]],
                    pos=(x, y, 0),
                    steps=1,
                )
            if d == 2:
                yield compass(key + ".flower", 55, "sage", (x, y, -1), 4)


def splinters(d):
    # A length of loose conduit peels out of the top of the same chase.
    yield spar(
        "bay.flex",
        "iron",
        [(1251, 2570, -47), (1274, 2260, -35), (1397, 1930, 60), (1502, 1751, 101), (1510, 1607, 100)],
        13,
        start=(0, 0, 1),
    )
    yield disk("bay.clamp", "bronze", (1510, 1604, 100), -29, 24, 17, 3, "down", 10)
    for j, x in enumerate([1497, 1523]):
        yield rod(f"bay.core{j}", "copper", (1510, 1584, 100), (x, 1485 + j * 44, 98), 6)
    # Partial strips and one nail carried by each surviving end.
    for j, (x, y, angle) in enumerate([(820, 1180, -30), (750, 1660, -13), (1050, 2230, -23)]):
        section = [(0, -18), (453, -19), (383, -4), (511, 11), (272, 26), (0, 20)]
        loose = plate(f"bay.slat{j}", "cedar", section, -6, 6, 1, steps=1)
        yield from Frame.turn("z", angle, at=(x, y, 15)).carry([loose])
        if d:
            yield disk(f"bay.tack{j}", "iron", (x + 26, y - 7, 0), -76, 29, 7, 2, steps=8)


def wall(returning, state, d):
    """Give each thickness its own broken edge, all derived from the same section."""
    first, end, key = (0, 760, "return.") if returning else (175, 2400, "bay.")
    broken = state == "broken"
    cut = state == "cut" and not returning
    left, right, head = DOOR
    for skin, finish, lo, hi, lip in [
        ("rear", "chalk", -150, -120, 45),
        ("base", "chalk", -19, -5, 21),
        ("face", "jade", -5, 0, 0),
    ]:
        path = [(first, 0)]
        holes = []
        if broken:
            path.extend((min(end, edge(y, returning) + lip), y) for y, _ in EDGE)
        else:
            if cut:
                path.extend([(left, 0), (left, head), (right, head), (right, 0)])
            if state == "strip" and not returning and skin != "rear":
                # Remove the keys and lime finish together. Keep a torn lip at the perimeter.
                hole = [
                    (x + lip * (1 if x < 1350 else -1), y + lip * (1 if y < 1520 else -1)) for x, y in PEEL
                ]
                holes.append(hole)
            path.extend([(end, 0), (end, HEIGHT)])
        path.append((first, HEIGHT))
        yield plate(key + skin, finish, path, lo, hi, 0.8, holes=holes, steps=1)

    # Leave broken studs standing below the tear and hanging from the header above.
    studs = [42, 331, 691] if returning else [226, 713, 1190, 1710, 2120, 2340]
    top_plate = HEIGHT - 82
    for i, x in enumerate(studs):
        post = key + f"stud{i}"
        if cut and left < x < right:
            yield box(post, "ash", x, (head + 134 + top_plate) / 2, -75, 74, top_plate - head - 134, 90)
        elif broken and x > edge(1500, returning) + 80:
            bottom = next(y for y, _ in EDGE if edge(y, returning) < x)
            top = next(y for y, _ in reversed(EDGE) if edge(y, returning) < x)
            for high, y, floor in [(False, bottom + 203, 0), (True, top - 274, top_plate)]:
                s = -1 if high else 1
                jag = [(-37, 8), (-28, 92), (1, 0), (18, 39), (37, -35)]
                outline = [(x - 37, floor)] + [(x + u, y + s * v) for u, v in jag] + [(x + 37, floor)]
                yield plate(post + (".crown" if high else ""), "ash", outline, -120, -30, 1.3, steps=1)
        else:
            yield box(post, "ash", x, top_plate / 2, -75, 74, top_plate, 90)
    # Board the top of each wall. The copper waste stays in the stud cavity.
    yield box(key + "plate", "ash", (first + end) / 2, HEIGHT - 41, -75, end - first, 82, 90)
    if not returning:
        yield from wallpaper(state, d)
        if broken:
            yield from splinters(d)
        stops = [(0, top_plate)] if not broken else [(0, 940), (2113, top_plate)]
        for i, (low, high) in enumerate(stops):
            yield pipe(key + f"riser{i}", "copper", (2031, 0, -73), -high, -low, 35, 6, 2, "down", 12 + 3 * d)
        if broken:
            for y in (820, 2190):
                yield pipe(key + f"socket{y}", "bronze", (2031, y, -73), -20, 20, 41, 6, 2, "down", 14)
    if cut:
        yield box(key + "lintel", "ash", 1400, head + 67, -75, 1000, 134, 90)

    # Tear every strip separately. Keep numbering by height even if a row disappears.
    pitch = 49 if d else 98
    for y in range(0, HEIGHT - pitch + 1, pitch):
        row = key + f"lath{y}"
        h = pitch - (9 if d else 18)
        tint = ["oak", "cedar", "cedar", "oak", "ash"][y // pitch % 5]
        if cut and y < head:
            yield box(row, tint, (first + left) / 2, y + h / 2, -24.5, left - first, h, 11)
            yield box(row + ".east", tint, (right + end) / 2, y + h / 2, -24.5, end - right, h, 11)
        elif broken and edge(y, returning) < end:
            tip = min(end - 30, edge(y, returning) + 105 + (y * 31) % 169)
            outline = [(first, y), (tip, y), (tip - 61, y + h * 0.46), (tip + 22, y + h)]
            outline += [(tip - 71, y + h * 0.78), (tip - 93, y + h), (first, y + h)]
            yield plate(row, tint, outline, -30, -19, 0.72, steps=1)
        else:
            yield box(row, tint, (first + end) / 2, y + h / 2, -24.5, end - first, h, 11)

    if cut:
        for s in (-1, 1):
            yield box(key + f"jamb{s}", "oak", 1400 + 469 * s, head / 2, -82.5, 62, head, 165)
            yield box(key + f"trim{s}", "ivory", 1400 + 498 * s, head / 2, 19, 112, head, 38)
            yield box(key + f"reed{s}", "brass", 1400 + 485 * s, head / 2, 42, 14, head, 9)
        yield box(key + "soffit", "oak", 1400, head - 30, -75, 876, 60, 164)
        yield box(key + "head", "ivory", 1400, head + 33, 28, 1190, 144, 57)
        yield box(key + "cap", "brass", 1400, head + 114, 47, 1230, 23, 72)
        yield box(key + "threshold", "brass", 1400, 8, -49, 876, 16, 218)
    # Trim projects 54 mm beyond each jamb. Stop the skirting against its edge.
    spans = [(first, left - 54), (right + 54, end)] if cut else [(first, end)]
    for i, (lo, hi) in enumerate(spans):
        # Butt the skirting up to the inside of the return.
        yield from skirting(key + f"toe{i}", lo, min(hi, 2250), d)


def skirting(key, lo, hi, d):
    x, width = (lo + hi) / 2, hi - lo
    yield box(key, "night", x, 79, 24, width, 158, 48)
    yield box(key + ".cap", "sage", x, 172, 27, width, 28, 54, 6)
    if d:
        yield box(key + ".rib", "brass", x, 139, 51, width, 9, 7)


def crown(key, lo, hi, d):
    x, width = (lo + hi) / 2, hi - lo
    for j, (y, h, depth, color) in enumerate(
        [
            (3290, 80, 206, "ivory"),
            (3229, 42, 177, "oak"),
            (3173, 70, 134, "chalk"),
            (3112, 52, 87, "ivory"),
            (3077, 18, 110, "brass"),
            (2980, 56, 48, "night"),
        ]
    ):
        yield box(key + f".step{j}", color, x, y, depth / 2, width, h, depth, 7)
    if d:
        for i in range(0, int(width // 100), 3 - d):
            yield box(key + f".tooth{i}", "ivory", lo + 50 + i * 100, 3173, 144, 56, 66, 28)


def arch(radius, low, spring, count):
    return [(-radius, low), (radius, low)] + [
        (radius * cos(i * pi / count), spring + radius * sin(i * pi / count)) for i in range(count + 1)
    ]


def sash(d):
    """A complete window insert in the wall's local frame."""
    steps = (12, 20, 32)[d]
    yield plate(
        "sash.case",
        "night",
        arch(960, 840, 1820, steps),
        -150,
        0,
        5,
        holes=[arch(892, 901, 1820, steps)],
        steps=1,
    )
    yield plate("sash.glass", "glass", arch(895, 899, 1820, steps), -97, -90, 1, steps=1)
    yield box("sash.sill", "ivory", 0, 802, 4, 2220, 76, 308, 10)
    yield box("sash.apron", "night", 0, 726, 65, 2028, 76, 93, 8)
    yield box("sash.lintel", "ivory", 0, 1820, -37, 1800, 76, 100)
    yield box("sash.mullion", "ivory", 0, 1342, -38, 64, 880, 98)
    for x in (-449, 449):
        yield box(f"sash.light{x}", "chalk", x, 1354, -44, 32, 904, 80)
    yield box("sash.meeting", "chalk", 0, 1360, -28, 1792, 34, 66)
    for j in range(1, 8):
        angle = j * pi / 8
        yield rod(
            f"sash.ray{j}", "ivory", (0, 1820, -33), (897 * cos(angle), 1820 + 897 * sin(angle), -33), 20
        )
    yield disk("sash.boss", "brass", (0, 1820, 0), -30, 44, 99, 11, steps=steps)
    for i, (radius, width, tint) in enumerate([(966, 72, "ivory"), (1041, 22, "brass"), (1066, 57, "night")]):
        arc = [
            (r * cos(a), 1820 + r * sin(a))
            for r, seq in [(radius, range(steps + 1)), (radius + width, reversed(range(steps + 1)))]
            for a in (seq_i * pi / steps for seq_i in seq)
        ]
        yield plate(f"sash.hood{i}", tint, arc, -2, 55 + 9 * i, 4, steps=1)
        for hand in (-1, 1):
            yield box(f"sash.jamb{i}.{hand}", tint, hand * (radius + width * 0.5), 1330, 25, width, 980, 57)
    yield plate("sash.key", "ivory", [(-64, 2790), (64, 2790), (105, 2990), (-105, 2990)], 32, 106, 7)
    if d == 2:
        for i in range(13):
            a = pi * i / 12
            yield disk(
                f"sash.stud{i}", "brass", (1094 * cos(a), 1820 + 1094 * sin(a), 69), 0, 13, 11, 2, steps=8
            )


def west(d):
    aperture = arch(962, 840, 1820, (12, 20, 32)[d])
    sill_pocket = [(-1110, 840), (-1110, 764), (1110, 764), (1110, 840)]
    yield plate(
        "west.plaster",
        "jade",
        rect(0, HEIGHT / 2, 3420, HEIGHT),
        -150,
        0,
        1.7,
        holes=[[aperture[0], *sill_pocket, *aperture[1:]]],
        steps=1,
    )
    yield from crown("west.crown", -1710, 1710, d)
    yield from skirting("west.toe", -1710, 1710, d)
    for s in (-1, 1):
        x = 1380 * s
        yield box(f"west.panel{s}", "night", x, 1550, 5, 392, 2310, 17)
        yield box(f"west.inset{s}", "jade", x, 1550, 15, 320, 2220, 12)
        if d:
            for h in (618, 2480):
                yield plate(
                    f"west.diamond{s}.{h}",
                    "brass",
                    [(x, h - 110), (x + 49, h), (x, h + 110), (x - 49, h)],
                    21,
                    31,
                    2,
                    steps=1,
                )
    yield from sash(d)
    # Hot water radiator under the apron, kept with the room on a sash swap.
    for i in range(12):
        x = -715 + i * 130
        yield plate(
            f"heat.fin{i}",
            "iron",
            rect(x, 366, 108, 498, 40),
            53,
            226,
            12,
            holes=[rect(x, 366, 39, 316, 17)] if d == 2 else (),
            steps=1,
        )
        if d == 2:
            yield box(f"heat.edge{i}", "bronze", x, 562, 230, 81, 10, 13)
    for y in [160, 561]:
        yield disk(f"heat.feed{y}", "iron", (0, y, 120), -835, 835, 39, 4, "x", 12)
    for s in (-1, 1):
        yield disk(f"heat.up{s}", "copper", (850 * s, 0, 120), -200, 0, 26, 3, "down", 12)
        yield box(f"heat.foot{s}", "iron", 585 * s, 62, 133, 104, 124, 170)
    yield disk("heat.valve", "brass", (825, 561, 0), 89, 241, 37, 4, steps=12)
    yield pipe("heat.knob", "henna", (825, 561, 0), 230, 254, 64, 13, steps=16)
    yield box("heat.lever", "henna", 825, 561, 241, 115, 15, 16)


def service(d):
    for i, x in enumerate([273, 387]):
        name = "supply.hot" if not i else "supply.cold"
        yield disk(name, "copper", (x, 0, 108), -3210, 0, 24, 2, "down", 8 + 4 * d)
        for y in (357, 1938, 2880):
            yield disk(name + f".strap{y}", "brass", (x, y, 108), -17, 17, 31, 3, "down", 12)
            yield box(name + f".spacer{y}", "iron", x, y, 36, 44, 34, 89)
        for y in (1050, 2110):
            yield disk(name + f".collar{y}", "bronze", (x, y, 108), -27, 27, 35, 3, "down", 8)
    yield box("power.box", "iron", 581, 1170, 38, 165, 229, 76, 15)
    yield box("power.cover", "ivory", 581, 1170, 81, 139, 201, 13)
    yield disk("power.bakelite", "iron", (581, 1170, 0), 84, 121, 54, 5, steps=16)
    yield rod("power.switch", "brass", (581, 1170, 119), (600, 1210, 164), 13)
    yield rod("power.conduit", "iron", (581, 1284, 26), (581, 3100, 26), 14)
    if d:
        for y in (1630, 2230, 2680):
            yield box(f"power.clip{y}", "bronze", 581, y, 23, 63, 14, 45)


def portrait(d):
    """A relief landscape in the surveyor's frame."""
    yield box("print.rail", "walnut", 0, 0, 16, 1624, 1142, 32)
    yield box("print.mat", "ivory", 0, 0, 34, 1480, 1010, 8)
    yield box("print.sky", "lapis", 0, 0, 42, 1330, 850, 7)
    for i, (w, h, paint) in enumerate([(1608, 1129, "brass"), (1512, 1030, "copper")]):
        yield plate(
            f"print.frame{i}", paint, rect(0, 0, w, h), 31, 66, 3, holes=[rect(0, 0, w - 31, h - 31)], steps=1
        )
    yield disk("print.sun", "sun", (265, 142, 0), 46, 50, 174, 1, steps=12 + d * 14)
    for i, (paint, edge_points) in enumerate(
        [
            ("sage", [(-663, 15), (-525, 140), (-420, 99), (-267, 294), (82, -67), (663, -134)]),
            ("jade", [(-663, 270), (-180, 55), (18, 124), (350, -60), (553, 46), (663, 11)]),
            ("night", [(-663, -150), (-240, 22), (84, -102), (161, -80), (277, -164), (663, -58)]),
            ("copper", [(-663, -231), (663, -231)]),
            ("iron", [(-663, -149), (-296, -278), (242, -351), (425, -202), (663, -166)]),
        ]
    ):
        landscape = [(-663, -424), *edge_points, (663, -424)]
        yield plate(f"print.ridge{i}", paint, landscape, 51 + 5 * i, 55 + 5 * i, 0.7, steps=1)
    if d:
        for i, (x, y) in enumerate([(-85, 243), (12, 210), (45, 314)]):
            yield plate(
                f"print.bird{i}",
                "ivory",
                [(x - 58, y), (x, y - 32), (x + 53, y + 9), (x, y - 12)],
                47,
                50,
                0.5,
                steps=1,
            )
        for x in (-651, 651):
            yield rod(f"print.chain{x}", "brass", (x, 557, 34), (x, 860, 32), 8)


def atlas(d):
    yield box("desk.top", "wood", 0, 776, 0, 1830, 58, 838, 9)
    yield box("desk.trim", "brass", 0, 738, 0, 1794, 18, 803)
    yield box("desk.belt", "walnut", 0, 712, 0, 1810, 34, 814)
    for hand in (-1, 1):
        x = hand * 693
        key = f"desk.pedestal{hand}"
        yield box(key, "walnut", x, 415, 0, 354, 560, 721)
        yield box(key + ".skirt", "wood", x, 118, 0, 381, 42, 762, 9)
        for j in range(3):
            name = key + f".drawer{j}"
            y = 230 + j * 180
            yield box(name, "wood", x, y, 373, 330, 166, 32)
            yield box(name + ".field", "ash", x, y, 394, 282, 124, 12)
            yield disk(name + ".brass", "brass", (x, y, 399), 0, 28, 23, 4, steps=8 + d * 4)
            if d:
                yield pipe(name + ".pull", "honey", (x, y - 31, 427), -4, 7, 34, 7, steps=14)
        for s in (-1, 1):
            for j in (-1, 1):
                yield vertical(
                    key + f".foot{s}.{j}",
                    "walnut",
                    x + s * 118,
                    j * 277,
                    [(0, 0), (0, 42), (30, 53), (76, 41), (105, 49), (105, 0)],
                    10,
                )
    yield box("desk.ink", "night", 0, 807, 162, 654, 4, 407)
    # A folded chart, dividers and three ledgers left out on the baize.
    yield box("chart.sheet", "ivory", -42, 812, 143, 494, 6, 299, yaw=8)
    if d:
        for j in range(6):
            yield box(f"chart.mark{j}", "bronze", -146, 816, 94 + j * 26, 134 + j * 6, 2, 4, 0.4, 8)
        for hand in (-1, 1):
            yield rod(f"chart.divider{hand}", "brass", (304, 821, 71), (304 + 65 * hand, 821, 304), 6)
        yield disk("chart.pivot", "ink", (304, 821, 71), -9, 8, 16, 2, "down", 10)
    for j, paint in enumerate(("lapis", "berry", "jade")):
        x, y, z = 687 - 18 * j, 838 + 66 * j, 159
        for side in (-1, 1):
            yield box(f"book{j}.leaf{side}", paint, x, y + side * 29, z, 242, 8, 311, yaw=-j * 8)
        yield box(f"book{j}.pages", "chalk", x, y, z, 221, 50, 293, yaw=-j * 8)
    yield from Frame(at=(-571, 805, -89)).carry(globe(d))
    yield from Frame(at=(537, 805, -206)).carry(lamp(d))


def globe(d):
    steps = (16, 28, 46)[d]
    yield vertical("map.base", "walnut", 0, 0, [(0, 0), (0, 234), (27, 237), (58, 204), (58, 0)], steps)
    yield vertical(
        "map.stem", "brass", 0, 0, [(56, 0), (56, 96), (75, 84), (97, 35), (130, 29), (130, 0)], 12
    )
    yield pipe("map.frame", "brass", (0, 385, 0), -18, 18, 272, 21, 4, steps=steps * 2)
    yield pipe("map.equator", "honey", (0, 387, 0), -9, 9, 284, 59, 3, "down", steps=steps * 2)
    yield disk("map.tip", "honey", (0, 665, 0), -25, 26, 21, 3, "down", 12)
    profile = [
        (385 + 227 * sin(a), 227 * max(0, cos(a))) for a in np.linspace(-pi / 2, pi / 2, steps // 2 + 1)
    ]
    profile[0] = (158, 0)
    profile[-1] = (612, 0)
    yield vertical("map.sea", "jade", 0, 0, profile, steps)
    # Curved, scalloped strips on the globe. The polar caps stay clear.
    for j, (meridian, width) in enumerate([(1.1, 0.64), (2.76, 0.49), (4.8, 0.72)]):
        rows = []
        for i, (s, t) in enumerate(
            [
                (-0.2, 0.16),
                (-0.4, 0.24),
                (-0.6, 0.53),
                (-0.32, 0.44),
                (-0.94, 0.27),
                (-1, 0.86),
                (-0.24, 1),
                (-0.63, 0.41),
            ]
        ):
            a = (i - 3.5) * (0.21 + j * 0.031)
            shifts = np.linspace(s, t, 7 + d * 3)
            rows.append(
                [
                    (231 * cos(a) * cos(b), 385 + 231 * sin(a), 231 * cos(a) * sin(b))
                    for b in meridian + width * shifts
                ]
            )
        yield grid(f"map.land{j}", "sun", rows, row_first=True)
    if d == 2:
        for i in range(36):
            a = tau * i / 36
            yield box(f"map.tick{i}", "bronze", 255 * cos(a), 396, 255 * sin(a), 12, 4, 7, yaw=-i * 10)


def lamp(d):
    yield vertical(
        "lamp.base",
        "brass",
        0,
        0,
        [(0, 0), (0, 121), (23, 125), (51, 78), (75, 27), (304, 17), (304, 0)],
        12 + d * 6,
    )
    for s in (-1, 1):
        yield spar(
            f"lamp.harp{s}",
            "brass",
            [(0, 285, 0), (s * 175, 310, 0), (s * 185, 364, 0), (s * 185, 460, 0)],
            10,
            start=(0, 0, 1),
        )
        yield disk(f"lamp.pin{s}", "brass", (s * 184, 460, 0), -26, 26, 19, 3, "x", 12)
    # A bent opaline shade, with a pale lining visible under its rolled rim.
    arc = [(123 * cos(a), 459 + 116 * sin(a)) for a in np.linspace(0, pi, 14)]
    shell = plate("lamp.shade", "lamp", [(-123, 414), (123, 414)] + arc, -164, 164, 8, steps=1)
    yield from Frame.turn("y", -90).carry([shell])
    yield box("lamp.lip", "brass", 0, 413, 0, 335, 12, 249)
    yield box("lamp.light", "ivory", 0, 405, 0, 313, 11, 226)


def chair(d):
    for x in (-222, 222):
        for z in (-202, 202):
            key = f"chair.foot{x}.{z}"
            yield vertical(
                key,
                "walnut",
                x,
                z,
                [(0, 0), (0, 24), (29, 31), (67, 22), (315, 34), (354, 45), (431, 31), (431, 0)],
                10,
            )
        yield rod(f"chair.back{x}", "wood", (x, 414, 192), (x, 932, 287), 28)
    yield box("chair.base", "walnut", 0, 423, 0, 560, 65, 465)
    yield plate("chair.cushion", "berry", rect(0, 487, 551, 93, 41), -235, 235, 16)
    yield box("chair.crest", "wood", 0, 908, 287, 548, 125, 69, 16)
    for j in range(-2, 3):
        yield rod(f"chair.spindle{j}", "oak", (j * 73, 513, 211), (j * 73, 857, 275), 14)
    if d:
        for j in range(-5, 6):
            yield disk(f"chair.stud{j}", "brass", (42 * j, 476, 228), 2, 16, 9, 2, steps=8)


def floorboards(d):
    yield box("floor.joists", "walnut", 0, -121, 1710, 4800, 146, 3420)
    # Bevel each board, offsetting cross joints and avoiding exposed paper-thin edges.
    for row in range(18):
        z = 95 + 190 * row
        if not d:
            yield box(f"floor.board{row}", "oak", 0, -24, z, 4799, 48, 189)
            continue
        starts = [-2400, *range(-1950 + 310 * (row % 4), 2185, 1470), 2400]
        for col, (a, b) in enumerate(pairwise(starts)):
            color = ("oak", "cedar", "ash", "oak")[(3 * col + row) % 4]
            yield box(f"floor.board{row}.{col}", color, (a + b) / 2, -24, z, b - a - 1, 48, 189, 3)
    for j, (y, h, paint) in enumerate([(-84, 108, "walnut"), (-166, 40, "night"), (-142, 8, "brass")]):
        width = 38 if j == 2 else 24
        yield box(f"floor.fascia{j}", paint, 0, y, 3420 + width / 2, 4800, h, width)
        yield box(f"floor.frame{j}", paint, 2400 + width / 2, y, 1710, width, h, 3420)


def rug(d):
    for j, (width, height, paint) in enumerate(
        [
            (3000, 1740, "berry"),
            (2920, 1660, "sun"),
            (2890, 1630, "lapis"),
            (2700, 1440, "chalk"),
            (2660, 1400, "henna"),
        ]
    ):
        yield box(f"rug.border{j}", paint, 0, 3 + j * 3, 0, width, 5, height, 1)
    for i, (w, h, paint) in enumerate(
        [
            (974, 686, "sun"),
            (904, 637, "night"),
            (725, 530, "lapis"),
            (505, 409, "chalk"),
            (428, 346, "berry"),
            (274, 240, "sun"),
        ]
    ):
        yield flat(f"rug.diamond{i}", paint, [(0, -h), (w, 0), (0, h), (-w, 0)], 18 + i * 4, 22 + i * 4)
    yield from Frame.turn("x", -90).carry([compass("rug.compass", 331, "ivory", (0, 0, 43), 4)])
    if d:
        yield disk("rug.rose", "henna", (0, 48, 0), -1.6, 1.6, 54, 0.4, "down", 20)
        for s in (-1, 1):
            for i in range(-4, 5):
                yield box(f"rug.bud{s}.{i}", "ivory", 580 * s, 21, i * 114, 37, 7, 37, yaw=45)
    for hand in (-1, 1):
        x = hand * 1164
        yield flat(f"rug.end{hand}", "lapis", [(x, -274), (x + 152, 0), (x, 274), (x - 152, 0)], 18, 24)
        yield box(f"rug.knot{hand}", "chalk", x, 27, 0, 101, 6, 101, yaw=45)
        if d:
            for corner in (-1, 1):
                yield from Frame.turn("x", -90, at=(x, 24, 481 * corner)).carry(
                    [
                        compass(f"rug.corner{hand}.{corner}", 160, "chalk", (0, 0, 0), 4),
                        compass(f"rug.bloom{hand}.{corner}", 102, "night", (0, 0, 4), 4),
                    ]
                )
            for i in range(-15, 16):
                yield box(f"rug.medallion{hand}.{i}", "sun", i * 87, 12, 773 * hand, 38, 6, 38, yaw=45)
            for i in range(-24, 25, 3 - d):
                yield box(f"rug.tassel{hand}.{i}", "ivory", 1533 * hand, 3, i * 34, 66, 5, 17, 1)


def plant(d):
    yield vertical(
        "plant.pot",
        "jade",
        0,
        0,
        [(0, 0), (0, 157), (56, 168), (371, 219), (396, 235), (436, 235), (436, 205), (399, 0)],
        12 + 6 * d,
    )
    yield pipe("plant.rim", "honey", (0, 399, 0), -9, 6, 238, 21, 2, "down", steps=12 + d * 6)
    yield disk("plant.soil", "ash", (0, 413, 0), -5, 12, 197, 2, "down", 14)
    for i in range((8, 10, 13)[d]):
        y = 826 + i * 37
        reach = 518 - i * 23
        profile = [
            (0, 405, 12),
            (reach * 0.25, y - 213, 25),
            (reach * 0.47, y - 32, 72),
            (reach * 0.79, y, 81),
            (reach, y - 197 + i * 28, 5),
        ]
        rows = [[(x, h - 18 * abs(j), r * j) for j in (-1, 0, 1)] for x, h, r in profile]
        leaf = grid(f"plant.frond{i}", ["jade", "fern", "sage"][i % 3], rows, row_first=False)
        leaf.faces = np.vstack([leaf.faces, leaf.faces[:, ::-1] + len(leaf.points)])
        leaf.points = np.vstack([leaf.points, leaf.points])
        leaf.normals = np.vstack([leaf.normals, -leaf.normals])
        leaf.uv = np.vstack([leaf.uv, leaf.uv])
        yield from Frame.turn("y", i * 137).carry([leaf])


def debris(d):
    rng = Random(327)

    def fallen(part, x, z, angle):
        # Prop fragments at different angles. Seat the lowest point on the board datum.
        piece = next(Frame.turn("z", angle).carry([part]))
        low = (piece.points @ np.asarray(piece.rotation).T)[:, 1].min()
        return piece.translated((x, -low, z))

    for j in range((10, 32, 66)[d]):
        x, z = rng.uniform(998, 2170), rng.uniform(60, 1090)
        size = rng.uniform(14, 116)
        profile = [(size * cos(a), 0.59 * size * sin(a)) for a in (0, 2, 2.9, 4.2, 5.4)]
        chip = flat(f"rubble.chip{j}", "chalk" if j % 3 else "jade", profile, 0, rng.uniform(7, 24))
        yield fallen(chip, x, z, rng.uniform(-21, 24))
    for i, (x, z, angle) in enumerate([(1880, 516, -26), (1444, 843, 17), (1990, 1112, 65)]):
        stone = flat(
            f"rubble.plaster{i}",
            "chalk",
            [(0, 0), (260, -52), (194, -265), (102, -370), (-43, -73)],
            0,
            36,
            5,
        )
        yield fallen(next(Frame.turn("y", angle).carry([stone])), x, z, 8 - 5 * i)
    for j in range(6):
        slat = box(f"rubble.slat{j}", "cedar", 0, 0, 0, 366 + j * 20, 26, 47, yaw=j * 47)
        yield fallen(slat, 1090 + j * 172, 320 + (j * 241) % 820, j * 3 - 8)


def compass(key, size, paint, pos, count):
    star = []
    for i in range(4 * count):
        a = tau * i / (4 * count)
        r = [1, 0.31, 0.67, 0.31][i % 4] * size
        star.append((r * cos(a), r * sin(a)))
    return plate(key, paint, star, 0, 3, min(0.7, size * 0.012), pos=pos, steps=1)


def chest(d):
    # Survey plates travel in a banded trunk with a lift-off lid.
    yield box("trunk.case", "walnut", 0, 159, 0, 935, 318, 576, 28)
    yield box("trunk.top", "ash", 0, 389, 0, 938, 138, 580, 22)
    for y in (23, 303, 342, 431):
        yield box(f"trunk.bead{y}", "bronze", 0, y, 0, 948, 15, 590, 4)
    for i in (-1, 1):
        key = f"trunk.belt{i}"
        x = 291 * i
        yield box(key, "berry", x, 237, 0, 69, 464, 606, 13)
        yield box(key + ".loop", "brass", x, 363, 311, 94, 56, 24, 8)
        yield box(key + ".clasp", "honey", x, 319, 331, 41, 105, 18)
        yield box(key + ".tab", "brass", x, 271, 314, 80, 52, 29, 8)
        yield box(key + ".end", "copper", 446 * i, 218, 0, 48, 426, 594, 14)
        yield disk(key + ".hinge", "brass", (109 * i, 211, 0), 278, 334, 29, 6, steps=12)
        if d:
            for y in (34, 120, 203, 368, 409):
                yield disk(key + f".nail{y}", "brass", (446 * i, y, 0), 292, 307, 11, 3, steps=8)
            for z in (-128, 100):
                yield box(key + f".block{z}", "copper", i * 475, 201, z, 42, 86, 84)
            yield rod(key + ".handle", "iron", (i * 492, 190, -133), (i * 492, 190, 124), 17)
    yield spar(
        "trunk.handle",
        "iron",
        [(-109, 211, 330), (-102, 133, 357), (102, 133, 357), (109, 211, 330)],
        17,
        start=(0, 0, 1),
    )
    yield box("trunk.lock", "brass", 0, 316, 301, 94, 111, 25, 9)
    yield disk("trunk.key", "iron", (0, 316, 0), 312, 323, 12, steps=10)
    if d:
        yield box("trunk.paper", "ivory", -82, 460, 16, 271, 4, 321, yaw=13)
        yield box("trunk.binding", "jade", 48, 486, -49, 205, 41, 279, yaw=-8)
        yield from Frame.turn("x", -90, at=(48, 508, -49)).carry(
            [
                compass("trunk.seal", 63, "honey", (0, 0, 0), 4),
            ]
        )


def ornament(d):
    # Slender ribs align with the edges of the framed landscape.
    for x in (-2070, -126):
        yield box(f"trim.post{x}", "night", x, 1570, 20, 94, 2740, 40)
        yield box(f"trim.cap{x}", "ivory", x, 2901, 43, 162, 88, 88, 10)
        yield box(f"trim.shoe{x}", "sage", x, 226, 45, 143, 128, 80)
        yield compass(f"trim.star{x}", 74, "honey", (x, 2725, 41), 4)
        if d:
            for s in (-1, 1):
                yield box(f"trim.bead{x}.{s}", "brass", x + s * 30, 1460, 43, 9, 2284, 14)
    yield box("trim.rail", "night", -1100, 1045, 27, 1848, 103, 54)
    yield box("trim.list", "ivory", -1100, 1108, 34, 1850, 23, 68)
    for i in range(4):
        x = -1785 + i * 457
        yield box(f"trim.field{i}", "sage", x, 600, 9, 412, 708, 18)
        yield box(f"trim.border{i}", "night", x, 600, 25, 356, 649, 20)
    # A pair of rolled plans with waxed collars. The drawing keeps them hollow.
    if d:
        for j, z in enumerate((-301, -204)):
            yield pipe(f"roll{j}", "ivory", (-1180, 848, 656 + z), -355, 408, 42, 9, 3, "x", 18)
            yield pipe(f"roll{j}.strap", "henna", (-1180, 848, 656 + z), -26, 28, 46, 4, 1, "x", 18)


def room(d, state):
    yield from floorboards(d)
    yield from Frame(at=(-465, 0, 2170)).carry(rug(d))
    yield from WINDOW.carry(west(d))
    yield box("rear.field", "jade", -1112.5, HEIGHT / 2, -75, 2575, HEIGHT, 150)
    yield from skirting("rear.toe", -2346, 175, d)
    yield from crown("rear.crown", -2194, 2250, d)
    yield from wall(False, state, d)
    yield from RETURN.carry(wall(True, state, d))
    yield from RETURN.carry(crown("return.crown", 0, 760, d))
    yield from service(d)
    yield from ornament(d)
    yield from Frame.turn("y", -17, at=(1590, 0, 2440)).carry(chest(d))
    yield from Frame(at=(-1110, 2130, 0)).carry(portrait(d))
    yield from Frame(at=(-1068, 0, 656)).carry(atlas(d))
    yield from Frame.turn("y", -29, at=(-670, 13, 1550)).carry(chair(d))
    yield from Frame(at=(-1840, 0, 2930)).carry(plant(d))
    if state == "broken":
        yield from debris(d)


def inspect(model, receipt, state):
    faces = dict(geometry(model, receipt))
    level = receipt["level"]
    origin = Frame() if state == "sash" else WINDOW
    joints = Joints(faces, level)
    for x in (-926, 926):
        joints.require_gap(
            "sash.sill",
            "sash.case",
            origin.point((x, 780, -70)),
            origin.point((x, 945, -70)),
            target=0,
            tolerance=0.1,
            remedy="Seat the frame on both ends of the sill.",
        )
    if state == "sash":
        return

    # Conservative for these rectangular reservations. A tilted triangle can give a false alarm.
    def opening(low, high):
        for key, tris in faces.items():
            if np.any(np.all((tris.max(1) >= low) & (tris.min(1) <= high), axis=1)):
                raise ValueError(f"{level} {key} reaches the opening. Cut all layers at this level.")

    shoulder = "bay.stud2.crown" if state == "broken" else "bay.stud2"
    joints.require_gap(
        shoulder,
        "bay.plate",
        (1190, 3210, -68),
        (1190, 3290, -68),
        target=0,
        tolerance=0.1,
        remedy="Restore the upper stud below the head plate.",
    )
    if state == "cut":
        opening((1000, 24, -180), (1800, 2024, 55))
    if state == "broken":
        opening((1580, 1040, -180), (2160, 2024, 34))
        opening((2230, 1100, 76), (2450, 1900, 224))
    if state in ("strip", "broken", "intact"):
        # Shoot through a known lath, away from the service pipes and uprights.
        x = 789 if state == "broken" else 1210
        skin = tree(np.concatenate([v for k, v in faces.items() if k.startswith("bay.")]))
        point = skin.ray_cast((x, 1590, 100), (0, 0, -1), 270)[0]
        z = 0 if state == "intact" else -19
        if point is None or abs(point.z - z) > 0.1:
            raise ValueError(
                f"{level} bay at {x}, 1590 needs the surface at z={z} mm. Restore the lath or finish."
            )


def build(args, level, d):
    state = args.state
    if state == "sash":
        parts = list(sash(d))
        mounts = {"window": (0, 840, 0)}
    else:
        parts = list(room(d, state))
        mounts = {"corner": (0, 0, 0), "window": WINDOW.point((0, 840, 0)), "desk": (-1068, 805, 656)}
    if args.stump and level == "far":
        parts = [p for p in parts if p.name != "bay.stud2.crown"]
    if args.missing:
        parts = [p for p in parts if p.name != "sash.sill"]
    if args.block and level == "far":
        parts.append(box("bay.stray", "cedar", 1400, 734, -25, 1030, 38, 11))
    if args.patch and level == "play":
        parts.append(box("return.patch", "jade", 2253, 1560, 150, 16, 48, 360))
    model, receipt = encode(parts, mounts, level, palette=PAINT)
    inspect(model, receipt, state)
    print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", receipt["sha256"])
    return model, receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    state = parser.add_mutually_exclusive_group()
    state.add_argument("--strip", dest="state", action="store_const", const="strip", help="peel the bay")
    state.add_argument("--edit", dest="state", action="store_const", const="cut", help="cut a passage")
    state.add_argument("--swap", dest="state", action="store_const", const="broken", help="break the corner")
    state.add_argument(
        "--sash", dest="state", action="store_const", const="sash", help="draw just the insert"
    )
    parser.set_defaults(state="intact")
    parser.add_argument("--missing", action="store_true", help="drop the supporting sill")
    parser.add_argument("--block", action="store_true", help="leave a far lath across the passage")
    parser.add_argument("--patch", action="store_true", help="cover the broken return at play distance")
    parser.add_argument("--stump", action="store_true", help="lose a broken stud in the far copy")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.block and args.state != "cut":
        parser.error("Use --block with --edit.")
    if (args.patch or args.stump) and args.state != "broken":
        parser.error("Use --patch or --stump with --swap.")
    copies = {level: build(args, level, d) for level, d in [("close", 2), ("play", 1), ("far", 0)]}
    write_pack(args.folder, "fanlight" if args.state == "sash" else "interior", copies)
