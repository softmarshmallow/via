"""Bellport kit. A frame faces local south, with width along east and depth north."""

import hashlib
import json
from math import atan2, cos, degrees, dist, hypot, pi, radians, sin


def clean(v):
    return round(v, 5)


class Scene:
    def __init__(self):
        self.groups = {}
        self.signs = []
        self.lamps = []
        self.profiles = {}

    def at(self, name, x, y, z, angle=0):
        return Frame(self, name, (x, y, z), angle)


class Frame:
    def __init__(self, scene, name, origin, angle):
        self.s, self.name = scene, name
        self.o, self.angle = origin, angle
        self.a, self.b = cos(radians(angle)), sin(radians(angle))
        self.parts = scene.groups.setdefault(name, {})

    def world(self, p):
        x, y, z = p
        return [
            clean(self.o[0] + self.a * x - self.b * y),
            clean(self.o[1] + self.b * x + self.a * y),
            clean(self.o[2] + z),
        ]

    def child(self, name, x, y, z=0, turn=0):
        return Frame(
            self.s, self.name + "/" + name, self.world((x, y, z)), self.angle + turn
        )

    def sign(self, text, p, size=0.17, tint="cream"):
        self.s.signs.append([text, *self.world(p), self.angle, size, tint])

    def light(self, p, reach=4, energy=1.5):
        self.s.lamps.append([*self.world(p), reach, energy])

    def box(
        self, name, mat, p, size, solid=False, turn=0, pitch=0, roll=0, shape="block"
    ):
        if name in self.parts or min(size) <= 0:
            raise ValueError(
                f"{self.name}/{name}: duplicate member or empty size {size}"
            )
        self.parts[name] = [
            shape,
            mat,
            *self.world(p),
            *map(clean, size),
            clean(self.angle + turn),
            clean(pitch),
            clean(roll),
            int(solid),
        ]

    def beam(
        self, name, mat, start, end, width, height=None, solid=False, shape="block"
    ):
        x, y, z = (q - p for p, q in zip(start, end))
        self.box(
            name,
            mat,
            tuple((p + q) / 2 for p, q in zip(start, end)),
            (dist(start, end), width, height or width),
            solid,
            degrees(atan2(y, x)),
            roll=degrees(atan2(z, hypot(x, y))),
            shape=shape,
        )

    def post(self, name, mat, x, y, z, radius, height, solid=False, shape="round"):
        self.box(
            name,
            mat,
            (x, y, z + height / 2),
            (radius * 2, radius * 2, height),
            solid,
            shape=shape,
        )

    def prism(self, name, mat, outline, depth, y=0, *, flat=False):
        # Convex section in front elevation. Reuse the same mesh at every matching bay.
        x0, z0 = outline[0]
        key = tuple((clean(x - x0), clean(z - z0)) for x, z in outline)
        if key not in self.s.profiles:
            # A new earlier cut must not renumber unrelated later mesh stock.
            values = [[float(n) if n else 0.0 for n in pair] for pair in key]
            self.s.profiles[key] = (
                "section" + hashlib.sha256(json.dumps(values).encode()).hexdigest()[:20]
            )
        self.box(
            name,
            mat,
            (x0, z0, y) if flat else (x0, y, z0),
            (1, depth, 1),
            pitch=-90 if flat else 0,
            shape=self.s.profiles[key],
        )

    def wedge(self, name, mat, spring, angle, sweep, inner, outer, depth, y=0):
        # Index the cut once in its radial frame, then turn each instance.
        self.prism(
            name,
            mat,
            [
                (inner, 0),
                (outer, 0),
                (outer * cos(sweep), outer * sin(sweep)),
                (inner * cos(sweep), inner * sin(sweep)),
            ],
            depth,
            y,
        )
        row = self.parts[name]
        row[2:5] = self.world((inner * cos(angle), y, spring + inner * sin(angle)))
        row[10] = clean(degrees(angle))

    def rope(self, name, mat, a, b, sag, width=0.035, steps=10):
        def point(t):
            return (
                a[0] + t * (b[0] - a[0]),
                a[1] + t * (b[1] - a[1]),
                a[2] + t * (b[2] - a[2]) - 4 * sag * t * (1 - t),
            )

        for i in range(steps):
            self.beam(
                f"{name}{i}", mat, point(i / steps), point((i + 1) / steps), width
            )

    def rail(self, key, a, b, mat="iron", h=1.03, spacing=0.36, posts=True):
        n = max(1, round(dist(a, b) / spacing))
        for i in range(0 if posts else 1, n + int(posts)):
            p = [v + (w - v) * i / n for v, w in zip(a, b)]
            r = 0.105 if i in (0, n) else 0.042
            self.box(f"{key}_bar{i}", mat, (*p[:2], p[2] + h / 2), (r, r, h))
        for i, d in enumerate((0.16, h)):
            self.beam(
                f"{key}_bar_{i}", mat, (*a[:2], a[2] + d), (*b[:2], b[2] + d), 0.08
            )
        self.beam(
            key + "_stop",
            "proxy",
            (*a[:2], a[2] + 0.49),
            (*b[:2], b[2] + 0.49),
            0.1,
            0.94,
            True,
        )
        return tuple(self.world((*p[:2], p[2] + h)) for p in (a, b))

    def stairs(self, key, x, y, z, w, run, rise, n, rails=True, *, flush=False):
        """Treads own the visual surface. A continuous inclined collision proxy meets both floors."""
        for i in range(n):
            y1 = y + run * (i + 0.5) / n
            top = z + rise * (i + 1) / n
            self.box(f"{key}_t{i}", "ashlar", (x, y1, top - 0.16), (w, run / n, 0.32))
            self.box(
                f"{key}_lip{i}",
                "sand",
                (x, y1 - run / n / 2 - 0.025, top - 0.04),
                (w + 0.04, 0.05, 0.08),
            )
        angle = atan2(rise, run)
        centre = (x, y + run / 2, z + rise / 2 - 0.08 / cos(angle))
        if flush:
            # Move the centre along the normal so the upper corners meet both gates.
            centre = (x, y + run / 2 + 0.08 * sin(angle), z + rise / 2 - 0.08 * cos(angle))
        self.box(
            key + "_slope",
            "proxy",
            centre,
            (w, hypot(run, rise), 0.16),
            True,
            pitch=degrees(angle),
        )
        seats = {}
        for side in (-1, 1):
            u = x + side * (w / 2 - 0.09)
            a, b = (u, y, z), (u, y + run, z + rise)
            self.beam(
                f"{key}_string{side}",
                "oak",
                (u, y, z - 0.21),
                (u, y + run, z + rise - 0.21),
                0.15,
                0.32,
            )
            if rails:
                if flush:
                    # The inclined stop projects past its centre line on both ends.
                    inset = 0.25
                    dz = inset * rise / run
                    a, b = (u, y + inset, z + dz), (u, y + run - inset, z + rise - dz)
                seats[side] = self.rail(f"{key}_{side}", a, b, spacing=0.67)
        return seats


def arch(f, radius, spring, depth, band, mat="ashlar", fill=None, count=13, y=0):
    """Individual voussoirs with a true open intrados. End piers are supplied by the caller."""
    for i in range(count):
        a, b = pi * i / count, pi * (i + 1) / count

        def arc(t, r):
            return (cos(t) * r, spring + sin(t) * r)

        rim = radius + band
        f.wedge(
            f"stone{i}",
            ("sand" if i % 4 == 2 else mat),
            spring,
            a,
            b - a,
            radius,
            rim,
            depth + (0.12 if i == count // 2 else 0),
            y,
        )
        if fill:
            u, v = arc(a, rim), arc(b, rim)
            f.prism(f"haunch{i}", mat, [u, (u[0], fill), (v[0], fill), v], depth, y)


def column(f, x, y, h, r=0.27):
    f.post("shaft", "travertine", x, y, 0.36, r, h - 0.8, True)
    for i, (level, width, d) in enumerate(
        (
            (0, 1.52, 0.25),
            (0.25, 1.3, 0.12),
            (h - 0.48, 1.12, 0.12),
            (h - 0.36, 1.32, 0.2),
            (h - 0.16, 1.65, 0.16),
        )
    ):
        f.post(
            "ring" + str(i),
            "sand",
            x,
            y,
            level,
            r * width,
            d,
            shape="block" if i in (0, 4) else "round",
        )


def lamp(f, x, y, z, lit=False):
    f.box("arm", "iron", (x, y + 0.25, z + 0.4), (0.06, 0.66, 0.065))
    f.beam("bracket", "iron", (x, y + 0.56, z + 0.07), (x, y + 0.04, z + 0.43), 0.045)
    f.post("hood", "iron", x, y, z + 0.21, 0.23, 0.18, shape="spire")
    f.post("glass", "glow", x, y, z - 0.18, 0.144, 0.39)
    f.post("shoe", "iron", x, y, z - 0.24, 0.18, 0.07)
    for i in (-1, 1):
        f.box(str(i), "iron", (x + i * 0.13, y - 0.06, z), (0.025, 0.025, 0.42))
    mount = f.child("finish", x, y, z)
    mount.post("stem", "brass", 0, 0, 0.28, 0.049, 0.25)
    for k, h in enumerate((-0.215, -0.14, 0.161, 0.234)):
        mount.post(
            "ring" + str(k), "brass" if k in (0, 3) else "iron", 0, 0, h, 0.179, 0.029
        )
    for k in range(6):
        a = k * pi / 3
        mount.post(
            f"bar{k}", "iron", 0.149 * cos(a), 0.149 * sin(a), -0.14, 0.012, 0.312
        )
    mount.post("button", "brass", 0, 0, -0.297, 0.071, 0.104, shape="fruit")
    mount.box("plate", "iron", (0, 0.521, 0.193), (0.25, 0.146, 0.566))
    mount.box("backer", "brass", (0, 0.444, 0.211), (0.194, 0.036, 0.451))
    mount.beam("knee", "iron", (0, 0.474, -0.067), (0, 0.158, 0.382), 0.039)
    if lit:
        f.light((x, y - 0.12, z), 4, 0.74)


def canopy(f, w, d, z, color="red"):
    # A scalloped valance, sun-faded stripes and bent knee braces.
    n = max(3, round(w / 0.43))
    for i in range(n):
        x = w * ((i + 0.5) / n - 0.5)
        m = color if i % 3 != 1 else ("madder" if color == "red" else "sand")
        f.box(
            f"strip{i}",
            m,
            (x, -d / 2, z + 0.26),
            (w / n, hypot(d, 0.52), 0.055),
            pitch=degrees(atan2(0.52, d)),
        )
        f.box(f"flap{i}", m, (x, -d, z - 0.11), (w / n, 0.06, 0.23))
        f.box(f"hem{i}", m, (x, -d, z - 0.21), (w / n, 0.064, 0.2), shape="fruit")
        f.box(f"stitch{i}", "gold", (x, -d - 0.032, z - 0.145), (w / n, 0.012, 0.026))
    for i in (-1, 1):
        x = i * (w / 2 - 0.13)
        f.beam(f"brace{i}", "oak", (x, -0.04, z - 0.46), (x, -d + 0.1, z - 0.05), 0.074)
    f.box("spar", "oak", (0, -d, z - 0.045), (w + 0.24, 0.095, 0.095))


def pot(f, x, y, z, r=0.26, leaf=True):
    f.post("jar", "clay", x, y, z, r, r * 1.7, shape="fruit")
    f.post("lip", "orange", x, y, z + 1.35 * r, r * 0.85, 0.14 * r)
    f.post("soil", "soil", x, y, z + 1.49 * r, r * 0.73, 0.05 * r)
    if leaf:
        for j in range(8):
            t = j * 2.4
            f.box(
                f"leaf{j}",
                ("leaf", "pine", "olive")[j % 3],
                (
                    x + cos(t) * r * 0.55,
                    y + sin(t) * r * 0.55,
                    z + r * (2.1 + j % 3 * 0.2),
                ),
                (r * 0.6, r * 0.26, r * 2.1),
                turn=degrees(t),
                roll=-30 - j % 4 * 8,
                shape="fruit",
            )


def crate(f, x, y, z, w=0.9, h=0.64, goods=None):
    f.box("case", "timber", (x, y, z + h / 2), (w, 0.72, h), True)
    for i in (-1, 1):
        for j in (-1, 1):
            f.box(
                f"l{i}{j}",
                "oak",
                (x + i * w * 0.45, y + j * 0.36, z + h * 0.5),
                (0.077, 0.07, h + 0.08),
            )
        f.box(f"rim{i}", "oak", (x, y + i * 0.36, z + h), (w, 0.06, 0.14))
    f.beam(
        "brace",
        "sand",
        (x - w * 0.4, y - 0.4, z + 0.04),
        (x + w * 0.4, y - 0.4, z + h - 0.04),
        0.038,
        0.066,
    )
    if goods:
        for i in range(4):
            for j in range(3):
                f.post(
                    f"fruit{i}{j}",
                    goods,
                    x + w * (i - 1.5) / 4,
                    y + (j - 1) * 0.19,
                    z + h - 0.025,
                    min(0.105, w / 9),
                    0.19 + 0.033 * ((i + j) % 3),
                    shape="fruit",
                )
