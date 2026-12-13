"""Ruins garden mesh helpers and compatibility imports."""

from itertools import pairwise

from vegetation.appearance._mesh import (
    UP,
    Mesh,
    add,
    cross,
    dot,
    gltf,
    mix,
    mul,
    shade,
    sub,
    triangle_tangents,
    tube,
    unit,
)

__all__ = [
    "UP",
    "Mesh",
    "add",
    "cross",
    "dot",
    "gltf",
    "leaf",
    "mix",
    "mul",
    "prism",
    "shade",
    "stone",
    "sub",
    "triangle_tangents",
    "tube",
    "unit",
]


def leaf(mesh, a, b, width, side, color, fold=0.02):
    mid = mix(a, b, 0.46)
    edge = mul(unit(side), width)
    ridge = add(mid, (0, 0, fold))
    left, right = add(mid, edge), sub(mid, edge)
    mesh.face((a, right, b, ridge), color, foliage=True)
    mesh.face((a, ridge, b, left), shade(color, 0.85), foliage=True)


def stone(mesh, low, high, color, rng, bevel=0.05):
    x0, y0, z0 = low
    x1, y1, z1 = high
    b = min(bevel, (x1 - x0) / 3, (y1 - y0) / 3, (z1 - z0) / 3)

    def ring(z, inset):
        xa, xb, ya, yb = x0 + inset, x1 - inset, y0 + inset, y1 - inset
        return [
            (xa + b, ya, z),
            (xb - b, ya, z),
            (xb, ya + b, z),
            (xb, yb - b, z),
            (xb - b, yb, z),
            (xa + b, yb, z),
            (xa, yb - b, z),
            (xa, ya + b, z),
        ]

    rings = [ring(z0, b * 0.6), ring(z0 + b, 0), ring(z1 - b, 0), ring(z1, b * 0.55)]
    rings = [
        [(x, y, z + rng.uniform(-0.25, 0.25) * b) for x, y, z in ring] for ring in rings
    ]
    for low_ring, high_ring in pairwise(rings):
        for i in range(8):
            j = (i + 1) % 8
            mesh.face(
                (low_ring[i], low_ring[j], high_ring[j], high_ring[i]),
                shade(color, rng.uniform(0.83, 1.10)),
            )
    mesh.face(rings[-1], shade(color, 1.08))
    mesh.face(rings[0][::-1], shade(color, 0.74))


def prism(mesh, polygon, front, back, color, *, surface=None):
    """Extrude an X/Z polygon wound clockwise as seen on the X/Z plane."""
    a = [(x, front, z) for x, z in polygon]
    b = [(x, back, z) for x, z in polygon]
    mesh.face(a[::-1], color, surface=surface)
    mesh.face(b, shade(color, 0.83), surface=surface)
    for i in range(len(a)):
        j = (i + 1) % len(a)
        mesh.face((a[i], a[j], b[j], b[i]), shade(color, 0.88), surface=surface)
