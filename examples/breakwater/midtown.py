# SPDX-License-Identifier: MIT
"""Breakwater street buildings in metres. Front elevations face south."""

from math import cos, pi, sin

MIDTOWN = {
    "casitas": 8.8,
    "arcade": 11.2,
    "motorcourt": 12.8,
    "foundry": 18,
    "cinema": 20,
    "terraces": 26,
    "palms": 32,
    "offices": 41,
    "pearl": 48,
}

# Linear RGB shared across the district.
CHALK = (0.95, 0.86, 0.68)
SAND = (0.72, 0.59, 0.43)
LIMESTONE = (0.84, 0.71, 0.53)
OCHRE = (0.88, 0.46, 0.16)
BLUSH = (0.91, 0.48, 0.37)
TERRA = (0.70, 0.19, 0.08)
CLAY = (0.51, 0.109, 0.043)
BRICK = (0.41, 0.115, 0.061)
OXIDE = (0.24, 0.064, 0.04)
CORAL = (0.92, 0.115, 0.065)
BRASS = (0.94, 0.54, 0.12)
LEMON = (1.0, 0.80, 0.34)
TEAL = (0.028, 0.29, 0.30)
MINT = (0.28, 0.68, 0.59)
FERN = (0.099, 0.28, 0.12)
WOOD = (0.25, 0.11, 0.063)
INK = (0.019, 0.038, 0.059)
SHADE = (0.035, 0.091, 0.13)
REEF = (0.046, 0.16, 0.19)
BAY = (0.091, 0.25, 0.32)
SKY = (0.20, 0.39, 0.48)
HONEY = (0.93, 0.56, 0.26)
GRAVEL = (0.29, 0.235, 0.206)
TIN = (0.43, 0.43, 0.40)
SLATE = (0.113, 0.139, 0.161)
GLASS = (SHADE, REEF, BAY, REEF, SHADE, SKY, REEF, BAY, HONEY, SHADE, REEF)


class Frame:
    """Rotate a local elevation around a building. Positive depth runs indoors."""

    def __init__(self, mesh, turn=0, x=0, y=0):
        self.mesh = mesh
        self.a, self.b = ((1, 0), (0, 1), (-1, 0), (0, -1))[turn]
        self.x, self.y = x, y

    def face(self, color, points):
        self.mesh.face(
            color,
            [(self.x + self.a * x - self.b * y, self.y + self.b * x + self.a * y, z) for x, y, z in points],
        )

    def panel(self, color, x, y, z, w, h):
        left, right = x - w / 2, x + w / 2
        self.face(color, [(left, y, z), (right, y, z), (right, y, z + h), (left, y, z + h)])

    def pier(self, color, x, z, w, depth, h):
        """Three exposed faces of a pilaster between two cornices."""
        self.panel(color, x, -depth, z, w, h)
        for sign in (-1, 1):
            u = x + sign * w / 2
            self.face(color, [(u, -depth, z), (u, 0, z), (u, 0, z + h), (u, -depth, z + h)][::sign])

    def box(self, color, x, y, z, w, d, h):
        left, right, front, back = x - w / 2, x + w / 2, y - d / 2, y + d / 2
        corners = [(left, front), (right, front), (right, back), (left, back)]
        self.prism(color, corners, z, z + h)

    def prism(self, color, corners, bottom, top, caps=True):
        low = [(x, y, bottom) for x, y in corners]
        high = [(x, y, top) for x, y in corners]
        if caps:
            self.face(color, low[::-1])
            self.face(color, high)
        for i in range(len(low)):
            self.face(color, [low[i - 1], low[i], high[i], high[i - 1]])


def sides(mesh, w, d, x=0, y=0):
    for turn, (dx, dy) in enumerate(((0, -d / 2), (w / 2, 0), (0, d / 2), (-w / 2, 0))):
        yield Frame(mesh, turn, x + dx, y + dy), turn, (w if turn % 2 == 0 else d)


def bays(width, count):
    return [(i - (count - 1) / 2) * width / count for i in range(count)]


def glass(i, row, turn):
    return GLASS[(i * 7 + row * 3 + turn * 5 + i * row) % len(GLASS)]


def awning(f, x, z, w, color, stripes=1):
    for i, u in enumerate(bays(w, stripes)):
        left, right = x + u - w / stripes / 2, x + u + w / stripes / 2
        tint = CHALK if i % 2 else color
        f.face(tint, [(left, -1.42, z), (right, -1.42, z), (right, 0, z + 0.76), (left, 0, z + 0.76)])
        f.panel(tint, x + u, -1.42, z - 0.24, w / stripes, 0.24)
    for sign in (-1, 1):
        u = x + sign * w / 2
        f.face(color, [(u, -1.42, z), (u, 0, z), (u, 0, z + 0.76)][::sign])


def shops(f, width, count, accent, *, canvas=False):
    for i, x in enumerate(bays(width, count)):
        w = width / count - 0.42
        if f.b == 0 and f.a < 0:
            f.panel(WOOD if i == 0 else SHADE, x, -0.045, 0, w, 2.54)
            f.panel(accent, x, -0.045, 2.63, w, 0.47)
            continue
        f.panel(INK, x, -0.045, 0.13, w, 3.12)
        for j, u in enumerate(bays(w, 3)):
            f.panel((REEF, BAY, SHADE, SKY)[(i + j) % 4], x + u, -0.09, 0.24, w / 3 - 0.14, 2.24)
        f.panel(accent, x, -0.09, 2.63, w - 0.18, 0.47)
        if i == count // 2:
            f.panel(INK, x, -0.15, 0, w / 3, 2.52)
            f.panel(REEF, x, -0.19, 0.15, w / 3 - 0.24, 2.21)
            f.panel(BRASS, x, -0.23, 0.92, w / 3 - 0.17, 0.09)
        if canvas:
            awning(f, x, 3.06, w + 0.18, accent, 5 if f.b else 7)


def balcony(f, x, z, w, color):
    f.box(CHALK, x, -0.71, z - 0.16, w, 1.47, 0.21)
    f.panel(color, x, -1.4, z + 0.06, w, 0.82)
    f.panel(INK, x, -1.43, z + 0.91, w, 0.08)
    for s in (-1, 1):
        u = x + s * w / 2
        f.face(color, [(u, -1.4, z + 0.05), (u, 0, z + 0.05), (u, 0, z + 0.9), (u, -1.4, z + 0.9)][::s])
    for u in bays(w, max(2, round(w / 1.55))):
        f.panel(INK, x + u, -1.44, z + 0.04, 0.063, 0.93)


def roof(f, w, d, z, trim, x=0, y=0):
    """Gravel behind a low parapet, with rooftop condensers and paired fans."""
    f.box(GRAVEL, x, y, z, w, d, 0.15)
    for s in (-1, 1):
        f.box(trim, x, y + s * (d / 2 - 0.17), z + 0.15, w, 0.34, 0.4)
        f.box(trim, x + s * (w / 2 - 0.17), y, z + 0.15, 0.34, d - 0.68, 0.4)
        cx, cy = x + s * (w / 2 - 3.05), y + 0.19 * d
        f.box(TIN, cx, cy, z + 0.15, 3.42, 2.06, 1.12)
        f.panel(SLATE, cx, cy - 1.09, z + 0.34, 3.01, 0.65)
        for dx in (-0.79, 0.79):
            f.face(
                SLATE,
                [
                    (cx + dx + 0.62 * cos(i * pi / 4), cy + 0.62 * sin(i * pi / 4), z + 1.31)
                    for i in range(8)
                ],
            )


def arch(f, x, y, z, r, h, color):
    outline = [(x - r, y, z), (x + r, y, z)]
    outline.extend((x + r * cos(a * pi / 6), y, z + h - r + r * sin(a * pi / 6)) for a in range(7))
    f.face(color, outline)


def tile_roof(f, x, y, w, d, z, rise):
    """Tapered hipped planes, with alternating courses of clay tile."""
    for s in (-1, 1):

        def edge(t, side, sign=s):
            return x + side * (w - d * t) / 2, y + sign * d * (1 - t) / 2, z + rise * t

        for i in range(7):
            lo, hi = i / 7, (i + 1) / 7
            f.face(
                (TERRA, CLAY, TERRA)[i % 3],
                [edge(lo, -1), edge(lo, 1), edge(hi, 1), edge(hi, -1)][::-s],
            )
        f.face(
            CLAY,
            [
                (x + s * w / 2, y - d / 2, z),
                (x + s * w / 2, y + d / 2, z),
                (x + s * (w - d) / 2, y, z + rise),
            ][::s],
        )
    f.box(CLAY, x, y, z + rise - 0.1, w - d + 0.25, 0.29, 0.16)


def casitas(mesh):
    f = Frame(mesh)
    f.box(LIMESTONE, 0, 0, 0, 24, 13, 6.4)
    f.box(WOOD, 0, 0, 6.32, 25.05, 14.05, 0.24)
    tile_roof(f, 0, 0, 25.12, 14.12, 6.56, 2.04)
    for wall, turn, w in sides(mesh, 24, 13):
        count = 8 if turn % 2 == 0 else 4
        for i, u in enumerate(bays(w, count)):
            for row in range(2):
                if turn == 0 and row == 0:
                    arch(wall, u, -0.045, 0, 1.31, 3.06, CHALK)
                    arch(wall, u, -0.09, 0, 1.12, 2.86, INK)
                    wall.panel(WOOD if i in (2, 5) else REEF, u, -0.14, 0.04, 1.51, 2.09)
                    continue
                z = 0.71 + 3.13 * row
                wall.panel(CHALK, u, -0.04, z - 0.13, 1.54, 2.04)
                wall.panel(glass(i, row, turn), u, -0.09, z, 1.27, 1.78)
                wall.panel(WOOD, u, -0.15, z, 0.084, 1.78)
                if turn in (0, 2):
                    for s in (-1, 1):
                        wall.panel(TEAL, u + s * 0.97, -0.13, z, 0.4, 1.78)
                if turn == 0 and i in (1, 3, 4, 6):
                    balcony(wall, u, z - 0.36, 2.45, TEAL)
    for s in (-1, 1):
        f.box(CHALK, s * 8.5, 2, 6.1, 1.14, 1.18, 2.38)
        f.box(TERRA, s * 8.5, 2, 8.48, 1.43, 1.49, 0.32)
        f.box(CHALK, s * 6, -7.65, 0, 11.9, 2.38, 0.12)
        for u in (-3, 0, 3):
            f.box(CHALK, s * 6 + u, -8.55, 0.12, 0.31, 0.31, 2.88)
        f.box(WOOD, s * 6, -8.55, 3, 11.86, 0.32, 0.26)
        for u in bays(11.86, 11):
            f.box(WOOD, s * 6 + u, -7.75, 3.26, 0.14, 2.68, 0.15)


def arcade(mesh):
    f = Frame(mesh)
    f.box(OCHRE, 0, 0, 0, 28, 19, 8.2)
    f.box(LIMESTONE, 0, 0, 4.07, 28.64, 19.64, 0.4)
    f.box(CHALK, 0, 0, 7.87, 28.91, 19.91, 0.41)
    roof(f, 28, 19, 8.28, CHALK)
    for wall, turn, w in sides(mesh, 28, 19):
        n = 5 if turn % 2 == 0 else 3
        shops(wall, w, n, (CORAL, TEAL, WOOD, TEAL)[turn], canvas=turn != 2)
        for i, u in enumerate(bays(w, n * 2)):
            arch(wall, u, -0.06, 4.65, 1.13, 2.87, CHALK)
            arch(wall, u, -0.11, 4.78, 0.93, 2.53, glass(i, 1, turn))
            wall.panel(BRASS, u, -0.17, 6.27, 1.84, 0.09)
    f.box(LIMESTONE, 0, -6.73, 8.43, 9.2, 5.64, 1.66)
    f.box(CHALK, 0, -6.73, 10.09, 9.48, 5.91, 0.23)
    f.box(OCHRE, 0, -6.73, 10.32, 6.87, 5.53, 0.68)
    f.box(CHALK, 0, -6.73, 11, 7.17, 5.78, 0.2)
    for u in bays(8.3, 13):
        f.panel(TERRA, u, -9.62, 8.75, 0.29, 1.0)


def motorcourt(mesh):
    f = Frame(mesh)
    f.box(MINT, 0, 0, 0, 27, 15, 10.14)
    f.box(CHALK, 0, -0.98, 10.14, 28.4, 18.12, 0.52)
    roof(f, 27, 15, 10.66, TEAL)
    for wall, turn, w in sides(mesh, 27, 15):
        for row in range(3):
            z = row * 3.33
            for i, u in enumerate(bays(w, 6 if turn % 2 == 0 else 3)):
                if turn == 0:
                    wall.panel(CORAL, u - 1.33, -0.066, z, 1.04, 2.54)
                    wall.panel(BRASS, u - 0.99, -0.13, z + 1.03, 0.15, 0.15)
                wall.panel(CHALK, u + 0.64, -0.045, z + 0.54, 2.6, 2.14)
                wall.panel(glass(i, row, turn), u + 0.64, -0.11, z + 0.67, 2.37, 1.88)
                wall.panel(INK, u + 0.36, -0.15, z + 0.67, 0.08, 1.88)
            if turn == 0 and row:
                balcony(wall, 0, z, 27.22, TEAL)
    for u in bays(27, 6):
        f.box(CHALK, u + 1.95, -8.63, 0, 0.21, 0.22, 10.14)
    f.box(CORAL, -9, -9, 0, 2.08, 3.12, 12.8)
    for u in (-9.64, -9.0, -8.36):
        f.box(LEMON, u, -10.61, 0, 0.19, 0.21, 12.55)
    f.box(CHALK, 5, -10, 2.95, 9.25, 5.13, 0.4)
    for u in (1.34, 8.66):
        f.box(TEAL, u, -12, 0, 0.26, 0.26, 2.95)


def foundry(mesh):
    f = Frame(mesh)
    f.box(BRICK, 0, 0, 0, 26, 22, 15.07)
    f.box(SAND, 0, 0, 3.94, 26.5, 22.5, 0.32)
    f.box(OXIDE, 0, 0, 14.44, 26.84, 22.84, 0.4)
    f.box(SAND, 0, 0, 14.84, 27.05, 23.05, 0.31)
    for wall, turn, w in sides(mesh, 26, 22):
        n = 6 if turn % 2 == 0 else 5
        shops(wall, w, n, TEAL, canvas=turn == 0)
        for i, u in enumerate(bays(w, n)):
            wall.pier(OXIDE, u - w / n / 2 + 0.25, 4.26, 0.45, 0.3, 10.18)
            for row in range(3):
                z = 4.75 + 3.19 * row
                wall.panel(glass(i, row, turn), u, -0.06, z, 2.91, 2.34)
                for s in (-1, 1):
                    wall.panel(INK, u + s * 0.47, -0.12, z, 0.1, 2.34)
                wall.panel(INK, u, -0.13, z + 1.51, 2.91, 0.095)
                wall.panel(SAND, u, -0.09, z - 0.2, 3.18, 0.2)
    for u in bays(26, 4):
        left, right = u - 3.25, u + 3.25
        for s in (-1, 1):
            f.face(BRICK, [(left, 11 * s, 15.15), (right, 11 * s, 15.15), (right, 11 * s, 18)][::-s])
        f.face(SLATE, [(left, -11, 15.15), (right, -11, 18), (right, 11, 18), (left, 11, 15.15)])
        for i, y in enumerate(bays(22, 7)):
            f.face(
                (BAY, SKY)[i % 2],
                [
                    (right, y - 11 / 7, 15.15),
                    (right, y + 11 / 7, 15.15),
                    (right, y + 11 / 7, 18),
                    (right, y - 11 / 7, 18),
                ],
            )


def cinema(mesh):
    f = Frame(mesh)
    f.box(BLUSH, 0, 0, 0, 26, 25, 11)
    f.box(CHALK, 0, 0, 9.71, 26.9, 25.9, 0.59)
    roof(f, 26, 25, 11, CHALK)
    for wall, turn, w in sides(mesh, 26, 25):
        if turn == 0:
            shops(wall, w, 5, BRASS)
        else:
            for u in bays(w, 5):
                wall.pier(TERRA, u, 0, 0.47, 0.295, 9.71)
                wall.panel(INK, u + 1.19, -0.07, 0, 1.33, 2.44)
                for i in range(3):
                    wall.panel(LEMON, u + 1.16, -0.09, 6 + i * 0.44, 1.32, 0.16)
        wall.panel(TEAL, 0, -0.07, 8.46, w, 0.42)
        wall.panel(CORAL, 0, -0.08, 9.08, w, 0.21)
    # A fan of stepped fins over a wraparound, bulb-edged marquee.
    for i in range(-3, 4):
        x = i * 1.9
        z = 20 - 2.19 * abs(i)
        y = -10.5 + 0.34 * abs(i)
        f.box(CHALK, x, y, 4.6, 1.9, 6.25, z - 4.6)
        f.panel(TEAL, x, y - 3.18, 5.23, 1.4, z - 5.96)
        f.box(BRASS, x, y - 3.24, 5.26, 0.32, 0.28, z - 5.49)
    for z, w, d, h, c in (
        (3.13, 20, 4.1, 0.32, TEAL),
        (3.45, 19.4, 3.7, 1.13, LEMON),
        (4.58, 20.5, 4.23, 0.27, CORAL),
    ):
        f.box(c, 0, -13.14, z, w, d, h)
    for u in bays(19.4, 32):
        f.panel(BRASS, u, -15.04, 3.45, 0.09, 1.13)
        f.panel(LEMON, u, -15.24, 3.19, 0.16, 0.16)
    for s in (-1, 1):
        f.box(TEAL, s * 8.66, -13.53, 0, 0.44, 0.44, 3.13)
        f.box(BRASS, s * 8.66, -13.53, 2.65, 0.76, 0.76, 0.48)


def terraces(mesh):
    f = Frame(mesh)
    f.box(SAND, 0, 0, 0, 28, 23, 4.4)
    for wall, turn, w in sides(mesh, 28, 23):
        shops(wall, w, 5, WOOD, canvas=turn == 0)
    for row in range(6):
        z = 4.4 + 3.3 * row
        w, d = 27 - row * 2.14, 22 - row * 1.47
        f.box(CHALK, 0, 0, z - 0.17, w + 3.2, d + 3.2, 0.38)
        f.box(WOOD if row % 2 else SAND, 0, 0, z + 0.21, w, d, 3.09)
        for wall, turn, length in sides(mesh, w, d):
            n = 4 if turn % 2 == 0 else 3
            wall.panel(INK, 0, -0.05, z + 0.26, length - 0.12, 2.57)
            for i, u in enumerate(bays(length, n)):
                wall.panel(glass(i, row, turn), u, -0.11, z + 0.32, length / n - 0.29, 2.46)
            wall.panel(TEAL, 0, -1.51, z + 0.21, length + 3.02, 0.82)
            wall.panel(INK, 0, -1.51, z + 1.08, length + 3.02, 0.082)
            for u in bays(length, n):
                wall.panel(CHALK, u, -1.56, z + 0.21, 0.12, 0.93)
            if turn == 0:
                u = (-1) ** row * w * 0.35
                wall.box(TERRA, u, -0.84, z + 0.21, 3.4, 1, 0.44)
                wall.box(FERN, u, -0.84, z + 0.65, 3.6, 1.04, 0.68)
    f.box(CHALK, 0, 0, 24.03, 18.04, 16.84, 0.43)
    roof(f, 17.66, 16.52, 24.46, SAND)
    f.box(WOOD, 0, 2, 24.61, 6.1, 4.2, 1.39)
    for u in bays(12, 9):
        f.box(WOOD, u, -4.31, 25.82, 0.29, 5.51, 0.18)
    for u in (-5.24, 5.24):
        f.box(WOOD, u, -4.31 + u / 2.5, 24.61, 0.23, 0.26, 1.03)
        f.box(WOOD, 0, -4.31 + u / 2.5, 25.64, 11.8, 0.19, 0.18)


def palms(mesh):
    f = Frame(mesh)
    f.box(LIMESTONE, 0, 0, 0, 27, 21, 4.52)
    f.box(CHALK, 0, 0, 4.52, 28.3, 22.3, 0.44)
    for wall, turn, width in sides(mesh, 27, 21):
        shops(wall, width, 5 if turn % 2 == 0 else 4, TERRA, canvas=turn % 2 == 1)
    for z, w, d, rows in ((4.96, 25, 19, 5), (20.96, 20, 16, 2), (27.36, 14, 12, 1)):
        h = rows * 3.2
        f.box(BLUSH, 0, 0, z, w, d, h - 0.51)
        f.box(CHALK, 0, 0, z + h - 0.51, w + 0.87, d + 0.87, 0.51)
        for wall, turn, length in sides(mesh, w, d):
            n = round(length / 3.4)
            for i, u in enumerate(bays(length, n)):
                wall.panel(TERRA, u, -0.06, z, 2.41, h - 0.51)
                for row in range(rows):
                    wall.panel(glass(i, row, turn), u, -0.12, z + 0.39 + 3.2 * row, 1.92, 2.17)
                if i % 2 == 0:
                    wall.pier(LIMESTONE, u - length / n / 2 + 0.17, z, 0.32, 0.37, h - 0.51)
    roof(f, 14, 12, 30.56, CHALK)
    f.box(TEAL, 0, 0, 30.71, 4.12, 5.7, 1.29)
    f.box(CHALK, 0, -9.28, 4.96, 7.04, 3.02, 19.7)
    f.panel(TEAL, 0, -10.86, 4.96, 6.46, 19.02)
    for u in bays(6.24, 5):
        f.box(BRASS, u, -10.9, 4.96, 0.26, 0.48, 19.51 - abs(u) * 0.48)
    f.box(TEAL, 0, -12.31, 3.72, 9.62, 4.9, 0.47)
    f.box(BRASS, 0, -12.31, 4.19, 9.87, 5.13, 0.18)
    for s in (-1, 1):
        f.box(SAND, s * 4.2, -14.25, 0, 0.5, 0.5, 3.72)


def offices(mesh):
    f = Frame(mesh)
    f.box(INK, 0, 0, 0, 23, 18, 5.13)
    for wall, _turn, w in sides(mesh, 23, 18):
        shops(wall, w, 4, BAY)
        for u in bays(w + 4, 6):
            wall.box(SAND, u, -1.62, 0, 0.68, 0.73, 5.13)
    f.box(REEF, 0, 0, 5.6, 27, 22, 33.13)
    for wall, turn, w in sides(mesh, 27, 22):
        for row in range(10):
            z = 5.13 + row * 3.36
            wall.panel(SLATE, 0, -0.05, z, w, 0.86)
            for i, u in enumerate(bays(w, 6)):
                tint = (REEF, BAY, SKY, BAY, SHADE, BAY)[(i * 7 + turn + row // 3) % 6]
                wall.panel(tint, u, -0.08, z + 0.92, w / 6 - 0.13, 2.3)
        for u in bays(w, 4):
            wall.pier(LIMESTONE, u, 5.13, 0.31, 0.56, 33.6)
    for z in (5.13, 21.93, 38.73):
        f.box(CHALK, 0, 0, z, 28.73, 23.73, 0.47)
    roof(f, 27, 22, 39.2, SAND)
    f.box(TIN, -3, -2, 39.35, 13.3, 7.4, 1.65)
    for u in bays(12, 11):
        f.panel(SLATE, u - 3, -5.74, 39.62, 0.61, 1.09)


def pearl(mesh):
    f = Frame(mesh)
    f.box(SAND, 0, 0, 0, 26, 23, 4.47)
    for wall, turn, w in sides(mesh, 26, 23):
        shops(wall, w, 5, TEAL, canvas=turn == 0)
    f.box(CHALK, 0, 0, 4.47, 27.41, 24.41, 0.54)
    # Rounded glass ends, separated by continuous concrete piers.
    outline = [
        (s * 6.9 + 8.7 * cos(i * pi / 6), 8.7 * sin(i * pi / 6))
        for s, start in ((1, -3), (-1, 3))
        for i in range(start, start + 7)
    ]
    outline = [(x * 0.94, y) for x, y in outline]
    f.face(CHALK, [(x, y, 5.01) for x, y in outline[::-1]])
    for row in range(12):
        z = 5.01 + row * 3.3
        for i, (x, y) in enumerate(outline):
            a, b = outline[i - 1]
            tint = (REEF, BAY, REEF, SHADE, REEF, SKY, BAY)[(i + row // 5) % 7]
            f.face(tint, [(a, b, z), (x, y, z), (x, y, z + 2.75), (a, b, z + 2.75)])
        f.prism(CHALK, outline, z + 2.75, z + 3.3, caps=row == 11)
    f.box(LIMESTONE, 0, 0, 4.99, 10.4, 19.58, 40.93)
    for s in (-1, 1):
        wall = Frame(mesh, 0 if s == -1 else 2, 0, s * 9.79)
        wall.panel(TEAL, 0, -0.07, 5.01, 9.13, 39.6)
        for u in bays(9.14, 6):
            wall.box(CHALK, u, -0.32, 5.01, 0.28, 0.64, 40.91)
        for i in range(12):
            wall.panel(INK, 0, -0.12, 5.01 + 3.3 * i, 9.13, 0.43)
    f.box(TEAL, 0, 0, 45.92, 8.78, 13.37, 1.67)
    f.box(CHALK, 0, 0, 47.59, 9.11, 13.71, 0.28)
    f.box(GRAVEL, 0, 0, 47.87, 8.41, 12.87, 0.13)


def make(name, mesh):
    """Append one building, with its ground storey centred at the origin."""
    builders = {
        "casitas": casitas,
        "arcade": arcade,
        "motorcourt": motorcourt,
        "foundry": foundry,
        "cinema": cinema,
        "terraces": terraces,
        "palms": palms,
        "offices": offices,
        "pearl": pearl,
    }
    builders[name](mesh)
