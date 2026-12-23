"""Registered rectangular grids and unsigned data channels (Appearance §4.2)."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction
from math import hypot, inf, isfinite, lcm, nextafter

from .geometry import GeometryError, _sequence, scalar, vector


def _index(value, count):
    if type(value) is not int or not 0 <= value < count:
        raise GeometryError("outside_grid")
    return value


@dataclass(frozen=True, slots=True)
class Grid:
    """Nearest cells in local XY, indexed from the lower left and filed top first."""

    lower_left_mm: Sequence
    extent_mm: Sequence
    samples: Sequence
    cell_mm: tuple[Fraction, Fraction] = field(init=False)

    def __post_init__(self):
        origin = vector(self.lower_left_mm, 2, "lower_left_mm")
        extent = vector(self.extent_mm, 2, "extent_mm")
        counts = tuple(_sequence(self.samples, 2, "samples"))
        for n, axis in zip(counts, ("width", "height")):
            if type(n) is not int or n < 0:
                raise GeometryError("invalid_samples", outcome="invalid")
            if n == 0:
                raise GeometryError(f"zero_{axis}")
        if min(extent) <= 0:
            raise GeometryError("nonpositive_extent")
        object.__setattr__(self, "lower_left_mm", origin)
        object.__setattr__(self, "extent_mm", extent)
        object.__setattr__(self, "samples", counts)
        object.__setattr__(self, "cell_mm", tuple(span / n for span, n in zip(extent, counts)))

    def ij(self, point_mm: Sequence) -> tuple[int, int]:
        """Grid lines select the higher cell. Include the outer maximum only."""
        point = vector(point_mm, 2, "point_mm")
        indices = []
        for x, origin, step, n in zip(point, self.lower_left_mm, self.cell_mm, self.samples):
            position = (x - origin) / step
            if not 0 <= position <= n:
                raise GeometryError("outside_grid")
            indices.append(n - 1 if position == n else int(position))
        return tuple(indices)

    def centre_mm(self, i: int, j: int) -> tuple[Fraction, Fraction]:
        x, y = self.lower_left_mm
        dx, dy = self.cell_mm
        w, h = self.samples
        return x + (2 * _index(i, w) + 1) * dx / 2, y + (2 * _index(j, h) + 1) * dy / 2

    def file_row(self, j: int) -> int:
        height = self.samples[1]
        return height - 1 - _index(j, height)


def _nearest_even(numerator, denominator):
    whole, remainder = divmod(numerator, denominator)
    if 2 * remainder > denominator or (2 * remainder == denominator and whole % 2):
        whole += 1
    return whole


@dataclass(frozen=True, slots=True)
class Encoding:
    """Linear unsigned channel, rounded to nearest with exact ties to even."""

    lo: float | Fraction
    hi: float | Fraction
    bits: int = 16
    _step: Fraction = field(init=False, repr=False)

    def __post_init__(self):
        lo, hi = scalar(self.lo, "lo"), scalar(self.hi, "hi")
        if type(self.bits) is not int or not 1 <= self.bits <= 64:
            raise GeometryError("invalid_bit_depth", outcome="invalid")
        step = (hi - lo) / ((1 << self.bits) - 1)
        # The public decoder must still distinguish the limits and report a
        # nonzero quantisation bound after conversion to floating point.
        try:
            if float(hi) <= float(lo) or float(step / 2) == 0:
                raise GeometryError("invalid_encoding_range", outcome="invalid")
        except OverflowError as exc:
            raise GeometryError("invalid_encoding_range", outcome="invalid") from exc
        object.__setattr__(self, "lo", lo)
        object.__setattr__(self, "hi", hi)
        object.__setattr__(self, "_step", step)

    @property
    def max_error(self) -> float:
        """Quantisation contribution alone, in decoded units."""
        return float(self._step / 2)

    def encode(self, value) -> int:
        x = scalar(value, "channel_value")
        if not self.lo <= x <= self.hi:
            raise GeometryError("outside_encoding_range")
        return round((x - self.lo) / self._step)

    def _line(self, start: Fraction, delta: Fraction, count: int) -> list[int]:
        """Encode an affine row exactly, including fractional steps and ties."""
        if not delta:
            return [self.encode(start)] * count
        first, step = (start - self.lo) / self._step, delta / self._step
        scale = lcm(first.denominator, step.denominator)
        a, stride = int(first * scale), int(step * scale)
        b = a + (count - 1) * stride
        # A monotone row fits if and only if both unrounded endpoints fit.
        if min(a, b) < 0 or max(a, b) > ((1 << self.bits) - 1) * scale:
            raise GeometryError("outside_encoding_range")
        return [_nearest_even(value, scale) for value in range(a, b + stride, stride)]

    def _reported(self, value: float) -> int:
        """Encode a finite geometric result using the same decimal as scalar()."""
        p, q = Decimal(str(value)).as_integer_ratio()
        # (p/q - lo) / step. No need to reduce this fraction to round it.
        numerator = (p * self.lo.denominator - q * self.lo.numerator) * self._step.denominator
        denominator = q * self.lo.denominator * self._step.numerator
        if not 0 <= numerator <= ((1 << self.bits) - 1) * denominator:
            raise GeometryError("outside_encoding_range")
        return _nearest_even(numerator, denominator)

    def decode(self, code: int) -> float:
        if type(code) is not int or not 0 <= code < 1 << self.bits:
            raise GeometryError("outside_encoding_range")
        return float(self.lo + code * self._step)


def minimum_threshold(margin_mm, cell_mm: Sequence, centre_error_mm) -> float:
    """Only decoded signed distances strictly above this bound clear the margin."""
    margin = scalar(margin_mm, "margin_mm")
    error = scalar(centre_error_mm, "centre_error_mm")
    dx, dy = vector(cell_mm, 2, "cell_mm")
    if margin < 0 or error < 0 or min(dx, dy) <= 0:
        raise GeometryError("invalid_margin_bound", outcome="invalid")
    base = margin + error
    try:
        limit = float(base) + hypot(dx, dy) / 2
    except OverflowError as exc:
        raise GeometryError("threshold_out_of_range") from exc
    # A rounded-down cutoff could let a cell intersect the protected region.
    while isfinite(limit):
        radius = Fraction.from_float(limit) - base
        if radius >= 0 and 4 * radius**2 >= dx**2 + dy**2:
            return limit
        limit = nextafter(limit, inf)
    raise GeometryError("threshold_out_of_range")
