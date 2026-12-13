"""Resolve exposed limestone relief without moving the seams of the cave meshes."""

from collections import Counter
from math import cos, hypot, sin


def bedding(x, y, z):
    """Return the local strike of inclined, offset limestone beds."""
    fold = 0.19 * sin(0.69 * x + 0.37 * y) + 0.08 * sin(1.51 * x - 0.73 * y)
    joint = 0.5 + 0.5 * sin(1.23 * x - 0.86 * y + 0.39 * z)
    return z + 0.15 * x - 0.11 * y + fold + 0.23 * joint**8


def _relief(x, y, z):
    bed = bedding(x, y, z)
    bedding_face = 0.62 * sin(9.7 * bed) + 0.26 * sin(18.9 * bed + 0.9)
    solution = sin(2.1 * x + 2.7 * y) * cos(3.9 * bed - 0.9 * x)
    scallop = 0.5 + 0.5 * sin(7.3 * bed + 1.4 * solution)
    joint = 0.5 + 0.5 * cos(3.35 * x + 2.65 * y - 1.18 * z + solution)
    scrape = 0.25 + 0.75 * (0.5 + 0.5 * cos(0.99 * x - 0.72 * y + z))
    return scrape * (0.47 * bedding_face - 0.59 * scallop**7 * joint**3) + (
        0.11 * sin(15.5 * x + 9.7 * y - 6.0 * z) * abs(solution)
    )


def _face_normal(a, b, c):
    u = [b[axis] - a[axis] for axis in range(3)]
    v = [c[axis] - a[axis] for axis in range(3)]
    return tuple(u[j] * v[k] - u[k] * v[j] for j, k in ((1, 2), (2, 0), (0, 1)))


def expose(points, triangles, strength, spacing):
    """Subdivide long internal edges and cut relief on the existing stone faces."""
    edges = Counter()
    directions = [[0.0, 0.0, 0.0] for _ in points]
    for a, b, c in triangles:
        normal = _face_normal(points[a], points[b], points[c])
        for index in (a, b, c):
            for axis in range(3):
                directions[index][axis] += normal[axis]
        edges.update(tuple(sorted(pair)) for pair in ((a, b), (b, c), (c, a)))

    boundary = {point for edge, count in edges.items() if count != 2 for point in edge}

    vertices = list(points)
    scales = [0.0 if index in boundary else 0.67 for index in range(len(points))]
    midpoints = {}
    for (a, b), count in edges.items():
        if (
            count != 2
            or hypot(*(x - y for x, y in zip(points[a], points[b]))) < spacing
        ):
            continue
        center = tuple((x + y) / 2 for x, y in zip(points[a], points[b], strict=True))
        direction = [x + y for x, y in zip(directions[a], directions[b], strict=True)]
        midpoints[(a, b)] = len(vertices)
        scale = 0.56 if a in boundary or b in boundary else 1.0
        vertices.append(center)
        directions.append(direction)
        scales.append(scale)

    faces = []
    for a, b, c in triangles:
        ab, bc, ca = [
            midpoints.get(tuple(sorted(pair))) for pair in ((a, b), (b, c), (c, a))
        ]
        count = (ab is not None) + (bc is not None) + (ca is not None)
        if count == 0:
            faces.append((a, b, c))
        elif count == 3:
            faces.extend(((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)))
        elif count == 1:
            if bc is not None:
                a, b, c, ab = b, c, a, bc
            elif ca is not None:
                a, b, c, ab = c, a, b, ca
            faces.extend(((a, ab, c), (ab, b, c)))
        else:
            if ab is None:
                a, b, c, ab, bc = b, c, a, bc, ca
            elif bc is None:
                a, b, c, ab, bc = c, a, b, ca, ab
            faces.extend(((a, ab, c), (ab, bc, c), (ab, b, bc)))
    # Keep the offset below a fraction of the narrowest adjoining triangle's
    # altitude. Thin bedding edges retain their orientation under displacement.
    caps = [float("inf")] * len(vertices)
    for a, b, c in faces:
        area = hypot(*_face_normal(vertices[a], vertices[b], vertices[c]))
        for point, left, right in ((a, b, c), (b, c, a), (c, a, b)):
            span = hypot(
                *(x - y for x, y in zip(vertices[left], vertices[right], strict=True))
            )
            if span:
                caps[point] = min(caps[point], 0.19 * area / span)

    for index, point in enumerate(vertices):
        direction = directions[index]
        length = hypot(*direction)
        if scales[index] and length > 1e-10:
            amount = _relief(*point) * strength * scales[index]
            amount = max(-caps[index], min(caps[index], amount))
            vertices[index] = tuple(
                x + n / length * amount for x, n in zip(point, direction, strict=True)
            )
    return vertices, faces
