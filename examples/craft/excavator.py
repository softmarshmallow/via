"""Kestrel 24. All dimensions in mm. The machine faces +X, cab on the +Z side."""

import argparse
import sys
from math import atan2, cos, degrees, dist, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import Frame, area, disk, inset, pipe, plate, rect, roundpath
from ship import spar

PAINT = {
    "sun": ("FFA918", 0.25, 0.31, None),
    "shade": ("DC620C", 0.31, 0.35, None),
    "ice": ("BCEBF1", 0.19, 0.18, None),
    "glass": ("5496A1", 0.38, 0.13, None, 0.52),
    "lagoon": ("067E80", 0.38, 0.34, None),
    "body": ("233447", 0.43, 0.38, None),
    "rubber": ("10161E", 0.12, 0.66, None),
    "graphite": ("788598", 0.38, 0.43, "turned"),
    "edge": ("BECFDB", 0.55, 0.35, "turned"),
    "steel": ("CBD8DD", 0.89, 0.20, None),
    "hazard": ("F33E19", 0.14, 0.18, None),
    "white": ("F9F2D4", 0.16, 0.30, None),
}
ROOT = (880, 1650)
WRIST = (5670, 1300)


def box(name, paint, pos, length, height, depth, b=6, angle=0):
    b = min(b, min(length, height, depth) / 3)
    return plate(
        name, paint, rect(0, 0, length, height), -depth / 2, depth / 2, b, pos=pos, yaw=angle, steps=1
    )


def inner(path, width):
    # The side plates are drawn in elevation. Keep the return inside
    # the boundary regardless of which direction the outline was traced.
    return inset(path if area(path) > 0 else path[::-1], width)


def circle(x, y, r, n=32):
    return [(x + r * cos(a * tau / n), y + r * sin(a * tau / n)) for a in range(n)]


def bolts(name, at, radius, count, size, paint="edge"):
    x, y, z = at
    for j, (a, b) in enumerate(circle(x, y, radius, count)):
        yield disk(f"{name}.{j}", paint, (a, b, z), 0, size, size, size / 6, steps=6)


def track(name, level):
    # Locate each shoe by distance round two straights and two half circles.
    # Top run moves forward. The outward normal is always the shoe's +Y.
    r, height = 440, 490
    # Twenty pitches on each flat, eight on each return. A 38 mm bar
    # offset keeps the outer corners above the floor at the first bend.
    pitch = tau * r / 16
    half = 10 * pitch
    close = level == "close"
    n = {"close": 32, "play": 16, "far": 12}[level]
    key = name + "."
    if level == "far":

        def outline(rad):
            arc = circle(half, height, rad, 24)
            return arc[-6:] + arc[:7] + circle(-half, height, rad, 24)[6:19]

        yield plate(key + "belt", "graphite", outline(490), -330, 330, 12, holes=[outline(381)], steps=1)
    else:
        for j in range(56):
            s = (j % 28 + 0.5) * pitch
            sign = 1 if j < 28 else -1
            arc = max(0, s - 2 * half) / r
            x = sign * (half + r * sin(arc) if arc else s - half)
            y = height + sign * r * cos(arc)
            seat = Frame.turn("z", (0 if sign == 1 else 180) - degrees(arc), at=(x, y, 0))
            k = key + f"shoe{j}"
            pad = [box(k, "graphite", (0, 0, 0), pitch - 11, 60, 660, 9)]
            for i in (-1, 0, 1) if close else (0,):
                pad.append(box(k + f".bar{i}", "edge", (i * 38, 40, 0), 16, 20, 649, 4))
            pad.append(box(k + ".chain", "body", (0, -45, 0), 127, 80, 350, 9))
            if close:
                pad.append(disk(k + ".pin", "edge", (0, -55, 0), 166, 188, 24, 3, steps=10))
                for side in (-1, 1):
                    pad.append(
                        disk(k + f".cap{side}", "body", (19, 30, side * 126), -10, 0, 14, 2, "down", 6)
                    )
            yield from seat.carry(pad)
    yield plate(
        key + "girder",
        "body",
        roundpath(
            [
                (-1690, 275),
                (-1150, 180),
                (1120, 180),
                (1690, 300),
                (1550, 612),
                (1120, 758),
                (-1160, 758),
                (-1640, 627),
            ],
            65,
            3,
        ),
        -224,
        224,
        26,
    )
    yield box(key + "sill", "graphite", (0, 634, 230), 2430, 80, 35)
    for i, x in enumerate([-half, half]):
        p = key + f"hub{i}"
        yield disk(p, "rubber", (x, height, 0), -157, 157, 365, 18, steps=n)
        yield disk(p + ".plate", "graphite", (x, height, 0), 155, 199, 313, 17, steps=n)
        yield pipe(p + ".lip", "edge", (x, height, 0), 186, 215, 308, 28, 5, steps=n)
        yield disk(p + ".boss", "body", (x, height, 0), 190, 258, 205 if i == 0 else 132, 10, steps=n)
        if level != "far":
            yield pipe(p + ".collar", "shade", (x, height, 0), 256, 265, 99, 20, 2, steps=n)
            yield from bolts(p + ".nut", (x, height, 259), 157 if i == 0 else 76, 12, 13)
        if close and not i:
            for j in range(20):
                tooth = box(f"{p}.lug{j}", "edge", (0, 362, 0), 59, 48, 286)
                yield from Frame.turn("z", j * 18, at=(x, height, 0)).carry([tooth])
    for i in range(8):
        x = -1085 + i * 310
        p = key + f"roller{i}"
        if level != "far":
            yield disk(p, "rubber", (x, 252, 0), -180, 181, 144, 6, steps=n)
        yield disk(p + ".hub", "graphite", (x, 252, 0), 172, 232, 97, 6, steps=n // 2)
        if level != "far":
            yield disk(p + ".cap", "edge", (x, 252, 0), 231, 247, 42, 4, steps=10)
            yield box(p + ".guard", "body", (x, 451, 246), 200, 230, 24, 8)
        if close:
            yield from bolts(p + ".guard.bolt", (x, 467, 258), 65, 4, 14)
    if level != "far":
        for i, x in enumerate((-932, 0, 932)):
            yield disk(key + f"return{i}", "graphite", (x, 762, 0), -140, 140, 87, 8, steps=n)


def chassis(level, wide):
    gauge = 1310 if wide else 1110
    for hand in (-1, 1):
        key = f"track.{hand}"
        # Turn the entire bank, including the exposed hub faces.
        bank = Frame.turn("y", 90 - hand * 90, at=(0, 0, hand * gauge))
        yield from bank.carry(track(key, level))
        for j, x in enumerate((-770, 770)):
            yield box(f"track.cross{hand}.{j}", "body", (x, 646, hand * 525), 419, 340, 2 * gauge - 630, 30)
    yield box("base.bed", "body", (0, 680, 0), 2330, 430, 1510, 60)
    for i, (lo, hi, r, m) in enumerate(
        [(850, 1010, 930, "graphite"), (1010, 1090, 866, "rubber"), (1090, 1170, 913, "edge")]
    ):
        yield disk(f"base.ring{i}", m, (0, 0, 0), -hi, -lo, r, 14, "down", 24 if level == "far" else 48)
    if level == "close":
        for j in range(60):
            at = (908 * cos(j * tau / 60), 1010, 908 * sin(j * tau / 60))
            yield disk(f"base.stud{j}", "steel", at, -28, 0, 16, 3, "down", 6)


def plan(name, paint, shape, low, high, bevel, radius, steps):
    stock = plate(name, paint, roundpath(shape, radius, max(steps, 2)), low, high, bevel, steps=min(2, steps))
    yield from Frame.turn("x", -90).carry([stock])


def house(level):
    steps = {"close": 5, "play": 3, "far": 1}[level]
    deck = [
        (-2150, -1200),
        (-1780, -1440),
        (1440, -1440),
        (1590, -1130),
        (1590, 1080),
        (1300, 1380),
        (-1810, 1380),
        (-2250, 1060),
        (-2380, 300),
        (-2330, -640),
    ]
    yield from plan("house.raft", "body", deck, 1160, 1410, 34, 190, steps)
    yield from plan("house.trim", "shade", deck, 1403, 1463, 10, 190, steps)
    tail = [
        (-2320, -590),
        (-2080, -1180),
        (-1680, -1380),
        (-1030, -1380),
        (-1030, 1320),
        (-1870, 1320),
        (-2240, 920),
        (-2390, 200),
    ]
    yield from plan("house.tail", "sun", tail, 1420, 2340, 60, 320, steps)
    yield from plan("house.belt", "body", inner(tail, -24), 1590, 2010, 18, 255, steps)
    yield box("house.diesel", "body", (-828, 1940, -312), 1450, 1040, 1770, 70)
    yield box("house.cowl", "sun", (-602, 1830, 962), 1000, 761, 825, 46)
    yield box("house.side", "body", (-605, 1840, 1371), 813, 535, 34, 15)
    yield box("house.latch", "edge", (-280, 1845, 1409), 52, 102, 68)
    yield box("house.tank", "sun", (569, 1830, -918), 1392, 781, 822, 51)
    yield box("house.hood", "sun", (-860, 2439, -408), 1183, 168, 1500, 45)
    yield box("house.blackout", "body", (-1390, 1790, 1403), 560, 380, 9, 3)
    if level == "far":
        yield disk("house.stack", "graphite", (-723, 0, -949), -3172, -2420, 75, 8, "down", 8)
        return
    for j in range(11):
        yield box(f"house.vent{j}", "graphite", (-673, 1625 + j * 42, 1401), 547, 17, 46, 4)
    # Swept rear stripes and a cut two-digit fleet number.
    for i in range(4):
        yield box(f"house.flash{i}", "white", (-1620 + i * 140, 1524, 1382), 64, 133, 10, 3, -27)
    for i, codes in enumerate(["abged", "fgbc"]):
        for code, x, y, length, angle in zip(
            "abcdefg",
            [0, 82, 82, 0, -82, -82, 0],
            [150, 75, -75, -150, -75, 75, 0],
            [159, 136, 136, 159, 136, 136, 159],
            [0, 90, 90, 0, 90, 90, 0],
        ):
            if code in codes:
                yield box(
                    f"house.type{i}.{code}",
                    "white",
                    (-1540 + i * 277 + x, 1790 + y, 1410),
                    length,
                    30,
                    12,
                    3,
                    angle,
                )
    for j in range(7):
        yield box(f"house.intake{j}", "graphite", (-830 + j * 107, 2524, -521), 49, 21, 955)
    yield disk("house.stack", "graphite", (-723, 0, -949), -2980, -2420, 76, 12, "down", 24)
    yield pipe("house.pipe", "rubber", (-723, 0, -949), -3172, -2970, 53, 14, 3, "down", 24)
    for i in range(4):
        yield disk(
            f"house.collar{i}", "edge", (-723, 0, -949), -2550 - i * 110, -2520 - i * 110, 83, 4, "down", 20
        )
    for i, x in enumerate((-1550, -1260)):
        yield box(f"house.lamp{i}", "hazard", (x, 2156, 1381), 163, 53, 32)
    for j in range(3):
        yield box(f"house.step{j}", "graphite", (665, 1030 + j * 108, 1515), 780, 42, 203)
        for x in [-1, 1]:
            yield box(f"house.tread{j}.{x}", "edge", (665, 1037 + j * 108, 1515 + x * 78), 777, 34, 16, 4)
    for i, x in enumerate((329, 1010)):
        yield box(f"house.ladder{i}", "body", (x, 1180, 1418), 45, 393, 70)
    guard = [
        (1250, 2210, -1160),
        (1250, 2780, -1160),
        (1170, 2870, -1160),
        (-160, 2870, -1160),
        (-265, 2760, -1160),
        (-265, 2240, -1160),
    ]
    yield spar("house.rail", "sun", guard, 24)
    yield box("house.rail.post", "sun", (486, 2535, -1160), 40, 692, 40)
    yield box("house.rail.mid", "sun", (492, 2545, -1160), 1512, 36, 36)


def cabin(level):
    # A six-sided side elevation. Glaze both openings and the raked front.
    contour = [(-124, 1455), (1500, 1455), (1500, 2110), (1230, 3160), (119, 3160), (-124, 2860)]
    window = [(63, 2008), (1370, 2008), (1370, 2104), (1141, 3043), (174, 3043), (63, 2813)]
    for i, z in enumerate((527, 1345)):
        key = f"cab.side{i}"
        yield plate(key, "body", contour, z - 43, z + 43, 15, holes=[window])
        yield plate(key + ".glass", "glass", window, z - 12, z + 12, 3, steps=1)
        yield box(key + ".bar", "body", (458, 2518, z), 58, 1078, 68)
    yield box("cab.back", "body", (-62, 2170, 931), 125, 1420, 840)
    yield box("cab.header", "body", (20, 2981, 932), 115, 417, 833, 16, -39)
    yield box("cab.roof", "sun", (669, 3183, 943), 1310, 111, 1000, 32)
    yield box("cab.visor", "rubber", (697, 3127, 943), 1318, 43, 1007)
    yield box("cab.front", "glass", (1362, 2637, 932), 24, 1073, 814, 6, 14.4)
    yield box("cab.knee", "glass", (1472, 1823, 938), 24, 619, 800)
    yield box("cab.break", "body", (1480, 2102, 940), 73, 65, 834)
    yield box("cab.paint", "sun", (658, 1721, 1390), 1512, 508, 32)
    yield box("cab.ribbon", "lagoon", (617, 1603, 1410), 1442, 103, 15)
    yield box("cab.threshold", "rubber", (742, 1507, 1427), 1107, 68, 54)
    yield box("cab.bench", "rubber", (503, 1699, 959), 400, 556, 452)
    yield box("cab.cushion", "graphite", (567, 1966, 955), 525, 133, 482, 43)
    yield box("cab.backrest", "body", (333, 2213, 950), 144, 629, 494, 48, 11)
    yield box("cab.headrest", "graphite", (256, 2573, 950), 123, 176, 311, 42)
    if level == "far":
        yield disk("cab.beacon", "hazard", (179, 0, 1223), -3422, -3228, 80, 12, "down", 8)
        return
    yield plate("cab.gasket", "rubber", inset(window, -32), 1386, 1401, 4, holes=[window])
    yield box("cab.lock", "body", (311, 1840, 1423), 126, 62, 40)
    yield box("cab.pull", "edge", (312, 1844, 1452), 100, 23, 26)
    yield box("cab.slide", "edge", (913, 2400, 1362), 773, 19, 33, 4)
    for i, x in enumerate([150, 1160]):
        yield spar(
            f"cab.rail{i}",
            "sun",
            [
                (x, 1620, 1400),
                (x, 1670, 1529),
                (x, 1720, 1542),
                (x, 2124, 1542),
                (x, 2180, 1520),
                (x, 2210, 1358),
            ],
            21,
        )
    for i, z in enumerate((643, 1244)):
        yield box(f"cab.console{i}", "body", (677, 2016, z), 526, 227, 140, 29)
        yield box(f"cab.lever{i}", "graphite", (856, 2203, z), 38, 210, 43, 9, -12)
        yield box(f"cab.stick{i}", "rubber", (876, 2312, z), 68, 131, 78, 23, 17)
        yield box(f"cab.toggle{i}", "hazard", (892, 2356, z), 60, 27, 84)
        yield box(f"cab.light{i}", "body", (1309, 3224, z), 184, 161, 256, 27)
        yield box(f"cab.beam{i}", "ice", (1406, 3227, z), 27, 109, 209)
        yield box(f"cab.pedal{i}", "graphite", (1150, 1535, 941 + (i - 0.5) * 174), 186, 38, 129, 9, 28)
        if level == "close":
            for j in range(3):
                yield box(f"cab.cage{i}.{j}", "body", (1425, 3227, z - 71 + j * 71), 16, 106, 12)
    if level == "close":
        for j in range(6):
            yield box(f"cab.guard{j}", "graphite", (1360, 2660, 597 + 134 * j), 19, 1006, 16, 4, 14.4)
        for i in range(2):
            yield box(f"cab.hinge{i}", "graphite", (1326, 1657 + 176 * i, 1419), 102, 37, 46)
            yield box(f"cab.slot{i}", "rubber", (535, 1838 - i * 45, 1408), 187, 17, 10)
        for i in range(3):
            yield box(f"cab.dash{i}", "white", (683, 1818 - 46 * i, 1410), 25, 22, 11)
    yield box("cab.hatch", "body", (582, 3243, 961), 747, 44, 592, 13)
    yield box("cab.sky", "lens", (583, 3264, 954), 644, 16, 523)
    yield disk("cab.beacon", "hazard", (179, 0, 1223), -3422, -3273, 80, 12, "down", 20)
    yield disk("cab.beacon.seat", "body", (179, 0, 1223), -3285, -3234, 102, 12, "down", 20)
    yield spar(
        "cab.arm",
        "graphite",
        [(1175, 3066, 1350), (1175, 2988, 1600), (1393, 2950, 1773), (1393, 2843, 1773)],
        15,
    )
    yield box("cab.mirror", "rubber", (1393, 2754, 1773), 77, 237, 191, 24)
    yield box("cab.mirror.glass", "steel", (1351, 2754, 1773), 15, 205, 165)
    yield spar("cab.wiper", "rubber", [(1526, 2099, 698), (1407, 2620, 886), (1412, 2678, 1220)], 13)


def joint(key, pos, r, half, level):
    n = 32 if level == "close" else 16
    yield disk(key, "graphite", (*pos, 0), -half, half, r, 5, steps=n)
    if level == "far":
        return
    for s in (-1, 1):
        end = (*pos, s * half)
        yield disk(key + f".end{s}", "edge", end, -14, 14, r * 0.69, 5, steps=n)
        if level == "close":
            yield from bolts(key + f".cap{s}", end, r * 0.52, 6, 11, "body")


def bucket(level, grade):
    # Side profile of a folded shell, open on the inboard side.
    width = 1010 if grade else 620
    cut = -701 if grade else -923
    base = -710 if grade else -877
    outside = [
        (-189, -213),
        (286, -217),
        (439, -354),
        (441, base + 247),
        (301, base + 43),
        (117, base),
        (cut, base),
    ]
    inside = [
        (cut, base + 66),
        (109, base + 66),
        (271, base + 100),
        (375, base + 259),
        (373, -384),
        (261, -283),
        (-189, -279),
    ]
    yield plate("bucket.fold", "graphite", outside + inside, -width, width, 12)
    yield box("bucket.edge", "edge", (cut, base + 18, 0), 168, 98, 2 * width + 78, 13)
    for s in (-1, 1):
        z = width * s
        p = f"bucket.wall{s}"
        yield plate(p, "shade" if grade else "sun", outside, z - 29, z + 29, 12)
        yield pipe(f"bucket.eye{s}", "sun", (0, 0, s * 228), -43, 43, 157, 91, 6, steps=32)
        # A real opening through the lug. The lower tang reaches the folded back.
        yield plate(
            f"bucket.ear{s}",
            "sun",
            roundpath([(-172, -251), (199, -251), (152, 33), (76, 142), (-79, 142), (-163, 48)], 53, 4),
            s * 228 - 32,
            s * 228 + 32,
            7,
            holes=[circle(0, 0, 106)],
        )
        if level != "far":
            yield plate(p + ".cheek", "body", inner(outside, 65), z + s * 34 - 10, z + s * 34 + 10, 4)
            yield plate(
                p + ".inlay",
                "shade" if grade else "sun",
                inner(outside, 96),
                z + s * 46 - 7,
                z + s * 46 + 7,
                3,
            )
            yield spar(p + ".rib", "edge", [(cut + 55, base + 46, z + s * 31), (-141, -263, z + s * 31)], 27)
        if level == "close":
            for i in range(4):
                yield disk(
                    p + f".rivet{i}", "edge", (-280 + i * 149, base + 171, z + s * 53), -9, 9, 21, 3, steps=8
                )
    if not grade:
        tooth = [(-207, -57), (148, -47), (155, 61), (-46, 47), (-215, -20)]
        for i in range(5):
            z = (i - 2) * 281
            yield plate(f"bucket.tooth{i}", "steel", tooth, z - 65, z + 65, 11, pos=(cut, base + 11, 0))
    elif level != "far":
        for i in range(11):
            yield disk(f"bucket.rivet{i}", "body", (cut, base + 80, 177 * (i - 5)), 0, 25, 16, 4, "down", 6)
    if level == "close":
        for j in range(-2, 3):
            yield spar(
                f"bucket.wear{j}",
                "edge",
                [
                    (408, -370, 223 * j),
                    (413, base + 254, 223 * j),
                    (290, base + 67, 223 * j),
                    (109, base + 19, 223 * j),
                    (cut + 214, base + 19, 223 * j),
                ],
                38,
            )


def ram(key, a, b, z, length, reach, level):
    # Only the exposed stroke yields. The barrel and head have fixed sections.
    span = dist(a, b)
    if not length + 180 <= span <= reach:
        raise ValueError(
            f"{key} cylinder needs {span:.1f} mm between pins. "
            f"Fit a stroke covering that distance or move the clevis ({length + 180} to {reach} mm)."
        )
    pose = Frame.turn("z", degrees(atan2(b[1] - a[1], b[0] - a[0])), at=(*a, z))
    n = 24 if level == "close" else 12
    local = [
        disk(key + ".barrel", "sun", (0, 0, 0), 49, length, 103, 11, "x", n),
        disk(key + ".rod", "steel", (0, 0, 0), length - 5, span - 45, 57, 6, "x", n),
        disk(key + ".seal", "body", (0, 0, 0), length - 42, length + 31, 119, 9, "x", n),
    ]
    for j, x in enumerate((0, span)):
        local.append(disk(key + f".lug{j}", "shade", (x, 0, 0), -97, 97, 126, 16, steps=n))
    if level != "far":
        for j, x in enumerate((109, 178, length - 188, length - 122)):
            local.append(disk(key + f".strap{j}", "graphite", (0, 0, 0), x - 17, x + 17, 112, 4, "x", n))
        local.append(
            spar(
                key + ".feed",
                "rubber",
                [(139, 98, 0), (205, 150, 0), (length - 231, 150, 0), (length - 135, 100, 0)],
                19,
            )
        )
    yield from pose.carry(local)


def reach(level, extra, short):
    # The forward end of the box section stretches. The elbow stays put.
    end = 4800 + extra
    path = [
        (680, 1650),
        (930, 2230),
        (2140, 4670),
        (2520, 4850),
        (end, 4880),
        (end + 130, 4580),
        (end - 20, 4500),
        (2780, 4120),
        (2410, 3800),
        (1190, 1520),
        (805, 1415),
    ]
    web = roundpath(path, 167, 2 if level == "far" else 5)
    yield plate("boom.web", "sun", web, -230, 230, 33)
    for hand in (-1, 1):
        key = f"boom.side{hand}"
        z = hand * 230
        if level != "far":
            yield plate(key, "shade", inner(web, 32), z - 11, z + 11, 7)
            yield plate(key + ".skin", "sun", inner(web, 54), z + hand * 12 - 8, z + hand * 12 + 8, 4)
        # Fleet livery follows the elbow and ends at the stick bearing.
        slash = [(2680, 4300), (2810, 4560), (end - 260, 4752), (end - 352, 4614)]
        yield plate(
            key + ".chevron",
            "body",
            slash,
            z + hand * (3 if level == "far" else 21) - 5,
            z + hand * (3 if level == "far" else 21) + 5,
            3,
        )
        if level != "far":
            for j in range(3):
                x = 3010 + j * 132
                yield plate(
                    key + f".mark{j}",
                    "white",
                    [
                        (x, 4410 + 20 * j),
                        (x + 54, 4418 + 20 * j),
                        (x + 118, 4550 + 12 * j),
                        (x + 65, 4546 + 12 * j),
                    ],
                    z + hand * 27 - 3,
                    z + hand * 27 + 3,
                    1,
                )
        if level == "close":
            # Twin steel lines terminate in arched black jumpers.
            for j in (0, 1):
                z = hand * (299 + j * 67)
                conduit = [
                    (952, 1950, z),
                    (1930, 4072, z),
                    (2170, 4490, z),
                    (2375, 4702, z),
                    (2780, 4760, z),
                    (end - 530, 4780, z),
                ]
                yield spar(key + f".line{j}", "graphite", conduit, 22, sides=12)
                yield spar(
                    key + f".jumper{j}",
                    "rubber",
                    [
                        (end - 530, 4780, z),
                        (end - 310, 4940, z),
                        (end - 75, 4965, z),
                        (end + 113, 4860, z),
                        (end + 234, 4545, z),
                        (end + 289, 4391, z),
                    ],
                    27,
                    sides=12,
                )
            for j in range(4):
                yield box(
                    key + f".tie{j}",
                    "body",
                    (1180 + j * 234, 2440 + j * 504, hand * 313),
                    125,
                    57,
                    169,
                    9,
                    65,
                )
            for j, x in enumerate((2960, 3450, end - 590)):
                yield box(key + f".clamp{j}", "body", (x, 4767, hand * 313), 46, 122, 167)
    yield from joint("boom.main", ROOT, 163, 471, level)
    yield from joint("boom.shoulder", (2560, 4140), 148, 532, level)
    top = (2610, 4980)
    yield plate(
        "boom.anchor",
        "sun",
        roundpath([(2270, 4690), (2540, 5090), (2690, 5090), (2910, 4740)], 70, 3),
        -158,
        158,
        14,
    )
    yield from joint("boom.top", top, 79, 206, level)
    yield from ram("stick", top, (end - 235, 5460), 0, 1510, 2290 if short else 2940, level)
    if level != "far":
        for j in range(3):
            z = -143 + j * 144
            # Rigid runs turn into slack jumpers near the stick.
            yield spar(
                f"boom.line{j}",
                "graphite",
                [
                    (756, 1861, z),
                    (854, 2207, z),
                    (2055, 4571, z),
                    (2143, 4730, z),
                    (2299, 4846, z),
                    (2520, 4908, z),
                    (end - 445, 4947, z),
                ],
                28,
            )
            yield spar(
                f"boom.loop{j}",
                "rubber",
                [
                    (end - 445, 4947, z),
                    (end - 304, 5060, z),
                    (end - 226, 5200, z),
                    (end - 36, 5267, z),
                    (end + 152, 5177, z),
                    (end + 226, 5000, z),
                    (end + 277, 4830, z),
                ],
                32,
            )
        for j in range(4):
            yield box(f"boom.band{j}", "graphite", (1098 + j * 247, 2673 + j * 488, 0), 174, 63, 399, 10, 63)
    yield from Frame(at=(extra, 0, 0)).carry(stick(level))


def stick(level):
    web = roundpath(
        [
            (4408, 5475),
            (4537, 5600),
            (4688, 5530),
            (5089, 4834),
            (5221, 4451),
            (5770, 1415),
            (5726, 1212),
            (5558, 1215),
            (4550, 4490),
            (4384, 5304),
        ],
        133,
        4,
    )
    yield plate("stick.web", "sun", web, -157, 157, 21)
    yield from joint("stick.pivot", (4800, 4675), 133, 300, level)
    yield from joint("stick.top", (4565, 5460), 79, 218, level)
    for s in (-1, 1):
        z = s * 156
        if level == "far":
            continue
        yield plate(f"stick.cheek{s}", "shade", inner(web, 24), z - 8, z + 8, 6)
        yield plate(f"stick.skin{s}", "sun", inner(web, 44), z + s * 9 - 6, z + s * 9 + 6, 4)
        yield spar(
            f"stick.hose{s}",
            "body",
            [
                (5006, 4821, z),
                (5116, 4536, z),
                (5211, 4022, z),
                (5450, 2850, z),
                (5540, 2300, z),
                (5665, 1871, z),
            ],
            23,
        )
        if level == "close":
            # Terminate both hose ends at the stick's distribution block.
            yield box(f"stick.union{s}", "graphite", (5088, 4404, s * 243), 153, 118, 315, 15, -73)
            for i, y in enumerate([3970, 3440, 2910, 2380]):
                yield box(f"stick.buckle{s}.{i}", "edge", (5191 + 106 * i, y, s * 187), 116, 43, 89, 8, 12)
            yield box(f"stick.reflector{s}", "white", (5260, 2570, s * 175), 71, 315, 19, 6, 13)

    yield plate(
        "stick.boss",
        "sun",
        roundpath([(4910, 4250), (5180, 4830), (5400, 4720), (5330, 4510), (5050, 4070)], 103),
        -151,
        151,
        12,
    )
    yield from ram("curl", (5290, 4650), (6070, 1740), 0, 1927, 3300, level)
    for i, p in enumerate([(5290, 4650), (6070, 1740), (5500, 1910), (5805, 1084)]):
        yield from joint(f"curl.pin{i}", p, 76, 299, level)
    for s in (-1, 1):
        z = s * 207
        for j, a in enumerate([(5500, 1910), (5805, 1084)]):
            dx, dy = 6070 - a[0], 1740 - a[1]
            yield box(
                f"curl.arm{s}.{j}",
                "body",
                (a[0] + dx / 2, a[1] + dy / 2, z),
                dist(a, (6070, 1740)) + 102,
                146,
                64,
                24,
                degrees(atan2(dy, dx)),
            )
    yield disk("stick.pin", "steel", (*WRIST, 0), -305, 305, 63, 5, steps=32)


def check_wrist(model, record):
    parts = dict(geometry(model, record))
    pin = tree(parts["stick.pin"])
    x, y, _ = record["mounts"]["wrist"]["at_mm"]
    gaps = []
    for side in (-1, 1):
        ear = tree(parts[f"bucket.eye{side}"])
        z = side * 228
        for dx, dy in [(88, 0), (-88, 0), (0, 88), (0, -88)]:
            sample = probe(pin, ear, (x, y, z), (x + dx, y + dy, z))
            if sample is None or abs(sample.gap - 3) > 0.15:
                value = "unknown" if sample is None else f"{sample.gap:.2f} mm"
                raise ValueError(
                    f"bucket.eye{side} wrist gap {value}. Centre the bore on the 63 mm pin for 3 mm clearance."
                )
            gaps.append(sample.gap)
    for hand in (-1, 1):
        foot = min(q[:, :, 1].min() for k, q in parts.items() if k.startswith(f"track.{hand}."))
        if abs(foot) > 0.01:
            raise ValueError(f"Track {hand} reaches {foot:.3f} mm. Refit the tread bars to the floor.")
    return gaps


def draw(args):
    extra = 780 if args.edit else 0
    # Rotate the working group around the fixed root, not the world origin.
    axes = Frame.turn("z", args.lift)
    offset = np.subtract((*ROOT, 0), axes.point((*ROOT, 0)))
    lift = Frame(axes.rotation, offset)
    wrist = (WRIST[0] + extra, WRIST[1], 0)
    mounts = {"ring": (0, 1100, 0), "root": (*ROOT, 0), "wrist": lift.point(wrist)}
    clevis = lift.point((2560, 4140, 0))[:2]
    copies = {}
    for level in ("close", "play", "far"):
        parts = [*chassis(level, args.wide), *house(level), *cabin(level)]
        for side in (-1, 1):
            parts.extend(ram(f"lift{side}", (1408, 1470), clevis, side * 375, 1850, 3480, level))
        parts.extend(lift.carry(reach(level, extra, args.short)))
        socket = Frame(at=(wrist[0] + (8 if args.misfit else 0), wrist[1], 0))
        parts.extend(lift.carry(socket.carry(bucket(level, args.swap))))
        model, record = encode(parts, mounts, level, palette=PAINT)
        gaps = check_wrist(model, record)
        print(
            level,
            len(parts),
            "parts",
            sum(len(p.faces) for p in parts),
            "triangles",
            f"wrist {min(gaps):.3f} to {max(gaps):.3f} mm",
        )
        copies[level] = model, record
    write_pack(args.folder, "excavator", copies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="extend the box boom 780 mm")
    parser.add_argument("--swap", action="store_true", help="fit the grading bucket")
    parser.add_argument("--wide", action="store_true", help="increase gauge 400 mm")
    parser.add_argument("--lift", type=int, choices=range(11), default=0, help="raise boom in degrees")
    parser.add_argument("--misfit", action="store_true", help="displace the bucket in its socket")
    parser.add_argument("--short", action="store_true", help="retain the short-stroke cylinder")
    draw(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
