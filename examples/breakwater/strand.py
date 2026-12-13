# SPDX-License-Identifier: MIT
"""Breakwater's southern strand. Sink timber feet below the local sand level."""

from math import cos, sin, tau

from midtown import BAY, CHALK, CORAL, INK, MINT, SKY, TEAL, WOOD, Frame, sides

CANVAS = (0.99, 0.93, 0.81)
LACQUER = (0.81, 0.052, 0.024)
OAK = (0.48, 0.265, 0.132)
GOLD = (1.0, 0.60, 0.039)


def beam(f, color, x, width, y0, z0, y1, z1, depth):
    """Timber cut square at both ends in plan."""
    left, right = x - width / 2, x + width / 2
    top = [(left, y0, z0), (right, y0, z0), (right, y1, z1), (left, y1, z1)]
    base = [(u, v, z - depth) for u, v, z in top]
    f.face(color, top)
    f.face(color, base[::-1])
    for i in range(4):
        f.face(color, [base[i - 1], base[i], top[i], top[i - 1]])


def board(f):
    # A longboard leans against the edge of the lower deck.
    previous = None
    for z, width in (
        (-0.08, 0.14),
        (0.13, 0.25),
        (1.42, 0.31),
        (2.18, 0.25),
        (2.47, 0.13),
        (2.53, 0.055),
    ):
        x, y = -1.93 + 0.14 * z, -2.69 + 0.17 * z
        row = [(x + width * u, y, z) for u in (-1, -0.27, 0.27, 1)]
        if previous:
            for i, color in enumerate((GOLD, CANVAS, GOLD)):
                f.face(color, [previous[i], previous[i + 1], row[i + 1], row[i]])
        previous = row


def rescue(mesh):
    f = Frame(mesh)
    for x in (-2.52, 0, 2.52):
        for y in (-1.91, 1.91):
            f.box(OAK, x, y, -0.38, 0.24, 0.24, 1.98)
        beam(f, WOOD, x, 0.13, -1.94, 0.53, 1.94, 1.60, 0.17)
    f.box(OAK, 0, 0, 1.6, 5.86, 4.6, 0.2)
    f.box(CHALK, 0, 0, 1.8, 5.94, 4.67, 0.07)
    # A broad red stair descends toward the water.
    for i in range(10):
        f.box(CORAL, 1.46, -5.2 + 0.3 * i, 0.09 + 0.171 * i, 1.48, 0.32, 0.07)
    for x in (0.79, 2.13):
        beam(f, WOOD, x, 0.13, -5.4, 0.08, -2.27, 1.81, 0.19)
        beam(f, CHALK, x, 0.1, -5.37, 1.14, -2.14, 2.85, 0.11)
        f.box(CHALK, x, -5.23, -0.27, 0.1, 0.1, 1.45)
    for wall, turn, w in sides(mesh, 5.64, 4.32):
        for u in (-w / 2, 0):
            wall.box(CHALK, u, 0, 1.87, 0.1, 0.1, 0.91)
        if turn == 0:
            for u in (0.79, 2.13):
                wall.box(CHALK, u, 0, 1.87, 0.1, 0.1, 0.91)
        for left, right in ((-2.82, 0.79), (2.13, 2.82)) if turn == 0 else ((-w / 2, w / 2),):
            for z in (2.27, 2.76):
                wall.box(CHALK, (left + right) / 2, 0, z, right - left, 0.13, 0.09)
    f.box(MINT, 0, 0.61, 1.87, 4.16, 2.55, 2.36)
    for wall, turn, w in sides(mesh, 4.16, 2.55, 0, 0.61):
        wall.panel(TEAL, 0, -0.018, 2.08, w, 0.18)
        wall.panel(CHALK, 0, -0.024, 2.77, w, 1.3)
        wall.panel(INK, 0, -0.04, 2.86, w - 0.19, 1.1)
        n = 3 if turn % 2 == 0 else 2
        span = (w - 0.23) / n
        for i in range(n):
            x = (i - (n - 1) / 2) * span
            wall.panel((BAY, SKY, BAY)[i], x, -0.065, 2.92, span - 0.065, 0.98)
        if turn == 0:
            wall.panel(TEAL, 1.28, -0.1, 1.87, 1.09, 2.19)
            wall.panel(SKY, 1.28, -0.12, 2.94, 0.89, 0.91)
            wall.panel(GOLD, 0.94, -0.135, 2.72, 0.10, 0.07)
    beam(f, TEAL, 0, 4.31, -0.77, 4.51, 1.96, 4.31, 0.30)
    beam(f, LACQUER, 0, 5.01, -1.38, 4.64, 2.19, 4.39, 0.14)
    beam(f, CANVAS, -1.49, 0.41, -1.38, 4.65, 2.19, 4.4, 0.022)
    for x in (-1.88, 1.88):
        f.box(CHALK, x, -1.17, 1.87, 0.103, 0.103, 2.65)
    f.box(CHALK, -2.68, -1.94, 1.87, 0.076, 0.076, 4.71)
    f.face(LACQUER, [(-2.68, -1.94, 5.55), (-1.01, -2.25, 6.16), (-2.68, -1.94, 6.48)])
    board(f)


def lounger(f, x, color):
    beam(f, CANVAS, x, 0.71, -1.95, 0.37, -0.64, 0.37, 0.085)
    beam(f, CANVAS, x, 0.71, -0.64, 0.37, 0.04, 0.91, 0.085)
    for y in (-1.66, -0.67):
        f.box(OAK, x, y, -0.24, 0.62, 0.072, 0.53)
    for y, z, v, h in ((-1.83, 0.38, -0.64, 0.38), (-0.64, 0.38, -0.10, 0.81)):
        f.face(color, [(x - 0.24, y, z), (x + 0.24, y, z), (x + 0.24, v, h), (x - 0.24, v, h)])


def parasols(mesh):
    for x, y, angle, accent in (
        (-5.58, 1.34, 0.32, CORAL),
        (-1.21, 2.97, 0.14, TEAL),
        (3.92, 2.46, -0.21, CORAL),
        (-3.01, -2.38, -0.14, TEAL),
        (2.22, -2.0, 0.27, CORAL),
    ):
        f = Frame(mesh, x=x, y=y)
        f.a, f.b = cos(angle), sin(angle)
        f.box(OAK, 0, 0, -0.38, 0.074, 0.074, 2.98)
        f.box(CANVAS, 0, 0, 2.60, 0.13, 0.13, 0.09)
        for i in range(12):
            color = CANVAS if i % 2 else accent
            a, b = i * tau / 12, (i + 1) * tau / 12
            outer = [(1.75 * cos(t), 1.75 * sin(t), 1.97) for t in (a, b)]
            knee = [(0.78 * cos(t), 0.78 * sin(t), 2.41) for t in (a, b)]
            f.face(color, [*outer, *reversed(knee)])
            f.face(color, [*knee, (0, 0, 2.63)])
            hem = [(u, v, z - 0.12) for u, v, z in outer]
            f.face(color, [*hem, *reversed(outer)])
            f.face(color, [hem[0], (1.69 * cos((a + b) / 2), 1.69 * sin((a + b) / 2), 1.75), hem[1]])
        lounger(f, -0.68, accent)
        lounger(f, 0.68, TEAL if accent == CORAL else MINT)


def make(name, mesh):
    {"rescue": rescue, "parasols": parasols}[name](mesh)
