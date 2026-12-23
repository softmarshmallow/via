"""The Nine Suns. Fit an armoured coat to a display stand. Millimetres, Y up and Z forward."""

import argparse
import sys
from dataclasses import dataclass
from math import pi, tau
from pathlib import Path

import numpy as np
from numpy import cos, sin

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import disk, grid, pipe, plate, rect, turn


@dataclass(frozen=True)
class Cut:
    shoulder: int = 225
    bell: int = 158
    drop: int = 1440

    def wrist(self, hand):
        return (hand * (self.shoulder + 317), 921, 180)


COURT = Cut()
PARADE = Cut(280, 218, 960)
PAINT = {
    "gold": ("FFCD65", 0.75, 0.35, "turned"),
    "gilt": ("CE8635", 0.71, 0.47, "turned"),
    "copper": ("964124", 0.55, 0.46, "turned"),
    "pearl": ("FFECCC", 0.22, 0.22, None),
    "shell": ("E7CFA8", 0.03, 0.79, None),
    "blue": ("162647", 0.15, 0.54, None),
    "lacquer": ("065362", 0.39, 0.29, "turned"),
    "teal": ("167B81", 0.31, 0.36, "turned"),
    "jade": ("12CDC0", 0.31, 0.18, None),
    "scale": ("144657", 0.21, 0.55, "turned"),
    "scarlet": ("CF2A17", 0.14, 0.47, None),
    "wine": ("7D0C28", 0.11, 0.56, None),
    "silk": ("B51724", 0.10, 0.55, None),
    "lining": ("3D0F26", 0.04, 0.78, None),
    "leather": ("5F2E24", 0.04, 0.67, "turned"),
}


def xyz(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1)


def cloth(name, finish, surface, span, fall, *, back=False):
    # Both the garment and its applied bands use the same draped coordinates.
    u, v = np.meshgrid(np.linspace(*span), np.linspace(*fall))
    return grid(name, finish, surface(u, v), row_first=True, flip=back, smooth_seams=True)


def braid(name, surface, span, centre, half, count, depth, flip=False):
    """Opposed chevrons follow the pleats under the border."""
    a, b = span
    for sign in [-1, 1]:

        def chevron(u, v, sign=sign):
            teeth = abs(((u - a) * count / (b - a) % 1) * 2 - 1)
            return surface(u, centre + half * (sign * (0.15 + teeth) + v), depth)

        yield cloth(name + str(sign), "gold", chevron, (a, b, 8 * count + 1), (-0.17, 0.17, 2), back=flip)


def stand():
    yield turn(
        "stand.base",
        "ebony",
        (0, 0, 0),
        [
            (-135, 0),
            (-127, 46),
            (-97, 80),
            (-76, 188),
            (-62, 190),
            (-46, 229),
            (-25, 240),
            (-8, 240),
            (0, 228),
            (0, 0),
        ],
        axis="down",
        steps=96,
    )
    for y, r in ((18, 242), (62, 203), (104, 85)):
        yield disk(f"stand.trim{y}", "gilt", (0, y, 0), -5, 5, r, 2, "down", 96)
    yield disk("stand.spindle", "wood", (0, 0, 0), -1620, -100, 43, 4, "down")
    yield turn(
        "stand.neck",
        "wood",
        (0, 0, 0),
        [
            (-1690, 0),
            (-1690, 37),
            (-1678, 43),
            (-1648, 37),
            (-1642, 66),
            (-1630, 70),
            (-1582, 70),
            (-1540, 83),
            (-1490, 93),
            (-1440, 96),
            (-1360, 106),
            (-1120, 82),
            (-1030, 80),
            (-1030, 0),
        ],
        axis="down",
    )
    yield turn(
        "stand.finial",
        "gold",
        (0, 1690, 0),
        [(-52, 0), (-30, 20), (-22, 23), (-10, 14), (-6, 36), (4, 38), (7, 0)],
        axis="down",
        steps=16,
    )
    for y, r in ((1647, 45), (1632, 74), (1590, 73)):
        yield disk(f"stand.ring{y}", "gilt", (0, y, 0), -4, 4, r, 2, "down")


def medallion(name, radius, pos, rays=8):
    """A gilded sun wheel around a cabochon, facing the front of the coat."""
    yield disk(name + ".base", "gilt", pos, -11, 3, radius, 2)
    yield disk(name + ".field", "blue", pos, 2, 6, radius * 0.89, 1.8)
    yield pipe(name + ".bezel", "gold", pos, 1, 8, radius, radius * 0.10, 1.5)
    petal = [(0, 0.19), (0.11, 0.47), (0, 0.92), (-0.11, 0.47)]
    for i in range(rays):
        yield plate(
            f"{name}.ray{i}",
            "gold",
            [(x * radius, y * radius) for x, y in petal],
            4,
            10,
            0.8,
            pos=pos,
            yaw=360 * i / rays,
        )
    yield turn(
        name + ".stone",
        "jade",
        pos,
        [(7, 0), (7, 0.32 * radius), (12, 0.32 * radius), (18, 0.19 * radius), (18, 0)],
        steps=10,
    )
    yield pipe(name + ".setting", "gold", pos, 5, 13, radius * 0.38, radius * 0.08, 0.9)


def skirt():
    def pleats(a, t, inset=0):
        fold = sin(26 * a + 0.9 * sin(3 * a) + 1.3 * t) + 0.32 * cos(52 * a + 1.8 * sin(3 * a) + 2.6 * t)
        grain = (8 + 14 * t) * fold + inset
        flare = t**1.3
        return xyz(
            (152 + 192 * flare + grain) * sin(a),
            1080 - 946 * t + 9 * t * fold,
            (114 + 140 * flare + grain) * cos(a),
        )

    def coat(a, t, inset=0):
        # Sweep the front split away from the apron.
        theta = a + (pi - a) * (0.146 + 0.11 * t)
        fold = 17 * sin(16 * theta + 2 * t) + 19 * sin(8 * theta - 1.2 * t)
        depth = t**1.2
        return xyz(
            (189 + 226 * depth + t * fold + inset) * sin(theta),
            1080 - t * (842 - 62 * cos(theta) + 8 * sin(4 * theta)),
            (139 + 202 * depth + t * fold + inset) * cos(theta),
        )

    def apron(u, t, inset=0):
        return xyz(
            u * (92 + t * 36),
            1080 - t * (840 - 55 * u * u),
            164 + 118 * t**1.45 - 13 * u * u + 4 * t * sin(6 * u + t) + inset,
        )

    yield cloth("robe.skirt", "shell", pleats, (-pi, pi, 365), (0, 1, 27))
    yield cloth("robe.inside", "wine", lambda a, t: pleats(a, t, -4), (-pi, pi, 365), (0.74, 1, 9), back=True)
    for i, t in enumerate([0.94, 0.974]):
        yield cloth(
            f"robe.frill{i}", "gilt", lambda a, v: pleats(a, v, 1.8), (-pi, pi, 365), (t, t + 0.013, 2)
        )
    for side in [-1, 1]:

        def panel(u, t, depth=0, side=side):
            return coat(u, t, depth) * [side, 1, 1]

        n = f"robe.fold{side}"
        yield cloth(n, "blue", panel, (0, pi, 145), (0, 1, 30), back=side < 0)
        for k, (a, b, color) in enumerate([(0, 0.16, "teal"), (0.01, 0.033, "gold"), (0.12, 0.141, "gold")]):
            yield cloth(
                f"{n}.facing{k}",
                color,
                lambda u, t, d=k + 2: panel(u, t, d),
                (a, b, 10),
                (0, 1, 32),
                back=side < 0,
            )
        for k, (a, b, color) in enumerate([(0.89, 1, "lacquer"), (0.89, 0.90, "gold"), (0.978, 1, "gilt")]):
            yield cloth(
                f"{n}.edge{k}",
                color,
                lambda u, t, d=k + 2: panel(u, t, d),
                (0, pi, 145),
                (a, b, 4),
                back=side < 0,
            )
        yield from braid(n + ".stitch", panel, (0, pi), 0.94, 0.025, 26, 6, side < 0)

    for i, (width, color) in enumerate([(1.0, "gilt"), (0.94, "wine"), (0.81, "gold"), (0.775, "silk")]):
        yield cloth(
            f"robe.apron.band{i}",
            color,
            lambda u, t, d=1.5 * (i + 1): apron(u, t, d),
            (-width, width, 27),
            (0, 1 - i * 0.013, 23),
        )
    for index, t in enumerate((0.26, 0.476, 0.692)):
        centre = apron(0, t, 17)
        yield from medallion(f"robe.badge{index}", 55 + index * 8, tuple(centre))
        for hand in (1, -1):
            path = apron(
                hand * np.array([0.007, 0.63, 0.75, 0.68, 0.008]),
                t + np.array([-0.106, -0.048, 0, 0.048, 0.106]),
                18,
            )
            yield cord(f"robe.braid{hand}.{index}", "gold", path, 4)
    yield cloth("robe.apron.back", "wine", lambda u, t: apron(u, t, -2), (-1, 1, 27), (0, 1, 23), back=True)
    for i in range(-8, 9):
        x, y, z = apron(i / 9, 1, 1)
        yield turn(
            f"robe.fringe{i}",
            "gilt",
            (x, y, z),
            [(0, 0), (0, 2), (16, 2), (21, 5), (26, 3), (33, 4), (47, 0)],
            axis="down",
            steps=7,
        )
    yield from braid("robe.apron.stitch", apron, (-0.80, 0.80), 0.903, 0.028, 6, 9)


def mantle(cut):
    def drape(u, t, inset=0):
        # Fullness travels from the centre back out into the side folds.
        angle = 8 * pi * u - 2 * u * t + 0.7 * sin(4 * u) + 0.7 * t * sin(5 * u)
        fold = (17 + 32 * t) * cos(angle) + 8 * t * cos(2 * angle + 0.7)
        sweep = 595 * t**1.4 - 53 * sin(pi * t)
        x = u * (cut.shoulder + 48 + sweep * 0.90) + 24 * t * sin(5 * u + 4 * t)
        y = 1473 - 28 * u * u - t * (cut.drop - 230 * u * u) + 18 * t * cos(angle)
        z = (
            -200
            - 430 * t**1.06
            + (119 + 210 * t) * u * u
            - fold * (0.5 + 0.5 * t)
            - 64 * (1 - np.exp(-13 * t))
            - inset
        )
        return xyz(x, y, z)

    # A rising sun in couched gold, fitted after the back pleats are set.
    def seal(a, r):
        # Preserve the vertical motif span in the pattern before gathering the pleats.
        return drape(0.46 * r * sin(a), 0.36 + 174 * r * cos(a) / cut.drop, 2.5)

    for i, r in enumerate((0.54, 1.03)):
        yield cloth(f"mantle.halo{i}", "gilt", seal, (0, tau, 161), (r, r + 0.09, 6), back=True)
    for i in range(12):

        def ray(u, t, i=i):
            a = tau * i / 12 + u * (1 - abs(t))
            r = 0.824 + 0.18 * t
            return seal(a, r)

        yield cloth(f"mantle.ray{i}", "gold", ray, (-0.164, 0.164, 12), (-0.94, 0.94, 19), back=True)
    yield cloth("mantle.heart", "gold", seal, (0, tau, 129), (0.02, 0.42, 19), back=True)
    yield cloth("mantle.silk", "silk", drape, (-1, 1, 161), (0, 1, 38), back=True)
    yield cloth("mantle.lining", "wine", lambda u, t: drape(u, t, -5), (-1, 1, 161), (0, 1, 38))
    for side in [1, -1]:
        for i, (start, end, color) in enumerate(
            [(0.89, 1, "wine"), (0.894, 0.903, "gold"), (0.97, 1, "gilt")]
        ):
            depth = side * (i + 3) - (5 if side < 0 else 0)
            yield cloth(
                f"mantle.hem{side}.{i}",
                color,
                lambda u, t, d=depth: drape(u, t, d),
                (-1, 1, 161),
                (start, end, 8),
                back=side > 0,
            )
        yield from braid(
            f"mantle.lattice{side}", drape, (-1, 1), 0.936, 0.022, 32, 9 if side > 0 else -14, side > 0
        )
        for i, (start, end, color) in enumerate([(0.92, 1, "gilt"), (0.932, 0.976, "wine")]):
            for front in [1, -1]:
                depth = front * (i + 5) - (5 if front < 0 else 0)
                yield cloth(
                    f"mantle.edge{side}.{i}.{front}",
                    color,
                    lambda u, t, d=depth, side=side: drape(side * u, t, d),
                    (start, end, 9),
                    (0, 1, 56),
                    back=front * side > 0,
                )


# A right-handed local frame looking out of the flared cuff, mirrored for the left.
AXIS = np.array([0.35, -0.56, 0.775])
AXIS /= np.linalg.norm(AXIS)
ACROSS = np.cross([0, 1, 0], AXIS)
ACROSS /= np.linalg.norm(ACROSS)
UP = np.cross(AXIS, ACROSS)


def radial(angle):
    return cos(angle)[..., None] * ACROSS + sin(angle)[..., None] * UP


def sleeve(cut, hand, side, misbind):
    wrist = np.array(cut.wrist(1)) - [cut.shoulder, 0, 0]

    def bell(a, t, offset=0):
        q = 1 - t
        line = wrist - q[..., None] * AXIS * 368 + xyz(-188 * q * q, 243 * q * q, 105 * q * q)
        folds = (5 * sin(13 * a + 2 * t) + 9 * cos(7 * a - 3 * t) + 7 * sin(24 * t + 2 * a)) * sin(t * pi)
        radius = 117 + (cut.bell - 117) * t**2 + folds + offset
        return (line + radial(a) * radius[..., None]) * [hand, 1, 1]

    def cuff(a, d, delta=0):
        radius = COURT.bell if misbind and hand < 0 else cut.bell
        return (wrist + d[..., None] * AXIS + radial(a) * (radius + delta)) * [hand, 1, 1]

    around = (0, tau, 97)
    yield cloth(side + ".sleeve", "silk", bell, around, (0, 1, 43), back=hand > 0)
    yield cloth(side + ".inside", "lining", lambda a, t: bell(a, t, -7), around, (0, 1, 43), back=hand < 0)
    for i, (lo, hi, color) in enumerate(
        [(0.40, 0.85, "blue"), (0.42, 0.436, "gold"), (0.7, 0.85, "lacquer"), (0.76, 0.78, "gilt")]
    ):
        yield cloth(
            f"{side}.stripe{i}",
            color,
            lambda a, t, d=i + 2: bell(a, t, d),
            around,
            (lo, hi, 15),
            back=hand > 0,
        )
    yield from braid(side + ".braid", bell, (0, tau), 0.57, 0.083, 24, 6, hand > 0)
    for k, (lo, hi, r, color) in enumerate(
        [(0.96, 0.986, -8, "scarlet"), (0.93, 0.947, -8, "gold"), (0.88, 0.923, -8, "teal")]
    ):
        yield cloth(
            f"{side}.reveal{k}", color, lambda a, t, r=r: bell(a, t, r), around, (lo, hi, 7), back=hand < 0
        )
    yield cloth(side + ".binding", "gilt", lambda a, d: cuff(a, d, -2), around, (-13, 3, 2), back=hand < 0)
    yield cloth(side + ".lip", "gilt", lambda a, d: cuff(a, d, 7), around, (-13, 3, 2), back=hand > 0)
    yield cloth(
        side + ".rim",
        "gold",
        lambda a, r: cuff(a, 0 * a + 3, r[..., None]),
        around,
        (-7, 7, 2),
        back=hand < 0,
    )
    for i in range(32):
        a = i * tau / 32
        # Punched enamel lozenges set on the face of the rim.
        yield cloth(
            f"{side}.inlay{i}",
            "wine",
            lambda u, v, a=a: cuff(a + u * (1 - abs(v)), 0 * u + 3.8, (v * 5)[..., None]),
            (-0.056, 0.056, 7),
            (-0.95, 0.95, 3),
            back=hand < 0,
        )
    yield cloth(
        side + ".return",
        "gold",
        lambda a, r: cuff(a, 0 * a - 13, r[..., None]),
        around,
        (-2, 7, 2),
        back=hand > 0,
    )


def shoulders(side, hand):
    # Four swept lames stack like a bird's wing around the sleeve head.
    for i in range(4):
        name = side + (".guard" if i == 0 else f".lame{i}")

        def shell(a, t, inset=0, i=i):
            radius = 141 + (32 - i * 2) * t * t + 15 * i + inset
            x = hand * (i * 42 + radius * sin(a))
            y = 1516 - 63 * i - 105 * t + (109 - 27 * t) * sin(a) ** 3 - 5 * cos(12 * a) * t
            z = 23 * i + radius * cos(a)
            return xyz(x, y, z)

        arc = (-pi / 6, 7 * pi / 6, 97)
        if i == 0:

            def crown(a, t):
                # Turn the top lame into a ridged canopy over the hanging sleeve.
                radius = 1 - t
                return xyz(
                    hand * 141 * sin(a) * radius,
                    1516 + 109 * sin(a) ** 3 * radius + 42 * t**0.7,
                    141 * radius * cos(a),
                )

            yield cloth(side + ".canopy", "lacquer", crown, (0, tau, 129), (0, 0.985, 13), back=hand > 0)
            yield disk(side + ".button", "gold", (0, 1558, 0), -9, 5, 17, 2, "down")
        yield cloth(name, "blue", shell, arc, (0, 1, 10), back=hand < 0)
        yield cloth(name + ".back", "leather", lambda a, t: shell(a, t, -6), arc, (0, 1, 10), back=hand > 0)
        for j in range(8):
            # Roll each individual panel outward, leaving the underlayer in the seams.
            key = f"{name}.scale{j}"
            angle = (j - 0.5) * pi / 6

            def scale(u, t, inset=0, angle=angle):
                a = angle + (0.246 - 0.035 * t**5) * u
                v = t * (1 + 0.076 * (1 - u * u))
                return shell(a, v, 4 + 4 * (1 - u * u) + inset)

            yield cloth(
                key, "teal" if (i + j) % 2 else "lacquer", scale, (-1, 1, 11), (0, 1, 10), back=hand < 0
            )
            for k, (a, b, color) in enumerate([(0.79, 0.82, "gilt"), (0.89, 1, "gold")]):
                yield cloth(
                    f"{key}.rim{k}",
                    color,
                    lambda u, t: scale(u, t, 1.5),
                    (-1, 1, 11),
                    (a, b, 3),
                    back=hand < 0,
                )
            yield cloth(
                key + ".boss",
                "gold",
                lambda u, t: scale(u * (1 - abs(t)), 0.57 + t * 0.107, 3),
                (-0.26, 0.26, 4),
                (-0.94, 0.94, 5),
                back=hand < 0,
            )
            for k in (-1, 1):
                a = np.linspace(0.50, 0.72, 7)
                yield cord(
                    f"{key}.stitch{k}", "silk", scale(k * 0.75, a, 14 * sin(pi * (a - 0.50) / 0.22) - 9), 2.5
                )
        if i == 0:
            yield cloth(
                side + ".crest", "gold", lambda a, t: shell(a, t, 11), arc, (-0.024, 0.087, 3), back=hand < 0
            )
            # Carry the top ridge around the raised wing as two fine wires.
            for k, v in enumerate((0.105, 0.17)):
                yield cloth(
                    f"{side}.wire{k}",
                    "gilt",
                    lambda a, t: crown(a, t) + [0, 3, 0],
                    (0, pi, 75),
                    (v, v + 0.035, 3),
                    back=hand > 0,
                )
            yield disk(side + ".pin", "gilt", (hand * 23, 1479, 0), 123, 182, 23, 2)
            yield from medallion(side + ".star", 49, (hand * 23, 1479, 185))


def cuirass(cut):
    def jerkin(a, t, inset=0):
        x = 161 + (cut.shoulder + 10 - 161) * (1 - t * t) ** 2 - (cut.shoulder - 108) * np.exp(-t * 15)
        z = 108 + 47 * sin(pi * (t + 0.10)) + 9 * (1 - t) - 42 * np.exp(-t * 11)
        return xyz((x + inset) * sin(a), 1540 - 495 * t, (z + inset) * cos(a))

    full = (0, tau, 97)
    yield cloth("bodice.coat", "blue", jerkin, full, (0, 1, 33))
    for j in range(6):
        y = 0.187 + 0.105 * j

        def course(a, t, inset=0, y=y):
            return jerkin(a, y + 0.125 * t + 0.045 * cos(a), 12 + 16 * t + inset)

        name = f"bodice.tier{j}"
        yield cloth(name, "lacquer" if j % 2 == 0 else "teal", course, full, (0, 1, 5))
        yield cloth(name + ".edge", "gold", lambda a, t: course(a, t, 2), full, (0.86, 0.96, 2))
        for k in range(20):
            centre = k * tau / 20
            span = (centre - 0.147, centre + 0.147, 6)
            yield cloth(
                f"{name}.tile{k}",
                "teal" if k % 2 == 0 else "lacquer",
                lambda a, t: course(a, t, 3),
                span,
                (0.02, 0.86, 5),
            )
            yield cloth(
                f"{name}.stud{k}",
                "gold",
                lambda a, t, centre=centre: course(a * (1 - abs(t)) + centre, 0.54 + 0.127 * t, 6),
                (-0.051, 0.051, 3),
                (-0.95, 0.95, 5),
            )

    def belt(a, t, inset=0):
        return xyz((218 + inset) * sin(a), 1140 - 121 * t, (180 + inset) * cos(a))

    # The belt folds back into the coat beneath both gold rims.
    for i, t in enumerate((0.102, 0.9)):
        yield cloth(
            f"waist.return{i}", "leather", lambda a, r, t=t: belt(a, t, r), full, (-72, 1, 3), back=i == 1
        )
    yield cloth("waist.belt", "leather", belt, full, (0, 1, 5))
    for i, t in enumerate([0, 0.83]):
        yield cloth(f"waist.rim{i}", "gilt", lambda a, v: belt(a, v, 4), full, (t, t + 0.17, 2))
    for i in range(18):
        angle = (i + 0.5) * tau / 18
        yield cloth(
            f"waist.plaque{i}",
            "copper",
            lambda a, t: belt(a, t, 2),
            (angle - 0.109, angle + 0.109, 6),
            (0.21, 0.79, 3),
        )
        yield cloth(
            f"waist.boss{i}",
            "gold",
            lambda a, t, angle=angle: belt(a * (1 - abs(t)) + angle, 0.5 + 0.23 * t, 4),
            (-0.085, 0.085, 5),
            (-0.96, 0.96, 5),
        )
    yield plate("waist.buckle", "gold", rect(0, 0, 185, 109, 17), 163, 191, 4, pos=(0, 1077, 0))
    yield from medallion("waist.sun", 69, (0, 1078, 197))

    def collar(a, t, inset=0):
        curve = t**1.36
        return xyz(
            (89 + inset + 171 * curve) * sin(a),
            1613 - 186 * t - 28 * t * cos(a) ** 3,
            (91 + inset + (154 - 12 * cos(a)) * curve) * cos(a),
        )

    yield pipe("collar.lining", "wine", (0, 1613, 0), -1, 45, 89, 17, 1.5, axis="down")
    yield cloth("collar.stole", "shell", collar, full, (0, 1, 20))
    yield cloth("collar.throat", "wine", lambda a, t: collar(a, t, -6), full, (0, 1, 20), back=True)
    yield cloth("collar.rim", "gilt", lambda a, t: collar(a, t, 4), full, (0, 0.08, 3))
    yield cloth("collar.cord", "gilt", lambda a, t: collar(a, t, 3), full, (0.231, 0.259, 3))
    yield cloth("collar.lapel", "silk", lambda a, t: collar(a, t, 3), full, (0.32, 1, 17))
    yield cloth("collar.facing", "wine", lambda a, t: collar(a, t, 6), full, (0.45, 0.87, 13))
    yield from braid("collar.braid", collar, (0, tau), 0.67, 0.104, 28, 11)
    for i, v in enumerate((0.32, 0.46, 0.88, 0.957)):
        yield cloth(f"collar.edge{i}", "gold", lambda a, t: collar(a, t, 8), full, (v, v + 0.041, 3))


def cord(name, finish, path, radius):
    # All these threads lie nearly in the front plane. Keep the seam towards the chest.
    points = np.array(path)
    tangent = np.gradient(points, axis=0)
    across = np.cross(tangent, [0, 0, 1])
    across /= np.linalg.norm(across, axis=1, keepdims=True)
    out = np.cross(tangent, across)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    steps = np.linspace(0, tau, 9)[None, :, None]
    normals = across[:, None] * cos(steps) + out[:, None] * sin(steps)
    tube = points[:, None] + radius * normals
    result = grid(name, finish, tube, row_first=False)
    result.normals = normals.reshape(-1, 3)
    return result


def tassel(name, at, length):
    def knots(a, t):
        r = 15 - 6 * sin(pi * t) + 7 * t + 3 * cos(10 * a - 2 * t)
        return xyz(r * sin(a) + 17 * t * t, -45 - t * length, r * cos(a) + 24 * t * t)

    yield cloth(name + ".threads", "scarlet", knots, (0, tau, 51), (0, 1, 13)).translated(at)
    yield turn(
        name + ".cup",
        "gold",
        at,
        [(0, 0), (0, 12), (15, 14), (35, 12), (55, 23), (58, 22), (58, 0)],
        axis="down",
        steps=18,
    )
    for i in range(16):
        a = tau * i / 16
        t = np.linspace(0.7, 1, 8)
        path = knots(a, t)
        path[:, 1] -= np.linspace(0, 13 + 11 * sin(7 * a), 8)
        yield cord(f"{name}.fringe{i}", "scarlet" if i % 3 else "gold", path, 1.7).translated(at)
    yield disk(name + ".wrap", "teal", at, 12, 33, 15, 1, "down", 24)
    for j in range(5):
        yield cloth(
            f"{name}.twist{j}",
            "gilt",
            lambda a, t, j=j: knots(a + tau * j / 5 + 0.2 * t, t) * [1.05, 1, 1.05],
            (-0.086, 0.086, 3),
            (0, 1, 10),
        ).translated(at)


def trim(cut):
    # Two necklaces of unequal drop span the moving shoulder catches.
    for hand in (-1, 1):
        for j in (0, 1):

            def swag(t, hand=hand, j=j):
                x = (cut.shoulder + 23) * t
                y = 1390 + 86 * t - (165 + j * 65) * sin(pi * t)
                return xyz(hand * x, y, 225 + 48 * sin(pi * t) - 32 * t)

            n = f"bodice.chain{hand}.{j}"
            yield cord(n, "gilt", swag(np.linspace(0, 1, 39)), 4)
            for i, point in enumerate(swag(np.linspace(0.24, 0.91, 12))):
                yield turn(
                    n + f".bead{i}",
                    "pearl" if j else "gold",
                    tuple(point),
                    [(-8, 0), (-6, 6), (0, 8), (6, 6), (8, 0)],
                    steps=8,
                    smooth=True,
                )
        # Side clasps and long, looped laces over the belt.
        x = hand * 144
        n = f"waist.knot{hand}"
        yield disk(n + ".post", "copper", (x, 1080, 0), 110, 162, 33, 2, steps=20)
        yield from medallion(n, 44, (x, 1080, 166))
        t = np.linspace(0, 1, 28)
        for j in (0, 1):
            path = xyz(
                x + hand * (34 * sin(2 * pi * t) - 11 * t),
                1060 - (171 + j * 55) * sin(pi * t),
                172 + 85 * sin(pi * t) + 29 * t,
            )
            yield cord(n + f".tie{j}", "gold" if j else "silk", path, 5)
        yield cord(n + ".lace", "silk", xyz(x + hand * t * 24, 1051 - 247 * t, 186 + 64 * t), 9)
        yield from tassel(n + ".pendant", (x + hand * 24, 810, 250), 171)
        # Connect the outer belt catches to the central clasp.
        for j in (0, 1):
            yield cord(
                n + f".swag{j}",
                "gilt",
                xyz(hand * (55 + 81 * t), 1060 - (42 + 29 * j) * sin(pi * t), 210 - 34 * t),
                5,
            )
    yield disk("bodice.clasp", "gilt", (0, 1394, 0), 165, 232, 48, 2)
    yield from medallion("bodice.sun", 85, (0, 1394, 243), 12)
    yield turn(
        "bodice.drop",
        "jade",
        (0, 1313, 248),
        [(0, 0), (0, 7), (26, 12), (38, 19), (49, 12), (54, 0)],
        axis="down",
        steps=10,
    )
    yield disk("bodice.link", "gold", (0, 1313, 248), -4, 11, 10, 3, "down", 16)


def tassets():
    for hand in (-1, 1):
        # Two hip protectors, each made of five flared lacquered strips.
        for i in range(5):
            name = f"waist.skirt{hand}.{i}"

            def band(u, v, inset=0, hand=hand, i=i):
                a = 0.71 + 1.28 * u
                t = i * 0.203 + 0.245 * v
                radius = 232 + 121 * t + 16 * v + inset
                return xyz(hand * radius * sin(a), 1018 - (267 + 85 * sin(pi * u)) * t, (radius - 9) * cos(a))

            yield cloth(name, "scale" if i % 2 else "lacquer", band, (0, 1, 41), (0, 1, 6), back=hand < 0)
            yield cloth(
                name + ".edge", "gold", lambda u, v: band(u, v, 2), (0, 1, 41), (0.86, 1, 3), back=hand < 0
            )
            for k in range(8):
                yield cloth(
                    f"{name}.lace{k}",
                    "gilt" if k % 2 == 0 else "scarlet",
                    lambda u, v, k=k: band(u + (k + 0.5) / 8, v, 4),
                    (-0.011, 0.011, 3),
                    (0.14, 0.83, 4),
                    back=hand < 0,
                )


def inspect(model, receipt, cut):
    """Review the delivered garment, including the layers hidden under the mantle."""
    faces = dict(geometry(model, receipt))
    cape = tree(faces["mantle.silk"])
    skirt = tree(faces["robe.skirt"])
    form = tree(np.concatenate([faces["stand.neck"], faces["stand.base"]]))
    if form.overlap(skirt):
        raise ValueError("robe.skirt cuts into the stand. Narrow the form or release the pleats.")
    if cape.overlap(skirt):
        raise ValueError("mantle.silk cuts through robe.skirt. Increase the train sweep.")
    # Measure the two embroidered rings back to the mantle along +Z.
    # A miss leaves the ring spacing unknown.
    if faces["mantle.silk"][:, :, 1].min() < 10:
        raise ValueError("mantle.silk drags at the base. Shorten the drop to clear the ground by 10 mm.")
    for name in ("mantle.halo0", "mantle.halo1"):
        for vertex in np.unique(faces[name].reshape(-1, 3), axis=0):
            gap = cape.ray_cast(vertex, (0, 0, 1), 10)[3]
            if gap is None:
                raise ValueError(f"{name} has no backing within 10 mm at {vertex} mm. Redraw on the mantle.")
            if not 1.5 <= gap <= 3.5:
                raise ValueError(f"{name} gap {gap:.2f} mm at {vertex} mm. Redraw the seal on this mantle.")
    for hand, side in [(-1, "left"), (1, "right")]:
        sleeve = tree(faces[side + ".sleeve"])
        band = tree(faces[side + ".binding"])
        hip = tree(np.concatenate([faces[f"waist.skirt{hand}.{i}"] for i in range(5)]))
        mouth = tree(np.concatenate([q for key, q in faces.items() if key.startswith(side + ".")]))
        if sleeve.overlap(cape) or sleeve.overlap(hip):
            raise ValueError(f"{side}.sleeve crosses the mantle or hip armour. Move the bell outwards.")
        # One millimetre inside the lip, the gilded binding bites into the rolled silk.
        axis = AXIS * [hand, 1, 1]
        centre = np.array(cut.wrist(hand)) - axis
        gaps = []
        for i in range(16):
            radius = radial(i * tau / 16) * [hand, 1, 1]
            start = centre + (cut.bell - 80) * radius
            end = centre + (cut.bell + 18) * radius
            sample = probe(sleeve, band, start, end)
            if sample is None:
                raise ValueError(f"Unknown fit at {side}.binding sample {i}. Restore both surfaces.")
            if not -2.2 <= sample.gap <= -1:
                raise ValueError(
                    f"{side}.binding sample {i} gap {sample.gap:.2f} mm. Refit to the {cut.bell} mm bell."
                )
            if abs(np.linalg.norm(np.asarray(sample.first) - centre) - cut.bell) > 1:
                raise ValueError(f"{side}.sleeve sample {i} off size. Restore the {cut.bell} mm cut.")
            # A correctly bound but covered opening would still pass the fit test.
            entry = centre + radius * (cut.bell - 40) + axis * 21
            if mouth.ray_cast(entry, -axis, 55)[0] is not None:
                raise ValueError(f"{side}.sleeve sample {i} blocked. Clear the first 35 mm inside the mouth.")
            gaps.append(sample.gap)
        print(f"{side}.binding gap {min(gaps):.2f} to {max(gaps):.2f} mm")


def draw(folder, cut, misbind):
    parts = [*stand(), *skirt(), *mantle(cut), *cuirass(cut), *trim(cut), *tassets()]
    mounts = {"base": (0, 0, 0)}
    for hand, side in [(-1, "left"), (1, "right")]:
        mounts[side] = cut.wrist(hand)
        for part in [*sleeve(cut, hand, side, misbind), *shoulders(side, hand)]:
            parts.append(part.translated((cut.shoulder * hand, 0, 0)))
    model, receipt = encode(parts, mounts, "close", palette=PAINT)
    inspect(model, receipt, cut)
    write_pack(folder, "regalia", {"close": (model, receipt)})
    print(len(parts), "parts", sum(len(p.faces) for p in parts), "triangles", receipt["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="broaden the sleeves and shorten the train")
    parser.add_argument("--misbind", action="store_true", help="keep the old binding on the new sleeve")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.misbind and not args.edit:
        parser.error("Use --misbind with --edit to leave one binding too small.")
    draw(args.folder, PARADE if args.edit else COURT, args.misbind)
