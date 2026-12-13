"""Vectorized sampling for the dune preview. The scalar field defines the result."""

import numpy as np

from lib.land.dunes import _WINDS
from lib.land.wind_ripples import WindRipples, _ease, _ending, _site, _value


class PreviewRipples(WindRipples):
    def samples(self, east_m, north_m, mask=1.0):
        """Optional NumPy batch evaluation for dense surface previews."""
        a, b, weight = np.broadcast_arrays(
            *(np.asarray(v, dtype=np.float64) for v in (east_m, north_m, mask))
        )
        if not np.all((0 <= weight) & (weight <= 1)):
            raise ValueError("wind ripple mask must be in [0, 1]")
        east, north = _WINDS[int(self.wind_to_deg) // 45]
        x = (east * a + north * b) / self.spacing_m
        y = (east * b - north * a) / self.spacing_m
        if x.size == 0:
            return x
        if not (np.isfinite(x).all() and np.isfinite(y).all()):
            raise ValueError("supply finite ripple coordinates and check spacing_m")
        if max(np.ptp(x), np.ptp(y)) > 1024 or max(abs(x).max(), abs(y).max()) > 2**50:
            # Sparse or distant samples need no allocation across untouched land.
            return np.vectorize(self.relief, otypes=[float])(a, b, weight)

        def lattice(u, v, get, halo):
            i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
            i0, j0 = int(i.min()), int(j.min())
            i1 = int(i.max()) + 1 + halo
            table = np.array(
                [
                    [get(p, q) for p in range(i0, i1)]
                    for q in range(j0, int(j.max()) + 1 + halo)
                ]
            )
            return table, i - i0, j - j0

        def warp(scale, u, v):
            arr, i, j = lattice(u, v, lambda p, q: _value(self.seed, scale, p, q), 1)
            s = _ease(u - np.floor(u))
            t = _ease(v - np.floor(v))
            ll, lr = arr[j, i], arr[j, i + 1]
            ul, ur = arr[j + 1, i], arr[j + 1, i + 1]
            return (1 - t) * (ll + s * (lr - ll)) + t * (ul + s * (ur - ul))

        def wave(u):
            t = u - np.floor(u)
            s = np.where(t < 0.40, t / 0.40, (1 - t) / 0.60)
            return 1 - 2 * _ease(s + 0.18 * s * (1 - s))

        shift = 0.76 * warp(0, x / 10, y / 6)
        shift += 0.22 * warp(1, x / 3.4, y / 2.7)
        shift += 0.105 * warp(2, x / 1.55, y / 1.35)
        x = x + shift
        stagger, col, _ = lattice(
            x / 8, np.zeros_like(y), lambda p, q: _value(self.seed, 3, p, q), 0
        )
        y = y + 6 * stagger[0, col]
        sites, i, j = lattice(x / 8, y / 13, lambda p, q: _site(self.seed, p, q), 0)
        centre, station, span, direction, bias = np.moveaxis(sites[j, i], -1, 0)
        u = x - centre
        v = (y - station) / span
        opening = _ease(np.clip((1 - abs(v)) * (1.35 + bias), 0, 1))
        gap = 0.85 * opening
        left = -gap * (0.35 + 0.30 * bias)
        right = left + gap
        edge = np.where(u <= left, left, right)
        fork = np.where(
            (left < u) & (u < right),
            1 + opening * opening * (wave((u - left) / np.where(gap > 0, gap, 1)) - 1),
            wave(u - edge * (2.5 - abs(u)) / (2.5 - abs(edge))),
        )
        bed = wave(x)
        end = _ending(u, np.minimum(1, abs(v)), bias, wave, np.where, np.minimum)
        z = np.where(
            (abs(u) >= 2.5) | (abs(v) >= 1), bed, np.where(direction * v > 0, end, fork)
        )
        return np.where(
            (weight == 0) | (self.amplitude_m == 0), 0.0, self.amplitude_m * weight * z
        )
