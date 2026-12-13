"""Optional interference check for convex prisms on a common millimetre lattice."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
from itertools import combinations, pairwise
from math import gcd

Point = tuple[int, int]
Interval = tuple[int, int]


@dataclass(frozen=True)
class Prism:
    """A named planar point cloud and its interval on the common extrusion axis."""

    name: str
    points_mm: tuple[Point, ...]
    extrusion_mm: Interval


@dataclass(frozen=True)
class Interference:
    """A pair that failed the clearance test and its minimum signed depth."""

    first: str
    second: str
    penetration_mm: float


@dataclass(frozen=True)
class _Profile:
    name: str
    hull: tuple[Point, ...]
    extrusion: Interval
    bounds: tuple[Interval, Interval]
    axes: frozenset[Point]


def _cross(a: Point, b: Point, c: Point) -> int:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _half_hull(points: Iterable[Point]) -> list[Point]:
    half: list[Point] = []
    for point in points:
        while len(half) > 1 and _cross(half[-2], half[-1], point) <= 0:
            half.pop()
        half.append(point)
    return half


def _axis(a: Point, b: Point) -> Point:
    x = b[1] - a[1]
    y = a[0] - b[0]
    scale = gcd(x, y)
    if x < 0 or (x == 0 and y < 0):
        scale = -scale
    return x // scale, y // scale


def _profile(part: Prism) -> _Profile:
    points: list[Point] = []
    for point in part.points_mm:
        if len(point) != 2 or any(type(coordinate) is not int for coordinate in point):
            raise ValueError(f"{part.name}: profile needs integer millimetre point pairs")
        points.append((point[0], point[1]))
    if len(part.extrusion_mm) != 2 or any(type(value) is not int for value in part.extrusion_mm):
        raise ValueError(f"{part.name}: extrusion needs two integer millimetre bounds")
    low, high = part.extrusion_mm
    if low >= high:
        raise ValueError(f"{part.name}: extrusion bounds must increase")
    ordered = sorted(set(points))
    hull = tuple(_half_hull(ordered)[:-1] + _half_hull(reversed(ordered))[:-1])
    if len(hull) < 3:
        raise ValueError(f"{part.name}: profile hull needs positive area")
    xs, ys = zip(*hull)
    axes = frozenset(_axis(a, b) for a, b in pairwise((*hull, hull[0])))
    return _Profile(part.name, hull, (low, high), ((min(xs), max(xs)), (min(ys), max(ys))), axes)


def _project(hull: tuple[Point, ...], axis: Point) -> Interval:
    x, y = axis
    values = [px * x + py * y for px, py in hull]
    return min(values), max(values)


def _signed_depth(a: Interval, b: Interval) -> int:
    return min(a[1] - b[0], b[1] - a[0])


def _less(left: tuple[int, int], right: tuple[int, int]) -> bool:
    """Compare signed depth / sqrt(axis length squared), without computing roots."""
    a, a_scale = left
    b, b_scale = right
    return a * abs(a) * b_scale < b * abs(b) * a_scale


def _pair_depth(first: _Profile, second: _Profile, limit: tuple[int, int]) -> float | None:
    # The depth axis often rejects a pair without projecting any hull vertices.
    depth = (_signed_depth(first.extrusion, second.extrusion), 1)
    if not _less(limit, depth):
        return None
    if limit[0] >= 0 and any(
        _signed_depth(a, b) <= 0 for a, b in zip(first.bounds, second.bounds)
    ):
        return None
    for axis in sorted(first.axes | second.axes):
        x, y = axis
        trial = (
            _signed_depth(_project(first.hull, axis), _project(second.hull, axis)),
            x * x + y * y,
        )
        if not _less(limit, trial):
            return None
        if _less(trial, depth):
            depth = trial
    numerator, scale = depth
    precision = max(36, Decimal(numerator).adjusted() + 22)
    with localcontext(Context(prec=precision, rounding=ROUND_HALF_EVEN)):
        value = Decimal(numerator) / Decimal(scale).sqrt()
        return float(value.quantize(Decimal("0.000000001")))


def find_interferences(
    parts: Iterable[Prism], clearance_mm: float = 0.0
) -> tuple[Interference, ...]:
    """Find named pairs whose signed depth strictly exceeds minus clearance_mm.

    With zero clearance, contact is allowed. Positive clearance requires a gap
    along one tested axis. Negative clearance allows some overlap. Convex hulls
    and extrusion intervals conservatively enclose bevels and other relief.
    """
    if type(clearance_mm) not in (int, float):
        raise ValueError("clearance_mm must be a finite number")
    try:
        clearance = Fraction(str(clearance_mm))
    except ValueError as error:
        raise ValueError("clearance_mm must be a finite number") from error
    limit = (-clearance.numerator, clearance.denominator**2)

    profiles: dict[str, _Profile] = {}
    for part in parts:
        if not isinstance(part.name, str) or not part.name.strip():
            raise ValueError("each prism needs a nonempty name")
        if part.name in profiles:
            raise ValueError(f"duplicate prism name: {part.name}")
        profiles[part.name] = _profile(part)

    results: list[Interference] = []
    for first, second in combinations(sorted(profiles), 2):
        depth = _pair_depth(profiles[first], profiles[second], limit)
        if depth is not None:
            results.append(Interference(first, second, depth))
    return tuple(results)
