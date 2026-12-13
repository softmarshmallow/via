"""A continuous dune with separately authored plan and elevation, in metres."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
from hashlib import blake2b
from math import isfinite, sqrt

from .dunes import _WINDS, DuneField, _limit


def _finite(value):
    return type(value) in (int, float) and isfinite(value)


def _smooth(t):
    return t * t * (3 - 2 * t)


def _knots(points, name):
    try:
        knots = tuple((y, v) for y, v in points)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} needs (along_m, value_m) pairs") from exc
    if not knots or any(not _finite(y) or not _finite(v) for y, v in knots):
        raise ValueError(f"{name} needs finite control points")
    if any(knots[i - 1][0] >= knots[i][0] for i in range(1, len(knots))):
        raise ValueError(f"{name} requires increasing along_m")
    return knots


@lru_cache(maxsize=512)
def _turn(seed, index):
    # Alternate sides and vary the reach without losing a bend to the seed.
    key = f"ridge:{seed}:{index}"
    byte = blake2b(key.encode(), digest_size=1).digest()[0]
    return (1 if index % 2 == 0 else -1) * (0.75 + byte / 1020)


@dataclass(frozen=True)
class _Wave:
    seed: int
    centre: float
    reach: float
    period: float

    def sample(self, north):
        u = north / self.period
        i, t = divmod(u, 1)
        # Each half-wave meets the centre at the same slope. The correction
        # changes only the turning point, with zero derivative at both ends.
        flank = 2 * min(t, 1 - t)
        peak = _turn(self.seed, int(i))
        sign = 1 if peak > 0 else -1
        v = sign * flank * (2 - flank) + (peak - sign) * _smooth(flank)
        slope = (1 - flank) * (2 * sign + 6 * flank * (peak - sign))
        slope *= (2 if t < 0.5 else -2) * self.reach / self.period
        return self.centre + self.reach * v, slope


def _sample(curve, north):
    if isinstance(curve, _Wave):
        return curve.sample(north)
    i = bisect_right(curve, (north, float("inf")))
    if i == 0 or i == len(curve):
        return curve[0 if i == 0 else -1][1], 0.0
    a, start = curve[i - 1]
    b, end = curve[i]
    t = (north - a) / (b - a)
    return start + (end - start) * _smooth(t), 6 * t * (1 - t) * (end - start) / (b - a)


_Knots = tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class DuneRidge:
    """Supply (along, cross) and (along, thickness) knots from a world origin.

    Along follows bearing_deg clockwise from north. Positive cross points
    right, toward the slip face. Reverse the bearing to exchange wind sides.

    Each knot is a level turning point. End values continue past the controls.
    Runs are horizontal metres per metre of height on each side of the crest.
    Optional DuneField relief fades out as the surface approaches the summit.
    """

    path: _Knots | _Wave
    elevations: _Knots | _Wave
    left_run: float = 4.5
    right_run: float = 1.7
    detail: DuneField | None = None
    east_m: float = 0
    north_m: float = 0
    bearing_deg: int = 0

    def __post_init__(self):
        if not _finite(self.east_m) or not _finite(self.north_m):
            raise ValueError("supply a finite ridge origin")
        if not _finite(self.bearing_deg) or self.bearing_deg not in range(0, 360, 45):
            raise ValueError("bearing_deg must be 0, 45, ..., 315")
        for name in ("path", "elevations"):
            curve = getattr(self, name)
            if not isinstance(curve, _Wave):
                knots = _knots(curve, name)
                if name == "elevations" and any(h < 0 for _, h in knots):
                    raise ValueError("ridge heights must be nonnegative")
                object.__setattr__(self, name, knots)
        if any(not _finite(r) or r <= 0 for r in (self.left_run, self.right_run)):
            raise ValueError("ridge runs must be positive and finite")
        if self.detail is not None and not isinstance(self.detail, DuneField):
            raise ValueError("ridge detail must be a DuneField")

    @classmethod
    def meander(
        cls,
        *,
        seed=23,
        east_m=0,
        north_m=0,
        amplitude_m=14,
        wavelength_m=180,
        height_m=18,
        relief_m=2,
        **options,
    ):
        """Infinite S bends crossing the origin rightward, with independent swells."""
        if type(seed) is not int or not all(
            _finite(v)
            for v in (east_m, north_m, amplitude_m, wavelength_m, height_m, relief_m)
        ):
            raise ValueError("supply an integer seed and finite ridge dimensions")
        if amplitude_m < 0 or wavelength_m / 2 <= 0 or not 0 <= relief_m <= height_m:
            raise ValueError("invalid ridge amplitude, wavelength or relief")
        return cls(
            _Wave(seed, 0, amplitude_m, wavelength_m / 2),
            _Wave(~seed, height_m, relief_m, wavelength_m * 0.375),
            east_m=east_m,
            north_m=north_m,
            **options,
        )

    def crest(self, along_m):
        """Return local (cross_m, thickness_m) at distance along the bearing."""
        if not _finite(along_m):
            raise ValueError("supply a finite along coordinate")
        return _sample(self.path, along_m)[0], _sample(self.elevations, along_m)[0]

    def _profile(self, along):
        centre, slope = _sample(self.path, along)
        return centre, slope * slope, _sample(self.elevations, along)[0]

    def crest_point(self, along_m):
        """Return the crest as (east_m, north_m, thickness_m)."""
        cross, height = self.crest(along_m)
        e, n = _WINDS[int(self.bearing_deg) // 45]
        return (
            self.east_m + along_m * e + cross * n,
            self.north_m + along_m * n - cross * e,
            height,
        )

    def _section(self, dx, slope_sq, height, east, north, background):
        run = self.left_run if dx < 0 else self.right_run
        # Project onto the local normal near the crest. Fade that correction
        # down the face so quick changes of tangent do not swing the whole toe.
        if height and slope_sq:
            q = dx / height
            run *= sqrt(1 + slope_sq / (1 + q * q))
        u = max(0.0, height - abs(dx) / run)
        if dx < 0 and u:
            # Round the windward toe and retain the sharp summit.
            ratio = u / height
            u *= ratio * (2 - ratio)
        if background is None:
            if self.detail is None:
                return u
            background = self.detail.thickness(east, north)
        # For finer background dunes (background < height), the sum stays
        # strictly below the summit everywhere else in this section.
        drop = 1 - u / height if height else 1.0
        weight = drop * drop
        return u + weight * background

    def _at(self, east, north, background):
        e, n = _WINDS[int(self.bearing_deg) // 45]
        x, y = east - self.east_m, north - self.north_m
        centre, slope_sq, height = self._profile(e * x + n * y)
        return self._section(
            n * x - e * y - centre, slope_sq, height, east, north, background
        )

    def thickness(self, east_m, north_m):
        """Sand thickness above the client's bed at an absolute position."""
        if not _finite(east_m) or not _finite(north_m):
            raise ValueError("supply finite ridge coordinates")
        return self._at(east_m, north_m, None)

    def grid(self, *, east_m, north_m, step_m, cols, rows, background=None):
        """Sample northward from the southwest post. Background replaces detail."""
        if type(cols) is not int or type(rows) is not int or min(cols, rows) < 1:
            raise ValueError("grid rows and cols must be positive integers")
        if not all(_finite(v) for v in (east_m, north_m, step_m)) or step_m <= 0:
            raise ValueError("supply a finite grid origin and positive finite step")
        if background is not None:
            background = _checked_grid(background, rows, cols)
        result = []
        for y in range(rows):
            north = north_m + y * step_m
            line = background[y] if background is not None else [None] * cols
            if self.bearing_deg == 0:
                centre, slope_sq, height = self._profile(north - self.north_m)
                row = []
                for x, value in enumerate(line):
                    east = east_m + x * step_m
                    dx = east - self.east_m - centre
                    row.append(self._section(dx, slope_sq, height, east, north, value))
            else:
                row = [
                    self._at(east_m + x * step_m, north, value)
                    for x, value in enumerate(line)
                ]
            result.append(row)
        return result


def _checked_grid(points, rows, cols):
    # Convert array scalars once, before surface arithmetic and validation.
    if hasattr(points, "tolist"):
        points = points.tolist()
    if (
        not rows
        or not cols
        or len(points) != rows
        or any(
            not hasattr(line, "__len__")
            or len(line) != cols
            or any(not _finite(v) or v < 0 for v in line)
            for line in points
        )
    ):
        raise ValueError(
            "expected a rectangular grid of finite nonnegative thicknesses"
        )

    return points


def grade_limited(points, step_m, *, passes=20):
    """Apply DuneField's lift passes to a composed sand grid, returning a copy.

    For matching tiles, provide 2 * passes extra posts on every side and crop afterwards.
    A finite number of passes does not guarantee convergence on arbitrary relief.
    """
    if not _finite(step_m) or step_m <= 0:
        raise ValueError("grid step_m must be positive and finite")
    if type(passes) is not int or passes < 1:
        raise ValueError("passes must be a positive integer")
    cols = len(points[0]) if len(points) and hasattr(points[0], "__len__") else 0
    points = _checked_grid(points, len(points), cols)
    data = [v for line in points for v in line]
    if cols >= 3 and len(points) >= 3:
        _limit(data, cols, step_m, passes)
    return [data[i : i + cols] for i in range(0, len(data), cols)]
