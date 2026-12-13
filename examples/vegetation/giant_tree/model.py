"""The old oak. Author in Z-up metres, deliver one self-contained Y-up GLB.

From the repository root, run
    python3 examples/vegetation/giant_tree/model.py ancient.glb

Via supplies the oak scan, normal and original leaf atlas. See
lib/packs/vegetation/materials/README.md for licence and provenance.
"""

import json
import math
import random
import struct
import sys
from itertools import pairwise
from math import cos, sin, tau
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "lib"), str(ROOT / "examples/vegetation")]
from mesh import add, cross, dot, gltf, mix, mul, sub, tube, unit
from vegetation.appearance import broadleaf_model
from vegetation.appearance.materials import (
    LEAF_SURFACE,
    NATURAL_BARK_SURFACE,
    leaf_tile,
)
from vegetation.growth import Axis


def ray(a, r, h):
    return (r * cos(a), r * sin(a), h)


def axis(name, parent, samples):
    return Axis(
        name, parent, tuple(s[:3] for s in samples), tuple(s[3] for s in samples)
    )


def flowing(mesh, limb, sides, repeats):
    """Long flutes across the walk-up surfaces. Parallel transport keeps the grain continuous."""
    rows = [(*p, r) for p, r in zip(limb.points, limb.radii)]
    phase = random.Random(limb.id).uniform(0, tau)

    def uv(j, v):
        a = tau * j / sides
        # Keep the variation proportional to the circumference. Large offsets
        # on the small roots would fold the texture at the bends.
        return (
            j * repeats / sides + 0.008 * repeats * sin(3 * a + phase + v * 0.69),
            v + 0.007 * repeats * sin(3 * a + phase + v * 0.19) + phase,
        )

    curve = []
    for i, (b, c) in enumerate(pairwise(rows)):
        a, d = rows[max(0, i - 1)], rows[min(i + 2, len(rows) - 1)]
        n = max(2, math.ceil(math.dist(b, c) / 0.36))
        for j in range(n):
            t = j / n
            curve.append(
                tuple(
                    y
                    + 0.5
                    * t
                    * (
                        z
                        - x
                        + t * (2 * x - 5 * y + 4 * z - w + t * (3 * (y - z) + w - x))
                    )
                    for x, y, z, w in zip(a, b, c, d)
                )
            )
    curve.append(rows[-1])
    east = (1, 0, 0)
    last = []
    v = 0
    for i, row in enumerate(curve):
        p, r = row[:3], row[3]
        tangent = unit(
            sub(curve[min(i + 1, len(curve) - 1)][:3], curve[max(0, i - 1)][:3])
        )
        east = unit(sub(east, mul(tangent, dot(tangent, east))))
        north = cross(tangent, east)
        if i:
            previous_v = v
            v -= math.dist(p, curve[i - 1][:3]) / 2
        ring = []
        for j in range(sides):
            a = tau * j / sides
            b = a + 0.111 * sin(0.74 * v + a + phase) + 0.064 * v + phase
            relief = (
                0.069 * cos(4 * b + 0.63 * sin(v * 0.48))
                + 0.029 * cos(7 * b + 0.65 * v)
                + 0.013 * sin(11 * b - v * 0.49)
                + 0.008 * sin(21 * b + 0.72 * v)
            )
            offset = add(mul(east, cos(a)), mul(north, sin(a)))
            ring.append(add(p, mul(offset, r * (1 + relief))))
        if i:
            for j in range(sides):
                k = (j + 1) % sides
                tone = 0.83 - 0.23 * max(0, 1 - p[2] * 0.36)
                if limb.parent is None:
                    # The scan has a broad light ridge at U ≈ 0.36. Reduce its
                    # repeating low-frequency band on the wide trunk only.
                    u, _ = uv(j + 0.5, 0.5 * (previous_v + v))
                    tone *= 0.91 - 0.38 * cos(tau * (u - 0.36))
                mesh.face(
                    (last[j], last[k], ring[k], ring[j]),
                    (tone,) * 3,
                    surface=NATURAL_BARK_SURFACE,
                    uvs=(
                        uv(j, previous_v),
                        uv(j + 1, previous_v),
                        uv(j + 1, v),
                        uv(j, v),
                    ),
                    smooth=tuple(
                        (limb.id, h, s)
                        for h, s in ((i - 1, j), (i - 1, k), (i, k), (i, j))
                    ),
                )
        last = ring


def heart():
    trunk = axis(
        "heart",
        None,
        [
            (0, 0, -0.65, 5.48),
            (0.1, 0, 0.86, 4.15),
            (0.3, 0.16, 4, 3.56),
            (0.15, 0.48, 7, 3.27),
            (-0.5, 0.7, 10, 3.11),
            (-0.96, 0.55, 13, 3.22),
            (-1, 0.2, 16, 2.82),
            (0.3, -0.2, 19, 2.46),
            (1.4, -0.3, 22, 2.17),
            (1.2, 0.3, 25, 1.89),
            (0.8, 1.2, 28, 1.36),
            (0.1, 1.8, 31, 0.93),
            (-0.5, 2, 34, 0.48),
            (-0.9, 1, 37, 0.18),
        ],
    )
    yield trunk
    yield axis(
        "gate",
        "heart",
        [
            (*trunk.points[5], 1.8),
            (-0.66, -1.06, 10.33, 2.16),
            (-0.3, -2.46, 8.11, 2.13),
            (0.1, -4.5, 6.65, 1.58),
            (0.4, -6.6, 6.15, 1.33),
            (0.2, -8.1, 5.2, 1.23),
            (-0.41, -9.4, 2.6, 1.22),
            (-0.56, -10.7, 0.84, 1.14),
            (0.2, -13, 0.05, 0.81),
            (0.18, -16, -0.5, 0.36),
        ],
    )
    yield axis(
        "sill",
        "heart",
        [
            (*trunk.points[2], 1.44),
            (1.45, -2.49, 1.95, 1.31),
            (2.38, -3.43, 0.76, 1.01),
            (3.87, -3.91, 0.22, 0.69),
            (5.61, -3.83, -0.15, 0.52),
            (7.38, -4.05, -0.58, 0.21),
        ],
    )
    yield axis(
        "heel",
        "gate",
        [
            (0.2, -8.1, 5.2, 0.72),
            (1.18, -8.97, 3.15, 0.58),
            (1.57, -9.76, 1.18, 0.68),
            (2.9, -10.41, 0.27, 0.53),
            (5.37, -10.6, -0.38, 0.31),
        ],
    )
    yield axis(
        "bridge",
        "heart",
        [
            (*trunk.points[5], 1.59),
            (-3.68, -0.26, 9.55, 1.38),
            (-6.24, -0.82, 8.37, 1.23),
            (-8.61, -0.75, 6.83, 1.04),
            (-10.36, -1.12, 3.02, 1.13),
            (-11.7, -2.13, 0.78, 0.95),
            (-14.4, -2.55, -0.24, 0.59),
            (-17.3, -3.36, -0.57, 0.18),
        ],
    )
    for i, (a, length, rise, twist) in enumerate(
        [
            (0, 14, 7, 0.36),
            (0.68, 18, 10, -0.28),
            (1.3, 11, 7, 0.24),
            (2.08, 15, 10, 0.31),
            (2.73, 17, 7, -0.18),
            (3.6, 13, 7, -0.26),
            (5.86, 17, 7, 0.19),
        ]
    ):
        start = trunk.points[3 if rise == 7 else 4]
        rows = [(*start, 1.97)]
        for f, h, r, b in [
            (0.21, 0.64, 1.89, 0),
            (0.34, 0.32, 1.53, 0.25),
            (0.46, 0.18, 1.22, 0.55),
            (0.64, 0.089, 0.87, 0.43),
            (0.79, 0.032, 0.62, 0.68),
            (1, -0.08, 0.18, 1),
        ]:
            rows.append((*ray(a + b * twist, length * f, h * rise), r))
        root = axis(f"spur{i}", "heart", rows)
        yield root
        for j in (3, 4):
            p = root.points[j]
            angle = a + (-1) ** j * 0.69
            yield axis(
                f"toe{i}/{j}",
                root.id,
                [
                    (*p, 0.8),
                    (*add(p, ray(angle, 2, -p[2] * 0.66)), 0.64),
                    (*add(p, ray(angle + 0.19, 4, -p[2])), 0.43),
                    (*add(p, ray(angle + 0.47, 6, -p[2] - 0.46)), 0.16),
                ],
            )


def scaffold(trunk):
    # Anchor, bearing, reach, absolute tip elevation, bend, basal radius.
    guides = [
        (4, 186, 26, 19, -0.19, 1.63),
        (5, 19, 27, 23, 0.27, 1.71),
        (5, 100, 22, 26, -0.31, 1.32),
        (6, 298, 21, 21, 0.29, 1.36),
        (6, 240, 26, 28, -0.21, 1.37),
        (7, 148, 23, 31, 0.21, 1.44),
        (7, 63, 24, 29, 0.24, 1.22),
        (8, 344, 24, 32, -0.24, 1.32),
        (8, 202, 21, 35, 0.18, 1.46),
        (9, 282, 18, 34, -0.31, 1.21),
        (9, 111, 20, 38, -0.32, 1.16),
        (10, 39, 16, 39, 0.18, 1.09),
        (10, 163, 15, 40, 0.29, 0.93),
        (11, 324, 12, 42, 0.27, 0.72),
        (12, 213, 10, 45, -0.27, 0.56),
        (13, 79, 6, 45, 0.24, 0.32),
    ]
    axes, buds = [], []
    for i, (base, degrees, length, height, bend, radius) in enumerate(guides):
        rng = random.Random(f"oak/{i}")
        a = math.radians(degrees)
        p = trunk.points[base]
        rows = [(*p, radius)]
        for f, h, r, b in [
            (0.16, 0.32, 0.89, -0.31),
            (0.29, 0.54, 0.73, -0.25),
            (0.41, 0.61, 0.61, 0.01),
            (0.55, 0.66, 0.47, 0.46),
            (0.71, 0.72, 0.34, 0.69),
            (0.84, 0.87, 0.21, 0.78),
            (1, 1, 0.053, 1),
        ]:
            rows.append(
                (
                    *add(
                        p,
                        ray(
                            a + b * bend + rng.uniform(-0.049, 0.049),
                            length * f,
                            (height - p[2]) * h + rng.uniform(-0.92, 0.92),
                        ),
                    ),
                    r * radius,
                )
            )
        branch = axis(f"arm{i}", trunk.id, rows)
        axes.append(branch)
        buds.append((branch.points[-1], a + bend))
        for j in range(10):
            k = 2 + j // 2
            q = branch.points[k]
            angle = a + (-1) ** j * rng.uniform(0.55, 1.78) + bend * k / 7
            span = rng.uniform(5.6, 10.8) * (1.0 if i < 12 else 0.72)
            lift = rng.uniform(2.2, 8.2) if i < 12 else rng.uniform(1.1, 4.5)
            r = branch.radii[k] * rng.uniform(0.41, 0.68)
            rows = [(*q, r)]
            for f in (0.28, 0.51, 0.73, 1):
                rows.append(
                    (
                        *add(
                            q,
                            ray(
                                angle + rng.uniform(-0.19, 0.19),
                                span * f,
                                lift * f + rng.uniform(-0.69, 0.69),
                            ),
                        ),
                        r * (1 - f) + 0.046 * f,
                    )
                )
            lateral = axis(f"{branch.id}/fork{j}", branch.id, rows)
            axes.append(lateral)
            buds.append((lateral.points[-1], angle))
            for m in (1, 2, 3):
                origin = lateral.points[m]
                side = angle + (-1) ** (m + j) * rng.uniform(0.7, 1.76)
                tip = add(
                    origin, ray(side, rng.uniform(2.1, 4.4), rng.uniform(0.4, 3.8))
                )
                knee = add(mix(origin, tip, 0.56), ray(side + 1.57, 0.44, -0.29))
                axes.append(
                    axis(
                        f"{lateral.id}/shoot{m}",
                        lateral.id,
                        [
                            (*origin, min(0.15, lateral.radii[m] * 0.69)),
                            (*knee, 0.062),
                            (*tip, 0.033),
                        ],
                    )
                )
                buds.append((tip, side))
    return axes, buds


def spray(mesh, rng, p, a, color):
    # The four painted bases in tools/packgen/plant_materials.py, in 512 px tiles.
    tile = rng.randrange(4)
    x, y = ((248, 470), (142, 459), (318, 468), (271, 465))[tile]
    d = unit(ray(a, 1, rng.uniform(-1.03, 1.33)))
    side = unit(cross(d, ray(a + 1.57, rng.uniform(-1, 1), 1)))
    # A typical 40 px blade occupies about 9.5 cm in a 1.22 m tile.
    size = rng.uniform(1.06, 1.38)

    def vertex(u, v):
        return add(
            p, add(mul(side, size * (u - x / 512)), mul(d, size * (y / 512 - v)))
        )

    u, v, w, h = leaf_tile(tile)
    mesh.face(
        tuple(vertex(s, t) for s, t in ((0, 0), (1, 0), (1, 1), (0, 1))),
        color,
        surface=LEAF_SURFACE,
        uvs=((u, v), (w, v), (w, h), (u, h)),
    )


def rosette(mesh, index):
    rng = random.Random(f"crown/{index}")
    mesh.feature = f"crown-{index}"
    color = [
        (0.19, 0.38, 0.083),
        (0.32, 0.49, 0.10),
        (0.24, 0.44, 0.12),
        (0.40, 0.56, 0.123),
    ][index]
    forks = []
    for j in range(4):
        elbow = ray(j * 1.6 + index, 0.82, rng.uniform(-0.3, 0.63))
        forks.append(elbow)
        tube(mesh, [(0, 0, 0), elbow], [0.029, 0.022], (0.14, 0.094, 0.052), 5)
    for j in range(16):
        a = j * 2.4 + rng.uniform(-0.5, 0.5)
        end = add(
            (0.83, 0, 0), ray(a, rng.uniform(1.45, 3.18), rng.uniform(-1.53, 2.71))
        )
        start = max(forks, key=lambda p: dot(end, p))
        mid = add(mix(start, end, 0.52), ray(a + 1.57, 0.21, 0.31))
        tube(mesh, [start, mid, end], [0.019, 0.012, 0.005], (0.14, 0.094, 0.052), 4)
        for k in range(15):
            f = rng.uniform(0.26, 1) if k else 1
            p = mix(mid, end, 2 * f - 1) if f > 0.5 else mix(start, mid, 2 * f)
            tint = mul(color, rng.uniform(0.72, 1.16) * (0.95 + p[2] * 0.12))
            spray(mesh, rng, p, a + rng.uniform(-1.9, 1.9), tint)


def deliver(mesh, buds, path):
    """Keep Via's streams and embedded materials, share four leafy branch meshes."""
    mesh.write(path)
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20 : 20 + n])
    primitives = doc["meshes"][0]["primitives"]
    doc["asset"]["generator"] = "Via / Giant tree"
    doc["meshes"] = [
        {"primitives": [p for p in primitives if p["extras"]["feature"] == name]}
        for name in ["broadleaf-wood", *(f"crown-{i}" for i in range(4))]
    ]
    doc["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"] = [
        0.36,
        0.31,
        0.26,
        1.0,
    ]
    rng = random.Random("oak/buds")
    for p, a in buds:
        doc["nodes"].append(
            {
                "mesh": rng.randrange(1, 5),
                "translation": gltf(p),
                "rotation": [0, sin(a / 2), 0, cos(a / 2)],
            }
        )
    doc["nodes"][0]["children"] = list(range(1, len(doc["nodes"])))
    header = json.dumps(doc, separators=(",", ":")).encode()
    header += b" " * (-len(header) % 4)
    path.write_bytes(
        struct.pack(
            "<4sIIII", b"glTF", 2, len(data) + len(header) - n, len(header), 0x4E4F534A
        )
        + header
        + data[20 + n :]
    )


def build(path):
    trunk, *roots = heart()
    axes, buds = scaffold(trunk)
    # Only scaffold and fork wood uses the stock skin. Keep the lower trunk
    # and roots in their own higher-resolution rings for the walk-up view.
    mesh = broadleaf_model(axes, seed=6138)
    mesh.feature = "broadleaf-wood"
    flowing(mesh, trunk, 96, 18)
    for root in roots:
        flowing(
            mesh,
            root,
            48 if root.parent == "heart" else 20,
            7 if root.parent == "heart" else 3,
        )
    # Retain the slender leaf silhouettes in the distant mip levels.
    mesh.materials[LEAF_SURFACE]["alphaCutoff"] = 0.215
    for i in range(4):
        rosette(mesh, i)
    deliver(mesh, buds, path)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
