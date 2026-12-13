"""Absolute-coordinate barchan and barchanoid sand envelopes. See spec/dunes.md."""

from dataclasses import dataclass
from functools import lru_cache
from hashlib import blake2b
from math import floor, isfinite, sqrt

_D = sqrt(0.5)
_WINDS = ((0, 1), (_D, _D), (1, 0), (_D, -_D), (0, -1), (-_D, -_D), (-1, 0), (-_D, _D))


def _site(seed, supply, i, j):
    name = f"dunes:{seed}:{i}:{j}"
    a, b, c, d, e, f = blake2b(name.encode(), digest_size=6).digest()
    x = 45.5 + 84 * i + (a - 127.5) / 8
    y = -10.5 + 64 * j + 32 * (i % 2) + (b - 127.5) / 10
    size = (c - 127.5) / 320
    scale = 1 + size
    height = (5.6 + 2 * supply) * scale
    width = (18 + 12 * supply + 30 * supply * supply) * (1 + size * (1 - 0.6 * supply))
    skew = (d - 127.5) / 800
    # Reach and curvature have separate controls: broad shoulders can end
    # in a narrow, long arm. Reduce reach as the surrounding bed fills.
    reach = scale * (1.12 - 0.56 * supply)
    return (
        x,
        y,
        height,
        width * (1 - skew),
        width * (1 + skew),
        reach * (20 + e / 8),
        reach * (20 + f / 8),
        (a - b) / 550,
    )


@lru_cache(maxsize=2048)
def _nearby(seed, supply, east, north, col, row):
    # A band is one crest train, selected by the unjittered centre.
    # The along-wind search includes band jitter, horn reach and the
    # extended shoulder. Crosswind support stays within 82 m of the site.
    along, across = col * 84, row * 32
    centre_x = east * along - north * across
    centre_y = north * along + east * across
    i0 = round((centre_x - 45.5) / 84)
    j0 = round((centre_y + 10.5) / 64)
    bands = {}
    for i in range(i0 - 4, i0 + 5):
        for j in range(j0 - 5, j0 + 6):
            ax, ay = 45.5 + 84 * i, -10.5 + 64 * j + 32 * (i % 2)
            pitch = 64 if not east else 84
            phase = -10.5 * north if not east else 45.5 * east
            band = floor((east * ax + north * ay - phase) / pitch + 0.5)
            if abs(pitch * band + phase - along) > 190:
                continue
            site = _site(seed, supply, i, j)
            x, y, _, left, right, *_ = site
            delta = across - (east * y - north * x)
            if -left - 16 < delta < right + 16:
                bands.setdefault(band, []).append(site)
    return tuple(tuple(sites) for sites in bands.values())


def _section(sites, east, north, east_m, north_m, brink_offset_ratio):
    total = position = length = normal = energy = 0.0
    for cx, cy, h, left, right, arm_a, arm_b, sweep in sites:
        dx, dy = east_m - cx, north_m - cy
        across = east * dy - north * dx
        if not -left < across < right:
            continue
        t = across / (left if across < 0 else right)
        bend = arm_a if across < 0 else arm_b
        q = t * t
        taper = 1 - q
        crest = bend * q * (0.50 + 0.5 * q * q + sweep * t * taper)
        peak = h * taper * (1 + sweep * t * taper) * (1 - 0.42 * q * q)
        weight = peak * peak
        energy += weight * weight
        total += weight
        position += weight * (east * dx + north * dy - crest)
        slope = bend * t * (1 + 3 * q * q) / (left if across < 0 else right)
        normal += weight * sqrt(1 + 1.25 * slope * slope)
        length += weight * 5.8 * h * sqrt(sqrt(taper))
    if total == 0:
        return 0.0, 0.0
    peak = sqrt(sqrt(energy))
    # Draw one shoulder after joining the local crests. Position and
    # length still carry the sum of weights, so compare in that frame.
    span = peak * brink_offset_ratio
    run = span * total
    if run > 0 and position >= 0:
        if position < run:
            t = position / run
            return peak - 0.055 * span * t * t, 0.0
        peak -= 0.055 * span
        position -= run
    if position >= 0:
        return max(0.0, peak - 0.63 * position / normal), 0.0
    u = 1 + position / length
    ease = min(0.25 * length, 0.5 * run)
    if -position < ease:
        # Cancel the windward summit slope, matching value and slope
        # where the correction starts.
        t = 1 + position / ease
        return peak * (u * u * (2 - u) - position / length * t * t), 0.0
    toe = max(0.0, 1 - abs(u) * 2.5)
    apron = min(1.0, peak / 5) * toe
    return (peak * u * u * (2 - u) if u > 0 else 0.0), apron


@lru_cache(maxsize=4096)
def _drifts(seed, col, row):
    """Overlapping windward patches at three scales, culled to the query cell."""
    sites = []
    for pitch, gap, strength in ((42, 16, 0.85), (20, 5, 0.66), (7, 3, 0.3)):
        for i in range(
            floor((col * 12 - 6) / pitch) - 2, floor((col * 12 + 6) / pitch) + 3
        ):
            for j in range(
                floor((row * 4 - 2) / gap) - 2, floor((row * 4 + 2) / gap) + 3
            ):
                key = f"drift:{seed}:{pitch}:{i}:{j}"
                a, b, c, d, e, f, g = blake2b(key.encode(), digest_size=7).digest()
                x = pitch * (i + a / 256)
                y = gap * (j + b / 256)
                reach = pitch * (0.5 + c / 300)
                width = gap * (0.32 + d / 360)
                if (
                    abs(col * 12 - x) < 6 + reach
                    and abs(row * 4 - y) < 2 + width + gap * 0.5
                ):
                    sites.append(
                        (
                            x,
                            y,
                            reach,
                            width,
                            gap * (e - 127.5) / 430,
                            gap * (f - 127.5) / 380,
                            strength * g / 255,
                        )
                    )
    return tuple(sites)


def _film(seed, along, across, apron):
    cover = 0.76 * apron - 0.97
    for x, y, reach, width, bend, skew, power in _drifts(
        seed, floor(along / 12 + 0.5), floor(across / 4 + 0.5)
    ):
        t = (along - x) / reach
        if not -1 < t < 1:
            continue
        taper = 1 - t * t
        centre = y + t * (bend + skew * taper)
        v = (across - centre) / width
        if taper > v * v:
            cover += power * (taper - v * v)
    return 0.058 * min(1.0, max(0.0, cover * 1.22))


def _limit(data, stride, step, passes):
    # Each right triangle contracts about its highest point. Share the
    # largest proposed lift at a post, then revisit the affected triangles.
    cap = 0.635 * step
    limit = cap * cap
    active = range(stride + 1, len(data) - stride - 1)
    for _ in range(passes):
        lifts = {}
        for i in active:
            if i % stride in (0, stride - 1):
                continue
            v = data[i]
            left, right = data[i - 1], data[i + 1]
            down, up = data[i - stride], data[i + stride]
            x = max(abs(v - left), abs(v - right))
            y = max(abs(v - down), abs(v - up))
            if x * x + y * y <= limit:
                continue
            for j in (i - 1, i + 1):
                a = data[j]
                for k in (i - stride, i + stride):
                    b = data[k]
                    g = (v - a) * (v - a) + (v - b) * (v - b)
                    if g <= limit:
                        continue
                    top = max(v, a, b)
                    ratio = cap / sqrt(g)
                    for p in (i, j, k):
                        z = top - (top - data[p]) * ratio
                        if z > data[p] + 1e-9 and z > lifts.get(p, 0):
                            lifts[p] = z
        if not lifts:
            break
        # Each lift is a maximum from a frozen input, so visit order has
        # no effect. Only these centres can see a changed triangle next.
        affected = set()
        for i, z in lifts.items():
            data[i] = z
            affected.update((i, i - 1, i + 1, i - stride, i + stride))
        active = (i for i in affected if stride < i < len(data) - stride - 1)


@dataclass(frozen=True)
class DuneField:
    """Sand in metres. Wind blows toward a compass point, clockwise from north."""

    seed: int = 23
    supply: float = 0.18
    wind_to_deg: int = 90
    spacing_m: float = 84.0
    brink_offset_ratio: float = 0.0

    def __post_init__(self):
        if (
            type(self.brink_offset_ratio) not in (int, float)
            or not 0 <= self.brink_offset_ratio <= 4
        ):
            raise ValueError("dune brink_offset_ratio must be in [0, 4]")
        if type(self.seed) is not int:
            raise ValueError("dune seed must be an integer")
        if type(self.supply) not in (int, float) or not 0 <= self.supply <= 1:
            raise ValueError("dune supply must be in [0, 1]")
        if (
            type(self.spacing_m) not in (int, float)
            or not isfinite(self.spacing_m)
            or self.spacing_m / 84 <= 0
        ):
            raise ValueError("dune spacing_m must be positive and finite")
        if type(self.wind_to_deg) not in (int, float) or self.wind_to_deg not in range(
            0, 360, 45
        ):
            raise ValueError("wind_to_deg must be 0, 45, ..., 315")

    def thickness(self, east_m, north_m):
        """Initial sand envelope. Use grid for the grade-corrected terrain."""
        if not (isfinite(east_m) and isfinite(north_m)):
            raise ValueError("supply finite dune coordinates in metres")
        if self.supply == 0:
            return 0.0
        scale = self.spacing_m / 84
        east_m, north_m = east_m / scale, north_m / scale
        east, north = _WINDS[int(self.wind_to_deg) // 45]
        bands = _nearby(
            self.seed,
            self.supply,
            east,
            north,
            floor((east * east_m + north * north_m) / 84 + 0.5),
            floor((east * north_m - north * east_m) / 32 + 0.5),
        )
        result = apron = 0.0
        for sites in bands:
            height, skirt = _section(
                sites, east, north, east_m, north_m, self.brink_offset_ratio
            )
            result = max(result, height)
            apron = max(apron, skirt)
        if result < 0.06:
            result = max(
                result,
                _film(
                    self.seed,
                    east * east_m + north * north_m,
                    east * north_m - north * east_m,
                    apron,
                ),
            )
        if self.supply < 0.18:
            fraction = self.supply / 0.18
            result *= fraction * fraction * (3 - 2 * fraction)
        return result * scale

    def grid(self, *, east_m, north_m, step_m, cols, rows):
        """Grade-corrected thickness from the southwest post, in increasing north order."""
        if type(cols) is not int or type(rows) is not int or min(cols, rows) < 1:
            raise ValueError("grid rows and cols must be positive integers")
        if type(step_m) not in (int, float) or not isfinite(step_m) or step_m <= 0:
            raise ValueError("grid step_m must be positive and finite")
        passes = 20
        margin = 2 * passes
        stride = cols + 2 * margin
        points = [
            self.thickness(east_m + x * step_m, north_m + y * step_m)
            for y in range(-margin, rows + margin)
            for x in range(-margin, cols + margin)
        ]
        _limit(points, stride, step_m, passes)
        return [
            points[i : i + cols]
            for i in range(
                margin * stride + margin, (margin + rows) * stride + margin, stride
            )
        ]
