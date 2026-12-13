# SPDX-License-Identifier: MIT
"""Breakwater transit stop and sidewalk furniture in the avenue's local frame."""

from math import cos, pi, sin, tau

from avenues import GOLD, INK, RED, SILVER, STEEL, WALK, WHITE, join
from midtown import Frame
from towers import JADE, LIGHTS, MIST

TEAL = (0.016, 0.245, 0.235)
CORAL = (0.93, 0.11, 0.052)
CEDAR = (0.56, 0.225, 0.093)
SEA = (0.015, 0.38, 0.48)
FOAM = (0.20, 0.79, 0.70)


def cylinder(f, x, y, profile, count=8):
    """Wrap a sequence of painted bands around a shared axis."""
    previous = None
    for z, r, color in profile:
        ring = [(x + r * cos(i * tau / count), y + r * sin(i * tau / count), z) for i in range(count)]
        if previous:
            join(f, color, previous, ring)
        previous = ring
    f.face(color, ring)


def poster(f, x, y):
    """An illuminated seaside print between the right pair of uprights."""
    f.box(INK, x, y, 0.18, 1.36, 0.16, 2.10)
    f.panel(LIGHTS[1], x, y - 0.085, 0.26, 1.16, 1.94)
    f.panel(CORAL, x, y - 0.090, 0.30, 1.08, 1.86)
    f.face(
        LIGHTS[1],
        [
            (x + 0.07 + 0.37 * cos(i * pi / 10), y - 0.095, 1.56 + 0.37 * sin(i * pi / 10))
            for i in range(20)
        ],
    )
    # Slopes descend toward an inlet. Parallel ribbons catch the light.
    for depth, color, left, right in (
        (0.100, JADE[0], 1.73, 0.97),
        (0.105, SEA, 0.78, 1.26),
        (0.110, TEAL, 0.99, 0.5),
    ):
        f.face(
            color,
            [
                (x - 0.54, y - depth, 0.3),
                (x + 0.54, y - depth, 0.3),
                (x + 0.54, y - depth, right),
                (x - 0.54, y - depth, left),
            ],
        )
    for i, width in enumerate((0.41, 0.72, 0.29, 0.53)):
        f.panel(FOAM if i % 2 else LIGHTS[0], x + 0.05, y - 0.115, 0.38 + i * 0.082, width, 0.024)


def canopy(f):
    # A shallow arched sheet with slim returns on each side of the stop.
    eaves = []
    for end in (6.5, 11.5):
        edge = [(end, 8.49 + i * 0.39, 2.42 + 0.26 * sin(i * pi / 6)) for i in range(7)]
        eaves.append(edge + [(x, y, z - 0.12) for x, y, z in reversed(edge)])
    join(f, TEAL, eaves[1], eaves[0])
    for sign, edge in zip((-1, 1), eaves, strict=True):
        for i in range(6):
            f.face(STEEL, [edge[-i - 1], edge[-i - 2], edge[i + 1], edge[i]][::sign])
    f.panel(LIGHTS[1], 9, 8.48, 2.34, 4.83, 0.045)


def shelter(f):
    for x in (6.79, 9.79, 11.22):
        f.box(STEEL, x, 10.54, 0, 0.10, 0.17, 2.44)
        f.box(INK, x, 10.54, 0, 0.18, 0.23, 0.14)
        f.box(STEEL, x, 9.65, 2.25, 0.09, 1.89, 0.12)
    for i in range(2):
        x = 7.54 + i * 1.5
        f.panel(MIST[i], x, 10.56, 0.21, 1.485, 1.97)
        f.panel(FOAM, x, 10.55, 1.27, 1.485, 0.035)
        f.face(
            MIST[2],
            [
                (x - 0.61, 10.54, 0.21),
                (x - 0.43, 10.54, 0.21),
                (x + 0.68, 10.54, 2.18),
                (x + 0.50, 10.54, 2.18),
            ],
        )
    f.box(INK, 8.29, 10.56, 0.18, 2.97, 0.07, 0.055)
    # Seat slats rest on two steel supports. The back is fixed to the rear rail.
    for x in (7.36, 9.08):
        f.box(STEEL, x, 10.04, 0, 0.09, 0.48, 0.43)
        f.box(STEEL, x, 10.29, 0.33, 0.09, 0.07, 0.58)
    for i in range(3):
        f.box(CEDAR, 8.22, 9.85 + i * 0.17, 0.43, 2.37, 0.145, 0.06)
    for z in (0.625, 0.80):
        f.box(CEDAR, 8.22, 10.227, z, 2.37, 0.06, 0.14)
    poster(f, 10.505, 10.47)
    canopy(f)


def newspaper(f, x, color):
    f.box(STEEL, x, 9.11, 0, 0.49, 0.4, 0.07)
    f.box(color, x, 9.11, 0.07, 0.23, 0.28, 0.43)
    f.box(color, x, 9.11, 0.5, 0.57, 0.47, 0.68)
    f.panel(INK, x, 8.862, 0.58, 0.51, 0.43)
    f.panel(WHITE, x, 8.854, 0.63, 0.38, 0.33)
    f.panel(TEAL, x - 0.075, 8.848, 0.67, 0.17, 0.17)
    f.panel(RED, x, 8.846, 0.87, 0.34, 0.045)
    for z in (0.69, 0.74, 0.79):
        f.panel(STEEL, x + 0.092, 8.846, z, 0.13, 0.017)
    f.panel(SILVER, x + 0.17, 8.858, 1.032, 0.14, 0.103)
    f.panel(INK, x + 0.17, 8.848, 1.063, 0.07, 0.023)
    f.box(STEEL, x - 0.078, 8.835, 1.048, 0.22, 0.085, 0.047)


def litter_bin(f):
    x, y = 12.54, 9.23
    cylinder(
        f,
        x,
        y,
        [
            (0, 0.29, INK),
            (0.13, 0.32, INK),
            (0.86, 0.32, TEAL),
            (0.90, 0.36, STEEL),
            (0.98, 0.29, STEEL),
            (0.98, 0.21, SILVER),
            (0.92, 0.19, INK),
        ],
    )
    for i in range(8):
        a = (i + 0.5) * pi / 4
        f.face(
            INK,
            [
                (x + 0.302 * cos(a) - u * sin(a), y + 0.302 * sin(a) + u * cos(a), z)
                for u, z in ((-0.04, 0.18), (0.04, 0.18), (0.04, 0.81), (-0.04, 0.81))
            ],
        )


def hydrant(f):
    x, y = -2.61, 8.79
    cylinder(
        f,
        x,
        y,
        [
            (0, 0.20, RED),
            (0.08, 0.20, RED),
            (0.12, 0.145, RED),
            (0.66, 0.145, RED),
            (0.69, 0.18, GOLD),
            (0.75, 0.18, GOLD),
            (0.85, 0.065, RED),
        ],
        count=6,
    )
    f.box(RED, x, y, 0.85, 0.083, 0.083, 0.065)
    for turn in (0, 1, 3):
        side = Frame(f, turn, x, y)
        caps = []
        for depth, r in ((0.09, 0.088), (0.22, 0.088), (0.257, 0.068)):
            caps.append([(r * cos(i * pi / 3), -depth, 0.49 + r * sin(i * pi / 3)) for i in range(6)])
        join(side, RED, caps[0], caps[1])
        join(side, GOLD, caps[1], caps[2])
        side.face(STEEL, caps[2])


def dress(mesh):
    """Append furniture on the north walk, facing traffic across the curb."""

    class Walk:
        def face(self, color, points):
            mesh.face(color, [(x, y, z + WALK) for x, y, z in points])

    f = Frame(Walk())
    shelter(f)
    newspaper(f, 1.53, RED)
    newspaper(f, 2.19, SEA)
    litter_bin(f)
    hydrant(f)
    for x in (16.3, 17.9, 19.5):
        cylinder(
            f,
            x,
            8.65,
            [(0, 0.082, STEEL), (0.74, 0.082, STEEL), (0.83, 0.082, GOLD), (0.94, 0.07, STEEL)],
            6,
        )
