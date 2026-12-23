"""Marlin 28. Draw independent modules, then test a transfer in millimetres."""

import argparse
import sys
from math import cos, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from changes import load as read_copy
from export import encode, write_pack
from fit import Joints, crossings, geometry, probe, tree
from shapes import Frame, disk, pipe, plate, rect, roundpath, spar, turn

PAINT = {
    "enamel": ("048383", 0.25, 0.29, None),
    "shade": ("064950", 0.36, 0.33, None),
    "signal": ("FFAD19", 0.24, 0.28, None),
    "orange": ("ED581D", 0.32, 0.32, None),
    "cream": ("FFF1C8", 0.15, 0.39, None),
    "rubber": ("222530", 0.04, 0.73, None),
    "tyre": ("343543", 0.08, 0.72, None),
    "stock": ("3E515E", 0.56, 0.46, "turned"),
    "rim": ("ACBFC6", 0.70, 0.35, "turned"),
    "seat": ("353D46", 0.03, 0.64, None),
    "lamp": ("D3F7FF", 0.28, 0.11, None),
    "oak": ("EAB680", 0.05, 0.73, "turned"),
    "pine": ("F4CE97", 0.04, 0.72, "turned"),
    "berry": ("BA2D39", 0.21, 0.38, None),
}
PIVOT = (820, 380, 0)
HEEL = 1100
LOAD = 1170
SEAT = 128
INSERT = SEAT - 18
SHELF = 850
BAY = 2250


def box(name, paint, pos, w, h, depth, b=6, angle=0):
    return plate(
        name,
        paint,
        rect(0, 0, w, h),
        -depth / 2,
        depth / 2,
        min(b, w / 3, h / 3, depth / 3),
        pos=pos,
        yaw=angle,
        steps=1,
    )


def wheel(key, r, d):
    # Keep even a skewed lug within the pitch of the smaller steering wheel.
    n = [16, 28, 48][d]
    tyre = [
        (-116, r * 0.51),
        (-116, r - 65),
        (-105, r - 35),
        (-84, r - 16),
        (84, r - 16),
        (105, r - 35),
        (116, r - 65),
        (116, r * 0.51),
        (-116, r * 0.51),
    ]
    if d:
        for j in range(n):
            for s in (-1, 1):
                keyway = Frame.turn("z", 360 * j / n)
                tread = box(f"{key}.lug{j}.{s}", "tyre", (0, 0, 0), r * 3.85 / n, 24, 96, 5)
                yield from keyway.carry(Frame.turn("y", s * 5, (0, r - 12, 49 * s)).carry([tread]))
    else:
        tyre[3:5] = [(-84, r), (84, r)]
    yield turn(key + ".tyre", "rubber", (0, 0, 0), tyre, steps=n, smooth=True)
    radius = r * 0.55
    yield disk(key + ".rim", "rim", (0, 0, 0), -110, 110, radius, 12, steps=n)
    yield pipe(key + ".lip", "cream", (0, 0, 0), 98, 130, radius, 20, 5, steps=n)
    yield disk(key + ".hub", "stock", (0, 0, 0), 109, 140, r * 0.31, 6, steps=n)
    yield disk(key + ".cap", "signal", (0, 0, 0), 138, 155, r * 0.18, 5, steps=n)
    if d:
        for i in range(6):
            x = r * 0.38 * cos(tau * i / 6)
            y = r * 0.38 * sin(tau * i / 6)
            yield disk(f"{key}.port{i}", "shade", (x, y, 0), 108, 115, r * 0.047, 2, steps=10)
        for j in range(8):
            x, y = r * 0.239 * cos(tau * j / 8), r * 0.239 * sin(tau * j / 8)
            yield disk(f"{key}.bolt{j}", "rim", (x, y, 0), 138, 154, 12, 2, steps=6)
        for i in range(2):
            yield pipe(f"{key}.bead{i}", "tyre", (0, 0, 0), 111, 118, radius + 14 + i * 14, 6, 1, steps=n)


def flank(side, d):
    k = "body." + side
    # Folded side panel between the two wheel wells.
    outline = [
        (-762, 225),
        (64, 225),
        (105, 513),
        (53, 720),
        (-336, 727),
        (-463, 880),
        (-743, 904),
        (-900, 597),
        (-783, 433),
    ]
    yield plate(k + ".sill", "shade", roundpath(outline, 45), 395, 543, 18)
    yield box(k + ".step", "stock", (-337, 355, 551), 667, 72, 142, 15)
    yield box(k + ".edge", "signal", (-337, 357, 623), 645, 21, 7)
    yield box(k + ".mat", "rubber", (-337, 405, 532), 608, 31, 163)
    if d:
        for j in range(14):
            yield box(f"{k}.grip{j}", "tyre", (-615 + j * 42, 424, 541), 19, 8, 130, 3)
    for name, x, r in [("drive", 436, 338), ("steer", -1070, 252)]:
        key = f"{name}.{side}"
        yield from Frame(at=(x, r, 484)).carry(wheel(key, r, d))
        # Cover the wheel crown with a pressed return.
        upper = [(x + (r + 58) * cos(a), r + (r + 58) * sin(a)) for a in np.linspace(0.32, 2.82, 17)]
        lower = [(x + (r + 25) * cos(a), r + (r + 25) * sin(a)) for a in np.linspace(2.82, 0.32, 17)]
        yield plate(k + "." + name, "stock", upper + lower, 335, 615, 6, steps=1)
    yield box(k + ".apron", "enamel", (383, 760, 455), 574, 100, 246, 25)
    yield box(k + ".reflector", "cream", (546, 761, 581), 140, 28, 9)
    panel = [(-1444, 610), (-676, 610), (-473, 954), (-1340, 1012), (-1476, 891)]
    yield plate(k + ".cover", "enamel", roundpath(panel, 66), 388, 562, 11)
    yield box(k + ".stripe", "signal", (-1031, 689, 565), 681, 45, 11, 4)
    yield box(k + ".line", "cream", (-1031, 651, 565), 669, 10, 10, 3)
    yield box(k + ".intake", "shade", (-1234, 826, 565), 303, 184, 15)
    for j in range(4):
        yield box(f"{k}.vent{j}", "stock", (-1234, 768 + j * 39, 576), 268 - j * 11, 20, 23)
    if d:
        for j, digit in enumerate(("abged", "abcdefg")):
            for code, x, y, w, h in zip(
                "abcdefg",
                [0, 40, 40, 0, -40, -40, 0],
                [86, 43, -43, -86, -43, 43, 0],
                [92, 19, 19, 92, 19, 19, 92],
                [18, 69, 69, 18, 69, 69, 18],
            ):
                if code in digit:
                    yield box(
                        f"{k}.fleet{j}.{code}",
                        "cream",
                        (-879 + (j * 125 + x - 60) * (1 if side == "right" else -1), 841 + y, 566),
                        w,
                        h,
                        9,
                    )
    yield box(k + ".post", "shade", (-918, 1520, 483), 109, 1130, 93, 14, -7)
    yield box(k + ".guard", "signal", (420, 1423, 485), 70, 1288, 76, 11, 8)
    yield spar(
        k + ".grip",
        "stock",
        [(400, 1000, 485), (287, 1054, 485), (248, 1341, 485), (342, 1413, 485)],
        17,
        start=(0, 0, 1),
    )
    yield box(k + ".headlamp", "stock", (401, 1954, 481), 135, 137, 176, 24)
    yield box(k + ".glass", "lamp", (470, 1954, 481), 28, 100, 135, 12)
    yield box(k + ".marker", "orange", (-991, 1952, 489), 57, 112, 152, 14)
    # Quick disconnect behind a hinged side panel and a recessed tread below.
    yield box(k + ".service", "enamel", (-365, 551, 546), 592, 188, 31, 11)
    yield box(k + ".slot", "shade", (-407, 554, 562), 363, 116, 22)
    yield box(k + ".socket", "rubber", (-163, 552, 566), 108, 119, 27)
    yield disk(k + ".stop", "berry", (-163, 552, 579), 0, 39, 38, 8, steps=16)
    yield box(k + ".mirror", "stock", (327, 1735, 635), 93, 203, 80, 18, -5)
    yield box(k + ".silver", "rim", (279, 1735, 635), 12, 167, 64)
    yield spar(k + ".stay", "rubber", [(383, 1696, 484), (342, 1696, 626)], 16)
    if d:
        for i in range(3):
            yield box(k + f".cool{i}", "stock", (-407, 519 + i * 35, 575), 330, 16, 23)
            yield box(k + f".chevron{i}", "cream", (201 + i * 50, 759, 579), 25, 70, 9, 3, -30)
        for i in range(4):
            yield box(k + f".grille{i}", "stock", (493, 1916 + i * 26, 481), 10, 6, 145)
        for i, (x, y, z) in enumerate(
            [(-1380, 686, 574), (-710, 905, 570), (-643, 554, 568), (-88, 554, 568)]
        ):
            yield disk(k + f".catch{i}", "rim", (x, y, z), -9, 6, 11, 2, steps=6)
        yield box(k + ".plaque", "stock", (-941, 1581, 531), 87, 233, 7, 3, -7)
        for i in range(4):
            yield box(k + f".bar{i}", "signal", (-951 + i * 7, 1660 - i * 53, 537), 74, 31, 6, 2, 21)


def truck(d):
    yield box("body.pan", "stock", (-365, 406, 0), 2130, 374, 708, 45)
    yield box("body.deck", "rubber", (-129, 642, 0), 1313, 115, 1038, 26)
    # Rounded counterweight and rear stop with inset tail lamps.
    yield box("body.ballast", "signal", (-1305, 582, 0), 568, 790, 795, 118)
    yield box("body.bumper", "shade", (-1583, 376, 0), 101, 188, 878, 38)
    yield box("body.hood", "enamel", (-976, 803, 0), 953, 387, 960, 70)
    yield box("body.hood.top", "shade", (-1020, 1007, 0), 845, 64, 948, 26, -3)
    yield box("body.tail", "shade", (-1570, 765, 0), 80, 172, 870, 29)
    for side, s in [("right", 1), ("left", -1)]:
        for p in flank(side, d):
            if s < 0:
                p.points[:, 2] *= -1
                p.normals[:, 2] *= -1
                p.faces = p.faces[:, ::-1]
                p.at = (*p.at[:2], -p.at[2])
                if p.rotation is not None:
                    mirror = np.diag([1, 1, -1])
                    p.rotation = tuple(map(tuple, mirror @ p.rotation @ mirror))
            yield p
        yield box("tail." + side, "berry", (-1610, 765, s * 314), 36, 88, 171, 13)
    yield from cab(d)


def cab(d):
    # A slatted overhead guard, open front and cut rear screen.
    yield box("cage.front", "signal", (348, 2078, 0), 140, 94, 1160, 24)
    yield box("cage.rear", "signal", (-995, 2078, 0), 136, 94, 1160, 24)
    for i, z in enumerate([-530, -322, -161, 0, 161, 322, 530]):
        edge = abs(z) == 530
        yield box(
            f"cage.rib{i}",
            "signal" if edge else "stock",
            (-320, 2074, z),
            1260,
            97 if edge else 55,
            95 if edge else 49,
            14,
        )
    yield box("cage.visor", "shade", (238, 2049, 0), 117, 59, 932)
    for i in range(3):
        yield box(f"cage.shade{i}", "enamel", (-820 + 213 * i, 2122, 0), 202, 10, 946, 3)
    for i, (h, r, colour) in enumerate(
        [(20, 75, "rubber"), (28, 62, "stock"), (88, 54, "orange"), (19, 42, "signal")]
    ):
        y = (2124, 2144, 2172, 2260)[i]
        yield disk(f"beacon.{i}", colour, (-928, y, 323), -h, 0, r, 6, "down", [10, 16, 24][d])
    yield box("chair.base", "stock", (-477, 802, 0), 580, 236, 628, 34)
    yield box("chair.slide", "rubber", (-478, 938, 0), 548, 66, 510, 15)
    yield box("chair.pad", "seat", (-454, 1028, 0), 538, 153, 540, 68, -4)
    yield box("chair.back", "seat", (-735, 1285, 0), 143, 545, 537, 63, 11)
    yield box("chair.head", "rubber", (-793, 1550, 0), 152, 175, 361, 61, 10)
    if d:
        for i in range(6):
            yield box(f"chair.channel{i}", "rubber", (-678 - i * 12, 1155 + i * 60, 0), 48, 51, 339, 18, 11)
        for s in [-1, 1]:
            yield box(f"chair.cheek{s}", "rubber", (-463, 1085, s * 218), 438, 95, 112, 40)
            yield box(f"chair.pivot{s}", "stock", (-575, 1105, s * 296), 84, 330, 61, 20, 13)
            yield box(f"chair.arm{s}", "seat", (-401, 1257, s * 300), 463, 70, 97, 29)
            yield disk(f"chair.pin{s}", "rim", (-572, 1051, s * 331), -8, 8, 36, 5, steps=16)
    yield box("control.cowl", "shade", (384, 930, 0), 314, 484, 805, 49, 8)
    yield box("control.panel", "stock", (310, 1164, 0), 227, 105, 697, 20, 16)
    yield spar("control.stem", "stock", [(295, 1059, -121), (66, 1402, -121)], 37)
    steering = Frame.turn("z", 34, (66, 1402, -121))
    rim = [(17 * cos(a), 173 - 17 * sin(a)) for a in np.linspace(0, tau, [6, 8, 12][d] + 1)]
    yield from steering.carry(
        [
            turn("control.wheel", "rubber", (0, 0, 0), rim, "down", [16, 28, 40][d], smooth=True),
            disk("control.hub", "stock", (0, 0, 0), -22, 32, 54, 6, "down", 16),
            disk("control.horn", "signal", (0, 0, 0), -30, -20, 31, 4, "down", 16),
        ]
    )
    for i in range(3):
        a = tau * i / 3
        yield from steering.carry(
            [spar(f"control.spoke{i}", "stock", [(0, 0, 0), (169 * cos(a), 0, 169 * sin(a))], 15)]
        )
        yield spar(
            f"control.handle{i}", "rim", [(305, 1145, 136 + i * 63), (153, 1310 - i * 22, 136 + i * 63)], 9
        )
        yield disk(
            f"control.knob{i}",
            ["orange", "signal", "rubber"][i],
            (153, 1310 - i * 22, 136 + i * 63),
            -32,
            31,
            26,
            11,
            "down",
            12,
        )
        if d:
            yield box(f"control.pedal{i}", "stock", (114, 752, -231 + i * 183), 166, 47, 104, 12, 22)
    if d:
        for i in range(4):
            yield box(
                f"control.key{i}",
                "signal" if i == 0 else "enamel",
                (252, 1207, -285 + 62 * i),
                73,
                19,
                39,
                4,
                16,
            )
        yield box("chair.buckle", "berry", (-411, 1149, 287), 48, 58, 65)
        for s in (-1, 1):
            yield spar(f"chair.reel{s}", "stock", [(-684, 1030, s * 248), (-427, 1153, s * 286)], 13)
        for j in range(6):
            yield box(f"hood.vent{j}", "rubber", (-1361 + 61 * j, 1058 - 3.2 * j, 0), 29, 21, 576, 7, -3)


def mast(d, lift):
    # Pivot-relative guide. The inner slide rises at half carriage travel.
    yield box("mast.tie", "stock", (0, 1705, 0), 135, 117, 976)
    yield box("mast.trunnion", "stock", (-81, 0, 0), 246, 192, 1042, 39)
    for s in (-1, 1):
        z = 418 * s
        k = f"mast.{s}"
        yield box(k + ".web", "stock", (0, 752, z), 96, 2062, 41)
        for x in (-64, 64):
            yield box(k + f".flange{x}", "shade", (x, 752, z), 32, 2062, 126)
        yield box(k + ".slide", "rim", (15, 781 + lift, 330 * s), 98, 2056, 43)
        yield box(k + ".guide", "stock", (84, 781 + lift, 319 * s), 40, 2056, 97)
        yield disk(k + ".axle", "signal", (0, 0, 510 * s), -28, 28, 76, 9, steps=16)
        yield disk(k + ".ram", "stock", (27, 0, s * 220), -1003, 204, 51, 8, "down", [8, 16, 24][d])
        yield disk(k + ".rod", "rim", (27, 0, s * 220), -1672 - lift, -992, 32, 4, "down", [8, 12, 24][d])
        yield disk(k + ".seal", "signal", (27, 0, s * 220), -1041, -973, 59, 5, "down", 12)
        yield disk(k + ".sheave", "stock", (29, 1650 + lift, s * 220), -36, 36, 107, 9, steps=20)
        yield disk(k + ".boss", "rim", (29, 1650 + lift, s * 220), -45, 45, 51, 7, steps=16)
        yield box(k + ".chain", "rubber", (135, 1031 + 1.5 * lift, s * 220), 28, 1250 - lift, 51)
        yield box(k + ".return", "rubber", (-77, 961 + lift / 2, s * 220), 26, 1376 + lift, 51)
        if d:
            # Flexible service runs are redrawn for this lift. No hose dynamics.
            for j in (0, 1):
                x = -89 - 31 * j
                z = s * 449
                line = [
                    (x, 90, z),
                    (x, 947 + lift, z),
                    (x + 29, 1041 + lift, z),
                    (x + 92, 1068 + lift, z),
                    (x + 163, 1037 + lift, z),
                    (x + 196, 951 + lift, z),
                    (x + 196, 319 + 2 * lift, z),
                    (126, 253 + 2 * lift, z),
                ]
                yield spar(k + f".hose{j}", "rubber", line, 12, start=(0, 0, 1))
                for y in (107, 163):
                    yield disk(k + f".collar{j}.{y}", "rim", (x, y, z), -25, 25, 15, 4, "down", 10)
        if d == 2:
            for j in range(int((1210 - lift) // 43)):
                yield box(k + f".pin{j}", "rim", (135, 1620 + lift - j * 43, s * 220), 39, 22, 57)
    yield box("mast.crosshead", "stock", (7, 1769 + lift, 0), 122, 83, 644, 10)


def carriage(d, spread, shift):
    # Local origin on top of the fork heel. Space the shoes without stretching them.
    yield box("head.beam", "stock", (-111, 220, 0), 95, 120, 1114, 12)
    yield box("head.bar", "stock", (-112, 682, 0), 96, 123, 1118, 12)
    if shift:
        yield box("head.slider", "signal", (-113, 465, 0), 82, 182, 982, 14)
        yield spar("head.piston", "rim", [(-61, 461, -436), (-61, 461, 428)], 29)
        yield spar("head.ram", "stock", [(-61, 461, -378), (-61, 461, 104)], 56)
    yield box("head.crown", "signal", (-76, 1144, 0), 72, 76, 1183, 12)
    for j in range(-4, 5):
        if d or j % 2 == 0:
            yield box(f"head.fence{j}", "stock", (-74, 924.75, 105 * j), 26, 362.5, 25)
    for word, sign in [("left", -1), ("right", 1)]:
        k = "head." + word
        z = spread * sign
        yield box(k + ".post", "signal", (-76, 605, 554 * sign), 74, 1002, 69, 10)
        yield box(k + ".hanger", "stock", (-142, 453, 340 * sign), 92, 566, 132)
        for h in [222, 669]:
            yield disk(k + f".roller{h}", "rim", (-181, h, sign * 349), -43, 43, 54, 7, steps=16)
            yield box(k + f".hook{h}", "rim", (-58, h, z), 71, 146, 138, 9)
        half = 67 if shift else 54
        outline = [
            (-44, 727),
            (9, 727),
            (9, 19),
            (39, 0),
            (1020, 0),
            (1020, -13),
            (861, -42),
            (0, -42),
            (-44, 6),
        ]
        yield plate(k + ".blade", "stock", outline, -half, half, 5, pos=(0, 0, z))
        yield box(k + ".lock", "signal", (-32, 769, z), 104, 58, 94, 10)
        if d:
            yield box(k + ".stripe", "orange", (-4, 546, z), 30, 41, 2 * half + 6)


def pallet(d, steel, drums, jam, stop):
    # Three stringers, two entry tunnels and five separate deck boards.
    for i, z in enumerate([-486, 0, 486]):
        yield box(f"load.stringer{i}", "enamel" if steel else "oak", (500, 76, z), 1000, 104, 105, 8)
    for i, x in enumerate([106, 500, 894]):
        yield box(f"load.foot{i}", "stock" if steel else "pine", (x, 12, 0), 154, 24, 1094)
    # Replace the lower stop on one skid without moving its deck or marker.
    height = 56 if jam else 19
    yield box("load.brace", "stock", (106, 24 + height / 2, 243), 49, height, 378, 4)
    if stop:
        # A raised stop on the middle runner, 400 mm beyond the first brace.
        yield box("load.stop", "stock", (506, 52, -243), 49, 56, 378, 4)
    for j in range(5):
        x = 100 + 200 * j
        yield box(f"load.deck{j}", "rim" if steel else "pine", (x, SEAT + 15, 0), 190, 30, 1100, 4)
        if d == 2:
            for z in [-486, 0, 486]:
                yield disk(f"load.deck{j}.fix{z}", "stock", (x, 158, z), -2, 1, 8, 1, "down", 8)
    if steel:
        for s in [-1, 1]:
            yield box(f"load.channel{s}", "enamel", (500, 80, s * 545), 995, 111, 19)
            for h in (34, 121):
                yield box(f"load.return{s}.{h}", "signal", (500, h, s * 552), 989, 17, 17)
    if drums:
        for x in [261, 739]:
            for z in [-258, 258]:
                k = f"load.drum{x}.{z}"
                yield disk(k, "berry", (x, 158, z), -724, 0, 219, 16, "down", [12, 24, 36][d])
                for n, h in enumerate([170, 395, 648, 873]):
                    yield pipe(
                        f"{k}.rib{n}",
                        "cream" if n in (1, 2) else "stock",
                        (x, h, z),
                        -13,
                        13,
                        228,
                        20,
                        4,
                        "down",
                        [12, 24, 36][d],
                    )
                yield disk(k + ".bung", "rim", (x + 147, 883, z), -16, 4, 27, 4, "down", 12)
        return
    # The ties end at the lid. The top bands support the next case.
    for i, h in enumerate((158, 158 + 398 + 8)):
        k = f"load.case{i}"
        yield box(k, "pine" if i else "oak", (500, h + 199, 0), 907, 398, 973, 14)
        for j, y in enumerate((h + 39, h + 359)):
            yield box(f"{k}.band{j}", "oak" if i else "pine", (500, y, 0), 937, 76, 992, 9)
        for j, x in enumerate((167, 833)):
            for s in [-1, 1]:
                yield box(f"{k}.tie{j}.{s}", "shade", (x, h + 200, s * 496), 48, 396, 15, 4)
                if d:
                    yield box(f"{k}.clasp{j}.{s}", "rim", (x, h + 87, s * 507), 66, 46, 13)
            yield box(f"{k}.top{j}", "shade", (x, h + 402, 0), 48, 8, 1007)
        for s in (-1, 1):
            yield box(f"{k}.label{s}", "cream", (603, h + 207, 488 * s), 279, 181, 10)
            for x in (546, 657):
                yield plate(
                    f"{k}.up{x}.{s}",
                    "berry",
                    [(-13, -53), (13, -53), (13, 4), (40, 4), (0, 59), (-40, 4), (-13, 4)],
                    -3,
                    3,
                    1,
                    pos=(x, h + 205, s * 494),
                )
            if d:
                for n in range(2):
                    yield box(
                        f"{k}.joint{n}.{s}",
                        "oak" if i else "stock",
                        (500, h + 162 + 74 * n, s * 486),
                        881,
                        5,
                        4,
                    )
        for j in range(2):
            yield box(f"{k}.batten{j}", "pine" if i else "oak", (966, h + 199, -310 + 620 * j), 38, 379, 83)
        brace = box(k + ".diagonal", "pine" if i else "oak", (0, 0, 0), 36, 77, 609, 5)
        yield from Frame.turn("x", 26 if i else -26, (973, h + 199, 0)).carry([brace])
        if d:
            for j, z in enumerate((-310, 310)):
                for end in (48, 345):
                    yield disk(f"{k}.nail{j}.{end}", "stock", (984, h + end, z), -2, 6, 9, 2, "x", 8)


def rack(d, drop=False):
    # Standalone bay. The pallet feet land on two beams, leaving the tunnels clear.
    for j, x in enumerate([106, 894]):
        y = SHELF - 78 - (30 if drop and j else 0)
        yield box(f"rack.beam{j}", "orange", (x, y, 0), 178, 156, 1570, 12)
        for s in (-1, 1):
            k = f"rack.{j}.{s}"
            yield box(k, "enamel", (x, 1147, s * 808), 135, 2106, 106)
            yield box(k + ".foot", "signal", (x, 47, s * 808), 218, 94, 186)
            yield box(k + ".edge", "signal", (x, SHELF - 70, s * 867), 152, 192, 21)
            if d:
                for i in range(16):
                    yield box(k + f".slot{i}", "shade", (x, 184 + i * 122, s * 861), 33, 61, 13)
    for s in (-1, 1):
        for i in range(3):
            yield box(
                f"rack.brace{s}.{i}", "stock", (500, 404 + i * 638, s * 808), 928, 61, 64, 6, (-1) ** i * 39
            )
        yield box(f"rack.top{s}", "enamel", (500, 2150, s * 808), 785, 90, 95)


# Truck advance, fork top, backward tilt, pallet advance and pallet bottom.
# Snapshots share the same pickup, deck and beam dimensions.
POSES = {
    "approach": (-1100, INSERT, 0, 0, 0),
    "insert": (0, INSERT, 0, 0, 0),
    "seat": (0, SEAT, 0, 0, 0),
    "lift": (0, SEAT + 370, 0, 0, 370),
    "carry": (0, SEAT + 370, 5, 0, 370),
    "place": (BAY, SEAT + SHELF + 125, 0, BAY, SHELF + 125),
    "deposit": (BAY, SEAT + SHELF, 0, BAY, SHELF),
    "withdraw": (BAY - 1100, INSERT + SHELF, 0, BAY, SHELF),
}


def transfer(head, load, level):
    """Probe independently exported components before either one is tilted."""
    for name in [
        "load.brace",
        *(f"load.stringer{i}" for i in range(3)),
        *(f"load.foot{i}" for i in range(3)),
        *(f"load.deck{i}" for i in range(5)),
    ]:
        if name not in load:
            raise ValueError(f"{level} entry unknown. Restore {name}.")
    parts = {k: v + [LOAD, 0, 0] for k, v in load.items()}
    parts.update((k, v + [HEEL, SEAT, 0]) for k, v in head.items())
    at_seat = Joints(parts, level)
    blades = ("head.left.blade", "head.right.blade")
    for key in blades:
        if key not in parts:
            raise ValueError(f"{level} entry unknown. Restore {key}.")
        blade = parts[key]
        z = (blade[:, :, 2].min() + blade[:, :, 2].max()) / 2
        for j in (0, 3):
            x = LOAD + 100 + j * 200
            at_seat.require_gap(
                key,
                f"load.deck{j}",
                (x, 96, z),
                (x, 143, z),
                target=0,
                tolerance=0.02,
                remedy="Restore the blade and deck bearing.",
            )
        if key == "head.right.blade":
            x = LOAD + 106
            brace = probe(tree(parts["load.brace"]), tree(blade), (x, 30, z), (x, 102, z))
            if brace is None:
                raise ValueError(f"{level} gap unknown. Restore load.brace under the right blade.")
            if brace.gap <= 0:
                raise ValueError(f"{level} load.brace gap {brace.gap:.2f} mm. Lower the stop.")
            print(level, f"seated brace clearance {brace.gap:.2f} mm")

    # Lower both blades before advancing. The first repair depends on travel order.
    advances = range(-1100, 1, 50)
    poses = [Frame(at=(x, INSERT - SEAT, 0)) for x in advances]
    pairs = [(blade, name) for blade in blades for name in load]
    hit = next(crossings(parts, level, pairs=pairs, poses=poses), None)
    if hit:
        raise ValueError(
            f"{level} entry at {advances[hit.pose]} mm. {hit.moving} crosses {hit.fixed} despite seated contact. "
            "Lower the obstruction or refit the entry tunnel."
        )
    print(level, f"four bearing samples and {len(poses)} entry poses clear")


def inspect_pose(args, model, receipt):
    """Check the actual grouped copy, including the tilted carrying pose."""
    faces = dict(geometry(model, receipt))
    check = Joints(faces, receipt["level"])
    advance, height, angle, run, bottom = POSES[args.pose]
    if advance == run:
        frame = Frame.turn("z", angle, receipt["mounts"]["heel"]["at_mm"])
        for side, s in [("left", -1), ("right", 1)]:
            for j in (0, 3):
                x = LOAD - HEEL + 100 + 200 * j
                z = s * (345 if args.edit else 270)
                check.require_gap(
                    f"head.{side}.blade",
                    f"load.deck{j}",
                    frame.point((x, -29, z)),
                    frame.point((x, SEAT + bottom - height + 14, z)),
                    target=SEAT + bottom - height,
                    tolerance=0.02,
                    remedy="Refit the deck in the fork frame.",
                )
    if run == BAY:
        for i, dx in enumerate((106, 894)):
            x = LOAD + run + dx
            for z in (-398, 398):
                check.require_gap(
                    f"rack.beam{i}",
                    f"load.foot{i * 2}",
                    (x, SHELF - 60, z),
                    (x, bottom + 12, z),
                    target=bottom - SHELF,
                    tolerance=0.02,
                    remedy="Level the two rack beams.",
                )
    for axle in ("drive", "steer"):
        for side in ("left", "right"):
            low = min(t[:, :, 1].min() for k, t in faces.items() if k.startswith(f"{axle}.{side}."))
            if abs(low) > 0.02:
                raise ValueError(f"{axle}.{side} bottom {low:.2f} mm. Match axle height to tread radius.")


def draw(args, level, d):
    spread = 345 if args.edit else 270
    advance, height, angle, run, bottom = POSES[args.pose]
    shoes = list(carriage(d, spread, args.swap))
    goods = list(pallet(d, args.steel, args.drums, args.jam, args.stop))
    if args.part == "pallet":
        return goods, {"seat": (0, SEAT, 0)}
    if args.part == "carriage":
        return shoes, {"heel": (0, 0, 0)}
    if args.part == "rack":
        return list(rack(d)), {"shelf": (106, SHELF, 0)}

    def delivered(parts):
        return dict(geometry(*encode(parts, {}, level, palette=PAINT)))

    transfer(delivered(shoes), delivered(goods), level)
    frame = Frame.turn("z", angle, at=(advance + PIVOT[0], PIVOT[1], 0))
    heel = (HEEL - PIVOT[0], height - PIVOT[1], 0)
    load = (LOAD + run - advance - PIVOT[0], bottom - PIVOT[1], 0)
    parts = list(Frame(at=(advance, 0, 0)).carry(truck(d)))
    parts.extend(frame.carry(mast(d, (height - INSERT) / 2)))
    parts.extend(frame.carry(Frame(at=heel).carry(shoes)))
    parts.extend(frame.carry(Frame(at=load).carry(goods)))
    if run == BAY:
        parts.extend(Frame(at=(LOAD + BAY, 0, 0)).carry(rack(d, args.drop)))
    return parts, {"heel": frame.point(heel), "cargo": frame.point(load), "axle": (436 + advance, 338, 0)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="spread the forks")
    parser.add_argument("--swap", action="store_true", help="fit the side-shifting head")
    parser.add_argument("--steel", action="store_true", help="use the steel skid")
    parser.add_argument("--drums", action="store_true", help="load drums in place of chests")
    parser.add_argument("--jam", action="store_true", help="leave the entry brace raised")
    parser.add_argument("--stop", action="store_true", help="block the left tunnel at the middle runner")
    parser.add_argument("--drop", action="store_true", help="lower the rear rack beam at deposit")
    parser.add_argument(
        "--check-load", type=Path, help="check a separate pallet against the given carriage folder"
    )
    parser.add_argument("--part", choices=["carriage", "pallet", "rack"])
    parser.add_argument("--pose", choices=POSES, default="carry")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.stop and args.part not in (None, "pallet"):
        parser.error("The stop belongs to the pallet. Include the load.")
    if args.drop and (args.part or args.pose != "deposit"):
        parser.error("Use --drop with a complete --pose deposit drawing.")
    if args.check_load:
        if (
            args.part
            or args.pose != "carry"
            or args.edit
            or args.swap
            or args.steel
            or args.drums
            or args.jam
            or args.stop
        ):
            parser.error("Use CARRIAGE --check-load PALLET alone. Rebuild edits first.")
        for level in ("close", "play", "far"):
            pair = []
            for folder in (args.folder, args.check_load):
                receipt = read_copy(folder, level)
                pair.append(dict(geometry((folder / (level + ".glb")).read_bytes(), receipt)))
            head, load = pair
            if not all(k.startswith("head.") for k in head) or not all(k.startswith("load.") for k in load):
                parser.error("Supply standalone carriage and pallet folders in that order.")
            transfer(head, load, level)
        return
    copies = {}
    for level, d in [("close", 2), ("play", 1), ("far", 0)]:
        parts, mounts = draw(args, level, d)
        copies[level] = encode(parts, mounts, level, palette=PAINT)
        if not args.part:
            inspect_pose(args, *copies[level])
        print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles")
    write_pack(args.folder, args.part or "forklift", copies)


if __name__ == "__main__":
    main()
