"""Top-first rows of channel codes for the registered transfer in Appearance §4.2.

Each grid centre moves by an exact, constant increment along each axis.
Keep the arithmetic local to one transfer. Only the declared encoding
rounds the result.
"""

from functools import lru_cache
from itertools import repeat
from math import lcm

from .geometry import _length, vector


def _coordinate(grid, axis, offset, codec):
    """One component of R(x,y,0) + t. Reuse unchanged columns or rows."""
    x, y = grid.centre_mm(0, 0)
    w, h = grid.samples
    a, b, _ = axis
    origin = a*x + b*y + offset
    dx, dy = a*grid.cell_mm[0], b*grid.cell_mm[1]
    if not dy:
        yield from repeat(codec._line(origin, dx, w), h)
    else:
        for j in reversed(range(h)):
            yield codec._line(origin + j*dy, dx, w)


def coordinates(grid, frame, codecs):
    return zip(*(_coordinate(grid, axis, offset, codec) for axis, offset, codec in
                 zip(frame.rotation, frame.origin_mm, codecs, strict=True)), strict=True)


def _rectangle(grid, rect, shift=(0, 0)):
    """Local coordinates are start + i*across + j*up, in common integer units."""
    x, y = grid.centre_mm(0, 0)
    x += shift[0] - rect.centre_mm[0]
    y += shift[1] - rect.centre_mm[1]
    dx, dy = grid.cell_mm
    axes = []
    for (a, b), half in zip(rect._projection, rect.half_mm):
        # Only absolute local coordinates matter. Make both row steps nonnegative.
        if a < 0:
            a, b = -a, -b
        axes.append((a*x + b*y, a*dx, b*dy, half))
    scale = lcm(*(v.denominator for axis in axes for v in axis))
    return scale, tuple(tuple(int(v * scale) for v in axis) for axis in axes)


def distance(grid, rect, codec):
    """Along a side one offset suffices. Only corners need two nonzero offsets."""
    scale, ((x, dx, ux, half_x), (y, dy, uy, half_y)) = _rectangle(grid, rect)
    width, height = grid.samples

    @lru_cache(maxsize=4096)
    def code(u, v=0):
        value = _length(abs(u), v, scale)
        return codec._reported(-value if u < 0 else value)

    for j in reversed(range(height)):
        a, b = x + j*ux, y + j*uy
        row = []
        for _ in range(width):
            u, v = abs(a) - half_x, abs(b) - half_y
            row.append(code(u, v) if u > 0 and v > 0 else code(max(u, v)))
            a += dx
            b += dy
        yield (row,)


def _span(axes, j, width):
    """Intersect the two closed strips of a projected cover with this row."""
    start, stop = 0, width
    for base, step, up, half in axes:
        origin = base + j*up
        if step:
            # -half <= origin + i*step <= half. The upper index is inclusive.
            start = max(start, -((half + origin) // step))
            stop = min(stop, (half - origin) // step + 1)
        elif abs(origin) > half:
            return 0, 0
    return start, stop


def visibility(grid, paths, codec):
    """Project once, then add or remove path weights only at interval endpoints."""
    width, height = grid.samples
    weights = vector(paths.weights, len(paths.directions), "weights")
    total = sum(weights)
    projections = []
    for direction, weight in zip(paths.directions, weights, strict=True):
        x, y, z = vector(direction, 3, "direction")
        covers = []
        for cover in paths.covers:
            shift = (cover.height_mm * x / z, cover.height_mm * y / z)
            covers.append(_rectangle(grid, cover.rectangle, shift)[1])
        projections.append((weight, covers))

    for j in reversed(range(height)):
        changes = {}
        for weight, covers in projections:
            # Only the union of the intervals for a single path blocks that path.
            end = 0
            for lo, hi in sorted(_span(axes, j, width) for axes in covers):
                lo = max(lo, end)
                if hi > lo:
                    changes[lo] = changes.get(lo, 0) - weight
                    changes[hi] = changes.get(hi, 0) + weight
                    end = hi
        changes.setdefault(width, 0)
        row = []
        opened = total
        for index, delta in sorted(changes.items()):
            if index > len(row):
                row.extend([codec._reported(float(opened / total))] * (index - len(row)))
            opened += delta
        yield (row,)
