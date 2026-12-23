"""The Thorn Guard. Dress a fluted steel breastplate in its own coordinates."""

import argparse
import sys
from dataclasses import dataclass
from math import pi, tau
from pathlib import Path

import numpy as np
from numpy import cos, sin

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import Joints, geometry, tree
from shapes import Frame, disk, grid, pipe, plate, rect, roundpath, spar, turn

PAINT = {
    "silver": ("D4E4EE", 0.89, 0.36, "turned"),
    "mail": ("889DAC", 0.82, 0.46, "turned"),
    "blued": ("364C65", 0.72, 0.42, "turned"),
    "steel": ("768B9F", 0.81, 0.34, "turned"),
    "gold": ("FFD47D", 0.83, 0.34, "turned"),
    "ochre": ("BE7530", 0.78, 0.41, "turned"),
    "ruby": ("E01B19", 0.45, 0.17, None),
    "lining": ("140F17", 0.02, 0.89, None),
    "hide": ("611723", 0.11, 0.52, "turned"),
    "lining.red": ("BA1422", 0.06, 0.67, None),
}


@dataclass(frozen=True)
class Cut:
    shoulder: int
    waist: int

    def breast(self, u, v, extra=0):
        """Azimuth from the breastbone, fraction from belt to neck, radial lift in mm."""
        width = self.waist + (self.shoulder - self.waist) * sin(v * pi / 1.55) ** 2
        width -= 34 * v**5
        depth = 116 + 40 * sin(v * pi) - 22 * v**6
        y = 192 + 366 * v - (40 * v**5 + 22 * (1 - v) ** 4) * cos(u) ** 2
        # The keel softens near the neck. Fans spread from a narrow waist.
        keel = 21 * np.maximum(0, cos(u)) ** 65 * sin(pi * v)
        fan = np.clip((abs(u) - 0.42) / (0.28 + 0.52 * v), 0, 1)
        raised = (1 - cos(10 * pi * fan)) * 2.8 * sin(pi * v)
        r = extra + keel + raised
        return xyz((width + r) * sin(u), y, (depth + r) * cos(u))


FIELD = Cut(shoulder=215, waist=166)
BROAD = Cut(shoulder=260, waist=141)


def xyz(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1)


def ring(n):
    return np.linspace(-pi, pi, n + 1)


def shell(name, finish, outside, inside, *, closed=True):
    """Turn the two skins into a shell with visible cut edges."""
    yield grid(name + ".outer", finish, outside, row_first=False, smooth_seams=closed, repeats=(6, 2))
    yield grid(name + ".inner", "blued", inside, row_first=True, smooth_seams=closed)
    for i, flip in ((0, True), (-1, False)):
        yield grid(name + f".edge{i}", finish, [outside[i], inside[i]], row_first=flip)
        if not closed:
            yield grid(name + f".cut{i}", finish, [outside[:, i], inside[:, i]], row_first=not flip)


def pin(name, point, n, *, axis="z", radius=4, colour="gold"):
    r = radius
    return turn(
        name,
        colour,
        point,
        [(-r, 0), (-r, r), (0, r), (0.52 * r, 0.74 * r), (0.73 * r, 0)],
        axis,
        steps=n,
        smooth=True,
    )


def oval(name, finish, n, stations, gauge=3):
    """Each station gives height, half breadth, half depth and a front dip."""
    a = ring(n)

    def skin(d):
        return [xyz((w + d) * sin(a), y - drop * cos(a) ** 4, (r + d) * cos(a)) for y, w, r, drop in stations]

    yield from shell(name, finish, np.array(skin(0)), np.array(skin(-gauge)))


def roll(name, finish, path, r, n):
    # Follow the drawing's radial section around a closed rim.
    u = ring(len(path) - 1)
    radial = xyz(sin(u), 0, cos(u))
    skin = [path + r * (cos(a) * radial + [0, sin(a), 0]) for a in np.linspace(0, tau, n + 1)]
    return grid(name, finish, skin, row_first=False, smooth_seams=True)


def mount(n):
    steps = min(80, n)
    yield turn(
        "stand.foot",
        "ebony",
        (0, 0, 0),
        [
            (-64, 0),
            (-64, 80),
            (-56, 86),
            (-49, 160),
            (-43, 175),
            (-31, 182),
            (-24, 194),
            (-16, 194),
            (-12, 202),
            (-4, 202),
            (0, 194),
            (0, 0),
        ],
        "down",
        steps,
    )
    for y, w in ((11, 203), (29, 193), (53, 132)):
        yield disk(f"stand.trim{y}", "gold", (0, y, 0), -2, 2, w, 1, "down", steps)
    yield turn(
        "stand.post",
        "wood",
        (0, 0, 0),
        [
            (-861, 0),
            (-861, 28),
            (-826, 40),
            (-152, 48),
            (-84, 66),
            (-81, 74),
            (-72, 74),
            (-69, 66),
            (-61, 63),
            (-61, 0),
        ],
        "down",
        32,
    )


def waist(cut, n):
    r = cut.waist
    for i in range(3):
        y = 72 + i * 34
        w = r + 32 - 10 * i
        d = 142 - i * 8
        key = f"skirt.lame{i}"
        yield from oval(
            key, "steel", n, [(y, w, d, 7), (y + 9, w - 6, d - 3, 6), (y + 45, w - 17, d - 13, 4)]
        )
        u = ring(n)
        yield roll(key + ".roll", "gold", xyz(w * sin(u), y - 7 * cos(u) ** 4, d * cos(u)), 3, 8)
        if n > 48:
            for j, a in enumerate(np.arange(12) * tau / 12):
                pos = ((w - 6) * sin(a), y + 14 - 6 * cos(a) ** 4, (d - 4) * cos(a))
                yield from Frame.turn("y", np.degrees(a), pos).carry(
                    [pin(key + f".stud{j}", (0, 0, 0), 8, radius=4)]
                )

    yield from oval("belt.hide", "hide", n, [(157, r + 8, 135, 0), (207, r + 6, 136, 0)], 8)
    for y, w in [(160, 135), (204, 136)]:
        u = ring(n)
        yield roll(f"belt.edge{y}", "ochre", xyz((r + 7) * sin(u), y, w * cos(u)), 2, 6)
    # Curve the tongue around the waist and shorten its free end.
    a = np.linspace(-0.94, 0.35, n // 4)
    height = np.interp(a, [-0.94, -0.81], [6, 16])

    def tongue(d):
        return np.array([xyz((r + 7 + d) * sin(a), 182 + i * height, (136 + d) * cos(a)) for i in [-1, 1]])

    yield from shell("belt.tail", "hide", tongue(4), tongue(-1), closed=False)
    for j, x in enumerate((-0.32, -0.20, -0.08) if n > 48 else ()):
        pos = ((r + 11) * sin(x), 182, 140 * cos(x))
        yield from Frame.turn("y", np.degrees(x), pos).carry(
            [disk(f"belt.hole{j}", "lining", (0, 0, 0), -1, 1, 3, steps=10)]
        )
    yield plate(
        "belt.buckle", "gold", rect(0, 182, 81, 58, 12), 132, 149, 2.5, holes=[rect(0, 182, 59, 39, 6)]
    )
    yield plate("belt.pin", "gold", rect(-8, 182, 57, 8, 3), 144, 153, 1.5)
    for hand in [-1, 1]:
        a = hand * 0.49
        place = Frame.turn("y", hand * 23, ((r + 7) * sin(a), 182, 136 * cos(a)))
        yield from place.carry([plate(f"belt.keeper{hand}", "brass", rect(0, 0, 17, 53, 3), -8, 7, 2)])
        for i in range(4 if n > 48 else 0):
            a = hand * (0.79 + 0.55 * i)
            place = Frame.turn("y", np.degrees(a), ((r + 7) * sin(a), 182, 136 * cos(a)))
            yield from place.carry([pin(f"belt.stud{hand}.{i}", (0, 0, 0), 10, radius=7)])


def relief(name, finish, cut, u, v, half, height, hand):
    """A chased stroke. Width crosses the stroke in the original elevation."""
    x, y = np.gradient(u), np.gradient(v)
    k = half / np.hypot(x, y)
    rows = [
        cut.breast(hand * (u - t * y * k), v + t * x * k, lift)
        for t, lift in [(-1, -1), (-0.84, height * 0.72), (0, height), (0.84, height * 0.72), (1, -1)]
    ]
    return grid(name, finish, rows, row_first=False, flip=hand < 0)


def cuirass(cut, n):
    u, v = np.meshgrid(ring(2 * n), np.linspace(0, 1, n // 3 + 1))
    skin = cut.breast(u, v)
    yield from shell("breast", "steel", skin, cut.breast(u, v, -3))
    yield turn(
        "breast.pad",
        "gold",
        tuple(cut.breast(0, 0.5)),
        [(-10, 0), (-10, 19), (0, 16), (2, 14), (2, 0)],
        steps=n // 2,
    )
    yield roll("breast.collar", "gold", skin[-1], 4, 8)
    t = np.linspace(0, 1, n // 2)
    for hand in (-1, 1):
        # A pair of rear harness straps disappear under the shoulder bells.
        for j, (du, material, width) in enumerate(
            [(0, "hide", 0.087), (0.074, "brass", 0.006), (-0.074, "brass", 0.006)]
        ):
            if j and n <= 48:
                continue
            u = pi - (0.32 + du + 0.62 * t + 0.06 * sin(pi * t))
            v = 0.07 + 0.87 * t
            yield relief(f"breast.strap{hand}.{j}", material, cut, u, v, width, 5 if not j else 6, hand)
        for i in range(4 if n > 48 else 0):
            a = hand * (pi - 0.32 - 0.62 * (i + 1) / 6 - 0.06 * sin(pi * (i + 1) / 6))
            pos = cut.breast(a, 0.07 + 0.87 * (i + 1) / 6, 5)
            yield from Frame.turn("y", np.degrees(a), pos).carry(
                [pin(f"breast.strap{hand}.stud{i}", (0, 0, 0), 10, radius=6)]
            )
        # Primary feathers start on the raised keel and open across the fan.
        for i in range(6):
            u = 0.056 + (0.92 - i * 0.12) * t
            v = 0.56 - i * 0.033 + (0.44 - 0.062 * i) * (t**1.7 - 0.32 * t)
            width = 0.002 + 0.017 * (1 - t**2)
            yield relief(
                f"breast.wing{hand}.{i}",
                "gold" if i % 2 == 0 else "ochre",
                cut,
                u,
                v,
                width,
                8 - i * 0.6,
                hand,
            )
        for j in range(3):
            u = (0.26 + j * 0.115) * (1 - 0.58 * t) + 0.015 * sin(2 * pi * t)
            v = 0.36 - j * 0.04 - 0.235 * t
            yield relief(f"breast.tail{hand}.{j}", "gold", cut, u, v, 0.005 + 0.029 * sin(pi * t), 4, hand)
        # Pointed traceries nest above the wing. Each asymmetric stem ends in a barb.
        u, v = 0.009 + 0.71 * t, 0.64 + 0.24 * t**2
        yield relief(f"breast.branch{hand}", "gold", cut, u, v, 0.007, 4, hand)
        for j in range(4 if n > 48 else 0):
            along = 0.17 * j + 0.045
            u = 0.009 + 0.71 * along + (0.135 + 0.008 * j) * t
            v = 0.64 + 0.24 * along**2 + (0.158 + 0.005 * j) * (1 - (1 - t) ** 1.8)
            yield relief(f"breast.thorn{hand}.{j}", "gold", cut, u, v, 0.001 + 0.018 * sin(pi * t), 5, hand)
        if n > 48:
            # Rivets retain their size and lie along the upper edge.
            for j, a in enumerate(np.linspace(0.21, 2.94, 14)):
                pos = cut.breast(hand * a, 0.961)
                yield from Frame.turn("y", np.degrees(hand * a), pos).carry(
                    [pin(f"breast.nail{hand}.{j}", (0, 0, 0), 8)]
                )


def jewel(n):
    # The pad supports a round foot at the root of the pointed surround.
    yield disk("jewel.foot", "ochre", (0, 0, 0), 0, 8, 12, 2, steps=n)
    path = [(0, 74), (18, 28), (43, 8), (27, -14), (0, -70), (-27, -14), (-43, 8), (-18, 28)]
    yield plate("jewel.shield", "gold", path, 7, 16, 2.4)
    yield plate("jewel.field", "blued", [(x * 0.8, y * 0.85) for x, y in path], 15, 19, 1.5)
    yield pipe("jewel.socket", "gold", (0, 0, 0), 18, 28, 24, 6, 1.3, steps=n)
    yield turn("jewel.ruby", "ruby", (0, 0, 0), [(17, 0), (17, 18.5), (29, 19), (37, 9), (37, 0)], steps=10)
    for y in (-34, 37):
        yield pin(f"jewel.stud{y}", (0, y, 18), 10, radius=5)


def shoulder(side, hand, n, custom):
    """Work about the centre of the upper bell. Each lame tucks beneath the one above."""
    a = ring(n)
    for i in range(4):
        key = f"{side}.lame{i}"
        y = -163 + 37 * i
        w, d = 88 + 5 * i, 99 + 7 * i
        x = hand * (54 - 12 * i)

        def skirt(lift, h, inset, w=w, d=d, x=x, y=y):
            fall = 19 * cos(a) ** 2 + 9 * hand * sin(a)
            return xyz(
                x - hand * 12 * h / 57 + (w + lift - inset) * sin(a),
                y + h - fall,
                (d + lift - inset) * cos(a),
            )

        def skins(offset, skirt=skirt):
            return np.array([skirt(offset, h, taper) for h, taper in [(0, 0), (7, 5), (18, 6), (57, 10)]])

        yield from shell(key, "mail" if not i % 2 else "steel", skins(0), skins(-3))
        yield roll(key + ".bead", "gold", skirt(0, 0, 0), 2.5, 6)
        for s in (-1, 1) if n > 48 else ():
            pos = x - hand * 4, y - 1, s * (d - 6)
            stud = pin(key + f".nail{s}", (0, 0, 0), 10, radius=5)
            yield from Frame.turn("y", 0 if s == 1 else 180, pos).carry([stud])

    def cap(u, v, extra=0):
        arch = v * 1.51
        scallop = (1 - cos(u * 8)) * 4 * sin(2.3 * v)
        x = 119 + extra + scallop
        z = 142 + extra + scallop
        y = 91 * sin(arch) - (27 + 53 * cos(u) ** 6) * (1 - v) ** 2
        return xyz(x * sin(u) * cos(arch), y, z * cos(u) * cos(arch))

    u, v = np.meshgrid(a, np.linspace(0, 1, n // 6 + 1))
    yield from shell(side + ".cap", "blued", cap(u, v), cap(u, v, -4))
    yield disk(side + ".crown", "gold", (0, 92, 0), -3, 7, 17, 1.8, "down", n // 2)
    yield roll(side + ".rim", "gold", cap(a, 0), 5, 8)
    if n > 48:
        yield roll(side + ".thread", "gold", cap(a, 0.085, 2), 1.6, 6)
        for j, q in enumerate(np.arange(24) * tau / 24):
            stud = pin(f"{side}.cap.pin{j}", (0, 0, 0), 8, radius=3)
            yield from Frame.turn("y", np.degrees(q), cap(q, 0.051, 1)).carry([stud])

    # A high swept wing guards the top of each arm. Mirror in the cut, not in a frame.
    outline = [
        (-42, 38),
        (-59, 83),
        (-67, 150),
        (-55, 146),
        (-26, 119),
        (14, 113),
        (81, 92),
        (126, 39),
        (132, 9),
        (95, -15),
        (73, 23),
        (29, 11),
    ]
    wing = [(hand * x, y) for x, y in outline]
    yield plate(side + ".guard", "gold", roundpath(wing, 9, 3), -13, 17, 1.1)
    field = [(hand * (0.875 * (x - 20) + 20), 0.865 * (y - 58) + 58) for x, y in outline]
    for end, b in [(16, 19), (-15, -12)] if n > 48 else [(16, 19)]:
        yield plate(f"{side}.guard.field{end}", "blued", roundpath(field, 8, 2), end, b, 0.7)
    # The last crest detail is let into the blue surface and covered at its root.
    for j, points in enumerate(
        [
            [(-43, 116), (-10, 98), (16, 91), (-12, 91)],
            [(32, 88), (65, 86), (81, 71), (105, 36), (72, 69)],
        ]
    ):
        tip = [(x * hand, y) for x, y in points]
        yield plate(f"{side}.guard.thorn{j}", "gold", tip, 18, 22, 0.45)
    # Long tapered ribs meet the plate at the crest.
    if n > 48:
        t = np.linspace(0, 1, n // 6)
        for i in range(-3, 4):
            q = i * 0.39
            path = cap(q + 0.17 * hand * t, 0.16 + t * 0.76, 1 - t)
            yield spar(
                f"{side}.rib{i}",
                "ochre" if not i else "silver",
                path,
                2.6,
                0.7,
                sides=6,
                start=(cos(q), 0, -sin(q)),
            )
    badge = side + ".badge."
    yield disk(badge + "foot", "ochre", (0, -19, 114), -10, 33, 39, 3, steps=n // 2)
    yield disk(badge + "enamel", "hide" if custom else "blued", (0, -19, 145), 1, 6, 35, 2, steps=n // 2)
    for i in range(6 if custom else 4):
        blade = [(0, 32), (8, 18), (0, 4), (-8, 18)]
        yield plate(
            badge + f"petal{i}",
            "gold",
            blade,
            149,
            155,
            1,
            pos=(0, -19, 0),
            yaw=360 * i / (6 if custom else 4),
        )
    yield disk(badge + "stud", "gold", (0, -19, 150), -2, 8, 12, 2, steps=16)
    if custom:
        yield pin(badge + "ruby", (0, -19, 159), 10, radius=9, colour="ruby")
        # A pendant with a forked end hangs from this one badge.
        drop = [(-20, -46), (20, -46), (29, -137), (0, -111), (-29, -137)]
        yield plate(badge + "tab", "gold", drop, 137, 144, 1)
        inset = [(x * 0.77, -46 + (y + 46) * 0.88) for x, y in drop]
        yield plate(badge + "tab.field", "lining.red", inset, 143, 146, 0.8)
        yield plate(
            badge + "tab.leaf", "gold", [(0, 20), (8, 3), (0, -14), (-8, 3)], 145, 148, 0.5, pos=(0, -82, 0)
        )


def collar(n):
    # Padded throat shows through the sliding gorget and the back of the eye slits.
    yield turn(
        "collar.padding",
        "lining.red",
        (0, 0, 0),
        [(-668, 0), (-656, 90), (-560, 89), (-452, 98), (-452, 0)],
        "down",
        n,
    )
    for i, (y, w, r) in enumerate([(524, 183, 162), (554, 163, 147)]):
        name = f"collar.lame{i}"
        yield from oval(
            name, "silver", n, [(y, w, r, 51), (y + 9, w - 12, r - 5, 49), (y + 42, w - 44, r - 31, 45)]
        )
        a = ring(n)
        yield roll(name + ".trim", "gold", xyz(w * sin(a), y - 51 * cos(a) ** 4, r * cos(a)), 3, 6)
        for j, q in enumerate([-1, -0.58, 0, 0.58, 1] if n > 48 else []):
            p = (w - 14) * sin(q), y + 11 - 49 * cos(q) ** 4, (r - 6) * cos(q)
            stud = pin(name + f".pin{j}", (0, 0, 0), 8, radius=4)
            yield from Frame.turn("y", np.degrees(q), p).carry([stud])


def mask(u, v, lift=0):
    # A central ridge runs from a low chin to a projecting beak.
    top = 745 - 11 * cos(u) - 12 * cos(u) ** 6
    bottom = 649 - 54 * cos(u) ** 8
    radius = 129 + 15 * v + 49 * cos(u) ** 8 * v
    return xyz((121 + lift) * sin(u), bottom + v * (top - bottom), (radius + lift) * cos(u))


RIBS = (1.11, 1.202, 1.294)
BARS = range(-6, 7)


def beak(n, coarse):
    """Lay out the vent webs once. Turn the sheet back around each opening."""
    vents = []
    for hand in (-1, 1):
        for i in range(6):
            start = 0.14 + i * 0.16
            left, right = sorted((hand * start, hand * (start + 0.074)))
            vents.append((left, right, 0.28 + 0.055 * i, 0.81))
    steps = n // 24
    x = np.unique(
        [
            *np.linspace(-pi / 2, pi / 2, 2 * steps + 1),
            -RIBS[0],
            RIBS[0],
            0.06,
            -0.06,
            *(u for hole in vents for u in hole[:2]),
        ]
    )
    y = np.unique([0, 0.12, 0.93, 1, *(v for hole in vents for v in hole[2:])])
    if not coarse:
        # Preserve contact on a coarser skin by keeping the angular stations under the relief.
        x = np.unique([*x, *(h * q for q in RIBS for h in (-1, 1))])
    u, v = np.meshgrid(x, y)
    outside = mask(u, v)
    inside = mask(u, v, -4)
    keep = np.ones((len(y) - 1, len(x) - 1), bool)
    for i, (left, right, lo, hi) in enumerate(vents):
        keep[(u[:-1, :-1] >= left) & (u[:-1, :-1] < right) & (v[:-1, :-1] >= lo) & (v[:-1, :-1] < hi)] = False
        ix = np.where((x >= left) & (x <= right))[0]
        iy = np.where((y >= lo) & (y <= hi))[0]
        for j, edge in enumerate([(iy[0], ix), (iy, ix[-1]), (iy[-1], ix), (iy, ix[0])]):
            yield grid(f"visor.vent{i}.lip{j}", "ochre", [outside[edge], inside[edge]], row_first=j in [2, 3])
    for part in shell("visor.beak", "silver", outside, inside, closed=False):
        if part.name.endswith((".outer", ".inner")):
            part.faces = part.faces[np.repeat(keep.ravel(), 2)]
        yield part
    for h in (-1, 1):
        t = np.linspace(0, 1, max(5, n // 6))
        yield spar(f"visor.keel{h}", "gold", mask(h * (0.018 + 0.064 * t), t, 1), 2, 4)
        for i, q in enumerate(RIBS):
            a = h * q
            yield spar(f"visor.flute{h}.{i}", "blued", mask(a, 0.17 + t * 0.63, 1), 2, 3)


def grille(n):
    t = np.linspace(0, 1, n // 6)
    for j in BARS:
        path = mask(j * (0.175 + 0.027 * t), t, 3)
        yield spar(f"visor.bar{j}", "gold" if j % 3 == 0 else "silver", path, 5, 6, 8)
    for i, height in enumerate([0.21, 0.78]):
        u = np.linspace(-1.11, 1.11, n // 2)
        yield spar(f"visor.rail{i}", "steel", mask(u, height, 4), 5, sides=8, start=(0, 1, 0))
    for hand in (-1, 1):
        u, v = np.meshgrid(hand * np.linspace(1.04, pi / 2, 7), t)
        if hand < 0:
            u = u[:, ::-1]
        yield from shell(f"visor.cheek{hand}", "blued", mask(u, v), mask(u, v, -4), closed=False)


def comb(swap):
    # The profile is drawn in side elevation, looking into the right temple.
    tall = 62 if swap else 0
    edge = [
        (-169, 782),
        (-132, 824),
        (-100, 868),
        (-22, 901 + tall),
        (62, 909 + tall),
        (127, 886 + tall),
        (171, 832 + tall),
        (144, 835),
        (126, 768),
        (99, 773),
        (60, 813),
        (-54, 845),
        (-108, 788),
        (-152, 763),
    ]
    root = Frame.turn("y", 90)
    yield from root.carry([plate("helm.comb", "gold", roundpath(edge, 10, 3), -9, 9, 1.2)])
    for hand in (-1, 1):
        path = [(x * 0.93, 832 + (y - 832) * 0.85) for x, y in edge]
        bounds = (8, 11) if hand == 1 else (-11, -8)
        yield from root.carry(
            [plate(f"helm.comb.field{hand}", "hide" if swap else "blued", roundpath(path, 9, 3), *bounds, 1)]
        )
        if swap:
            for i in range(6):
                x = i * 30 - 46
                blade = [(0.6 * x - 11, 866), (x, 931 + tall / 4 - 0.003 * (x - 30) ** 2), (0.6 * x + 3, 866)]
                lo, hi = (10, 13) if hand == 1 else (-13, -10)
                yield from root.carry([plate(f"helm.comb.ray{hand}.{i}", "gold", blade, lo, hi, 0.42)])


def helmet(n):
    u = ring(n)
    yield turn(
        "helm.lining",
        "lining",
        (0, 0, 0),
        [
            (-809, 0),
            (-803, 90),
            (-750, 104),
            (-639, 98),
            (-608, 82),
            (-608, 0),
        ],
        "down",
        n,
    )
    yield from oval(
        "helm.bevor",
        "blued",
        n,
        [(579, 137, 145, 29), (592, 126, 134, 32), (619, 116, 130, 20), (694, 116, 112, 10)],
    )
    yield roll("helm.lip", "gold", xyz(137 * sin(u), 579 - 29 * cos(u) ** 4, 145 * cos(u)), 4, 8)
    # Back half wraps below the ears. Forehead clears the ocular slit.
    rear = np.linspace(pi / 2, 1.5 * pi, n // 2 + 1)

    def nape(d):
        return np.array(
            [
                xyz((x + d) * sin(rear), y - 13 * cos(rear) ** 2, (z + d) * cos(rear))
                for x, y, z in [(143, 627, 175), (126, 646, 150), (119, 699, 143), (122, 791, 147)]
            ]
        )

    yield from shell("helm.nape", "mail", nape(0), nape(-4), closed=False)
    if n > 48:
        for i, angle in enumerate(np.linspace(-1.2, 1.2, 11)):
            stud = pin(f"helm.back{i}", (0, 0, 0), 8, radius=4)
            p = 125 * sin(angle), 655 - 13 * cos(angle) ** 2, -149 * cos(angle)
            yield from Frame.turn("y", 180 - np.degrees(angle), p).carry([stud])
        yield spar("helm.nape.welt", "ochre", nape(1)[1], 2, start=(0, 1, 0))
    yield spar("helm.nape.roll", "gold", nape(1)[0], 4, start=(0, 1, 0))

    def bowl(u, v, d=0):
        r = cos(v * 1.49)
        flute = (1 - cos(14 * u)) * 2.8 * sin(pi * v)
        return xyz(
            (123 + d + flute) * r * sin(u),
            767 + 109 * sin(1.49 * v) - 13 * cos(u) ** 4 * (1 - v),
            (147 + d + flute) * r * cos(u),
        )

    a, v = np.meshgrid(u, np.linspace(0, 1, n // 6 + 1))
    yield from shell("helm.bowl", "steel", bowl(a, v), bowl(a, v, -4))
    yield roll("helm.brow", "gold", bowl(u, 0), 5, 8)
    yield roll("helm.fillet", "gold", bowl(u, 0.09, 1), 2, 6)
    yield disk("helm.button", "ochre", (0, 876, 0), -1, 5, 18, 1, "down", n // 2)
    # Gilded front cuff where the comb enters the brow.
    jewel = [(-19, 783), (0, 819), (19, 783), (0, 752)]
    yield plate("helm.cuff", "gold", jewel, 124, 158, 2)
    yield plate(
        "helm.cuff.field", "blued", [(x * 0.7, 783 + (y - 783) * 0.72) for x, y in jewel], 157, 162, 1.5
    )
    yield pin("helm.cuff.gem", (0, 783, 162), 10, radius=9, colour="ruby")
    for i in range(-5, 6) if n > 48 else ():
        a = i * tau / 14
        yield from Frame.turn("y", np.degrees(a), bowl(a, 0.16)).carry(
            [pin(f"helm.stud{i}", (0, 0, 0), 8, radius=4)]
        )
    if n > 48:
        v = np.linspace(0.26, 0.88, n // 6)
        for h in (-1, 1):
            for i in range(5):
                # The ridges taper towards the crown and lean away from the ocular.
                u = h * (0.13 + 0.37 * i + 0.3 * (1 - v) ** 2)
                yield spar(
                    f"helm.reed{h}.{i}",
                    "gold" if i % 2 == 0 else "silver",
                    bowl(u, v, 0.9),
                    2.5,
                    0.9,
                    start=(cos(u[0]), 0, -sin(u[0])),
                )
    for hand in (-1, 1):
        pivot = Frame.turn("y", hand * 90, (hand * 121, 742, 0))
        name = f"helm.pivot{hand}"
        yield from pivot.carry(
            [
                disk(name, "blued", (0, 0, 0), -19, 8, 36, 3, steps=n // 2),
                pipe(name + ".rim", "gold", (0, 0, 0), 6, 14, 32, 6, 1.5, steps=n // 2),
                disk(name + ".pin", "gold", (0, 0, 0), 7, 20, 15, 2, steps=n // 2),
                pin(name + ".eye", (0, 0, 21), 12, radius=9, colour="ruby"),
            ]
        )


def visor(n, swap, coarse):
    if swap:
        yield from grille(n)
    else:
        yield from beak(n, coarse)
    a = np.linspace(-pi / 2, pi / 2, n // 2 + 1)
    for i in [0, 1]:
        yield spar(f"visor.rim{i}", "gold", mask(a, i), 5, sides=10, start=(0, 1, 0))
    for hand in (-1, 1):
        # Both coverings have a cheek strap under each pivot boss.
        yield from Frame.turn("y", hand * 90, (hand * 119, 742, 0)).carry(
            [plate(f"visor.strap{hand}", "steel", rect(0, 0, 36, 69, 9), -5, 5, 1.4)]
        )

    # A flared peak shelters the slit. Its central point picks up the ridge of the visor.
    def peak(t):
        return xyz(
            (123 + 6 * t) * sin(a),
            782 - 19 * cos(a) ** 6 - t * (13 + 6 * cos(a) ** 6),
            (147 + t * (11 + 31 * cos(a) ** 5)) * cos(a),
        )

    band = np.array([peak(1), peak(0)])
    yield from shell("visor.peak", "blued", band, band - [0, 4, 3], closed=False)
    yield spar("visor.cord", "gold", band[0], 3, sides=8, start=(0, 1, 0))


def inspect(model, record, swap):
    faces = dict(geometry(model, record))
    joints = Joints(faces, record["level"])
    x, y, z = record["mounts"]["jewel"]["at_mm"]
    ray = ((x, y, z - 14), (x, y, z + 24))
    # Two separate skins. The outside is 3 mm towards the viewer.
    joints.require_gap(
        "breast.inner",
        "breast.outer",
        *ray,
        target=3,
        tolerance=0.03,
        remedy="Restore the radial gauge at the keel.",
    )
    for dx, dy in [(0, 0), (-7, 0), (7, 0), (0, -7), (0, 7)]:
        joints.require_gap(
            "breast.pad",
            "jewel.foot",
            (x + dx, y + dy, z - 18),
            (x + dx, y + dy, z + 17),
            target=0,
            tolerance=0.03,
            label="jewel gap",
            remedy="Seat the jewel on the pad.",
        )
    inspect_visor(faces, record["level"], swap)


def inspect_visor(faces, level, swap):
    # The ribs are let into the sheet. The replacement bars are cut into both rails.
    if swap:
        joins = [(f"visor.bar{i}", f"visor.rim{edge}") for i in BARS for edge in (0, 1)]
        repair = "Refit the bar ends to both rails."
    else:
        joins = [(f"visor.flute{h}.{i}", "visor.beak.outer") for h in (-1, 1) for i in range(len(RIBS))]
        repair = "Keep its station on the cheek."
    straps = [(f"visor.strap{h}", f"helm.pivot{h}") for h in (-1, 1)]
    required = [name for pair in joins + straps for name in pair]
    required.extend(["visor.peak.outer", "visor.rim1"])
    for name in required:
        if name not in faces or not len(faces[name]):
            raise ValueError(f"{level} fit unknown. Restore {name}.")
    members = {name: tree(faces[name]) for name in dict.fromkeys(required)}
    for name, support in joins + straps:
        if not members[support].overlap(members[name]):
            how = "Seat the strap under the pivot." if (name, support) in straps else repair
            raise ValueError(f"{level} {name} detached from {support}. {how}")

    whole = tree(np.concatenate(list(faces.values())))
    for x in (-39, 39):
        if whole.ray_cast((x, 737, 228), (0, 0, -1), 115)[0] is not None:
            raise ValueError(f"{level} eye slit blocked at X {x} mm. Lower the visor rim.")
    if not swap:
        for hand in (-1, 1):
            u = 0.177 * hand
            origin = mask(u, 0.55, 35)
            if whole.ray_cast(origin, (-sin(u), 0, -cos(u)), 55)[0] is not None:
                raise ValueError(f"{level} central breath lost. Recut the vent beside the keel.")


def draw(args, level, n):
    cut = BROAD if args.edit else FIELD
    jewel_at = tuple((cut.breast(0, 0.5) + (0, 0, 2)).tolist())
    mounts = {"jewel": jewel_at, "pivot": (121, 742, 0)}
    parts = [*mount(n), *waist(cut, n), *cuirass(cut, n), *collar(n), *helmet(n), *comb(args.swap)]
    for side, hand in [("left", -1), ("right", 1)]:
        anchor = (hand * cut.shoulder, 508, 0)
        mounts[side] = anchor
        pieces = shoulder(side, hand, n, args.custom and side == "right")
        parts.extend(Frame(at=anchor).carry(pieces))
    offset = 8 if args.misfit else 0
    parts.extend(Frame(at=jewel_at).carry(p.translated((0, 0, offset)) for p in jewel(n // 2)))
    parts.extend(visor(n, args.swap, args.coarse))
    if args.explode:
        # An inspection view has no attachment claims.
        mounts = {}
        separation = {
            "left": (-230, 0, 0),
            "right": (230, 0, 0),
            "helm": (0, 181, 0),
            "visor": (0, 142, 295),
            "jewel": (0, 0, 181),
            "collar": (0, 84, 0),
        }
        parts = [p.translated(separation.get(p.name.split(".")[0], (0, 0, 0))) for p in parts]
    copy = encode(parts, mounts, level, palette=PAINT)
    if not args.explode:
        inspect(*copy, args.swap)
    print(level, len(parts), "parts", sum(len(p.faces) for p in parts), "triangles")
    return copy


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true", help="broader shoulders and narrower waist")
    parser.add_argument("--swap", action="store_true", help="exchange the visor and crest")
    parser.add_argument("--custom", action="store_true", help="award a rosette on the right")
    views = parser.add_mutually_exclusive_group()
    views.add_argument("--misfit", action="store_true", help="lift the jewel off its seat")
    views.add_argument("--explode", action="store_true", help="separate the groups without checking fit")
    views.add_argument("--coarse", action="store_true", help="omit the stations under the visor ribs")
    choice = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if choice.coarse and choice.swap:
        parser.error("Use --coarse with the pierced visor. The grille has no cheek ribs.")
    # These are angular subdivisions. The distant tier also omits small applied details.
    levels = {"close": 120, "play": 72, "far": 24}
    write_pack(choice.folder, "armour", {level: draw(choice, level, n) for level, n in levels.items()})
