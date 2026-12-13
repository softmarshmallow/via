"""Hand-composed, deterministic vegetation for the cloister garden."""

from math import cos, pi, sin, sqrt
from random import Random

UP = (0.0, 0.0, 1.0)
BARK = (0.084, 0.073, 0.057)
OLD_BARK = (0.068, 0.071, 0.054)
WOODLAND = (
    (0.045, 0.124, 0.092),
    (0.069, 0.178, 0.118),
    (0.106, 0.223, 0.134),
    (0.117, 0.265, 0.139),
    (0.168, 0.332, 0.142),
    (0.215, 0.366, 0.161),
)
CANOPY = (
    (0.064, 0.162, 0.097),
    (0.105, 0.258, 0.127),
    (0.168, 0.330, 0.142),
    (0.221, 0.381, 0.163),
    (0.276, 0.413, 0.176),
    (0.347, 0.476, 0.203),
)
GRASS = (
    (0.091, 0.195, 0.087),
    (0.154, 0.277, 0.103),
    (0.239, 0.350, 0.115),
    (0.298, 0.402, 0.139),
    (0.363, 0.432, 0.166),
)


def add(a, b):
    return tuple(a[i] + b[i] for i in range(3))


def sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def mul(a, s):
    return tuple(v * s for v in a)


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def unit(v):
    return mul(v, 1.0 / max(1e-8, sqrt(sum(e * e for e in v))))


def mix(a, b, t):
    return add(mul(a, 1.0 - t), mul(b, t))


def jitter(rng, values):
    return tuple(rng.uniform(-v, v) for v in values)


def shade(color, scale):
    return tuple(min(0.98, c * scale) for c in color)


def radial(rng):
    a = rng.uniform(0, 2 * pi)
    return (cos(a), sin(a), 0.0)


def tube(mesh, rng, points, radii, color, count=6):
    rings = []
    offsets = [rng.uniform(0.85, 1.17) for _ in range(count)]
    direction = unit(sub(points[-1], points[0]))
    first = (0, 1, 0) if abs(direction[2]) > 0.84 else UP
    grain = [rng.uniform(0.66, 1.30) for _ in range(count)]
    for i, p in enumerate(points):
        tangent = unit(sub(points[min(i + 1, len(points) - 1)], points[max(i - 1, 0)]))
        along = unit(cross(first, tangent))
        across = cross(tangent, along)
        rings.append(
            [
                add(
                    p,
                    mul(
                        add(mul(along, cos(j * 2 * pi / count)), mul(across, sin(j * 2 * pi / count))),
                        radii[i] * offsets[j],
                    ),
                )
                for j in range(count)
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for j in range(count):
            k = (j + 1) % count
            mesh.face(shade(color, grain[j] * rng.uniform(0.91, 1.08)), [a[j], a[k], b[k], b[j]])
    mesh.face(shade(color, 0.77), rings[-1])


def blade(mesh, a, b, width_dir, width, color, curve=0.0):
    d = mul(unit(width_dir), width)
    mid = add(mix(a, b, 0.49), (0, 0, curve))
    left = add(mid, d)
    right = sub(mid, d)
    mesh.face(color, [a, right, b, left])


def blossom(mesh, rng, p, radius, color, petals=5):
    f = rng.uniform(0, 2 * pi)
    for i in range(petals):
        a = f + i * 2 * pi / petals
        ray = (cos(a), sin(a), 0)
        t = (-ray[1], ray[0], 0.08)
        p0 = add(p, mul(ray, radius * 0.16))
        p1 = add(add(p, mul(ray, radius * 0.64)), mul(t, radius * 0.27))
        p2 = add(add(p, mul(ray, radius)), (0, 0, radius * 0.22))
        p3 = sub(add(p, mul(ray, radius * 0.64)), mul(t, radius * 0.27))
        mesh.face(shade(color, rng.uniform(0.76, 1.10)), [p0, p3, p2, p1])
    r = radius * 0.19
    mesh.face(
        (0.62, 0.393, 0.095),
        [
            add(p, (-r, -r, r * 0.1)),
            add(p, (r, -r, r * 0.1)),
            add(p, (r, r, r * 0.1)),
            add(p, (-r, r, r * 0.1)),
        ],
    )


def crown(mesh, rng, c, scale, palette, density, bloom, leaf_scale=1.0):
    sunny = bloom and rng.random() < 0.57
    lit = (
        (0.182, 0.300, 0.114),
        (0.226, 0.354, 0.130),
        (0.277, 0.401, 0.149),
        (0.317, 0.433, 0.173),
        (0.359, 0.456, 0.196),
    )
    tones = lit if sunny else palette
    light = rng.uniform(0.84, 1.08)
    flowers = (0.79, 0.74, 0.49)
    for i in range(density):
        spin = rng.uniform(0, 2 * pi)
        z = rng.uniform(-1, 1)
        r = rng.uniform(0.38, 1.03) * sqrt(1 - z * z)
        center = add(c, (cos(spin) * r * scale[0], sin(spin) * r * scale[1], z * scale[2]))
        yaw = spin + rng.uniform(-1.28, 1.28)
        axis = unit((cos(yaw), sin(yaw), rng.uniform(-0.37, 0.53)))
        side = unit((-sin(yaw), cos(yaw), rng.uniform(-0.33, 0.32)))
        size = rng.uniform(0.100, 0.241) * min(1.35, max(0.72, scale[0] * 1.19)) * leaf_scale
        width = size * rng.uniform(0.43, 0.67)
        tone = rng.choice(tones)
        tone = shade(tone, light * rng.uniform(0.87, 1.11) * (0.94 + 0.11 * z))
        base = add(center, mul(axis, -size * 0.72))
        tip = add(center, mul(axis, size * 0.89))
        right = add(add(center, mul(side, -width)), mul(axis, -0.04 * size))
        left = add(add(center, mul(side, width)), mul(axis, -0.20 * size))
        if leaf_scale > 1.1 and i % 3 != 0:
            mesh.face(tone, [sub(base, mul(side, width * 0.62)), tip, left])
        elif i % 3:
            mesh.face(tone, [base, right, tip, left])
        else:
            fork = mul(side, width * 0.55)
            tip = add(tip, mul(axis, -size * 0.13))
            mesh.face(tone, [base, right, sub(tip, fork), add(tip, fork), left])
        if sunny and z > 0.16 and rng.random() < bloom * 0.40:
            p = add(center, (0, 0, size * 0.32))
            blossom(mesh, rng, p, rng.uniform(0.041, 0.085) * leaf_scale, flowers, 5)


def tree(mesh, rng, ground, x, y, height, radius, lean, bloom=False, distance=False):
    p = (x, y, ground(x, y) - 0.11)
    hx, hy = lean
    crown_width = height * rng.uniform(0.22, 0.28)
    steps = [
        p,
        add(p, (hx * 0.22, hy * 0.19, height * 0.19)),
        add(p, (hx * 0.62 - 0.13, hy * 0.64 + 0.18, height * 0.43)),
        add(p, (hx * 0.95 + 0.11, hy * 0.93 - 0.10, height * 0.66)),
        add(p, (hx * 1.2, hy * 1.3, height * 0.89)),
        add(p, (hx * 1.4 + 0.24, hy * 1.4 - 0.1, height)),
    ]
    bark = OLD_BARK if distance else shade(BARK, rng.uniform(0.76, 1.04))
    tube(
        mesh,
        rng,
        steps,
        [radius * 1.48, radius * 0.94, radius * 0.76, radius * 0.57, radius * 0.30, radius * 0.045],
        bark,
        8 if not distance else 6,
    )
    for i in range(5 if not distance else 3):
        ray = radial(rng)
        reach = radius * rng.uniform(2.3, 4.1)
        tail = add(p, mul(ray, reach))
        tail = (tail[0], tail[1], ground(*tail[:2]) - 0.05)
        root = add(p, mul(ray, radius * 0.54))
        root = add(root, (0, 0, radius * 0.93))
        tube(
            mesh,
            rng,
            [root, mix(root, tail, 0.55), tail],
            [radius * 0.61, radius * 0.30, radius * 0.024],
            bark,
            5,
        )
    palette = CANOPY if bloom else WOODLAND
    count = 5 if not distance else 4
    leaf_scale = 1.28 if distance else 1.07
    flowering_fraction = 0.36 if bloom else 0.0
    offset = rng.uniform(0, 2 * pi)
    for i in range(count):
        angle = offset + i * 2 * pi / count + rng.uniform(-0.35, 0.35)
        ray = (cos(angle), sin(angle), 0)
        start = mix(steps[2], steps[3], i / count)
        if i == count - 1:
            start = steps[3]
        width = crown_width * rng.uniform(0.62, 1.11)
        lift = rng.uniform(0.69, 1.18)
        if i % 3 == 0:
            width *= 1.26
            lift *= 0.71
        bend = add(add(start, mul(ray, width * 0.55)), (0, 0, height * 0.11 * lift))
        hinge = add(add(start, mul(ray, width * 0.78)), (0, 0, height * 0.20 * lift))
        end = add(add(start, mul(ray, width)), (0, 0, height * rng.uniform(0.22, 0.36) * lift))
        tube(
            mesh,
            rng,
            [start, bend, hinge, end],
            [radius * 0.53, radius * 0.33, radius * 0.16, radius * 0.034],
            bark,
            6,
        )
        for j in range(3 if not distance else 2):
            twist = (-ray[1], ray[0], 0)
            center = add(
                mix(bend, end, 0.64 + j * 0.15), mul(twist, width * rng.uniform(0.22, 0.50) * (-1) ** j)
            )
            center = add(center, (0, 0, height * rng.uniform(0.04, 0.12)))
            twig_root = mix(bend, hinge, rng.uniform(0.08, 0.65))
            tube(
                mesh,
                rng,
                [twig_root, mix(twig_root, center, 0.63), center],
                [radius * 0.148, radius * 0.082, radius * 0.02],
                bark,
                4,
            )
            size = width * rng.uniform(0.44, 0.65)
            crown(
                mesh,
                rng,
                center,
                (size, size * rng.uniform(0.67, 1.12), size * 0.66),
                palette,
                63 if not distance else 18,
                flowering_fraction,
                leaf_scale,
            )
        size = width * rng.uniform(0.38, 0.59)
        crown(
            mesh,
            rng,
            end,
            (size, size * 0.8, size * 0.71),
            palette,
            67 if not distance else 19,
            flowering_fraction,
            leaf_scale,
        )
    for i in range(4):
        c = add(mix(steps[4], steps[5], i / 4), jitter(rng, (crown_width * 0.5, crown_width * 0.44, 0.32)))
        s = crown_width * rng.uniform(0.44, 0.70)
        crown(
            mesh,
            rng,
            c,
            (s, s * 0.81, s * 0.94),
            palette,
            80 if not distance else 24,
            flowering_fraction,
            leaf_scale,
        )


def fern(mesh, rng, p, scale):
    for _ in range(rng.randint(5, 8)):
        ray = radial(rng)
        side = (-ray[1], ray[0], 0)
        length = scale * rng.uniform(0.6, 1.13)
        peak = length * rng.uniform(0.31, 0.74)
        n = 6
        color = rng.choice(
            ((0.109, 0.270, 0.094), (0.147, 0.316, 0.099), (0.186, 0.353, 0.111), (0.224, 0.38, 0.127))
        )
        points = [
            add(add(p, mul(ray, length * i / n)), (0, 0, peak * (sin(i / n * 1.94) + i / n * 0.15)))
            for i in range(n + 1)
        ]
        axis = mul(side, 0.008 * scale)
        for i, (a, b) in enumerate(zip(points, points[1:])):
            mesh.face(shade(color, 1.12), [a, add(a, axis), add(b, axis), b])
            if i == 0:
                continue
            frac = i / n
            for sign in (-1, 1):
                root = mix(a, b, 0.35 if sign > 0 else 0.62)
                reach = length * 0.234 * sin(pi * (frac**0.7)) * rng.uniform(0.78, 1.19)
                tip = add(add(root, mul(side, sign * reach)), mul(ray, reach * 0.56))
                tip = add(tip, (0, 0, reach * 0.075))
                blade(
                    mesh, root, tip, ray, reach * 0.275, shade(color, rng.uniform(0.72, 1.24)), reach * 0.08
                )


def grass(mesh, rng, p, strength, tuft=True):
    for _ in range(rng.randint(4, 8) if tuft else 3):
        ray = radial(rng)
        side = (-ray[1], ray[0], 0)
        base = add(p, mul(ray, rng.uniform(0.0, 0.095)))
        height = rng.uniform(0.08, 0.40) * strength
        lean = height * rng.uniform(0.23, 0.79)
        mid = add(add(base, mul(ray, lean * 0.27)), (0, 0, height * 0.66))
        end = add(add(base, mul(ray, lean)), (0, 0, height))
        width = mul(side, rng.uniform(0.012, 0.037) * strength)
        color = rng.choice(GRASS)
        mid_left, mid_right = add(mid, mul(width, 0.56)), sub(mid, mul(width, 0.56))
        mesh.face(shade(color, 0.75), [sub(base, width), add(base, width), mid_left, mid_right])
        mesh.face(shade(color, rng.uniform(0.82, 1.18)), [mid_right, mid_left, end])


def wildflower(mesh, rng, p, scale, kind):
    height = rng.uniform(0.20, 0.60) * scale
    if kind == "bell":
        height *= 1.53
    lean = jitter(rng, (0.15 * scale, 0.15 * scale, 0))
    mid = add(add(p, mul(lean, 0.28)), (0, 0, height * 0.55))
    top = add(add(p, lean), (0, 0, height))
    axis = (0.008 * scale, 0.004 * scale, 0)
    stem = (0.120, 0.232, 0.091)
    mesh.face(stem, [p, add(p, axis), add(mid, axis), mid])
    mesh.face(stem, [mid, add(mid, axis), add(top, mul(axis, 0.37)), top])
    for _ in range(2):
        leaf = mix(p, mid, rng.uniform(0.36, 1.0))
        ray = radial(rng)
        tip = add(add(leaf, mul(ray, rng.uniform(0.07, 0.13) * scale)), (0, 0, 0.060 * scale))
        blade(mesh, leaf, tip, cross(ray, UP), 0.028 * scale, (0.108, 0.235, 0.079), 0.012)
    if kind == "bell":
        for j in range(rng.randint(5, 8)):
            root = mix(mid, top, 0.12 + 0.105 * j)
            ray = radial(rng)
            side = (-ray[1], ray[0], 0)
            length = scale * rng.uniform(0.058, 0.106) * (1 - j * 0.06)
            a = add(add(root, mul(ray, length * 0.63)), (0, 0, -length * 0.50))
            b = add(add(root, mul(ray, length)), (0, 0, -length * 0.70))
            width = mul(side, length * 0.44)
            color = rng.choice(
                (
                    (0.269, 0.114, 0.425),
                    (0.384, 0.195, 0.525),
                    (0.447, 0.238, 0.564),
                    (0.365, 0.152, 0.456),
                    (0.518, 0.278, 0.588),
                )
            )
            mesh.face(shade(color, 0.76), [root, sub(a, width), b, a])
            mesh.face(color, [root, a, b, add(a, width)])
            mesh.face(shade(color, 1.25), [a, b, add(a, width), add(b, (0, 0, length * 0.26))])
    else:
        color = (0.83, 0.83, 0.67) if kind == "white" else (0.81, 0.31, 0.27)
        blossom(mesh, rng, top, rng.uniform(0.031, 0.054) * scale, color)


def ivy_leaf(mesh, rng, root, size, bearing, color):
    direction = unit(bearing)
    normal = (0, -1, 0)
    half = unit(cross(normal, direction))
    direction = mul(direction, size)
    half = mul(half, size)
    left = add(root, mul(half, -0.48))
    right = add(root, mul(half, 0.48))
    split = add(add(root, mul(direction, 0.31)), mul(normal, size * 0.25))
    tip = add(add(root, mul(direction, 1.04)), mul(normal, size * 0.43))
    lobe_left = add(add(root, mul(half, -0.69)), mul(direction, 0.53))
    lobe_right = add(add(root, mul(half, 0.69)), mul(direction, 0.53))
    mesh.face(shade(color, rng.uniform(0.74, 0.96)), [root, left, lobe_left, tip, split])
    mesh.face(color, [root, split, tip, lobe_right, right])


def creeper(mesh, rng, points, roses=False, width=0.30):
    colors = ((0.102, 0.219, 0.112), (0.143, 0.284, 0.136), (0.227, 0.343, 0.133), (0.117, 0.259, 0.094))
    tube(mesh, rng, points, [0.026 - (0.022 * i / (len(points) - 1)) for i in range(len(points))], BARK, 4)
    for a, b in zip(points, points[1:]):
        for _ in range(rng.randint(15, 27)):
            p = mix(a, b, rng.random())
            root = add(p, jitter(rng, (width, 0.10, 0.22)))
            angle = rng.uniform(-pi, pi)
            bearing = (cos(angle), rng.uniform(-0.32, 0.12), sin(angle))
            ivy_leaf(
                mesh,
                rng,
                root,
                rng.uniform(0.061, 0.149) * (0.71 if roses else 1),
                bearing,
                rng.choice(colors),
            )
            if roses and rng.random() < 0.22:
                flower = add(root, (0.0, -0.08, 0.023))
                blossom(
                    mesh,
                    rng,
                    flower,
                    rng.uniform(0.045, 0.081),
                    rng.choice(((0.72, 0.21, 0.22), (0.76, 0.27, 0.30), (0.59, 0.145, 0.19))),
                    6,
                )


def rock(mesh, rng, ground, x, y, size, aspect=1.0):
    z = ground(x, y)
    center = (x, y, z)
    spin = rng.uniform(0, 2 * pi)
    sides = rng.randint(6, 8)
    angles = [spin + 2 * pi * i / sides + rng.uniform(-0.15, 0.15) for i in range(sides)]
    widths = [rng.uniform(0.77, 1.19) for _ in angles]
    level = rng.uniform(0.07, 0.23)
    rings = []
    rock_color = rng.choice(
        (
            (0.181, 0.183, 0.148),
            (0.229, 0.231, 0.197),
            (0.261, 0.240, 0.189),
            (0.200, 0.215, 0.182),
            (0.276, 0.26, 0.217),
        )
    )
    for factor, altitude in ((0.67, -0.34), (1.0, 0.03), (0.85, 0.33), (0.46, 0.56)):
        ring = []
        for i, angle in enumerate(angles):
            r = size * widths[i] * (factor + rng.uniform(-0.09, 0.09))
            ring.append(
                add(
                    center,
                    (
                        cos(angle) * r,
                        sin(angle) * r * aspect,
                        size * (altitude + sin(angle) * level + rng.uniform(-0.08, 0.08)),
                    ),
                )
            )
        rings.append(ring)
    for layer, (lo, hi) in enumerate(zip(rings, rings[1:])):
        for j in range(sides):
            k = (j + 1) % sides
            color = shade(rock_color, rng.uniform(0.79, 1.19) * (0.89 + layer * 0.10))
            mesh.face(color, [lo[j], lo[k], hi[k]])
            mesh.face(shade(color, rng.uniform(0.91, 1.13)), [lo[j], hi[k], hi[j]])
    top = add(center, (rng.uniform(-0.18, 0.2) * size, rng.uniform(-0.18, 0.2) * size, size * 0.62))
    for j in range(sides):
        color = shade(rock_color, rng.uniform(1.03, 1.40))
        if rng.random() < 0.20:
            color = (0.173, 0.232, 0.121)
        mesh.face(color, [rings[-1][j], rings[-1][(j + 1) % sides], top])


def clear(x, y):
    if -5.4 < y < 6.4 and abs(x - 1.35) < 0.92:
        return False
    if -4.55 < x < 2.83 and 1.65 < y < 2.36:
        return False
    if -4.61 < x < -4.02 and -1.19 < y < 2.30:
        return False
    if -4.53 < x < 0.10 and abs(y - (-3.66 + 0.128 * x * x)) < 0.31:
        return False
    if abs(x - 4.0) < 0.32 and abs(y + 0.10) < 0.65:
        return False
    return True


def path_scatter(mesh, ground):
    rng = Random(0x6B9A2)
    edges = (
        (0.81, -4.39, 0.31, 0.64),
        (1.92, -4.13, 0.21, 0.62),
        (0.73, -2.79, 0.25, 0.43),
        (1.89, -2.55, 0.21, 0.51),
        (0.75, -1.30, 0.19, 0.64),
        (1.98, -0.89, 0.21, 0.30),
        (0.72, 0.12, 0.12, 0.48),
        (1.98, 0.65, 0.13, 0.31),
        (0.79, 1.32, 0.17, 0.18),
        (1.93, 1.33, 0.14, 0.17),
        (1.13, 2.78, 0.22, 0.26),
        (2.06, 3.01, 0.23, 0.33),
    )
    for x, y, width, length in edges:
        for i in range(rng.randint(7, 14)):
            u = x + rng.gauss(0, width * 0.52)
            v = y + rng.gauss(0, length * 0.62)
            z = ground(u, v)
            if i % 4 == 0:
                grass(mesh, rng, (u, v, z + 0.016), rng.uniform(0.20, 0.46), tuft=False)
                continue
            if i % 3:
                radius = rng.uniform(0.020, 0.072)
                p = (u, v, z)
                rotation = rng.uniform(0, 2 * pi)
                color = rng.choice(((0.279, 0.280, 0.218), (0.342, 0.343, 0.273), (0.412, 0.402, 0.334)))
                rim = [
                    add(
                        p,
                        (
                            radius * cos(rotation + j * 2 * pi / 5) * rng.uniform(0.78, 1.27),
                            radius * sin(rotation + j * 2 * pi / 5) * rng.uniform(0.59, 0.92),
                            0.008,
                        ),
                    )
                    for j in range(5)
                ]
                peak = add(p, (radius * 0.18, -radius * 0.24, 0.016 + radius * rng.uniform(0.21, 0.53)))
                for j in range(5):
                    mesh.face(shade(color, rng.uniform(0.69, 1.13)), [rim[j], rim[(j + 1) % 5], peak])
            else:
                ray = radial(rng)
                side = (-ray[1], ray[0], 0)
                p = (u, v, z + 0.018)
                size = rng.uniform(0.015, 0.051)
                front = add(p, mul(ray, size * 0.82))
                color = rng.choice(
                    ((0.86, 0.71, 0.46), (0.68, 0.23, 0.16), (0.77, 0.42, 0.15), (0.74, 0.71, 0.49))
                )
                mesh.face(
                    color,
                    [
                        sub(p, mul(ray, size * 0.74)),
                        sub(p, mul(side, size * 0.47)),
                        add(front, mul(side, -size * 0.24)),
                        add(front, mul(side, size * 0.35)),
                        add(p, mul(side, size * 0.53)),
                    ],
                )


def background_woodland(mesh, ground):
    rng = Random(0xB827C)
    tones = (
        (0.031, 0.085, 0.066),
        (0.050, 0.124, 0.088),
        (0.061, 0.154, 0.110),
        (0.071, 0.173, 0.122),
        (0.090, 0.195, 0.139),
        (0.114, 0.217, 0.158),
    )
    masses = (
        (-7.1, 9.9, 2.3, 2.8),
        (-3.32, 10.88, 1.79, 3.28),
        (3.86, 10.96, 2.57, 3.49),
        (7.80, 9.28, 2.32, 3.08),
        (11.00, 10.42, 2.34, 3.43),
        (-7.52, 13.90, 2.52, 3.48),
        (-4.44, 15.48, 2.79, 3.61),
        (-0.12, 14.58, 2.42, 3.85),
        (2.90, 15.54, 2.51, 3.50),
        (8.67, 13.45, 2.66, 3.77),
        (11.74, 14.80, 2.56, 3.66),
    )
    for x, y, span, height in masses:
        floor = ground(x, y)
        body = (x, y, floor + height * 0.46)
        angles = [j * 2 * pi / 9 + rng.uniform(-0.10, 0.10) for j in range(9)]
        profile = [rng.uniform(0.77, 1.11) for _ in angles]
        rings = []
        for width, level in ((0.67, -0.17), (0.88, 0.68), (0.64, 1.35)):
            ring = []
            for angle, rib in zip(angles, profile):
                ring.append(
                    (
                        x + cos(angle) * rib * span * width,
                        y + sin(angle) * rib * span * 0.57 * width,
                        floor + height * (0.48 * level + rng.uniform(-0.043, 0.043)),
                    )
                )
            rings.append(ring)
        for lower, upper in zip(rings, rings[1:]):
            for j in range(9):
                k = (j + 1) % 9
                color = shade(tones[1], rng.uniform(0.85, 1.12))
                mesh.face(color, [lower[j], lower[k], upper[k], upper[j]])
        top = add(body, (span * 0.18, -0.13, height * 0.27))
        for j in range(9):
            mesh.face(shade(tones[2], rng.uniform(0.89, 1.15)), [rings[-1][j], rings[-1][(j + 1) % 9], top])
        for j in range(7):
            shift = -1 + 2 * j / 6
            reach = sqrt(max(0.12, 1 - shift * shift))
            bulge = rng.uniform(0.50, 0.72) * height * (0.63 + 0.37 * reach)
            position = (x + span * shift * 0.81, y + rng.uniform(-0.59, 0.09) * span, floor + bulge)
            width = span * rng.uniform(0.29, 0.53)
            crown(mesh, rng, position, (width, width * 0.73, bulge * 0.40), tones, 34, 0.0, 1.49)
    for x, y, size in (
        (-4.87, 9.34, 1.09),
        (-3.91, 9.82, 1.24),
        (3.61, 8.9, 1.11),
        (4.32, 9.25, 1.51),
        (7.24, 8.91, 1.32),
        (7.90, 9.17, 1.15),
        (9.57, 10.10, 0.98),
        (10.49, 9.86, 1.34),
        (1.44, 13.52, 1.62),
    ):
        rock(mesh, rng, ground, x, y, size, rng.uniform(0.65, 0.91))


def build(mesh, ground):
    trees = [
        (-6.92, -0.17, 6.10, 0.282, (0.56, 0.22), True),
        (-8.37, 2.28, 8.8, 0.305, (0.44, -0.12), False),
        (-6.59, 4.16, 4.82, 0.180, (-0.35, 0.13), True),
        (-4.66, 5.94, 5.36, 0.222, (-0.59, 0.61), True),
        (-2.65, 6.58, 5.46, 0.198, (-0.36, 0.52), True),
        (3.61, 5.19, 5.48, 0.227, (0.37, 0.45), True),
        (5.90, 2.81, 6.18, 0.268, (-0.27, -0.25), True),
        (7.20, 1.11, 5.62, 0.246, (-0.52, -0.40), True),
        (8.36, 4.62, 7.84, 0.320, (-0.74, 0.69), False),
        (-8.75, 8.40, 10.8, 0.38, (-0.7, -0.5), False),
        (-6.62, 10.10, 11.0, 0.37, (0.35, 0.8), False),
        (-3.31, 10.68, 9.86, 0.42, (0.75, 0.66), False),
        (-0.91, 11.36, 11.7, 0.43, (-0.65, 0.44), False),
        (1.65, 9.55, 7.10, 0.249, (-0.21, 0.54), True),
        (4.44, 10.8, 10.4, 0.37, (-0.9, 0.31), False),
        (7.4, 8.33, 8.18, 0.299, (0.25, 0.91), False),
        (-8.0, 13.95, 11.0, 0.39, (-0.25, 0.4), False),
        (-5.01, 15.12, 11.65, 0.41, (-0.35, 0.65), False),
        (-0.8, 15.66, 12.6, 0.52, (0.39, 0.25), False),
        (2.4, 14.7, 11.2, 0.36, (-0.45, 0.40), False),
        (6.1, 13.2, 11.6, 0.45, (-0.31, 0.15), False),
        (9.4, 11.1, 10.2, 0.38, (-0.58, 0.46), False),
    ]
    for i, (x, y, h, r, lean, bloom) in enumerate(trees):
        tree(mesh, Random(0xF631D + i), ground, x, y, h, r * (0.84 if i >= 9 else 1), lean, bloom, i >= 9)
    rng = Random(0x122B8)
    shrubs = [
        (-7.61, -1.64, 1.04, False),
        (-7.81, 0.50, 1.24, False),
        (-8.74, -0.82, 1.06, False),
        (-8.62, -1.79, 0.75, False),
        (-8.44, 1.15, 1.01, True),
        (8.47, -0.39, 0.95, False),
        (8.73, 1.0, 1.12, True),
        (9.39, 2.30, 1.34, False),
        (-6.62, 2.42, 0.76, False),
        (-7.68, 4.17, 1.32, True),
        (-5.60, 5.06, 1.06, True),
        (-4.44, 7.15, 1.21, False),
        (-3.84, 7.91, 0.84, False),
        (-2.27, 7.58, 1.17, True),
        (-0.64, 6.18, 0.85, False),
        (-0.19, 7.35, 1.21, False),
        (0.51, 8.74, 1.08, True),
        (2.82, 7.26, 1.23, False),
        (4.24, 6.08, 1.25, True),
        (5.84, 5.88, 1.13, False),
        (6.86, 4.04, 1.07, False),
        (7.61, 2.14, 0.96, True),
        (7.97, -0.21, 1.30, False),
        (8.14, 7.41, 1.43, False),
        (-7.05, 7.80, 1.37, True),
        (-5.83, 9.01, 1.20, False),
        (-2.65, 9.78, 1.09, True),
        (5.70, 8.80, 1.12, False),
        (0.31, 10.50, 1.37, False),
        (3.07, 9.96, 0.95, True),
        (-6.97, 11.52, 1.64, False),
        (-4.30, 11.60, 1.69, False),
        (-1.64, 12.55, 1.62, False),
        (1.08, 12.64, 1.69, False),
        (3.47, 12.04, 1.58, False),
        (6.58, 11.75, 1.58, False),
    ]
    for x, y, scale, bloom in shrubs:
        z = ground(x, y)
        for j in range(5):
            ray = radial(rng)
            offset = mul(ray, scale * rng.uniform(0.04, 0.76))
            center = add((x, y, z + scale * rng.uniform(0.25, 1.13)), offset)
            s = scale * rng.uniform(0.45, 0.74)
            crown(
                mesh,
                rng,
                center,
                (s, s * 0.80, s * 0.66),
                CANOPY if bloom else WOODLAND,
                28,
                0.13 if bloom else 0.0,
                1.21,
            )
    rng = Random(0xB10077)
    for x, y, size in [
        (-4.56, -4.10, 0.81),
        (-5.10, -3.62, 0.73),
        (-5.58, -3.54, 0.50),
        (-3.79, -4.76, 0.68),
        (-3.08, -5.55, 0.72),
        (-2.20, -5.81, 0.58),
        (-1.43, -6.03, 0.83),
        (-0.54, -6.24, 0.51),
        (2.69, -5.51, 0.72),
        (3.61, -5.61, 0.73),
        (4.18, -5.10, 1.13),
        (4.78, -4.59, 0.87),
        (5.39, -4.18, 1.08),
        (5.77, -3.26, 0.97),
        (6.21, -2.44, 0.70),
        (6.25, -1.25, 0.61),
        (6.99, -0.60, 0.62),
        (6.78, 1.9, 0.60),
        (-6.15, -1.82, 0.64),
        (-6.31, -0.94, 0.54),
        (-6.2, 1.65, 0.71),
        (-5.95, 2.38, 0.44),
        (-6.24, 3.15, 0.69),
        (6.15, 4.08, 0.58),
        (4.98, 4.84, 0.59),
        (3.30, 5.62, 0.53),
        (-3.13, 5.76, 0.72),
    ]:
        rock(mesh, rng, ground, x, y, size, rng.uniform(0.63, 1.0))
    grass_clusters = [
        (-3.7, -3.9, 0.87, 95),
        (-1.8, -4.37, 0.72, 83),
        (-0.23, -4.57, 0.56, 42),
        (-2.59, -0.88, 0.72, 61),
        (-3.52, 0.11, 0.70, 54),
        (-3.63, 1.23, 0.55, 58),
        (-2.06, 0.92, 0.46, 28),
        (-0.42, 0.87, 0.55, 52),
        (2.78, -0.71, 0.60, 72),
        (3.56, -2.25, 0.89, 101),
        (3.10, -4.10, 0.65, 74),
        (4.54, -3.60, 0.62, 53),
        (4.16, 0.85, 0.70, 61),
        (3.65, 2.83, 0.64, 52),
        (-4.94, 0.39, 0.67, 55),
        (-5.39, -2.28, 0.88, 52),
        (-4.99, 4.43, 0.70, 48),
        (-1.64, 4.83, 0.95, 54),
        (3.22, 4.83, 0.78, 67),
        (6.04, -1.65, 1.18, 78),
        (6.06, 1.60, 0.96, 73),
        (6.24, 4.03, 1.0, 63),
        (-6.54, 2.54, 0.97, 58),
        (-4.18, -5.19, 0.81, 58),
        (4.59, -5.15, 0.82, 49),
    ]
    rng = Random(0x61AB7)
    for x, y, spread, count in grass_clusters:
        for _ in range(count):
            u, v = (x + rng.gauss(0, spread * 0.68), y + rng.gauss(0, spread * 0.66))
            if clear(u, v):
                grass(mesh, rng, (u, v, ground(u, v) + 0.008), rng.uniform(0.60, 1.40))
    ragged_edges = [
        (-3.0, -2.25, 0.60, 27),
        (-1.56, -2.84, 0.44, 34),
        (-0.51, -2.21, 0.40, 19),
        (-0.94, -0.01, 0.42, 21),
        (-2.14, -0.54, 0.43, 22),
        (2.69, -2.47, 0.27, 28),
        (4.46, -0.69, 0.55, 49),
        (4.92, 0.14, 0.42, 30),
        (5.93, -0.33, 0.51, 31),
        (-5.48, -0.48, 0.52, 37),
        (-6.25, 4.74, 0.90, 51),
        (-0.57, 4.13, 0.67, 42),
        (2.77, 3.68, 0.48, 43),
        (4.75, 3.99, 0.87, 60),
        (6.03, 6.15, 0.77, 37),
        (-3.85, 6.23, 0.84, 40),
        (-1.64, 6.52, 0.85, 38),
        (0.97, 7.57, 0.91, 32),
        (4.24, 7.84, 0.76, 44),
        (-5.38, -4.24, 0.64, 39),
        (5.32, -2.59, 0.51, 41),
    ]
    for x, y, spread, count in ragged_edges:
        for i in range(count):
            u, v = x + rng.gauss(0, spread), y + rng.gauss(0, spread * 0.56)
            if clear(u, v):
                p = (u, v, ground(u, v) + 0.012)
                grass(mesh, rng, p, rng.uniform(0.35, 0.68), tuft=False)
                if i % 9 == 0:
                    wildflower(mesh, rng, p, rng.uniform(0.27, 0.59), "white")
    fern_groups = [
        (-4.33, -3.93, 6, 0.57),
        (-3.02, -4.65, 7, 0.61),
        (-1.96, -5.16, 7, 0.64),
        (-4.67, -2.20, 7, 0.63),
        (-4.65, 0.57, 7, 0.76),
        (-3.64, 1.0, 4, 0.51),
        (-0.41, 1.12, 4, 0.54),
        (2.76, 0.78, 4, 0.54),
        (3.58, -1.31, 9, 0.73),
        (3.29, -3.3, 9, 0.63),
        (4.79, -4.16, 9, 0.78),
        (4.94, 1.17, 7, 0.73),
        (5.31, 3.67, 9, 0.85),
        (-5.86, 3.48, 10, 0.82),
        (-3.75, 5.7, 9, 0.68),
        (3.03, 5.89, 8, 0.76),
        (6.3, -2.25, 7, 0.88),
    ]
    rng = Random(0x9AA799)
    for x, y, count, size in fern_groups:
        for _ in range(count):
            u, v = x + rng.gauss(0, 0.39), y + rng.gauss(0, 0.37)
            if clear(u, v) and (y < 2.6 or rng.random() < 0.77):
                fern(mesh, rng, (u, v, ground(u, v) + 0.02), rng.uniform(0.58, 1.38) * size)
    drifts = [
        ("bell", -3.55, -3.68, 0.63, 30),
        ("bell", -1.97, -4.22, 0.35, 35),
        ("bell", -0.42, -0.73, 0.51, 37),
        ("bell", 2.71, -0.64, 0.62, 33),
        ("bell", 3.58, -2.81, 0.44, 37),
        ("bell", 4.56, 0.77, 0.54, 23),
        ("bell", -3.11, 1.25, 0.42, 28),
        ("bell", -5.36, 0.61, 0.42, 22),
        ("white", -2.72, -3.62, 0.73, 32),
        ("white", -1.18, -3.12, 0.39, 45),
        ("white", -1.35, 0.33, 0.57, 37),
        ("white", 2.67, -3.67, 0.52, 37),
        ("white", 4.04, -2.55, 0.63, 42),
        ("white", 5.27, -3.45, 0.52, 23),
        ("white", -4.37, 0.63, 0.52, 34),
        ("white", -0.4, 1.23, 0.31, 20),
        ("coral", -0.33, -3.95, 0.47, 28),
        ("coral", -3.48, -0.5, 0.58, 31),
        ("coral", 2.81, -1.83, 0.39, 35),
        ("coral", 3.2, 0.73, 0.39, 27),
        ("coral", 3.9, 2.7, 0.48, 28),
        ("coral", -5.1, -2.0, 0.46, 22),
    ]
    rng = Random(0xA738CD)
    for kind, x, y, spread, count in drifts:
        for _ in range(count):
            u, v = x + rng.gauss(0, spread), y + rng.gauss(0, spread * 0.62)
            if clear(u, v):
                wildflower(mesh, rng, (u, v, ground(u, v) + 0.01), rng.uniform(0.66, 1.28), kind)
    path_scatter(mesh, ground)
    creeper(
        mesh,
        rng,
        [
            (-4.12, 1.64, 0.10),
            (-3.97, 1.59, 0.58),
            (-4.10, 1.59, 1.31),
            (-3.86, 1.60, 1.99),
            (-3.98, 1.55, 2.45),
            (-3.68, 1.55, 3.02),
            (-3.81, 1.54, 3.53),
        ],
        width=0.23,
    )
    creeper(
        mesh,
        rng,
        [
            (-3.64, 1.61, 0.03),
            (-3.51, 1.55, 0.52),
            (-3.69, 1.54, 1.06),
            (-3.55, 1.53, 1.62),
            (-3.40, 1.47, 2.06),
            (-3.51, 1.52, 2.55),
            (-3.34, 1.56, 2.81),
        ],
        roses=True,
        width=0.21,
    )
    creeper(
        mesh,
        rng,
        [
            (-0.19, 1.58, 0.04),
            (-0.28, 1.60, 0.49),
            (-0.10, 1.54, 0.94),
            (0.03, 1.62, 1.39),
            (-0.06, 1.59, 1.84),
        ],
        width=0.14,
    )
    creeper(
        mesh,
        rng,
        [
            (2.47, 1.58, 0.05),
            (2.50, 1.63, 0.43),
            (2.31, 1.56, 0.96),
            (2.43, 1.59, 1.46),
            (2.50, 1.55, 1.83),
        ],
        roses=True,
        width=0.18,
    )
    background_woodland(mesh, ground)
