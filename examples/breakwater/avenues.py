"""Breakwater's four-lane avenues, palms, street furniture and traffic.

Distances in metres. East is +X, north is +Y, up is +Z. Street pieces share
an origin at the terrain datum. Props pivot at their point of ground contact.
"""

from math import cos, pi, sin, tau
from random import Random

ASPHALT = (0.088, 0.105, 0.132)
TRACK = (0.077, 0.093, 0.118)
GUTTER = (0.21, 0.24, 0.26)
CONCRETE = (0.57, 0.53, 0.45)
SLAB = (0.50, 0.46, 0.40)
CURB = (0.69, 0.65, 0.57)
RED = (0.65, 0.073, 0.045)
WHITE = (0.88, 0.84, 0.71)
GOLD = (1.0, 0.54, 0.044)
INK = (0.013, 0.019, 0.028)
STEEL = (0.12, 0.17, 0.19)
SILVER = (0.47, 0.53, 0.55)
LENS = (1.0, 0.87, 0.54)
PAVEMENT = 0.03
PAINT = 0.042
WALK = 0.18
# Active lenses have distinct colours for per-vertex emission in the renderer.
SIGNAL_GO = (0.012, 1.0, 0.438)
SIGNAL_STOP = (1.0, 0.012, 0.004)
SIGNAL_WALK = (0.91, 0.976, 1.0)
SIGNAL_HAND = (1.0, 0.20, 0.012)
SIGNAL_LIGHTS = (SIGNAL_GO, SIGNAL_STOP, SIGNAL_WALK, SIGNAL_HAND)
ENAMEL = (0.009, 0.112, 0.34)


def rectangle(x0, x1, y0, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def join(mesh, color, low, high):
    for i in range(len(low)):
        mesh.face(color, [low[i - 1], low[i], high[i], high[i - 1]])


def box(mesh, color, x, y, z, length, width, height):
    a, b = length / 2, width / 2
    low = rectangle(x - a, x + a, y - b, y + b, z)
    high = rectangle(x - a, x + a, y - b, y + b, z + height)
    mesh.face(color, low[::-1])
    join(mesh, color, low, high)
    mesh.face(color, high)


class Approach:
    """Draw the eastbound half of the street and rotate it to each heading."""

    def __init__(self, mesh, turn):
        self.mesh = mesh
        self.a, self.b = ((1, 0), (0, 1), (-1, 0), (0, -1))[turn]

    def face(self, color, points):
        a, b = self.a, self.b
        self.mesh.face(color, [(a * x - b * y, b * x + a * y, z) for x, y, z in points])

    def strip(self, color, x0, x1, y0, y1, z=PAINT):
        self.face(color, rectangle(x0, x1, y0, y1, z))

    def curb(self, color, a, b, c, d):
        self.face(color, [(*p, WALK) for p in (a, b, c, d)])
        self.face(color, [(*a, PAVEMENT), (*b, PAVEMENT), (*b, WALK), (*a, WALK)])


def road(mesh):
    for turn in (0, 2):
        side = Approach(mesh, turn)
        # Adjacent asphalt strips give each lane two subtle wheel tracks.
        edges = (0, 0.91, 1.48, 2.52, 3.09, 4.71, 5.28, 6.32, 6.89, 7.63)
        for i, b in enumerate(edges[1:]):
            side.strip(TRACK if i % 2 else ASPHALT, -55, 55, -b, -edges[i], PAVEMENT)
        side.strip(GUTTER, -55, 55, -8, -7.63, PAVEMENT)
        side.strip(GOLD, -55, 55, -0.24, -0.08)
        side.strip(WHITE, -55, 55, -7.44, -7.31)
        for x in range(-49, 40, 11):
            side.strip(WHITE, x - 1.65, x + 1.65, -3.98, -3.82)
        side.strip(WHITE, 44, 55, -3.98, -3.82)
        for y in (-2, -5.8):
            side.strip(WHITE, 46.5, 49.8, y - 0.17, y + 0.17)
            side.face(WHITE, [(49.8, y - 0.70, PAINT), (51.6, y, PAINT), (49.8, y + 0.70, PAINT)])
        for a, b, color in ((-55, -48, RED), (-48, 48, CURB), (48, 55, RED)):
            side.curb(color, (b, -8), (a, -8), (a, -8.24), (b, -8.24))
        # Concrete pours and recessed-looking expansion joints share a single plane.
        for i in range(40):
            x = -55 + 2.75 * i
            color = SLAB if i % 7 in (0, 3) else CONCRETE
            side.strip(color, x, x + 2.72, -11, -8.24, WALK)
            side.strip(GUTTER, x + 2.72, x + 2.75, -11, -8.24, WALK)
        side.face(SLAB, [(-55, -11, 0), (55, -11, 0), (55, -11, WALK), (-55, -11, WALK)])


def corner(side):
    """Bevel the southwest footway into a dropped kerb and warning strip."""
    a, b = (-8, -11), (-8, -9.8)
    c, d = (-8.24, -9.8), (-8.24, -11)
    side.curb(RED, a, b, c, d)
    side.curb(RED, b[::-1], a[::-1], d[::-1], c[::-1])
    nose = (-8.17, -8.99, 0.046)
    toe = (-8.45, -9.27, 0.087)
    top = (-9.08, -9.90, WALK)
    back = (-11, -11, WALK)
    left = [(*b, PAVEMENT), (*nose[:2], PAVEMENT), nose, (*b, WALK)]
    for flip in (False, True):
        for color, face in (
            (RED, left),
            (RED, [(*b, WALK), nose, (*c, WALK)]),
            (SLAB, [(*c, WALK), nose, top]),
            (CONCRETE, [back, (*d, WALK), (*c, WALK), top]),
        ):
            side.face(color, [(y, x, z) for x, y, z in reversed(face)] if flip else face)
    lip = (*nose[:2], PAVEMENT)
    for color, low, high in ((SLAB, lip, nose), (GOLD, nose, toe), (CURB, toe, top)):
        side.face(color, [low, (low[1], low[0], low[2]), (high[1], high[0], high[2]), high])
    side.face(CONCRETE, [back, top, (top[1], top[0], WALK)])
    for i in range(6):
        s = 0.068 + 0.137 * i
        side.face(
            (0.70, 0.32, 0.035),
            [
                (nose[0] - s - u - v, nose[1] + s + u - v, 0.052 + 0.041 * v / 0.28)
                for u, v in ((-0.017, 0.045), (0.017, 0.045), (0.017, 0.235), (-0.017, 0.235))
            ],
        )


def pedestrian(side, y, walk):
    """A shaded walk figure or raised palm on the corner pole."""
    box(side, STEEL, 9.77, y, 2.47, 0.30, 0.47, 0.49)
    box(side, INK, 9.56, y, 2.94, 0.20, 0.48, 0.034)
    # Crossing request button beneath each pedestrian signal.
    box(side, GOLD, 9.855, y * 0.991, 1.12, 0.12, 0.16, 0.26)
    side.face(
        INK,
        [(9.788, y * 0.991 - 0.059 * cos(i * pi / 3), 1.225 + 0.059 * sin(i * pi / 3)) for i in range(6)],
    )

    def mark(color, points, x=9.595):
        side.face(color, [(x, y - u, 2.71 + v) for u, v in points])

    mark(INK, [(-0.21, -0.22), (0.21, -0.22), (0.21, 0.22), (-0.21, 0.22)], 9.612)
    if walk:
        mark(SIGNAL_WALK, [(-0.06, 0.11), (0.015, 0.11), (0.015, 0.18), (-0.06, 0.18)])
        mark(SIGNAL_WALK, [(-0.06, 0.09), (-0.16, -0.01), (-0.12, -0.01), (-0.0504, 0.05)])
        mark(SIGNAL_WALK, [(0.02, 0.09), (0.0296, 0.05), (0.10, 0.015), (0.14, 0.015)])
        for a, b, w in (
            ((-0.02, 0.09), (0.01, -0.035), 0.04),
            ((0.03, -0.035), (0.12, -0.17), 0.02),
            ((-0.01, -0.035), (-0.10, -0.17), 0.02),
        ):
            mark(SIGNAL_WALK, [(a[0] - w, a[1]), (b[0] - w, b[1]), (b[0] + w, b[1]), (a[0] + w, a[1])])
    else:
        mark(
            SIGNAL_HAND,
            [(-0.08, -0.15), (0.072, -0.15), (0.10, -0.04), (0.10, 0.04), (-0.10, 0.04), (-0.15, 0.018)],
        )
        for i, height in enumerate((0.12, 0.16, 0.18, 0.14)):
            u = -0.10 + 0.053 * i
            mark(SIGNAL_HAND, [(u, 0.04), (u + 0.041, 0.04), (u + 0.041, height), (u, height)])
        mark(SIGNAL_HAND, [(-0.15, 0.018), (-0.10, 0.04), (-0.169, 0.085)])


def mast(side, green):
    """Far-right corner mast, facing a driver heading east in local coordinates."""
    low = None
    for z, radius in ((WALK, 0.235), (0.55, 0.235), (0.70, 0.15), (6.81, 0.093)):
        ring = [
            (10.02 + radius * cos(i * tau / 8), -10.02 + radius * sin(i * tau / 8), z) for i in range(8)
        ]
        if low:
            join(side, STEEL if z < 1 else SILVER, low, ring)
        low = ring
    side.face(STEEL, low)

    def cross_section(y, z, radius):
        return [(10.02 + radius * cos(i * tau / 6), y, z - radius * sin(i * tau / 6)) for i in range(6)]

    tip = cross_section(-3.56, 6.37, 0.068)
    join(side, SILVER, cross_section(-10.02, 6.18, 0.119), tip)
    side.face(STEEL, tip)
    join(side, SILVER, cross_section(-10.02, 5.38, 0.054), cross_section(-8.40, 6.23, 0.054))
    # Two perpendicular pedestrian heads share this pole.
    pedestrian(side, -10.19, green)
    pedestrian(Approach(side, 3), 10.19, not green)

    def panel(color, x, y, z, w, h):
        side.face(
            color, [(x, y + u * w / 2, z + v * h / 2) for u, v in ((1, -1), (-1, -1), (-1, 1), (1, 1))]
        )

    # Porcelain blue street blade. Short strokes suggest the two lines of type
    # without assigning the same street name to every junction in the city.
    box(side, SILVER, 9.843, -6.56, 5.86, 0.19, 2.69, 0.69)
    panel(WHITE, 9.737, -6.56, 6.205, 2.64, 0.65)
    panel(ENAMEL, 9.725, -6.56, 6.205, 2.58, 0.59)
    for i, h in enumerate((0.24, 0.16, 0.19, 0.17, 0.24, 0.16, 0.16, 0.21, 0.17)):
        panel(WHITE, 9.712, -5.52 - i * 0.20 - (0.09 if i > 4 else 0), 6.09 + h / 2, 0.145, h)
    panel(WHITE, 9.712, -7.56, 6.30, 0.31, 0.105)
    panel(WHITE, 9.712, -7.56, 6.13, 0.26, 0.075)

    # A thin retroreflective border encloses the three hooded lamps.
    box(side, STEEL, 9.80, -3.91, 5.52, 0.34, 0.51, 1.31)
    box(side, STEEL, 9.635, -3.91, 5.425, 0.034, 0.68, 1.50)
    panel(GOLD, 9.612, -3.91, 6.175, 0.68, 1.50)
    panel(INK, 9.605, -3.91, 6.175, 0.62, 1.44)
    lenses = (
        SIGNAL_STOP if not green else (0.124, 0.012, 0.009),
        (0.135, 0.061, 0.009),
        SIGNAL_GO if green else (0.009, 0.103, 0.061),
    )
    for z, color in zip((6.61, 6.175, 5.74), lenses):

        def point(x, radius, i, height=z):
            return x, -3.91 - radius * cos(i * pi / 6), height + radius * sin(i * pi / 6)

        side.face(color, [point(9.591, 0.168, i) for i in range(12)])
        for i in range(6):
            side.face(
                INK,
                [
                    point(9.605, 0.195, i),
                    point(9.605, 0.195, i + 1),
                    point(9.33, 0.20, i + 1),
                    point(9.33, 0.20, i),
                ],
            )


def junction(mesh):
    mesh.face(ASPHALT, rectangle(-11, 11, -11, 11, PAVEMENT))
    for turn in range(4):
        side = Approach(mesh, turn)
        side.strip(WHITE, -10.91, -10.53, -7.52, -0.28)
        for i in range(16):
            side.strip(WHITE, -10.03, -8.12, i - 7.79, i - 7.21)
        corner(side)
        mast(side, turn % 2 == 0)


BARK = ((0.21, 0.12, 0.071), (0.30, 0.19, 0.12), (0.38, 0.26, 0.17))
DRY = ((0.25, 0.13, 0.046), (0.36, 0.21, 0.065), (0.18, 0.119, 0.037))
SHADE = ((0.027, 0.118, 0.047), (0.055, 0.17, 0.052), (0.088, 0.21, 0.058))
SUN = ((0.094, 0.25, 0.054), (0.17, 0.33, 0.064), (0.25, 0.40, 0.076))


def frond(mesh, rng, angle, height, reach, rise, arch, width, palette):
    """Fold two combs of swept leaflets along a curved central rib."""
    dx, dy = cos(angle), sin(angle)
    drift = rng.uniform(-0.5, 0.5)
    twist = rng.uniform(-0.35, 0.35)

    def point(t, across=0):
        r = reach * t + (0.52 if rise < -1 else 0.11) * sin(pi * t)
        s = drift * t * t + across
        z = height + t * rise + arch * sin(pi * t)
        z += twist * across - 0.52 * abs(across)
        return 0.57 + dx * r - dy * s, 0.14 + dy * r + dx * s, z

    def edge(t, side, sweep):
        span = width * sin(pi * t) ** 0.6 * rng.uniform(0.87, 1.1)
        return point(t + sweep, side * span)

    for side in (-1, 1):
        for i in range(22):
            a, b = i / 22, (i + 1) / 22
            leaf = [point(a), point(b)]
            if i < 21:
                leaf.append(edge(b, side, 0.085))
            if i:
                leaf.append(edge(a, side, 0.111))
            mesh.face(rng.choice(palette), leaf[::side])


def palm(mesh):
    rng = Random(418)
    # A slight bow, a swelling at the root and the skirt of old leaf bases.
    profile = (
        (0, 0.36),
        (0.34, 0.30),
        (0.92, 0.24),
        (2.2, 0.21),
        (4.7, 0.175),
        (7.2, 0.17),
        (9.0, 0.175),
        (9.63, 0.21),
        (9.92, 0.35),
        (10.35, 0.31),
        (10.64, 0.14),
    )
    low = None
    for z, radius in profile:
        x = 0.57 * (1 - cos(pi * z / 10.6)) / 2
        y = 0.14 * z / 10.6
        ring = [(x + radius * cos(i * tau / 8), y + radius * sin(i * tau / 8), z) for i in range(8)]
        if low:
            for i in range(8):
                color = rng.choice(DRY if z >= 9.92 else BARK)
                mesh.face(color, [low[i - 1], low[i], ring[i], ring[i - 1]])
        low = ring
    mesh.face(DRY[0], low)
    # Older leaves bend toward the trunk. The newest spears reach for the sun.
    for count, height, reach, rise, arch, width, palette in (
        (5, 10.12, 1.05, -2.07, 0.35, 0.40, DRY),
        (8, 10.23, 2.72, -1.24, 0.84, 0.55, SHADE),
        (8, 10.36, 3.22, 0.04, 1.12, 0.51, SHADE + SUN[:1]),
        (5, 10.42, 2.1, 1.37, 0.98, 0.44, SUN),
        (2, 10.52, 0.89, 2.34, 0.38, 0.29, SUN),
    ):
        phase = rng.random() * tau
        for i in range(count):
            angle = phase + (i + rng.uniform(-0.12, 0.12)) * tau / count
            frond(
                mesh,
                rng,
                angle,
                height,
                reach * rng.uniform(0.88, 1.09),
                rise + rng.uniform(-0.22, 0.22),
                arch,
                width,
                palette,
            )


def light(mesh):
    # Sweep a tapered pole around a quarter circle toward the traffic lanes.
    path = [(0, 0, 0, 0.20), (0, 0.27, 0, 0.20), (0, 0.46, 0, 0.117), (0, 6.78, 0, 0.074)]
    for j in range(1, 6):
        a = j * pi / 10
        path.append((1.43 * (cos(a) - 1), 6.78 + 1.43 * sin(a), a, 0.074 - 0.004 * j))
    path.append((-2.62, 8.21, pi / 2, 0.054))
    low = None
    for y, z, a, radius in path:
        ring = []
        for i in range(8):
            u, v = radius * cos(i * tau / 8), radius * sin(i * tau / 8)
            ring.append((u, y + v * cos(a), z + v * sin(a)))
        if low:
            join(mesh, STEEL if z < 1 else SILVER, low, ring)
        low = ring
    rim = [
        (-0.12, -3.47),
        (0.12, -3.47),
        (0.22, -3.32),
        (0.22, -2.72),
        (0.09, -2.52),
        (-0.09, -2.52),
        (-0.22, -2.72),
        (-0.22, -3.32),
    ]
    bottom = [(*p, 8.12) for p in rim]
    top = [(x * 0.78, 0.9 * y - 0.3, 8.29) for x, y in rim]
    mesh.face(LENS, bottom[::-1])
    join(mesh, STEEL, bottom, top)
    mesh.face(SILVER, top)


GLASS = (0.021, 0.071, 0.107)
SKY = (0.056, 0.155, 0.20)
BRAKE = (0.92, 0.026, 0.017)
PAINTS = {
    "silver": (0.37, 0.44, 0.48),
    "coupe": (0.63, 0.035, 0.018),
    "ink": (0.027, 0.032, 0.047),
    "sedan": (0.05, 0.31, 0.38),
    "taxi": GOLD,
    "van": (0.84, 0.83, 0.75),
}


def wheel(mesh, x, side, width, radius):
    def rim(offset, r):
        return [
            (x + r * cos(i * tau / 12), side * (width + offset), radius - side * r * sin(i * tau / 12))
            for i in range(12)
        ]

    back, front = rim(-0.20, radius), rim(0.045, radius)
    join(mesh, INK, back, front)
    mesh.face(INK, back[::-1])
    mesh.face(INK, front)
    mesh.face(SILVER, rim(0.057, radius * 0.62))
    mesh.face(STEEL, rim(0.068, radius * 0.36))


def body_ring(rear, nose, w, z, cut):
    return [
        (rear + cut, -w, z),
        (nose - cut, -w, z),
        (nose, -w + cut, z),
        (nose, w - cut, z),
        (nose - cut, w, z),
        (rear + cut, w, z),
        (rear, w - cut, z),
        (rear, -w + cut, z),
    ]


def vehicle(mesh, name):
    color = PAINTS[name]
    van = name == "van"
    length, w, shoulder, roof = (2.68, 1.01, 1.14, 2.17) if van else (2.28, 0.92, 0.88, 1.43)
    # Stack chamfered body sections from rocker panels to belt line.
    base = body_ring(-length + 0.08, length - 0.08, w - 0.08, 0.22, 0.17)
    belt = body_ring(-length, length, w, 0.37, 0.16)
    hood = body_ring(-length, length, w, shoulder - 0.12, 0.16)
    deck = body_ring(-length + 0.11, length - 0.11, w - 0.05, shoulder, 0.16)
    mesh.face(INK, base[::-1])
    join(mesh, STEEL, base, belt)
    join(mesh, color, belt, hood)
    join(mesh, color, hood, deck)
    mesh.face(color, deck)
    # The delivery van keeps an unglazed cargo bay behind the front doors.
    if van:
        sill = body_ring(-2.53, 2.16, 0.94, shoulder, 0.15)
        header = body_ring(-2.49, 1.51, 0.88, roof - 0.09, 0.15)
        ceiling = body_ring(-2.40, 1.42, 0.81, roof, 0.12)
    else:
        sill = body_ring(-1.74, 1.21, 0.83, shoulder, 0.16)
        header = body_ring(-1.01, 0.52, 0.69, roof - 0.065, 0.105)
        ceiling = body_ring(-0.94, 0.45, 0.61, roof, 0.095)
    for i in (2, 3, 4, 6, 7, 0):
        finish = SKY if i == 3 else GLASS if i == 7 and not van else color
        mesh.face(finish, [sill[i - 1], sill[i], header[i], header[i - 1]])
    join(mesh, color, header, ceiling)
    mesh.face(color, ceiling)
    for side in (-1, 1):
        # The two x coordinates at each station allow raked window pillars.
        stations = [(-0.30, -0.33, GLASS), (-0.17, -0.20, INK)]
        if van:
            stations = [(0.54, 0.54, color)]
        a, b = sill[0], header[0]
        for x, u, finish in [*stations, (sill[1][0], header[1][0], GLASS)]:
            c, d = (x, a[1], a[2]), (u, b[1], b[2])
            mesh.face(finish, [(x, -side * y, z) for x, y, z in [a, c, d, b][::-side]])
            a, b = c, d
        for end in (-1, 1):
            wheel(mesh, end * (1.73 if van else 1.43), side, w, 0.375 if van else 0.33)
        box(mesh, LENS, length, side * (w - 0.35), shoulder - 0.30, 0.052, 0.36, 0.115)
        box(mesh, BRAKE, -length, side * (w - 0.32), shoulder - 0.32, 0.052, 0.29, 0.16)
        box(mesh, color, 1.63 if van else 0.78, side * w, shoulder + 0.022, 0.16, 0.25, 0.09)
    box(mesh, INK, length, 0, 0.405, 0.045, 0.85, 0.30 if van else 0.135)
    box(mesh, WHITE, -length, 0, 0.46, 0.04, 0.41, 0.136)
    if name == "taxi":
        box(mesh, INK, -0.22, 0, roof - 0.01, 0.33, 0.68, 0.06)
        box(mesh, LENS, -0.22, 0, roof + 0.05, 0.22, 0.56, 0.13)


def make(name, mesh):
    """Build one street piece or prop. Palm fronds need a double-sided material."""
    if name in PAINTS:
        vehicle(mesh, name)
    else:
        {"road": road, "junction": junction, "palm": palm, "light": light}[name](mesh)
