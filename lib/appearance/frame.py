"""Recover original material coordinates from a known piece (Appearance §3.1)."""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from .geometry import GeometryError, orthonormal, vector


def metres_to_mm(point_m: Sequence) -> tuple[Fraction, ...]:
    return tuple(value * 1000 for value in vector(point_m, 3, "point_m"))


def _dot(row, point) -> Fraction:
    return sum(a * b for a, b in zip(row, point))


@dataclass(frozen=True, slots=True)
class RigidFrame:
    """Map a local point into the destination frame with R p + t, R given by rows."""

    rotation: Sequence = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    origin_mm: Sequence = (0, 0, 0)

    def __post_init__(self):
        rows = orthonormal(self.rotation, 3)
        (a, b, c), (d, e, f), (g, h, i) = rows
        determinant = a * (e*i - f*h) - b * (d*i - f*g) + c * (d*h - e*g)
        if determinant <= 0:
            raise GeometryError("left_handed", outcome="invalid")
        object.__setattr__(self, "rotation", rows)
        object.__setattr__(self, "origin_mm", vector(self.origin_mm, 3, "origin_mm"))

    def apply(self, point_mm: Sequence) -> tuple[Fraction, ...]:
        point = vector(point_mm, 3, "point_mm")
        return tuple(_dot(row, point) + t for row, t in zip(self.rotation, self.origin_mm))

    def inverse(self) -> "RigidFrame":
        """Invert the supplied decimals exactly so points on edges stay on them."""
        # A rounded rotation passes the unit-axis check, but its transpose
        # need not undo it. Divide the adjugate by the determinant instead.
        (a, b, c), (d, e, f), (g, h, i) = self.rotation
        adj = ((e*i - f*h, c*h - b*i, b*f - c*e),
               (f*g - d*i, a*i - c*g, c*d - a*f),
               (d*h - e*g, b*g - a*h, a*e - b*d))
        det = _dot(self.rotation[0], (row[0] for row in adj))
        rows = tuple(tuple(n / det for n in row) for row in adj)
        return RigidFrame(rows, tuple(-_dot(row, self.origin_mm) for row in rows))


def original_mm(
    point_mm: Sequence,
    *,
    piece_to_blank: RigidFrame | None,
    piece_to_world: RigidFrame | None = None,
) -> tuple[Fraction, ...]:
    """Read a piece point, or a world point when its placement is supplied.

    The caller identifies the surviving piece and its domain. Coincident
    faces cannot be distinguished by the assembly point alone.
    """
    if piece_to_blank is None:
        raise GeometryError("ambiguous_piece")
    if not isinstance(piece_to_blank, RigidFrame):
        raise GeometryError("invalid_frame", outcome="invalid")
    if piece_to_world is not None:
        if not isinstance(piece_to_world, RigidFrame):
            raise GeometryError("invalid_frame", outcome="invalid")
        point_mm = piece_to_world.inverse().apply(point_mm)
    return piece_to_blank.apply(point_mm)
