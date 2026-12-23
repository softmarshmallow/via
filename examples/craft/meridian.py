"""Meridian Arc 17. The spindle is the origin. Angles run right from the plumb line."""

import argparse
import sys
from dataclasses import dataclass
from math import asin, atan2, cos, degrees, hypot, pi, radians, sin
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import Frame, disk, inset, pipe, plate, rect, roundpath, turn

STOCK_READING = 17


@dataclass(frozen=True)
class Drawing:
    radius: int = 148
    land: bool = False
    windows: int = 11
    pointer: int = STOCK_READING
    arc_steps: int = 8
    rim: float = 1.05
    palm: int = 18


def polar(radius, angle):
    return radius * sin(radians(angle)), -radius * cos(radians(angle))


def arc(radius, a, b, steps):
    return [polar(radius, a + (b - a) * i / steps) for i in range(steps + 1)]


def sector(inner, outer, a, b, steps):
    return arc(outer, a, b, steps) + arc(inner, b, a, steps)


def shift(points, x, y):
    return [(u + x, v + y) for u, v in points]


def rotate(points, degrees):
    c, s = cos(radians(degrees)), sin(radians(degrees))
    return [(x * c - y * s, x * s + y * c) for x, y in points]


def screw(k, x, y, z, r=2, angle=0, metal="nickel"):
    yield disk(k + ".well", "bronze", (x, y, z), -0.35, 0.24, r + 0.48, 0.12, steps=24)
    # The open screwdriver channel is formed by a low bed and two cheeks.
    yield disk(k + ".bed", "iron", (x, y, z), 0.21, 0.48, r, 0.11, steps=24)
    for i in [-1, 1]:
        a = degrees(asin(0.13))
        cap = arc(r, a, 180 - a, 13)
        yield plate(
            k + (".east" if i == 1 else ".west"),
            metal,
            rotate(cap, angle + 90 * i),
            0.46,
            1.04,
            0.14,
            pos=(x, y, z),
        )


def window(r, a, b, n):
    # Rounded arc ends. Tangent radii are in mm.
    lo, hi = r - 41, r - 28
    t = 2.75
    da = degrees(t / (lo + t))
    db = degrees(t / (hi - t))
    v = arc(hi, a + db, b - db, n)

    def corner(rad, ang, aa, bb):
        x, y = polar(rad, ang)
        return shift(arc(t, ang + aa, ang + bb, 5)[1:], x, y)

    v += corner(hi - t, b - db, 0, 90)
    x, y = polar(lo + t, b - da)
    u, w = polar(t, b - da + 90)
    v.append((x + u, y + w))
    v += corner(lo + t, b - da, 90, 180)
    v += arc(lo, b - da, a + da, n)[1:]
    v += corner(lo + t, a + da, 180, 270)
    x, y = polar(hi - t, a + db)
    u, w = polar(t, a + db + 270)
    v.append((x + u, y + w))
    return v + corner(hi - t, a + db, 270, 360)[:-1]


def slots(c):
    if c.windows % 2 != 1 or c.windows < 5:
        raise ValueError("limb / reliefs: choose an odd count of at least 5 to keep a centre")
    pitch = 114 / c.windows
    half = (pitch - degrees(4.3 / (c.radius - 41))) / 2
    if radians(2 * half) * (c.radius - 41) < 8:
        raise ValueError("limb / reliefs: leave 8 mm clear for the cutter or reduce the count")
    cuts = {}
    for i in range(-(c.windows // 2), c.windows // 2 + 1):
        a, b = i * pitch - half, i * pitch + half
        cuts[i] = window(c.radius, a, b, c.arc_steps)
    return cuts


def sector_frame(c):
    radius = c.radius
    cuts = slots(c)
    hole = cuts[0]
    yield plate(
        "limb.web",
        "brass",
        sector(radius - 46, radius, -63, 63, 108),
        -3.5,
        3.5,
        0.63,
        list(cuts.values()),
        steps=3,
    )
    yield plate("limb.selected", "red", inset(hole, -c.rim - 0.61), 3.49, 4.29, 0.18, [inset(hole, -0.61)])
    for side in [-1, 1]:
        for r in [radius - 35, radius - 7]:
            x, y = polar(r, side * 60.75 if r > radius - 20 else side * 59.8)
            yield from screw(f"limb.fastener.{side}.{r - radius}", x, y, 3.54, 1.88, r + side * 28)
    for i, (r, t, z, w, m) in enumerate(
        [
            (-46, -43, 3.43, 1.9, "bronze"),
            (-45.4, -44.3, 5.29, 0.55, "honey"),
            (-26, -23, 3.42, 1.93, "blue"),
            (-25.2, -24.5, 5.31, 0.5, "honey"),
            (-23, -4.8, 3.46, 0.93, "iron"),
            (-5.4, -0.2, 3.42, 2.72, "brass"),
            (-4, -1.2, 6.13, 0.47, "blue"),
            (-2.1, -1.6, 6.57, 0.26, "honey"),
        ]
    ):
        yield plate(
            "limb.reed." + str(i),
            m,
            sector(radius + r, radius + t, -62.6, 62.6, 112),
            z,
            z + w,
            min(0.46, w * 0.29, (t - r) * 0.24),
        )

    def scale(x, y):
        return ((degrees(atan2(x, -y)) + 63) / 126, (hypot(x, y) - (radius - 22)) / 16)

    yield plate(
        "limb.dial", "ivory", sector(radius - 22, radius - 6, -62.9, 62.9, 156), 4.36, 5.02, 0.105, uv=scale
    )
    yield plate(
        "limb.reverse",
        "table",
        sector(radius - 23, radius - 6, -61.85, 61.85, 128),
        -4.3,
        -3.49,
        0.3,
        reverse_uv=True,
        uv=lambda x, y: (0.5 - degrees(atan2(x, -y)) / 124, (hypot(x, y) - (radius - 23)) / 17),
    )
    for r in [radius - 21, radius - 8]:
        yield plate(
            "limb.reverse." + str(r - radius),
            "honey",
            sector(r, r + 0.63, -61, 61, 128),
            -4.59,
            -4.26,
            0.11,
        )


def ribs(c):
    radius = c.radius
    # Each rib has its own long opening, a polished shoulder and a flaring foot.
    for a in [-59, -30, 0, 30, 59]:
        k = "rib." + str(a)
        end = radius - 45.5
        line = [
            (-4.5, 18),
            (4.5, 18),
            (7, 28),
            (5.5, end - 12),
            (10, end),
            (7.7, end + 2),
            (-7.7, end + 2),
            (-10, end),
            (-5.5, end - 12),
            (-7, 28),
        ]
        if a == -30 and c.land:
            # Give the fixed washer a wider landing without closing the pierced rib.
            line[3:6] = [
                (5.5, end - 18),
                (13.3, end - 12),
                (13.3, end - 1),
                (9, end + 1.5),
                (6, end + 2),
                (5.1, end + 5.9),
                (2.2, end + 5.9),
                (1.5, end + 2),
            ]
        shape = roundpath([(x, -y) for x, y in line], 1.45, 4)
        slot = rect(0, -(end + 18) / 2, 5.3, end - 52, 2.45)
        openings = [slot]
        if a == -30:
            openings = [rect(0, -45, 5.3, 18, 2.45), rect(0, -(69 + end - 17) / 2, 5.3, end - 86, 2.45)]
        yield plate(k, "brass", shape, -3.26, 3.24, 0.56, openings, yaw=a)
        for side in (-1, 1):
            yield plate(
                k + ".fillet." + str(side),
                "bronze",
                rect(side * 4.14, -(end + 19) / 2, 1.08, end - 45, 0.47),
                3.23,
                3.94,
                0.245,
                yaw=a,
            )
        x, y = polar(end - 6, a)
        yield from screw(k + ".bolt", x, y, 3.24, 1.58, a + 34, metal="iron")
    yield plate("bridge.crescent", "bronze", sector(25, 33, -60, 60, 62), 3.19, 4.44, 0.35)
    yield plate("bridge.line", "honey", sector(26.7, 27.3, -58, 58, 62), 4.42, 4.8, 0.13)
    for a in [-56, -30, 0, 30, 56]:
        x, y = polar(30, a)
        yield disk("bridge.stud." + str(a), "honey", (x, y, 4.4), 0, 1, 1.4, 0.3, steps=24)


def pointer(radius):
    a = STOCK_READING
    tip = radius - 20.8
    # Keep the tip in its stock frame so the engraved surfaces travel with it.
    stock_tip = Drawing.radius - 20.8
    travel = (*polar(tip - stock_tip, a), 0)
    arm = [
        (-7, 0),
        (-5, -27),
        (-4.3, -tip + 18),
        (-6, -tip + 9),
        (0, -tip),
        (6, -tip + 9),
        (4.3, -tip + 18),
        (5, -27),
        (7, 0),
    ]
    yield plate(
        "index.arm", "iron", arm, 7.8, 10.3, 0.37, [rect(0, -(tip - 6) / 2, 3.85, tip - 58, 1.7)], yaw=a
    )
    for side in [-1, 1]:
        yield plate(
            "index.rail." + str(side),
            "honey",
            rect(side * 3.25, -(tip - 4) / 2, 1.03, tip - 48, 0.47),
            10.28,
            10.76,
            0.17,
            yaw=a,
        )
    yield plate(
        "index.vermilion",
        "red",
        [(-4, -stock_tip + 12), (0, -stock_tip + 0.7), (4, -stock_tip + 12)],
        10.28,
        10.96,
        0.12,
        pos=travel,
        yaw=a,
    )
    yield plate(
        "index.hairline",
        "bone",
        [(-0.32, -stock_tip + 10), (0, -stock_tip + 1.8), (0.32, -stock_tip + 10)],
        10.95,
        11.09,
        0.035,
        pos=travel,
        yaw=a,
    )
    x, y = polar(tip - 17, a)
    yield from screw("index.pin", x, y, 10.33, 1.7, a)


def pivot():
    for i, (r, lo, hi, m) in enumerate(
        [
            (20, -6, 5, "bronze"),
            (18, 4.9, 7.88, "honey"),
            (15, 7.8, 10.6, "brass"),
            (12, 10.5, 11.7, "blue"),
            (8, 11.65, 13.8, "honey"),
            (6, 13.7, 17, "knurl"),
            (5.8, 16.95, 18, "brass"),
        ]
    ):
        yield disk("pivot." + str(i), m, (0, 0, 0), lo, hi, r, 0.43, steps=72)
    yield from screw("pivot.lock", 0, 0, 18, 3.52, 34)
    for i in range(12):
        x, y = polar(10, i * 30)
        yield disk("pivot.pearl." + str(i), "honey", (x, y, 11.69), 0, 0.43, 0.65, 0.17, steps=16)


def clamp(radius):
    a = STOCK_READING
    travel = (*polar(radius - Drawing.radius, a), 0)
    # The travelling clamp wraps below the rim. Its lip stops short of the dial.
    yield plate(
        "index.clamp", "brass", rect(0, -Drawing.radius - 4, 32, 11, 2.5), -6, 8, 0.88, pos=travel, yaw=a
    )
    yield plate(
        "index.shoe",
        "blue",
        rect(0, -Drawing.radius - 0.3, 30, 11, 1.4),
        7.9,
        10.24,
        0.52,
        pos=travel,
        yaw=a,
    )
    for i in (-1, 1):
        x, y = polar(radius, i * degrees(11 / radius) + a)
        yield from screw("index.shoe." + str(i), x, y, 10.24, 1.65, a - 28)
    x, y = polar(radius + 3, a)
    for k, lo, hi, r, m in [
        ("hub", 9.9, 12, 7.5, "bronze"),
        ("wheel", 11.9, 17, 6.4, "knurl"),
        ("top", 16.9, 17.7, 6.15, "honey"),
    ]:
        yield disk("index." + k, m, (x, y, 0), lo, hi, r, 0.31)
    yield from screw("index.drum", x, y, 17.71, 2.63, 72)
    x, y = polar(radius + 12.5, a)
    for j, (lo, hi, r, m) in enumerate(
        [
            (-23, 22, 2.1, "nickel"),
            (-22, -16, 5, "knurl"),
            (-15, -12, 3.4, "bronze"),
            (12, 15, 3.4, "bronze"),
            (15, 26, 6, "knurl"),
            (26, 27.4, 5.8, "honey"),
        ]
    ):
        yield disk("index.worm." + str(j), m, (x, y, 0), lo, hi, r, 0.27, axis="x", steps=36, yaw=a)
    for side in [-1, 1]:
        yield plate(
            "index.yoke." + str(side),
            "brass",
            rect(side * 10, -Drawing.radius - 9, 4.2, 14, 1.5),
            -4.2,
            4.2,
            0.64,
            pos=travel,
            yaw=a,
        )
    for i in (-1, 1):
        bar = [
            (i * x, -Drawing.radius + y)
            for x, y in [
                (2.7, 34),
                (11.6 + i * 1.3, 23),
                (11.6 + i * 1.3, 4),
                (10.5 + i * 1.3, 4),
                (10.5 + i * 1.3, 22),
                (1.8, 31),
            ]
        ]
        yield plate("index.fork." + str(i), "brass", bar, 8.28, 10.14, 0.34, pos=travel, yaw=a)


def telescope():
    centre = (0, 33, 0)

    def drum(k, m, a, b, r, edge=0.4, steps=72, **kw):
        return disk("scope." + k, m, centre, a, b, r, edge, "x", steps, **kw)

    yield drum("barrel", "blue", -99, 78, 12.2, 0.77)
    yield drum("draw", "brass", 76, 104, 9.3)
    for j, (a, b, r, m) in enumerate(
        [
            (-100, -95, 14.4, "brass"),
            (-94, -92.3, 13.3, "bronze"),
            (-73, -71, 12.4, "honey"),
            (-68, -67.5, 12.45, "brass"),
            (53, 55, 12.5, "honey"),
            (58, 59, 12.5, "brass"),
            (66, 76, 13.25, "knurl"),
            (75.8, 78.3, 13.4, "honey"),
            (78.2, 81.7, 11, "iron"),
            (84, 85, 9.7, "bronze"),
            (87, 88, 9.7, "bronze"),
            (90, 91, 9.7, "bronze"),
            (95, 101, 11.7, "knurl"),
            (101, 104, 12, "brass"),
        ]
    ):
        yield drum("reed." + str(j), m, a, b, r, 0.26)
    # A stepped objective housing with a real sun hood and recessed glass.
    yield turn(
        "scope.hood",
        "brass",
        centre,
        [
            (-127, 18.6),
            (-127, 21),
            (-126.5, 21.6),
            (-124, 21.6),
            (-123.6, 21),
            (-122.8, 20.3),
            (-115, 20.3),
            (-113, 19.9),
            (-108, 16.3),
            (-103, 14.8),
            (-98, 14.8),
            (-97, 14.2),
            (-97, 11.7),
            (-101, 11.7),
            (-112, 16.8),
            (-114, 18.2),
            (-126.5, 18.2),
            (-127, 18.6),
        ],
        "x",
        96,
        smooth=True,
    )
    for i, x in enumerate([-122, -119.8, -117.6]):
        yield pipe("scope.groove." + str(i), "bronze", centre, x, x + 0.88, 20.57, 0.44, 0.12, "x", 88)
    yield pipe("scope.lining", "iron", centre, -126.6, -114.1, 18.33, 1.64, 0.31, "x", 88)
    for i, x in enumerate([-125.6, -123.9, -122.2]):
        yield pipe("scope.baffle." + str(i), "ink", centre, x, x + 0.6, 16.81, 0.91, 0.13, "x", 88)
    dome = [(-121.5 + 0.009 * r * r, r) for r in range(0, 17, 2)]
    yield turn("scope.glass", "lens", centre, dome + [(-116, 16), (-116, 0)], "x", 96, smooth=True)
    yield pipe("scope.retainer", "honey", centre, -119.55, -117.65, 17.12, 1.92, 0.21, "x", 88)
    shape = [
        (102, 7),
        (102, 10),
        (105, 10),
        (108, 10.4),
        (111, 11.6),
        (114, 14.3),
        (116, 15.1),
        (118, 15.1),
        (119, 14.4),
        (119, 12),
        (118.7, 11.5),
        (116, 11),
        (111, 7),
        (102, 7),
    ]
    yield turn("scope.eyecup", "iron", centre, shape, "x", 80, smooth=True)
    yield drum("ocular", "iris", 103, 106.9, 7.05)


def saddles():
    centre = (0, 33, 0)
    # Housing for two saddles. Riveted strap returns over the top.
    yield plate("saddle.bridge", "brass", rect(0, 7, 99, 14, 4), -5.7, 4.7, 0.9)
    for a in [-1, 1]:
        x = 41 * a
        k = "saddle." + str(a)
        yield plate(k, "bronze", rect(x, 15, 13, 23, 2), -7, 7, 0.93)
        yield pipe(k + ".band", "brass", centre, x - 6.6, x + 6.6, 15, 3.1, 0.71, "x", 80)
        yield pipe(k + ".stripe", "honey", centre, x - 3.9, x + 3.9, 15.47, 0.7, 0.22, "x", 80)
        for face in [-1, 1]:
            yield disk(k + ".axle." + str(face), "brass", (x, 14, face * 8), -2, 2, 5, 0.51)
        yield from screw(k + ".adjust", x, 14, 10.01, 2.5, 18 * a)
        for d in [-1, 1]:
            yield disk(k + ".post." + str(d), "honey", (x, 33, d * 15), -2, 1.7, 3.85, 0.4)
        yield from screw(k + ".clamp", x, 33, 16.72, 2.34, 60 * a)
    # Tangent name plate with two fixing pins.
    yield plate("scope.tablet", "honey", rect(0, 33, 63, 14.2, 2.4), 10, 13.74, 0.55)
    yield plate(
        "scope.maker",
        "badge",
        rect(0, 33, 51, 12.7, 1.2),
        13.7,
        14.11,
        0.16,
        uv=lambda x, y: (x / 51 + 0.5, 0.5 - (y - 33) / 12.7),
    )
    for x in [-28, 28]:
        yield from screw("scope.rivet." + str(x), x, 33, 13.74, 1.18, 20)


def reverse_drum():
    # Rear focus drum
    for i, (r, z, h, m) in enumerate(
        [
            (14, -12, 7, "blue"),
            (12, -16, 4, "brass"),
            (11, -24, 8, "knurl"),
            (9, -25, 1.5, "honey"),
            (6, -26, 1.4, "iron"),
        ]
    ):
        yield disk("pivot.back." + str(i), m, (0, 0, z), 0, h, r, 0.56)
    yield pipe("pivot.reverse.lip", "honey", (0, 0, 0), -6.66, -5.94, 19.4, 1.3, 0.22)
    yield plate("bridge.return", "brass", sector(24, 34, -61, 61, 62), -4.31, -3.22, 0.35)
    for a in [-59, -30, 0, 30, 59]:
        x, y = polar(29, a)
        yield disk("bridge.back." + str(a), "iron", (x, y, -4.27), -1.1, 0, 2.55, 0.32, steps=28)
        yield disk("bridge.center." + str(a), "brass", (x, y, -5.31), -0.41, 0, 1.52, 0.17, steps=20)
    # Rose inlaid in the rear of the ratchet. Long points indicate cardinal directions.
    for i in range(8):
        a = i * 45
        r = 5 if i % 2 == 0 else 3.47
        yield plate(
            "pivot.rose." + str(i),
            "honey",
            rotate([(-0.63, -1.92), (0, -r), (0.63, -1.92), (0, -1.1)], a),
            -26.3,
            -25.97,
            0.052,
        )
    yield disk("pivot.heart", "red", (0, 0, -26.24), -0.43, 0.24, 1.1, 0.18, steps=24)


def handle(c):
    grip = (-58, -60, -35)
    # Bowed handle, with a smooth flare under the palm, axial flutes and fixed end rings.
    prof = [(0, 0), (0, 13), (4, 13), (8, 14.4), (10, 14.5)]
    for j in range(1, 24):
        t = j / 24
        prof.append(
            (10 + 84 * t, 14.5 + (c.palm - 14.5) * sin(pi * t) ** 2 - 2.25 * sin(2 * pi * t) * sin(pi * t))
        )
    prof += [(94, 14.5), (97, 14.3), (102, 12.5), (104, 12.5), (104, 0)]
    yield fluted_grip(grip, prof)
    for i, (a, b, r, m) in enumerate(
        [
            (-8, 6, 16, "brass"),
            (-9, -6, 16.8, "honey"),
            (-5, 1, 16.3, "blue"),
            (5, 8, 15.1, "bronze"),
            (9, 10.3, 14.76, "honey"),
            (94, 95.4, 15.06, "honey"),
            (98, 101, 15.4, "bronze"),
            (100, 112, 17.2, "brass"),
            (102, 107, 17.43, "blue"),
            (108, 110, 17.73, "honey"),
            (111, 115, 15, "bronze"),
            (114, 116, 11.1, "brass"),
        ]
    ):
        yield disk("grip.cuff." + str(i), m, grip, a, b, r, 0.61, "down", steps=60)
    for i, (x, y) in enumerate([(-31, -53), (-58, -111)]):
        k = "grip.anchor." + str(i)
        yield plate(k + ".arm", "bronze", rect((x - 58) / 2, y, abs(x + 58) + 17, 12, 3.7), -29, -13, 0.91)
        yield disk(k + ".post", "brass", (x, y, 0), -23, -2, 7, 0.56)
        yield disk(k + ".washer", "iron", (x, y, 0), -8, -3, 8, 0.4)
        if not i:
            yield disk(k + ".bush", "bronze", (x, y, 0), 3.22, 4.02, 4.94, 0.28)
        if not i:
            yield from screw(k + ".front", x, y, 4.04, 3.0, 68)
    # A drilled eye below the handle.
    yield plate(
        "grip.eye",
        "brass",
        rect(-58, -179, 14, 13, 4),
        -38,
        -32,
        0.59,
        [shift(arc(3.5, 0, 360, 32)[:-1], -58, -180)],
    )
    yield pipe("grip.eye.bush", "bronze", (-58, -180, -35), -3.3, 3.3, 3.6, 0.8, 0.22, steps=40)


def fluted_grip(origin, profile):
    """Cut twelve flutes and bow the stock, tapering both changes to zero at the ends."""
    stock = turn("grip.stock", "wood", origin, profile, "down", 132, smooth=True)
    x, y, z = stock.points.T
    length = profile[-1][0]
    t = -pi * y / length
    a = np.arctan2(z, x)
    r = np.hypot(x, z)
    wave = (1 + np.cos(12 * a)) / 2
    depth = 1.15 * wave**3 * np.sin(t) ** 2
    bow = -4.2 * np.sin(t) ** 4
    x -= depth * np.cos(a) - bow
    z -= depth * np.sin(a)

    # Preserve the slope of the turned profile while bending its tangent plane.
    nx, ny, nz = stock.normals.T
    radial = nx * np.cos(a) + nz * np.sin(a)
    twist = 18 * 1.15 * wave**2 * np.sin(12 * a) * np.sin(t) ** 2 / np.maximum(r - depth, 0.01)
    nx += radial * twist * np.sin(a)
    nz -= radial * twist * np.cos(a)
    ny += (pi / length) * np.sin(2 * t) * (-8.4 * nx * np.sin(t) ** 2 - 1.15 * radial * wave**3)
    stock.normals /= np.linalg.norm(stock.normals, axis=1, keepdims=True)
    return stock


def check_fit(model, receipt, drawing):
    parts = dict(geometry(model, receipt))
    web = tree(parts["limb.web"])
    for i in slots(drawing):
        x, y = polar(drawing.radius - 34.5, i * 114 / drawing.windows)
        if web.ray_cast((x, y, -10), (0, 0, 1))[0] is not None:
            raise ValueError(f"Blocked opening {i}. Restore the cut through the sector.")

    # Measure the opposing faces. The washer deliberately inserts up to 0.51 mm.
    frame = tree(np.concatenate([parts["limb.web"], parts["rib.-30"]]))
    washer = tree(parts["grip.anchor.1.washer"])
    supported = 0
    for row in range(20):
        for col in range(20):
            x, y = -63 + 0.25 + col * 0.5, -116 + 0.25 + row * 0.5
            seat = probe(washer, frame, (x, y, -10), (x, y, 0))
            if seat is not None and -0.51 <= seat.gap <= 0:
                supported += 1
    if supported != 400:
        raise ValueError(
            f"Meridian lower washer supported at {supported}/400 samples. "
            "Widen the -30 degree rib with --land or restore --radius 148."
        )
    print(f"lower washer {supported}/400, {drawing.windows} clear web openings")


def draw(folder, drawing):
    # Turn both fittings from their engraved stock pose about the fixed spindle.
    reading = Frame.turn("z", drawing.pointer - STOCK_READING)
    parts = [
        *sector_frame(drawing),
        *ribs(drawing),
        *reading.carry(pointer(drawing.radius)),
        *pivot(),
        *reading.carry(clamp(drawing.radius)),
        *telescope(),
        *saddles(),
        *reverse_drum(),
        *handle(drawing),
    ]
    mounts = {"axis": (0, 0, 18), "eye": (-58, -180, -35)}
    model, receipt = encode(parts, mounts, "close")
    check_fit(model, receipt, drawing)
    write_pack(folder, "meridian", {"close": (model, receipt)})
    print(len(parts), "parts", receipt["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--radius", type=int, choices=(Drawing.radius, 172), default=Drawing.radius)
    parser.add_argument("--land", action="store_true", help="add material behind the lower washer")
    parser.add_argument(
        "--pointer",
        type=int,
        choices=(STOCK_READING, -23),
        default=Drawing.pointer,
        help="reading in degrees",
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    draw(args.folder, Drawing(args.radius, args.land, pointer=args.pointer))
