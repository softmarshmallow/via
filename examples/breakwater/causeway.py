"""Coastal expressway. Share one alignment between the Via deck, road kit and cars."""

from math import cos, pi, sin, hypot, sqrt
from random import Random

from architecture import Facade
from avenues import ASPHALT

STONE = (0.42, 0.407, 0.37)
EDGE = (0.77, 0.76, 0.716)
WIRE = (0.77, 0.82, 0.86)
RED = (0.87, 0.159, 0.051)
WHITE = (0.88, 0.9, 0.87)
YELLOW = (0.99, 0.64, 0.05)
RADIUS = 440
WEST = 1360
BEND = WEST + RADIUS * pi / 2
LENGTH = BEND + 2100


def at(s, side=0, z=18):
    """Metres along the deck, lateral distance to its left, absolute elevation."""
    if s < WEST:
        return (-1800 + s, -770 + side, z)
    if s > BEND:
        return (-side, s - BEND - 330, z)
    angle = (s - WEST) / RADIUS
    return (-RADIUS + (RADIUS - side) * sin(angle), -330 - (RADIUS - side) * cos(angle), z)


def stations():
    return [0, *(WEST + i * RADIUS * pi / 64 for i in range(33)), LENGTH]


def path():
    return [[round(v, 3) for v in at(s)[:2]] for s in stations()]


def footprint():
    """The road rests on the full curved deck, inside the parapets."""
    return [
        [round(v, 3) for v in at(s, offset)[:2]]
        for offset, run in ((-11.3, stations()), (11.3, reversed(stations())))
        for s in run
    ]


def traffic(put, cars):
    rng = Random(23)
    for lane in (-9, -5.55, -2.05, 2.05, 5.55, 9):
        for s in range(32, int(LENGTH) - 32, 38):
            if rng.random() < 0.43:
                continue
            d = s + rng.uniform(-12, 12)
            x, y, _ = at(d, lane)
            angle = max(0, min(90, (d - WEST) * 180 / (pi * RADIUS)))
            put(rng.choice(cars), x, y, (180 if lane > 0 else 0) - angle, 1, "skyway.deck")


def beam(mesh, rgb, a, b, width, depth):
    # The cable stays, raked legs and pylons lie in vertical planes.
    dx, dy, dz = (v - u for u, v in zip(a, b))
    u = hypot(dx, dy) or 1
    lateral = (-dy / u, dx / u, 0)
    v = sqrt(dx * dx + dy * dy + dz * dz)
    up = (dx * dz / (u * v), dy * dz / (u * v), -u / v)

    def section(origin):
        return [
            tuple(t + i * width * r / 2 + j * depth * s / 2 for t, r, s in zip(origin, lateral, up))
            for i, j in [(-1, -1), (-1, 1), (1, 1), (1, -1)]
        ]

    low, high = section(a), section(b)
    mesh.face(rgb, low)
    mesh.face(rgb, reversed(high))
    for i in range(4):
        mesh.face(rgb, [low[i - 1], low[i], high[i], high[i - 1]])


def build(mesh):
    f = Facade(mesh)

    def strip(start, end, left, right, z, colour):
        mesh.face(colour, [at(start, right, z), at(end, right, z), at(end, left, z), at(start, left, z)])

    for a in range(0, int(LENGTH), 10):
        b = min(a + 10, LENGTH)
        strip(a, b, 11.8, -11.8, 17.98, ASPHALT)
        strip(a, b, 11.8, -11.8, 16, STONE)
        for side in (-11.8, 11.8):
            mesh.face(STONE, [at(a, side, 16), at(b, side, 16), at(b, side, 18.91), at(a, side, 18.91)])
            inside = side * 0.96
            strip(a, b, max(side, inside), min(side, inside), 18.91, EDGE)
            mesh.face(
                STONE,
                [at(a, inside, 17.98), at(b, inside, 17.98), at(b, inside, 18.91), at(a, inside, 18.91)],
            )
        strip(a, b, 0.16, -0.16, 18.05, YELLOW)
        for side in (-7.25, -3.75, 3.75, 7.25):
            strip(a, min(a + 4, b), side + 0.09, side - 0.09, 18.05, WHITE)

    def support(s):
        x, y, _ = at(s)
        f.box(STONE, x, y, -23, 4.6, 4.6, 38)
        f.box(EDGE, x, y, 14, 11, 11, 2.05)
        f.box(STONE, x, y, -6, 8, 8, 3)

    for s in range(30, int(BEND), 52):
        support(s)
    # Columns sit between cross streets, leaving a through route underneath.
    for y in range(-33, 1769, 66):
        support(BEND + 330 + y)
    for y in (-248, -100):
        for side in (-1, 1):
            f.box(STONE, side * 14, y, -22, 6.8, 9, 38.2)
            beam(mesh, RED, (side * 16, y, 15), (side * 0.25, y, 111), 5.6, 3.4)
            for j in range(10):
                height = 69 + j * 3.8
                for sign in (-1, 1):
                    beam(
                        mesh,
                        WIRE,
                        (side * (16 - (height - 15) * 0.164), y, height),
                        (side * 11.68, y + sign * (13 + 6.35 * j), 18.86),
                        0.23,
                        0.23,
                    )
        f.box(RED, 0, y, 14, 36, 6, 2.7)
        f.box(EDGE, 0, y, 110, 4, 5.6, 2.1)
