"""Shared height, exposure and review renderer for the sand sea examples."""

import ctypes as ct
import functools
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Surface:
    def __init__(self, height):
        self.height = np.ascontiguousarray(height, dtype=np.float32)
        if self.height.shape != (1537, 1537) or not np.isfinite(self.height).all():
            raise ValueError("Expected a finite 2304 m sand sea at 1.5 m spacing")
        self.patch = np.zeros((2, 2), dtype="f")
        self.x0 = self.y0 = 0
        self.step = 1

    def base(self, x, y):
        """Same SW–NE diagonal as the sand sea mesh."""
        u = np.clip(np.asarray(x) / 1.5, 0, 1536)
        v = np.clip(np.asarray(y) / 1.5, 0, 1536)
        i, j = np.minimum(u.astype(int), 1535), np.minimum(v.astype(int), 1535)
        u, v = u - i, v - j
        h = self.height
        return (
            h[j, i] * (1 - np.maximum(u, v))
            + h[j + 1, i + 1] * np.minimum(u, v)
            + h[j, i + 1] * np.maximum(u - v, 0)
            + h[j + 1, i] * np.maximum(v - u, 0)
        )

    def strength(self, x, y):
        """Eastward transport is reduced in the lee and varies across broad lobes."""
        dx = (self.base(x + 3, y) - self.base(x - 3, y)) / 6
        supply = (
            0.56
            + 0.34 * np.sin(0.41 * x - 0.24 * y)
            + 0.26 * np.cos(0.13 * x + 0.33 * y)
            + 0.15 * np.sin(0.19 * x + 0.11 * y)
        )
        return smooth(-0.36, 0.06, dx) * smooth(0.08, 0.84, supply)

    def prepare(self, x0, y0, x1, y1, step=0.01, *, flat=False, seed=23, nominal=False):
        from examples.dunes.ripple_batch import PreviewRipples

        self.step, self.x0, self.y0 = step, x0, y0
        wind = (
            PreviewRipples(seed=seed)
            if nominal
            else PreviewRipples(seed=seed, spacing_m=0.235, amplitude_m=0.0095)
        )
        cols, rows = (math.ceil(span / step) + 1 for span in (x1 - x0, y1 - y0))
        x = x0 + np.arange(cols) * step
        self.patch = np.empty((rows, cols), dtype="f")
        for j in range(0, rows, 64):
            y = y0 + np.arange(j, min(j + 64, rows))[:, None] * step
            mask = 1.0 if flat else self.strength(x, y)
            values = wind.samples(x, y, mask)
            self.patch[j : j + 64] = values


@functools.cache
def renderer():
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp) / "view.so"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-std=c++17",
                "-O3",
                "-fPIC",
                "-shared",
                "-pthread",
                str(HERE / "ripple_view.cpp"),
                "-o",
                str(lib),
            ],
            check=True,
        )
        view = ct.CDLL(str(lib)).view
        view.argtypes = [ct.c_void_p] * 3 + [ct.c_int] * 4 + [ct.c_double] * 9
        view.restype = None
        return view


def render(surface, eye, bearing, down, hfov, width, height, enabled=True):
    pixels = np.empty((height, width, 3), np.uint8)
    patch = surface.patch
    renderer()(
        surface.height.ctypes.data,
        patch.ctypes.data,
        pixels.ctypes.data,
        width,
        height,
        patch.shape[1] if enabled else 0,
        patch.shape[0],
        surface.x0,
        surface.y0,
        surface.step,
        *eye,
        *map(math.radians, (bearing, down, hfov)),
    )
    return pixels
