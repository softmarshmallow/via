"""Plan circular opening profiles and cut planar stock (spec/masonry.md)."""

from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache
from itertools import pairwise

from .planner import (
    _CONTEXT,
    _PI,
    _TICKS,
    _cross,
    _input_ticks,
    _number,
    _point,
    _sin_cos,
)

_OPENING_STATIONS = (0, 0.12, 0.25, 0.37, 0.50, 0.62, 0.74, 0.84, 0.92, 1)
Point = tuple[float, float]
Polygon = tuple[Point, ...]


@lru_cache(maxsize=128)
def _sweep(radius, centre):
    height = ((radius - centre) * (radius + centre)).sqrt()
    # atan2(height, centre) = 2 * atan(height / (radius + centre)).
    # Two more half-angle reductions bound the Taylor series argument by 0.2.
    tangent = height / (radius + centre)
    for _ in range(2):
        tangent /= 1 + (1 + tangent * tangent).sqrt()
    square = -tangent * tangent
    angle = term = tangent
    for n in range(1, 32):
        term *= square
        angle += term / (2 * n + 1)
    return 8 * angle * 180 / _PI, height


def _mm(points):
    return tuple((x / _TICKS, z / _TICKS) for x, z in points)


def _side(side):
    if type(side) is not int or side not in (-1, 1):
        raise ValueError("side must be -1 (left) or 1 (right)")
    return side


def _turns(points):
    return (_cross(points[i - 2], points[i - 1], p) for i, p in enumerate(points))


def _polygon_input(vertices, label):
    try:
        with localcontext(_CONTEXT):
            points = tuple(
                _point(p, f"{label} vertex {i}") for i, p in enumerate(vertices, 1)
            )
    except TypeError as exc:
        raise ValueError(f"{label} needs a sequence of planar points in mm") from exc
    return _validated_polygon(points, label)


@lru_cache(maxsize=256)
def _validated_polygon(points, label):
    if len(points) < 3 or len(set(points)) != len(points):
        raise ValueError(
            f"{label} needs at least three distinct vertices on the 0.001 mm lattice"
        )
    edges = tuple(pairwise(points + points[:1]))
    if not any(turn > 0 for turn in _turns(points)) or any(
        _cross(a, b, p) < 0 for a, b in edges for p in points
    ):
        raise ValueError(f"{label} must be a convex counterclockwise polygon")
    return points


@dataclass(frozen=True)
class Arch:
    """Two circular branches joined at the crown in a vertical local plane."""

    x_mm: float
    half_width_mm: float
    spring_mm: float
    rise_mm: float
    _x: int = field(init=False, repr=False)
    _width: int = field(init=False, repr=False)
    _spring: int = field(init=False, repr=False)
    _rise: int = field(init=False, repr=False)
    _centre: Decimal = field(init=False, repr=False)

    def __post_init__(self):
        with localcontext(_CONTEXT):
            x = _input_ticks(self.x_mm, "x_mm")
            width_mm = _number(self.half_width_mm, "half_width_mm")
            rise_mm = _number(self.rise_mm, "rise_mm")
            width = round(width_mm * _TICKS)
            spring = _input_ticks(self.spring_mm, "spring_mm")
            rise = round(rise_mm * _TICKS)
            if width <= 0:
                raise ValueError(
                    "half_width_mm must be positive on the 0.001 mm lattice"
                )
            if rise_mm < width_mm:
                raise ValueError("rise_mm must be at least half_width_mm")
            centre = Decimal((rise - width) * (rise + width)) / (2 * width)
        object.__setattr__(self, "_x", x)
        object.__setattr__(self, "_width", width)
        object.__setattr__(self, "_spring", spring)
        object.__setattr__(self, "_rise", rise)
        object.__setattr__(self, "_centre", centre)
        object.__setattr__(self, "x_mm", x / _TICKS)
        object.__setattr__(self, "half_width_mm", width / _TICKS)
        object.__setattr__(self, "spring_mm", spring / _TICKS)
        object.__setattr__(self, "rise_mm", rise / _TICKS)

    @property
    def crown_mm(self) -> float:
        return (self._spring + self._rise) / _TICKS

    def _radius(self, grow):
        width = self._width + grow
        if width <= 0:
            raise ValueError(
                "grow_mm must leave a positive half-width on the 0.001 mm lattice"
            )
        return self._centre + width

    def _point(self, side, t, radius):
        if t == 0:
            return round(self._x + side * (radius - self._centre)), self._spring
        sweep, height = _sweep(radius, self._centre)
        if t == 1:
            return self._x, round(self._spring + height)
        sine, cosine = _sin_cos(t * sweep)
        return (
            round(self._x + side * (radius * cosine - self._centre)),
            round(self._spring + radius * sine),
        )

    def point(self, side: int, t: float, grow_mm: float = 0) -> Point:
        """Sample one branch from spring (0) to crown (1)."""
        side = _side(side)
        with localcontext(_CONTEXT):
            station = _number(t, "t")
            if not 0 <= station <= 1:
                raise ValueError("t must be between 0 and 1")
            radius = self._radius(_input_ticks(grow_mm, "grow_mm"))
            x, z = self._point(side, station, radius)
        return x / _TICKS, z / _TICKS

    def opening(self, floor_mm: float, grow_mm: float = 0) -> Polygon:
        """Return the CCW arch and its vertical jambs down to the floor."""
        with localcontext(_CONTEXT):
            floor = _input_ticks(floor_mm, "floor_mm")
            if floor > self._spring:
                raise ValueError("floor_mm must be at or below spring_mm")
            radius = self._radius(_input_ticks(grow_mm, "grow_mm"))
            stations = tuple(Decimal(str(t)) for t in _OPENING_STATIONS)
            right = tuple(self._point(1, t, radius) for t in stations)
            left = tuple((2 * self._x - x, z) for x, z in reversed(right[:-1]))
            jambs = (
                ((left[-1][0], floor), (right[0][0], floor))
                if floor < self._spring
                else ()
            )
            return _mm(
                _validated_polygon(jambs + right + left, "opening; enlarge the profile")
            )

    def band(
        self,
        side: int,
        joints,
        inner_mm: float,
        outer_mm: float,
        *,
        gap: float = 0.0,
    ) -> tuple[Polygon, ...]:
        """Lay CCW sectors at the supplied joints, trimming the interior ends."""
        side = _side(side)
        with localcontext(_CONTEXT):
            try:
                stations = tuple(_number(t, "joints fraction") for t in joints)
            except TypeError as exc:
                raise ValueError(
                    "joints must be a sequence of fractions from 0 to 1"
                ) from exc
            if (
                len(stations) < 2
                or stations[0] != 0
                or stations[-1] != 1
                or any(a >= b for a, b in pairwise(stations))
            ):
                raise ValueError("joints must strictly increase from 0 to 1")
            trim = _number(gap, "gap")
            if trim < 0:
                raise ValueError("gap must be nonnegative")
            inner = _input_ticks(inner_mm, "inner_mm")
            outer = _input_ticks(outer_mm, "outer_mm")
            if inner <= -self._width or outer <= inner:
                raise ValueError(
                    "band offsets need -half_width_mm < inner_mm < outer_mm"
                )
            inner_radius, outer_radius = self._radius(inner), self._radius(outer)
            pieces = []
            for i, (a, b) in enumerate(pairwise(stations), 1):
                start = a + trim if a != 0 else a
                end = b - trim if b != 1 else b
                if end <= start:
                    raise ValueError(
                        f"gap consumes band sector {i}; reduce gap or move its joints"
                    )
                piece = (
                    self._point(side, start, inner_radius),
                    self._point(side, start, outer_radius),
                    self._point(side, end, outer_radius),
                    self._point(side, end, inner_radius),
                )
                if side == -1:
                    piece = piece[::-1]
                if any(turn <= 0 for turn in _turns(piece)):
                    raise ValueError(
                        f"band sector {i} collapses; widen its joints or offsets"
                    )
                pieces.append(_mm(piece))
            return tuple(pieces)


def _bounds(points):
    xs, zs = zip(*points)
    return min(xs), min(zs), max(xs), max(zs)


def _area2(points):
    return sum(x * v - z * u for (x, z), (u, v) in pairwise(points + points[:1]))


def _split(points, a, b):
    """Make both half-plane intersections using one exact point at each crossing."""
    positive, negative = [], []
    p = points[-1]
    d = _cross(a, b, p)
    for q in points:
        e = _cross(a, b, q)
        if (d < 0 < e) or (e < 0 < d):
            t = Fraction(d) / (d - e)
            cut = tuple(x + (y - x) * t for x, y in zip(p, q))
            positive.append(cut)
            negative.append(cut)
        if e >= 0:
            positive.append(q)
        if e <= 0:
            negative.append(q)
        p, d = q, e
    return tuple(positive), tuple(negative)


def _rounded_piece(points):
    # The convex hull restores convexity if a nearly collinear corner rounds
    # inward. Monotone chains start at the minimum (x, z) and finish CCW.
    vertices = sorted({(round(x), round(z)) for x, z in points})

    def chain(ordered):
        side = []
        for p in ordered:
            while len(side) >= 2 and _cross(side[-2], side[-1], p) <= 0:
                side.pop()
            side.append(p)
        return side[:-1]

    return tuple(chain(vertices) + chain(reversed(vertices)))


def _partition(stock, opening, bounds):
    """Return an exact convex partition before the caller rounds or joins it."""
    sx1, sz1, sx2, sz2 = _bounds(stock)
    ox1, oz1, ox2, oz2 = bounds
    if sx1 >= ox2 or sx2 <= ox1 or sz1 >= oz2 or sz2 <= oz1:
        return (stock,)

    remainder = stock
    outside = []
    for a, b in pairwise(opening + opening[:1]):
        remainder, piece = _split(remainder, a, b)
        if len(remainder) < 3 or _area2(remainder) == 0:
            return (stock,)
        if len(piece) >= 3:
            outside.append(piece)
    return tuple(outside)


def cut_opening(polygon_mm, opening_mm) -> tuple[Polygon, ...]:
    """Return a convex partition of CCW stock outside a convex CCW opening."""
    stock = _polygon_input(polygon_mm, "stock")
    opening = _polygon_input(opening_mm, "opening")
    outside = _partition(stock, opening, _bounds(opening))
    if outside == (stock,):
        return (_mm(stock),)
    return tuple(
        _mm(piece) for points in outside if len(piece := _rounded_piece(points)) >= 3
    )
