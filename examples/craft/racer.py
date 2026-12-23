"""Oriole 62. Rebody a V twin and give it a second life on dirt."""

import argparse
import sys
from math import atan2, cos, degrees, pi, sin, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import Joints, crossings, geometry
from shapes import Frame, disk, grid, pipe, plate, rect, roundpath, spar, turn

# X forward, Y up, right side shown at +Z. Dimensions in millimetres.
PAINT = {
    "vermilion": ("EA3320", 0.25, 0.285, "turned"),
    "cream": ("FFE7B5", 0.16, 0.36, "turned"),
    "gold": ("F7B847", 0.78, 0.32, "turned"),
    "alloy": ("E1E9E7", 0.85, 0.295, "turned"),
    "gun": ("6A7780", 0.69, 0.38, "turned"),
    "black": ("252E34", 0.44, 0.34, "turned"),
    "tyre": ("292D31", 0.04, 0.66, None),
    "tread": ("3D4348", 0.04, 0.64, None),
    "hide": ("8B391C", 0.05, 0.51, "turned"),
    "seat": ("47211A", 0.04, 0.49, "turned"),
    "glass": ("C8E6EF", 0.45, 0.115, None),
    "tail": ("C40D09", 0.14, 0.16, None),
}
CRANK = (12, 340, 0)
REAR = (-690, 326, 0)
HANDS = (-1, 1)


def dot(name, paint, point, radius, a, b, steps=8):
    if radius <= 0 or a >= b:
        raise ValueError(f"{name} needs positive radius and increasing axial stations. Check the fitting.")
    return disk(name, paint, point, a, b, radius, 1.5, steps=steps)


def tube(name, paint, path, r, sides=10, *, sampled=False):
    """Ease corners on short runs. Leave straight struts and shaped mouldings alone."""
    pts = np.array(path, float)
    for _ in range(2 if len(pts) > 2 and not sampled else 0):
        q = np.stack([0.75 * pts[:-1] + 0.25 * pts[1:], 0.25 * pts[:-1] + 0.75 * pts[1:]], axis=1)
        pts = np.vstack([pts[0], q.reshape(-1, 3), pts[-1]])
    a = np.eye(3)[np.argmin(abs(pts[1] - pts[0]))]
    return spar(name, paint, pts, r, sides=sides, start=a)


def circle(x, y, r, n):
    return [(x + r * cos(i * tau / n), y + r * sin(i * tau / n)) for i in range(n)]


def wheel(key, r, trail, detail):
    """Build one wheel about its spindle. The bead seats grow with the rim."""
    rear = key == "rear"
    key += "."
    hub = (0, 0, 0)
    n = (28, 48, 96)[detail]
    w = 76 if rear else 56
    rim = r - (98 if rear else 79)
    # Keep a continuous central crown. Cut chevrons into the shoulders.
    carcass = [
        (-0.58, rim - 6),
        (-0.91, rim + 9),
        (-1, rim + 28),
        (-0.97, rim + 44),
        (-0.77, r - 17),
        (-0.51, r - 6),
        (-0.24, r - 1),
        (-0.1, r),
    ]
    section = carcass + [(-a, b) for a, b in reversed(carcass)] + [carcass[0]]
    if detail == 2:
        grooves = 36 if trail else 56
        rows = []
        for z, radius in section:
            shoulder = 0.2 < abs(z) < 0.91
            row = []
            for i in range(grooves):
                for t, depth in [
                    (0, 0),
                    (0.19, 0),
                    (0.25, 1),
                    (0.73 if trail else 0.45, 1),
                    (0.8 if trail else 0.51, 0),
                ]:
                    a = tau * (i + t + max(0, abs(z) - 0.10) * (0.27 if trail else 0.9)) / grooves
                    q = radius - (depth * (9 if trail else 4) if shoulder else 0)
                    row.append((cos(a) * q, sin(a) * q, z * w))
            rows.append(row + row[:1])
        yield grid(key + "tyre", "tyre", rows, row_first=False, smooth_seams=True)
    else:
        yield turn(
            key + "tyre", "tyre", hub, [(w * z, radius) for z, radius in section], steps=n, smooth=True
        )
    yield pipe(key + "rim", "gun", hub, -38, 38, rim, 26, 3, steps=n)
    yield dot(key + "hub", "black", hub, 52, -44, 44, n // 2)
    yield dot(key + "axle", "alloy", hub, 17, -122, 122, 16)
    for s in HANDS:
        k = f"{key}{s}."
        lip = [
            (-4, rim - 23),
            (-4, rim + 3),
            (1, rim + 3),
            (4, rim),
            (4, rim - 4),
            (1, rim - 6),
            (1, rim - 23),
        ]
        yield turn(
            k + "lip",
            "alloy",
            (0, 0, s * 38),
            [(z, radius) for z, radius in (lip if s == 1 else [(-a, b) for a, b in reversed(lip)])],
            steps=n,
        )
        yield pipe(k + "stripe", "gold", (0, 0, s * 39), -1, 1, rim - 9, 5, steps=n)
        if detail:
            yield pipe(k + "sidewall", "tread", (0, 0, s * w), -1, 1, rim + 31, 6, steps=n)
        yield dot(k + "flange", "alloy", (0, 0, s * 37), 64, -6, 6, n // 2)
        yield dot(k + "nut", "gold", (0, 0, s * 119), 21, -7, 7, 6)
        for i in range(20 if detail else 10):
            start = tau * (i + (0.5 if s == 1 else 0)) / (20 if detail else 10)
            end = start + (1 if i % 2 else -1) * 0.72
            a = (58 * cos(start), 58 * sin(start), s * 38)
            b = ((rim - 23) * cos(end), (rim - 23) * sin(end), s * 13)
            yield spar(k + f"spoke{i}", "alloy", [a, b], 2.65 if detail else 4, sides=4 + detail)
            if detail == 2:
                yield dot(k + f"head{i}", "gold", a, 4.2, -10, 10, 6)
                yield spar(k + f"ferrule{i}", "gold", [np.add(a, np.subtract(b, a) * 0.92), b], 4.5, sides=6)
    rotor = 106 if rear else 139
    holes = [circle(0, 0, 45, 24)]
    for x, y in circle(0, 0, rotor * 0.66, 6):
        holes.append(circle(x, y, rotor * 0.146, 10))
    if detail:
        for x, y in circle(0, 0, rotor - 13, 24 if detail == 2 else 12):
            holes.append(circle(x, y, 4.6, 8))
    yield plate(key + "disc", "nickel", circle(0, 0, rotor, n), 61, 68, 1, holes, steps=1)
    yield pipe(key + "bearing", "black", (0, 0, 0), 47, 69, 54, 22, steps=n // 2)
    for i, (x, y) in enumerate(circle(0, 0, 49, 6) if detail else []):
        yield dot(key + f"bolt{i}", "gold", (x, y, 0), 5.2, 68, 74, 6)
    x = 84 if rear else -110
    yield plate(
        key + "brake", "gold", rect(x, 48, 53, 92, 16), 39, 93, 4, pos=(0, 0, 0), yaw=-22 if rear else 22
    )
    if detail:
        caliper = Frame.turn("z", -22 if rear else 22)
        for i in HANDS:
            yield from caliper.carry(
                [
                    dot(key + f"bolt.caliper{i}", "gun", (x, 48 + 24 * i, 93), 11, -3, 4, 12),
                    dot(key + f"caliper{i}", "alloy", (x, 48 + 24 * i, 97), 7, -1, 3, 6),
                ]
            )
    if not rear:
        yield plate(key + "stay", "gun", [(-115, 0), (0, -19), (-20, 86), (-136, 42)], 72, 83, 3)


def mudguard(r, gap, trail, detail):
    """Inner and outer curves joined at the rolled edges. Station zero sits over the axle."""
    radius = r + gap
    n = (8, 14, 26)[detail]
    angles = np.radians(
        np.linspace(-80 if not trail else -60, 0, n + 1).tolist() + np.linspace(0, 60, n + 1)[1:].tolist()
    )

    def arc(z, h):
        q = radius + h
        return [(q * sin(t), q * cos(t), z) for t in angles]

    section = [
        (-68, -22),
        (-62, -11),
        (-45, -3),
        (0, 0),
        (45, -3),
        (62, -11),
        (68, -22),
        (73, -20),
        (70, -9),
        (55, 1),
        (27, 6),
        (0, 7),
        (-27, 6),
        (-55, 1),
        (-70, -9),
        (-73, -20),
        (-68, -22),
    ]
    yield grid("front.guard", "vermilion", [arc(z, h) for z, h in section], row_first=False)
    yield grid(
        "front.apron",
        "cream",
        [arc(z, h) for z, h in [(-18, 5), (-17, 8), (0, 9), (17, 8), (18, 5)]],
        row_first=True,
    )
    for s in HANDS:
        yield spar(f"front.wire{s}", "alloy", arc(72 * s, -17), 3, start=(0, 0, 1))
        yield tube(
            f"front.stay{s}",
            "gun",
            [(-48, 110, s * 87), (-210, radius * 0.73, s * 69), (-146, radius - 50, s * 62)],
            8,
        )
        yield tube(
            f"front.brace{s}", "alloy", [(-96 if trail else -50, 135, s * 100), (38, radius - 18, s * 71)], 5
        )


def cradle(detail):
    # Fork neck, double cradle and a triangulated seat loop.
    for s in HANDS:
        k = f"frame.{s}."
        z = 110 * s
        yield tube(
            k + "spine", "black", [(-804, 680, z), (-182, 652, z), (189, 665, z), (428, 775, s * 38)], 21
        )
        yield tube(
            k + "loop",
            "black",
            [
                (-289, 655, z),
                (-248, 578, z),
                (-273, 174, z),
                (218, 174, z),
                (296, 239, z),
                (357, 535, s * 53),
                (455, 710, s * 23),
            ],
            22,
        )
        yield tube(k + "stay", "gun", [(-580, 664, z), (-270, 327, z)], 18)
        yield tube(k + "brace", "gun", [(246, 184, z), (105, 394, z)], 13)
        yield plate(
            k + "web",
            "gun",
            roundpath([(-350, 338), (-241, 392), (-198, 275), (-225, 230), (-330, 249)], 15),
            -12,
            12,
            3,
            [circle(-268, 275, 17, 12)],
            pos=(0, 0, s * 117),
        )
        yield plate(
            k + "arm",
            "gun",
            roundpath([(-712, 298), (-220, 287), (-219, 364), (-658, 345), (-712, 346)], 14),
            -17,
            17,
            4,
            pos=(0, 0, s * 99),
        )
        yield dot(k + "pivot", "alloy", (-262, 331, s * 123), 30, -15, 15, 24)
        yield dot(k + "nut", "black", (-262, 331, s * 141), 19, -6, 6, 6)
        yield tube(k + "post", "black", [(-253, 322, z), (-297, 366, 225 * s)], 12)
        yield dot(k + "foot", "tyre", (-297, 366, 233 * s), 19, -45, 45, 16)
        if detail:
            for i in range(-4, 5):
                yield dot(k + f"rubber{i}", "tread", (-297, 366, (233 + i * 9) * s), 21, -3, 3, 16)
        # Coil ends nest in the collars. Lay the shock out along local +Y.
        start = (-620, 326, s * 128)
        dx, dy = 170, 342
        length = np.hypot(dx, dy)
        shock = Frame.turn("z", -degrees(atan2(dx, dy)), start)
        for cap, y in [("lower", 0), ("upper", length)]:
            yield from shock.carry(
                [
                    dot(k + cap, "black", (0, y, 0), 27, -19, 19, 24),
                    dot(k + cap + ".bolt", "alloy", (0, y, 0), 13, -23, 23, 6),
                ]
            )
        for label, finish, low, high, width in [
            ("stem", "alloy", 14, length - 12, 12),
            ("damper", "gold", 37, 182, 22),
            ("boot", "black", 22, 77, 26),
            ("cup", "gun", 68, 86, 35),
            ("top", "gold", length - 49, length - 18, 34),
        ]:
            yield from shock.carry([disk(k + label, finish, (0, 0, 0), -high, -low, width, 2, "down", 16)])
        if detail:
            helix = [
                (28 * cos(a), 86 + (length - 134) * a / (18 * pi), 28 * sin(a))
                for a in np.linspace(0, 18 * pi, 100 * detail)
            ]
            yield from shock.carry([spar(k + "spring", "alloy", helix, 6, sides=6, start=(1, 0, 0))])
        else:
            yield from shock.carry(
                [disk(k + "spring", "gun", (0, 0, 0), -length + 45, -83, 30, 3, "down", 12)]
            )

    yield tube("frame.stem", "black", [(479, 668, 0), (413, 840, 0)], 39)
    yield tube("frame.bridge", "black", [(-799, 680, -110), (-850, 680, 0), (-799, 680, 110)], 20)
    # Primary sprocket, chain loop and six carrier bolts on the opposite side.
    yield pipe("frame.sprocket", "gold", REAR, -92, -84, 119, 30, steps=16 + 16 * detail)
    yield disk("frame.carrier", "black", REAR, -89, -42, 94, 3, steps=16 + 12 * detail)
    for i, (x, y) in enumerate(circle(-690, 326, 72, 6)):
        yield dot(f"frame.key{i}", "alloy", (x, y, 0), 9, -96, -88, 6)
    yield tube("frame.toprun", "gun", [(-693, 445, -88), (-140, 402, -96)], 9)
    yield tube("frame.bottom", "gun", [(-693, 207, -88), (-102, 291, -96)], 9)
    if detail == 2:
        for i in range(35):
            yield dot(f"frame.link{i}", "brass", (-677 + 15 * i, 443 - 1.16 * i, -98), 5, -10, 5, 6)


def motor(detail):
    """A fan of milled heads over the crankcase, fixed in either edition."""
    steps = (12, 24, 52)[detail]
    yield dot("motor.crank", "gun", CRANK, 148, -134, 134, steps)
    for s in HANDS:
        k = f"motor.{s}."
        yield plate(
            k + "case",
            "black",
            roundpath(
                [(-216, 318), (-187, 393), (-121, 420), (0, 423), (130, 369), (102, 238), (-171, 243)], 35
            ),
            -30,
            30,
            8,
            pos=(0, 0, 115 * s),
        )
        for label, x, y, r, z in [("side", 12, 340, 110, 144), ("gear", -161, 336, 59, 143)]:
            h = k + label
            yield dot(h, "gun", (x, y, z * s), r, -18, 18, steps)
            yield pipe(h + ".rim", "alloy", (x, y, (z + 17) * s), -3, 3, r - 9, 6, steps=steps)
            yield dot(h + ".cap", "black", (x, y, (z + 20) * s), r * 0.76, -5, 5, steps)
            if detail:
                for i, (u, v) in enumerate(circle(x, y, r - 5, 8)):
                    yield dot(h + f".bolt{i}", "black", (u, v, (z + 21) * s), 5, -4, 4, 6)
        yield dot(k + "roundel", "bronze", (12, 340, 171 * s), 46, -6, 6, steps)
        yield dot(k + "plug", "gold", (12, 340, 179 * s), 20, -4, 4, 8)
        for i in range(-1, 2) if detail else []:
            yield plate(
                k + f"rib{i}", "alloy", rect(-161, 336 + 14 * i, 64, 6, 2), -4, 4, 1, pos=(0, 0, 168 * s)
            )
        if detail:
            yield pipe(k + "hubring", "nickel", (12, 340, 175 * s), -4, 4, 54, 9, 2, steps=steps)
            yield dot(k + "centre", "black", (12, 340, 183 * s), 11, -3, 4, 6)
            for i, (x, y) in enumerate(circle(12, 340, 69, 10)):
                yield dot(k + f"dog{i}", "gold", (x, y, 168 * s), 6, -5, 5, 6)
            # Oil sight and banjo on the return line.
            yield dot(k + "gauge", "gold", (150, 406, 131 * s), 21, -15, 14, 16)
            yield dot(k + "port", "glass", (150, 406, 146 * s), 16, -5, 6, 16)
            yield tube(k + "fuel", "bronze", [(138, 395, 140 * s), (113, 380, 151 * s)], 8)
            yield tube(
                k + "plugwire",
                "black",
                [(22, 510, 125 * s), (53, 477, 156 * s), (183, 519, 151 * s), (208, 581, 113 * s)],
                7,
            )
            yield dot(k + "spark", "cream", (208, 581, 114 * s), 12, -9, 18, 10)
            yield dot(k + "valve", "gold", (208, 581, 133 * s), 10, -6, 8, 6)
        yield tube(
            k + "line",
            "black",
            [(-85, 361, 146 * s), (-34, 455, 128 * s), (70, 507, 109 * s), (38, 641, 48 * s)],
            8,
        )
        yield tube(k + "supply", "bronze", [(105, 380, 145 * s), (184, 337, 147 * s), (193, 433, 129 * s)], 5)
    # A deep black barrel between alternating bare edges.
    for hand in HANDS:
        k = f"motor.bank{hand}."
        origin = (12 + hand * 36, 369, 0)
        bank = Frame.turn("z", -hand * 29, origin)
        heads = [disk(k + "bore", "black", (0, 0, 0), -250, -38, 94, 3, "down", steps)]
        for i in range(4 + 3 * detail):
            at = 82 + 145 * i / (3 + 3 * detail)
            heads.append(disk(k + f"fin{i}", "gun", (0, 0, 0), -at - 8, -at, 113, 2, "down", steps))
            if detail == 2:
                heads.append(
                    disk(k + f"edge{i}", "nickel", (0, 0, 0), -at - 6, -at - 3, 114, 1, "down", steps)
                )
        heads.append(plate(k + "head", "gun", rect(0, 255, 202, 64, 22), -112, 112, 7))
        for i in HANDS:
            heads.append(plate(k + f"rocker{i}", "alloy", rect(i * 51, 287, 98, 44, 20), -103, 103, 10))
            if detail:
                for s in HANDS:
                    heads.append(dot(k + f"seal{i}.{s}", "gold", (i * 51, 272, s * 116), 9, -4, 4, 6))
                    for j in range(3):
                        heads.append(
                            tube(
                                k + f"flute{i}.{s}.{j}",
                                "black",
                                [(i * 51 + u, 252 - 7 * j, s * 112) for u in (-35, 35)],
                                2.5,
                                6,
                            )
                        )
            heads.append(dot(k + f"nut{i}", "black", (i * 51, 272, 0), 13, -116, 116))
            if detail:
                for s in HANDS:
                    heads.append(
                        tube(k + f"rod{i}.{s}", "nickel", [(i * 72, 61, s * 77), (i * 72, 251, s * 77)], 7)
                    )
        yield from bank.carry(heads)
    yield dot("motor.filter", "gun", (14, 549, 0), 52, -118, 118, steps)
    yield dot("motor.lid", "alloy", (14, 549, 0), 44, -122, 122, steps)
    yield dot("motor.badge", "black", (14, 549, 0), 31, -125, 125, steps)
    if detail:
        for s in HANDS:
            for j in range(-2, 3):
                span = 23 - abs(j) ** 2 * 2
                yield tube(
                    f"motor.mesh{j}.{s}",
                    "alloy",
                    [(14 + x, 549 + 10 * j, s * 125) for x in (-span, span)],
                    2,
                    6,
                )


def exhaust(trail, detail):
    """Two headers from the banks. Their tips remain open."""
    ys = (463, 561) if trail else (194, 288)
    n = (10, 14, 22)[detail]
    for i, y in enumerate(ys):
        k = f"pipe.{i}."
        z = 282 if trail else 200
        run = (
            [(244, 571, 35), (324, 536, 82), (320, 230, 151), (178, 158, z), (-171, y - 62, z)]
            if i == 0
            else [(-195, 571, 100), (-216, 534, 192), (-246, y - 59, z)]
        )
        run += [(-342, y - 49, z), (-447, y - 25, z)]
        yield tube(k + "header", "bronze", run, 24, n)
        if detail:
            seam = np.asarray(run[1]) - run[0]
            end = np.array(run[0]) + 0.65 * seam
            yield tube(k + "coupler", "gun", [run[0], end], 32, n)
            yield tube(k + "gasket", "gold", [end - 0.13 * seam, end], 34, n)
        # Mufflers tip up 9 degrees towards the rear.
        origin = (-412, y - 32, z)
        rake = Frame.turn("z", -9, origin)
        sleeve = [
            (-383, 24),
            (-383, 30),
            (-373, 31),
            (-366, 36),
            (-337, 41),
            (-282, 41),
            (-274, 38),
            (-39, 38),
            (-22, 35),
            (-2, 27),
            (7, 27),
            (7, 20),
            (-356, 20),
            (-383, 24),
        ]
        yield from rake.carry([turn(k + "body", "gun" if trail else "alloy", (0, 0, 0), sleeve, "x", n)])
        for j, x in enumerate((-371, -285, -57)):
            yield from rake.carry(
                [
                    pipe(
                        k + f"band{j}",
                        "gold" if j == 0 else "black",
                        (x, 0, 0),
                        -6,
                        6,
                        35 if j == 0 else 42,
                        5,
                        2,
                        "x",
                        n,
                    )
                ]
            )
    if not trail:
        yield tube("pipe.bracket", "gun", [(-651, 211, 190), (-639, 293, 177), (-597, 339, 108)], 15)
        for x, y in [(-648, 200), (-628, 294)]:
            yield dot(f"pipe.anchor{x}", "gun", (x, y, 239), 12, -8, 6, 6)
    if trail:
        holes = [rect(126 - 40 * i, 0, 19, 65, 9) for i in range(7)]
        yield plate(
            "pipe.shield", "alloy", rect(0, 0, 348, 110, 36), -4, 4, 2, holes, (-576, 506, 328), yaw=-9
        )
        for x in (-720, -427):
            yield dot(f"pipe.fix{x}", "black", (x, 506 - 0.16 * (x + 576), 328), 8, -12, 11, 6)
            yield tube(f"pipe.tie{x}", "gun", [(x, y - 0.16 * (x + 576), 290) for y in (457, 557)], 12)
            yield tube(f"pipe.stud{x}", "gun", [(x, 506 - 0.16 * (x + 576), z) for z in (285, 328)], 10)


def skin(name, paint, point, n):
    """Sample the closed end rings more densely than the middle of a coach panel."""
    theta = np.linspace(0, tau, n + 1)
    stations = (1 - np.cos(np.linspace(0.012, pi - 0.012, n + 1))) / 2
    body = grid(
        name, paint, [[point(t, a) for a in theta] for t in stations], row_first=True, smooth_seams=True
    )
    # Cap each open ring to its own pole, without coincident grid rows.
    for t, sign in [(0, -1), (1, 1)]:
        i = len(body.points)
        edge = t * n * (n + 1) + np.arange(n)
        body.points = np.vstack([body.points, point(t, 0)])
        body.normals = np.vstack([body.normals, (sign, 0, 0)])
        body.uv = np.vstack([body.uv, (0, t)])
        fan = np.stack((np.full(n, i), edge, edge + 1), axis=1)[:, ::-sign]
        body.faces = np.vstack([body.faces, fan])
    return body


def tank(tail, trail, detail):
    """Use the same stations for the knee scallop, its rubber pad and the two flashes."""
    n = (20, 40, 72)[detail]

    def surface(t, a, raise_by=0):
        x = tail + (345 - tail) * t
        fullness = (1 - abs(2 * t - 1) ** (3.8 if trail else 2.15)) ** 0.43
        # Lower the rear waist and hollow the two sides below the flashes.
        recess = 39 * np.exp(-(((t - 0.25) / 0.20) ** 2) - ((sin(a) + 0.18) / 0.43) ** 2)
        w = (159 if trail else 182) * (0.7 + 0.51 * t) - recess
        dy = sin(a) * (1 + 0.18 * cos(a) ** 2)
        dz = cos(a) * (1 + 0.25 * sin(a) ** 2 + 0.05 * sin(a))
        h = (81 if trail else 124) * (0.64 + 0.60 * t)
        if trail:
            dy *= 1 + 0.23 * cos(a) ** 2
            dz *= 1 + 0.16 * sin(a) ** 2
        return x, 757 + 62 * t + (h * fullness + raise_by) * dy, (w * fullness + raise_by) * dz

    yield skin("tank.shell", "vermilion", surface, n)
    yield plate("tank.shoe", "gun", rect(98, 677, 234, 44, 13), -107, 107, 5)
    for s in HANDS:
        k = f"tank.{s}."

        def patch(label, paint, stations, centre, half, lift, *, samples=11, side=s, key=k):
            rows = []
            for u in stations:
                line = np.linspace(centre(u) - half(u), centre(u) + half(u), samples if detail else 7)
                # Fold the edge inwards a few millimetres so the strip seats in the panel.
                height = [lift] * len(line)
                profile = [line[0], *line, line[-1]]
                row = [
                    surface(u, a if side == 1 else pi - a, h)
                    for a, h in zip(profile, [-4, *height, -4], strict=True)
                ]
                rows.append(row)
            return grid(key + label, paint, rows, row_first=side == 1)

        def sweep(t):
            return 0.32 + 0.51 * t - 0.37 * t**3

        path = np.linspace(0.029, 0.982, n)
        yield patch("flash", "cream", path, sweep, lambda t: sin(pi * t) ** 0.5 * 0.18, 4)
        if detail:
            yield patch(
                "rule",
                "gold",
                path,
                lambda t: sweep(t) + sin(pi * t) ** 0.5 * 0.18 + 0.06,
                lambda t: 0.022,
                4,
                samples=3,
            )
        pad = np.linspace(0.055, 0.414, n // 2)
        yield patch(
            "pad", "black", pad, lambda t: -0.22, lambda t: 0.445 * (1 - ((t - 0.235) / 0.182) ** 2) ** 0.5, 5
        )
        if detail:
            for j, t in enumerate(np.linspace(0.10, 0.36, 8)):
                bow = 0.36 * (1 - ((t - 0.235) / 0.182) ** 2) ** 0.5
                points = [
                    surface(t, a if s == 1 else pi - a, 6) for a in np.linspace(-0.22 - bow, -0.22 + bow, 10)
                ]
                yield spar(k + f"knee{j}", "tread", points, 3, sides=6, start=(1, 0, 0))
        # Rising wing badge on each cheek.
        x, y, z = surface(0.616, 0.025)
        p = (x, y, s * z)
        yield dot(k + "rim", "gold", p, 46, -13, 13, n)
        yield dot(k + "medal", "black", (x, y, s * (z + 13)), 39, -3, 3, n)
        for j in range(3):
            yield plate(
                k + f"wing{j}",
                "cream" if j == 0 else "gold",
                [(-23 + 6 * j, 0), (20 - 6 * j, 0), (29 - 6 * j, 10), (-28 + 6 * j, 7)],
                -2,
                2,
                0.8,
                pos=(x, y + 9 - 12 * j, s * (z + 17)),
                yaw=-8 * s,
            )
    yield tube(
        "tank.seam", "gold", [surface(t, pi / 2, 1) for t in np.linspace(0.03, 0.978, n)], 4, 6, sampled=True
    )
    x, y, _ = surface(0.713, pi / 2)
    yield disk("tank.boss", "black", (x, y, 0), -14, 21, 53, 4, "down", n)
    yield disk("tank.cap", "alloy", (x, y, 0), -23, -12, 42, 3, "down", n)
    yield disk("tank.key", "gun", (x, y, 0), -29, -20, 17, 2, "down", n)


def saddle(tail, trail, detail):
    rear = -812 if trail else -606
    front = tail + 27
    n = (16, 36, 60)[detail]

    def top(t, a):
        x = rear + (front - rear) * t
        pad = (1 - abs(2 * t - 1) ** 5) ** 0.43
        roll = (2 if detail else 0) * cos(2 * pi * t * (16 if trail else 10))
        h = 53 if trail else 40
        return (
            x,
            721 + 23 * (1 - t) ** 3 + pad * (h + roll) * sin(a) * (1 + 0.33 * cos(a) ** 2),
            pad * (131 - 36 * t) * cos(a),
        )

    yield skin("saddle.pad", "hide", top, n)
    for s in HANDS:
        angle = 0 if s == 1 else pi
        welt = [top(t, angle) for t in np.linspace(0.018, 0.985, n)]
        yield tube(f"saddle.welt{s}", "seat", welt, 5, sampled=True)
    if detail:
        for j, t in enumerate(np.linspace(0.086, 0.915, 15 if trail else 9)):
            line = [top(t, a) for a in np.linspace(0.01, pi - 0.01, 22)]
            yield spar(f"saddle.roll{j}", "seat", line, 3.5, sides=6, start=(1, 0, 0))
    if not trail:

        def cowling(t, a):
            c = (1 - abs(2 * t - 1) ** 2.4) ** 0.45
            return -867 + 305 * t, 738 + 19 * t + 76 * c * sin(a), c * (123 + 22 * t) * cos(a)

        yield skin("saddle.tail", "vermilion", cowling, n)
        for s in HANDS:
            path = [cowling(t, 0 if s == 1 else pi) for t in np.linspace(0.05, 0.92, n)]
            yield tube(f"saddle.pin{s}", "cream", path, 7, sampled=True)
    else:
        yield tube(
            "saddle.grab",
            "alloy",
            [(-672, 670, -126), (-900, 712, -126), (-900, 712, 126), (-672, 670, 126)],
            11,
        )

    for s in HANDS:
        yield tube(f"saddle.rail{s}", "black", [(rear + 22, 683, s * 90), (tail, 683, s * 90)], 17)
    yield disk("saddle.stop", "tail", (-843, 700, 0), -40, 4, 42, 8, "x", n)
    yield pipe("saddle.edge", "alloy", (-843, 700, 0), -35, -8, 50, 11, 3, "x", n)


def numbers(s):
    # Cut outlines leave open counters even in the distant plate.
    six = [
        (-33, 4),
        (-20, 4),
        (-12, -5),
        (-12, -31),
        (-22, -41),
        (-52, -41),
        (-62, -31),
        (-62, 9),
        (-42, 41),
        (-20, 41),
        (-40, 14),
        (-40, 7),
    ]
    hole = [rect(-37, -18, 15, 18, 4)]
    two = [
        (2, 31),
        (12, 41),
        (44, 41),
        (54, 31),
        (54, 10),
        (23, -24),
        (54, -24),
        (54, -41),
        (2, -41),
        (2, -19),
        (35, 16),
        (35, 24),
        (20, 24),
        (20, 14),
        (2, 14),
    ]
    frame = Frame.turn("y", 0 if s == 1 else 180, (-351, 552, s * 161))
    for name, path, holes in [("six", six, hole), ("two", two, [])]:
        yield from frame.carry([plate(f"side.{s}." + name, "black", path, 0, 3, 0.6, holes, steps=1)])


def sides(custom, detail):
    for s in HANDS:
        k = f"side.{s}."
        if s == 1 and custom:
            yield plate(k + "wallet", "seat", rect(-351, 554, 194, 138, 30), 125, 204, 15)
            yield plate(k + "flap", "hide", rect(-351, 580, 195, 89, 28), 198, 216, 8)
            for x in (-409, -297):
                yield plate(k + f"strap{x}", "black", rect(x, 554, 22, 129, 6), 211, 223, 3)
                yield plate(
                    k + f"catch{x}", "gold", rect(x, 534, 36, 34, 7), 217, 229, 2, [rect(x, 534, 23, 18)]
                )
        else:
            yield dot(k + "round", "black", (-351, 552, s * 138), 112, -18, 18, 32)
            yield dot(k + "roundel", "cream", (-351, 552, s * 155), 103, -6, 6, 32)
            yield from numbers(s)
            if detail:
                for i in HANDS:
                    yield dot(k + f"peg{i}", "gun", (-351 + i * 85, 552, s * 162), 6, -3, 3, 6)


def cockpit(trail, detail):
    h = 1012 if trail else 888
    reach = 342 if trail else 264
    x = 355 if trail else 396
    n = (16, 24, 40)[detail]
    yield tube(
        "bars.bridge",
        "alloy",
        [(x, h, -reach), (417, 872, -112), (424, 864, 0), (417, 872, 112), (x, h, reach)],
        16,
    )
    yield plate("bars.yoke", "gun", rect(424, 841, 92, 50, 14), -129, 129, 6)
    yield plate("bars.tree", "black", rect(466, 714, 83, 41, 9), -125, 125, 6)
    for s in HANDS:
        k = f"bars.{s}."
        p = (x, h, s * reach)
        yield dot(k + "grip", "black", p, 22, -73, 73, n)
        yield dot(k + "collar", "gold", (x, h, s * (reach - 62)), 31, -12, 12, n)
        yield dot(k + "cap", "alloy", (x, h, s * (reach + 77)), 23, -6, 6, n)
        yield dot(k + "capnut", "alloy", (x, h, s * (reach + 83)), 15, -4, 4, 6)
        if detail:
            for i in range(-4, 6):
                yield dot(k + f"ring{i}", "tread", (x, h, s * (reach + i * 12)), 24, -3, 3, 12)
        yield tube(
            k + "lever",
            "nickel",
            [(x, h, s * (reach - 63)), (x + 95, h - 8, s * (reach - 47)), (x + 70, h - 12, s * (reach + 87))],
            9,
        )
        yield dot(k + "stop", "nickel", (x + 70, h - 12, s * (reach + 87)), 13, -8, 8, 12)
        if detail:
            block = (x + 4, h + 11, s * (reach - 90))
            yield plate(k + "switch", "black", rect(0, 0, 66, 69, 14), -22, 22, 4, pos=block)
            yield disk(k + "button", "vermilion", block, -42, -29, 14, 3, "down", 12)
            yield disk(k + "clamp", "gold", (x + 33, h, s * (reach - 55)), -26, 27, 12, 2, "down", 6)
        yield tube(
            k + "hose",
            "black",
            [(x + 27, h, s * (reach - 56)), (500, h + 22, s * 187), (471, 784, s * 124), (446, 718, s * 86)],
            6,
        )
        yield tube(
            k + "post",
            "gun",
            [(x, h, s * (reach - 52)), (x + 8, h + 95, s * reach), (x - 13, h + 150, s * (reach + 87))],
            8,
        )
        yield disk(k + "mirror", "black", (x, h + 151, s * (reach + 76)), -18, 8, 55, 8, "x", n)
        yield disk(k + "silver", "alloy", (x, h + 151, s * (reach + 76)), -21, -17, 47, 1, "x", n)
        yield dot(k + "bolt", "gold", (429, 858, s * 87), 23, -13, 13, 8)
    # A single rising dial above the top yoke. Face the rider.
    dash = Frame.turn("z", 43, (419, 903, 0))
    yield from dash.carry(
        [
            disk("dash.body", "black", (0, 0, 0), -20, 48, 54, 5, "down", n),
            pipe("dash.edge", "alloy", (0, 0, 0), -25, -14, 54, 6, 2, "down", n),
            disk("dash.face", "cream", (0, 0, 0), -21, -15, 46, 1, "down", n),
            disk("dash.pin", "black", (0, 0, 0), -26, -18, 7, 1, "down", n),
            spar("dash.needle", "vermilion", [(0, 23, 0), (25, 23, -22)], 2.2),
        ]
    )
    if detail:
        for i in range(22):
            a = -1.24 + tau * i / 27
            yield from dash.carry(
                [
                    spar(
                        f"dash.tick{i}",
                        "black",
                        [(r * cos(a), 22, r * sin(a)) for r in (31 if i % 3 == 0 else 37, 43)],
                        1.7,
                        sides=5,
                    )
                ]
            )


def headlamp(trail, detail):
    n = (20, 40, 64)[detail]
    p = (598, 797, 0)
    housing = [(-99, 0), (-83, 67), (-42, 96), (-12, 105), (21, 106), (25, 0)]
    yield turn("lamp.bowl", "gun", p, housing, "x", n, smooth=True)
    yield pipe("lamp.band", "gold", p, 18, 35, 111, 24, 4, "x", n)
    lens = [
        (26, 0),
        (26, 95),
        (36, 93),
        (39, 86),
        (46, 84),
        (50, 80),
        (48, 77),
        (53, 74),
        (55, 68),
        (52, 65),
        (56, 64),
        (59, 55),
        (57, 52),
        (60, 48),
        (61, 36),
        (58, 30),
        (63, 25),
        (65, 0),
    ]
    yield turn("lamp.lens", "glass", p, lens if detail else lens[::3] + [lens[-1]], "x", n, smooth=True)
    yield pipe("lamp.bead", "alloy", p, 33, 43, 99, 12, 4, "x", n)
    yield pipe("lamp.seal", "black", p, 38, 46, 97, 6, 2, "x", n)
    if detail:
        for i, (y, z) in enumerate(circle(0, 0, 103, 12)):
            yield disk(f"lamp.rivet{i}", "gun", (633, 797 + y, z), -3, 4, 4, 1, "x", 8)
    for s in HANDS:
        yield tube(f"lamp.arm{s}", "black", [(408, 759, s * 98), (583, 813, s * 96)], 13)
        yield dot(f"lamp.screw{s}", "alloy", (584, 815, s * 108), 15, -8, 8, 8)
        yield tube(f"lamp.stalk{s}", "black", [(453, 758, s * 94), (473, 748, s * 196)], 10)
        yield disk(f"lamp.blink{s}", "gold", (478, 748, s * 196), -8, 25, 24, 5, "x", n)
    if trail:
        yield pipe("lamp.cage", "black", p, 59, 76, 121, 13, 3, "x", n)
        for i in range(-2, 3):
            span = (116**2 - (i * 37) ** 2) ** 0.5
            yield tube(f"lamp.bar{i}", "black", [(665, 797 + i * 37, z) for z in (-span, span)], 6)
        for s in HANDS:
            yield tube(f"lamp.cage.arm{s}", "black", [(617, 798, s * 105), (671, 798, s * 116)], 6)
    else:
        # Rolled lip around a real opening. Pull the upper rim back towards the bars.
        def rim(label, paint, profile):
            ring = turn("lamp." + label, paint, p, profile, "x", n, smooth=True)
            ring.points[:, 0] -= 0.23 * ring.points[:, 1]
            ring.normals[:, 1] += 0.23 * ring.normals[:, 0]
            ring.normals /= np.linalg.norm(ring.normals, axis=1)[:, None]
            return ring

        shell = [
            (-98, 164),
            (-97, 169),
            (-90, 172),
            (-42, 164),
            (-13, 151),
            (17, 124),
            (23, 112),
            (16, 104),
            (8, 103),
            (5, 109),
            (-15, 134),
            (-45, 153),
            (-91, 161),
            (-98, 164),
        ]
        yield rim("cowl", "vermilion", shell)
        yield rim("lip", "cream", [(-81, 169), (-79, 173), (-58, 169), (-57, 165), (-81, 169)])
        yield rim("edge", "gold", [(-50, 164), (-49, 168), (-45, 167), (-44, 163), (-50, 164)])
        for s in HANDS:
            yield dot(f"lamp.seat{s}", "gun", (534, 799, s * 164), 20, -13, 13, 24)
            yield dot(f"lamp.pin{s}", "alloy", (534, 799, s * 177), 12, -6, 6, 6)


def fork(axle, detail):
    x, y, _ = axle
    dx, dy = x - 420, 858 - y
    reach = np.hypot(dx, dy)
    for s in HANDS:
        k = f"fork.{s}."
        foot = (x, y, s * 102)
        post = Frame.turn("z", degrees(atan2(dx, dy)), foot)
        yield dot(k + "lug", "gun", foot, 41, -17, 17, 24)
        for label, paint, low, high, radius in [
            ("slider", "black", 0, 226, 34),
            ("collar", "gold", 197, 243, 38),
            ("stanchion", "alloy", 234, reach - 140, 24),
            ("sleeve", "gold", reach - 164, reach - 9, 31),
            ("cap", "black", reach - 9, reach + 13, 31),
        ]:
            yield from post.carry(
                [disk(k + label, paint, (0, 0, 0), -high, -low, radius, 3, "down", 14 + 6 * detail)]
            )
        if detail:
            for j in range(12):
                t = 239 + j * 9.8
                yield from post.carry(
                    [disk(k + f"ring{j}", "tyre", (0, 0, 0), -t - 10, -t, 35, 4, "down", 16)]
                )
    yield tube(
        "fork.hose",
        "gun",
        [(x - 129, y + 17, 87), (x - 145, y + 124, 151), (473, 651, 147), (515, 741, 79)],
        6,
    )


def inspect(model, record, trail):
    faces = dict(geometry(model, record))
    level = record["level"]
    for key in ("front", "rear"):
        tyre = key + ".tyre"
        if tyre not in faces:
            raise ValueError(f"{level} ground unknown. Restore {tyre}.")
        low = faces[tyre][:, :, 1].min()
        if abs(low) > 0.01:
            raise ValueError(f"{tyre} ends at {low:.2f} mm. Refit the tyre to the ground.")
    for name in ("front", "guard"):
        if name not in record["mounts"]:
            raise ValueError(f"{level} guard check unknown. Restore the {name} mount.")
    x, y, _ = record["mounts"]["front"]["at_mm"]
    gap = Joints(faces, level).require_gap(
        "front.tyre",
        "front.guard",
        (x, 2 * y - 18, 0),
        (x, 2 * y + 67, 0),
        target=record["mounts"]["guard"]["at_mm"][1] - 2 * y,
        tolerance=0.02,
        label="front guard gap",
        remedy="Raise the mudguard to clear the new crown.",
    )
    opposed = ("band", "bowl", "cage") if trail else ("cowl", "bowl", "band")
    pairs = [(surface, "lamp." + lamp) for surface in ("front.tyre", "front.guard") for lamp in opposed]
    for _, moving, fixed in crossings(faces, level, pairs=pairs, poses=[Frame()]):
        raise ValueError(f"{level} {moving} crosses {fixed}. Raise the lamp or extend the fork.")
    return gap


def draw(args):
    trail = args.swap
    # The two end points of the conversion. Keep the headstock and engine in place.
    front = (810, 350, 0) if trail else (690, 310, 0)
    tail = -125 - (120 if args.edit else 0)
    target = 48 if trail else 24
    crown = (front[0], 2 * front[1] + target, 0)
    gap = target - (28 if args.misfit else 0)
    lift = 0 if args.low_lamp else (94 if trail else 53)
    copies = {}
    for detail, level in enumerate(("far", "play", "close")):
        # Frame each service group independently before static grouping.
        groups = [
            ("front", front, (380, -144, 0), Frame(at=front).carry(wheel("front", front[1], trail, detail))),
            ("rear", REAR, (-396, -154, 0), Frame(at=REAR).carry(wheel("rear", REAR[1], trail, detail))),
            ("guard", crown, (368, 115, 0), Frame(at=front).carry(mudguard(front[1], gap, trail, detail))),
            ("crank", CRANK, (292, -644, 0), motor(detail)),
            ("saddle", (tail, 705, 0), (-344, 295, 0), saddle(tail, trail, detail)),
            ("tank", (0, 809, 0), (-116, 385, 0), tank(tail, trail, detail)),
            (
                "lamp",
                (598, 797 + lift, 0),
                (512, 259, 0),
                Frame(at=(0, lift, 0)).carry(headlamp(trail, detail)),
            ),
            ("bars", (420, 858, 0), (169, 333, 0), cockpit(trail, detail)),
            ("pipe", (244, 571, 35), (-394, -597, 277), exhaust(trail, detail)),
            ("sides", (-351, 552, 0), (-762, 209, 296), sides(args.custom, detail)),
        ]
        parts = [*cradle(detail), *fork(front, detail)]
        mounts = {}
        for name, centre, spread, pieces in groups:
            offset = spread if args.explode else (0, 0, 0)
            if not args.explode:
                mounts[name] = centre
            parts.extend(Frame(at=offset).carry(pieces))
        model, record = encode(parts, mounts, level, palette=PAINT)
        result = (
            "exploded, fit unverified"
            if args.explode
            else f"guard gap {inspect(model, record, trail):.3f} mm"
        )
        print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", result)
        copies[level] = model, record
    write_pack(args.folder, "racer", copies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="grow the tank 120 mm into the seat")
    parser.add_argument("--swap", action="store_true", help="fit the scrambler package")
    parser.add_argument(
        "--custom", action="store_true", help="replace the near race plate with a tool wallet"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--low-lamp", action="store_true", help="leave the old headlamp height")
    mode.add_argument("--misfit", action="store_true", help="misplace the front guard")
    mode.add_argument("--explode", action="store_true", help="separate static groups for inspection only")
    draw(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
