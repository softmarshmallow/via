"""Signed wind-ripple relief in metres. See spec/dunes.md."""

from dataclasses import dataclass
from functools import lru_cache
from hashlib import blake2b
from math import floor, isfinite

from .dunes import _WINDS


def _ease(t):
    return t * t * (3 - 2 * t)


@lru_cache(maxsize=8192)
def _value(seed, scale, i, j):
    name = f"wind-ripples:{seed}:{scale}:{i}:{j}"
    return blake2b(name.encode(), digest_size=1).digest()[0] / 127.5 - 1


def _warp(seed, scale, x, y):
    i, j = floor(x), floor(y)
    u, v = _ease(x - i), _ease(y - j)
    a = _value(seed, scale, i, j)
    b = _value(seed, scale, i + 1, j)
    c = _value(seed, scale, i, j + 1)
    d = _value(seed, scale, i + 1, j + 1)
    return (1 - v) * (a + u * (b - a)) + v * (c + u * (d - c))


@lru_cache(maxsize=2048)
def _site(seed, i, j):
    name = f"wind-ripples:{seed}:fork:{i}:{j}"
    a, b, c, d, e = blake2b(name.encode(), digest_size=5).digest()
    return (
        8 * i + 3 + a % 3,
        13 * j + 5.25 + b / 102,
        3.65 + c / 160,
        (0 if d < 48 else 1 if d < 152 else -1),
        e / 255,
    )


def _wave(x):
    t = x - floor(x)
    # Steeper lee and a fuller trough than crest.
    s = t / 0.40 if t < 0.40 else (1 - t) / 0.60
    return 1 - 2 * _ease(s + 0.18 * s * (1 - s))


def _section(seed, x, y):
    column = floor(x / 8)
    y += 6 * _value(seed, 3, column, 0)
    centre, station, span, direction, bias = _site(seed, column, floor(y / 13))
    u = x - centre
    v = (y - station) / span
    if abs(u) >= 2.5 or abs(v) >= 1:
        return _wave(x)
    if direction * v > 0:
        return _ending(u, direction * v, bias, _wave, _choose, min)
    # Separate two summits and deepen the saddle as they diverge.
    opening = _ease(min(1, (1 - abs(v)) * (1.35 + bias)))
    gap = 0.85 * opening
    left = -gap * (0.35 + 0.30 * bias)
    right = left + gap
    if left < u < right:
        return 1 + opening * opening * (_wave((u - left) / gap) - 1)
    edge = left if u <= left else right
    return _wave(u - edge * (2.5 - abs(u)) / (2.5 - abs(edge)))


def _choose(test, a, b):
    return a if test else b


def _ending(u, v, bias, wave, choose, minimum):
    # The parent and its next neighbour recover their old positions.
    # Between them, lower the extra summit into one widening trough.
    t = _ease(v)
    left = -0.85 * (0.35 + 0.30 * bias) * (1 - t)
    right = left + 0.85 * (1 - t) + 0.48 * t
    neighbour = 1 + 0.6 * 0.85 * (0.65 - 0.30 * bias) * (1 - t)
    edge = choose(u <= left, left, (neighbour - 1) / 0.6)
    outer = wave(u - edge * (2.5 - abs(u)) / (2.5 - abs(edge)))
    pair = wave(
        choose(
            u < right, (u - left) / (right - left), (u - right) / (neighbour - right)
        )
    )
    single = wave((u - left) / (neighbour - left))
    blend = _ease(minimum(1, 1.65 * v))
    return choose((u > left) & (u < neighbour), pair + blend * (single - pair), outer)


@dataclass(frozen=True)
class WindRipples:
    """Wind travels toward the compass bearing, clockwise from north."""

    seed: int = 23
    wind_to_deg: int = 90
    spacing_m: float = 0.255
    amplitude_m: float = 0.005

    def __post_init__(self):
        if type(self.seed) is not int:
            raise ValueError("wind ripple seed must be an integer")
        if type(self.wind_to_deg) not in (int, float) or self.wind_to_deg not in range(
            0, 360, 45
        ):
            raise ValueError("wind_to_deg must be 0, 45, ..., 315")
        for key in ("spacing_m", "amplitude_m"):
            value = getattr(self, key)
            if type(value) not in (int, float) or not isfinite(value) or value < 0:
                raise ValueError(f"wind ripple {key} must be finite and nonnegative")
        if self.spacing_m == 0:
            raise ValueError("wind ripple spacing_m must be positive")

    def relief(self, east_m, north_m, mask=1.0):
        """Signed bed displacement at an absolute world post, in metres."""
        if type(mask) not in (int, float) or not 0 <= mask <= 1:
            raise ValueError("wind ripple mask must be in [0, 1]")
        east, north = _WINDS[int(self.wind_to_deg) // 45]
        x = (east * east_m + north * north_m) / self.spacing_m
        y = (east * north_m - north * east_m) / self.spacing_m
        if not (isfinite(x) and isfinite(y)):
            raise ValueError("supply finite ripple coordinates and check spacing_m")
        if mask == 0 or self.amplitude_m == 0:
            return 0.0
        shift = 0.76 * _warp(self.seed, 0, x / 10, y / 6)
        shift += 0.22 * _warp(self.seed, 1, x / 3.4, y / 2.7)
        shift += 0.105 * _warp(self.seed, 2, x / 1.55, y / 1.35)
        return self.amplitude_m * mask * _section(self.seed, x + shift, y)

    def grid(self, *, east_m, north_m, step_m, cols, rows):
        """Sample from the southwest post, in increasing north order."""
        if type(cols) is not int or type(rows) is not int or min(cols, rows) < 1:
            raise ValueError("grid rows and cols must be positive integers")
        if type(step_m) not in (int, float) or not isfinite(step_m) or step_m <= 0:
            raise ValueError("grid step_m must be positive and finite")
        return [
            [
                self.relief(east_m + x * step_m, north_m + y * step_m)
                for x in range(cols)
            ]
            for y in range(rows)
        ]
