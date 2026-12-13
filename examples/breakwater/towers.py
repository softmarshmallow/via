"""Breakwater's skyline. Plans run counterclockwise in metres, with Z up."""

from math import cos, hypot, pi, sin
from random import Random

TOWERS = {
    "beacon": 254,
    "sail": 208,
    "shoal": 179,
    "pier": 154,
    "tide": 136,
    "bronze": 119,
    "reefs": 99,
    "dunes": 83,
    "quay": 67,
}

# Linear RGB. Keep the two groups available for renderers with custom shaders.
OCEAN = ((0.047, 0.125, 0.186), (0.060, 0.158, 0.211), (0.081, 0.185, 0.239))
JADE = ((0.052, 0.176, 0.185), (0.074, 0.21, 0.22), (0.095, 0.246, 0.256))
SLATE = ((0.033, 0.069, 0.105), (0.045, 0.089, 0.131), (0.064, 0.112, 0.157))
MIST = ((0.13, 0.226, 0.295), (0.154, 0.261, 0.325), (0.178, 0.297, 0.355))
BRASS = ((0.131, 0.113, 0.104), (0.176, 0.152, 0.139), (0.214, 0.183, 0.152))
GLASS = OCEAN + JADE + SLATE + MIST + BRASS
LIGHTS = ((1.0, 0.52, 0.20), (1.0, 0.74, 0.40))
INK = (0.019, 0.029, 0.043)
IRON = (0.065, 0.085, 0.103)
STEEL = (0.19, 0.255, 0.294)
SILVER = (0.42, 0.50, 0.54)
SHELL = (0.82, 0.775, 0.678)
CEMENT = (0.415, 0.392, 0.35)
SAND = (0.62, 0.46, 0.32)
RUST = (0.39, 0.13, 0.069)
COPPER = (0.49, 0.25, 0.12)
GOLD = (0.82, 0.54, 0.235)
PINE = (0.040, 0.117, 0.067)
SAGE = (0.153, 0.248, 0.085)


def plan(w, d, cut=0, x=0, y=0):
    """Half-width and half-depth. A cut replaces each corner with a bevel."""
    if not cut:
        return [(x - w, y - d), (x + w, y - d), (x + w, y + d), (x - w, y + d)]
    return [
        (x - w + cut, y - d),
        (x + w - cut, y - d),
        (x + w, y - d + cut),
        (x + w, y + d - cut),
        (x + w - cut, y + d),
        (x - w + cut, y + d),
        (x - w, y + d - cut),
        (x - w, y - d + cut),
    ]


def ring(r, count=8):
    return [(r * cos(i * 2 * pi / count), r * sin(i * 2 * pi / count)) for i in range(count)]


def level(outline, z):
    return [(x, y, z) for x, y in outline]


def skin(mesh, color, low, high):
    for i in range(len(low)):
        mesh.face(color, [low[i - 1], low[i], high[i], high[i - 1]])


def solid(mesh, color, outline, z, top, end=None):
    low = level(outline, z)
    high = level(end if end is not None else outline, top)
    mesh.face(color, low[::-1])
    skin(mesh, color, low, high)
    mesh.face(color, high)


class Bay:
    """A frame on one edge of a floor plate. Positive depth faces the street."""

    def __init__(self, mesh, p, q):
        self.mesh = mesh
        self.x, self.y = p
        dx, dy = q[0] - self.x, q[1] - self.y
        self.width = hypot(dx, dy)
        self.a, self.b = dx / self.width, dy / self.width

    def point(self, u, depth):
        return self.x + self.a * u + self.b * depth, self.y + self.b * u - self.a * depth

    def strip(self, color, left, right, z, top, depth=0, rise=0):
        a, b = self.point(left, depth), self.point(right, depth)
        self.mesh.face(color, [(*a, z), (*b, z + rise), (*b, top + rise), (*a, top)])

    def fin(self, color, u, width, depth, z, top):
        l, r = u - width / 2, u + width / 2
        edge = [self.point(l, depth), self.point(r, depth), self.point(r, -0.16), self.point(l, -0.16)]
        solid(self.mesh, color, edge, z, top)


def faces(mesh, outline):
    return [Bay(mesh, p, outline[(i + 1) % len(outline)]) for i, p in enumerate(outline)]


def curtain(mesh, rng, outline, z, top, glass, rail, height=3.8, belt=0.64, pitch=2.5):
    """Continuous columns of tinted glass, crossed by floor rails and mullions."""
    floors = max(1, round((top - z) / height))
    step = (top - z) / floors
    for face in faces(mesh, outline):
        bays = max(1, round(face.width / pitch))
        span = face.width / bays
        for j in range(bays):
            left = span * j
            face.strip(rng.choice(glass), left, left + span, z, top)
            face.strip(rail, left, left + 0.11, z, top, 0.095)
        for i in range(floors):
            sill = z + i * step
            face.strip(rail, 0, face.width, sill, sill + belt, 0.05)
            if rng.random() < min(0.8, face.width / 24):
                j = rng.randrange(bays)
                count = min(bays - j, rng.choice((1, 1, 2, 3)))
                tint = (
                    rng.choice(LIGHTS) if rng.random() < 0.185 else rng.choice((MIST[2], SLATE[0], JADE[0]))
                )
                face.strip(tint, span * j, span * (j + count), sill + belt, sill + step, 0.026)
    mesh.face(IRON, level(outline, top))


def lobby(mesh, rng, trim):
    """A two-storey arcade with a projecting canopy and a recessed perimeter."""
    solid(mesh, trim, plan(16.7, 16.7, 2), 0, 0.36)
    outline = plan(15.6, 15.6, 1.6)
    curtain(mesh, rng, outline, 0.35, 9, SLATE, INK, 4.4, 0.43, 2)
    for wall in faces(mesh, outline)[::2]:
        for i in range(8):
            wall.fin(trim, i * 4, 0.48, 0.88, 0.31, 9.1)
        wall.fin(trim, 14, 7.5, 2.12, 3.76, 4.15)
        for x in (2, 6, 22, 26):
            wall.strip(LIGHTS[0], x - 1.5, x + 1.5, 3.55, 3.78, 0.24)
    solid(mesh, trim, plan(17, 17, 2.3), 8.7, 9.72)
    solid(mesh, IRON, plan(16.5, 16.5, 2.3), 9.71, 10)


def plant(mesh, z, top, x=0, y=0):
    """Lift overrun, screened plant and paired rooftop extract fans."""
    solid(mesh, STEEL, plan(4.3, 3.5, 0, x, y), z - 0.1, top - 0.36)
    for i in range(4):
        h = z + (top - z) * (0.13 + i * 0.2)
        solid(mesh, IRON, plan(4.42, 3.62, 0, x, y), h, h + 0.19)
    solid(mesh, SILVER, plan(4.5, 3.8, 0, x, y), top - 0.37, top)
    for side in (-1, 1):
        for size, bottom, cap, color in ((1.34, 0, 1.65, CEMENT), (1.1, 1.64, 1.75, INK)):
            rim = [(u + x + side * 1.77, v + y - 5.66) for u, v in ring(size)]
            solid(mesh, color, rim, z + bottom, z + cap)


def beacon(mesh, rng):
    """Clipped limestone piers frame a succession of narrower lanterns."""
    lobby(mesh, rng, SHELL)
    for z, top, radius, bevel in ((10, 116, 14.1, 4.1), (116, 176, 12.1, 3.6), (176, 208, 9.6, 3.1)):
        outline = plan(radius, radius, bevel)
        curtain(mesh, rng, outline, z, top, OCEAN, IRON, belt=0.47)
        for wall in faces(mesh, outline)[::2]:
            for x in (0.36, wall.width - 0.36):
                wall.fin(SHELL, x, 0.95, 0.85, z - 0.22, top + 0.7)
            for x in (-1, 0, 1):
                wall.fin(GOLD if x == 0 else SILVER, wall.width / 2 + x * 1.28, 0.48, 0.7, z, top)
        for dz, offset, color in ((-2.6, 0.13, STEEL), (-1.58, 0.26, LIGHTS[1]), (-1.28, 0.47, SHELL)):
            solid(
                mesh,
                color,
                plan(radius + offset, radius + offset, bevel),
                top + dz,
                top + dz + (0.29 if dz == -1.58 else 1.0),
            )
    curtain(mesh, rng, plan(7.6, 7.6, 2.9), 208, 221, SLATE, GOLD, belt=0.35)
    for i in range(8):
        a = i * pi / 4

        def rib(r, w, a=a):
            return [(x * cos(a) - y * sin(a), y * cos(a) + x * sin(a)) for x, y in plan(w, w, x=r)]

        solid(mesh, SHELL if i % 2 == 0 else GOLD, rib(8.5, 0.88), 207.8, 232, rib(1.2, 0.28))
    solid(mesh, GOLD, ring(7.5), 220.9, 233, ring(1.55))
    solid(mesh, STEEL, ring(1.6), 232.8, 245, ring(0.57))
    solid(mesh, SHELL, ring(0.55), 244.9, 254, ring(0.18))


def sail(mesh, rng):
    """A glass prow with a slanting, ribbed lantern above the occupied floors."""
    lobby(mesh, rng, SILVER)
    outline = [(-14, -10), (4, -14), (14, -8), (14, 8), (4, 14), (-14, 10)]
    curtain(mesh, rng, outline, 10, 165, MIST, STEEL, height=3.95, belt=0.44, pitch=1.9)
    for z in (61, 113, 163):
        solid(mesh, SLATE[1], [(1.015 * x, 1.015 * y) for x, y in outline], z, z + 1.65)
    roof = [(x, y, 187 + 1.5 * x) for x, y in outline]
    skin(mesh, OCEAN[1], level(outline, 165), roof)
    mesh.face(IRON, roof)
    for i, wall in enumerate(faces(mesh, outline)):
        h, end = roof[i][2], roof[(i + 1) % len(roof)][2]
        wall.strip(SHELL, 0, wall.width, h - 1.45, h, 0.17, end - h)
        wall.strip(LIGHTS[1], 0, wall.width, h - 2.15, h - 1.77, 0.18, end - h)
        count = round(wall.width / 1.34)
        for k in range(count):
            x = k * wall.width / count
            cap = h + (end - h) * k / count
            if k == 0:
                wall.fin(SHELL, x, 0.92, 0.94, 9.9, cap)
            elif cap > 167.5:
                wall.fin(SILVER, x, 0.29, 0.48, 165, cap - 1.6)
        if i in (2, 5):
            for j in range(6):
                z = 10 + j * 25.5
                wall.strip(
                    SILVER,
                    0,
                    wall.width,
                    z + 25.5 * (j % 2),
                    z + 25.5 * (j % 2) + 1.45,
                    0.3,
                    (-1) ** j * 25.5,
                )


def shoal(mesh, rng):
    """A twisting, waisted oval wrapped with silver bands."""
    lobby(mesh, rng, SILVER)

    def plate(t, extra=0):
        a = t * 1.35
        w = 15.7 - 2.9 * sin(t * pi) + extra
        d = 12.1 - 1.85 * sin(t * pi) + extra
        return [(x * w * cos(a) - y * d * sin(a), x * w * sin(a) + y * d * cos(a)) for x, y in ring(1, 16)]

    for i in range(42):
        low, high = i / 42, (i + 1) / 42
        z = 10 + 3.84 * i
        a = level(plate(low), z)
        b = level(plate(high), z + 3.84)
        for j in range(len(a)):
            glass = JADE[(j + i // 8) % 3]
            if rng.random() < 0.067:
                glass = rng.choice((MIST[2], SLATE[1], JADE[1], LIGHTS[0]))
            mesh.face(glass, [a[j - 1], a[j], b[j], b[j - 1]])
        skin(
            mesh,
            SHELL if i % 7 == 0 else SILVER,
            level(plate(low, 0.12), z),
            level(plate(low, 0.12), z + 0.61),
        )
        if i % 7 == 0:
            solid(mesh, SHELL, plate(low, 0.65), z, z + 0.63)
    solid(mesh, SHELL, plate(1, 0.44), 171.1, 172.15)
    solid(mesh, OCEAN[0], plate(1, -1.7), 172, 177.96, plate(1, -3))
    solid(mesh, SILVER, plate(1, -2.7), 177.95, 179)


def pier(mesh, rng):
    """Independent slabs tied together by inhabited skybridges."""
    lobby(mesh, rng, SAND)
    for x, top, glass in ((-9.9, 149, SLATE), (9.9, 124, OCEAN)):
        outline = plan(5.9, 12.6, x=x)
        curtain(mesh, rng, outline, 10, top, glass, IRON, height=3.6, belt=0.49)
        for wall in faces(mesh, outline):
            for p in (0.41, wall.width - 0.41):
                wall.fin(SAND, p, 0.82, 0.52, 9.9, top + 0.64)
            if wall.width > 15:
                for pos in (-3.6, -1.2, 1.2, 3.6):
                    wall.fin(COPPER, wall.width / 2 + pos, 0.48, 0.71, 10, top)
        solid(mesh, SHELL, plan(6.32, 13, x=x), top - 1.33, top + 0.32)
        plant(mesh, top + 0.32, top + 5, x, 1.6)
    for z, y in ((38, -5), (78, 5), (114, -3)):
        solid(mesh, SAND, plan(4.6, 5.5, y=y), z, z + 0.85)
        solid(mesh, OCEAN[2], plan(4.5, 5, y=y), z + 0.84, z + 6.45)
        solid(mesh, SHELL, plan(4.6, 5.5, y=y), z + 6.44, z + 7.1)
        for face in faces(mesh, plan(4, 5, y=y))[::2]:
            for i in range(4):
                rise = (-1) ** i * 5.36
                base = z + 0.81 + 5.36 * (i % 2)
                face.strip(SILVER, i * 2, i * 2 + 2, base, base + 0.53, 0.1, rise)


def tide(mesh, rng):
    """Deep loggias on the long elevations alternate with exposed end walls."""
    lobby(mesh, rng, SHELL)
    outline = plan(14.7, 9.6, 2.15)
    curtain(mesh, rng, outline, 10, 129, OCEAN, SLATE[0], height=3.4, belt=0.44)
    for face in faces(mesh, outline)[::4]:
        for i in range(35):
            z = 10 + 3.4 * i
            face.fin(SHELL, 12.55, 25.1, 2.65, z, z + 0.37)
            face.strip(MIST[1], 0, 25.1, z + 0.37, z + 1.32, 2.47)
            face.strip(SILVER, 0, 25.1, z + 1.32, z + 1.42, 2.47)
        for u in (0.22, 8.4, 16.7, 24.88):
            face.fin(SHELL, u, 0.39, 2.84, 9.94, 129.5)
    for face in faces(mesh, outline)[2::4]:
        face.fin(CEMENT, 7.45, 6.46, 0.79, 9.88, 130.15)
        for i in range(8):
            face.fin(SHELL, 4.65 + i * 0.8, 0.37, 1.02, 10, 130.6)
    solid(mesh, SHELL, plan(15.23, 12.65, 2.85), 128.78, 129.6)
    solid(mesh, MIST[2], plan(10, 6.8, 2), 129.54, 133.43)
    solid(mesh, SHELL, plan(11.4, 8, 2), 133.4, 133.94)
    plant(mesh, 133.94, 136)


def bronze(mesh, rng):
    """Brick piers and fluted copper lintels below a stepped mechanical floor."""
    lobby(mesh, rng, RUST)
    for z, top, w, d in ((10, 79, 14.9, 13.4), (79, 102, 12.4, 10.9), (102, 114, 9.8, 8.3)):
        outline = plan(w, d)
        curtain(mesh, rng, outline, z, top, BRASS, RUST, belt=1.1, pitch=1.52)
        for wall in faces(mesh, outline):
            count = round(wall.width / 3.1)
            for j in range(count + 1):
                u = wall.width * j / count
                wall.fin(RUST, u, 0.89, 0.55, z - 0.08, top - 1.37)
                wall.fin(COPPER, u, 0.44, 0.82, z + 0.48, top - 1.85)
        for offset, extension, color in ((-2.16, 0.91, SAND), (-1.31, 0.83, IRON), (-0.65, 1.27, COPPER)):
            solid(mesh, color, plan(w + extension, d + extension), top + offset, top + offset + 0.73)
    plant(mesh, 114.08, 119)


def garden(mesh, rng, x, y, z, length):
    """A low parapet planter with uneven clipped hedges."""
    solid(mesh, CEMENT, plan(length / 2, 0.72, x=x, y=y), z - 0.08, z + 0.84)
    count = round(length / 2)
    width = length / count
    for j in range(count):
        u = x + (j + 0.5) * width - length / 2
        hedge = plan(width * 0.51, 0.66, x=u, y=y)
        solid(
            mesh,
            rng.choice((PINE, SAGE)),
            hedge,
            z + 0.8,
            z + rng.uniform(1.45, 2.5),
            plan(width * 0.4, 0.52, x=u, y=y),
        )


def reefs(mesh, rng):
    """A stack of offset office floors with planted transfer decks."""
    lobby(mesh, rng, STEEL)
    for i in range(4):
        sign = (-1) ** i
        x, y = sign * 2.55, sign * 2.45
        z = 10 + 21 * i
        outline = plan(13.24, 11.95, x=x, y=y)
        solid(mesh, SLATE[0], plan(10.67, 9.4), z - 0.15, z + 2.33)
        curtain(mesh, rng, outline, z + 2.28, z + 21, JADE if i % 2 else MIST, STEEL, belt=0.68, pitch=1.82)
        for wall in faces(mesh, outline):
            for j in range(9):
                wall.fin(SILVER, 0.23 + j * (wall.width - 0.46) / 8, 0.29, 0.68, z + 2.33, z + 21)
        for base in (z + 2.11, z + 20.31):
            solid(mesh, SHELL, plan(14.14, 12.7, x=x, y=y), base, base + 0.76)
        garden(mesh, rng, x, y + sign * 11.51, z + 21.07, 22)
    plant(mesh, 94.08, 99)


def dunes(mesh, rng):
    """A terraced apartment hotel with planted setbacks and shaded galleries."""
    lobby(mesh, rng, SAND)
    for i in range(4):
        d = 13.4 - 1.53 * i
        y = 1.53 * i
        z = 10 + i * 17
        w = 14.15 - i * 0.95
        outline = plan(w, d, 3, y=y)
        curtain(mesh, rng, outline, z, z + 17, JADE, IRON, height=3.4, pitch=2.45, belt=0.64)
        for j in range(5):
            base = z + j * 3.4
            solid(mesh, SHELL, plan(w + 1.53, d + 1.18, 3.51, y=y), base, base + 0.43)
        for wall in faces(mesh, outline)[::2]:
            for off in (0, 0.89, 1.78):
                wall.fin(COPPER, 0.79 + off, 0.38, 1.49, z, z + 17)
                wall.fin(COPPER, wall.width - 0.79 - off, 0.38, 1.49, z, z + 17)
        solid(mesh, SAND, plan(w + 1.38, d + 1.29, 3.66, y=y), z + 16.43, z + 17.08)
        garden(mesh, rng, 0, y - d + 0.09, z + 17.08, (w - 2.6) * 2)
    plant(mesh, 78.08, 83, y=6.6)


def quay(mesh, rng):
    """Broad steel trusses shade three column-free halls above the shops."""
    lobby(mesh, rng, IRON)
    for i in range(3):
        z = 10 + 17 * i
        w, d = (15.63, 12.76) if i % 2 == 0 else (12.76, 15.63)
        outline = plan(w, d)
        curtain(mesh, rng, outline, z, z + 17, SLATE, STEEL, height=4, pitch=2.85)
        for wall in faces(mesh, outline):
            for j in range(5):
                wall.fin(SILVER, wall.width * j / 4, 0.44, 0.62, z, z + 17)
            for j in range(4):
                u, v = wall.width * j / 4, wall.width * (j + 1) / 4
                rise = (-1) ** (i + j) * 15.4
                base = z + 0.2 + 15.4 * ((i + j) % 2)
                wall.strip(SILVER, u, v, base, base + 1.25, 0.49, rise)
        solid(mesh, STEEL, plan(w + 0.95, d + 0.95), z, z + 0.79)
        solid(mesh, IRON, plan(w + 0.85, d + 0.85), z + 15.91, z + 17.07)
        solid(mesh, COPPER, plan(w + 1, d + 1), z + 16.1, z + 16.39)
    for x in (-6.27, 6.27):
        plant(mesh, 61.08, 67, x, 1)


def make(name, mesh):
    """Draw a single tower at the centre of a 36 metre parcel."""
    builder = {
        "beacon": beacon,
        "sail": sail,
        "shoal": shoal,
        "pier": pier,
        "tide": tide,
        "bronze": bronze,
        "reefs": reefs,
        "dunes": dunes,
        "quay": quay,
    }[name]
    builder(mesh, Random(name))
