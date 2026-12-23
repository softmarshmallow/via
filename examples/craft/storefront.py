"""The Copper Hour. A Victorian tea shop by the clock, in millimetres."""

import argparse
import sys
from math import atan2, cos, degrees, hypot, pi, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import Frame, disk, inset, pipe, plate, rect, turn

PAINT = {
    "laurel": ("135048", 0.22, 0.31, None),
    "mint": ("238273", 0.21, 0.37, None),
    "dark": ("102C32", 0.16, 0.46, None),
    "copper": ("BD603A", 0.69, 0.36, None),
    "leaf": ("FFCD72", 0.60, 0.30, None),
    "stone": ("CDAD87", 0.02, 0.75, None),
    "cream": ("FFEECB", 0.0, 0.71, None),
    "claret": ("901536", 0.06, 0.55, None),
    "scarlet": ("DE263A", 0.04, 0.65, None),
    "marine": ("13366C", 0.05, 0.66, None),
    "pane": ("85DCDD", 0.1, 0.17, None, 0.18),
    "lamp": ("FFB847", 0.09, 0.22, None),
}
JAMB = 1200
SILL = 620


def box(name, paint, x, y, z, w, h, depth, edge=5, angle=0):
    b = min(edge, min(w, h, depth) * 0.28)
    return plate(name, paint, rect(0, 0, w, h), -depth / 2, depth / 2, b, pos=(x, y, z), yaw=angle, steps=1)


def slab(name, paint, plan, low, high, edge=4):
    # Draw horizontal sections in (x, -z) so the extrusion points up.
    board = plate(name, paint, plan, low, high, edge, steps=1)
    return next(Frame.turn("x", -90).carry([board]))


def wings(edit, inline):
    """Lay out from the entrance outwards. Only the last west bay moves on insertion."""
    west = [("court", 2160), ("west", 1880)]
    if edit:
        west.insert(1, ("middle", 1540))
    for hand, run in [(-1, west), (1, [("east", 1880), ("lane", 1580)])]:
        run_frame = Frame.turn("y", 0 if inline else hand * 45, at=(hand * JAMB, 0, 0))
        station = 0
        for key, span in run:
            centre = run_frame.point((hand * (station + span / 2), 0, 0))
            yield key, span, hand, Frame(run_frame.rotation, centre)
            station += span


def shell(left, right, inline, detail):
    """Return walls and continuous stepped mouldings follow the outside corners."""
    if inline:
        back = [(right[0], 3600), (left[0], 3600)]
        plan = [left, right, *back]
    else:
        back = [(right[1] - left[1], JAMB + left[1] + right[1])]
        plan = [left, (-JAMB, 0), (JAMB, 0), right, *back]
    yield slab("room.floor", "stone", inset(plan, -130), -110, 0)
    yield slab("room.roof", "dark", inset(plan, -65), 3390, 3620)
    for key, finish, spread, h, thickness in [
        ("head", "laurel", 130, 3300, 120),
        ("fillet", "leaf", 153, 3410, 34),
        ("crown", "mint", 202, 3444, 78),
        ("cap", "copper", 237, 3522, 34),
    ]:
        if detail or key in ("head", "cap"):
            yield slab("room." + key, finish, inset(plan, -spread), h, h + thickness)
    # Counter flashing, parapet and a louvred roof vent.
    outer = inset(plan, -16)
    rim = plate("room.parapet", "laurel", outer, 3615, 3760, 8, holes=[inset(plan, 103)], steps=1)
    yield from Frame.turn("x", -90).carry([rim])
    if detail:
        rail = plate(
            "room.flashing", "copper", inset(plan, -36), 3758, 3794, 6, holes=[inset(plan, 117)], steps=1
        )
        yield from Frame.turn("x", -90).carry([rail])
        for i in range(-3, 4):
            x = i * 632
            front = 230 if inline else max(230, abs(x) - JAMB + 230)
            yield box(f"room.ridge{i}", "dark", x, 3640, -(front + 3070) / 2, 29, 64, 3070 - front)
    yield box("room.vent", "dark", 0, 3790, -2070, 2310, 360, 1080)
    yield box("room.vent.cap", "copper", 0, 3980, -2070, 2460, 70, 1210)
    if detail:
        for j in range(4):
            yield box(f"room.louvre{j}", "mint", 0, 3690 + 69 * j, -1524, 2298, 28, 109)
        for i in (-1, 0, 1):
            yield box(f"room.spacer{i}", "laurel", i * 1110, 3770, -1499, 82, 342, 132)
    for i, (a, b) in enumerate(zip([right, *back], [*back, left])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        along = Frame.turn("y", degrees(atan2(dy, dx)), at=(a[0], 0, -a[1]))
        w = hypot(dx, dy)
        key = f"room.wall{i}"
        yield from along.carry(
            [
                box(key, "stone", w / 2, 1650, 0, w, 3300, 128),
                box(key + ".rail", "laurel", w / 2, 450, -85, w, 900, 90),
            ]
        )
        if detail and w > 3000:
            # Shelves face the room on the inner side of each party wall.
            shelf = Frame.turn("y", 180, at=(w / 2, 0, -70))
            yield from along.carry(shelf.carry(cabinet(key, detail)))
    if detail:
        for i in range(-4, 5):
            for j in range(7):
                yield box(
                    f"room.tile{i}.{j}",
                    "dark" if (i + j) % 2 else "cream",
                    i * 242,
                    2,
                    -120 - j * 242,
                    238,
                    4,
                    238,
                    1,
                )
    yield box("room.counter", "laurel", 0, 485, -2180, 1770, 970, 590)
    yield box("room.countertop", "wood", 0, 1000, -2180, 1870, 60, 666, 10)
    for x in (-540, 0, 540):
        yield box(f"room.field{x}", "mint", x, 500, -1875, 490, 722, 34)
        yield box(f"room.inset{x}", "laurel", x, 500, -1857, 437, 670, 17)
    if detail:
        yield box("room.till", "copper", 410, 1140, -2220, 430, 220, 380, 26)
        yield box("room.register", "dark", 410, 1320, -2300, 390, 140, 160)
        yield box("room.scale", "leaf", 410, 1320, -2210, 304, 86, 23)


def cabinet(key, detail):
    yield box(key + ".back", "dark", 0, 1310, 5, 2180, 2620, 48)
    yield box(key + ".cupboard", "wood", 0, 414, 172, 2120, 828, 336)
    for hand in (-1, 1):
        yield box(key + f".stile{hand}", "wood", hand * 1060, 1300, 165, 66, 2600, 330)
    for j in range(5):
        y = 855 + j * 435
        yield box(key + f".shelf{j}", "wood", 0, y, 159, 2140, 54, 339)
        if detail == 2 and j < 4:
            for i in range(10):
                yield disk(
                    key + f".pot{j}.{i}",
                    ["claret", "mint", "copper"][(i // 3 + j) % 3],
                    (i * 198 - 895, y + 27, 171),
                    -288,
                    0,
                    78,
                    9,
                    axis="down",
                    steps=10,
                )


def pilaster(key, detail):
    yield box(key + "shaft", "laurel", 0, 1670, 0, 214, 3340, 308)
    for i, (finish, y, h, w, d) in enumerate(
        [
            ("stone", 68, 136, 300, 360),
            ("dark", 322, 372, 262, 330),
            ("leaf", 534, 52, 284, 360),
            ("mint", 612, 126, 295, 380),
            ("leaf", 2570, 32, 247, 338),
            ("mint", 2670, 170, 258, 346),
            ("dark", 3050, 524, 240, 336),
            ("leaf", 3275, 48, 296, 380),
        ]
    ):
        if detail or i in (0, 3, 5):
            yield box(key + f"step{i}", finish, 0, y, 0, w, h, d, 9)
    if detail:
        for x in (-54, 0, 54):
            yield box(key + f"flute{x}", "mint", x, 1620, 169, 28, 1712, 32, 8)
        yield box(key + "diamond", "leaf", 0, 3020, 179, 123, 123, 33, 7, 45)
        yield disk(key + "rose", "copper", (0, 3020, 0), 193, 223, 47, 8, steps=12)
    if detail == 2:
        for i in range(8):
            a = i * tau / 8
            yield box(
                key + f"petal{i}", "leaf", 65 * sin(a), 2670 + 65 * cos(a), 185, 29, 75, 48, 9, -i * 45
            )
        yield disk(key + "centre", "copper", (0, 2670, 0), 176, 232, 42, 7, steps=12)


def bow(w, depth, count):
    """A shallow curved shop window and projecting sill share a chord."""
    return [(w * t / 2, -(depth + 165 * (1 - t * t))) for t in np.linspace(-1, 1, count + 1)]


def window(key, span, hand, detail):
    n = (4, 8, 16)[detail]
    w = span - 190
    wall = bow(w, 0, n)
    yield slab(key + "glass", "pane", wall + bow(w, -16, n)[::-1], SILL, 2700, 2)
    yield slab(key + "sill", "cream", bow(w, 75, n) + [(w / 2, 530), (-w / 2, 530)], SILL - 70, SILL)
    yield box(key + "plinth", "dark", 0, 275, -200, w, 550, 472)
    for s in (-1, 1):
        yield box(key + f"panel{s}", "mint", s * w / 4, 293, 46, w / 2 - 72, 392, 46)
        if detail:
            yield box(key + f"recess{s}", "laurel", s * w / 4, 293, 70, w / 2 - 120, 340, 23)
            yield box(key + f"foil{s}", "leaf", s * w / 4, 293, 93, 90, 90, 31, 5, 45)
    for y, finish in [(708, "copper"), (2130, "laurel"), (2670, "leaf")]:
        yield slab(key + f"bead{y}", finish, bow(w, 41, n) + bow(w, -42, n)[::-1], y - 24, y + 24)
    for i in (-1, 1):
        x, z = i * w / 6, 165 * (1 - 1 / 9)
        yield box(key + f"sash{i}", "laurel", x, 1660, z, 39, 2080, 100)
        if detail:
            yield box(key + f"light{i}", "leaf", x, 1650, z + 51, 16, 1980, 13)
    if detail:
        for i in range(7):
            t = (i - 3) * 2 / 7
            yield box(key + f"star{i}", "lamp", w * t / 2, 2375, 192 - 165 * t * t, 116, 116, 32, 4, 45)
    yield box(key + "signboard", "dark", 0, 3000, 0, w, 600, 213)
    yield box(key + "lining", "leaf", 0, 2996, 108, w - 64, 452, 33)
    yield box(key + "fascia", "laurel", 0, 2996, 134, w - 96, 415, 26)
    if detail:
        for j in range(-4, 5):
            yield box(key + f"dentil{j}", "mint", j * w / 10, 3260, 146, 64, 94, 82)
    post = Frame(at=(hand * span / 2, 0, 0))
    yield from post.carry(pilaster(key + "post.", detail))


# Cut gilt lettering from narrow brass stock. Each stroke is one line in local sign units.
LETTERS = {
    "T": [(0, 2, 1.6, 2), (0.8, 0, 0.8, 2), (0.44, 0, 1.16, 0)],
    "E": [(0, 0, 0, 2), (0, 0, 1.4, 0), (0, 1, 1.1, 1), (0, 2, 1.4, 2)],
    "A": [(0, 0, 0.8, 2), (0.8, 2, 1.6, 0), (0.25, 0.75, 1.35, 0.75)],
    "I": [(0.8, 0, 0.8, 2), (0.22, 0, 1.38, 0), (0.22, 2, 1.38, 2)],
    "N": [(0, 0, 0, 2), (0, 2, 1.6, 0), (1.6, 0, 1.6, 2)],
    "K": [(0, 0, 0, 2), (0, 0.7, 1.55, 2), (0.58, 1.2, 1.55, 0)],
}


def letters(key, swap, y, z, unit):
    for column, letter in enumerate("INK" if swap else "TEA"):
        for i, (x0, y0, x1, y1) in enumerate(LETTERS[letter]):
            x = ((column - 1) * 2.5 + (x0 + x1) / 2 - 0.8) * unit
            rise = y + ((y0 + y1) / 2 - 1) * unit
            length = hypot(x1 - x0, y1 - y0) * unit
            a = degrees(atan2(y1 - y0, x1 - x0))
            yield box(key + f"{letter}{i}", "leaf", x, rise, z + i * 2, length + 14, 0.23 * unit, 30, 3, a)


def blind(key, span, detail, swap, folded):
    width = span - 276
    stripes = 9 if span >= 1800 else 7
    cloth = "marine" if swap else "scarlet"
    drop = 106 if folded else 488
    front = 278 if folded else 918
    # Rotate a common XY section into the YZ plane with its crown at the wall.
    curve = [(175 + (front - 175) * u, 2710 - drop * u**1.63) for u in np.linspace(0, 1, (3, 5, 8)[detail])]
    section = curve + [(z, y - 26) for z, y in curve[::-1]]
    step = width / stripes
    roll = Frame.turn("y", -90)
    low = 2710 - drop
    for i in range(stripes):
        x = -width / 2 + step * i
        hue = cloth if i % 2 == 0 else "cream"
        panel = plate(key + f"strip{i}", hue, section, -x - step, -x, 3, steps=1)
        yield from roll.carry([panel])
        width2 = step / 2
        edge = [(width2 * cos(t), -66 * sin(t)) for t in np.linspace(0, pi, (3, 5, 9)[detail])]
        path = [(-width2, 98), (width2, 98), *edge]
        yield plate(
            key + f"skirt{i}", hue, path, front - 13, front + 13, 3, pos=(x + width2, low - 105, 0), steps=1
        )
    yield box(key + "roller", "leaf", 0, 2718, 154, width + 26, 77, 90)
    yield box(key + "rail", "copper", 0, low - 10, front, width + 42, 50, 55)
    if detail:
        for hand in (-1, 1):
            yield box(
                key + f"brace{hand}",
                "dark",
                hand * (width / 2 - 25),
                low - 32,
                (front + 104) / 2,
                35,
                43,
                front - 90,
            )


def display(key, span, detail, swap, lift):
    w = span - 344
    color = "marine" if swap else "claret"
    yield box(key + "tray", color, 0, SILL + 31 + lift, -237, w, 62, 464, 6)
    yield box(key + "back", "cream", 0, 1312, -462, w, 1260, 40)
    for j in range(2):
        yield box(key + f"step{j}", "wood", 0, 836 + j * 308.5, -322, w, 309, 258, 5)
    count = 4 if w < 1380 else 5
    for row in range(2):
        h = SILL + 62 + row * 617
        z = -71 - 215 * row
        for i in range(count):
            x = (i - (count - 1) / 2) * w / count
            name = key + f"stock{row}.{i}."
            paint = ["mint", "claret", "copper", "marine", "laurel"][(i + row * 2) % 5]
            if swap:
                # A row of bound ledgers stands behind glass ink bottles.
                if row:
                    for j in range(3):
                        height = 310 + 44 * ((i + j) % 4)
                        yield box(
                            name + str(j),
                            paint if j else "marine",
                            x + (j - 1) * 66,
                            h + height / 2,
                            z,
                            64,
                            height,
                            210,
                        )
                        if detail:
                            for band in (37, height - 48):
                                yield box(
                                    name + f"band{j}.{band}",
                                    "leaf",
                                    x + (j - 1) * 66,
                                    h + band,
                                    z + 107,
                                    57,
                                    19,
                                    10,
                                )
                else:
                    yield turn(
                        name + "ink",
                        "marine",
                        (x, h, z),
                        [(-253, 0), (-253, 44), (-174, 44), (-149, 92), (-18, 92), (0, 72), (0, 0)],
                        axis="down",
                        steps=8,
                    )
                    yield box(name + "stop", "leaf", x, h + 267, z, 90, 46, 84)
            else:
                height = 256 + 48 * ((i + row) % 3)
                yield turn(
                    name + "tin",
                    paint,
                    (x, h, z),
                    [(-height, 0), (-height, 95), (-height + 14, 98), (-12, 98), (0, 89), (0, 0)],
                    axis="down",
                    steps=(8, 12, 24)[detail],
                )
                if detail:
                    yield disk(
                        name + "lid", "leaf", (x, h + height, z), -31, 0, 105, 6, axis="down", steps=16
                    )
                    yield box(name + "seal", "cream", x, h + height / 2, z + 95, 90, 102, 16, 4, 45)
                if detail == 2:
                    yield disk(name + "mark", "copper", (x, h + height / 2, z), 103, 112, 28, 2, steps=12)
    if detail:
        yield box(key + "trim", "leaf", 0, 656, 1, w - 46, 19, 19)


def wing(key, span, hand, detail, args):
    name = key + "."
    yield from window(name, span, hand, detail)
    tenant = name + "tenant."
    yield from blind(tenant + "shade.", span, detail, args.swap, args.fold)
    if key in ("west", "lane"):
        yield from letters(tenant + "word.", args.swap, 2994, 161, 108)
    else:
        for i in (-1, 1):
            yield box(name + f"pinstripe{i}", "leaf", i * span / 4, 3000, 161, span * 0.26, 18, 21)
        yield box(name + "lozenge", "leaf", 0, 2999, 166, 174, 174, 49, 9, 45)
        yield box(name + "heart", "copper", 0, 2999, 201, 111, 111, 43, 8, 45)
        if detail:
            for i in (-1, 1):
                yield box(name + f"stud{i}", "leaf", i * 189, 2999, 171, 55, 55, 53, 7, 45)
    if key == "west":
        yield from blade(-span / 2, detail, args.swap)
    yield from display(tenant, span, detail, args.swap, 22 if args.lift and key == "west" else 0)


def blade(x, detail, swap):
    # A street-facing sign projects from the end post, clear of the roller.
    yield box("west.bracket", "dark", x, 3180, 638, 52, 63, 1220)
    yield box("west.collar", "leaf", x, 3180, 1220, 85, 96, 91)
    for i in (-1, 1):
        yield box(f"west.link{i}", "copper", x, 3035, 912 + i * 115, 28, 291, 32)
    pos = (x, 2660, 912)
    yield disk("west.tenant.blade", "marine" if swap else "claret", pos, -42, 42, 323, 14, "x", steps=24)
    yield pipe("west.rim", "leaf", pos, -52, 52, 322, 29, 6, "x", steps=24)
    for hand in (-1, 1):
        if swap:
            motif = [(-85, 151), (85, 151), (135, 0), (0, -192), (-135, 0)]
        else:
            motif = [(-166, 92), (126, 92), (74, -81), (-109, -81)]
        face = Frame.turn("y", hand * 90, at=pos)
        yield from face.carry([plate(f"west.tenant.logo{hand}", "leaf", motif, 40, 64, 7, steps=1)])
        if not swap and detail:
            yield from face.carry(
                [
                    pipe(f"west.tenant.cup{hand}", "leaf", (137, 26, 0), 41, 62, 68, 18, 4, steps=14),
                    box(f"west.tenant.dish{hand}", "leaf", -17, -123, 53, 331, 26, 22),
                ]
            )


def lantern(key, a, detail):
    yield box(key + "arm", "dark", a, 1810, 279, 73, 70, 339)
    profile = [(-628, 0), (-578, 55), (-473, 181), (-425, 158), (-121, 110), (-82, 139), (0, 0)]
    yield turn(key + "lamp", "lamp", (a, 1834, 435), profile, axis="down", steps=6)
    cap = [(-695, 0), (-576, 65), (-473, 188), (-442, 188), (-439, 0)]
    yield turn(key + "cap", "copper", (a, 1834, 435), cap, axis="down", steps=6)
    yield turn(
        key + "base",
        "dark",
        (a, 1834, 435),
        [(-135, 0), (-135, 130), (-86, 139), (17, 56), (17, 0)],
        axis="down",
        steps=6,
    )
    if detail:
        for j in range(6):
            c, s = cos(j * pi / 3), sin(j * pi / 3)
            bar = box(key + f"bar{j}", "dark", 0, 290, 0, 21, 364, 21, 4, -8)
            yield from Frame.turn("y", -60 * j, at=(a + c * 134, 1834, 435 + s * 134)).carry([bar])


def clock(detail):
    """Cast dial and an independent pair of hands, set to four o'clock."""
    pos = (0, 3930, 156)
    n = (20, 36, 64)[detail]
    for key, hue, lo, hi, r in [
        ("body", "dark", -310, 116, 655),
        ("rim", "leaf", 115, 192, 585),
        ("bezel", "copper", 191, 242, 543),
        ("face", "cream", 241, 255, 479),
    ]:
        yield disk("entry.clock." + key, hue, pos, lo, hi, r, 14, steps=n)
    for i in range(12):
        a = i * tau / 12
        yield box(
            f"entry.hour{i}",
            "dark",
            386 * sin(a),
            3930 + 386 * cos(a),
            425,
            38,
            122 if i % 3 == 0 else 78,
            29,
            3,
            -30 * i,
        )
    if detail == 2:
        yield pipe("entry.dial", "leaf", pos, 258, 271, 310, 14, 3, steps=64)
        for i in range(60):
            if i % 5:
                a = i * tau / 60
                yield box(
                    f"entry.tick{i}",
                    "copper",
                    417 * sin(a),
                    3930 + 417 * cos(a),
                    419,
                    12,
                    34,
                    17,
                    3,
                    -6 * i,
                )
    yield box("entry.minute", "dark", 0, 4070, 448, 39, 422, 29)
    yield box("entry.hour", "dark", 90, 3878, 474, 266, 61, 38, 8, -30)
    yield disk("entry.pin", "copper", pos, 320, 368, 56, 8, steps=12)


def entry(detail, swap):
    for hand in (-1, 1):
        key = f"entry.{hand}."
        x = hand * JAMB
        yield from Frame(at=(x, 0, 0)).carry(pilaster(key, detail))
        yield box(key + "return", "laurel", hand * 908, 1280, -209, 419, 2560, 402)
        yield box(key + "reveal", "mint", hand * 752, 1250, -265, 112, 2500, 364)
        yield box(key + "strike", "copper", hand * 687, 1190, -414, 63, 2380, 144)
        yield box(key + "cap", "leaf", hand * 696, 2150, -405, 110, 66, 167)
        yield from lantern(key + "lantern.", hand * 1025, detail)
        # Three stepped dies on the two shoulders of the clock.
        for i, w in enumerate([365, 286, 228]):
            yield box(key + f"die{i}", "mint" if i == 1 else "laurel", x, 3600 + i * 105, 0, w, 109, w)
        if detail:
            outline = [
                (-489, 0),
                (-410, 57),
                (-350, 113),
                (-293, 123),
                (-210, 76),
                (-131, 48),
                (-116, 86),
                (-62, 86),
                (-48, 110),
                (0, 110),
                (0, 0),
            ]
            yield turn(key + "finial", "leaf", (x, 3860, 0), outline, axis="down", steps=16)
    arch = [(980 * cos(t), 2020 + 690 * sin(t)) for t in np.linspace(0, pi, (9, 17, 33)[detail])]
    frame = [(-1110, 2020), *arch[::-1], (1110, 2020), (1110, 2890), (-1110, 2890)]
    yield plate("entry.arch", "laurel", frame, -366, 47, 10)
    fan = [(900 * cos(t), 2260 + 445 * sin(t)) for t in np.linspace(0, pi, (9, 17, 33)[detail])]
    yield plate("entry.fan", "lamp", fan, -254, -212, 3)
    yield box("entry.tie", "leaf", 0, 2221, -118, 1870, 87, 293)
    if detail:
        for i in range(-3, 4):
            yield box(
                f"entry.ray{i}",
                "copper",
                228 * sin(i * 0.34),
                2260 + 228 * cos(i * 0.34),
                -191,
                32,
                456,
                58,
                4,
                -i * 19,
            )
    yield box("entry.board", "dark", 0, 3042, 0, 2188, 524, 308)
    yield box("entry.tenant.name", "marine" if swap else "claret", 0, 3042, 171, 2110, 438, 49)
    yield from letters("entry.tenant.letter.", swap, 3042, 211, 151)
    for i in (-1, 1):
        yield box(f"entry.jewel{i}", "leaf", 759 * i, 3042, 204, 154, 154, 48, 9, 45)
    yield from clock(detail)


def inspect(model, record, bays):
    parts = dict(geometry(model, record))
    gaps = []
    for key, span, hand, frame in bays:
        name = key + ".tenant.tray"
        sill, tray = tree(parts[key + ".sill"]), tree(parts[name])
        for dx in (-1, 1):
            x = dx * (span / 2 - 246)
            ray = [frame.point((x, y, -228)) for y in (SILL - 44, SILL + 50)]
            sample = probe(sill, tray, *ray)
            if sample is None:
                raise ValueError(f"{name} support unknown. Restore the tray and sill.")
            if abs(sample.gap) > 0.01:
                raise ValueError(f"{name} gap {sample.gap:.2f} mm. Seat the tray at {SILL} mm.")
            gaps.append(sample.gap)
    # A low sample shelf can sit between walking rays. Keep even the
    # outer bounds of each triangle out of this straight rectangular aisle.
    low, high = (-600, 4.01, -1700), (600, 2105, 312)
    for name, triangles in parts.items():
        reach = (triangles.max(axis=1) >= low) & (triangles.min(axis=1) <= high)
        if reach.all(axis=1).any():
            raise ValueError(f"{name} reaches the 1.2 m entry envelope. Refit away from the aisle.")
    floor = tree(np.concatenate([v for k, v in parts.items() if k.startswith(("room.floor", "room.tile"))]))
    for x in range(-600, 601, 150):
        for z in range(-1700, 1, 100):
            ground = floor.ray_cast((x, 25, z), (0, -1, 0), 30)[0]
            if ground is None or abs(ground.y) > 4.01:
                raise ValueError(f"Entry floor missing at {x}, {z} mm. Refit the threshold.")
    print(f"{len(gaps)} tray samples within {max(map(abs, gaps)):.4f} mm. Entry envelope clear.")


def draw(args, level, detail):
    bays = list(wings(args.edit, args.inline))
    mounts = {"entry": (0, 0, 0), "till": (410, 1030, -2220)}
    parts = list(entry(detail, args.swap))
    if args.block:
        parts.append(box("entry.shelf", "wood", -670, 1140, -210, 280, 48, 260))
    ends = {}
    for key, span, hand, frame in bays:
        parts.extend(frame.carry(wing(key, span, hand, detail, args)))
        mounts[key] = frame.point((0, SILL, -237))
        x, _, z = frame.point((hand * span / 2, 0, 0))
        ends[hand] = (x, -z)
    parts.extend(shell(ends[-1], ends[1], args.inline, detail))
    model, record = encode(parts, mounts, level, palette=PAINT)
    inspect(model, record, bays)
    print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", record["sha256"])
    return model, record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="insert a west bay")
    parser.add_argument("--swap", action="store_true", help="bring in the stationer")
    parser.add_argument("--inline", action="store_true", help="unfold into a street frontage")
    parser.add_argument("--fold", action="store_true", help="draw up the blinds")
    parser.add_argument("--lift", action="store_true", help="demonstrate a misplaced tray")
    parser.add_argument("--block", action="store_true", help="project a shelf into the entrance")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    copies = {level: draw(args, level, d) for level, d in [("close", 2), ("play", 1), ("far", 0)]}
    write_pack(args.folder, "storefront", copies)
