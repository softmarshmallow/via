"""Weighted open paths from a planar receiver to parallel covers (Appearance §3.2)."""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from .geometry import GeometryError, Rectangle, scalar, vector


@dataclass(frozen=True, slots=True)
class Cover:
    """A filled rectangle in the receiver's XY frame, above it along +Z."""

    rectangle: Rectangle
    height_mm: float | Fraction
    opening: bool = False

    def __post_init__(self):
        if not isinstance(self.rectangle, Rectangle):
            raise GeometryError("invalid_cover_rectangle")
        if self.opening is not False:
            raise GeometryError("unsupported_opening")
        height = scalar(self.height_mm, "height_mm")
        if height <= 0:
            raise GeometryError("nonpositive_cover_height")
        object.__setattr__(self, "height_mm", height)


@dataclass(frozen=True, slots=True)
class Visibility:
    blocked: tuple[bool, ...]
    open_fraction: float


def directional_visibility(
    point_mm: Sequence[float],
    directions: Sequence[Sequence[float]],
    weights: Sequence[float],
    covers: Sequence[Cover] | None = None,
) -> Visibility:
    """Query ordered paths towards +Z. Only an explicit empty list certifies no covers."""
    if covers is None:
        raise GeometryError("missing_covers")
    if (not isinstance(covers, Sequence) or isinstance(covers, (str, bytes, bytearray))
            or any(not isinstance(c, Cover) for c in covers)):
        raise GeometryError("invalid_covers")
    if not isinstance(directions, Sequence):
        raise GeometryError("invalid_directions")
    x, y = vector(point_mm, 2, "point_mm")
    path_weights = vector(weights, len(directions), "weights")
    if any(w < 0 for w in path_weights):
        raise GeometryError("negative_weight")
    total = sum(path_weights)
    if total == 0:
        raise GeometryError("zero_total_weight")

    blocked = []
    for path in directions:
        dx, dy, dz = vector(path, 3, "direction")
        if dz <= 0:
            raise GeometryError("nonpositive_normal_component")
        # Keep both projection and closed-edge membership exact until reporting.
        sx, sy = dx / dz, dy / dz
        blocked.append(any(
            c.rectangle.contains((x + c.height_mm * sx, y + c.height_mm * sy))
            for c in covers
        ))
    open_weight = sum(w for w, hit in zip(path_weights, blocked, strict=True) if not hit)
    return Visibility(tuple(blocked), float(open_weight / total))
