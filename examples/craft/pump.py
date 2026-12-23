"""Tideway No. 8. A pair of centrifugal lift pumps on one frame, in millimetres."""

import argparse
import sys
from dataclasses import dataclass
from math import cos, pi, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import Frame, disk, grid, pipe, plate, rect, turn
from ship import spar

PAINT = {
    "lagoon": ("118C8E", 0.28, 0.33, "turned"),
    "suction": ("226DA0", 0.28, 0.36, "turned"),
    "chalk": ("F2E3C0", 0.21, 0.43, "turned"),
    "safety": ("FFB722", 0.24, 0.35, "turned"),
    "oxide": ("DE391E", 0.28, 0.31, "turned"),
    "deep": ("123146", 0.43, 0.42, "turned"),
    "steel": ("697A83", 0.64, 0.49, "turned"),
    "concrete": ("737D82", 0.04, 0.86, None),
    "copper": ("ED8948", 0.69, 0.35, "turned"),
}

# One pump is drawn on its own X origin. The manifold ends are stationary.
INTAKE = (430, 1720)
OUTLET = (2600, -1120)
AXLE = 1030
NECK = 320
CASE = 250
LOW, HIGH = 1540, 2070
SEAL = 4


@dataclass(frozen=True)
class Detail:
    sides: int
    bend: int
    bolts: bool
    trim: bool


LEVELS = {
    "close": Detail(32, 12, True, True),
    "play": Detail(20, 7, False, True),
    "far": Detail(12, 4, False, False),
}


def box(name, finish, at, w, h, d, edge=5, yaw=0):
    b = min(edge, min(w, h, d) * 0.32)
    return plate(name, finish, rect(0, 0, w, h), -d / 2, d / 2, b, pos=at, yaw=yaw, steps=1)


def tube(name, finish, route, normal, radius, bend, detail):
    """Open ends run into fittings. Only planar right angles are used here."""
    path = np.array(route, float)
    lengths = np.linalg.norm(np.diff(path, axis=0), axis=1)
    cuts = np.full(len(lengths), 2 * bend)
    cuts[[0, -1]] = bend
    if radius >= bend or np.any(lengths <= cuts):
        raise ValueError(f"{name} needs space for {bend} mm bends. Lengthen the tangent runs.")
    tangents = np.diff(path, axis=0) / lengths[:, None]
    rings = [(path[0], tangents[0])]
    for corner, a, b in zip(path[1:-1], tangents[:-1], tangents[1:], strict=True):
        centre = corner + (b - a) * bend
        for theta in np.linspace(0, pi / 2, detail.bend + 1):
            position = centre + (sin(theta) * a - cos(theta) * b) * bend
            rings.append((position, cos(theta) * a + sin(theta) * b))
    rings.append((path[-1], tangents[-1]))
    # Each ring keeps the same clocking relative to the bend plane.
    t = np.linspace(0, tau, detail.sides + 1)[:, None]
    rows = [p + radius * (np.cos(t) * normal + np.sin(t) * np.cross(axis, normal)) for p, axis in rings]
    return grid(name, finish, rows, row_first=False, smooth_seams=True)


def bolt_circle(name, at, pitch, count, radius=14):
    x, y, z = at
    for j in range(count):
        a = (j + 0.5) * tau / count
        point = (x + pitch * cos(a), y + pitch * sin(a), z)
        yield disk(f"{name}.{j}", "nickel", point, 0, radius, radius, 1, steps=6)


def dial(name, at, detail, reading):
    n = detail.sides
    yield disk(name + ".rim", "brass", at, -32, 12, 113, 5, steps=n)
    yield disk(name + ".face", "chalk", at, 12, 16, 97, 2, steps=n)
    yield pipe(name + ".lip", "ink", at, 14, 26, 107, 11, 2, steps=n)
    if detail.bolts:
        for j in range(25):
            angle = 210 - 10 * j
            a = angle * pi / 180
            colour = "oxide" if j >= 20 else "ink"
            yield box(
                f"{name}.tick{j}",
                colour,
                (at[0] + 75 * cos(a), at[1] + 75 * sin(a), at[2] + 17),
                22 if j % 4 == 0 else 10,
                4,
                2,
                yaw=angle,
            )
    if detail.trim:
        yield plate(
            name + ".needle", "oxide", [(-15, -8), (82, 0), (-15, 8)], 19, 22, 0.25, pos=at, yaw=reading
        )
        yield disk(name + ".nut", "ink", at, 22, 30, 13, 1, steps=8)


def pump(key, r, detail):
    """Volute, ring of cover fasteners and concentric inlet reducer."""
    n = detail.sides
    centre = (0, AXLE, CASE)
    scroll = []
    for a in np.linspace(0, tau * 0.97, n):
        radius = 325 + 112 * a / tau
        scroll.append((radius * cos(a), radius * sin(a)))
    yield plate(key + "scroll", "lagoon", scroll, -192, 192, 26, pos=centre)
    yield disk(key + "back", "deep", centre, -220, -175, 300, 13, steps=n)
    yield disk(key + "lid", "ocean", centre, 192, 227, 332, 12, steps=n)
    yield turn(
        key + "throat",
        "lagoon",
        centre,
        [(227, 0), (227, 293), (251, 284), (283, 225), (337, 198), (337, 0)],
        steps=n,
    )
    yield pipe(key + "bead", "brass", centre, 227, 236, 307, 12, 3, steps=n)
    if detail.bolts:
        yield from bolt_circle(key + "stud", (0, AXLE, CASE + 227), 314, 16, 12)
    for side in (-1, 1):
        foot = key + f"foot{side}"
        yield box(foot, "ocean", (side * 204, 520, CASE), 113, 500, 298, 14)
        yield box(foot + ".plate", "lagoon", (side * 204, 300, CASE), 224, 60, 388)
        if detail.trim:
            web = [(136, 314), (324, 314), (277, 929), (144, 920)]
            yield plate(
                foot + ".web", "lagoon", [(x * side, y) for x, y in web], -33, 33, 5, pos=(0, 0, CASE)
            )

    if detail.trim:
        for j in range(8):
            angle = tau * j / 8
            radial = (249 * cos(angle), AXLE + 249 * sin(angle), CASE + 253)
            yield box(key + f"gusset{j}", "lagoon", radial, 63, 20, 44, 5, 45 * j)
        # Pressure taps and a take-off from the casing to the gauge.
        yield disk(key + "union", "bronze", (-162, 1491, CASE), -37, 37, 60, 5, "down", 8)
        yield disk(key + "union.nut", "nickel", (-162, 1582, CASE), -27, 27, 49, 4, "down", 6)
        yield disk(key + "relief", "copper", (0, AXLE, CASE + 296), -23, 23, 218, 5, steps=n)
    yield disk(key + "collar", "steel", centre, 320, 362, 235, 6, steps=n)
    yield disk(key + "band", "nickel", centre, 362, 399, 235, 6, steps=n)
    if detail.bolts:
        yield from bolt_circle(key + "clamp", (0, AXLE, CASE + 399), 213, 12)
    yield turn(
        key + "reducer",
        "suction",
        centre,
        [(399, 0), (399, 191), (416, 191), (478, r), (490, r), (490, 0)],
        steps=n,
    )
    yield tube(
        key + "inlet",
        "suction",
        [(0, AXLE, 740), (0, AXLE, 1000), (0, 430, 1000), (0, *INTAKE)],
        (1, 0, 0),
        r,
        214,
        detail,
    )
    yield disk(key + "socket", "suction", (0, *INTAKE), -278, -94, r + 31, 12, steps=n)
    if detail.trim:
        yield disk(key + "sleeve", "steel", (0, *INTAKE), -316, -268, r + 35, 7, steps=n)
        yield disk(key + "stripe", "chalk", (0, *INTAKE), -264, -218, r + 35, 6, steps=n)
        for j, y in enumerate([665, 795]):
            yield disk(key + f".ring{j}", "nickel", (0, y, 1000), -10, 10, r + 9, 3, "down", n)

    # Pressure take-off on the low side of the valve.
    yield disk(key + "tap", "brass", (-162, 1535, CASE), -110, 202, 36, 4, "down", n)
    yield box(key + "tap.shoe", "lagoon", (-162, 1390, CASE), 123, 147, 153)
    yield disk(key + "tap.tube", "brass", (-162, 1736, CASE), -20, 165, 34, 5, steps=n)
    yield from dial(key + "dial", (-162, 1736, CASE + 154), detail, 41 if key == "west." else 72)


def valve(key, powered, lifted, detail):
    n = detail.sides
    p = (NECK, (LOW + HIGH) / 2, CASE)
    yield disk(key + "body", "deep", p, -244, 244, 126, 12, "down", n)
    yield disk(key + "bulb", "ocean", p, -149, 149, 166, 35, "down", n)
    yield disk(key + "stem", "steel", p, 119, 331, 89, 7, steps=n)
    for name, y in [("bottom", LOW + SEAL + 26 + (12 if lifted else 0)), ("top", HIGH - SEAL - 26)]:
        yield pipe(key + name, "steel", (NECK, y, CASE), -26, 26, 201, 81, 4, "down", n)
    if powered:
        yield box(key + "actuator", "safety", (NECK, p[1], CASE + 348), 397, 273, 230, 27)
        yield box(key + "sash", "ink", (NECK, p[1], CASE + 387), 403, 278, 21, 7)
        yield disk(key + "rotor", "oxide", (NECK, p[1], CASE + 463), -12, 27, 94, 6, steps=n)
        yield box(key + "switch", "chalk", (NECK, p[1], CASE + 496), 142, 24, 20, yaw=30)
        if detail.trim:
            for j in range(7):
                yield box(
                    key + f"cool{j}", "safety", (NECK + 45 * (j - 3), p[1] + 140, CASE + 308), 20, 45, 138
                )
    else:
        hub = (NECK, p[1], CASE + 360)
        yield disk(key + "bush", "brass", p, 302, 395, 48, 6, steps=n)
        yield pipe(key + "wheel", "oxide", hub, -20, 20, 192, 41, 15, steps=n)
        for j in range(3):
            yield box(key + f"spoke{j}", "oxide", hub, 339, 23, 27, yaw=60 * j + 14)
        yield disk(key + "cap", "nickel", hub, 31, 58, 33, 2, steps=6)


def delivery(key, moved, powered, lifted, crowd, detail):
    n = detail.sides
    yield disk(key + "neck", "lagoon", (NECK, 1346, CASE), -176, 176, 124, 8, "down", n)
    yield tube(
        key + "delivery",
        "chalk",
        [(NECK, HIGH, CASE), (NECK, OUTLET[0], CASE), (NECK, *OUTLET)],
        (1, 0, 0),
        124,
        255,
        detail,
    )
    yield disk(key + "tee", "chalk", (NECK, *OUTLET), 89, 288, 161, 9, steps=n)
    yield disk(key + "ferrule", "copper", (NECK, *OUTLET), 258, 308, 178, 5, steps=n)
    for label, y, sign in [("lower", LOW, 1), ("upper", HIGH, -1)]:
        yield pipe(key + label, "nickel", (NECK, y - sign * 26, CASE), -26, 26, 201, 81, 4, "down", n)
        yield pipe(key + label + ".seal", "ink", (NECK, y + sign * 2, CASE), -2, 2, 199, 77, 1, "down", n)
        if detail.bolts:
            frame = Frame.turn("x", -90, (NECK, y + sign * 2, CASE))
            yield from frame.carry(bolt_circle(key + label + ".bolts", (0, 0, 54), 174, 10))
            yield from frame.carry(bolt_circle(key + label + ".nuts", (0, 0, -68), 174, 10))
    yield from valve(key + "valve.", powered, lifted, detail)
    if moved:
        end = NECK + (830 if crowd else 570)
        path = [(NECK, 1410, CASE), (end, 1410, CASE), (end, 2220, CASE), (NECK, 2220, CASE)]
        yield tube(key + "bypass", "copper", path, (0, 0, 1), 54, 140, detail)
        for j, h in enumerate([1410, 2220]):
            yield disk(key + f"tap{j}", "brass", (NECK + 142, h, CASE), -58, 58, 82, 6, "x", n)
        yield disk(key + "bleed", "bronze", (end, 1790, CASE), -106, 106, 81, 5, "down", n)
        yield disk(key + "bleed.key", "brass", (end, 1790, CASE), 52, 136, 36, 4, steps=12)
        yield box(key + "bleed.handle", "oxide", (end - 57, 1790, CASE + 133), 216, 40, 33)


def motor(key, powered, detail):
    # Both drives use the same shaft and front feet. The taller fins
    # stop below the grating even when the longer casing reaches it.
    n = detail.sides
    at = (0, AXLE, 0)
    start = -1550 if powered else -1240
    paint = "oxide" if powered else "deep"
    end = -342
    centre = (start + end) / 2
    yield disk(key + "body", paint, at, start, end, 288, 22, steps=n)
    yield disk(key + "shaft", "nickel", at, end, 63, 64, 5, steps=n)
    yield disk(key + "coupling", "safety", at, -285, -61, 153, 14, steps=n)
    if detail.trim:
        for j in range(8):
            yield disk(key + f"rib{j}", "safety", at, -270 + 26 * j, -254 + 26 * j, 162, 3, steps=16)
        count = 28 if detail.bolts else 16
        for j in range(count):
            a = j * tau / count
            yield box(
                key + f"fin{j}",
                paint,
                (301 * cos(a), AXLE + 301 * sin(a), centre),
                62,
                18,
                end - start - 65,
                5,
                360 * j / count,
            )
    yield disk(key + "rotor", "steel", at, end - 32, end + 44, 308, 12, steps=n)
    yield disk(key + "fan", "steel" if powered else "lagoon", at, start - 148, start + 26, 319, 32, steps=n)
    yield disk(key + "screen", "ink", at, start - 158, start - 140, 260, 7, steps=n)
    if detail.trim:
        for j in range(-6, 7):
            yield box(
                key + f"vent{j}",
                "steel",
                (0, AXLE + 37 * j, start - 157),
                2 * (264**2 - (j * 37) ** 2) ** 0.5,
                17,
                22,
            )
    for i, z in enumerate([start + 159, end - 100]):
        yield box(key + f"foot{i}", "deep", (0, 530, z), 493, 520, 130, 7)
        yield box(key + f"foot{i}.pad", "steel", (0, 296, z), 672, 52, 204)
    yield box(key + "pickup", "steel", (-265, 1172, -651), 213, 235, 300, 15)
    yield box(key + "pickup.lid", "chalk", (-370, 1172, -651), 41, 262, 314, 7)
    if detail.trim:
        for j, x in enumerate([-483, -551]):
            # Cables descend in the XY plane into the pair of steel conduits.
            line = [(-352, 1150 + 68 * j, -651), (x, 1150 + 68 * j, -651), (x, 238, -651)]
            yield tube(key + f"cable{j}", "ink", line, (0, 0, 1), 24, 85, detail)
            yield disk(key + f"plug{j}", "copper", (-420, 1150 + 68 * j, -651), -40, 28, 30, 3, "x", 12)
            yield disk(key + f"sleeve{j}", "steel", (x, 263, -651), -94, 94, 31, 4, "down", 12)
            yield spar(key + f"conduit{j}", "steel", [(x, 210, -651), (x, 210, -1811)], 29)
            for i, z in enumerate([-780, -1260, -1714]):
                yield box(key + f"clip{j}.{i}", "deep", (x, 196, z), 66, 112, 49)
    if powered:
        yield box(key + "junction", "oxide", (0, 1323, -885), 367, 190, 497, 16)
        yield box(key + "junction.lid", "chalk", (0, 1424, -885), 387, 28, 517)


def bank(key, moved, powered, lifted, crowd, detail):
    r = 157 if moved else 133
    yield box(key + "skid", "deep", (0, 205, -516), 847, 130, 2214, 17)
    for side in (-1, 1):
        yield box(key + f"strip{side}", "safety", (side * 418, 233, -516), 24, 34, 2133)
    yield from pump(key, r, detail)
    yield from delivery(key, moved, powered, lifted, crowd, detail)
    yield from motor(key + "drive.", powered, detail)


def manifold(key, yz, tint, detail):
    """Open header ends. Branches terminate inside their headers."""
    n = detail.sides
    axis = (0, *yz)
    yield pipe(key + "run", tint, axis, -2696, 2696, 185, 34, 5, "x", n)
    # A bound plate stands proud of the curved pipe. The arrow reads
    # towards the outlet on the delivery line and inwards on the intake.
    for side in (-1, 1):
        name = key + str(side)
        colour = "deep" if yz == OUTLET else "chalk"
        fill = "chalk" if yz == OUTLET else "suction"
        y, z = yz
        # Keep the tags clear of both tee positions.
        if yz == INTAKE:
            x = -1630 if side < 0 else 1690
        else:
            x = -1450 if side < 0 else 380
        for sign in (-1, 1):
            cx = x + sign * 196
            yield pipe(name + f".tape{sign}", colour, (cx, y, z), -20, 20, 193, 16, 4, "x", n)
        yield box(name + ".label", colour, (x, y, z + 194), 446, 162, 23, 7)
        d = 1 if yz == OUTLET else -side
        arrow = [(-148, -19), (55, -19), (55, -59), (148, 0), (55, 59), (55, 19), (-148, 19)]
        yield plate(name + ".flow", fill, [(d * u, v) for u, v in arrow], 205, 214, 1, pos=(x, y, z))
        if detail.bolts:
            for k in (-1, 1):
                yield disk(name + f".screw{k}", "nickel", (x + k * 196, y, z + 206), -1, 10, 14, 2, steps=6)
        x = side * 2728
        yield pipe(name + ".flange", "nickel", (x, *yz), -32, 32, 268, 117, 7, "x", n)
        yield pipe(name + ".collar", "steel", (x - 78 * side, *yz), -49, 49, 212, 39, 6, "x", n)
        if detail.trim:
            frame = Frame.turn("y", 90 * side, (x + 32 * side, *yz))
            yield from frame.carry(bolt_circle(name + ".stud", (0, 0, 0), 228, 12, 18))
    for j, x in enumerate([-2070, -224, 2200]):
        y, z = yz
        yield pipe(key + f"clamp{j}", "steel", (x, y, z), -62, 62, 212, 36, 5, "x", n)
        if detail.trim:
            yield pipe(key + f"seam{j}", "brass", (x, y, z), -9, 9, 215, 13, 4, "x", n)
            for sign in (-1, 1):
                yield box(key + f"lug{j}.{sign}", "steel", (x, y + 50, z + sign * 200), 147, 46, 65)
        if yz == INTAKE:
            yield box(key + f"cradle{j}", "deep", (x, 203, z), 203, 126, 244)
            yield box(key + f"cradle{j}.pad", "steel", (x, 171, z), 314, 62, 460)
        else:
            # Yoke bears on a cross arm from the deck stanchion.
            yield box(key + f"stand{j}", "deep", (x, 1925, z), 104, 1025, 103)
            yield box(key + f"arm{j}", "steel", (x, 1440, -1330), 112, 81, 550)
            yield box(key + f"saddle{j}", "steel", (x, y - 197, z), 171, 64, 232)


def platform(detail):
    """Grating, perimeter rails and access ladder on the west end."""
    for j, z in enumerate([-1458, -2110]):
        yield box(f"deck.girder{j}", "deep", (0, 1440, z), 5330, 123, 90)
        yield box(f"deck.toe{j}", "safety", (0, 1553, z), 5330, 118, 21)
        for i, x in enumerate([-2580, -270, 2560]):
            key = f"deck.post{j}.{i}"
            yield box(key, "steel", (x, 767, z), 108, 1254, 108)
            yield box(key + ".pad", "deep", (x, 171, z), 210, 62, 198)
    if detail.trim:
        for j in range(77 if detail.bolts else 39):
            x = -2622 + j * (69 if detail.bolts else 138)
            yield box(f"deck.grate{j}", "steel", (x, 1516, -1784), 23 if detail.bolts else 60, 36, 674, 2)
        for j in range(5):
            yield box(f"deck.tie{j}", "steel", (0, 1510, -1528 - j * 128), 5290, 30, 21, 2)
    else:
        yield box("deck.sheet", "steel", (0, 1516, -1784), 5280, 36, 674)
    for i, x in enumerate([-2610, -1310, 0, 1310, 2610]):
        yield box(f"rail.post{i}", "safety", (x, 2060, -2110), 47, 1095, 47)
    for h in [2050, 2584]:
        yield spar(f"rail.rear{h}", "safety", [(-2633, h, -2110), (2633, h, -2110)], 23)
        for s in (-1, 1):
            yield spar(f"rail.side{h}.{s}", "safety", [(s * 2610, h, -2110), (s * 2610, h, -1480)], 23)
    for x in [-2610, -1990, 2610]:
        yield box(f"rail.leg{x}", "safety", (x, 2064, -1480), 46, 1084, 46)
        if x < 0:
            yield box(f"ladder.side{x}", "safety", (x, 1345, -1294), 43, 2410, 68)
            yield box(f"ladder.head{x}", "safety", (x, 2542, -1392), 42, 66, 265)
            yield box(f"ladder.tab{x}", "steel", (x, 1450, -1395), 52, 70, 240)
    for j in range(5):
        yield box(f"ladder.step{j}", "steel", (-2300, 354 + 290 * j, -1294), 608, 39, 127)


def switchboard(detail):
    yield box("switch.post", "steel", (2530, 430, 126), 234, 580, 171)
    yield box("switch.shoe", "deep", (2530, 185, 126), 477, 90, 424)
    yield box("switch.box", "chalk", (2530, 1330, 165), 660, 1250, 518, 24)
    yield box("switch.gasket", "ink", (2530, 1330, 427), 633, 1199, 34)
    yield box("switch.hatch", "chalk", (2530, 1330, 451), 633, 1199, 40, 12)
    yield box("switch.canopy", "deep", (2530, 1962, 180), 747, 60, 670, 13)
    yield disk("switch.beacon", "steel", (2710, 2033, 130), -53, 53, 90, 5, "down", detail.sides)
    yield disk("switch.glow", "safety", (2710, 2176, 130), -98, 98, 77, 21, "down", detail.sides)
    yield disk("switch.cap", "deep", (2710, 2272, 130), -14, 14, 78, 6, "down", detail.sides)
    if detail.trim:
        # Twin cutouts in the cast bay number above the stop.
        yield box("switch.plaque", "ink", (2581, 1217, 480), 123, 177, 26)
        holes = [rect(0, y, 45, 36, 9) for y in [-31, 31]]
        yield plate(
            "switch.number", "safety", rect(0, 0, 84, 132, 19), 0, 7, 1, holes=holes, pos=(2581, 1217, 493)
        )
    yield box("switch.panel", "deep", (2530, 1590, 479), 496, 461, 34)
    for i, x in enumerate([2410, 2650]):
        yield disk(f"switch.lamp{i}", "oxide" if i else "safety", (x, 1480, 490), 0, 26, 49, 8, steps=12)
        yield box(f"switch.meter{i}", "chalk", (x, 1678, 492), 198, 166, 25)
        if detail.trim:
            yield box(f"switch.needle{i}", "ink", (x, 1678, 507), 9, 104, 5, yaw=15 - 42 * i)
    yield disk("switch.stop", "safety", (2360, 1204, 460), 0, 31, 87, 6, steps=detail.sides)
    yield disk("switch.stop.cap", "oxide", (2360, 1204, 491), 0, 73, 62, 8, steps=detail.sides)
    for j in [-1, 1]:
        yield box(f"switch.hinge{j}", "steel", (2209, 1330 + j * 417, 435), 55, 100, 62)
    yield box("switch.pull", "steel", (2775, 1210, 501), 38, 173, 64)
    if detail.trim:
        for j in range(8):
            yield box(f"switch.gill{j}", "steel", (2530, 845 + 33 * j, 479), 445, 16, 21)
    for j, x in enumerate([2360, 2452, 2544]):
        yield disk(f"switch.gland{j}", "brass", (x, 674, 223), -44, 44, 36, 4, "down", 12)
        yield tube(
            f"switch.feeder{j}",
            "ink",
            [(x, 663, 223), (x, 230, 223), (x, 230, -1647)],
            (1, 0, 0),
            22,
            105,
            detail,
        )
    yield box("switch.tray", "steel", (175, 207, -1820), 4798, 134, 184)
    yield box("switch.duct", "steel", (2397, 220, -1100), 407, 154, 1390)
    if detail.trim:
        for j in range(8):
            yield box(f"switch.strap{j}", "nickel", (2397, 289, -556 - 139 * j), 431, 33, 43)


def platform_base(detail):
    yield box("base.slab", "concrete", (0, 70, 0), 5910, 140, 4440, 24)
    for k in [-1, 1]:
        yield box(f"base.bumper{k}", "deep", (k * 2870, 163, 0), 114, 46, 4350)
        if detail.trim:
            for j in range(13):
                yield box(f"base.bolt{k}.{j}", "nickel", (k * 2870, 193, -2070 + 345 * j), 60, 25, 60)
    if detail.trim:
        # Continuous drain in the access aisle. Removable ribbed covers.
        for j, x in enumerate([-1850, -266, 1450]):
            yield box(f"drain{j}", "ink", (x, 146, 892), 662, 12, 268)
            for i in range(15):
                yield box(f"drain{j}.rib{i}", "steel", (x - 308 + 44 * i, 154, 892), 21, 16, 247)
        for j in range(-7, 8):
            yield box(f"base.slot{j}", "steel", (j * 397, 143, 2090), 21, 12, 230)
    yield box("trench", "ink", (-253, 152, -287), 393, 24, 2057)
    if detail.trim:
        for j in range(46):
            yield box(f"trench.bar{j}", "steel", (-253, 168, -1280 + j * 44), 375, 18, 21)
    for j in (-1, 1):
        yield box(f"trench.edge{j}", "safety", (-253 + 192 * j, 165, -287), 17, 38, 2057)
    yield from platform(detail)
    yield from manifold("suction.", INTAKE, "suction", detail)
    yield from manifold("header.", OUTLET, "chalk", detail)
    yield from switchboard(detail)


def inspect(model, receipt, stations, moved):
    faces = dict(geometry(model, receipt))
    gaps = []
    for side, x in stations.items():
        # The motor can grow rearwards. Check both actual pads over the skid.
        skid = tree(faces[side + ".skid"])
        for j in (0, 1):
            key = side + f".drive.foot{j}.pad"
            pad = tree(faces[key])
            z = receipt["parts"][key]["at_mm"][2]
            support = probe(skid, pad, (x, 247, z), (x, 301, z))
            if support is None or abs(support.gap) > 0.1:
                raise ValueError(f"{key} needs bearing on the skid. Centre the pad at its seat.")
        for label, part, y, direction in [("lower", "bottom", LOW, 1), ("upper", "top", HIGH, -1)]:
            key = side + ".valve." + part
            seat = tree(faces[side + "." + label])
            flange = tree(faces[key])
            for dx, dz in [(154, 0), (-154, 0), (0, 154), (0, -154)]:
                a = (x + NECK + dx, y - 20 * direction, CASE + dz)
                b = (a[0], y + 40 * direction, a[2])
                sample = probe(seat, flange, a, b)
                if sample is None:
                    raise ValueError(f"{key} joint unknown. Restore the two flange faces.")
                if abs(sample.gap - SEAL) > 0.1:
                    raise ValueError(f"{key} gap {sample.gap:.2f} mm. Refit for a {SEAL} mm gasket.")
                gaps.append(sample.gap)
    print(f"{len(gaps)} seal samples {min(gaps):.3f} to {max(gaps):.3f} mm")
    # The east tee moves along the manifold. Its collar and label
    # tape occupy the same band around the pipe.
    tag = faces["header.1.tape1"]
    tee = faces["east.tee"]
    gap = tee[:, :, 0].min() - tag[:, :, 0].max()
    if gap < 60:
        raise ValueError(f"east.tee to header label {gap:.1f} mm. Move the tag left for 60 mm.")
    if moved:
        # A conservative side envelope includes the bleed handle and
        # canopy overhang. A shortfall does not establish penetration.
        left = min(faces[key][:, :, 0].min() for key in ("switch.box", "switch.canopy"))
        right = max(
            tris[:, :, 0].max()
            for key, tris in faces.items()
            if key.startswith(("east.bypass", "east.bleed"))
        )
        gap = left - right
        if gap < 60:
            raise ValueError(f"east.bypass to switch cabinet {gap:.1f} mm. Shorten its reach for 60 mm.")
        print(f"Bypass margin {gap:.1f} mm")


def draw(args):
    stations = {"west": -1110, "east": 1120 if args.edit else 620}
    mounts = {"intake": (-2760, *INTAKE), "outlet": (2760, *OUTLET)}
    copies = {}
    for level, detail in LEVELS.items():
        parts = list(platform_base(detail))
        for side, x in stations.items():
            east = side == "east"
            frame = Frame(at=(x, 0, 0))
            mounts[side] = frame.point((NECK, LOW, CASE))
            parts.extend(
                frame.carry(
                    bank(
                        side + ".",
                        east and args.edit,
                        east and args.swap,
                        east and args.lift,
                        args.crowd,
                        detail,
                    )
                )
            )
        model, receipt = encode(parts, mounts, level, palette=PAINT)
        inspect(model, receipt, stations, args.edit)
        copies[level] = (model, receipt)
        print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles")
    write_pack(args.folder, "pump", copies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="move and widen the east intake, add a bypass")
    parser.add_argument("--swap", action="store_true", help="replace the east drive and valve")
    parser.add_argument("--lift", action="store_true", help="break the lower east seal")
    parser.add_argument("--crowd", action="store_true", help="overrun the cabinet with --edit")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.crowd and not args.edit:
        parser.error("--crowd needs the bypass in --edit.")
    draw(args)
