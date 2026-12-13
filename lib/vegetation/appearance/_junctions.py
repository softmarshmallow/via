"""Offline bark transfer for the broad forks of natural broadleaf wood."""

import math
from array import array
from bisect import bisect_right
from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache

from ._bark_collars import CollarMesh, ParentSurface, Tube, _fade, _interp, _saturate
from ._bark_png import read_rgb, write_rgb
from ._mesh import add, cross, dot, mul, sub, unit
from .materials import NATURAL_BARK_SURFACE

JUNCTION_SURFACE = "natural-oak-bark-junction"
GUTTER = 8
ATLAS_WIDTH = 1024
LINEAR = tuple(
    value / 255 / 12.92 if value <= 10 else ((value / 255 + 0.055) / 1.055) ** 2.4
    for value in range(256)
)


def _srgb(value):
    value = _saturate(value)
    return round(
        255
        * (12.92 * value if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055)
    )


def _sample(image, uv, *, color=False):
    width, height, rows = image
    x, y = uv[0] * width - 0.5, uv[1] * height - 0.5
    i, j = math.floor(x), math.floor(y)
    s, t = x - i, y - j
    a, b = rows[j % height], rows[(j + 1) % height]
    p, q = 3 * (i % width), 3 * ((i + 1) % width)
    weights = ((1 - s) * (1 - t), s * (1 - t), (1 - s) * t, s * t)
    if color:
        return tuple(
            LINEAR[a[p + c]] * weights[0]
            + LINEAR[a[q + c]] * weights[1]
            + LINEAR[b[p + c]] * weights[2]
            + LINEAR[b[q + c]] * weights[3]
            for c in range(3)
        )
    return tuple(
        a[p + c] * weights[0]
        + a[q + c] * weights[1]
        + b[p + c] * weights[2]
        + b[q + c] * weights[3]
        for c in range(3)
    )


@lru_cache(maxsize=2)
def _decode(png):
    return read_rgb(png)


@dataclass(frozen=True)
class Patch:
    tube: Tube
    stop: int
    x: int
    y: int
    width: int
    height: int
    reach: float

    def uv(self, u, v, atlas_height):
        return (
            (self.x + self.width * u / self.tube.repeats) / ATLAS_WIDTH,
            (self.y + self.height * (1 + v / self.tube.stations[self.stop]))
            / atlas_height,
        )


def _frame(normals, tangents, start, weights):
    normal = unit(_interp(normals, start, 3, weights))
    tangent = _interp(tangents, start, 4, weights)
    t = tangent[:3]
    t = unit(sub(t, mul(normal, dot(t, normal))))
    return t, mul(cross(normal, t), 1 if tangent[3] >= 0 else -1), normal


def _project_normal(sample, parent, child):
    # Transport the parent's tangent detail via the shortest rotation between
    # the two smooth geometric normals, then re-encode it in the child frame.
    pt, pb, pn = parent
    ct, cb, cn = child
    axis = cross(pn, cn)
    cosine = dot(pn, cn)
    if cosine < -0.99:
        return (127.5, 127.5, 255.0)
    detail = add(mul(pt, sample[0] / 127.5 - 1), mul(pb, sample[1] / 127.5 - 1))
    turn = cross(axis, detail)
    detail = add(add(detail, turn), mul(cross(axis, turn), 1 / (1 + cosine)))
    return (127.5 * (1 + dot(ct, detail)), 127.5 * (1 + dot(cb, detail)), sample[2])


class JunctionMesh(CollarMesh):
    def __init__(self, scale):
        super().__init__(scale)
        self._junction_textures = None

    def _patches(self, positions):
        x = y = GUTTER
        row_height = 0
        patches = []
        for tube, stop, surface in self.collar_sites(positions):
            radius = tube.axis.radii[0]
            reach = min(0.025 * self.scale, 0.12 * radius)
            width = min(580, max(160, math.ceil(radius / self.scale * 2400)))
            height = min(640, max(96, math.ceil(tube.stations[stop] * 1600)))
            if x + width + GUTTER > ATLAS_WIDTH:
                x, y = GUTTER, y + row_height + 2 * GUTTER
                row_height = 0
            patches.append((Patch(tube, stop, x, y, width, height, reach), surface))
            x += width + 2 * GUTTER
            row_height = max(row_height, height)
        return patches, 1 << (y + row_height + GUTTER - 1).bit_length()

    def _bake_patch(self, patch, surface, buffers, sources, atlases):
        positions, normals, colors, texcoords, tangents = buffers
        base, detail = sources
        tube = patch.tube
        sides = tube.sides
        length = tube.stations[patch.stop]
        # A texel center beyond the cylindrical seam samples the opposite side.
        # The end padding uses the original child repeats so mip generation
        # cannot draw a line across the unmodified wood where the collar ends.
        for row in range(-GUTTER, patch.height + GUTTER):
            station = (1 - (row + 0.5) / patch.height) * length
            bounded_station = max(0, min(length, station))
            ring = min(patch.stop - 1, bisect_right(tube.stations, bounded_station) - 1)
            s0, s1 = tube.stations[ring : ring + 2]
            t = (bounded_station - s0) / (s1 - s0)
            edge_fade = _fade((bounded_station / length - 0.77) / 0.20)
            for column in range(-GUTTER, patch.width + GUTTER):
                around = ((column + 0.5) / patch.width) % 1
                side = int(around * sides)
                s = around * sides - side
                start = tube.offsets[ring] + side * 6
                if t <= s:
                    weights = (1 - s, s - t, t)
                else:
                    start += 3
                    weights = (1 - t, s, t - s)
                uv = (around * tube.repeats, -station)
                base_value = _sample(base, uv, color=True)
                normal_value = _sample(detail, uv)
                hit = (
                    surface.closest(_interp(positions, start, 3, weights), patch.reach)
                    if edge_fade and station >= 0
                    else None
                )
                if hit is not None:
                    i, bary, distance = hit
                    pframe = _frame(normals, tangents, i, bary)
                    cframe = _frame(normals, tangents, start, weights)
                    incidence = 0.42 + 0.58 * abs(dot(pframe[2], cframe[2]))
                    factor = edge_fade * _fade(
                        math.sqrt(distance) / (patch.reach * incidence)
                    )
                    parent_uv = _interp(texcoords, i, 2, bary)
                    child_shade = _interp(colors, start, 3, weights)[0]
                    parent_shade = _interp(colors, i, 3, bary)[0]
                    target = _sample(base, parent_uv, color=True)
                    base_value = tuple(
                        child + (parent * parent_shade / child_shade - child) * factor
                        for child, parent in zip(base_value, target)
                    )
                    inherited = _project_normal(
                        _sample(detail, parent_uv), pframe, cframe
                    )
                    normal_value = tuple(
                        child + (parent - child) * factor
                        for child, parent in zip(normal_value, inherited)
                    )
                offset = ((patch.y + row) * ATLAS_WIDTH + patch.x + column) * 3
                atlases[0][offset : offset + 3] = bytes(map(_srgb, base_value))
                atlases[1][offset : offset + 3] = bytes(
                    round(max(0, min(255, value))) for value in normal_value
                )

    def _output_streams(self):
        for feature, material, *buffers in super()._output_streams():
            if feature != "broadleaf-wood" or material != NATURAL_BARK_SURFACE:
                yield feature, material, *buffers
                continue
            plans, height = self._patches(buffers[0])
            if not plans:
                yield feature, material, *buffers
                continue
            if self._junction_textures is None:
                atlases = [bytearray(ATLAS_WIDTH * height * 3) for _ in range(2)]
                bark = self.materials[material]
                source_indices = (
                    bark["pbrMetallicRoughness"]["baseColorTexture"]["index"],
                    bark["normalTexture"]["index"],
                )
                sources = tuple(
                    _decode(self._textures[index][1]) for index in source_indices
                )
                bake_surfaces = {}
                for patch, _ in plans:
                    parent_id = patch.tube.axis.parent
                    if parent_id not in bake_surfaces:
                        bake_surfaces[parent_id] = ParentSurface(
                            buffers[0], self.tubes[parent_id], 0.025 * self.scale
                        )
                    self._bake_patch(
                        patch, bake_surfaces[parent_id], buffers, sources, atlases
                    )
                junction = deepcopy(bark)
                junction["name"] = JUNCTION_SURFACE
                for name, atlas, texture in zip(
                    (JUNCTION_SURFACE, JUNCTION_SURFACE + "-normal"),
                    atlases,
                    (
                        junction["pbrMetallicRoughness"]["baseColorTexture"],
                        junction["normalTexture"],
                    ),
                ):
                    texture["index"] = self.embed_png_bytes(
                        name, write_rgb(ATLAS_WIDTH, height, atlas)
                    )
                self.materials[JUNCTION_SURFACE] = junction
                self._junction_textures = True

            wood = tuple(buffer[:0] for buffer in buffers)
            collar = tuple(buffer[:0] for buffer in buffers)
            previous = 0
            strides = (3, 3, 3, 2, 4)
            for patch, _ in plans:
                start, end = patch.tube.offsets[0], patch.tube.offsets[patch.stop]
                for stride, buffer, main, patch_buffer in zip(
                    strides, buffers, wood, collar
                ):
                    main.extend(buffer[previous * stride : start * stride])
                    region = buffer[start * stride : end * stride]
                    if stride == 2:
                        region = array(
                            "f",
                            (
                                coord
                                for u, v in zip(region[::2], region[1::2])
                                for coord in patch.uv(u, v, height)
                            ),
                        )
                    patch_buffer.extend(region)
                previous = end
            for stride, buffer, main in zip(strides, buffers, wood):
                main.extend(buffer[previous * stride :])
            if wood[0]:
                yield feature, material, *wood
            yield feature, JUNCTION_SURFACE, *collar
