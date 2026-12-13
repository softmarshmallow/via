"""The headland's trees, flowering shrubs, limestone and small sailing boats."""

from math import cos, pi, sin, tau
from random import Random

from grove import add, crown, shade, tube
from land.rock import RockStation, plan_rock
from land.rock_surface import RockSurfaceOptions, build_rock_surface

BARK = (0.19, 0.096, 0.046)
PINE = ((0.06, 0.19, 0.105), (0.12, 0.32, 0.15), (0.21, 0.40, 0.16))
LEAF = ((0.018, 0.091, 0.067), (0.029, 0.155, 0.076), (0.051, 0.21, 0.10))
PINK = ((0.63, 0.019, 0.144), (1.0, 0.056, 0.185), (1.0, 0.136, 0.32))
IVORY, POPPY = (0.98, 0.89, 0.65), (0.91, 0.12, 0.027)


def join(mesh, low, high, color):
    for i in range(len(low)):
        mesh.face(color, (low[i - 1], low[i], high[i], high[i - 1]))


def tuft(mesh, rng, centre, scale, palette, leaves):
    """Build a solid crown behind the individual sprays to keep a full silhouette."""
    angle = rng.random() * tau
    rx, ry, rz = scale
    ring = []
    for z, radius, level in ((-0.74, 0.55, 0), (-0.09, 1, 0), (0.54, 0.77, 1), (0.92, 0.37, 2)):
        layer = []
        for i in range(7):
            a = angle + i * tau / 7 + 0.25 * z
            r = radius * rng.uniform(0.79, 1.06)
            layer.append(
                add(centre, (rx * cos(a) * r, ry * sin(a) * r, rz * (z + rng.uniform(-0.13, 0.1))))
            )
        if ring:
            join(mesh, ring, layer, shade(palette[level], rng.uniform(0.85, 1.11)))
        else:
            mesh.face(palette[0], reversed(layer))
        ring = layer
    mesh.face(palette[-1], ring)
    crown(mesh, rng, centre, scale, palette, leaves, 0, min(1.35, 2.2 * rx))


def pine(mesh, rng):
    fork = (0.13, -0.11, 3.15)
    tube(mesh, rng, [(0, 0, -0.5), (-0.12, 0, 0.52), fork], [0.38, 0.24, 0.17], BARK)
    for i in range(8):
        a = i * 2.4
        r = 0.27 if i == 7 else rng.uniform(1.15, 1.76)
        x, y = r * cos(a), r * sin(a)
        z = 6.32 - 0.45 * r + rng.uniform(-0.3, 0.22)
        tube(mesh, rng, [fork, (0.8 * x, 0.8 * y, z - 0.95), (x, y, z)], [0.14, 0.1, 0.04], BARK)
        tuft(mesh, rng, (x, y, z), (1.28, 1.15, 0.72), PINE, 100)
        offset = (x + 0.51 * cos(i), y + 0.57 * sin(i), z + 0.34)
        tuft(mesh, rng, offset, (0.69, 0.76, 0.56), PINE, 54)


def cypress(mesh, rng):
    tube(mesh, rng, [(0, 0, -0.32), (0, 0, 1.7)], [0.19, 0.11], BARK)
    for i, r in enumerate((0.65, 0.92, 0.85, 0.75, 0.55, 0.33, 0.16)):
        tuft(mesh, rng, (0.07 * cos(i), 0.08 * sin(i), 1.61 + 0.80 * i), (r, r, 1.17), LEAF, 63)


def bougainvillea(mesh, rng):
    for i in range(7):
        x = (i - 3) * 0.29
        z = (1.42, 1.73, 1.04, 1.96, 0.58, 1.33, 1.77)[i]
        p = (x, rng.uniform(-0.18, 0.18), z)
        tube(mesh, rng, [(0, 0, -0.2), (0.95 * x, 0, z * 0.54), p], [0.067, 0.04, 0.02], BARK)
        tuft(mesh, rng, p, (0.5, 0.51, 0.54), PINE, 45)
        for j in range(4):
            q = add(p, (0.29 * cos(j * 2.4), 0.39 * sin(j * 2.4), rng.uniform(-0.19, 0.49)))
            tuft(mesh, rng, q, (rng.uniform(0.19, 0.29), 0.20, 0.26), PINK, 16)


def rock(mesh, rng):
    # Sink the lower bed into the steep coast so the exposed face reaches the water.
    stations = [
        RockStation("toe", (-2540, 110), 1150, 730, 670),
        RockStation("shelf", (-1770, 480), 3380, 2030, 1260),
        RockStation("edge", (110, 280), 3900, 2410, 1680),
        RockStation("break", (1250, -160), 3250, 1390, 1840),
        RockStation("spur", (2460, 240), 2150, 940, 380),
    ]
    plan = plan_rock(stations, lambda points: [-1400] * len(points), seed=42, dip_permille=160)
    options = RockSurfaceOptions(
        seed=53,
        sample_step_mm=550,
        ledge_depth_mm=130,
        cross_profile=((0, 0), (290, 655), (515, 915), (1000, 1000)),
    )
    surface = build_rock_surface(plan, options=options)
    if not surface.passed:
        raise ValueError(surface.diagnostics)
    layers = ((0.32, 0.24, 0.19), (0.52, 0.4, 0.29), (0.71, 0.58, 0.43))
    vertices = [(x / 1000, y / 1000, z / 1000 + min(0, z - 400) * 0.0038) for x, y, z in surface.vertices]
    for face in surface.faces:
        tone = 1 - 0.00025 * face.crevice - 0.00015 * face.bedding
        mesh.face(shade(layers[face.layer], tone), (vertices[i] for i in face.indices))


def skiff(mesh, rng):
    navy, wood, honey = (0.025, 0.082, 0.128), (0.33, 0.13, 0.05), (0.72, 0.41, 0.16)
    hull = ((-2.68, 0.65), (-1.6, 1.0), (-0.32, 1.12), (1.11, 0.96), (2.32, 0.51))
    rim = [(x, -y) for x, y in hull] + [(3.18, 0)] + list(reversed(hull))
    rail = []
    for height, scale, color in (
        (-0.48, 0.62, navy),
        (0.33, 0.98, navy),
        (0.42, 1.00, IVORY),
        (0.55, 1.01, POPPY),
        (0.62, 1.02, honey),
    ):
        ring = [(x * scale, y * scale, height + 0.033 * x * x) for x, y in rim]
        if rail:
            join(mesh, rail, ring, color)
        else:
            mesh.face(navy, reversed(ring))
        rail = ring
    # Recess the planks inside the rim. Three benches span the cockpit.
    inner = [(0.9 * x, 0.88 * y, z) for x, y, z in rail]
    deck = [(0.84 * x, 0.82 * y, 0.32 + 0.018 * x * x) for x, y, z in rail]
    join(mesh, rail, inner, honey)
    join(mesh, inner, deck, wood)
    mesh.face(BARK, deck)
    for x, y in ((-1.71, 0.83), (-0.51, 1.03), (1.31, 0.774)):
        seat = [(x - 0.17, -y, 0.58), (x + 0.17, -y, 0.58), (x + 0.17, y, 0.58), (x - 0.17, y, 0.58)]
        join(mesh, [(a, b, 0.46) for a, b, z in seat], seat, wood)
        mesh.face(honey, seat)

    def spar(a, b, width, color=wood):
        tube(mesh, rng, [a, b], [width, width], color)

    spar((0.39, 0, 0.29), (0.39, 0, 7.24), 0.072)
    spar((-2.77, -0.2, 1.45), (0.4, 0, 1.25), 0.061)
    for x, z in ((-2.61, 0.78), (3.09, 0.84)):
        spar((x, 0, z), (0.39, 0, 6.94), 0.015, BARK)

    # Billow two panels out from the mast and stitch a red stripe along each foot.
    for reach, height, hem in ((-3.0, 6.84, 1.56), (2.46, 6.26, 1.13)):
        row = []
        for t in (0, 0.078, 0.44, 0.79, 1):
            strip = []
            for j in range(6):
                u = j / 5
                x = 0.39 + reach * (1 - 0.96 * t) * u
                y = -0.07 - (0.55 * sin(pi * u) + 0.13 * u) * (1 - t)
                strip.append((x, y, hem + (height - hem) * t))
            if row:
                cloth = POPPY if t == 0.078 else IVORY
                for j in range(5):
                    panel = (row[j], row[j + 1], strip[j + 1], strip[j])
                    mesh.face(cloth, panel if reach > 0 else reversed(panel))
            row = strip
    mesh.face(POPPY, [(0.39, 0, 7.24), (-0.33, 0.23, 7.22), (-0.33, 0.23, 6.96), (0.39, 0, 6.81)])
    mesh.face(POPPY, [(-0.33, 0.23, 7.22), (-1.32, 0.02, 7.28), (-0.33, 0.23, 6.96)])


def make(name, mesh):
    props = {"pine": pine, "cypress": cypress, "bougainvillea": bougainvillea, "rock": rock, "skiff": skiff}
    props[name](mesh, Random(382))
