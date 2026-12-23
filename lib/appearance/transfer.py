"""Registered data for an outside material (Appearance §4). No shader choices."""

from collections.abc import Mapping, Sequence
import csv
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from fractions import Fraction
from itertools import chain, repeat
from math import ceil, ulp
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory
import zlib

from . import _rows
from .geometry import GeometryError, Rectangle, scalar, vector
from .measure import BoundaryDistance, Coordinates, Cover, RigidFrame, Surface, Visibility
from .sampling import Encoding, Grid, minimum_threshold

__all__ = ("Grid", "Encoding", "Paths", "Section", "GeometryError", "write",
           "direct_matches", "sampled_matches", "minimum_threshold", "margin_threshold")


@dataclass(frozen=True, slots=True)
class Paths:
    """Weighted directions from the grid towards declared parallel covers."""

    directions: Sequence[Sequence]
    weights: Sequence
    covers: Sequence[Cover] | None = None


@dataclass(frozen=True, slots=True)
class Section:
    """Map (grid X, grid Y, 0) into a blank and encode its three axes in RGB."""

    blank_frame: str
    piece_to_blank: RigidFrame
    ranges_mm: Sequence[Sequence]
    centre_error_mm: float = 0.0015


def sampled_matches(reference, decoded, centre_error) -> bool:
    """Compare values at the same registered centre in decoded units."""
    limit = scalar(centre_error, "centre_error")
    return abs(scalar(reference, "reference") - scalar(decoded, "decoded")) <= limit


def direct_matches(answer, reported, *, side=None) -> bool:
    """Check a reported number against a direct query. Distance also needs its side."""
    if isinstance(answer, BoundaryDistance):
        value = scalar(reported, "distance_mm")
        return side == answer.side and value >= 0 and sampled_matches(answer.distance_mm, value, answer.max_error)
    if isinstance(answer, Visibility):
        value = scalar(reported, "open_fraction")
        return 0 <= value <= 1 and sampled_matches(answer.open_fraction, value, answer.max_error)
    if isinstance(answer, Coordinates):
        point = vector(reported, 3, "blank_mm")
        return all(sampled_matches(a, b, answer.max_error) for a, b in zip(answer.blank_mm, point))
    raise GeometryError("invalid_direct_result", outcome="invalid")


def _number(x):
    """Registration must round-trip through the JSON number representation."""
    x = scalar(x, "registration")
    try:
        value = float(x)
    except OverflowError as exc:
        raise GeometryError("unrepresentable_registration") from exc
    if scalar(value, "registration") != x:
        raise GeometryError("unrepresentable_registration")
    return value


def _png(size, raw):
    # The studio profile uses unfiltered big-endian RGB16 and no colour tags.
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    header = struct.pack(">2I5B", *size, 16, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def _json(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, indent=2) + "\n"


def _registration(info, name):
    # Bind the image hash to its source, decoding and registration. A copied
    # image with the same dimensions alone cannot establish any of these.
    source = [info[k] for k in ("format", "surface", "grid", "decode", "rounding", "precision")]
    return sha256(_json([*source, info["images"][name]]).encode()).hexdigest()


def _hold_exact():
    raise GeometryError("exact_boundary_requires_geometry", outcome="hold")


def margin_threshold(folder, margin_mm, *, exact=False, filtering="nearest", colour_space="data"):
    """Recheck a distance image and compute the strict outside test for a new margin."""
    if exact is not False:
        _hold_exact()
    if filtering != "nearest" or colour_space != "data":
        raise GeometryError("unsupported_sampling", outcome="hold")
    folder = Path(folder)
    try:
        info = json.loads((folder / "handoff.json").read_bytes())
        g = info["grid"]
        grid = Grid(g["lower_left_mm"], g["extent_mm"], g["samples"])
        image = info["images"]["distance"]
        error = image["centre_error"]
        valid = (info["format"] == "via-appearance-1" and g["unit"] == image["unit"] == "mm"
                 and g["filter"] == filtering and g["rows"] == "top_first"
                 and image["colour_space"] == colour_space and image["positive"] == "outside"
                 and image["sha256"] == sha256((folder / "distance.png").read_bytes()).hexdigest()
                 and info["registration"]["distance"] == _registration(info, "distance"))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise GeometryError("incomplete_distance_handoff", outcome="hold") from exc
    if not valid:
        raise GeometryError("incompatible_distance_handoff", outcome="hold")
    return minimum_threshold(margin_mm, grid.cell_mm, error)


def _guide(info):
    g, s = info["grid"], info["surface"]
    lines = [
        f'{s["source"]} / {s["domain"]} in {s["frame"]}, revision {s["revision"]}',
        f'XY in mm. Map {g["lower_left_mm"]} to UV (0,0). Width and height {g["extent_mm"]}.',
        f'{g["samples"]} pixels. +X right, +Y up, top row first. Keep the original resolution.',
        'Load as Non-Color data, Closest, no mipmaps. Use only inside the registered face.',
        'Use the higher cell on a grid line and the last cell on the outer maximum.',
        'If ties differ, use geometry for exact decisions. Centre errors apply only at centres.',
        'Decode each normalized value as low + value * (high - low). CSV codes divide by 65535.',
        info["precision"],
    ]
    for name, image in info["images"].items():
        lines.append(f'{name}.png  {image["quantity"]} in {image["frame"]}, {image["unit"]}. '
                     f'{image["channels"]} ranges {image["ranges"]}. Centre error <= {image["centre_error"]}.')
    if "distance" in info["images"]:
        lines.append("Distance is negative inside, zero on the boundary and positive outside.")
    if "minimum_margin" in info:
        guard = info["minimum_margin"]
        cutoff = ceil(100 * Fraction.from_float(guard["threshold_mm"])) / 100
        lines.append(f'For at least {guard["margin_mm"]} mm protection allow the effect only where '
                     f'decoded distance > {cutoff:.2f} mm. This can protect extra area.')
    return "\n".join(lines) + "\n"


def write(folder, surface: Surface, grid: Grid, *, coordinates: Mapping[str, Section] | None = None,
          visibility: Paths | None = None, boundary: Rectangle | None = None,
          distance_range_mm=None, distance_error_mm=0.001, margin_mm=None,
          exact=False, probes_mm=()):
    """Write requested quantities to a new folder. Point probes stay separate from cells."""
    if exact is not False:
        _hold_exact()
    if not isinstance(surface, Surface) or not isinstance(grid, Grid):
        raise GeometryError("invalid_registration", outcome="invalid")
    if boundary is None and (margin_mm is not None or distance_range_mm is not None):
        raise GeometryError("missing_rectangle")
    if visibility is not None and not isinstance(visibility, Paths):
        raise GeometryError("invalid_paths", outcome="invalid")
    if coordinates is not None and not isinstance(coordinates, Mapping):
        raise GeometryError("invalid_sections", outcome="invalid")
    coordinates = {} if coordinates is None else dict(coordinates)
    images, encodings = {}, {}
    fields = ["i", "j"]

    def declare(name, quantity, frame, unit, ranges, error):
        codecs = [Encoding(*vector(pair, 2, "range")) for pair in ranges]
        # Allow for calculation and conversion in addition to half a code.
        if any(c.max_error + 4 * max(ulp(c.lo), ulp(c.hi)) > error for c in codecs):
            raise GeometryError("insufficient_centre_precision", outcome="hold")
        encodings[name] = codecs
        images[name] = dict(quantity=quantity, frame=frame, unit=unit, bits=16,
                            channels="RGB = XYZ" if len(codecs) == 3 else "Red",
                            ranges=[[_number(c.lo), _number(c.hi)] for c in codecs],
                            centre_error=error, colour_space="data")
        fields.extend([f"{name}.{axis}" for axis in "XYZ"] if len(codecs) == 3 else [name])

    for name, section in coordinates.items():
        if (not isinstance(name, str) or not re.fullmatch("[a-z][a-z0-9_-]*", name)
                or name in ("distance", "visibility", "xy_mm") or not isinstance(section, Section)
                or not isinstance(section.ranges_mm, Sequence) or len(section.ranges_mm) != 3):
            raise GeometryError("invalid_section", outcome="invalid")
    sections = sorted(coordinates.items())
    for name, section in sections:
        declare(name, "original_coordinates", section.blank_frame, "mm",
                section.ranges_mm, _number(section.centre_error_mm))
    if boundary is not None:
        declare("distance", "signed_distance", surface.frame, "mm",
                [distance_range_mm], _number(distance_error_mm))
        images["distance"]["positive"] = "outside"
    if visibility is not None:
        declare("visibility", "open_fraction", surface.frame, "fraction", [(0, 1)], 0.000008)
    if not images:
        raise GeometryError("no_quantities", outcome="invalid")

    registration = dict(unit="mm", lower_left_mm=list(map(_number, grid.lower_left_mm)),
                        extent_mm=list(map(_number, grid.extent_mm)), samples=list(grid.samples),
                        axes=["+X right", "+Y up"], rows="top_first", filter="nearest",
                        positions="cell_centres", ties="higher_index_except_outer_max",
                        outside="unsupported")
    info = dict(format="via-appearance-1", surface=asdict(surface), grid=registration,
                images=images, registration={}, points=[], rounding="nearest_even",
                precision="Bounds assume exact registration and binary64 decoding. "
                          "Check your tool's decoded errors before relying on a margin.",
                decode="lo + code * (hi - lo) / 65535")
    if margin_mm is not None:
        info["minimum_margin"] = dict(margin_mm=_number(margin_mm),
                                      threshold_mm=minimum_threshold(margin_mm, grid.cell_mm, distance_error_mm))

    def answers(xy):
        for name, section in sections:
            yield name, surface.original_coordinates((*xy, 0), piece_to_blank=section.piece_to_blank,
                                                      blank_frame=section.blank_frame)
        if boundary is not None:
            yield "distance", surface.boundary_distance(xy, boundary)
        if visibility is not None:
            yield "visibility", surface.directional_visibility(xy, visibility.directions,
                                                                visibility.weights, visibility.covers)

    for xy in probes_mm:
        grid.ij(xy)
        point = {"xy_mm": list(map(_number, xy))}
        for name, result in answers(xy):
            if isinstance(result, Coordinates):
                values = list(map(float, result.blank_mm))
                if not direct_matches(result, values):
                    raise GeometryError("insufficient_point_precision", outcome="hold")
                point[name] = dict(blank_mm=values, frame=result.answer_frame)
            elif isinstance(result, BoundaryDistance):
                point[name] = dict(distance_mm=result.distance_mm, side=result.side)
            else:
                point[name] = dict(open_fraction=result.open_fraction, blocked=list(result.blocked))
            point[name]["max_error"] = result.max_error
        info["points"].append(point)

    folder = Path(folder)
    if folder.exists():
        raise FileExistsError(folder)
    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder.parent) as scratch:
        staged = Path(scratch) / "data"
        staged.mkdir()
        raw = {name: bytearray() for name in images}
        width, height = grid.samples
        # Validate through the same public queries as probes before preparing
        # a batch. Keep explicit probes independent of grid sampling.
        rows = {}
        for name, result in answers(grid.centre_mm(0, height - 1)):
            if isinstance(result, Coordinates):
                rows[name] = _rows.coordinates(grid, coordinates[name].piece_to_blank, encodings[name])
            elif isinstance(result, BoundaryDistance):
                rows[name] = _rows.distance(grid, boundary, encodings[name][0])
            else:
                rows[name] = _rows.visibility(grid, visibility, encodings[name][0])
        pack_row = struct.Struct(f">{3 * width}H").pack
        with (staged / "samples.csv").open("w", newline="", encoding="utf-8") as stream:
            table = csv.writer(stream, lineterminator="\n")
            table.writerow(fields)
            for j in reversed(range(height)):
                columns = []
                for name, source in rows.items():
                    codes = next(source)
                    columns.extend(codes)
                    rgb = codes * 3 if len(codes) == 1 else codes
                    raw[name].append(0)
                    raw[name].extend(pack_row(*chain.from_iterable(zip(*rgb, strict=True))))
                table.writerows(zip(range(width), repeat(j, width), *columns, strict=True))
        for name, pixels in raw.items():
            png = _png(grid.samples, pixels)
            (staged / f"{name}.png").write_bytes(png)
            images[name]["sha256"] = sha256(png).hexdigest()
            info["registration"][name] = _registration(info, name)
        (staged / "handoff.json").write_bytes(_json(info).encode())
        (staged / "README.txt").write_bytes(_guide(info).encode())
        staged.rename(folder)
    return info
