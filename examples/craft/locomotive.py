"""Copper Kite 27. Millimetres, +X forward. The driving banks are a quarter turn apart."""

import argparse
import sys
from dataclasses import dataclass, replace
from itertools import pairwise
from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import Frame, disk, pipe, plate, rect, spar, turn

PAINT = {
    "bottle": ("0C685F", 0.38, 0.295, None),
    "jade": ("128978", 0.39, 0.33, None),
    "tar": ("20232C", 0.51, 0.44, None),
    "slate": ("3A414B", 0.58, 0.39, "turned"),
    "rubine": ("D83022", 0.28, 0.36, None),
    "steel": ("BBBEC0", 0.85, 0.32, "turned"),
    "gold": ("FBC265", 0.80, 0.3, None),
    "copper": ("ED8244", 0.79, 0.33, "turned"),
    "lemon": ("FFE4A0", 0.16, 0.38, None),
    "coal": ("1A1C22", 0.14, 0.6, None),
}


@dataclass(frozen=True)
class Stock:
    radius: int = 645
    pitch: int = 1510


THROW = 245
LINK = 2050
PIN = 49
BORE = 53
AXES = ("rear", "middle", "front")


def box(name, finish, pos, w, h, depth, bevel=6, yaw=0):
    edge = min(bevel, 0.36 * min(w, h, depth))
    return plate(name, finish, rect(0, 0, w, h), -depth / 2, depth / 2, edge, pos=pos, yaw=yaw, steps=1)


def circle(x, y, r, n=32):
    return [(x + r * cos(i * tau / n), y + r * sin(i * tau / n)) for i in range(n)]


def far_bank(parts):
    # Reflect the stock, reversing winding. All drive turns are about Z,
    # so they commute with this mirror across the XY plane.
    for p in parts:
        yield replace(
            p,
            name=p.name.replace(".right.", ".left."),
            at=(*p.at[:2], -p.at[2]),
            points=p.points * [1, 1, -1],
            normals=p.normals * [1, 1, -1],
            faces=p.faces[:, ::-1],
        )


def pair(parts):
    parts = list(parts)
    yield from parts
    yield from far_bank(parts)


def link(name, a, b, z, depth, bores):
    """Place the two holes on the finished blank before rotating about the crank."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    pose = Frame.turn("z", degrees(atan2(dy, dx)), at=(*a, z))
    yield from pose.carry(blank(name, depth, bores))


def blank(name, depth, bores):
    # The holes define the stock length. Re-measuring rounded endpoints
    # in each pose would manufacture tiny changes in the same blank.
    length = bores[-1]
    shoulder = [(0, -98), (86, -98), (150, -50), (length - 150, -50), (length - 86, -98), (length, -98)]
    for centre in bores[1:-1]:
        shoulder[3:3] = [(centre + x, y) for x, y in [(-150, -50), (-86, -98), (86, -98), (150, -50)]]
    tip = [(length + 98 * cos(t), 98 * sin(t)) for t in np.linspace(-pi / 2, pi / 2, 17)[1:]]
    path = shoulder + tip + [(x, -y) for x, y in shoulder[-2::-1]]
    path += [(98 * cos(t), 98 * sin(t)) for t in np.linspace(pi / 2, 1.5 * pi, 17)[1:-1]]
    yield plate(name, "steel", path, 0, depth, 5, holes=[circle(x, 0, BORE) for x in bores])
    for i, x in enumerate(bores):
        yield pipe(
            f"{name}.bush{i}",
            "gold",
            (x, 0, 0),
            depth,
            depth + 9,
            80,
            80 - BORE,
            2,
            steps=32,
        )
    for i, (left, right) in enumerate(pairwise(bores)):
        centre = (left + right) / 2
        yield box(
            f"{name}.flute{i}",
            "rubine",
            (centre, 0, depth + 1),
            right - left - 300,
            26,
            4,
            1,
        )


def crank(r, angle):
    return THROW * cos(angle), r + THROW * sin(angle)


def slider(pin, height, length):
    return pin[0] + sqrt(length**2 - (height - pin[1]) ** 2), height


def motion(stock, angle, slip=0):
    """Coupled crank pins carry an outboard connecting rod. A short return crank drives the valve."""
    name = "drive.right."
    r, pitch = stock.radius, stock.pitch
    pin = crank(r, angle)
    for i, key in enumerate(AXES):
        pos = (pin[0] + (i - 1) * pitch, pin[1], 0)
        end = 1010 if i == 1 else 878
        n = name + key
        yield disk(n + ".pin", "gold", pos, 700, end, PIN, 3, steps=32)
        yield disk(n + ".nut", "slate", pos, end - 8, end + 20, 65, 5, steps=6)
    yield from link(
        name + "coupler", (pin[0] - pitch, pin[1]), (pin[0] + pitch, pin[1]), 782, 62, [0, pitch, 2 * pitch]
    )
    cross = slider(pin, r, LINK)
    for p in link(name + "rod", pin, cross, 902, 64, [0, LINK]):
        yield p.translated((0, slip, 0))
    x = cross[0]
    yield box(name + "shoe", "slate", (x, r, 1035), 252, 198, 108, 15)
    yield disk(name + "wrist", "gold", (*cross, 0), 875, 1050, PIN, 3, steps=32)
    yield disk(name + "keeper", "steel", (*cross, 0), 864, 890, 76, 4, steps=8)
    yield disk(name + "piston", "steel", (x, r, 1035), 105, 1080, 51, 4, "x", 16)
    # An eccentric with a quarter-cycle lead. The return strap is outside the fastener.
    phase = angle + pi / 2
    lead, travel = 118, 2210
    ecc = (lead * cos(phase), r + lead * sin(phase))
    valve = slider(ecc, r + 380, travel)
    for key, a, b, z, h, d, length in [
        ("return", pin, ecc, 1052, 92, 60, hypot(THROW, lead)),
        ("valve", ecc, valve, 1104, 49, 34, travel),
    ]:
        centre = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z)
        pose = Frame.turn("z", degrees(atan2(b[1] - a[1], b[0] - a[0])), at=centre)
        yield from pose.carry([box(name + key, "steel", (0, 0, 0), length + 44, h, d, 7)])
    for key, p, start in [("eccentric", ecc, 1015), ("hinge", valve, 1040)]:
        yield disk(name + key, "copper", (*p, 0), start, 1130, 46, 4, steps=16)
        yield disk(name + key + ".cap", "steel", (*p, 0), 1130, 1144, 31, 3, steps=6)
    yield disk(name + "valve_stem", "steel", (*valve, 1052), -20, 870, 26, 3, "x", 16)


def check_drive(model, receipt):
    # Measure through each pin and both opposing walls at the mid-depth of the eye.
    faces = dict(geometry(model, receipt))
    values = []
    for side, sign in [("right", 1), ("left", -1)]:
        bank = "drive." + side + "."
        # Their Y and Z ranges overlap. Keep a positive axial margin through the sampled stroke.
        gap = faces[bank + "shoe"][:, :, 0].min() - faces[bank + "guide.hanger"][:, :, 0].max()
        if gap < 25:
            raise ValueError(
                f"{bank}guide.hanger to shoe {gap:.2f} mm. Move the hanger aft for 25 mm clearance."
            )
        for key, z, pins in [
            ("rod", 934, ["middle.pin", "wrist"]),
            ("coupler", 813, [s + ".pin" for s in AXES]),
        ]:
            wall = tree(faces[bank + key])
            for pin in pins:
                shaft = tree(faces[bank + pin])
                x, y, _ = receipt["parts"][bank + pin]["at_mm"]
                for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    sample = probe(shaft, wall, (x, y, z * sign), (x + 80 * dx, y + 80 * dy, z * sign))
                    if sample is None or abs(sample.gap - (BORE - PIN)) > 0.3:
                        gap = "unknown" if sample is None else f"{sample.gap:.2f} mm"
                        raise ValueError(
                            f"{bank + key} crank bore at {pin} has clearance {gap}. "
                            "Centre the eye on the pin for 4 mm radial play."
                        )
                    values.append(sample.gap)
    return values


def guides(stock, hanger):
    for i, s in enumerate([-1, 1]):
        yield box(f"drive.right.guide{i}", "steel", (2100, stock.radius + s * 131, 1035), 1130, 48, 94)
    yield box("drive.right.guide.hanger", "slate", (hanger, 962, 1035), 67, 1040, 90)


def gear(stock, angle, hanger, slip=0):
    yield from pair(guides(stock, hanger))
    yield from motion(stock, angle, slip)
    yield from far_bank(motion(stock, angle + pi / 2))


def sweep(stock, hanger):
    gaps = []
    for angle in range(0, 360, 15):
        parts = list(gear(stock, radians(angle), hanger))
        model, receipt = encode(parts, {}, "close", palette=PAINT)
        gaps.extend(check_drive(model, receipt))
    print(f"24 poses, {len(gaps)} bore samples, {min(gaps):.3f} to {max(gaps):.3f} mm")


def wheel(name, x, r, phase, driver):
    origin = (x, r, 0)
    # Machined tyre on a painted wheel centre. Leave the spokes and crank webs open.
    yield pipe(name + ".tyre", "steel", origin, 605, 750, r, 48, 8, steps=64)
    yield pipe(name + ".rim", "rubine", origin, 620, 738, r - 48, 52, 7)
    yield pipe(name + ".line", "lemon", origin, 738, 742, r - 60, 13, 1)
    yield disk(name + ".hub", "rubine", origin, 570, 757, 137, 11, steps=32)
    yield disk(name + ".boss", "gold", origin, 757, 765, 101, 3, steps=24)
    yield disk(name + ".cap", "slate", origin, 765, 778, 71, 4, steps=8)
    pose = Frame.turn("z", degrees(phase), at=origin)
    yield from pose.carry(wheel_centre(name, r, driver))


def wheel_centre(name, r, driver):
    count = 16 if driver else 10
    spoke = [(117, -18), (183, -28), (r - 160, -18), (r - 94, -38)]
    spoke += [(a, -b) for a, b in reversed(spoke)]
    for j in range(count):
        yield plate(
            f"{name}.spoke{j}",
            "rubine",
            spoke,
            638,
            716,
            6,
            yaw=degrees(j * tau / count),
            steps=1,
        )
    if driver:
        yield plate(
            name + ".web",
            "rubine",
            rect(THROW / 2, 0, THROW + 156, 189, 69),
            674,
            756,
            6,
        )
        arc = np.linspace(-0.81, 0.81, 21)
        weight = [(-u * cos(t), u * sin(t)) for u, ts in [(r - 93, arc), (r - 218, arc[::-1])] for t in ts]
        yield plate(name + ".balance", "tar", weight, 713, 740, 5)


def bank(stock, angle):
    r = stock.radius
    main = "drive.right."
    for j, key in enumerate(AXES):
        yield from wheel(main + key, (j - 1) * stock.pitch, r, angle, True)
    cylinder = main + "cylinder"
    pos = (0, r, 1052)
    yield disk(cylinder, "bottle", pos, 2670, 3530, 276, 27, "x")
    for i, x in enumerate([2670, 3530]):
        yield disk(f"{cylinder}.cap{i}", "slate", pos, x - 41, x + 41, 292, 9, "x")
        yield pipe(f"{cylinder}.ring{i}", "gold", pos, x - 16, x + 16, 298, 6, 2, "x")
        for j, (y, z) in enumerate(circle(r, 1052, 248, 12)):
            yield disk(f"{cylinder}.nut{i}.{j}", "steel", (x, y, z), -55, 55, 19, 3, "x", 6)
    yield disk(cylinder + ".gland", "copper", pos, 2500, 2640, 104, 9, "x", 24)
    yield disk(cylinder + ".inlet", "bottle", (0, r + 380, 1052), 2650, 3570, 146, 14, "x", 32)
    for i, x in enumerate([2650, 3570]):
        yield disk(f"{cylinder}.collar{i}", "gold", (x, r + 380, 1052), -30, 30, 159, 8, "x", 32)
    yield box(cylinder + ".bed", "tar", (3080, 1170, 917), 760, 640, 300, 22)


def chassis(stock, angle, hanger, slip):
    yield from gear(stock, angle, hanger, slip)
    yield from bank(stock, angle)
    yield from far_bank(bank(stock, angle + pi / 2))
    for i, key in enumerate(AXES):
        for side in [-1, 1]:
            yield box(
                f"drive.box.{key}.{side}",
                "slate",
                ((i - 1) * stock.pitch, stock.radius + 212, side * 447),
                284,
                651,
                171,
                27,
            )
        yield disk(
            "drive.axle." + key, "tar", ((i - 1) * stock.pitch, stock.radius, 0), -650, 650, 97, 8, steps=16
        )
    yield box("frame", "tar", (0, 1190, 0), 7440, 556, 1020, 28)
    yield box("deck", "slate", (120, 1490, 0), 8100, 90, 2470, 13)
    yield from trucks("pilot", [-3080, 3150], 419)
    for s in [-1, 1]:
        yield box(f"sill{s}", "rubine", (120, 1466, s * 1236), 8094, 120, 37)
        yield box(f"piping{s}", "gold", (120, 1500, s * 1256), 8090, 13, 6, 2)
    yield box("beam", "rubine", (4220, 967, 0), 224, 322, 2510, 22)
    yield box("nose", "tar", (3890, 1275, 0), 385, 375, 1810, 12)
    yield box("tongue", "slate", (4540, 932, 0), 505, 116, 170)
    yield box("claw", "tar", (4764, 932, 0), 140, 190, 274, 22)
    for s in [-1, 1]:
        yield disk(f"buffer{s}", "slate", (4310, 974, s * 913), 0, 222, 108, 13, "x", 20)
        yield disk(f"pad{s}", "tar", (4530, 974, s * 913), 0, 76, 212, 15, "x", 26)
        yield pipe(f"pad{s}.rim", "steel", (4530, 974, s * 913), 46, 66, 213, 7, 2, "x", 26)
    # Splayed pilot bars land on a V-shaped shoe below the buffer beam.
    for j in range(-8, 9):
        z = j * 142
        yield spar(f"rake{j}", "slate", [(4280, 847, z), (4950 - abs(j) * 61, 190, z)], 34, sides=6)
    yield spar("shoe", "tar", [(4462, 190, -1136), (4950, 190, 0), (4462, 190, 1136)], 62, sides=8)


def trucks(prefix, axles, radius):
    for j, x in enumerate(axles):
        name = f"{prefix}.truck{j}"
        yield disk(name + ".axle", "tar", (x, radius, 0), -630, 630, 91, 8, steps=16)
        yield box(name + ".bolster", "slate", (x, radius + 244, 0), 620, 628, 995, 13)
        for side in [-1, 1]:
            spring = f"{name}.spring{side}"
            yield box(spring, "tar", (x, radius + 138, side * 781), 208, 337, 120, 14)
            yield box(spring + ".grease", "slate", (x, radius, side * 845), 195, 190, 117, 18)
            for k in range(4):
                yield box(
                    spring + f".leaf{k}",
                    "steel",
                    (x, radius + 263 + 39 * k, side * 818),
                    510 + k * 91,
                    31,
                    78,
                )
            yield box(spring + ".clip", "slate", (x, radius + 326, side * 819), 118, 194, 102)
        yield from pair(wheel(name + ".right.wheel", x, radius, 0.12, False))


def shell():
    hub = (0, 2310, 0)
    yield disk("boiler", "bottle", hub, -2250, 2380, 738, 35, "x", 80)
    yield disk("smokebox", "slate", hub, 2335, 3690, 757, 24, "x", 80)
    for i, x in enumerate([-1940, -1180, -405, 504, 1400, 2340, 3550]):
        name = f"jacket{i}"
        radius = 772 if x >= 2340 else 752
        yield pipe(name, "tar", hub, x - 39, x + 39, radius, radius - 723, 5, "x", 80)
        yield pipe(name + ".band", "gold", hub, x - 24, x + 24, radius + 5, 6, 2, "x", 80)
    for i in range(5):
        yield box(f"saddle{i}", "tar", (-1540 + 1110 * i, 1670, 0), 203, 260, 1060, 28)
    # Turn the smokebox door concentrically, then add discrete dogs and hinge pins.
    yield pipe("door.ring", "tar", hub, 3680, 3750, 745, 110, 11, "x", 80)
    yield pipe("door.line", "gold", hub, 3750, 3759, 690, 18, 3, "x", 80)
    yield turn(
        "door",
        "slate",
        hub,
        [(3682, 0), (3682, 654), (3760, 652), (3810, 590), (3870, 400), (3888, 0)],
        "x",
        72,
        smooth=True,
    )
    for i, (y, z) in enumerate(circle(2310, 0, 615, 14)):
        yield disk(f"door.dog{i}", "tar", (3800, y, z), -68, 32, 51, 5, "x", 8)
        yield disk(f"door.head{i}", "gold", (3830, y, z), 0, 24, 33, 3, "x", 6)
    for sign in [-1, 1]:
        y = 2310 + sign * 254
        yield box(f"hinge{sign}", "tar", (3842, y, -463), 84, 97, 521)
        yield disk(f"pin{sign}", "copper", (3842, y, -716), -104, 104, 43, 5, "down", 16)
    yield disk("roundel", "gold", hub, 3870, 3921, 261, 10, "x")
    yield disk("roundel.red", "rubine", hub, 3921, 3929, 221, 3, "x")
    yield from numerals("number", (3933, 2310, 0), 1, front=True)
    # A hollow flared stack, twin sand domes and a bell in a cast yoke.
    stack = (3090, 3000, 0)
    profile = [
        (0, 334),
        (-47, 354),
        (-108, 286),
        (-150, 212),
        (-525, 235),
        (-741, 420),
        (-864, 424),
        (-935, 389),
        (-935, 337),
        (-814, 336),
        (-492, 178),
        (-32, 166),
        (0, 334),
    ]
    yield turn("stack", "tar", stack, profile[::-1], "down", 64, smooth=True)
    yield pipe("stack.rim", "copper", stack, -889, -800, 436, 26, 6, "down")
    yield pipe("stack.band", "gold", stack, -550, -512, 255, 24, 4, "down")
    for j, (x, r, h) in enumerate([(-1460, 271, 463), (-9, 334, 553), (1740, 234, 380)]):
        name = f"dome{j}"
        # Stations run down from crown to foot.
        profile = [
            (-h, 0),
            (-h, 0.45 * r),
            (55 - h, 0.93 * r),
            (115 - h, r),
            (-94, r),
            (-42, 1.25 * r),
            (51, 1.25 * r),
            (51, 0),
        ]
        yield turn(name, "bottle" if j else "copper", (x, 3045, 0), profile, "down", 48, smooth=True)
        for i, d in enumerate([-101, 105 - h]):
            yield pipe(f"{name}.band{i}", "gold", (x, 3045, 0), d - 14, d + 14, r + 12, 29, 4, "down", 48)
        yield disk(name + ".cap", "gold", (x, 3045 + h, 0), -24, 5, r * 0.55, 5, "down", 32)
    yield turn(
        "bell",
        "gold",
        (920, 3080, 0),
        [
            (-360, 0),
            (-360, 43),
            (-306, 98),
            (-160, 115),
            (-96, 169),
            (-76, 178),
            (-76, 147),
            (-150, 86),
            (-252, 0),
        ],
        "down",
        32,
        smooth=True,
    )
    for s in [-1, 1]:
        yield box(f"yoke{s}", "slate", (920, 3196, s * 193), 70, 429, 61)
    yield disk("bell.pin", "copper", (920, 3370, 0), -244, 244, 36, 3, steps=16)
    yield from pair(services())


def services():
    for i, (y, z, r) in enumerate([(2460, 819, 26), (1890, 786, 49), (1740, 871, 26)]):
        name = f"services.right.line{i}"
        yield disk(name, "gold" if not i else "copper", (0, y, z), -1980, 3460, r, 4, "x", 16)
        for j, x in enumerate([-1925, -850, 280, 1430, 2380, 3380]):
            key = f"{name}.foot{j}"
            yield disk(key, "slate", (x, y, 0), 461, z + 13, r + 3, 3, steps=10)
            yield disk(key + ".collar", "gold", (x, y, z), -32, 32, r + 14, 4, "x", 16)
    yield spar(
        "services.right.drop",
        "copper",
        [
            (1740, 3290, 161),
            (1740, 3220, 364),
            (1740, 2920, 615),
            (1740, 2525, 786),
            (1740, 2010, 807),
            (1800, 1890, 804),
        ],
        24,
        sides=10,
    )
    yield disk("services.right.valve", "gold", (280, 1890, 892), -112, 0, 89, 5, steps=16)
    yield pipe("services.right.wheel", "rubine", (280, 1890, 966), -14, 14, 144, 28, 4, steps=32)
    for j in range(6):
        a = radians(j * 60)
        yield box(
            f"services.right.wheel.spoke{j}",
            "rubine",
            (280 + 79 * cos(a), 1890 + 79 * sin(a), 966),
            106,
            21,
            23,
            4,
            j * 60,
        )
    yield disk("services.right.spindle", "gold", (280, 1890, 0), 885, 998, 32, 4, steps=12)


def forward(p):
    """Turn a side elevation into a front elevation about its local origin."""

    def rotate(v):
        return v[:, [2, 1, 0]] * [1, 1, -1]

    return replace(p, points=rotate(p.points), normals=rotate(p.normals))


def numerals(name, pos, scale, front=False):
    # The cast 27 uses two drawn contours. The figures also fit the smaller cab plates.
    two = [
        (-150, 49),
        (-150, 97),
        (-121, 126),
        (-49, 126),
        (-15, 96),
        (-15, 33),
        (-108, -72),
        (-108, -85),
        (-50, -85),
        (-50, -63),
        (-12, -63),
        (-12, -124),
        (-151, -124),
        (-151, -63),
        (-58, 44),
        (-58, 75),
        (-68, 85),
        (-98, 85),
        (-109, 74),
        (-109, 49),
    ]
    seven = [
        (15, 126),
        (151, 126),
        (151, 79),
        (77, -124),
        (30, -124),
        (105, 85),
        (54, 85),
        (54, 59),
        (15, 59),
    ]
    for i, path in enumerate([two, seven]):
        figure = plate(f"{name}.{i}", "lemon", [(x * scale, y * scale) for x, y in path], -5, 12, 2, pos=pos)
        yield forward(figure) if front else figure


def lamp(key, x, y, z, size):
    """Cast lamp housing, cut shade, reflector and a warm inset lens."""
    origin = (x, y, z)
    for i, (finish, r, lo, hi) in enumerate(
        [
            ("tar", 1, -0.8, 0.1),
            ("gold", 1.04, 0.1, 0.3),
            ("slate", 0.91, 0.3, 0.41),
            ("lemon", 0.77, 0.41, 0.49),
        ]
    ):
        yield disk(f"{key}.{i}", finish, origin, lo * size, hi * size, size * r, size * 0.042, "x", 32)
    # Raised keeper across a separate reflector. A short crown houses the flue.
    for side in (-1, 1):
        yield disk(
            f"{key}.guard{side}",
            "gold",
            (x + size * 0.52, y + side * size * 0.34, z),
            -size * 0.81,
            size * 0.81,
            size * 0.027,
            1,
            steps=8,
        )
    yield pipe(key + ".lip", "copper", origin, 0.45 * size, 0.55 * size, 0.88 * size, 0.12 * size, 3, "x", 32)
    yield disk(
        key + ".chimney",
        "slate",
        (x - size * 0.35, y + size, z),
        -0.41 * size,
        0.17 * size,
        size * 0.31,
        4,
        "down",
        16,
    )
    yield disk(
        key + ".hat",
        "gold",
        (x - size * 0.35, y + size, z),
        -0.45 * size,
        -0.35 * size,
        size * 0.39,
        4,
        "down",
        16,
    )


def fittings():
    yield box("lamp.bracket", "slate", (3660, 3050, 0), 451, 91, 258)
    yield box("lamp.base", "tar", (3810, 3120, 0), 165, 189, 192)
    yield from lamp("headlamp", 3810, 3400, 0, 231)
    for side in [-1, 1]:
        key = f"pilot.{side}"
        yield from lamp(key, 3910, 1774, side * 972, 149)
        yield box(key + ".base", "slate", (3910, 1590, side * 972), 195, 123, 256)
        yield box(key + ".rail", "gold", (3490, 2058, side * 1132), 931, 48, 54)
        for j, x in enumerate([3047, 3470, 3931]):
            yield disk(key + f".post{j}", "gold", (x, 2047, side * 1132), 0, 551, 19, 2, "down", 12)
            yield disk(key + f".knop{j}", "slate", (x, 2047, side * 1132), -43, 55, 33, 9, "down", 12)
        # Exhaust bends disappear into the sides of the smokebox.
        yield spar(
            key + ".exhaust",
            "slate",
            [
                (2800, 1120, side * 990),
                (2800, 1730, side * 990),
                (2800, 1930, side * 950),
                (2800, 2070, side * 851),
                (2800, 2160, side * 655),
            ],
            76,
            sides=12,
        )
        for j, y in enumerate([1440, 1700, 1805]):
            yield disk(key + f".joint{j}", "copper", (2800, y, side * 985), -23, 23, 92, 4, "down", 16)
        for j in range(20):
            yield disk(
                key + f".bolt{j}", "steel", (-3730 + 404 * j, 1449, side * 1259), -12, 12, 17, 3, steps=8
            )
        for j in range(8):
            # Riveted cover below the deck.
            yield disk(
                key + f".stud{j}", "gold", (2710 + j * 109, 1157, side * 1140), -20, 20, 18, 3, steps=6
            )
        yield box(key + ".stripe", "gold", (3100, 1163, side * 1142), 842, 77, 21)
        for j in range(3):
            yield box(key + f".tread{j}", "slate", (3958, 427 + j * 300, side * 998), 321, 48, 384)
        yield box(key + ".stringer", "tar", (4027, 806, side * 856), 108, 904, 92)
        for j, x in enumerate([-6440, -5270]):
            spring = f"tender.hanger{side}.{j}"
            yield box(spring, "tar", (x, 850, side * 823), 110, 475, 89)
            yield disk(spring + ".pin", "steel", (x, 815, side * 865), -26, 32, 76, 6, steps=12)
    for j, x in enumerate([-1700, -1110]):
        yield disk(f"whistle{j}", "copper", (x, 3020, 0), -570, 16, 41, 4, "down", 16)
        yield pipe(f"whistle{j}.tube", "gold", (x, 3020, 0), -716 + 80 * j, -422, 73, 36, 4, "down", 20)
    yield pipe("boiler.girdle", "gold", (0, 2310, 0), 2250, 2270, 752, 25, 4, "x")
    for i, (y, z) in enumerate(circle(2310, 0, 777, 40)):
        yield disk(f"latch{i}", "steel", (3562, y, z), -14, 14, 23, 4, "x", 8)
    yield from pair(compressor())
    yield from pair(footboard())


def footboard():
    """Narrow boarding steps on the tender and steam hoses on the beam."""
    for i, x in enumerate([-7140, -4620]):
        name = f"tender.right.access{i}"
        yield box(name + ".rail", "slate", (x, 1520, 1147), 121, 927, 72)
        for k in range(4):
            yield box(name + f".tread{k}", "gold", (x, 1120 + 253 * k, 1152), 347, 34, 163)
    yield spar(
        "pilot.right.hose",
        "tar",
        [
            (4330, 1088, 538),
            (4480, 1005, 538),
            (4630, 795, 511),
            (4660, 584, 445),
            (4615, 458, 333),
            (4585, 485, 187),
        ],
        37,
        sides=12,
        start=(0, -1, 0),
    )
    yield disk("pilot.right.plug", "gold", (4585, 483, 0), 127, 226, 53, 7, steps=16)
    yield disk("pilot.right.fitting", "copper", (4312, 1088, 538), -45, 75, 64, 9, "x", 12)
    for j in range(4):
        yield disk(f"pilot.right.anchor{j}", "gold", (4335, 1066, 712 + 133 * j), -32, 21, 23, 5, "x", 6)
    for j in range(11):
        yield disk(f"cab.right.rivet{j}", "gold", (-3610 + 148 * j, 1664, 1080), -6, 17, 13, 3, steps=8)


def compressor():
    # Outside the running board on either side, a ribbed air pump and return line.
    key = "pump.right."
    pos = (-864, 1553, 968)
    yield disk(key + "base", "slate", pos, -759, 8, 109, 9, "down", 24)
    for i in range(14):
        y = -382 - 22 * i
        yield disk(key + f"fin{i}", "steel", pos, y - 10, y, 132, 2, "down", 20)
    for j in range(2):
        d = -157 - 496 * j
        yield disk(key + f"head{j}", "tar", pos, d - 108, d + 108, 148, 11, "down", 32)
        yield pipe(key + f"line{j}", "gold", pos, d - 76, d - 52, 154, 9, 3, "down", 32)
    for j in range(3):
        x = -557 + j * 64
        y = 2132 + j * 46
        points = [
            (-803, y, 972),
            (x - 122, y, 972),
            (x, y - 110, 972),
            (x, 1744 + j * 52, 972),
            (x + 121, 1616 + j * 52, 972),
            (899, 1616 + j * 52, 972),
        ]
        yield spar(key + f"tube{j}", "copper", points, 15, sides=8)
    yield disk(key + "cap", "slate", (902, 1550, 966), -232, 24, 58, 6, "down", 16)


def cab_side():
    name = "cab.right."
    origin = (-2870, 0, 0)
    windows = [rect(x, 2815, 658, 862, 161) for x in [-411, 411]]
    yield plate(name + "side", "bottle", rect(0, 2460, 1820, 1850), 1012, 1080, 14, windows, origin)
    for i, x in enumerate([-411, 411]):
        yield plate(
            name + f"bezel{i}", "gold", rect(x, 2815, 744, 948, 201), 1080, 1107, 6, [windows[i]], origin
        )
        yield box(name + f"midrail{i}", "bottle", (x - 2870, 3038, 1045), 685, 43, 57)
    for i, y in enumerate([1610, 2290, 3330]):
        yield box(name + f"strake{i}", "gold", (-2870, y, 1088), 1792, 24, 18, 4)
    for i, x in enumerate([-3714, -2026]):
        yield box(name + f"trim{i}", "gold", (x, 1950, 1088), 26, 656, 18, 4)
    yield plate(name + "plate", "gold", rect(0, 0, 748, 422, 86), 0, 24, 6, pos=(-2870, 1950, 1080))
    yield plate(name + "inlay", "tar", rect(0, 0, 690, 364, 65), 0, 12, 4, pos=(-2870, 1950, 1104))
    yield from numerals(name + "serial", (-2870, 1950, 1120), 1.07)
    for j, x in enumerate([-3140, -2600]):
        yield disk(name + f"stud{j}", "gold", (x, 1950, 1116), 0, 17, 28, 4, steps=8)
    yield disk(name + "hand", "gold", (-3790, 2900, 1170), 0, 1320, 24, 3, "down", 16)
    for i, y in enumerate([2900, 1580]):
        yield disk(name + f"foot{i}", "slate", (-3781, y, 0), 964, 1200, 34, 5, steps=12)
    for i in range(3):
        yield box(name + f"step{i}", "slate", (-3640, 518 + 306 * i, 977 + i * 93), 490, 54, 301)
    yield box(name + "ladder", "tar", (-3750, 985, 1042), 97, 1120, 160)


def cab():
    yield from pair(cab_side())
    # The roof is a shallow barrel vault with rolled eaves and a raised ridge vent.
    top = [(z, 3640 - 278 * (z / 1325) ** 2) for z in np.linspace(-1325, 1325, 25)]
    for j, x in enumerate([-1987, -3730]):
        roofline = [(z, y - 68) for z, y in top[2:-2]]
        if j:
            face = roofline + [(1080, 2995), (-1080, 2995)]
            holes = []
        else:
            face = roofline + [(1080, 1540), (-1080, 1540)]
            holes = [circle(z, 3100, 185, 32) for z in [-732, 732]]
        yield forward(plate(f"cab.bulkhead{j}", "bottle", face, -39, 39, 9, holes, (x, 0, 0)))
    for s in [-1, 1]:
        yield pipe(f"glass{s}", "gold", (-1987, 3100, s * 732), 39, 80, 221, 38, 6, "x")
        yield disk(f"eaves{s}", "copper", (0, 3349, s * 1310), -3978, -1760, 49, 6, "x", 20)
    yield forward(plate("cab.roof", "slate", top + [(x, y - 86) for x, y in reversed(top)], -3960, -1778, 12))
    yield box("cab.vent", "bottle", (-2850, 3660, 0), 1160, 142, 672)
    yield box("cab.cowl", "tar", (-2850, 3749, 0), 1280, 62, 764, 19)
    for j in range(3):
        yield box(f"cab.slit{j}", "gold", (-2850, 3620 + j * 39, 0), 1100, 10, 686, 2)
    yield disk("cab.backhead", "tar", (0, 2250, 0), -2380, -1972, 684, 22, "x")
    yield disk("cab.furnace", "copper", (0, 1990, 0), -2410, -2350, 279, 12, "x")
    yield disk("cab.hatch", "tar", (0, 1990, 0), -2436, -2390, 225, 11, "x")
    for i, z in enumerate([-342, 0, 342]):
        name = f"cab.gauge{i}"
        yield disk(name, "gold", (-2380, 2590, z), -68, 0, 133, 9, "x", 24)
        yield disk(name + ".dial", "lemon", (-2448, 2590, z), -4, 0, 109, 1, "x", 24)
        yield forward(box(name + ".needle", "tar", (-2456, 2603, z), 26, 153, 13, 3, 37 - i * 27))
    for s in [-1, 1]:
        yield box(f"bench{s}", "wood", (-3250, 2120, s * 765), 637, 117, 454, 29)
        yield box(f"stool{s}", "tar", (-3250, 1800, s * 765), 404, 562, 366)
        yield spar(f"lever{s}", "steel", [(-2820, 1520, s * 512), (-2540, 2370, s * 754)], 21)
        yield disk(f"lever{s}.head", "rubine", (-2540, 2370, s * 754), -74, 74, 48, 18, steps=16)


def tender():
    yield box("drawbar", "tar", (-4050, 915, 0), 1310, 113, 298)
    yield from trucks("tender", [-6830, -4900], 453)
    yield box("tender.bed", "slate", (-5870, 1130, 0), 3350, 268, 2150, 22)
    yield box("tender.base", "bottle", (-5870, 1660, 0), 3240, 842, 2080, 29)
    for side in [-1, 1]:
        name = f"tender.{side}"
        yield box(name + ".beam", "rubine", (-5870, 1195, side * 1080), 3355, 134, 60)
        for j, y in enumerate([1328, 1995]):
            yield box(name + f".line{j}", "gold", (-5870, y, side * 1042), 3095, 22, 18, 4)
        for j, x in enumerate([-7380, -6650, -5090, -4360]):
            yield box(name + f".post{j}", "jade", (x, 1660, side * 1050), 68, 638, 41, 9)
            for k, y in enumerate([1400, 1660, 1920]):
                yield disk(name + f".rivet{j}.{k}", "gold", (x, y, side * 1068), -21, 21, 24, 7, steps=8)
        for j, length in enumerate([656, 475, 291]):
            for s in [-1, 1]:
                yield box(
                    name + f".wing{j}.{s}",
                    "gold",
                    (-5870 + s * (184 + length / 2), 1760 - j * 83, side * 1048),
                    length,
                    37,
                    23,
                    6,
                    s * 6,
                )
        yield box(name + ".crest", "gold", (-5870, 1660, side * 1063), 318, 318, 37, 8, 45)
        yield box(name + ".gem", "rubine", (-5870, 1660, side * 1063), 215, 215, 66, 8, 45)


def load(tank):
    if tank:
        yield disk("tender.tank", "copper", (-5870, 2560, 0), -1380, 1380, 501, 103, "x", 48)
        for j, x in enumerate([-6900, -6160, -5550, -4840]):
            yield pipe(f"tender.hoop{j}", "tar", (x, 2560, 0), -54, 54, 523, 26, 7, "x", 48)
        yield disk("tender.lid", "gold", (-5870, 3060, 0), -101, 89, 220, 12, "down", 32)
        return
    for s in [-1, 1]:
        yield box(f"tender.bin{s}", "bottle", (-5870, 2270, s * 963), 3220, 418, 112)
        yield box(f"tender.edge{s}", "copper", (-5870, 2480, s * 963), 3250, 47, 135)
        yield box(f"tender.end{s}", "bottle", (-5870 + s * 1550, 2270, 0), 99, 403, 1830)
    yield box("tender.bunker", "coal", (-5870, 2220, 0), 3075, 359, 1870, 31)
    for i in range(13):
        for j in range(7):
            x, z = (i - 6) * 220, (j - 3) * 241
            y = 2530 + 87 * sin(27 * i + j * 6) + 113 * cos(x / 418) - abs(z) * 0.13
            piece = disk(
                f"tender.coal{i}.{j}",
                "coal",
                (x - 5870, y, z),
                -160,
                160,
                152 + 30 * cos(j + i * 3),
                43,
                steps=5,
                yaw=17 * i + 45 * j,
            )
            angle = cos(j * 4.18 + i * 31)
            rot = np.array([[1, 0, 0], [0, cos(angle), sin(angle)], [0, -sin(angle), cos(angle)]])
            yield replace(piece, points=piece.points @ rot, normals=piece.normals @ rot)


def draw(stock, angle, tank, hanger, slip):
    parts = [*chassis(stock, angle, hanger, slip), *shell(), *fittings(), *cab(), *tender(), *load(tank)]
    mounts = {"axle": (0, stock.radius, 0), "drawbar": (-4050, 915, 0)}
    model, receipt = encode(parts, mounts, "close", palette=PAINT)
    check_drive(model, receipt)
    print(len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", receipt["sha256"])
    return model, receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--angle", type=float, default=-52)
    parser.add_argument("--hanger", type=int, default=1610)
    parser.add_argument("--slip", type=float, default=0)
    for flag in ("edit", "tank", "sweep"):
        parser.add_argument("--" + flag, action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    stock = Stock(710, 1640) if args.edit else Stock()
    if args.sweep:
        sweep(stock, args.hanger)
    close = draw(stock, radians(args.angle), args.tank, args.hanger, args.slip)
    write_pack(args.folder, "locomotive", {"close": close})
