"""Direct point queries for offline authoring (Appearance §§3–4.1).

Use rational arithmetic on the written decimal values up to each geometric
decision. The reporting tolerance must never widen a closed rectangle.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from math import hypot, isfinite, ulp
from typing import Literal


class GeometryError(ValueError):
    """The requested measurement could not be established from these inputs."""

    def __init__(self, reason: str, *, outcome: str = "unresolved"):
        super().__init__(reason)
        self.reason = reason
        self.outcome = outcome


def scalar(value, name: str) -> Fraction:
    """Interpret a float by its round-trip decimal spelling, avoiding binary edge drift."""
    if isinstance(value, Fraction):
        return value
    if isinstance(value, float) and isfinite(value):
        return Fraction(str(value))
    if isinstance(value, Decimal) and value.is_finite():
        return Fraction(value)
    if isinstance(value, int) and not isinstance(value, bool):
        return Fraction(value)
    raise GeometryError(f"invalid_{name}", outcome="invalid")


def _sequence(values, size, name):
    if (not isinstance(values, Sequence) or isinstance(values, (str, bytes, bytearray))
            or len(values) != size):
        raise GeometryError(f"invalid_{name}", outcome="invalid")
    return values


def vector(values, size: int, name: str) -> tuple[Fraction, ...]:
    return tuple(scalar(v, name) for v in _sequence(values, size, name))


def orthonormal(axes, size: int) -> tuple[tuple[Fraction, ...], ...]:
    """Allow roundoff in supplied unit axes. Never snap a measured point."""
    basis = tuple(vector(axis, size, "axes") for axis in _sequence(axes, size, "axes"))
    tolerance = Fraction(1, 10**12)
    for i, axis in enumerate(basis):
        if abs(sum(x * x for x in axis) - 1) > tolerance:
            raise GeometryError("non_unit_axis", outcome="invalid")
        for other in basis[:i]:
            if abs(sum(a * b for a, b in zip(axis, other))) > tolerance:
                raise GeometryError("non_orthogonal_axes", outcome="invalid")
    return basis


@dataclass(frozen=True, slots=True)
class Rectangle:
    """A closed rectangle in a plane. Each axis is a unit vector in that plane."""

    centre_mm: Sequence
    half_mm: Sequence
    axes: Sequence = ((1, 0), (0, 1))

    def __post_init__(self):
        half = vector(self.half_mm, 2, "half_mm")
        if min(half) <= 0:
            raise GeometryError("nonpositive_half_extent")
        object.__setattr__(self, "centre_mm", vector(self.centre_mm, 2, "centre_mm"))
        object.__setattr__(self, "half_mm", half)
        object.__setattr__(self, "axes", orthonormal(self.axes, 2))

    @property
    def _projection(self):
        """Invert the written basis, including roundoff in rotated axes."""
        (a, b), (c, d) = self.axes
        det = a*d - b*c
        return ((d/det, -c/det), (-b/det, a/det))

    def _offsets(self, point_mm):
        """Signed excess beyond each half extent in the rectangle's own axes."""
        x, y = vector(point_mm, 2, "point_mm")
        dx, dy = x - self.centre_mm[0], y - self.centre_mm[1]
        return tuple(abs(dx * a + dy * b) - half
                     for (a, b), half in zip(self._projection, self.half_mm))

    def contains(self, point_mm) -> bool:
        return max(self._offsets(point_mm)) <= 0


@dataclass(frozen=True, slots=True)
class BoundaryDistance:
    distance_mm: float
    side: Literal["inside", "on", "outside"]


def boundary_distance(point_mm, boundary) -> BoundaryDistance:
    """Distance to the nearest finite side in mm, including clearance inside."""
    if not isinstance(boundary, Rectangle):
        if isinstance(boundary, (tuple, list)) and len(boundary) == 2:
            raise GeometryError("open_line_has_no_inside")
        raise GeometryError("missing_rectangle")
    u, v = boundary._offsets(point_mm)
    nearest = max(u, v)
    if nearest == 0:
        return BoundaryDistance(0.0, "on")
    # Outside a corner both offsets contribute. Inside, only the nearest side does.
    inside = nearest < 0
    dx, dy = (-nearest, 0) if inside else (max(u, 0), max(v, 0))
    return BoundaryDistance(_length(dx, dy), "inside" if inside else "outside")


def _length(dx, dy, scale=1):
    """Apply the same reporting bound to point queries and sampled distances."""
    try:
        distance = hypot(dx, dy) if scale == 1 else hypot(dx / scale, dy / scale)
    except OverflowError as exc:
        raise GeometryError("distance_out_of_range") from exc
    if not isfinite(distance):
        raise GeometryError("distance_out_of_range")
    # At large magnitudes a finite float can still miss the 0.001 mm bound.
    # Check both limits against the exact squared length when rounding matters.
    if ulp(distance) >= 0.0005:
        if scale != 1:
            dx, dy = Fraction(dx, scale), Fraction(dy, scale)
        reported = Fraction.from_float(distance)
        limit = Fraction(1, 1000)
        if not (reported - limit)**2 <= dx*dx + dy*dy <= (reported + limit)**2:
            raise GeometryError("distance_out_of_range")
    return distance
