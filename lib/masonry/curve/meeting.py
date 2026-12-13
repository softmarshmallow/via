"""Authoring-time fits and local measurements for declared meetings."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import localcontext

from .planner import _CONTEXT, _TICKS, _input_ticks

Number = float | int
Span = tuple[Number, Number]
Point = tuple[Number, Number, Number]
Triangle = tuple[Point, Point, Point]
_LatticePoint = tuple[int, int, int]
_LatticeTriangle = tuple[_LatticePoint, _LatticePoint, _LatticePoint]
_ProbeEdge = tuple[int, int, int, bool]


def _round_ratio(numerator: int, denominator: int) -> int:
    whole, remainder = divmod(numerator, denominator)
    return whole + (
        2 * remainder > denominator or (2 * remainder == denominator and whole % 2 == 1)
    )


def _ticks(value: Number, location: str) -> int:
    try:
        with localcontext(_CONTEXT):
            return _input_ticks(value, location)
    except ValueError as error:
        raise ValueError(
            f"{error} mm; check the units and supply a finite value"
        ) from error


def _mm(ticks: int) -> Number:
    whole, remainder = divmod(ticks, _TICKS)
    return ticks / _TICKS if remainder else whole


def _dimension(value: Number, location: str) -> int:
    ticks = _ticks(value, location)
    if value < 0:
        raise ValueError(
            f"{location}: {value} mm is negative; use a nonnegative dimension"
        )
    return ticks


def fit_between(
    name: str,
    lower_mm: Number,
    upper_mm: Number,
    *,
    inset_mm: Number = 0,
    min_span_mm: Number = 0,
    max_span_mm: Number | None = None,
) -> Span:
    """Extend from the ordered anchors by the inset and enforce the span bounds."""
    lower = _ticks(lower_mm, f"{name} lower anchor")
    upper = _ticks(upper_mm, f"{name} upper anchor")
    if lower >= upper:
        raise ValueError(
            f"{name}: lower anchor {_mm(lower)} mm and upper anchor {_mm(upper)} mm "
            "are not strictly ordered; move the upper anchor above the lower"
        )

    inset = _dimension(inset_mm, f"{name} inset")
    minimum = _dimension(min_span_mm, f"{name} minimum span")
    maximum = (
        None if max_span_mm is None else _dimension(max_span_mm, f"{name} maximum span")
    )
    if maximum is not None and minimum > maximum:
        raise ValueError(
            f"{name}: minimum span {_mm(minimum)} mm exceeds maximum {_mm(maximum)} mm; "
            "increase the maximum or reduce the minimum"
        )

    start, end = lower - inset, upper + inset
    length = end - start
    location = f"{name} between anchors {_mm(lower)} and {_mm(upper)} mm"
    if length < minimum:
        raise ValueError(
            f"{location}: fitted span {_mm(length)} mm is below minimum {_mm(minimum)} mm; "
            "increase anchor separation or inset, or choose a shorter minimum span"
        )
    if maximum is not None and length > maximum:
        raise ValueError(
            f"{location}: fitted span {_mm(length)} mm exceeds maximum {_mm(maximum)} mm; "
            "reduce anchor separation or inset, or choose a longer maximum span"
        )
    return _mm(start), _mm(end)


def check_contact(
    name: str,
    first: Span,
    second: Span,
    *,
    max_gap_mm: Number = 0,
    max_overlap_mm: Number = 0,
) -> Number:
    """Return the signed seam distance between two ordered spans on one line."""
    a, b = _ordered_span(first, f"{name} first span")
    c, d = _ordered_span(second, f"{name} second span")
    if a > c or b > d:
        raise ValueError(
            f"{name}: first span {first} mm and second span {second} mm are out of order; "
            "supply spans in travel order with nondecreasing starts and ends"
        )

    maximum_gap = _dimension(max_gap_mm, f"{name} maximum gap")
    maximum_overlap = _dimension(max_overlap_mm, f"{name} maximum overlap")
    distance = c - b
    location = f"{name} at first end {_mm(b)} mm and second start {_mm(c)} mm"
    if distance > maximum_gap:
        raise ValueError(
            f"{location}: gap +{_mm(distance)} mm exceeds {_mm(maximum_gap)} mm; "
            "move the faces closer or increase the allowed gap"
        )
    if distance < -maximum_overlap:
        raise ValueError(
            f"{location}: overlap {_mm(distance)} mm exceeds the {_mm(maximum_overlap)} mm allowance; "
            "move the faces apart or increase the allowed overlap"
        )
    return _mm(distance)


def _ordered_span(span: Span, location: str) -> tuple[int, int]:
    try:
        first, second = span
    except (TypeError, ValueError) as error:
        raise ValueError(f"{location}: supply two endpoints in mm") from error
    start = _ticks(first, f"{location} start")
    end = _ticks(second, f"{location} end")
    if start >= end:
        raise ValueError(
            f"{location}: {span} mm has no positive length; supply start < end"
        )
    return start, end


def _triangle_ticks(triangle: Triangle, index: int, location: str) -> _LatticeTriangle:
    try:
        a, b, c = triangle
        label = f"triangle {index} vertex coordinate"
        vertices = []
        for vertex in (a, b, c):
            x, y, z = vertex
            vertices.append((_ticks(x, label), _ticks(y, label), _ticks(z, label)))
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"{location}: triangle {index} needs three finite (x, y, z) vertices; {error}"
        ) from error
    return vertices[0], vertices[1], vertices[2]


def _probe_edge(a: _LatticePoint, b: _LatticePoint) -> _ProbeEdge:
    ax, ay, _ = a
    bx, by, _ = b
    # Exactly one direction of a shared edge owns its projected boundary.
    return ay - by, bx - ax, ax * by - ay * bx, by > ay or (by == ay and bx < ax)


@dataclass(frozen=True, slots=True)
class _ProjectedTriangle:
    bounds: tuple[int, int, int, int]
    edges: tuple[_ProbeEdge, _ProbeEdge, _ProbeEdge]
    heights: tuple[int, int, int]
    area: int
    delta: int

    def crossing(self, x: int, y: int) -> tuple[int, int] | None:
        x0, y0, x1, y1 = self.bounds
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return None

        numerator = 0
        for (kx, ky, offset, owns_edge), height in zip(self.edges, self.heights):
            weight = kx * x + ky * y + offset
            if weight < 0 or (weight == 0 and not owns_edge):
                return None
            numerator += weight * height
        return _round_ratio(numerator, self.area), self.delta


def _project_triangle(
    triangle: _LatticeTriangle, axis: int = 2
) -> _ProjectedTriangle | None:
    u, v = (axis + 1) % 3, (axis + 2) % 3
    a, b, c = ((point[u], point[v], point[axis]) for point in triangle)
    area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if area == 0:
        return None
    delta = -1
    # Normalize to a CCW projection, retaining the normal sign for winding.
    if area < 0:
        b, c = c, b
        area = -area
        delta = 1
    return _ProjectedTriangle(
        (
            min(a[0], b[0], c[0]),
            min(a[1], b[1], c[1]),
            max(a[0], b[0], c[0]),
            max(a[1], b[1], c[1]),
        ),
        (_probe_edge(b, c), _probe_edge(c, a), _probe_edge(a, b)),
        (a[2], b[2], c[2]),
        area,
        delta,
    )


def _occupied_intervals(
    triangles: Iterable[_ProjectedTriangle], x: int, y: int, location: str, axis: str
) -> tuple[tuple[int, int], ...]:
    crossings: dict[int, int] = {}
    for triangle in triangles:
        crossing = triangle.crossing(x, y)
        if crossing is not None:
            height, delta = crossing
            crossings[height] = crossings.get(height, 0) + delta

    spans = []
    start = count = 0
    for height, delta in sorted(crossings.items()):
        next_count = count + delta
        if next_count < 0:
            raise ValueError(
                f"{location} at {axis}={_mm(height)} mm: negative winding; "
                "close the input solids and orient faces outward"
            )
        if count == 0 and next_count > 0:
            start = height
        elif count > 0 and next_count == 0:
            spans.append((start, height))
        count = next_count
    if count:
        raise ValueError(
            f"{location} at {axis}={_mm(height)} mm: unclosed winding; "
            "close the input solids and orient faces outward"
        )
    return tuple(spans)


def solid_intervals(
    triangles: Iterable[Triangle], at: tuple[Number, Number]
) -> tuple[Span, ...]:
    """Return the union of occupied Z spans on a vertical probe through oriented solids."""
    try:
        probe_x, probe_y = at
    except (TypeError, ValueError) as error:
        raise ValueError("vertical probe: supply an (x, y) position in mm") from error
    x = _ticks(probe_x, "vertical probe x")
    y = _ticks(probe_y, "vertical probe y")
    location = f"vertical probe {at} mm"
    projected = (
        projection
        for index, triangle in enumerate(triangles)
        if (projection := _project_triangle(_triangle_ticks(triangle, index, location)))
        is not None
    )
    return tuple(
        (_mm(start), _mm(end))
        for start, end in _occupied_intervals(projected, x, y, location, "z")
    )
