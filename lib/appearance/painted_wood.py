"""Opaque painted wood, in original face coordinates (Appearance §2.3).

All buffers are immutable and top row first. The host chooses the image
codec. Replace one ingredient with dataclasses.replace and keep the sources.
"""

from dataclasses import dataclass, field, replace
from fractions import Fraction
from math import ceil
import re
from typing import NamedTuple

from .geometry import Rectangle, scalar, vector
from .measure import RigidFrame, Surface
from .sampling import Grid

__all__ = ("Grid", "Image", "Mask", "PaintedWood", "Sample", "Piece", "RightEnd", "FinishError")


class FinishError(ValueError):
    """A requested colour cannot be established from the supplied artwork."""

    outcome = "unresolved"

    def __init__(self, reason, output):
        super().__init__(f"{output} held ({reason})")
        self.reason = reason
        self.held = (output,)


def _colour(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError("Supply an opaque sRGB colour as #RRGGBB.")
    return bytes.fromhex(value[1:])


@dataclass(frozen=True, slots=True)
class Image:
    """Packed 8-bit sRGB triples without alpha or row padding."""

    size: tuple[int, int]
    rgb: bytes

    def __post_init__(self):
        if (not isinstance(self.size, tuple) or len(self.size) != 2
                or any(type(n) is not int or n <= 0 for n in self.size)
                or not isinstance(self.rgb, bytes) or len(self.rgb) != 3*self.size[0]*self.size[1]):
            raise ValueError("Supply a positive (width, height) and one RGB triple per pixel.")


@dataclass(frozen=True, slots=True)
class Mask:
    """Saved loss on the named face and grid. White selects, black leaves intact."""

    surface: Surface | None
    grid: Grid
    data: bytes

    def __post_init__(self):
        if not isinstance(self.grid, Grid):
            raise FinishError("missing_registration", "masked_face")
        w, h = self.grid.samples
        if (not isinstance(self.data, bytes) or len(self.data) != w*h
                or self.data.count(0) + self.data.count(255) != w*h):
            raise ValueError("Supply one byte per mask cell, either 0 or 255.")


class Sample(NamedTuple):
    layer: str
    rgb: bytes


@dataclass(frozen=True, slots=True, kw_only=True)
class PaintedWood:
    """A full-face selection over a horizontal wood tile and two solid colours.

    One wood texel per grid cell, repeated from the left at the tile width.
    Both selections must be registered on this original face, at this resolution.
    """

    surface: Surface
    grid: Grid
    wood: Image
    top: str
    undercoat: str
    shallow: Mask
    deep: Mask
    saved_top: tuple[Mask, str] | None = None
    _top: Sample = field(init=False, repr=False)
    _undercoat: Sample = field(init=False, repr=False)
    _saved: Sample | None = field(init=False, repr=False, default=None)

    def __post_init__(self):
        if not isinstance(self.surface, Surface) or not isinstance(self.grid, Grid):
            raise FinishError("missing_registration", "masked_face")
        masks = [self.shallow, self.deep]
        if self.saved_top is not None:
            if not isinstance(self.saved_top, tuple) or len(self.saved_top) != 2:
                raise ValueError("Bind the saved coat with a (mask, colour) pair.")
            mask, colour = self.saved_top
            masks.append(mask)
            object.__setattr__(self, "_saved", Sample("top", _colour(colour)))
        for mask in masks:
            if not isinstance(mask, Mask) or mask.surface != self.surface or mask.grid != self.grid:
                raise FinishError("missing_registration", "masked_face")
        if not isinstance(self.wood, Image) or self.wood.size[1] != self.grid.samples[1]:
            raise ValueError("The wood tile must span the full height of the face.")
        object.__setattr__(self, "_top", Sample("top", _colour(self.top)))
        object.__setattr__(self, "_undercoat", Sample("undercoat", _colour(self.undercoat)))

    def retint(self, top: str, *, protect: Mask | None = None) -> "PaintedWood":
        """Change the coat, optionally keeping its previous colour on a declared mask."""
        if protect is None:
            return replace(self, top=top, saved_top=None)
        if self.saved_top is not None and self.saved_top[0] != protect:
            raise ValueError("Supply a single saved selection for this coat.")
        return replace(self, top=top, saved_top=self.saved_top or (protect, self.top))

    def _pixel(self, index, worn=False):
        if self.deep.data[index]:
            row, col = divmod(index, self.grid.samples[0])
            repeat = self.wood.size[0]
            start = 3 * (row * repeat + col % repeat)
            return Sample("wood", self.wood.rgb[start:start+3])
        if worn or self.shallow.data[index]:
            return self._undercoat
        if self.saved_top is not None and self.saved_top[0].data[index]:
            return self._saved
        return self._top

    def sample(self, point_mm) -> Sample:
        """Read the saved layer and colour at a point on the original face."""
        i, j = self.grid.ij(point_mm)
        return self._pixel(self.grid.file_row(j) * self.grid.samples[0] + i)

    def image(self) -> Image:
        """Flatten the visible colour without discarding either source mask."""
        w, h = self.grid.samples
        data = bytearray()
        for index in range(w*h):
            data.extend(self._pixel(index).rgb)
        return Image((w, h), bytes(data))

    def recolour_at(self, point_mm, *, top: str, label: Rectangle, margin_mm) -> tuple[bool, Sample]:
        """Direct point decision for a protected label. An image cannot promise this exact edge."""
        new_top = Sample("top", _colour(top))
        old = self.sample(point_mm)
        margin = scalar(margin_mm, "margin_mm")
        if not isinstance(label, Rectangle) or margin < 0:
            raise ValueError("Supply a rectangular label and a nonnegative margin.")
        # Compare squared distances before conversion to a reported float.
        u, v = label._offsets(point_mm)
        protected = max(u, 0)**2 + max(v, 0)**2 <= margin**2
        return protected, old if protected or old.layer != "top" else new_top


@dataclass(frozen=True, slots=True)
class Piece:
    """A retained span of one painted face. Cuts use original X in mm.

    Local X starts at the left cut and the placement maps local XYZ into
    the assembly. The finish always belongs to the complete original blank.
    """

    finish: PaintedWood
    name: str = "rail"
    start_mm: Fraction = Fraction(0)
    stop_mm: Fraction | None = None
    placement: RigidFrame = RigidFrame()
    right_strip_mm: Fraction = Fraction(0)
    columns: tuple[int, int] = field(init=False)

    def __post_init__(self):
        if not isinstance(self.finish, PaintedWood) or not isinstance(self.placement, RigidFrame):
            raise ValueError("Supply the original finish and a rigid placement.")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Name the piece that owns this face.")
        grid = self.finish.grid
        if grid.lower_left_mm != (0, 0):
            raise ValueError("Start the original face grid at the lower left of the blank (0, 0).")
        start = scalar(self.start_mm, "start_mm")
        width = grid.extent_mm[0]
        stop = width if self.stop_mm is None else scalar(self.stop_mm, "stop_mm")
        strip = scalar(self.right_strip_mm, "right_strip_mm")
        if not 0 <= start < stop <= width or strip < 0:
            raise ValueError("Keep a positive span within the blank and a nonnegative strip.")
        a, b = start / grid.cell_mm[0], stop / grid.cell_mm[0]
        if a.denominator != 1 or b.denominator != 1:
            raise ValueError("Place each cut on a source column boundary for an exact crop.")
        object.__setattr__(self, "start_mm", start)
        object.__setattr__(self, "stop_mm", stop)
        object.__setattr__(self, "right_strip_mm", strip)
        object.__setattr__(self, "columns", (int(a), int(b)))

    def trim(self, stop_mm, *, successors=("right",)) -> "Piece":
        """Keep the left portion. Only a unique right end can inherit active wear."""
        if self.right_strip_mm:
            if (not isinstance(successors, (tuple, list)) or not successors
                    or any(not isinstance(edge, str) or not edge.strip() for edge in successors)):
                raise FinishError("missing_successor", "worn_face")
            if len(successors) != 1:
                raise FinishError("ambiguous_successor", "worn_face")
        stop = scalar(stop_mm, "stop_mm")
        if stop > self.stop_mm:
            raise ValueError("A trim cannot restore removed material.")
        return replace(self, stop_mm=stop)

    def saw(self, lo_mm, hi_mm) -> tuple["Piece", "Piece"]:
        """Remove a strip. Only the right piece retains the original right edge."""
        lo, hi = scalar(lo_mm, "lo_mm"), scalar(hi_mm, "hi_mm")
        if not self.start_mm < lo < hi < self.stop_mm:
            raise ValueError("A saw cut needs a positive gap and two surviving pieces.")
        origin = self.placement.apply((hi-self.start_mm, 0, 0))
        pose = RigidFrame(self.placement.rotation, origin)
        return (replace(self, name="left", stop_mm=lo, right_strip_mm=0),
                replace(self, name="right", start_mm=hi, placement=pose))

    def blank_mm(self, point_mm):
        """Read a point on this piece's front, including both of its cut planes."""
        point = self.finish.surface.original_coordinates(
            point_mm, piece_to_blank=RigidFrame(origin_mm=(self.start_mm, 0, 0)),
            piece_to_world=self.placement, blank_frame=self.finish.surface.frame).blank_mm
        x, y, z = point
        if z or not self.start_mm <= x <= self.stop_mm or not 0 <= y <= self.finish.grid.extent_mm[1]:
            raise ValueError("Point outside this retained face.")
        return point

    def sample(self, point_mm) -> Sample:
        """Classify the exact assembly point before sampling the original selections."""
        x, y, _ = self.blank_mm(point_mm)
        grid = self.finish.grid
        i, j = grid.ij((x, y))
        # The last retained column owns this piece's right cut plane.
        index = grid.file_row(j) * grid.samples[0] + min(i, self.columns[1]-1)
        return self.finish._pixel(index, self.right_strip_mm > 0 and x >= self.stop_mm-self.right_strip_mm)

    def image(self) -> Image:
        """Use the original columns in piece order. Evaluate the rule at their centres."""
        a, b = self.columns
        grid = self.finish.grid
        width, height = grid.samples
        if not self.right_strip_mm:
            source = self.finish.image()
            if (a, b) == (0, width):
                return source
            return Image((b-a, height), b"".join(
                source.rgb[3*(row+a):3*(row+b)] for row in range(0, width*height, width)))
        first = ceil((self.stop_mm-self.right_strip_mm) / grid.cell_mm[0] - Fraction(1, 2))
        data = bytearray()
        for row in range(0, width*height, width):
            for col in range(a, b):
                data.extend(self.finish._pixel(row+col, col >= first).rgb)
        return Image((b-a, height), bytes(data))


@dataclass(frozen=True, slots=True)
class RightEnd:
    """Bind a separate image to a section at X, from the back lower corner."""

    x_mm: float
    extent_mm: tuple[float, float]
    image: Image
    grid: Grid = field(init=False)
    axes = ("+Y", "+Z")
    file_order = "top_first"

    def __post_init__(self):
        if not isinstance(self.image, Image):
            raise FinishError("no_end_image_or_interior", "right_end_colour")
        x = scalar(self.x_mm, "x_mm")
        size = vector(self.extent_mm, 2, "extent_mm")
        object.__setattr__(self, "x_mm", x)
        object.__setattr__(self, "extent_mm", size)
        object.__setattr__(self, "grid", Grid((0, -size[1]), size, self.image.size))

    @property
    def origin_mm(self):
        return (self.x_mm, *self.grid.lower_left_mm)

    def centre_mm(self, column, file_row):
        """Original XYZ in mm at this pixel centre, counting file rows from the top."""
        j = self.grid.file_row(file_row)
        return (self.x_mm, *self.grid.centre_mm(column, j))
