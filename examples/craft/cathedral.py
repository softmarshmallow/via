"""Cathedral of the Tides. Draw a west front, a run of bays and a movable east end.

Dimensions here are metres. The door faces +Z, the choir grows towards -Z.
Each elevation works in local XY. Positive depth projects out of the wall.
"""

import argparse
import itertools
import sys
from collections import defaultdict
from math import acos, cos, pi, radians, sin, sqrt, tau
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export import encode, write_pack
from fit import geometry, probe, tree
from shapes import Part, plate, turn

PITCH = 6
STONE = "ashlar"
EDGE = "chalk"
GILT = "gilding"
SLATE = "slate"
LEAD = "lead"
DARK = "recess"
GLASS = "sea"
PAINT = {
    STONE: ("B99776", 0.02, 0.78, None),
    EDGE: ("EED4A8", 0.04, 0.65, None),
    "course": ("997B60", 0.04, 0.76, None),
    "shadow": ("684231", 0.03, 0.85, None),
    DARK: ("261E24", 0, 0.9, None),
    LEAD: ("344951", 0.34, 0.55, None),
    SLATE: ("42656D", 0.28, 0.56, None),
    "copper": ("5D968D", 0.31, 0.53, None),
    GILT: ("FFBB48", 0.69, 0.32, None),
    GLASS: ("147799", 0.31, 0.28, None),
    "lapis": ("203F76", 0.24, 0.36, None),
    "ruby": ("BE3640", 0.3, 0.36, None),
    "light": ("76CECC", 0.15, 0.26, None),
}


class Elevation:
    """Collect dressed faces by member and finish before turning the entire bay."""

    def __init__(self, name, at=(0, 0, 0), angle=0):
        self.name = name
        self.at = at
        self.angle = radians(angle)
        self.faces = defaultdict(list)
        self.cuts = []

    def face(self, paint, *points):
        self.faces[paint].append(points[:3])
        if len(points) == 4:
            self.faces[paint].append((points[0], points[2], points[3]))

    def block(self, paint, x, low, z, width, high, depth, top=None):
        """A course or a tapered cap, given its bottom and top heights."""
        w, d = width / 2, depth / 2
        a, b = top if top else (width, depth)
        offsets = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        base = [(x + i * w, low, z + j * d) for i, j in offsets]
        crown = [(x + i * a / 2, high, z + j * b / 2) for i, j in offsets]
        self.face(paint, *reversed(base))
        self.face(paint, *crown)
        for i in range(4):
            self.face(paint, base[i - 1], base[i], crown[i], crown[i - 1])

    def panel(self, paint, outline, z, depth, holes=()):
        """Cut the openings before fitting the glazing, voussoirs and reveals."""

        def mm(loop):
            return [(x * 1000, y * 1000) for x, y in loop]

        self.cuts.append(
            plate(
                f"{self.name}.panel{len(self.cuts)}",
                paint,
                mm(outline),
                (z - depth) * 1000,
                z * 1000,
                min(depth * 180, 22),
                [mm(h) for h in holes],
                steps=1,
            )
        )

    def band(self, paint, outer, inner, front, depth):
        """Connect corresponding points on two contours with a projecting moulding."""
        pairs = [
            ((x, y, front), (a, b, front), (x, y, front - depth), (a, b, front - depth))
            for (x, y), (a, b) in zip(outer, inner, strict=True)
        ]
        for (a, b, c, d), (e, f, g, h) in itertools.pairwise(pairs):
            self.face(paint, b, f, e, a)
            self.face(paint, a, e, g, c)
            self.face(paint, c, g, h, d)
            self.face(paint, d, h, f, b)
        if outer[0] != outer[-1]:
            a, b, c, d = pairs[0]
            self.face(paint, a, c, d, b)
            a, b, c, d = pairs[-1]
            self.face(paint, a, b, d, c)

    def rod(self, paint, a, b, r):
        x, y, z = a
        u, v, w = b
        length = sqrt((x - u) ** 2 + (y - v) ** 2 + (z - w) ** 2)
        if x == u and y == v:
            self.block(paint, x, y - r, (z + w) / 2, 2 * r, y + r, length)
            return
        scale = r / sqrt((x - u) ** 2 + (y - v) ** 2)
        dx, dy = (v - y) * scale, (x - u) * scale

        def ends(x, y, z):
            return [
                (x + dx, y + dy, z + r),
                (x - dx, y - dy, z + r),
                (x - dx, y - dy, z - r),
                (x + dx, y + dy, z - r),
            ]

        start, end = ends(x, y, z), ends(u, v, w)
        self.face(paint, *start)
        self.face(paint, *reversed(end))
        for i in range(4):
            self.face(paint, start[i - 1], end[i - 1], end[i], start[i])

    def parts(self):
        c, s = cos(self.angle), sin(self.angle)
        rotation = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        origin = tuple(t * 1000 for t in self.at)
        for part in self.cuts:
            part.points = part.points @ rotation
            part.normals = part.normals @ rotation
            part.at = origin
            yield part
        for paint, faces in self.faces.items():
            vertices = np.array(faces) @ rotation
            a, b, d = vertices.transpose(1, 0, 2)
            normals = np.cross(b - a, d - a)
            sizes = np.linalg.norm(normals, axis=1, keepdims=True)
            if (sizes < 1e-9).any():
                raise ValueError(f"Collapsed stone in {self.name} {paint}")
            normals = np.repeat(normals / sizes, 3, axis=0)
            xyz = vertices.reshape(-1, 3)
            # Index equal corners inside each stone batch. Preserve sharp creases.
            data = np.column_stack((xyz, normals)).astype("<f4")
            packed = data.view("V24").ravel()
            _, keep, indices = np.unique(packed, return_index=True, return_inverse=True)
            yield Part(
                f"{self.name}.{paint}",
                paint,
                xyz[keep] * 1000,
                normals[keep],
                xyz[keep, :2],
                indices.reshape(-1, 3),
                origin,
            )


def rectangle(x, y, w, h):
    return [(x - w / 2, y), (x + w / 2, y), (x + w / 2, y + h), (x - w / 2, y + h)]


def arch(x, spring, radius, n=10):
    # Two circular arcs meet on the centre line. Follow the crown from left to right.
    sweep = acos(1 / 3)
    half = [
        (x + radius * (0.5 - 1.5 * cos(i * sweep / n)), spring + 1.5 * radius * sin(i * sweep / n))
        for i in range(n + 1)
    ]
    return half + [(2 * x - a, b) for a, b in half[-2::-1]]


def opening(x, low, spring, r):
    return [(x - r, low), *arch(x, spring, r), (x + r, low)]


def surround(e, x, low, spring, r, z, width, paint=EDGE, depth=0.24):
    e.band(paint, opening(x, low, spring, r + width), opening(x, low, spring, r), z, depth)


def circle(x, y, r, n=32):
    return [(x + r * cos(tau * i / n), y + r * sin(tau * i / n)) for i in range(n)]


def ring(e, x, y, r, w, z, paint=EDGE, n=24):
    outer = circle(x, y, r, n)
    inner = circle(x, y, r - w, n)
    e.band(paint, outer[:1] + outer[:0:-1] + outer[:1], inner[:1] + inner[:0:-1] + inner[:1], z, w * 1.4)


def disc(e, x, y, r, z, paint, n=20):
    points = circle(x, y, r, n)
    for i in range(n):
        e.face(paint, (x, y, z), (*points[i - 1], z), (*points[i], z))


def rose(e, y, r, z):
    """A pair of concentric wheels with twelve lobes between radiating stone bars."""
    disc(e, 0, y, r, z, "lapis", 60)
    for fraction, width, advance, mat in [
        (1.12, 0.09, 0.43, EDGE),
        (1.03, 0.055, 0.27, "course"),
        (0.98, 0.04, 0.17, STONE),
        (0.63, 0.036, 0.13, EDGE),
        (0.24, 0.043, 0.17, EDGE),
    ]:
        ring(e, 0, y, r * fraction, r * width, z + advance, mat, 60)
    for i in range(12):
        t = i * tau / 12

        def spoke(u, a=t):
            return r * u * cos(a), y + r * u * sin(a)

        px, py = spoke(0.785)
        disc(e, px, py, r * 0.15, z + 0.035, "ruby" if i % 2 == 0 else "sea")
        ring(e, px, py, r * 0.159, r * 0.028, z + 0.12, STONE, 16)
        ring(e, px, py, r * 0.103, r * 0.018, z + 0.08, GILT, 12)
        for j in range(4):
            a = t + j * pi / 2
            disc(e, px + r * 0.055 * cos(a), py + r * 0.055 * sin(a), r * 0.037, z + 0.064, "light", 8)
        e.rod(
            EDGE, (*spoke(0.215, t + pi / 12), z + 0.09), (*spoke(0.957, t + pi / 12), z + 0.09), r * 0.017
        )
        e.rod(GLASS, (*spoke(0.29), z + 0.02), (*spoke(0.55), z + 0.02), r * 0.057)
        ring(e, *spoke(0.505), r * 0.103, r * 0.024, z + 0.11, STONE, 12)
        disc(e, *spoke(0.5), r * 0.054, z + 0.085, "ruby", 10)
    disc(e, 0, y, r * 0.2, z + 0.05, GLASS)
    for a, b in circle(0, y, r * 0.12, 6):
        ring(e, a, b, r * 0.07, r * 0.019, z + 0.14, GILT, 10)
    disc(e, 0, y, r * 0.05, z + 0.12, GILT)


def lancet(e, x, low, spring, r, z, glazed=True):
    """Paired lights inside the larger arch. Leave belfry windows open."""
    surround(e, x, low, spring, r, z + 0.18, 0.17, STONE, 0.32)
    surround(e, x, low, spring, r + 0.17, z + 0.26, 0.08, EDGE)
    if glazed:
        e.panel("lapis", opening(x, low - 0.05, spring, r + 0.035), z - 0.15, 0.08)
    for hand in (-1, 1):
        mid = x + hand * r * 0.48
        surround(e, mid, low, spring - 0.35 * r, 0.42 * r, z + 0.065, 0.075, EDGE, 0.22)
        if glazed:
            for j in range(2):
                a = mid + (-0.16 + 0.32 * j) * r
                e.block(GLASS if j else "ruby", a, low + 0.16, z - 0.095, 0.19 * r, spring - 0.55 * r, 0.05)
            for j in range(1, 5):
                h = low + j * (spring - low) / 6
                e.block(LEAD, mid, h, z - 0.04, r * 0.84, h + 0.055, 0.07)
    e.block(EDGE, x, low, z, 0.125, spring + 0.38 * r, 0.26)
    ring(e, x, spring + 0.72 * r, 0.39 * r, 0.10, z + 0.10, EDGE, 16)
    if glazed:
        disc(e, x, spring + 0.72 * r, 0.29 * r, z - 0.065, "light")
    e.block(EDGE, x, low - 0.2, z, 2 * r + 0.75, low, 0.76)


def pinnacle(e, x, y, z, h):
    for a, b, w, d, m in [
        (0, 0.24, 0.16, 0.16, STONE),
        (0.24, 0.29, 0.21, 0.21, EDGE),
        (0.29, 0.89, 0.16, 0.022, STONE),
        (0.89, 0.93, 0.065, 0.065, EDGE),
        (0.93, 1, 0.031, 0.012, GILT),
    ]:
        e.block(m, x, y + h * a, z, w * h, y + h * b, w * h, (d * h, d * h))
    for t in (0.43, 0.58, 0.73):
        w = (0.25 - 0.235 * t) * h
        e.block(EDGE, x, y + h * t, z, w, y + h * (t + 0.025), w)


def portal(e, x, z, r, h, clear=False):
    # Deep steps in the reveal progress outwards, ending in an outer drip mould.
    for i, m in enumerate([DARK, "course", EDGE, "shadow", STONE, EDGE]):
        surround(e, x, 0, h, r + i * 0.19, z + 0.20 + i * 0.24, 0.195, m, 0.36)
    # The rear pair of doors is closed below a traceried fanlight.
    if not clear:
        e.panel(DARK, opening(x, 0, h, r + 0.01), z + 0.06, 0.15)
        ring(e, x, h + r * 0.55, r * 0.5, 0.12, z + 0.27, EDGE, 16)
        disc(e, x, h + r * 0.55, r * 0.37, z + 0.11, "ruby")
        for a, b in circle(x, h + r * 0.55, r * 0.26, 6):
            disc(e, a, b, r * 0.092, z + 0.13, GILT, 8)
        for hand in (-1, 1):
            e.block("shadow", x + hand * 0.48 * r, 0.05, z + 0.09, 0.9 * r, h - 0.14, 0.115)
            for j in range(5):
                e.block(
                    "course", x + hand * (0.14 + 0.167 * j) * r, 0.15, z + 0.152, 0.14 * r, h - 0.21, 0.034
                )
            ring(e, x + hand * 0.3 * r, 1.92, 0.18, 0.047, z + 0.26, GILT, 12)
            for j in (1, 2, 3):
                e.block(LEAD, x + hand * 0.48 * r, j * h / 4, z + 0.188, 0.84 * r, j * h / 4 + 0.11, 0.1)
    for hand in [-1, 1]:
        px = x + hand * (r + 1.2)
        e.rod(EDGE, (px, h, z + 1.38), (x, h + r * 1.55 + 1.6, z + 1.38), 0.16)
        for j in range(3):
            col = x + hand * (r + 0.28 + 0.38 * j)
            out = z + 0.51 + 0.48 * j
            e.block(EDGE, col, 0.25, out, 0.15, h, 0.19)
            for k in (0.38, h - 0.49):
                e.block("course", col, k, out, 0.33, k + 0.25, 0.39)
                e.block(EDGE, col, k + 0.21, out, 0.39, k + 0.31, 0.41)
        pinnacle(e, px, h - 0.25, z + 1.38, 2.35)
    top = arch(x, h, r + 0.99)
    base = arch(x, h, r + 0.77)
    for k in range(0, len(top) - 1, 2):
        e.band(EDGE, top[k : k + 2], base[k : k + 2], z + 1.24, 0.19)
    pinnacle(e, x, h + 1.55 * r + 1.23, z + 1.38, 2.5)


def gable(e, width, eave, ridge):
    e.panel(STONE, [(-width, eave - 0.25), (width, eave - 0.25), (0, ridge)], 0.1, 0.68)
    for hand in [-1, 1]:
        for delta, material in [(0, EDGE), (-0.6, "course")]:
            e.rod(material, (hand * width, eave + delta, 0.26), (0, ridge + delta, 0.26), 0.19)
        for i in range(1, 9):
            t = i / 9
            pinnacle(e, hand * t * width, eave + (1 - t) * (ridge - eave), 0.25, 1.36)
    ring(e, 0, eave + 1.8, 1.12, 0.18, 0.30)
    disc(e, 0, eave + 1.8, 0.94, 0.105, DARK)
    for x in [-4.4, -3.1, -1.8, 1.8, 3.1, 4.4]:
        peak = ridge - abs(x) * 1.08
        lancet(e, x, eave + 0.1, peak - 2.25, 0.33, 0.28)
    for x, y in circle(0, eave + 1.8, 0.61, 6):
        disc(e, x, y, 0.28, 0.135, "sea")
        ring(e, x, y, 0.32, 0.06, 0.18, GILT, 12)
    pinnacle(e, 0, ridge - 0.5, 0.24, 3.2)


def front(name, at, angle=0):
    e = Elevation(name, at, angle)
    holes = [opening(0, 0, 5, 2.35), circle(0, 17.7, 4.58, 60)]
    # A thin sill under the opening keeps the boundary simple.
    e.panel(STONE, rectangle(0, -0.20, 14, 25.6), 0, 1.2, holes)
    portal(e, 0, 0, 2.35, 5, True)
    for hand in (-1, 1):
        lancet(e, hand * 5.4, 1.7, 6.6, 0.71, 0.2)
        for i in (5.4, 6.35):
            lancet(e, hand * i, 13, 19.8, 0.32, 0.19)
    for h in [9, 23.6]:
        e.block("course", 0, h, -0.22, 14, h + 0.28, 1.3)
        e.block(EDGE, 0, h + 0.26, -0.22, 14, h + 0.46, 1.68)
    for i in range(-5, 6):
        x = i * 1.17
        e.block(DARK, x, 9.48, 0.02, 1.06, 11.75, 0.12)
        surround(e, x, 9.4, 11.05, 0.47, 0.35, 0.096)
        e.block(STONE, x, 9.66, 0.27, 0.32, 10.86, 0.26)
        e.block(EDGE, x, 10.87, 0.26, 0.39, 11.17, 0.36)
    rose(e, 17.7, 4.68, 0.18)
    for i in range(-9, 10):
        x = i * 0.72
        ring(e, x, 24.61, 0.34, 0.092, 0.44, EDGE, 10)
    e.block(EDGE, 0, 24.95, -0.09, 14, 25.29, 1.12)
    gable(e, 7.48, 25.28, 33.5)
    yield from e.parts()


def spire(e, x, y, z, r, h, sides=8):
    def row(height, radius):
        return [(a, y + height, b) for a, b in circle(x, z, radius, sides)]

    for low, high, w, t, m in [
        (0, 0.10, 1, 0.81, LEAD),
        (0.10, 0.15, 0.81, 0.82, "copper"),
        (0.15, 1, 0.82, 0.013, SLATE),
    ]:
        bottom = row(low * h, r * w)
        top = row(high * h, r * t)
        for i in range(sides):
            e.face(m, bottom[i], bottom[i - 1], top[i - 1], top[i])
            e.rod("copper", bottom[i], top[i], 0.052)
    for i in range(1, 6):
        t = 0.16 + i * 0.116
        belt = row(t * h, r * ((1 - t) * 0.95 + 0.028))
        for j in range(sides):
            e.rod(LEAD, belt[j - 1], belt[j], 0.06)
    # Small steep vents straddle alternate seams above the flared skirt.
    for a, b in circle(x, z, r * 0.705, 4):
        e.block(LEAD, a, y + 0.13 * h, b, 1.39, y + 0.245 * h, 1.39)
        e.block("copper", a, y + 0.245 * h, b, 1.68, y + 0.355 * h, 1.68, (0.07, 0.07))
        e.block(GILT, a, y + 0.352 * h, b, 0.094, y + 0.39 * h, 0.094)
        for side in (-1, 1):
            e.block(DARK, a + 0.68 * side, y + 0.155 * h, b, 0.08, y + 0.235 * h, 0.92)
            e.block(DARK, a, y + 0.155 * h, b + 0.68 * side, 0.92, y + 0.235 * h, 0.08)
    e.block(GILT, x, y + h - 0.2, z, 0.16, y + h + 1.9, 0.16)
    e.block(GILT, x, y + h + 1, z, 1.27, y + h + 1.17, 0.16)


def tower(name, x):
    centre = (x, 0, -3.2)
    e = Elevation(name + ".core", centre)
    e.block(STONE, 0, 0, 0, 8.28, 27, 8.28)
    for level in [1, 10.6, 19.7, 26.35, 35.3, 36.7]:
        e.block("course", 0, level - 0.29, 0, 8.6, level, 8.6)
        e.block(EDGE, 0, level, 0, 9.04, level + 0.32, 9.04)
        e.block(STONE, 0, level + 0.32, 0, 8.72, level + 0.54, 8.72)
    for hand in (-1, 1):
        for corner in (-1, 1):
            a, b = hand * 3.8, corner * 3.8
            for lo, hi, w in [(0, 11, 2.22), (11, 20, 1.76), (20, 27, 1.53), (27, 37, 1.14)]:
                e.block(STONE, a, lo, b, w, hi, w)
                e.block(EDGE, a, hi - 0.4, b, w + 0.26, hi, w + 0.26)
                e.block("course", a, lo + 0.15, b, w + 0.16, lo + 0.41, w + 0.16)
                e.block(EDGE, a + hand * w * 0.31, lo, b + corner * w * 0.31, w * 0.47, hi, w * 0.47)
            pinnacle(e, a, 36.85, b, 7.2)
    # Eaves and louvred dormers break the transition from square to octagon.
    for side in (-1, 1):
        for corner in (-1, 1):
            e.block("course", side * 3.55, 0, corner * 4.34, 1.97, 0.95, 2.82)
            e.block(STONE, side * 3.55, 0.95, corner * 4.34, 1.76, 8.39, 2.31)
            e.block(EDGE, side * 3.55, 8.39, corner * 4.34, 1.85, 8.68, 2.69)
            e.block(STONE, side * 3.55, 8.68, corner * 4.34, 1.67, 10.8, 2.44, (1.13, 0.54))
    # Cast bells hang inside the four open faces of each belfry.
    e.block("shadow", 0, 32.68, 0, 7.8, 33.03, 0.68)
    for hand in (-1, 1):
        profile = [
            (0, 0),
            (0, 310),
            (120, 450),
            (410, 560),
            (1180, 710),
            (1750, 965),
            (1920, 1100),
            (2020, 1100),
            (2020, 981),
            (1660, 775),
            (470, 420),
            (175, 0),
        ]
        yield turn(
            f"{name}.bell{hand}",
            GILT,
            (1000 * (x + hand * 1.42), 32700, -3200),
            profile,
            axis="down",
            steps=24,
        )
        e.block("course", hand * 1.42, 30.27, 0, 0.15, 32.59, 0.15)
        e.block(GILT, hand * 1.42, 30.13, 0, 0.32, 30.46, 0.32)
    spire(e, 0, 37, -0.02, 4.62, 18.3 if x > 0 else 14.5)
    yield from e.parts()
    for side in range(4):
        face = Elevation(f"{name}.wall{side}", centre, 90 * side)
        z = 4.15
        if side == 0:
            portal(face, 0, z, 1.68, 4.5)
        elif side in (1, 3):
            lancet(face, 0, 2.2, 7.1, 1.6, z + 0.21)
        for i in (-1, 1):
            lancet(face, 1.4 * i, 12, 17, 1.04, z + 0.21)
            lancet(face, 1.4 * i, 21, 24.7, 0.97, z + 0.21)
        cuts = [opening(i * 1.42, 27.55, 32.75, 1.15) for i in (-1, 1)]
        face.panel(STONE, rectangle(0, 26.8, 8.25, 8.5), z, 0.61, cuts)
        for i in (-1, 1):
            lancet(face, 1.42 * i, 27.55, 32.75, 1.15, z, False)
        for j in [-1, 1]:
            # Slender engaged shafts continue into the spire gallery.
            for x0, start, end, zz in [
                (3.55, 0.6, 8.2, 5.5),
                (3.56, 11.3, 19.55, 4.72),
                (3.56, 20.5, 25.92, 4.6),
                (3.61, 27.3, 34.9, 4.38),
            ]:
                for delta in [-0.26, 0.26]:
                    face.block(EDGE, x0 * j + delta, start, zz, 0.15, end, 0.21)
                for h in (start, end - 0.35):
                    face.block("course", j * x0, h, zz, 0.84, h + 0.19, 0.38)
                    face.block(EDGE, j * x0, h + 0.18, zz, 0.91, h + 0.32, 0.42)
        for i in range(-5, 6):
            ring(face, 0.665 * i, 36.22, 0.315, 0.088, z + 0.24, EDGE, 12)
        face.block("shadow", 0, 35.79, z - 0.064, 7.62, 36.53, 0.20)
        for i in (-1, 0, 1):
            pinnacle(face, 2.03 * i, 36.98, 3.62, 3.53)
        for i in [-1, 1]:
            face.block(STONE, 1.9 * i, 37.12, 3.18, 0.99, 38.43, 0.82)
            face.block(SLATE, 1.9 * i, 38.43, 3.18, 1.25, 40.11, 1.02, (0.06, 0.36))
            face.block(DARK, 1.9 * i, 37.54, 3.63, 0.51, 38.21, 0.15)
        yield from face.parts()


def roof(e, length, half_width=7.4):
    # Gables sit at local Z zero and -length. Caps cover the joints between bays.
    for side in (-1, 1):
        foot = (side * half_width, 25.24)
        for i in range(4):
            a = i * length / 4
            b = (i + 1) * length / 4
            panel = [(0, 33.46, -a), (*foot, -a), (*foot, -b), (0, 33.46, -b)]
            e.face(SLATE, *(panel if side > 0 else reversed(panel)))
            e.rod(LEAD, (0, 33.45, -b), (*foot, -b), 0.076)
        # Lead dormers rise above the lower roof seam.
        for j in range(round(length / 6)):
            z = -3 - j * 6
            e.block(LEAD, side * 5.57, 26.62, z, 2.32, 28.05, 1.81)
            e.block("copper", side * 5.57, 28.05, z, 2.57, 29.55, 2.01, (1.42, 0.06))
            e.block(DARK, side * 6.72, 26.99, z, 0.1, 27.84, 1.3)
            for d in (-0.63, 0, 0.63):
                e.block(EDGE, side * 6.78, 26.91, z + d, 0.09, 27.88, 0.09)
        for i in range(1, 7):
            t = i / 7
            e.rod(
                "copper",
                (foot[0] * t, 33.47 - t * 8.22, 0),
                (foot[0] * t, 33.47 - t * 8.22, -length),
                0.045,
            )
    e.block(LEAD, 0, 33.39, -length / 2, 0.42, 33.81, length)
    for i in range(round(length / 1.5)):
        pinnacle(e, 0, 33.77, -(i + 0.5) * 1.5, 0.91)


def flyer(name, at, side):
    # Local X points out across the aisle. Two bands bridge the open space.
    e = Elevation(name, at, 0 if side == 1 else 180)
    for lo, hi, w in [(0, 8.2, 2.7), (8.2, 12.8, 2.32), (12.8, 15.3, 1.94)]:
        e.block(STONE, 14.22, lo, 0, w, hi, 1.69)
        e.block("course", 14.22, lo, 0, w + 0.17, lo + 0.42, 1.9)
        e.block(EDGE, 14.22, hi - 0.36, 0, w + 0.4, hi, 2.03)
        e.block(EDGE, 14.22 + w / 2, lo, 0, 0.32, hi, 0.78)
        for s in (-1, 1):
            e.block(EDGE, 14.22 + w / 2 - 0.14, lo, 0.67 * s, 0.62, hi, 0.25)
            e.block("course", 14.22, hi - 0.88, 0.84 * s, w, hi - 0.59, 0.182)
    pinnacle(e, 14.2, 15.26, 0, 5.62)
    e.block(STONE, 7.1, 9, 0, 1.48, 24.92, 1.22)
    e.block(EDGE, 7.15, 22.54, 0, 1.66, 23, 1.41)
    pinnacle(e, 7.24, 24.88, 0, 3.2)
    yield from e.parts()
    for hand in (-1, 1):
        # Blind paired arches recessed between the dressed edges of the pier.
        cheek = Elevation(
            f"{name}.cheek{hand}", (14.22 * side, 0, at[2] + hand * 0.84), 0 if hand > 0 else 180
        )
        for x in (-0.45, 0.45):
            cheek.block("course", x, 1.14, 0.018, 0.61, 6.13, 0.055)
            surround(cheek, x, 1.1, 6.1, 0.35, 0.109, 0.09)
            ring(cheek, x, 6.95, 0.315, 0.089, 0.105, EDGE, 12)
        yield from cheek.parts()
    archwork = Elevation(name + ".arch", at, 0 if side == 1 else 180)
    for h in (16.25, 21.05):

        def curve(width, h=h):
            return [
                (7.58 + 6.14 * sin(i * pi / 24), h + width - 6.54 * (1 - cos(i * pi / 24)))
                for i in range(13)
            ]

        archwork.band(STONE, curve(0.12), curve(-0.76), 0.45, 0.90)
        archwork.band(EDGE, curve(0.30), curve(0.09), 0.55, 1.1)
        archwork.rod("course", (7.51, h + 0.53, 0), (13.53, h - 3.78, 0), 0.28)
    yield from archwork.parts()


def bay(name, z):
    e = Elevation(name + ".roof", (0, 0, z))
    roof(e, PITCH)
    yield from e.parts()
    for hand in (-1, 1):
        wall = Elevation(f"{name}.side{hand}", (6.82 * hand, 0, z - PITCH / 2), hand * 90)
        wall.panel(
            STONE,
            rectangle(0, 0, PITCH, 25.24),
            0,
            0.86,
            [opening(0, 14.24, 20.03, 1.91), opening(0, 0.11, 6.8, 2.35)],
        )
        lancet(wall, 0, 14.24, 20.03, 1.91, 0)
        surround(wall, 0, 0.08, 6.8, 2.35, 0.04, 0.24)
        for high in (11.1, 13.72, 23.86, 24.85):
            wall.block(EDGE, 0, high, -0.25, PITCH, high + 0.24, 1.32)
        for i in range(-3, 4):
            wall.block("course", i * 0.76, 24.1, 0.06, 0.35, 24.87, 0.7)
        yield from wall.parts()
        aisle = Elevation(f"{name}.aisle{hand}", (12.45 * hand, 0, z - PITCH / 2), hand * 90)
        aisle.panel(STONE, rectangle(0, 0, PITCH, 10.22), 0, 0.9, [opening(0, 1.81, 6.31, 1.78)])
        lancet(aisle, 0, 1.81, 6.31, 1.78, 0)
        for y in (0.1, 1.25, 9.59, 10.05):
            aisle.block(EDGE, 0, y, -0.32, 6, y + 0.24, 1.5)
        for i in range(3):
            x = -3 + i * 2
            aisle.face(
                SLATE, (x, 10.32, 0.38), (x + 2, 10.32, 0.38), (x + 2, 13.51, -5.79), (x, 13.51, -5.79)
            )
            aisle.rod(LEAD, (x, 10.31, 0.4), (x, 13.6, -5.7), 0.065)
        yield from aisle.parts()
        yield from flyer(f"{name}.pier{hand}", (0, 0, z - PITCH), hand)


def crossing(z):
    e = Elevation("east.lantern", (0, 0, z))
    e.block(STONE, 0, 24.5, 0, 12.4, 35.25, 12.42)
    e.block(EDGE, 0, 34.8, 0, 13.26, 35.33, 13.26)
    for i in (-1, 1):
        for j in (-1, 1):
            e.block(STONE, i * 5.7, 0, j * 5.7, 1.41, 36, 1.46)
            pinnacle(e, i * 5.7, 35.29, j * 5.7, 6.2)
    spire(e, 0, 37.25, 0, 6.92, 22)
    e.block(LEAD, 0, 35.33, 0, 12.25, 37.35, 12.25, (9.6, 9.6))
    yield from e.parts()
    for j in range(4):
        wall = Elevation(f"east.lantern{j}", (0, 0, z), 90 * j)
        for k in range(-2, 3):
            lancet(wall, 2.02 * k, 30.15, 33.1, 0.64, 6.40)
        yield from wall.parts()
    for side in (-1, 1):
        name = f"east.transept{side}"
        yield from front(name, (24 * side, 0, z), side * 90)
        arm = Elevation(name + ".roof", (24 * side, 0, z), side * 90)
        roof(arm, 18)
        yield from arm.parts()
        for hand in (-1, 1):
            wall = Elevation(f"{name}.flank{hand}", (side * 15.5, 0, z + hand * 6.93), 90 - 90 * hand)
            wall.block(STONE, 0, 0, -0.52, 17, 25, 1)
            for x in (-6, 0, 6):
                lancet(wall, x, 13.66, 20.13, 1.83, 0.18)
                lancet(wall, x, 2.02, 7.2, 1.45, 0.18)
            for x in (-8.12, -3, 3, 8.12):
                wall.block(STONE, x, 0, 0.01, 1.16, 25.1, 1.66)
                for y in (1, 11.7, 22.4, 24.86):
                    wall.block(EDGE, x, y, 0.01, 1.54, y + 0.34, 1.89)
                pinnacle(wall, x, 25, 0.12, 4.8)
            for y in (1, 11.7, 24.32):
                wall.block("course", 0, y, -0.03, 17, y + 0.36, 1.24)
            yield from wall.parts()


def assemble(count):
    yield from front("west.front", (0, 0, 0))
    for hand in (-1, 1):
        yield from tower(f"west.tower{hand}", hand * 11.15)
    cap = Elevation("west.roof")
    roof(cap, 6)
    yield from cap.parts()
    for i in range(count):
        yield from bay(f"nave.{i}", -6 - i * PITCH)
    centre = -12 - count * PITCH
    yield from crossing(centre)
    for i in range(2):
        yield from bay(f"east.choir{i}", centre - 6 - i * PITCH)
    yield from front("east.end", (0, 0, centre - 18), 180)
    for hand in (-1, 1):
        end = Elevation(f"east.return{hand}", (hand * 9.72, 0, centre - 18), 180)
        end.block(STONE, 0, 0, -0.34, 5.49, 10.25, 0.71)
        end.face(STONE, (-2.73, 10.23, 0), (2.73, 10.23, 0), (hand * 2.73, 13.46, 0))
        lancet(end, 0, 1.81, 6.31, 1.71, 0.23)
        yield from end.parts()
    floor = Elevation("paving")
    for layer in range(4):
        floor.block(
            EDGE,
            0,
            -0.92 + layer * 0.18,
            1.66,
            32.8 - layer * 0.6,
            -0.74 + layer * 0.18,
            5.36 - layer * 0.8,
        )
    # The transept steps travel with its doorways. The long plinth stretches.
    steps = Elevation("paving", (0, 0, centre))
    for hand in (-1, 1):
        for layer in range(4):
            steps.block(
                STONE,
                hand * (24 + 1.62),
                -0.92 + layer * 0.18,
                0,
                5.3 - layer * 0.8,
                -0.74 + layer * 0.18,
                16.8 - layer * 0.61,
            )
    yield from steps.parts()
    floor.block("shadow", 0, -0.92, (centre - 18) * 0.5, 31.89, -0.30, 19.7 - centre)
    floor.block("shadow", 0, -0.93, centre, 51.1, -0.316, 16.5)
    floor.block("course", 0, -0.31, (centre - 18) * 0.5, 29.5, 0, 18 - centre)
    floor.block("course", 0, -0.32, centre, 49.1, -0.012, 15.4)
    yield from floor.parts()


def inspect(model, receipt, count):
    """Sample delivered stone at both bearings, in millimetres."""
    parts = dict(geometry(model, receipt))
    for prefix, x, y in [
        ("west.front", 0, 1800),
        ("west.tower1", 12970, 29600),
        ("west.tower-1", -9330, 29600),
    ]:
        surface = tree(np.concatenate([v for k, v in parts.items() if k.startswith(prefix + ".")]))
        if surface.ray_cast((x, y, 3000), (0, 0, -1), 5000)[0] is not None:
            raise ValueError(f"{prefix} blocked at {x}, {y} mm. Clear the opening.")

    seats = []
    for i in range(count + 2):
        bay_name = f"nave.{i}" if i < count else f"east.choir{i - count}"
        line = -6 - (i + 1) * PITCH - (12 if i >= count else 0)
        for side in (-1, 1):
            name = f"{bay_name}.pier{side}"
            pier = tree(parts[name + ".ashlar"])
            bridge = tree(parts[name + ".arch.ashlar"])
            for height in (16250, 21050):
                for y, start in [(height - 330, 6000), (height - 6870, 15800)]:
                    seat = probe(
                        pier, bridge, (side * start, y, line * 1000), (side * 10000, y, line * 1000)
                    )
                    if seat is None:
                        raise ValueError(f"{name} missing stone at {y} mm. Restore the landing.")
                    depth = -seat.gap
                    if not 200 <= depth <= 800:
                        raise ValueError(
                            f"{name} seat {depth:.1f} mm at {y} mm. Reseat arch 200 to 800 mm into pier."
                        )
                    seats.append(depth)
    print(f"{len(seats)} bearing samples, inset {min(seats):.1f} to {max(seats):.1f} mm")


def draw(folder, count, unseat):
    parts = list(assemble(count))
    if unseat:
        arch = next(p for p in parts if p.name == "nave.0.pier1.arch.ashlar")
        arch.at = (-540, 0, arch.at[2])
    mounts = {"door": (0, 0, 0), "crossing": (0, 0, (-12 - PITCH * count) * 1000)}
    model, receipt = encode(parts, mounts, "close", palette=PAINT)
    inspect(model, receipt, count)
    write_pack(folder, "cathedral", {"close": (model, receipt)})
    print(len(parts), "parts,", len(model), "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edit", action="store_true")
    parser.add_argument(
        "--unseat", action="store_true", help="Displace one arch to exercise the bearing check"
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    draw(args.folder, 7 if args.edit else 5, args.unseat)
