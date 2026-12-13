"""Deterministic alpine trees in metres. Local +Z is up, with the ground at zero."""

from math import cos, sin, sqrt, tau
from random import Random

TURN = tau * (3 - sqrt(5)) / 2
BARK = (0.105, 0.058, 0.033)
ASPEN_BARK = (0.52, 0.425, 0.302)
# Height, radius, first branch, descending pitch, mature needles and new growth.
NEEDLES = {
    "spruce": (14.6, 2.95, 2.2, 1.12, (0.017, 0.091, 0.063), (0.119, 0.322, 0.126)),
    "fir": (13.1, 2.89, 1.8, 0.61, (0.012, 0.068, 0.066), (0.088, 0.256, 0.188)),
    "larch": (13.8, 2.87, 3.1, 0.77, (0.291, 0.061, 0.012), (0.917, 0.369, 0.036)),
}
GOLD = ((0.83, 0.305, 0.012), (0.97, 0.575, 0.023), (0.94, 0.685, 0.064))
BRUSH = ((0.109, 0.183, 0.048), (0.293, 0.351, 0.059), (0.444, 0.421, 0.081))


def tint(rgb, value):
    return tuple(min(1.0, c * value) for c in rgb)


def blend(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def offset(p, angle, reach, rise, side=0.0):
    x, y, z = p
    c, s = cos(angle), sin(angle)
    return x + reach * c - side * s, y + reach * s + side * c, z + rise


def wood(mesh, rng, path, colour, sides=5):
    """Join tapered stem sections with longitudinal strips of bark."""
    grain = [rng.uniform(0.67, 1.18) for _ in range(sides)]
    previous = None
    for center, radius in path:
        ring = [offset(center, tau * i / sides, radius, 0) for i in range(sides)]
        if previous:
            for i, point in enumerate(previous):
                j = (i + 1) % sides
                mesh.face(tint(colour, grain[i]), (point, previous[j], ring[j], ring[i]))
        previous = ring
    mesh.face(colour, previous)


def bough(mesh, rng, root, angle, reach, width, fall, colour):
    """A ridged central spray with a crooked tip and five pendant branchlets."""
    bend = rng.uniform(-0.27, 0.27) * width
    shoulder = offset(root, angle, reach * 0.37, 0.33 * width)
    tip = offset(root, angle, reach, -fall + 0.15 * width, bend)
    outline = [root]
    for sign in (-1, 1):
        wing = []
        for t, spread in ((0.29, 0.87), (0.61, 0.79), (0.81, 0.37)):
            drop = -fall * t - rng.uniform(0.08, 0.33) * width
            side = sign * spread * width * rng.uniform(0.79, 1.12) + t * bend
            wing.append(offset(root, angle, t * reach, drop, side))
        if sign < 0:
            outline.extend(wing)
            outline.append(tip)
        else:
            outline.extend(reversed(wing))
    underside = offset(root, angle, reach * 0.46, -fall * 0.51 - width * 0.58)
    for i, p in enumerate(outline):
        q = outline[(i + 1) % len(outline)]
        mesh.face(tint(colour, rng.uniform(0.84, 1.14)), (p, q, shoulder))
        mesh.face(tint(colour, 0.53), (q, p, underside))
    for i in range(5):
        sign = 1 if i % 2 else -1
        t = rng.uniform(0.09, 0.18) + 0.134 * i
        axis = angle + sign * rng.uniform(0.48, 1.22)
        base = offset(root, angle, t * reach, -fall * t, t * bend + sign * 0.25 * width)
        size = width * rng.uniform(0.64, 1.08) * (1.14 - 0.4 * t)
        a = offset(base, axis, 0.44 * size, -0.17 * size, -0.35 * size)
        b = offset(base, axis, 0.45 * size, -0.21 * size, 0.34 * size)
        end = offset(base, axis, size, -rng.uniform(0.41, 0.96) * size)
        ridge = offset(base, axis, size * 0.53, 0.08 * size)
        shade = tint(colour, rng.uniform(0.89, 1.28))
        mesh.face(shade, (base, a, ridge))
        mesh.face(shade, (a, end, ridge))
        mesh.face(tint(shade, 0.8), (end, b, ridge))
        mesh.face(tint(shade, 0.8), (b, base, ridge))


def conifer(name, mesh, rng):
    height, radius, start, pitch, dark, light = NEEDLES[name]
    tilt = rng.uniform(0, tau)

    def axis(z):
        t = max(0, z / height)
        return offset((0, 0, z), tilt, 0.39 * t * t, 0, 0.105 * sin(7 * t))

    stem = [(-1.8, 0.27), (0.18, 0.24), (2.9, 0.16), (7.3, 0.11), (11, 0.07), (height, 0.014)]
    wood(mesh, rng, [(axis(z), r) for z, r in stem], BARK, 7)
    count = {"spruce": 99, "fir": 94, "larch": 80}[name]
    for i in range(count):
        t = (i + rng.uniform(0, 0.7)) / count
        z = start + t * (height - start)
        bearing = i * TURN + rng.uniform(-0.21, 0.21)
        spread = (1 - t) ** (0.64 if name == "fir" else 0.79)
        reach = radius * spread * rng.uniform(0.84, 1.13) + 0.065
        width = (0.91 if name == "larch" else 1.02) * spread + 0.085
        fall = pitch * spread * rng.uniform(0.55, 1.37) - 0.35 * t
        colour = blend(dark, light, 0.13 + 0.59 * t + 0.25 * rng.random())
        bough(mesh, rng, axis(z), bearing, reach, width, fall, tint(colour, rng.uniform(0.78, 1.15)))


def cluster(mesh, rng, center, radius, height, colour):
    """Faceted crown core with small leaf sprays interrupting the outline."""
    rings = []
    for layer in (-1, 1):
        ring = []
        for j in range(8):
            angle = (j + 0.18 * layer) * tau / 8
            reach = radius * rng.uniform(0.72, 1.08)
            rise = layer * height * rng.uniform(0.14, 0.65)
            ring.append(offset(center, angle, reach, rise))
        rings.append(ring)
    bottom = offset(center, 0, 0, -height)
    top = offset(center, 0, 0, height)
    for i in range(8):
        j = (i + 1) % 8
        a, b = rings[0][i], rings[0][j]
        c, d = rings[1][j], rings[1][i]
        mesh.face(tint(colour, 0.47), (bottom, b, a))
        mesh.face(tint(colour, rng.uniform(0.58, 0.86)), (a, b, c))
        mesh.face(tint(colour, rng.uniform(0.76, 1.02)), (a, c, d))
        mesh.face(tint(colour, rng.uniform(0.91, 1.13)), (d, c, top))
        for _ in range(5):
            t = rng.uniform(0.1, 1.26)
            base = blend(a, d, t) if t <= 1 else blend(d, top, (t - 1) * 2.8)
            angle = tau * i / 8 + rng.uniform(-0.95, 0.95)
            length = radius * rng.uniform(0.18, 0.49)
            rise = rng.uniform(-0.52, 0.94) * length
            p = offset(base, angle, 0.45 * length, rise * 0.55, -0.42 * length)
            q = offset(base, angle, 0.51 * length, rise * 0.62, 0.31 * length)
            end = offset(base, angle, length, rise)
            mesh.face(tint(colour, rng.uniform(0.76, 1.38)), (base, p, end, q))


def broadleaf(mesh, rng, scrub):
    palette = BRUSH if scrub else GOLD
    if not scrub:
        stem = [
            ((0, 0, -1.8), 0.21),
            ((0, 0, 1), 0.18),
            ((-0.15, 0.2, 4.8), 0.13),
            ((0.16, 0.28, 8.3), 0.094),
            ((0.06, 0.18, 11.8), 0.034),
        ]
        wood(mesh, rng, stem, ASPEN_BARK, 7)
    count = 11 if scrub else 27
    for i in range(count):
        t = i / (count - 1)
        angle = i * TURN + rng.uniform(-0.34, 0.34)
        if scrub:
            root = (0, 0, -0.38)
            reach = rng.uniform(0.69, 1.07) * (1 - t) ** 0.4
            radius = rng.uniform(0.38, 0.59)
            height = radius
            center = offset(root, angle, reach, 0.83 + t * 0.73)
        else:
            root = blend(stem[2][0], stem[3][0], min(1, t * 1.55))
            reach = rng.uniform(1.38, 2.06) * (1 - t * t) ** 0.58
            radius = rng.uniform(0.77, 1.09)
            height = radius * rng.uniform(1.03, 1.42)
            center = offset(root, angle, reach, 5.5 + t * 7.01 - root[2])
        fork = offset(blend(root, center, 0.48), angle, 0.15 * reach, -0.24 * height)
        limb = [(root, 0.073), (fork, 0.041), (center, 0.018)]
        wood(mesh, rng, limb, BARK if scrub else ASPEN_BARK, 4)
        colour = blend(palette[0], rng.choice(palette[1:]), 0.31 + t * 0.45 + rng.random() * 0.24)
        cluster(mesh, rng, center, radius, height, colour)


def make(name, mesh):
    """Append one upright tree or scrub clump to a stone-garden Mesh."""
    rng = Random("alpine/" + name)
    if name in NEEDLES:
        conifer(name, mesh, rng)
    elif name in ("scrub", "aspen"):
        broadleaf(mesh, rng, name == "scrub")
    else:
        raise ValueError(f"Unknown forest model {name!r}")
