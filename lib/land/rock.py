"""Finite, layered rock lofts built from a named sequence of crest sections."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from hashlib import blake2b
from math import gcd, isqrt

from .contact import (
    BearingZone,
    ContactReport,
    ContactSample,
    HeightBatch,
    Point,
    _integer,
    _nonnegative,
    _point,
    _read_heights,
    audit_contact,
)

_SIDES = ("face", "back")
_PRECISION = 1_000_000


@dataclass(frozen=True, slots=True)
class RockStation:
    name: str
    crest_mm: Point
    rise_mm: int
    face_mm: int
    back_mm: int
    across: Point = (0, 1)


@dataclass(frozen=True, slots=True)
class RouteExclusion:
    name: str
    points_mm: tuple[Point, ...]
    radius_mm: int


@dataclass(frozen=True, slots=True)
class RockColumn:
    xy_mm: Point
    ground_mm: int
    layer_bounds_mm: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class RockSection:
    name: str
    columns: tuple[RockColumn, ...]


@dataclass(frozen=True, slots=True)
class RockDiagnostic:
    code: str
    subject: str
    message: str
    xy_mm: Point


@dataclass(frozen=True, slots=True)
class RockPlan:
    sections: tuple[RockSection, ...]
    footprint_mm: tuple[Point, ...]
    contact: ContactReport | None
    diagnostics: tuple[RockDiagnostic, ...]
    dip_permille: int = 0

    @property
    def passed(self) -> bool:
        return bool(self.sections)


@dataclass(frozen=True, slots=True)
class _Across:
    x: int
    y: int
    length: int

    @classmethod
    def along(cls, direction: Point) -> _Across:
        x, y = direction
        divisor = gcd(x, y)
        x, y = x // divisor, y // divisor
        return cls(x, y, isqrt((x * x + y * y) * _PRECISION**2))

    def steps(self, width_mm: int) -> int:
        return round_ratio(width_mm * _PRECISION, self.length)

    def point(self, origin: Point, steps: int) -> Point:
        return origin[0] + steps * self.x, origin[1] + steps * self.y


def round_ratio(numerator: int, denominator: int) -> int:
    """Nearest integer with ties away from zero."""
    sign = -1 if numerator * denominator < 0 else 1
    n, d = abs(numerator), abs(denominator)
    return sign * ((2 * n + d) // (2 * d))


def _cross(a: Point, b: Point, p: Point) -> int:
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _edges(polygon: tuple[Point, ...]) -> tuple[tuple[Point, Point], ...]:
    return tuple(zip(polygon, (*polygon[1:], polygon[0])))


def _orientation(polygon: tuple[Point, ...]) -> int:
    turns = tuple(
        _cross(polygon[i - 2], polygon[i - 1], point) for i, point in enumerate(polygon)
    )
    if min(turns) > 0:
        return 1
    if max(turns) < 0:
        return -1
    return 0


def _inside(p: Point, polygon: tuple[Point, ...], orientation: int) -> bool:
    return all(_cross(a, b, p) * orientation >= 0 for a, b in _edges(polygon))


def _intersects(a: Point, b: Point, c: Point, d: Point) -> bool:
    return (
        all(max(min(x, y), min(u, v)) <= min(max(x, y), max(u, v))
            for x, y, u, v in zip(a, b, c, d))
        and _cross(a, b, c) * _cross(a, b, d) <= 0
        and _cross(c, d, a) * _cross(c, d, b) <= 0
    )


def _point_near(point: Point, a: Point, b: Point, radius: int) -> bool:
    dx, dy = b[0] - a[0], b[1] - a[1]
    px, py = point[0] - a[0], point[1] - a[1]
    span = dx * dx + dy * dy
    projection = dx * px + dy * py
    if projection <= 0:
        return px * px + py * py <= radius * radius
    if projection >= span:
        return (px - dx) ** 2 + (py - dy) ** 2 <= radius * radius
    return _cross(a, b, point) ** 2 <= radius * radius * span


def _segments_near(a: Point, b: Point, c: Point, d: Point, radius: int) -> bool:
    return (
        _intersects(a, b, c, d)
        or _point_near(a, c, d, radius)
        or _point_near(b, c, d, radius)
        or _point_near(c, a, b, radius)
        or _point_near(d, a, b, radius)
    )


_Box = tuple[int, int, int, int]


def _bounds(points: Iterable[Point], pad: int = 0) -> _Box:
    x, y = zip(*points)
    return min(x) - pad, min(y) - pad, max(x) + pad, max(y) + pad


def _overlap(a: _Box, b: _Box) -> bool:
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


@dataclass(frozen=True, slots=True)
class _SegmentIndex:
    bounds: _Box
    entries: tuple[tuple[int, _Box], ...] = ()
    children: tuple[_SegmentIndex, ...] = ()

    @classmethod
    def build(cls, segments: tuple[tuple[Point, Point], ...]) -> _SegmentIndex:
        return cls._group(tuple((i, _bounds(edge)) for i, edge in enumerate(segments)))

    @classmethod
    def _group(cls, entries: tuple[tuple[int, _Box], ...]) -> _SegmentIndex:
        bounds = (
            min(box[0] for _, box in entries), min(box[1] for _, box in entries),
            max(box[2] for _, box in entries), max(box[3] for _, box in entries),
        )
        if len(entries) <= 8:
            return cls(bounds, entries)
        axis = int(bounds[3] - bounds[1] > bounds[2] - bounds[0])
        ordered = tuple(sorted(entries, key=lambda entry: (entry[1][axis] + entry[1][axis + 2], entry[0])))
        middle = len(ordered) // 2
        return cls(bounds, children=(cls._group(ordered[:middle]), cls._group(ordered[middle:])))

    def candidates(self, bounds: _Box) -> Iterator[int]:
        if _overlap(self.bounds, bounds):
            yield from (index for index, box in self.entries if _overlap(box, bounds))
            for child in self.children:
                yield from child.candidates(bounds)


@dataclass(frozen=True, slots=True)
class _IndexedRoute:
    name: str
    radius_mm: int
    segments: tuple[tuple[Point, Point], ...]
    index: _SegmentIndex

    @classmethod
    def from_route(cls, route: RouteExclusion) -> _IndexedRoute:
        segments = tuple(zip(route.points_mm, route.points_mm[1:]))
        return cls(route.name, route.radius_mm, segments, _SegmentIndex.build(segments))


def _route_hits(polygon: tuple[Point, ...], route: _IndexedRoute) -> bool:
    orientation = _orientation(polygon)
    if not orientation:
        return True
    edges = _edges(polygon)
    for index in route.index.candidates(_bounds(polygon, route.radius_mm)):
        c, d = route.segments[index]
        if (_inside(c, polygon, orientation) or _inside(d, polygon, orientation)
                or any(_segments_near(a, b, c, d, route.radius_mm) for a, b in edges)):
            return True
    return False


def _toe(station: RockStation, across: _Across, side: int, width_mm: int) -> Point:
    steps = across.steps(width_mm)
    return across.point(station.crest_mm, -steps if side == 0 else steps)


def _strip(
    stations: tuple[RockStation, ...],
    axes: tuple[_Across, ...],
    index: int,
    side: int,
    left_width: int,
    right_width: int,
) -> tuple[Point, ...]:
    left, right = stations[index:index + 2]
    a = _toe(left, axes[index], side, left_width)
    b = _toe(right, axes[index + 1], side, right_width)
    if side == 0:
        return left.crest_mm, a, b, right.crest_mm
    return left.crest_mm, right.crest_mm, b, a


def _reject(
    problem: RockDiagnostic, diagnostics: Iterable[RockDiagnostic] = (),
    *, dip_permille: int,
) -> RockPlan:
    return RockPlan((), (), None, (*diagnostics, problem), dip_permille)


def _check_inputs(
    stations: tuple[RockStation, ...],
    routes: tuple[RouteExclusion, ...],
    breaks: tuple[int, ...],
    min_side: int,
    embed: int,
) -> None:
    if len(stations) < 2:
        raise ValueError("Rock needs at least two named crest stations.")
    if min_side <= 0 or embed <= 0:
        raise ValueError("Rock needs positive min_side_mm and embed_mm.")
    names: set[str] = set()
    for station in stations:
        if not isinstance(station, RockStation):
            raise ValueError("Rock needs RockStation values.")
        if not isinstance(station.name, str) or not station.name.strip() or station.name in names:
            raise ValueError("Rock station names must be nonempty and unique.")
        names.add(station.name)
        _point(station.crest_mm, f"{station.name} crest_mm")
        _point(station.across, f"{station.name} across")
        if station.across == (0, 0):
            raise ValueError(f"{station.name}: across needs a nonzero direction.")
        if _integer(station.rise_mm, f"{station.name} rise_mm") <= 0:
            raise ValueError(f"{station.name}: write a positive rise_mm.")
        for label, width in zip(_SIDES, (station.face_mm, station.back_mm)):
            if _integer(width, f"{station.name} {label}_mm") < min_side:
                raise ValueError(f"{station.name}: {label}_mm must reach min_side_mm ({min_side}).")
    names.clear()
    for route in routes:
        if not isinstance(route, RouteExclusion):
            raise ValueError("Rock routes need RouteExclusion values.")
        if not isinstance(route.name, str) or not route.name.strip() or route.name in names:
            raise ValueError("Rock route names must be nonempty and unique.")
        names.add(route.name)
        if len(route.points_mm) < 2:
            raise ValueError(f"{route.name}: supply at least two route points.")
        for point in route.points_mm:
            _point(point, f"{route.name} route")
        if any(p == q for p, q in zip(route.points_mm, route.points_mm[1:])):
            raise ValueError(f"{route.name}: remove repeated adjacent route points.")
        _nonnegative(route.radius_mm, f"{route.name} radius_mm")
    for value in breaks:
        _integer(value, "layer_breaks_permille")
    if any(a >= b for a, b in zip((0, *breaks), (*breaks, 1000))):
        raise ValueError("Layer breaks must increase strictly between 0 and 1000 permille.")


def _fit_widths(
    stations: tuple[RockStation, ...],
    axes: tuple[_Across, ...],
    routes: tuple[_IndexedRoute, ...],
    minimum: int,
    diagnostics: list[RockDiagnostic],
) -> tuple[tuple[int, int], ...] | RockDiagnostic:
    widths = [(station.face_mm, station.back_mm) for station in stations]
    fitted = [list(pair) for pair in widths]
    for index, (left, right) in enumerate(zip(stations, stations[1:])):
        for side, side_name in enumerate(_SIDES):
            high = widths[index][side], widths[index + 1][side]
            polygon = _strip(stations, axes, index, side, *high)
            if not _orientation(polygon):
                return RockDiagnostic(
                    "invalid_footprint", f"{left.name} to {right.name}",
                    "Adjacent sections fold or collapse. Move the crest or change across.",
                    left.crest_mm,
                )
            blockers = tuple(route for route in routes if _route_hits(polygon, route))
            if not blockers:
                continue
            subject = f"{left.name} to {right.name} {side_name}"
            route_names = ", ".join(route.name for route in blockers)
            narrow = _strip(stations, axes, index, side, minimum, minimum)
            if any(_route_hits(narrow, route) for route in blockers):
                return RockDiagnostic(
                    "route_conflict", subject,
                    f"{route_names} meets the minimum rock strip. "
                    "Move the crest or route, or revise min_side_mm.",
                    left.crest_mm,
                )
            low, upper = 0, 1000
            best = minimum, minimum
            while upper - low > 1:
                fraction = (low + upper) // 2
                trial = tuple(minimum + (width - minimum) * fraction // 1000 for width in high)
                shape = _strip(stations, axes, index, side, *trial)
                if any(_route_hits(shape, route) for route in blockers):
                    upper = fraction
                else:
                    low, best = fraction, trial
            fitted[index][side] = min(fitted[index][side], best[0])
            fitted[index + 1][side] = min(fitted[index + 1][side], best[1])
            diagnostics.append(RockDiagnostic(
                "route_trimmed", subject,
                f"Reduced the candidate widths from {high} to {best} mm for {route_names}.",
                left.crest_mm,
            ))
    return tuple((face, back) for face, back in fitted)


def _validate_footprint(
    stations: tuple[RockStation, ...],
    axes: tuple[_Across, ...],
    widths: tuple[tuple[int, int], ...],
    routes: tuple[_IndexedRoute, ...],
) -> tuple[Point, ...] | RockDiagnostic:
    orientation = 0
    for index, (a, b) in enumerate(zip(widths, widths[1:])):
        left, right = stations[index:index + 2]
        for side in range(2):
            strip = _strip(stations, axes, index, side, a[side], b[side])
            turn = _orientation(strip)
            if not turn or (orientation and orientation != turn):
                return RockDiagnostic(
                    "invalid_footprint", f"{left.name} to {right.name}",
                    "Cross sections reverse or collapse. Move the crest or change across.",
                    left.crest_mm,
                )
            orientation = turn
            for route in routes:
                if _route_hits(strip, route):
                    return RockDiagnostic(
                        "route_conflict", f"{left.name} to {right.name} {_SIDES[side]}",
                        f"Fitted strip still meets {route.name}. Move the crest or route.",
                        left.crest_mm,
                    )
    face, back = tuple(
        tuple(_toe(station, axis, side, pair[side])
              for station, axis, pair in zip(stations, axes, widths))
        for side in range(2)
    )
    footprint = (*face, *reversed(back))
    edges = _edges(footprint)
    search = _SegmentIndex.build(edges)
    for index, (a, b) in enumerate(edges):
        # Exact intersection and the original pair order still decide which
        # edge is reported when more than one edge crosses.
        for other in sorted(search.candidates(_bounds((a, b)))):
            if other < index + 2 or (index == 0 and other == len(edges) - 1):
                continue
            if _intersects(a, b, *edges[other]):
                return RockDiagnostic(
                    "invalid_footprint", f"boundary edges {index} and {other}",
                    "Rock footprint touches or crosses itself. Move the crest or narrow the sections.",
                    a,
                )
    return footprint


def _section_points(
    station: RockStation, across: _Across, widths: tuple[int, int]
) -> tuple[tuple[Point, int], ...] | RockDiagnostic:
    face, back = (across.steps(width) for width in widths)
    if min(face, back) < 2:
        return RockDiagnostic(
            "invalid_footprint", station.name,
            "Section cannot resolve a shoulder. Widen it or use a simpler across direction.",
            station.crest_mm,
        )
    cross_steps = (-face, -(face // 2), 0, back // 2, back)
    return tuple(
        (across.point(station.crest_mm, step), round_ratio(step * across.length, _PRECISION))
        for step in cross_steps
    )


def _section(
    station: RockStation,
    points: tuple[tuple[Point, int], ...],
    heights: dict[Point, int | None],
    seed: int,
    dip: int,
    breaks: tuple[int, ...],
    embed: int,
) -> RockSection | RockDiagnostic:
    crest_ground = heights[station.crest_mm]
    assert crest_ground is not None
    crest_top = crest_ground + station.rise_mm
    jitter = blake2b(f"{seed}\0{station.name}".encode(), digest_size=2).digest()
    profile = (0, 330 + jitter[0] // 2, 1000, 550 + jitter[1] // 2, 0)
    columns = []
    for (xy, across_mm), fraction in zip(points, profile):
        ground = heights[xy]
        assert ground is not None
        if ground >= crest_top:
            return RockDiagnostic(
                "crest_buried", station.name,
                "Ground reaches the authored crest. Increase rise_mm or move the crest.",
                xy,
            )
        bottom = ground - embed
        top = ground + round_ratio((crest_top - ground) * fraction, 1000)
        tilt = round_ratio(across_mm * dip, 1000)
        interfaces = (
            min(top, max(bottom, crest_ground + round_ratio(station.rise_mm * level, 1000) + tilt))
            for level in breaks
        )
        columns.append(RockColumn(xy, ground, (bottom, *interfaces, top)))
    return RockSection(station.name, tuple(columns))


def _sample_triangle(columns: tuple[RockColumn, RockColumn, RockColumn]) -> ContactSample | None:
    a, b, c = (col.xy_mm for col in columns)
    xy = tuple(round_ratio(sum(axis), 3) for axis in zip(a, b, c))
    area = _cross(a, b, c)
    weights = _cross(b, c, xy), _cross(c, a, xy), _cross(a, b, xy)
    if not area or any(weight * area < 0 for weight in weights):
        return None
    bottom, top = (
        round_ratio(sum(col.layer_bounds_mm[index] * weight
                        for col, weight in zip(columns, weights)), area)
        for index in (0, -1)
    )
    return ContactSample(xy, ((bottom, top),))


def _strip_samples(left: RockSection, right: RockSection) -> tuple[ContactSample, ...]:
    samples = {
        col.xy_mm: ContactSample(col.xy_mm, ((col.layer_bounds_mm[0], col.layer_bounds_mm[-1]),))
        for col in (*left.columns, *right.columns)
    }
    for a, b, c, d in zip(left.columns, right.columns, left.columns[1:], right.columns[1:]):
        for triangle in ((a, b, d), (a, d, c)):
            probe = _sample_triangle(triangle)
            if probe is not None:
                samples.setdefault(probe.xy_mm, probe)
    return tuple(samples[xy] for xy in sorted(samples))


def plan_rock(
    stations: Sequence[RockStation],
    heights: HeightBatch,
    *,
    seed: int = 0,
    dip_permille: int = 0,
    layer_breaks_permille: tuple[int, ...] = (340, 670),
    routes: Iterable[RouteExclusion] = (),
    min_side_mm: int = 250,
    embed_mm: int = 100,
    gap_tolerance_mm: int = 25,
    burial_tolerance_mm: int = 25,
) -> RockPlan:
    """Fit a connected loft and return its grounded columns, or actionable failures."""
    stations, routes = tuple(stations), tuple(routes)
    for label, value in (
        ("seed", seed), ("dip_permille", dip_permille),
        ("min_side_mm", min_side_mm), ("embed_mm", embed_mm),
    ):
        _integer(value, label)
    _nonnegative(gap_tolerance_mm, "gap_tolerance_mm")
    _nonnegative(burial_tolerance_mm, "burial_tolerance_mm")
    _check_inputs(stations, routes, layer_breaks_permille, min_side_mm, embed_mm)
    indexed_routes = tuple(_IndexedRoute.from_route(route) for route in sorted(routes, key=lambda route: route.name))
    axes = tuple(_Across.along(station.across) for station in stations)
    diagnostics: list[RockDiagnostic] = []
    widths = _fit_widths(stations, axes, indexed_routes, min_side_mm, diagnostics)
    if isinstance(widths, RockDiagnostic):
        return _reject(widths, diagnostics, dip_permille=dip_permille)
    footprint = _validate_footprint(stations, axes, widths, indexed_routes)
    if isinstance(footprint, RockDiagnostic):
        return _reject(footprint, diagnostics, dip_permille=dip_permille)
    points = []
    for station, axis, pair in zip(stations, axes, widths):
        projected = _section_points(station, axis, pair)
        if isinstance(projected, RockDiagnostic):
            return _reject(projected, diagnostics, dip_permille=dip_permille)
        points.append(projected)
    ground = _read_heights(heights, (xy for section in points for xy, _ in section))
    sections = []
    for station, projected in zip(stations, points):
        for xy, _ in projected:
            if ground[xy] is None:
                return _reject(RockDiagnostic(
                    "missing_ground", station.name,
                    "Ground is unavailable. Supply heights covering this rock section.", xy,
                ), diagnostics, dip_permille=dip_permille)
        section = _section(station, projected, ground, seed, dip_permille, layer_breaks_permille, embed_mm)
        if isinstance(section, RockDiagnostic):
            return _reject(section, diagnostics, dip_permille=dip_permille)
        sections.append(section)

    def sampled_heights(probes: tuple[Point, ...]) -> tuple[int | None, ...]:
        ground.update(_read_heights(heights, (xy for xy in probes if xy not in ground)))
        return tuple(ground[xy] for xy in probes)

    zones = tuple(
        BearingZone(
            f"{index}: {left.name} to {right.name}", _strip_samples(left, right),
            max_gap_mm=gap_tolerance_mm, max_burial_mm=embed_mm + burial_tolerance_mm,
        )
        for index, (left, right) in enumerate(zip(sections, sections[1:]))
    )
    contact = audit_contact(sampled_heights, bearing=zones)
    if not contact.passed:
        failures = tuple(
            RockDiagnostic(failure.code, zone.name, failure.message, failure.xy_mm)
            for zone in contact.bearing
            for failure in zone.failures
        )
        return RockPlan((), (), contact, (*diagnostics, *failures), dip_permille)
    return RockPlan(tuple(sections), footprint, contact, tuple(diagnostics), dip_permille)
