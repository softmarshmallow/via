"""South-facing stucco houses, chapel and campanile. Coordinates in metres."""

from math import acos, cos, pi, sin

LIME = (0.94, 0.81, 0.58)
STONE = (0.58, 0.44, 0.29)
CLAY = (0.66, 0.128, 0.046)
COPPER = (0.057, 0.30, 0.28)
GOLD = (1.0, 0.55, 0.069)
WOOD = (0.23, 0.078, 0.036)
INK = (0.023, 0.043, 0.067)
GLASS = (0.035, 0.115, 0.16)
# Plaster, shutters, storeys, direction of ridge, roof rise.
HOUSES = {
    "ochre": ((0.90, 0.46, 0.094), (0.028, 0.24, 0.19), 3, 1, 1.52),
    "rose": ((0.88, 0.29, 0.20), (0.065, 0.28, 0.31), 2, 0, 1.36),
    "cream": ((0.98, 0.80, 0.49), (0.055, 0.18, 0.31), 3, 0, 1.08),
    "teal": ((0.235, 0.56, 0.49), (0.028, 0.16, 0.17), 2, 1, 1.78),
}


def tint(color, value):
    return tuple(min(1, c * value) for c in color)


def circle(x, z, r, count=24, phase=0):
    return [
        (x + r * cos(phase + i * 2 * pi / count), z + r * sin(phase + i * 2 * pi / count))
        for i in range(count)
    ]


class Facade:
    """Local x runs right along the facade. Negative y projects outward."""

    def __init__(self, mesh, turn=0):
        self.mesh = mesh
        self.a, self.b = ((1, 0), (0, 1), (-1, 0), (0, -1))[turn]

    def face(self, color, points):
        a, b = self.a, self.b
        self.mesh.face(color, [(a * x - b * y, b * x + a * y, z) for x, y, z in points])

    def panel(self, color, y, outline, depth=0):
        front = [(x, y, z) for x, z in outline]
        self.face(color, front)
        if depth:
            back = [(x, y + depth, z) for x, z in outline]
            self.face(color, reversed(back))
            for i in range(len(front)):
                self.face(color, [front[i - 1], back[i - 1], back[i], front[i]])

    def box(self, color, x, y, z, width, depth, height):
        """Centre in plan, bottom at z."""
        left, right, t = x - width / 2, x + width / 2, z + height
        self.panel(color, y - depth / 2, [(left, z), (right, z), (right, t), (left, t)], depth)

    def lathe(self, color, x, y, profile, count=12):
        rings = [
            [(u, v, z) for u, v in circle(x, y, r, count, pi / 4 if count == 4 else 0)] for z, r in profile
        ]
        self.face(color, reversed(rings[0]))
        for low, high in zip(rings, rings[1:]):
            for i in range(count):
                self.face(color, [low[i - 1], low[i], high[i], high[i - 1]])
        self.face(color, rings[-1])

    def arch(self, x, y, base, spring, radius, *, pointed=False, fill=GLASS):
        """Two circular arcs. Leave the span open for the belfry."""
        offset = radius * (0.55 if pointed else 0)
        phi = acos(offset / (radius + offset))

        def arc(sign, thickness):
            r = radius + offset + thickness
            return [
                (x + sign * (r * cos(phi * i / 8) - offset), spring + r * sin(phi * i / 8))
                for i in range(9)
            ]

        if fill:
            outline = [(x - radius, base), (x + radius, base), *arc(1, 0), *arc(-1, 0)[-2::-1]]
            self.panel(fill, y + 0.038, outline, 0.13)
        for sign in (-1, 1):
            self.box(LIME, x + sign * (radius + 0.08), y + 0.1, base, 0.16, 0.22, spring - base)
            self.box(LIME, x + sign * (radius + 0.08), y + 0.08, spring - 0.09, 0.25, 0.3, 0.13)
            inside, outside = arc(sign, 0), arc(sign, 0.16)
            for i in range(8):
                stone = [inside[i], outside[i], outside[i + 1], inside[i + 1]]
                self.panel(LIME if i % 3 else tint(LIME, 0.87), y, stone[::sign], 0.2)
                if not fill:
                    left, right = sorted((inside[i], inside[i + 1]))
                    self.panel(STONE, y + 0.09, [left, right, (right[0], 15.96), (left[0], 15.96)], 0.39)
        self.box(LIME, x, y + 0.09, arc(1, 0)[-1][1] - 0.05, 0.25, 0.28, 0.28)

    def roof(self, width, depth, base, rise, plaster, clay):
        """Gable runs north. Colour broken into short runs of fired tile."""
        w, d = width / 2, depth / 2
        self.panel(plaster, -d, [(-w, base), (w, base), (0, base + rise)], depth)
        e = w + 0.29
        for side in (-1, 1):

            def point(u, v, lift=0):
                return (side * e * u, v * (d + 0.29), base + rise * (1 - e * u / w) + lift)

            lip = [
                (point(u, 0, lift)[0], point(u, 0, lift)[2])
                for u, lift in ((0, -0.12), (1, -0.12), (1, 0.1), (0, 0.1))
            ]
            self.panel(tint(clay, 0.69), -d - 0.28, lip[::side], depth + 0.56)
            rows, cols = round(e / 0.38), round(depth / 0.78)
            for i in range(rows):
                for j in range(cols):
                    lift = 0.115 + 0.015 * ((i + j) % 2)
                    tile = [
                        point((i + a) / rows, 2 * (j + b) / cols - 1, lift + a * 0.035)
                        for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))
                    ]
                    shade = 0.85 + 0.055 * ((i * 7 + j * 11 + i * j) % 7)
                    self.face(tint(clay, shade), tile[::side])
        self.box(tint(clay, 1.23), 0, 0, base + rise + 0.08, 0.24, depth + 0.63, 0.15)


def window(f, x, y, z, paint, shutters=True):
    f.box(LIME, x, y, z, 0.94, 0.14, 1.43)
    f.box(GLASS, x, y - 0.081, z + 0.09, 0.79, 0.044, 1.26)
    f.box(INK, x, y - 0.11, z + 0.09, 0.066, 0.045, 1.26)
    f.box(LIME, x, y - 0.114, z + 0.85, 0.79, 0.048, 0.063)
    f.box(LIME, x, y - 0.066, z - 0.09, 1.09, 0.33, 0.13)
    if shutters:
        for sign in (-1, 1):
            sx = x + sign * 0.682
            f.box(paint, sx, y - 0.039, z + 0.03, 0.35, 0.1, 1.37)
            for h in (0.18, 0.71, 1.18):
                f.box(tint(paint, 1.42), sx, y - 0.1, z + h, 0.33, 0.04, 0.074)


def balcony(f, x, y, z):
    f.box(STONE, x, y - 0.27, z - 0.13, 2, 0.63, 0.17)
    f.box(INK, x, y - 0.53, z + 0.64, 1.9, 0.075, 0.075)
    for i in range(9):
        f.box(INK, x - 0.9 + i * 0.225, y - 0.53, z, 0.042, 0.045, 0.66)
    for sign in (-1, 1):
        f.box(INK, x + sign * 0.9, y - 0.28, z + 0.64, 0.06, 0.5, 0.075)
    f.box(CLAY, x, y - 0.46, z + 0.53, 1.32, 0.23, 0.23)
    for i in range(7):
        u, v = x - 0.6 + i * 0.2, z + 0.72 + 0.055 * (i % 3)
        f.lathe((0.105, 0.34, 0.055), u, y - 0.43, [(v - 0.06, 0.16), (v + 0.09, 0.11)], 5)
        f.lathe((0.93, 0.043, 0.13), u, y - 0.48, [(v + 0.03, 0.1), (v + 0.16, 0.066)], 5)


def house(mesh, name):
    plaster, paint, floors, ridge, rise = HOUSES[name]
    top = floors * 2.78 + 0.12
    f = Facade(mesh)
    f.box(STONE, 0, 0, -0.5, 5.71, 3.9, 0.98)
    f.box(plaster, 0, 0, 0.45, 5.56, 3.76, top - 0.45)
    f.box(LIME, 0, 0, top - 0.22, 5.8, 4.01, 0.18)
    f.box(tint(LIME, 0.85), 0, 0, 2.74, 5.64, 3.86, 0.12)
    clay = tint(CLAY, 0.79 + 0.14 * list(HOUSES).index(name))
    w, d = (5.56, 3.76) if ridge else (3.76, 5.56)
    Facade(mesh, 1 - ridge).roof(w, d, top, rise, plaster, clay)
    chimney_x = 1.65 if floors == 3 else -1.82
    for dz, size, height, color in (
        (-1.4, 0.57, 1.93, plaster),
        (0.51, 0.73, 0.13, LIME),
        (0.64, 0.48, 0.17, WOOD),
        (0.8, 0.76, 0.14, clay),
    ):
        f.box(color, chimney_x, 0.87, top + rise + dz, size, size, height)
    if name == "cream":
        # Whitewashed roof dormer with a louvred gable.
        f.box(plaster, -0.81, -0.88, top + 0.25, 1.48, 1.35, 0.99)
        roofline = [(-1.7, top + 1.21), (0.08, top + 1.21), (-0.81, top + 1.68)]
        f.panel(clay, -1.68, roofline, 1.67)
        f.box(INK, -0.81, -1.56, top + 0.52, 0.86, 0.12, 0.57)
        for dz in (0.56, 0.72, 0.88):
            f.box(paint, -0.81, -1.63, top + dz, 0.84, 0.04, 0.086)
    for turn in range(4):
        f = Facade(mesh, turn)
        y = -2.78 if turn % 2 else -1.88
        stations = (-0.86, 0.86) if turn % 2 else (-1.8, 0, 1.8)
        if (turn + ridge) % 2:
            f.panel(LIME, y - 0.08, circle(0, top + rise * 0.39, 0.35), 0.13)
            f.panel(paint, y - 0.1, circle(0, top + rise * 0.39, 0.25), 0.1)
        for row in range(floors):
            for i, x in enumerate(stations):
                if turn == 0 and row == 0 and x == 0:
                    f.arch(0, y - 0.16, 0, 1.68, 0.57, fill=WOOD)
                    f.box(paint, 0, y - 0.124, 0.03, 0.98, 0.06, 1.63)
                elif turn != 2 or (i + row) % 2 == 0:
                    z = row * 2.78 + 0.79
                    closed = (i + row * 2 + turn + floors + ridge) % 7 == 0
                    window(f, x, y, z, paint, not closed and (turn == 0 or (i + row) % 2 == 0))
                    if closed:
                        for sign in (-1, 1):
                            f.box(paint, x + sign * 0.21, y - 0.15, z + 0.03, 0.4, 0.08, 1.37)
                        for h in (0.17, 1.12):
                            f.box(tint(paint, 1.45), x, y - 0.2, z + h, 0.83, 0.05, 0.11)
        if turn == 0:
            balcony(f, 0 if ridge else 1.8, y, (floors - 1) * 2.78 + 0.65)
            if name in ("rose", "ochre"):
                for i in range(9):
                    left, right = -1.17 + i * 0.26, -0.91 + i * 0.26
                    color = LIME if i % 2 else (paint if ridge else CLAY)
                    f.face(
                        color,
                        [
                            (left, y - 0.61, 2.31),
                            (right, y - 0.61, 2.31),
                            (right, y, 2.71),
                            (left, y, 2.71),
                        ],
                    )
                    f.box(color, (left + right) / 2, y - 0.59, 2.14, 0.26, 0.04, 0.17)


def clock(f):
    z = 10.14
    for r, y, color in ((1.47, -2.15, LIME), (1.34, -2.2, INK), (1.23, -2.25, GOLD), (1.16, -2.27, LIME)):
        f.panel(color, y, circle(0, z, r, 32), 0.16)
    for i in range(12):
        a = i * pi / 6
        f.panel(
            INK,
            -2.31,
            [
                (r * cos(a) - u * sin(a), z + r * sin(a) + u * cos(a))
                for r, u in ((0.88, -0.045), (1.11, -0.045), (1.11, 0.045), (0.88, 0.045))
            ],
        )
    for a, length in ((pi / 6, 0.95), (pi * 0.81, 0.72)):
        f.panel(
            INK,
            -2.34,
            [
                (r * cos(a) - u * sin(a), z + r * sin(a) + u * cos(a))
                for r, u in ((-0.18, -0.07), (length, 0), (-0.18, 0.07))
            ],
        )
    f.panel(GOLD, -2.36, circle(0, z, 0.116, 10))


def tower(mesh):
    f = Facade(mesh)
    brick = (0.77, 0.242, 0.089)
    f.box(brick, 0, 0, 0, 4.1, 4.1, 12.16)
    # Plinth, clock course, gallery sill and cornice.
    for z, w, h, color in (
        (-0.5, 4.79, 1.39, STONE),
        (0.89, 4.96, 0.22, LIME),
        (3.95, 4.46, 0.21, LIME),
        (8.02, 4.56, 0.27, LIME),
        (11.9, 4.53, 0.29, STONE),
        (12.15, 4.96, 0.33, LIME),
        (15.93, 4.44, 0.32, LIME),
        (16.22, 4.68, 0.3, brick),
        (16.51, 4.97, 0.29, LIME),
    ):
        f.box(color, 0, 0, z, w, w, h)
    for turn in range(4):
        wall = Facade(mesh, turn)
        wall.box(LIME, -1.96, -1.96, 1.07, 0.36, 0.36, 10.89)
        wall.arch(0, -2.18, 1.42, 2.49, 0.71, fill=WOOD if not turn else INK)
        wall.arch(0, -2.17, 5.18, 6.72, 0.36, pointed=True, fill=INK)
        clock(wall)
        wall.box(LIME, -1.83, -1.83, 12.48, 0.66, 0.66, 3.46)
        wall.box(LIME, 0, -1.93, 12.48, 0.42, 0.44, 2.23)
        for side in (-1, 1):
            wall.arch(side * 0.85, -2.22, 12.48, 14.68, 0.67, pointed=True, fill=None)
        for i in range(-4, 5):
            wall.box(LIME, i * 0.46, -2.2, 16.26, 0.21, 0.29, 0.27)
        wall.lathe(LIME, -2, -2, [(16.8, 0.23), (17.12, 0.23), (17.88, 0.02)], 6)
    f.lathe(
        GOLD,
        0,
        0,
        [(13.17, 0.91), (13.26, 0.91), (13.51, 0.64), (14.36, 0.47), (14.62, 0.16), (15.95, 0.13)],
    )
    f.lathe(WOOD, 0, 0, [(12.9, 0.14), (13.02, 0.2), (13.32, 0.1)])
    # Flared square copper spire with a gilded finial and swallowtail vane.
    f.lathe(COPPER, 0, 0, [(16.79, 3.47), (17.35, 2.66), (21.12, 0.21)], 4)
    f.lathe(GOLD, 0, 0, [(21.06, 0.16), (21.28, 0.34), (21.55, 0.07), (22.65, 0.06)])
    f.box(GOLD, 0, 0, 21.89, 2.12, 0.086, 0.09)
    f.panel(GOLD, -0.06, [(-1.46, 21.94), (-0.87, 21.67), (-0.87, 22.21)], 0.12)
    for dz in (0.32, -0.32):
        points = [(0.64, 21.94), (1.16, 21.94), (1.41, 21.94 + dz), (0.83, 21.94 + dz)]
        f.panel(GOLD, -0.05, points if dz > 0 else points[::-1], 0.1)


def church(mesh):
    plaster = (0.94, 0.54, 0.29)
    f = Facade(mesh)
    f.box(STONE, 0, 0, -0.5, 8.48, 12.57, 1.06)
    f.box(plaster, 0, 0, 0.55, 8.18, 12.12, 6.47)
    f.box(LIME, 0, 0, 6.71, 8.56, 12.54, 0.28)
    f.roof(8.18, 12.12, 7.02, 2.23, plaster, tint(CLAY, 0.88))
    for turn in (1, 3):
        wall = Facade(mesh, turn)
        for i in range(-2, 3):
            wall.arch(2.3 * i, -4.28, 2.16, 4.95, 0.56, pointed=True)
            wall.box(GOLD, 2.3 * i, -4.26, 2.16, 0.086, 0.11, 3.38)
        for i in range(6):
            wall.box(LIME, 2.3 * (i - 2.5), -4.13, 0.43, 0.31, 0.39, 6.24)
    for turn in (0, 2):
        wall = Facade(mesh, turn)
        for x in (-3.81, -1.96, 1.96, 3.81):
            wall.box(LIME, x, -6.14, 0.4, 0.37, 0.32, 6.3)
            for z in (0.41, 3.91, 6.37):
                wall.box(LIME, x, -6.2, z, 0.62, 0.42, 0.29)
        for side in (-1, 1):
            wall.arch(2.91 * side, -6.24, 1.65, 3.1, 0.39, pointed=True)
            band = [(0, 8.98), (4.25, 6.66), (4.25, 7.0), (0, 9.32)]
            wall.panel(LIME, -6.42, [(side * x, z) for x, z in band[::side]], 0.29)
        wall.arch(0, -6.33, 0, 2.32, 1.34, fill=WOOD)
        wall.box(INK, 0, -6.32, 0, 0.08, 0.04, 3.6)
        for side in (-1, 1):
            wall.box(tint(WOOD, 1.51), 0.68 * side, -6.32, 0.24, 1.03, 0.07, 2.18)
        for r, y, color in (
            (1.25, -6.26, LIME),
            (1.06, -6.32, STONE),
            (0.94, -6.37, GLASS),
            (0.24, -6.43, GOLD),
        ):
            wall.panel(color, y, circle(0, 5.32, r), 0.22)
        for i in range(12):
            a = i * pi / 6
            wall.panel(
                LIME,
                -6.41,
                [
                    (0, 5.32),
                    (0.95 * cos(a - 0.059), 5.32 + 0.95 * sin(a - 0.059)),
                    (0.95 * cos(a + 0.059), 5.32 + 0.95 * sin(a + 0.059)),
                ],
            )
    f.box(GOLD, 0, -5.87, 9.25, 0.15, 0.16, 1.21)
    f.box(GOLD, 0, -5.87, 9.96, 0.87, 0.19, 0.15)


def make(name, mesh):
    if name == "bell":
        tower(mesh)
    elif name == "church":
        church(mesh)
    else:
        house(mesh, name)
