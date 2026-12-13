"""Recover the physical outlines and caps of cut masonry stock."""

from collections import defaultdict
from decimal import localcontext
from fractions import Fraction
from functools import cmp_to_key
from itertools import pairwise

from .planner import _CONTEXT, _check_crossings, _cross, _point
from .profile import Point, Polygon, _area2, _bounds, _mm, _partition, _polygon_input

Triangle = tuple[Point, Point, Point]


class _OutlineHole(ValueError):
    """An exact remainder cannot be represented by simple outer outlines."""


def _boundary_edges(pieces):
    # Net directed coverage on each line cancels seams even when one side
    # subdivides an edge that the other side holds whole.
    lines = defaultdict(lambda: defaultdict(int))
    for piece in pieces:
        for a, b in pairwise(piece + piece[:1]):
            if a == b:
                continue
            if a[0] == b[0]:
                line = (None, a[0])
            else:
                slope = Fraction(b[1] - a[1]) / (b[0] - a[0])
                line = (slope, a[1] - slope * a[0])
            start, end = sorted((a, b))
            direction = 1 if start == a else -1
            lines[line][start] += direction
            lines[line][end] -= direction

    for events in lines.values():
        direction = 0
        for start, end in pairwise(sorted(events)):
            direction += events[start]
            if direction > 0:
                yield start, end
            elif direction < 0:
                yield end, start


def _next_vertex(a, b, outgoing):
    if len(outgoing) == 1:
        return outgoing[0]

    # Take the first edge clockwise from the reverse arrival. At a point
    # contact this follows the occupied wedge, keeping its material on the left.
    dx, dz = a[0] - b[0], a[1] - b[1]

    def clockwise_coordinates(p):
        x, z = p[0] - b[0], p[1] - b[1]
        return dx * x + dz * z, dz * x - dx * z

    vectors = {vertex: clockwise_coordinates(vertex) for vertex in outgoing}

    def half(x, z):
        return z < 0 or (z == 0 and x < 0)

    def compare(p, q):
        x, z = vectors[p]
        u, v = vectors[q]
        if half(x, z) != half(u, v):
            return 1 if half(x, z) else -1
        return (u * z > x * v) - (u * z < x * v)

    return min(outgoing, key=cmp_to_key(compare))


def _boundary_cycles(edges):
    outgoing = defaultdict(list)
    for a, b in edges:
        outgoing[a].append(b)
    remaining = set(edges)
    while remaining:
        start = edge = min(remaining)
        points = []
        visited = set()
        while edge in remaining:
            remaining.remove(edge)
            a, b = edge
            if a in visited:
                raise _OutlineHole(
                    "cut leaves a hole or boundary pinched at a vertex; "
                    "move the opening to meet the stock along an edge"
                )
            visited.add(a)
            points.append(a)
            if not outgoing[b]:
                raise ValueError("cut does not leave closed stock outlines")
            edge = b, _next_vertex(a, b, outgoing[b])
        if edge != start:
            raise ValueError("cut does not leave closed stock outlines")
        yield tuple(points)


def _between(a, b, c):
    return a <= b <= c or c <= b <= a


def _clean_outline(points):
    points = tuple(a for a, b in pairwise(points + points[:1]) if a != b)
    while len(points) >= 3:
        clean = tuple(
            b
            for a, b, c in zip(
                points[-1:] + points[:-1], points, points[1:] + points[:1]
            )
            if _cross(a, b, c) != 0 or not _between(a, b, c)
        )
        if clean == points:
            break
        points = clean
    return points


def cut_outlines(stock_mm, openings_mm) -> tuple[Polygon, ...]:
    """Return clean CCW outlines of convex stock less the convex CCW openings.

    All points are in mm on the 0.001 mm lattice. Components that meet only
    at a point have separate outlines. Enclosed holes raise ValueError.
    """
    stock = _polygon_input(stock_mm, "stock")
    try:
        openings = tuple(
            _polygon_input(vertices, f"opening {i}")
            for i, vertices in enumerate(openings_mm, 1)
        )
    except TypeError as exc:
        raise ValueError("openings_mm needs a sequence of opening polygons") from exc

    pieces = (stock,)
    for opening in openings:
        bounds = _bounds(opening)
        pieces = tuple(
            piece
            for stock_piece in pieces
            for piece in _partition(stock_piece, opening, bounds)
            if piece is stock_piece or _area2(piece) > 0
        )
        if not pieces:
            return ()

    cycles = (
        (stock,)
        if pieces == (stock,)
        else _boundary_cycles(tuple(_boundary_edges(pieces)))
    )
    outlines = []
    for cycle in cycles:
        if _area2(cycle) < 0:
            raise _OutlineHole(
                "cut leaves an enclosed hole; extend the opening to a stock edge"
            )
        # Remove exact straight seams before rounding so the intermediate
        # lattice points cannot turn a straight physical face into several.
        points = _clean_outline(cycle)
        points = _clean_outline(tuple((round(x), round(z)) for x, z in points))
        if len(points) < 3:
            continue
        if len(set(points)) != len(points) or any(
            _cross(points[i - 2], points[i - 1], p) == 0 for i, p in enumerate(points)
        ):
            raise ValueError("cut stock outline pinches on the 0.001 mm lattice")
        _check_crossings(
            (("outline", points, True),), "cut stock outline crosses on the lattice"
        )
        if _area2(points) <= 0:
            continue
        first = points.index(min(points))
        outlines.append(_mm(points[first:] + points[:first]))
    return tuple(sorted(outlines))


def triangulate_face(polygon_mm) -> tuple[Triangle, ...]:
    """Triangulate a simple face in mm into CCW triangles on the 0.001 mm lattice.

    Either winding is accepted. Distinct collinear boundary vertices are kept
    so the cap can share edges with every supplied side.
    """
    try:
        with localcontext(_CONTEXT):
            points = tuple(
                _point(p, f"face vertex {i}") for i, p in enumerate(polygon_mm, 1)
            )
    except TypeError as exc:
        raise ValueError("face needs a sequence of planar points in mm") from exc
    if len(points) < 3 or len(set(points)) != len(points):
        raise ValueError(
            "face needs at least three distinct vertices on the 0.001 mm lattice"
        )

    _check_crossings((("face", points, True),), "face must be a simple polygon")
    for i, b in enumerate(points):
        a, c = points[i - 1], points[(i + 1) % len(points)]
        if _cross(a, b, c) == 0 and not _between(a, b, c):
            raise ValueError(
                "face must be a simple polygon without overlapping adjacent edges"
            )
    area = _area2(points)
    if area == 0:
        raise ValueError("face needs a nonzero area on the 0.001 mm lattice")
    vertices = list(points if area > 0 else reversed(points))

    triangles = []
    while len(vertices) > 3:
        for i, b in enumerate(vertices):
            a, c = vertices[i - 1], vertices[(i + 1) % len(vertices)]
            if _cross(a, b, c) <= 0:
                continue
            if any(
                p not in (a, b, c)
                and _cross(a, b, p) >= 0
                and _cross(b, c, p) >= 0
                and _cross(c, a, p) >= 0
                for p in vertices
            ):
                continue
            triangles.append(_mm((a, b, c)))
            del vertices[i]
            break
        else:
            raise ValueError("face could not be triangulated on the 0.001 mm lattice")
    triangles.append(_mm(tuple(vertices)))
    return tuple(triangles)
