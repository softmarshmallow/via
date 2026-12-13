"""Local geometric fillets for the major forks of natural broadleaf wood."""

import math
from array import array
from collections import defaultdict
from dataclasses import dataclass
from itertools import pairwise, product

from ..growth import Axis
from ._mesh import Mesh, add, cross, dot, mix, mul, sub, unit
from .materials import NATURAL_BARK_ALONG_M, NATURAL_BARK_SURFACE


@dataclass(frozen=True)
class Tube:
    axis: Axis
    sides: int
    stations: list[float]
    offsets: list[int]
    repeats: int


def _saturate(value):
    return max(0.0, min(1.0, value))


def _fade(value):
    t = _saturate(value)
    return 1 - t * t * (3 - 2 * t)


def _interp(buffer, start, stride, weights):
    origin = start * stride
    a, b, c = weights
    return tuple(
        buffer[origin + k] * a
        + buffer[origin + stride + k] * b
        + buffer[origin + 2 * stride + k] * c
        for k in range(stride)
    )


def refine_collar(points, rings, levels, stations, scale):
    """Give the first major junction enough samples for a local fillet."""
    new_points, new_rings, new_levels, new_stations = (
        [points[0]],
        [rings[0]],
        [levels[0]],
        [stations[0]],
    )
    for index, (a, b) in enumerate(pairwise(stations)):
        steps = max(1, math.ceil((b - a) * NATURAL_BARK_ALONG_M / (0.065 * scale)))
        for step in range(1, steps):
            t = step / steps
            station = a + (b - a) * t
            if station * NATURAL_BARK_ALONG_M > 0.85 * scale:
                break
            new_points.append(mix(points[index], points[index + 1], t))
            new_rings.append(
                tuple(mix(p, q, t) for p, q in zip(rings[index], rings[index + 1]))
            )
            new_levels.append(
                tuple(p + (q - p) * t for p, q in zip(levels[index], levels[index + 1]))
            )
            new_stations.append(station)
        new_points.append(points[index + 1])
        new_rings.append(rings[index + 1])
        new_levels.append(levels[index + 1])
        new_stations.append(b)
    return new_points, new_rings, new_levels, new_stations


class ParentSurface:
    """Index actual triangles by padded bounds for bounded nearest projection."""

    def __init__(self, positions, tube, reach):
        self.reach = reach
        self.cell = reach * 0.5
        self.grid = defaultdict(list)
        for start in range(tube.offsets[0], tube.offsets[-1], 3):
            a, b, c = (
                tuple(positions[3 * i : 3 * i + 3]) for i in range(start, start + 3)
            )
            ab, ac = sub(b, a), sub(c, a)
            bb, bc, cc = dot(ab, ab), dot(ab, ac), dot(ac, ac)
            denom = bb * cc - bc * bc
            if denom <= 1e-20:
                continue
            dual_b = mul(sub(mul(ab, cc), mul(ac, bc)), 1 / denom)
            dual_c = mul(sub(mul(ac, bb), mul(ab, bc)), 1 / denom)
            edges = (
                (a, ab, 1 / bb, (1, 0, 0), (0, 1, 0)),
                (b, sub(c, b), 1 / math.dist(b, c) ** 2, (0, 1, 0), (0, 0, 1)),
                (a, ac, 1 / cc, (1, 0, 0), (0, 0, 1)),
            )
            # Bucket one-radius boxes around the triangles. Cell size keeps
            # search local without repeatedly traversing the parent axis.
            lows = tuple(map(min, zip(a, b, c)))
            highs = tuple(map(max, zip(a, b, c)))
            bounds = [
                range(
                    math.floor((lo - reach) / self.cell),
                    math.floor((hi + reach) / self.cell) + 1,
                )
                for lo, hi in zip(lows, highs)
            ]
            triangle = (start, a, ab, ac, dual_b, dual_c, edges, lows, highs)
            for key in product(*bounds):
                self.grid[key].append(triangle)

    def closest(self, point, limit=None):
        x, y, z = point
        key = (
            math.floor(x / self.cell),
            math.floor(y / self.cell),
            math.floor(z / self.cell),
        )
        best = (self.reach if limit is None else limit) ** 2
        result = None
        for start, a, ab, ac, db, dc, edges, lows, highs in self.grid.get(key, ()):
            dx = max(lows[0] - x, x - highs[0], 0.0)
            dy = max(lows[1] - y, y - highs[1], 0.0)
            dz = max(lows[2] - z, z - highs[2], 0.0)
            if dx * dx + dy * dy + dz * dz >= best:
                continue
            px, py, pz = x - a[0], y - a[1], z - a[2]
            u = px * db[0] + py * db[1] + pz * db[2]
            v = px * dc[0] + py * dc[1] + pz * dc[2]
            if u >= 0 and v >= 0 and u + v <= 1:
                dx = px - ab[0] * u - ac[0] * v
                dy = py - ab[1] * u - ac[1] * v
                dz = pz - ab[2] * u - ac[2] * v
                distance = dx * dx + dy * dy + dz * dz
                if distance < best:
                    best = distance
                    result = (start, (1 - u - v, u, v), distance)
                continue
            for anchor, edge, inv, low, high in edges:
                px, py, pz = x - anchor[0], y - anchor[1], z - anchor[2]
                ex, ey, ez = edge
                t = _saturate((px * ex + py * ey + pz * ez) * inv)
                dx, dy, dz = px - ex * t, py - ey * t, pz - ez * t
                distance = dx * dx + dy * dy + dz * dz
                if distance < best:
                    best = distance
                    result = (
                        start,
                        tuple(a + (b - a) * t for a, b in zip(low, high)),
                        distance,
                    )
        return result


def _terminal(positions, tube, stop):
    # Keep the full terminal ring identical in this and the next strip.
    last, end = tube.offsets[stop - 1 : stop + 1]
    return {
        tuple(positions[3 * i : 3 * i + 3])
        for i in range(last, end)
        if (i - last) % 6 in (2, 4, 5)
    }


def correct_contact_frame(
    positions, normals, tangents, parent_surface, first, end, radius, *, terminal
):
    """Blend child corner normals into the parent within a short contact band.

    This changes the shading frame only. The same position keeps the same
    correction on either side of a wrap or triangle edge.
    """
    reach = 0.8 * radius
    if reach <= 0:
        return
    contacts = {}
    for corner in range(first, end):
        offset = corner * 3
        position = tuple(positions[offset : offset + 3])
        if position in terminal:
            continue
        if position not in contacts:
            hit = parent_surface.closest(position)
            contact = None
            if hit is not None:
                start, weights, distance_squared = hit
                if distance_squared < reach * reach:
                    parent = tuple(
                        sum(
                            weight * normals[(start + index) * 3 + axis]
                            for index, weight in enumerate(weights)
                        )
                        for axis in range(3)
                    )
                    t = 1.0 - math.sqrt(distance_squared) / reach
                    contact = (unit(parent), t * t * (3.0 - 2.0 * t))
            contacts[position] = contact
        contact = contacts[position]
        if contact is None:
            continue
        parent, weight = contact
        child = normals[offset : offset + 3]
        normal = mix(child, parent, weight)
        normal = parent if dot(normal, normal) < 1e-8 else unit(normal)
        tangent_offset = corner * 4
        tx, ty, tz, _ = tangents[tangent_offset : tangent_offset + 4]
        tangent = (tx, ty, tz)
        aligned = sub(tangent, mul(normal, dot(tangent, normal)))
        if dot(aligned, aligned) < 1e-8:
            child_bitangent = cross(child, tangent)
            aligned = cross(child_bitangent, normal)
        aligned = unit(aligned)
        for axis in range(3):
            normals[offset + axis] = normal[axis]
            tangents[tangent_offset + axis] = aligned[axis]


class CollarMesh(Mesh):
    """Prepare local collars while retaining the underlying repeated bark."""

    def __init__(self, scale):
        super().__init__()
        self.scale = scale
        self.tubes = {}

    def collar_sites(self, positions):
        """Yield a near-field child span and its receiving surface."""
        surfaces = {}
        for tube in self.tubes.values():
            parent = self.tubes.get(tube.axis.parent)
            radius = tube.axis.radii[0]
            if (
                parent is None
                or parent.axis.parent is not None
                or radius < self.scale * 0.12
            ):
                continue
            # Leave thin distal branches and roots at their ordinary repeat UV.
            # A fixed metre-local falloff hides the texture transfer well before
            # the next authored attachment or the child tip.
            reach = 0.12 * self.scale
            if parent.axis.id not in surfaces:
                surfaces[parent.axis.id] = ParentSurface(positions, parent, reach)
            surface = surfaces[parent.axis.id]
            stop = 0
            found_contact = False
            for index in range(len(tube.stations) - 1):
                if tube.stations[index] * 2 > self.scale * 1.35:
                    break
                low, high = tube.offsets[index : index + 2]
                expected = 6 * tube.sides
                if high - low != expected:
                    break
                stop = index + 1
                high_corners = (
                    i for i in range(low, high) if (i - low) % 6 in (2, 4, 5)
                )
                near = any(
                    surface.closest(positions[i * 3 : i * 3 + 3]) is not None
                    for i in high_corners
                )
                if found_contact and not near:
                    break
                found_contact |= near
            if not stop or not found_contact:
                continue
            yield tube, stop, surface

    def shape_collars(self):
        """Ease the exposed child into the receiving surface near the contact."""
        stream = self.streams.get(("broadleaf-wood", NATURAL_BARK_SURFACE))
        if stream is None:
            return
        positions = stream[0]
        for tube, stop, surface in self.collar_sites(positions):
            reach = surface.reach
            seat = self.scale * 0.003
            first, end = tube.offsets[0], tube.offsets[stop]
            terminal = _terminal(positions, tube, stop)
            changes = {}
            for i in range(first, end):
                offset = i * 3
                point = tuple(positions[offset : offset + 3])
                if point in terminal:
                    continue
                if point not in changes:
                    changes[point] = self._seat_point(
                        point, surface, positions, reach, seat
                    )
                positions[offset : offset + 3] = array("f", changes[point])

    @staticmethod
    def _seat_point(point, surface, positions, reach, seat):
        hit = surface.closest(point)
        if hit is None:
            return point
        start, weights, distance = hit
        distance = math.sqrt(distance)
        t = distance / reach
        if t >= 1:
            return point
        projected = _interp(positions, start, 3, weights)
        a, b, c = (positions[3 * i : 3 * i + 3] for i in range(start, start + 3))
        facing = unit(cross(sub(b, a), sub(c, a)))
        delta = sub(point, projected)
        if dot(facing, delta) <= 0:
            return sub(point, mul(facing, seat * _fade(t)))
        # At the join the exposed child runs almost parallel to the parent.
        # Seat the start below the host to keep the two surfaces from fighting.
        flatten = t * (2 - t)
        return sub(add(projected, mul(delta, flatten)), mul(facing, seat * _fade(t)))

    def _output_streams(self):
        for feature, material, *buffers in super()._output_streams():
            if (feature, material) == ("broadleaf-wood", NATURAL_BARK_SURFACE):
                positions, normals, _, _, tangents = buffers
                for tube, stop, surface in self.collar_sites(positions):
                    correct_contact_frame(
                        positions,
                        normals,
                        tangents,
                        surface,
                        tube.offsets[0],
                        tube.offsets[stop],
                        tube.axis.radii[0],
                        terminal=_terminal(positions, tube, stop),
                    )
            yield feature, material, *buffers
