"""Orris. Keep the wheels fixed while rolling a loaded orbital slip.

Work in metres. X runs along the principal axle, Y is up in the dock.
"""

import argparse
import sys
from math import cos, radians, sin
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import disk, pipe, plate, rect, turn

# Painted ceramic tiles, dark structural members and copper heat sinks.
PAINT = {
    "chalk": ("E7E5D9", 0.12, 0.46, "turned"),
    "silver": ("B8C6CD", 0.55, 0.46, "turned"),
    "slate": ("58657A", 0.64, 0.52, "turned"),
    "rubber": ("202637", 0.24, 0.54, None),
    "cerulean": ("2C6382", 0.33, 0.39, "turned"),
    "titanium": ("798695", 0.48, 0.39, "turned"),
    "ochre": ("9E571A", 0.41, 0.49, "turned"),
    "copper": ("CC794A", 0.63, 0.42, "turned"),
    "mango": ("EC963C", 0.21, 0.43, "turned"),
    "poppy": ("B73720", 0.15, 0.57, "turned"),
    "cryo": ("89F2FF", 0.12, 0.21, None),
    "lamp": ("FFF6C8", 0.08, 0.24, None),
    "cell": ("1F345C", 0.38, 0.32, "turned"),
}
JOURNAL = 430
STATIONS = (690, 1030)
BEARING = -70


def roll(angle):
    t = radians(angle)
    return np.array([[1, 0, 0], [0, cos(t), -sin(t)], [0, sin(t), cos(t)]])


def carry(parts, angle, shift=0):
    """Carry a subassembly about the long axis, then slide it along the rail."""
    rotation = roll(angle)
    for part in parts:
        part.points = part.points @ rotation.T
        part.normals = part.normals @ rotation.T
        part.at = rotation @ part.at + (shift, 0, 0)
        yield part


def block(name, paint, at, length, height, width, bevel=1):
    return plate(
        name,
        paint,
        rect(0, 0, length, height),
        -width / 2,
        width / 2,
        min(bevel, length * 0.22, height * 0.22, width * 0.22),
        pos=at,
        steps=1,
    )


def strut(name, paint, a, b, radius):
    """A cut length of octagonal stock. The first end is the local origin."""
    direction = np.subtract(b, a)
    length = np.linalg.norm(direction)
    along = direction / length
    up = np.cross(along, np.eye(3)[abs(along).argmin()])
    up /= np.linalg.norm(up)
    basis = np.array([up, np.cross(along, up), along])
    profile = [(0, 0), (0, radius), (length, radius), (length, 0)]
    rod = turn(name, paint, a, profile, steps=8)
    rod.points = rod.points @ basis
    rod.normals = rod.normals @ basis
    return rod


def drum(name, paint, x, length, radius, y=0, z=0, steps=32):
    return disk(name, paint, (x, y, z), -length / 2, length / 2, radius, 1.5, "x", steps)


def panel(name, paint, x, radius, depth, height, arc, angle):
    # An extruded sector with independent radial joints between panels.
    span = np.linspace(-radians(arc) / 2, radians(arc) / 2, 6)
    cut = [
        (r * cos(t), r * sin(t)) for r, ts in ((radius, span), (radius - height, span[::-1])) for t in ts
    ]
    part = plate(name, paint, cut, -depth / 2, depth / 2, min(1.1, height / 5, depth / 5), steps=1)
    part.points = part.points[:, [2, 0, 1]]
    part.normals = part.normals[:, [2, 0, 1]]
    return next(carry([part], angle, x))


def airlock(name, color, x, y, z):
    yield drum(name + ".boss", "slate", x, 14, 13, y, z, 16)
    yield pipe(name + ".seal", color, (x + 7, y, z), -2, 3, 11, 4, 0.7, "x", 16)
    yield drum(name + ".iris", "rubber", x + 8, 4, 7, y, z, 16)
    yield drum(name + ".cup", "cryo", x + 10, 2, 4, y, z, 16)


def promenade(prefix, x, radius, count, *, outer):
    step = 360 / count
    depth = 96 if outer else 62
    yield pipe(prefix + ".track", "slate", (x, 0, 0), -depth / 2, depth / 2, radius, 32, 2, "x", 144)
    # Continuous guideways stand clear of the segment cladding.
    for hand in (-1, 1):
        yield pipe(
            prefix + f".rail{hand}",
            "titanium",
            (x + hand * (depth / 2 + 10), 0, 0),
            -2,
            2,
            radius - 55,
            5,
            0.6,
            "x",
            144,
        )
    for i in range(count):
        a = step * i
        name = f"{prefix}.{i}"
        tile = "poppy" if i % 6 == 0 else "silver" if i % 3 == 2 else "chalk"
        yield panel(name + ".hull", tile, x, radius + 9, depth + 8, 51, step - 1, a)
        # A dark longitudinal window and a second tier of parapets.
        yield panel(name + ".glass", "rubber", x + depth / 2 + 5, radius - 8, 3, 12, step - 1.4, a)
        for j in range(4):
            yield panel(
                name + f".light{j}",
                "cryo" if outer else "lamp",
                x + depth / 2 + 7,
                radius - 11,
                1.4,
                5,
                step * 0.13,
                a + step * (j - 1.5) * 0.20,
            )
        yield panel(name + ".lip", "slate", x + depth / 2 + 5, radius + 5, 6, 7, step - 0.8, a)
        yield panel(name + ".drain", "copper", x + depth / 2 + 5, radius - 34, 5, 5, step - 2, a)
        for hand in (-1, 1):
            yield from carry(
                [
                    block(
                        name + f".hanger{hand}",
                        "silver",
                        (x + hand * (depth / 2 + 6), radius - 44, 0),
                        9,
                        38,
                        8,
                    ),
                ],
                a,
            )
        yield panel(name + ".back", "slate", x - depth / 2 - 4, radius - 9, 4, 12, step - 3, a)
        if not outer:
            yield panel(name + ".wick", "slate", x, radius + 10, 41, 3, step - 4, a)
            yield panel(name + ".spine", "silver", x - 6, radius + 14, 13, 6, step - 5, a)
            continue
        yield panel(name + ".well", "rubber", x + 7, radius + 11, 42, 4, step - 3, a)
        yield panel(name + ".vanes", "cerulean", x + 7, radius + 12, 32, 3, step - 4, a)
        for j in (-1, 1):
            yield panel(name + f".outer{j}", tile, x + 34 * j, radius + 14, 12, 6, step - 4, a)
        # Alternating crew locks, radiator grills, and approach markers.
        for j in range(3):
            yield from carry(
                [block(name + f".vent{j}", "titanium", (x + 6, radius + 13, (j - 1) * 20), 38, 3, 2.8)],
                a + 0.8,
            )
        if i % 3 == 1:
            yield from carry(airlock(name, "chalk", x + 57, radius - 26, 43), a)
            yield from carry(
                [
                    block(name + ".tag", "mango", (x + 10, radius + 23, -28), 39, 25, 21),
                    block(name + ".wing", "slate", (x + 39, radius + 22, -28), 42, 12, 14),
                    drum(name + ".light", "lamp", x + 61, 6, 6, radius + 22, -28, 12),
                ],
                a,
            )
        if i % 3 == 0:
            yield from carry(
                [
                    drum(name + ".tube", "titanium", (x + 50), 94, 9, radius - 28, 0, 16),
                    drum(name + ".band", "mango", x + 80, 10, 12, radius - 28, 0, 16),
                    block(name + ".airlock", "slate", (x + 29, radius + 16, 0), 24, 19, 24),
                    block(name + ".hood", "chalk", (x + 30, radius + 25, 0), 18, 10, 19),
                ],
                a,
            )
            yield from carry(airlock(name, "silver", x + 98, radius - 28, 0), a)
        if i % 6 == 0:
            yield from carry(
                [
                    block(name + ".base", "slate", (14, 444, 0), 16, 30, 17),
                    strut(name + ".antenna", "silver", (14, 449, 0), (14, 531, 0), 2.4),
                    strut(name + ".boom", "slate", (14, 460, -22), (14, 460, 22), 3),
                    strut(name + ".sight", "mango", (14, 459, 13), (14, 510, 13), 2.5),
                    block(name + ".aerial", "poppy", (14, 529, 0), 5, 12, 6),
                ],
                a,
            )


def spokes(i):
    # Pairs of long open trusses with a pressurised tube between.
    p = f"home.spoke{i}"
    yield strut(p + ".lift", "chalk", (0, 66, 0), (0, 393, 0), 11)
    for hand in (-1, 1):
        key = p + f".{hand}"
        yield strut(key + ".rail", "silver", (6, 72, hand * 34), (6, 399, hand * 18), 6)
        yield strut(key + ".stay", "slate", (-34, 86, hand * 12), (-34, 399, hand * 63), 4)
        for j in range(6):
            y = 76 + 53 * j
            yield strut(
                key + f".rib{j}",
                "mango" if j == 0 else "silver",
                (6, y, hand * (34 - j * 2.6)),
                (0, y + 43, 0),
                2.7,
            )
        yield strut(key + ".inner", "silver", (90, 64, hand * 18), (90, 284, hand * 16), 6)
        yield strut(key + ".tie", "chalk", (4, 362, hand * 7), (90, 272, hand * 12), 5)
        yield strut(key + ".outer", "slate", (90, 119, hand * 19), (90, 291, hand * 106), 3.7)
    for j in range(3):
        yield block(p + f".lift{j}", "slate", (0, 139 + j * 88, 0), 34, 8, 72 - j * 6)
    yield block(p + ".junction", "poppy", (0, 378, 0), 68, 42, 58, 5)
    yield block(p + ".tram", "mango", (91, 263, 0), 31, 28, 43, 4)
    yield drum(p + ".lock", "rubber", 41, 26, 17, 377, 0)
    yield pipe(p + ".rim", "silver", (55, 377, 0), -3, 4, 17, 6, 1, "x", 24)


def habitat():
    yield from promenade("home.outer", 0, 425, 24, outer=True)
    yield from promenade("home.inner", 90, 316, 18, outer=False)
    for i in range(6):
        yield from carry(spokes(i), i * 60)
    yield drum("hub.axle", "slate", 10, 346, 82)
    for i, (x, r, w, color) in enumerate(
        [
            (-158, 94, 17, "silver"),
            (-116, 106, 54, "chalk"),
            (-83, 104, 7, "poppy"),
            (-36, 88, 10, "copper"),
            (40, 89, 22, "silver"),
            (140, 99, 25, "chalk"),
            (165, 83, 18, "mango"),
        ]
    ):
        yield pipe(f"hub.band{i}", color, (x, 0, 0), -w / 2, w / 2, r, r - 75, 1.5, "x", 64)
    for i in range(12):
        yield from carry(
            [
                drum(f"hub.feed{i}", "copper", 9, 212, 5, 84, 0, 12),
                block(f"hub.valve{i}", "chalk", (37, 94, 0), 21, 16, 18, 2),
            ],
            i * 30 + 15,
        )
    yield drum("hub.clutch", "slate", -180, 50, 39)
    yield drum("hub.feedhorn", "copper", -206, 32, 19)
    for i in range(6):
        name = f"hub.stay{i}"
        yield from carry(
            [
                strut(name, "silver", (-163, 65, 0), (-244, 101, 0), 4),
                strut(name + ".stay", "slate", (-292, 9, 0), (-254, 95, 0), 2),
                block(name + ".brace", "titanium", (-183, 79, 0), 38, 15, 32),
            ],
            60 * i,
        )
    yield drum("hub.antenna", "silver", -242, 116, 13)
    yield turn(
        "hub.dish", "chalk", (-218, 0, 0), [(0, 0), (0, 30), (-32, 109), (-39, 110), (-8, 27), (-8, 0)], "x"
    )
    yield drum("hub.receiver", "poppy", -289, 13, 19)


def workshop(forge):
    yield drum("hub.power", "rubber", 302, 234, 46)
    for i in range(4):
        yield from carry(
            [
                block(f"hub.floor{i}", "slate", (300, 52, 0), 248, 18, 84),
                block(f"hub.sill{i}", "silver", (300, 58, 42), 240, 10, 11),
                strut(f"hub.coolant{i}", "copper", (169, 68, 54), (425, 68, 54), 6),
            ],
            90 * i,
        )
    if forge:
        yield block("shop.forge", "cerulean", (300, 0, 0), 184, 203, 205, 13)
        for j in range(4):
            p = f"shop.furnace{j}"
            for k in range(3):
                x = 242 + 58 * k
                yield from carry(
                    [
                        block(p + f".vault{k}", "poppy", (x, 114, 0), 53, 54, 174, 6),
                        block(p + f".exhaust{k}", "rubber", (x, 142, 0), 36, 8, 129),
                        block(p + f".core{k}", "mango", (x, 146, 0), 15, 4, 110),
                    ],
                    90 * j,
                )
            for k in range(4):
                yield from carry(
                    [block(p + f".brace{k}", "silver", (211 + 58 * k, 99, 0), 7, 49, 145)], j * 90
                )
    else:
        for i in range(8):
            yield from carry(
                [
                    turn(
                        f"shop.tank{i}",
                        "chalk" if i % 3 else "mango",
                        (301, 93, 0),
                        [
                            (-104, 0),
                            (-102, 15),
                            (-94, 27),
                            (-80, 33),
                            (80, 33),
                            (94, 27),
                            (102, 15),
                            (104, 0),
                        ],
                        "x",
                        32,
                        smooth=True,
                    ),
                    drum(f"shop.hose{i}", "copper", 300, 239, 8, 93, 0, 12),
                ],
                45 * i,
            )
            for j in (-1, 1):
                yield from carry(
                    [pipe(f"shop.band{i}.{j}", "slate", (300 + j * 61, 93, 0), -6, 6, 36, 6, 1, "x", 28)],
                    45 * i,
                )
            for j in range(3):
                yield from carry(
                    [
                        block(f"shop.guard{i}.{j}", "slate", (301, 126, 18 * (j - 1)), 104, 5, 13),
                        block(
                            f"shop.tile{i}.{j}",
                            "silver" if i % 2 else "cerulean",
                            (290, 130, 18 * (j - 1)),
                            62,
                            5,
                            10,
                        ),
                    ],
                    45 * i,
                )
            yield from carry(
                [
                    strut(f"shop.bypass{i}", "copper", (211, 115, 33), (391, 115, 33), 3),
                    block(f"shop.inlet{i}", "titanium", (216, 110, 25), 14, 16, 25),
                    block(f"shop.outlet{i}", "titanium", (386, 110, 25), 14, 16, 25),
                    block(f"shop.strainer{i}", "mango", (363, 126, 0), 21, 15, 26),
                ],
                45 * i,
            )
    yield drum("hub.flange", "silver", 421, 18, 109)
    yield pipe("hub.gasket", "rubber", (416, 0, 0), -3, 4, 112, 7, 0.7, "x")


def insert(length):
    """One extra span between the workshop flange and the journal."""
    middle = JOURNAL + length / 2
    end = JOURNAL + length
    yield drum("span.conduit", "silver", middle, length, 24)
    for i in range(8):
        p = f"span.{i}"
        yield from carry(
            [
                strut(p + ".pipe", "copper", (JOURNAL, 50, 0), (end, 50, 0), 9),
                strut(p + ".chord", "slate", (JOURNAL, 93, 0), (end, 93, 0), 7),
                strut(p + ".diagonal", "mango", (JOURNAL, 93, 0), (middle + 1, 66, 66), 5),
                strut(p + ".return", "mango", (middle + 1, 66, 66), (end, 93, 0), 5),
            ],
            45 * i,
        )
    yield pipe("span.web", "chalk", (middle, 0, 0), -9, 9, 103, 64, 1, "x")


def runway():
    # The slipway is cantilevered below the rotary bearing.
    yield drum("dock.turntable", "rubber", JOURNAL + 11, 22, 101)
    yield drum("dock.lock", "mango", JOURNAL + 28, 16, 113)
    yield plate(
        "dock.head",
        "slate",
        [(466, 102), (486, 102), (502, 64), (502, -125), (581, -189), (565, -216), (466, -216)],
        -56,
        56,
        4,
    )
    yield block("dock.end", "slate", (1261, -187, 0), 55, 76, 147, 5)
    yield block("dock.kick", "silver", (1288, -214, 0), 24, 20, 130, 3)
    for side in (-1, 1):
        key = f"dock.rail{side}"
        yield block(key + ".armour", "chalk", (484, -69, side * 57), 33, 240, 13, 3)
        yield disk(key + ".bearing", "poppy", (479, -66, side * 63), -10, 10, 28, 2, "z", 20)
        for j, y in enumerate((-159, -212)):
            yield block(key + f".flange{j}", "silver", (881, y, side * 58), 824, 12, 17, 2)
            yield strut(key + f".line{j}", "copper", (481, y, side * 47), (1276, y, side * 47), 5)
        for j in range(13):
            x = 493 + j * 59
            z = side * 58
            yield strut(key + f".brace{j}", "slate", (x, -211, z), (x + 57, -160, z), 5)
            yield strut(key + f".rib{j}", "silver", (x, -211, z), (x, -160, z), 4)
            yield block(
                key + f".strip{j}", "poppy" if j % 4 == 0 else "chalk", (x + 19, -157, z), 35, 13, 22
            )
        yield block(key + ".cap", "mango", (1274, -166, side * 76), 38, 90, 14, 3)
        yield block(key + ".beacon", "cryo", (1274, -118, side * 76), 26, 8, 8)
    yield block("dock.service", "rubber", (877, -213, 0), 778, 19, 105)
    for i in range(13):
        x = 510 + i * 59
        yield block(f"dock.tie{i}", "slate", (x, -162, 0), 11, 17, 110)
        yield block(f"dock.skirt{i}", "silver", (x, -225, 0), 52, 11, 89)

    # Dock control rooms with staggered runs of dark glass below the last tie.
    for hand in (-1, 1):
        z = 59 * hand
        p = f"dock.control{hand}"
        yield block(p + ".hull", "chalk", (1197, -183, z), 78, 55, 34, 5)
        yield block(p + ".bridge", "slate", (1229, -150, z), 87, 31, 49, 5)
        yield block(p + ".visor", "rubber", (1229, -146, z + hand * 22), 79, 12, 12, 2)
        for i in range(5):
            yield block(p + f".glass{i}", "cryo", (1202 + i * 13, -145, z + hand * 28), 9, 5, 3)
        yield strut(p + ".aerial", "silver", (1222, -140, z), (1222, -81, z), 2.3)
        yield block(p + ".radar", "chalk", (1222, -85, z), 22, 10, 10)
        yield block(p + ".louvers", "slate", (1194, -187, z + hand * 18), 54, 28, 11, 3)
        for j in range(6):
            yield block(p + f".vent{j}", "silver", (1175 + 8 * j, -187, z + hand * 24), 4, 20, 5)
    yield from airlock("dock.collar", "silver", 1288, -180, 0)


def crane(name, hand, overreach):
    # A short travelling clamp opposite a tall lattice boom. Pivot pins have caps.
    z = hand * 181
    top = 186 if hand < 0 else 23
    yield block(name + ".rail", "slate", (0, -181, 105 * hand), 46, 43, 158, 4)
    yield block(name + ".runner", "slate", (0, -180, z), 68, 71, 53, 7)
    yield block(name + ".plate", "mango", (0, -184, z + hand * 24), 61, 52, 19, 4)
    yield block(name + ".motor", "rubber", (0, -182, z + hand * 34), 48, 33, 8, 2)
    for j in range(5):
        yield block(name + f".louvre{j}", "silver", (j * 8 - 16, -182, z + hand * 38), 4, 26, 6)
    yield block(name + ".shoe", "titanium", (0, -217, z), 81, 17, 70, 3)
    yield block(name + ".pit", "slate", (0, -201, z + hand * 33), 41, 7, 8)
    yield block(name + ".deck", "chalk", (0, -149, z), 75, 11, 68, 2)
    for side in (-1, 1):
        x = side * 26
        yield block(name + f".post{side}", "mango", (x, (top - 154) / 2, z), 13, 154 + top, 19)
        yield strut(name + f".return{side}", "copper", (x, -151, z + hand * 24), (x, top, z + hand * 12), 4)
        yield block(name + f".foot{side}", "ochre", (x, -126, z), 21, 66, 38)
        yield block(name + f".signal{side}", "chalk", (x, -102, z), 23, 9, 39)
        yield strut(
            name + f".hydraulic{side}", "slate", (x + side * 11, -156, z), (x + side * 11, top, z), 3.6
        )
        yield strut(name + f".guard{side}", "silver", (x, -100, z + hand * 24), (x, top, z + hand * 24), 2)
    n = 7 if hand < 0 else 3
    levels = np.linspace(-151, top, n + 1)
    for i in range(n):
        s = (-1) ** i
        yield strut(name + f".web{i}", "mango", (s * 26, levels[i], z), (-s * 26, levels[i + 1], z), 5)
    yield drum(name + ".joint", "slate", 0, 83, 28, top, z)
    for side in (-1, 1):
        yield drum(name + f".pin{side}", "mango", 43 * side, 9, 20, top, z, 18)
        yield drum(name + f".hub{side}", "rubber", 49 * side, 7, 14, top, z, 14)
        yield drum(name + f".cap{side}", "silver", 52 * side, 5, 9, top, z, 8)
        yield block(name + f".collar{side}", "silver", (31 * side, top, z), 11, 60, 60, 4)
    if hand < 0:
        yield block(name + ".counter", "slate", (0, top, z - 53), 67, 41, 70, 4)
        for i in range(3):
            yield block(
                name + f".weight{i}",
                "chalk" if i == 0 else "poppy",
                (0, top, z - 41 - i * 21),
                79,
                48,
                17,
                3,
            )
        for i in (-1, 1):
            yield strut(name + f".stay{i}", "silver", (14 * i, top + 40, z), (14 * i, top + 11, -26), 2.5)
        yield block(name + ".post", "mango", (0, top + 25, z), 26, 43, 24, 2)
        yield block(name + ".warning", "lamp", (0, top + 48, z), 23, 7, 19)
        yield block(name + ".bus", "rubber", (0, top + 14, z + 82), 18, 9, 109)
        yield block(name + ".boom", "mango", (0, top, z + 67), 28, 29, 204, 3)
        yield strut(name + ".ram", "silver", (0, top - 75, z), (0, top, z + 107), 9)
        yield block(name + ".cage", "chalk", (0, top - 14, -26), 54, 43, 36, 4)
        yield block(name + ".cab", "rubber", (0, top - 13, -5), 40, 17, 9)
        for j in range(3):
            yield block(name + f".window{j}", "cryo", (12 * j - 12, top - 13, 0), 9, 7, 5)
        yield strut(name + ".mast", "silver", (16, top, -32), (16, top + 38, -32), 1.7)
        for j in (-1, 1):
            yield strut(name + f".cable{j}", "silver", (j * 14, top - 30, -24), (j * 14, 121, -24), 2)
        yield block(name + ".jig", "poppy", (0, 117, -24), 45, 11, 26)
    else:
        yield block(name + ".boom", "chalk", (0, top, z - 31), 26, 22, 88)
        yield block(name + ".sensor", "silver", (0, top + 28, z - 32), 27, 22, 34)
        yield block(name + ".lens", "cryo", (0, top + 40, z - 32), 11, 3, 22)
        reach = 88 if overreach else 70
        yield block(name + ".claw", "slate", (0, top, z - reach), 31, 65, 22, 3)
        yield block(name + ".torch", "cryo", (0, top - 21, z - reach - 18), 12, 10, 20)


def supports(unseat, overreach):
    for i, x in enumerate(STATIONS):
        p = f"dock.{i}"
        yield block(p + ".stand", "slate", (x, -131, 0), 69, 97, 78, 4)
        yield block(p + ".shoe", "mango", (x, BEARING - 9, 0), 85, 18, 95, 3)
        rise = 0.43 if unseat and i == 1 else 0
        yield block(p + ".foot", "silver", (x, BEARING + 9 + rise, 0), 47, 18, 55, 2)
        for hand in (-1, 1):
            # Local post and pivot positions travel with their own crosshead.
            yield from carry(crane(p + f".jib{hand}", hand, overreach and i == 1), 0, x)


def radiator(name, x):
    """Coolant booms lead to two independent banks of blue blades."""
    yield strut(name + ".feed", "slate", (x, 74, 0), (x, 642, 0), 11)
    yield strut(name + ".return", "copper", (x + 14, 72, 0), (x + 14, 636, 0), 5)
    for j in (-1, 1):
        yield strut(name + f".brace{j}", "silver", (x, 58, j * 46), (x, 269, 0), 6)
        yield strut(name + f".line{j}", "copper", (x, 266, j * 9), (x, 634, j * 9), 4)
    yield drum(name + ".pump", "slate", x, 32, 27, 181, 0, 16)
    yield drum(name + ".valve", "mango", x + 17, 11, 19, 181, 0, 12)
    yield block(name + ".hinge", "mango", (x, 239, 0), 49, 77, 38, 4)
    yield from airlock(name + ".rotor", "silver", x + 25, 230, 0)
    for i in range(5):
        y = 307 + 79 * i
        p = name + f".blade{i}"
        for j in (-1, 1):
            yield block(p + f".edge{j}", "copper", (x + 115, y + j * 34, 0), 243, 4, 9)
        yield block(p + ".far", "silver", (x + 235, y, 0), 7, 65, 10)
        yield block(p + ".root", "silver", (x + 22, y, 0), 6, 65, 10)
        for j in range(6):
            yield block(
                p + f".fin{j}", "cell" if j % 2 else "cerulean", (x + (41 + j * 34.5), y, 0), 33, 65, 4
            )
        for j in (-1, 0, 1):
            yield block(p + f".grid{j}", "titanium", (x + 126, y + j * 16, 0), 216, 1.8, 5.5)
        for j in (1, 2, 3, 4, 5):
            yield block(p + f".rib{j}", "slate", (x + (24 + j * 34.5), y, 0), 2, 66, 6)
    for hand in (-1, 1):
        yield strut(name + f".stay{hand}", "silver", (x, 230, 0), (x + 210, 273, hand * 3), 2)
    yield drum(name + ".cap", "chalk", x, 49, 15, 644, 0, 14)


def ferry():
    # An unfinished courier with a pressure tube through the exposed frames.
    yield drum("ferry.airlock", "silver", 830, 382, 29)
    for i in range(4):
        yield from carry(
            [
                strut(f"ferry.fuel{i}", "copper", (670, 39, 0), (997, 39, 0), 7),
                strut(f"ferry.pipe{i}", "slate", (675, 49, -24), (996, 49, -24), 5),
                strut(f"ferry.sill{i}", "chalk", (680, 50, 27), (1007, 50, 27), 4),
            ],
            i * 90,
        )
    for i in range(7):
        yield pipe(
            f"ferry.bulkhead{i}",
            "slate" if i % 2 else "silver",
            (727 + i * 37, 0, 0),
            -4,
            4,
            64,
            26,
            1,
            "x",
            12,
        )
    yield panel("ferry.dorsal", "poppy", 835, 69, 337, 11, 68, 0)
    # Leave plating off the near side, exposing the service runs.
    yield panel("ferry.aft", "chalk", 838, 70, 327, 10, 98, -90)
    for i in (0, 1):
        yield drum(f"ferry.lock{i}", "slate", STATIONS[i], 64, 62)
        yield pipe(f"ferry.seal{i}", "poppy", (STATIONS[i], 0, 0), -14, 14, 68, 16, 2, "x", 24)
    for i in range(3):
        name = f"ferry.jet{i}"
        yield from carry(
            [
                turn(
                    name + ".bell",
                    "rubber",
                    (542, 49, 0),
                    [(32, 0), (32, 12), (0, 32), (0, 35), (31, 23), (39, 31), (50, 30), (50, 0)],
                    "x",
                    32,
                ),
                pipe(name + ".end", "silver", (542, 49, 0), -2, 6, 36, 4, 0.8, "x", 32),
                drum(name + ".manifold", "copper", 608, 50, 32, 49, 0),
                drum(name + ".tank", "silver", 646, 45, 36, 49, 0),
                drum(name + ".band", "slate", 631, 10, 39, 49, 0),
            ],
            120 * i,
        )
    yield turn(
        "ferry.prow",
        "chalk",
        (1050, 0, 0),
        [(-13, 0), (-13, 55), (0, 69), (83, 69), (160, 52), (206, 26), (212, 14), (212, 0)],
        "x",
        16,
    )
    yield pipe("ferry.cowl", "cerulean", (1058, 0, 0), -6, 16, 69.5, 13, 2, "x", 16)
    yield panel("ferry.bridge", "rubber", 1125, 73, 27, 15, 142, 0)
    for i in range(7):
        yield panel(f"ferry.glass{i}", "cryo", 1125, 74, 14, 5, 16, i * 19 - 57)
    # Tile joints, a raised bridge and split radio mast above the bow.
    yield pipe("ferry.collar", "slate", (1150, 0, 0), -4, 4, 68, 7, 1, "x", 16)
    yield pipe("ferry.trim", "poppy", (1193, 0, 0), -9, 9, 62, 14, 1, "x", 16)
    yield drum("ferry.tip", "slate", 1248, 31, 28, steps=16)
    yield drum("ferry.probe", "silver", 1271, 32, 5, steps=12)
    yield drum("ferry.halo", "mango", 1262, 8, 21, steps=16)
    yield plate(
        "ferry.pilot", "silver", [(1059, 58), (1072, 88), (1117, 88), (1133, 79), (1150, 55)], -31, 31, 3
    )
    yield block("ferry.canopy", "cerulean", (1099, 84, 0), 61, 13, 69, 3)
    yield block("ferry.brow", "chalk", (1093, 93, 0), 62, 9, 75)
    for j in range(3):
        yield strut(
            f"ferry.mast{j}", "slate", (1073, 92, 15 * j - 15), (1073, 121 + 17 * j, 15 * j - 15), 1.8
        )
    for j in range(6):
        yield block(f"ferry.skylight{j}", "titanium", (1097, 98, (j - 2.5) * 9), 28, 3, 6)
    for j in range(7):
        x = 731 + j * 36
        yield panel(f"ferry.spar{j}", "slate", x, 72, 3, 8, 66, 0)
        yield panel(f"ferry.hatch{j}", "rubber", x + 17, 70, 18, 4, 15, 0)
        yield panel(f"ferry.lid{j}", "silver", x + 17, 73, 12, 5, 10, 0)
        for side in (-1, 1):
            yield panel(
                f"ferry.sash{j}.{side}", "titanium" if j % 2 else "silver", x + 9, 70, 17, 8, 16, side * 35
            )
    for i in range(6):
        yield from carry(
            [
                strut(f"ferry.rib{i}", "silver", (709, 62, 0), (978, 62, 0), 3),
            ],
            46 + i * 24,
        )
    for hand in (-1, 1):
        key = f"ferry.fin{hand}"
        sweep = [(920, 56), (949, 58), (1150, 20), (995, 0), (875, -4)]
        yield plate(key, "chalk", sweep, -9, 9, 2, pos=(0, 6, 75 * hand))
        yield drum(key + ".pod", "slate", 946, 126, 16, 38, hand * 79, 16)
        yield drum(key + ".lid", "chalk", 982, 67, 17, 38, hand * 79, 16)
        yield drum(key + ".tip", "poppy", 1008, 8, 19, 38, hand * 79, 16)
        yield block(key + ".root", "slate", (1030, 34, 54 * hand), 62, 29, 33, 4)
        yield plate(
            key + ".tail",
            "cerulean",
            [(536, 76), (548, 134), (577, 134), (699, 54), (619, 36)],
            -7,
            7,
            2,
            pos=(0, 0, hand * 31),
        )
        yield plate(
            key + ".stripe",
            "poppy",
            [(535, 85), (541, 110), (614, 110), (650, 85)],
            -8,
            8,
            1,
            pos=(0, 0, hand * 31),
        )
        yield plate(
            key + ".rootplate",
            "silver",
            [(561, 57), (564, 76), (661, 76), (691, 46)],
            -10,
            10,
            1,
            pos=(0, 0, hand * 31),
        )
        for j in range(3):
            yield strut(key + f".pitot{j}", "slate", (1150, 8 * j, hand * 64), (1238, 8 * j, hand * 39), 2)


def slip(unseat, overreach):
    yield from runway()
    yield from supports(unseat, overreach)
    yield from ferry()


def interference(faces, first, second, remedy):
    # Disjoint systems only. Fits inside a system may intentionally overlap.
    fixed = {name: tree(f) for name, f in faces.items() if name.startswith(first)}
    for name, triangles in faces.items():
        if name.startswith(second) and not name.endswith(".foot"):
            moving = tree(triangles)
            for key, other in fixed.items():
                if moving.overlap(other):
                    raise ValueError(f"{name} crosses {key}. {remedy}")


def inspect(model, record, rotation, shift):
    faces = dict(geometry(model, record))
    interference(faces, "ferry.", "dock.", "Retract the clamp or refit the ferry.")
    interference(faces, "hub.cooler", "shop.", "Keep the cooling lines behind the shop.")
    gaps = []
    for i, x in enumerate(STATIONS):
        name = f"dock.{i}.foot"
        pad = f"dock.{i}.shoe"
        if name not in faces or pad not in faces:
            raise ValueError(f"Unknown contact at {x} m. Restore {name} and {pad}.")
        shoe, foot = tree(faces[pad]), tree(faces[name])
        up = rotation[:, 1]
        for dx in (-8, 8):
            for dz in (-8, 8):
                target = (rotation @ (x + dx, BEARING, dz) + (shift, 0, 0)) * 1000
                seat = probe(shoe, foot, target - 8000 * up, target + 8000 * up)
                if seat is None:
                    raise ValueError(f"{name} unknown. Restore both contact faces at the sample.")
                gaps.append(seat.gap)
                if abs(seat.gap) > 0.5:
                    raise ValueError(f"{name} gap {seat.gap:.0f} mm. Refit to the shoe at {BEARING} m.")
                if np.linalg.norm(np.array(seat.first) - target) > 0.5:
                    raise ValueError(f"{name} misplaced. Restore the pad at station {x} m.")
    print(f"{len(gaps)} seat samples from {min(gaps):+.5f} to {max(gaps):+.5f} mm")


def draw(folder, edit, unseat, overreach):
    angle, shift = (-54, 160) if edit else (0, 0)
    rotation = roll(angle)
    parts = [*habitat(), *workshop(edit)]
    for i, a in enumerate((-60, 120)):
        parts.extend(carry(radiator(f"hub.cooler{i}", 168), a))
    if shift:
        parts.extend(insert(shift))
    parts.extend(carry(slip(unseat, overreach), angle, shift))
    for part in parts:
        part.points *= 1000
        part.at = tuple(float(x) * 1000 for x in part.at)
    mounts = {"hub": (0, 0, 0), "journal": ((JOURNAL + shift) * 1000, 0, 0)}
    for i, x in enumerate(STATIONS):
        mounts[f"foot{i}"] = ((x + shift) * 1000, *(rotation[1:, 1] * BEARING * 1000))
    model, data = encode(parts, mounts, "close", palette=PAINT)
    inspect(model, data, rotation, shift)
    write_pack(folder, "shipyard", {"close": (model, data)})
    print(len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", data["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="replace the production bay, extend and roll")
    parser.add_argument("--unseat", action="store_true", help="demonstrate an open joint below the courier")
    parser.add_argument("--overreach", action="store_true", help="drive the clamp into the fairing")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    draw(args.folder, args.edit, args.unseat, args.overreach)
