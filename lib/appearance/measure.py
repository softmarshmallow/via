"""Point queries for material authors, available as via.library("appearance.measure").

Lengths in the query frame are millimetres. Each answer keeps the declared
surface and reports an absolute error bound in its own unit (Appearance §4.1).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from . import frame as _frame, geometry as _geometry, visibility as _visibility
from .frame import RigidFrame, metres_to_mm
from .geometry import GeometryError, Rectangle
from .visibility import Cover

__all__ = (
    "Surface", "RigidFrame", "metres_to_mm", "Rectangle", "Cover", "GeometryError",
    "Coordinates", "Visibility", "BoundaryDistance",
)


def _require_name(value, field):
    if not isinstance(value, str) or not value.strip():
        raise GeometryError(f"invalid_{field}", outcome="invalid")


@dataclass(frozen=True, slots=True, kw_only=True)
class Surface:
    """Identify the source contents, selected region and input frame.

    The caller supplies an immutable revision covering the relevant inputs
    and selects the domain that owns the point, even on a shared edge.
    """

    source: str
    revision: str
    domain: str
    frame: str

    def __post_init__(self):
        for field in ("source", "revision", "domain", "frame"):
            _require_name(getattr(self, field), field)

    def original_coordinates(
        self, point_mm: Sequence, *, piece_to_blank: RigidFrame | None,
        blank_frame: str, piece_to_world: RigidFrame | None = None,
    ) -> Coordinates:
        """Recover blank XYZ. Supply the placement when the point is in world space."""
        _require_name(blank_frame, "blank_frame")
        point = _frame.original_mm(point_mm, piece_to_blank=piece_to_blank, piece_to_world=piece_to_world)
        return Coordinates(self, blank_frame, point)

    def directional_visibility(
        self, point_mm: Sequence, directions: Sequence[Sequence], weights: Sequence,
        covers: Sequence[Cover] | None = None,
    ) -> Visibility:
        """Test ordered paths from receiver XY. Pass [] for known open space."""
        result = _visibility.directional_visibility(point_mm, directions, weights, covers)
        return Visibility(result.blocked, result.open_fraction, self, self.frame)

    def boundary_distance(self, point_mm: Sequence, boundary: Rectangle) -> BoundaryDistance:
        """Measure from XY to the nearest finite side and classify before rounding."""
        result = _geometry.boundary_distance(point_mm, boundary)
        return BoundaryDistance(result.distance_mm, result.side, self, self.frame)


@dataclass(frozen=True, slots=True)
class Coordinates:
    surface: Surface
    answer_frame: str
    blank_mm: tuple[Fraction, ...]

    quantity = "original_coordinates"
    unit = "mm"
    max_error = 0.001
    assumptions = "One identified surviving piece with a right-handed rigid mapping."


@dataclass(frozen=True, slots=True)
class Visibility(_visibility.Visibility):
    surface: Surface
    answer_frame: str

    quantity = "open_fraction"
    unit = "fraction"
    max_error = 0.000001
    assumptions = "Weighted paths towards +Z. Parallel filled rectangular covers include their edges."


@dataclass(frozen=True, slots=True)
class BoundaryDistance(_geometry.BoundaryDistance):
    surface: Surface
    answer_frame: str

    quantity = "boundary_distance"
    unit = "mm"
    max_error = 0.001
    assumptions = "The point and the closed rectangle share one orthonormal plane."
