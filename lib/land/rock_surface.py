"""Deterministic exterior relief for a fitted, layered rock plan."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import lru_cache
from hashlib import blake2b
from itertools import chain
from math import gcd, isqrt
from operator import attrgetter

from .contact import ContactProbe, HeightBatch, Point, _integer, _point, _read_heights
from .rock import RockDiagnostic, RockPlan, RockSection, _Across, _PRECISION, _cross, _point_near, round_ratio

Position = tuple[int, int, int]
SectionId = tuple[str, str]
_SCALE = 1000
_PARAM = 1_000_000
_MAX_SPAN_SAMPLES = 90_000
_CONTACT_RANGE_MM = 350
_EXPOSURE_RANGE_MM = 1050


@dataclass(frozen=True, slots=True)
class RockSurfaceOptions:
    mode: str = "hybrid"
    seed: int = 0
    sample_step_mm: int = 350
    seam_step_mm: int | None = None
    ledge_depth_mm: int = 320
    relief_depth_mm: int = 200
    bedding_blend_mm: int = 220
    ledge_length_mm: int = 2800
    joint_spacing_mm: int = 1900
    joint_width_mm: int = 420
    joint_depth_mm: int = 400
    gap_tolerance_mm: int = 25
    burial_tolerance_mm: int = 75
    bedding_continuity_permille: int = 0
    cross_profile: tuple[tuple[int, int], ...] | None = None
    cross_profile_sides: tuple[str, ...] = ("face", "back")


@dataclass(frozen=True, slots=True)
class RockSurfaceFace:
    indices: tuple[int, int, int]
    section_id: SectionId
    kind: str
    layer: int
    bedding: int
    fracture: int
    exposure: int
    ground_contact: int
    crevice: int


@dataclass(frozen=True, slots=True)
class RockSurfaceSection:
    id: SectionId
    origin_mm: Position
    face_indices: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class RockSurface:
    vertices: tuple[Position, ...]
    faces: tuple[RockSurfaceFace, ...]
    sections: tuple[RockSurfaceSection, ...]
    diagnostics: tuple[RockDiagnostic, ...]
    vertex_strata: tuple[int, ...] = ()

    @property
    def passed(self) -> bool:
        return bool(self.faces)


@dataclass(frozen=True, slots=True)
class _Column:
    xy: Point
    ground: int
    embed: int
    top: int
    beds: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class _Sample:
    column: _Column
    toe: bool
    cut: int
    bedding: int
    fracture: int
    crevice: int

    @property
    def top(self) -> int:
        return self.column.ground if self.toe else max(self.column.ground, self.column.top - self.cut)

    @property
    def bottom(self) -> int:
        return self.column.ground - self.column.embed


@dataclass(frozen=True, slots=True)
class _Ledge:
    centre: int
    radius: int
    offset: int
    tilt: int


@dataclass(frozen=True, slots=True)
class _Joint:
    centre: int
    tilt: int
    bow: int
    cross_centre: int
    cross_radius: int
    strength: int


_Profile = tuple[tuple[tuple[int, _Sample], ...], ...]


@dataclass(frozen=True, slots=True)
class _Span:
    id: SectionId
    origin: Position
    columns: tuple[tuple[_Column, ...], tuple[_Column, ...]]
    polygon: tuple[Point, ...]
    orientation: int
    length: int
    width: int
    ledges: tuple[tuple[_Ledge, ...], ...]
    joints: tuple[_Joint, ...]


@dataclass(frozen=True, slots=True)
class _CrossBand:
    start: int
    end: int
    crest: int
    knots: tuple[tuple[int, int], ...]

    def at(self, column: _Column, loc: int) -> _Column:
        run = _mix(self.start, self.end, loc, _PARAM)
        upper = bisect_left(self.knots, run, lo=1, key=lambda knot: knot[0])
        a, b = self.knots[upper - 1], self.knots[upper]
        rise = _mix(a[1], b[1], run - a[0], b[0] - a[0])
        return replace(column, top=_mix(column.ground, self.crest, rise, 1000))

    def breaks(self) -> tuple[int, ...]:
        return tuple(sorted(
            round_ratio((run - self.start) * _PARAM, self.end - self.start)
            for run, _ in self.knots if min(self.start, self.end) < run < max(self.start, self.end)
        ))


def _check_cross_profile(options: RockSurfaceOptions) -> None:
    sides = options.cross_profile_sides
    if (not isinstance(sides, tuple) or not sides or any(side not in ("face", "back") for side in sides)
            or len(set(sides)) != len(sides)):
        raise ValueError("cross_profile_sides: choose face, back, or both with no repeated sides.")
    points = options.cross_profile
    if points is None:
        return
    if not isinstance(points, tuple) or len(points) < 2:
        raise ValueError("cross_profile: supply a tuple of (run_permille, rise_permille) pairs.")
    for point in points:
        _point(point, "cross_profile point")
        if any(not 0 <= coordinate <= 1000 for coordinate in point):
            raise ValueError("cross_profile: run and rise must be integers from 0 to 1000.")
    if points[0] != (0, 0) or points[-1] != (1000, 1000):
        raise ValueError("cross_profile: start at (0, 0) and finish at (1000, 1000).")
    if any(a[0] >= b[0] or a[1] > b[1] for a, b in zip(points, points[1:])):
        raise ValueError("cross_profile: run must strictly increase and rise must not decrease.")


def _check_options(options: RockSurfaceOptions) -> None:
    if not isinstance(options, RockSurfaceOptions):
        raise ValueError("Rock surface options must be a RockSurfaceOptions value.")
    if options.mode not in ("continuous", "jointed", "hybrid"):
        raise ValueError("Rock surface mode must be continuous, jointed or hybrid.")
    for key in ("seed", "sample_step_mm", "ledge_depth_mm", "ledge_length_mm", "joint_spacing_mm",
                "joint_width_mm", "joint_depth_mm", "relief_depth_mm", "bedding_blend_mm",
                "gap_tolerance_mm", "burial_tolerance_mm"):
        value = _integer(getattr(options, key), key)
        minimum = 1 if key in ("sample_step_mm", "ledge_length_mm", "joint_spacing_mm", "joint_width_mm", "bedding_blend_mm") else 0
        if key != "seed" and value < minimum:
            raise ValueError(f"{key}: use a distance of at least {minimum} mm.")
    if options.seam_step_mm is not None and _integer(options.seam_step_mm, "seam_step_mm") < 1:
        raise ValueError("seam_step_mm: use a distance of at least 1 mm.")
    if not 0 <= _integer(options.bedding_continuity_permille, "bedding_continuity_permille") <= 1000:
        raise ValueError("bedding_continuity_permille: use an integer from 0 to 1000.")
    _check_cross_profile(options)
    if options.joint_width_mm > options.joint_spacing_mm:
        raise ValueError("joint_width_mm must be at most joint_spacing_mm.")


def _span_error(span: _Span, code: str, message: str, xy: Point | None = None) -> RockDiagnostic:
    return RockDiagnostic(code, f"{span.id[0]} to {span.id[1]}", message, xy or span.origin[:2])


def _mix(a: int, b: int, part: int, whole: int) -> int:
    return a + round_ratio((b - a) * part, whole)


def _length(a: Point, b: Point) -> int:
    return isqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def _across_distances(section: RockSection) -> tuple[int, ...]:
    toe, crest = section.columns[0].xy_mm, section.columns[2].xy_mm
    axis = _Across.along((crest[0] - toe[0], crest[1] - toe[1]))
    coordinate, primitive = (0, axis.x) if axis.x else (1, axis.y)
    return tuple(
        round_ratio((col.xy_mm[coordinate] - crest[coordinate]) // primitive * axis.length, _PRECISION)
        for col in section.columns
    )


def _read_section(section: RockSection, layer_count: int, dip_permille: int) -> tuple[_Column, ...]:
    if len(section.columns) != 5:
        raise ValueError(f"{section.name}: rock surface needs a five-column rock plan section.")
    for column in section.columns:
        _point(column.xy_mm, section.name)
        _integer(column.ground_mm, section.name)
        for z in column.layer_bounds_mm:
            _integer(z, section.name)
        if (len(column.layer_bounds_mm) != layer_count
                or any(a > b for a, b in zip(column.layer_bounds_mm, column.layer_bounds_mm[1:]))
                or not column.layer_bounds_mm[0] < column.ground_mm <= column.layer_bounds_mm[-1]):
            raise ValueError(f"{section.name}: supply an embedded rock plan with ordered, matching layer bounds.")
    a, *_, b = (c.xy_mm for c in section.columns)
    if a == b or any(_cross(a, b, c.xy_mm) for c in section.columns):
        raise ValueError(f"{section.name}: rock columns must follow one straight cross-section.")
    direction = (b[0] - a[0], b[1] - a[1])
    if any(sum(d * (v - u) for d, u, v in zip(direction, x.xy_mm, y.xy_mm)) <= 0
           for x, y in zip(section.columns, section.columns[1:])):
        raise ValueError(f"{section.name}: rock columns must increase from the face to the back.")
    distances = _across_distances(section)
    levels = section.columns[2].layer_bounds_mm[1:-1]
    return tuple(
        _Column(col.xy_mm, col.ground_mm, col.ground_mm - col.layer_bounds_mm[0], col.layer_bounds_mm[-1],
                tuple(level + round_ratio(distance * dip_permille, 1000) for level in levels))
        for col, distance in zip(section.columns, distances)
    )


@lru_cache(maxsize=4096)
def _numbers(seed: int, names: SectionId, kind: str, layer: int, ordinal: int) -> tuple[int, ...]:
    # Fixed-length digest parts and length-prefixed names remove key ambiguity.
    key = blake2b(digest_size=8, person=b"via-rock-surface")
    for part in (str(seed), *names, kind, str(layer), str(ordinal)):
        data = part.encode("utf-8")
        key.update(len(data).to_bytes(8, "little"))
        key.update(data)
    return tuple(key.digest())


def _runs(length: int, spacing: int) -> tuple[tuple[int, int], ...]:
    count = max(1, round_ratio(length, spacing))
    edges = [length * i // count for i in range(count + 1)]
    return tuple(zip(edges, edges[1:]))


def _features(id_: SectionId, length: int, count: int, options: RockSurfaceOptions
              ) -> tuple[tuple[tuple[_Ledge, ...], ...], tuple[_Joint, ...]]:
    ledges = []
    for layer in range(count):
        runs = []
        for index, (left, right) in enumerate(_runs(length, options.ledge_length_mm)):
            r0, r1, r2, r3, *_ = _numbers(options.seed, id_, "bed", layer, index)
            width = right - left
            runs.append(_Ledge(left + width * (325 + r0 * 350 // 255) // 1000,
                               width * (285 + r1 * 170 // 255) // 1000,
                               (r2 - 128) * options.ledge_depth_mm // 510,
                               (r3 - 128) * options.ledge_depth_mm // 255))
        ledges.append(tuple(runs))
    joints = []
    if options.mode != "continuous" and options.joint_depth_mm:
        for index, (left, right) in enumerate(_runs(length, options.joint_spacing_mm)):
            r0, r1, r2, r3, r4, r5, r6, r7 = _numbers(options.seed, id_, "joint", 0, index)
            if r6 < 44 or length * 256 < options.joint_spacing_mm * r7:
                continue
            joints.append(_Joint(left + (right - left) * (330 + r0 * 340 // 255) // 1000,
                                 (r1 - 128) * options.joint_width_mm // 100,
                                 (r5 - 128) * options.joint_width_mm // 260,
                                 (r2 - 128) * 8, 1050 + r3 * 4, 550 + r4 * 450 // 255))
    return tuple(ledges), tuple(joints)


def _columns_at(left: _Column, right: _Column, t: int, n: int, xy: Point | None = None) -> _Column:
    if t == 0:
        return left
    if t == n:
        return right
    return _Column(
        xy if xy is not None else tuple(_mix(a, b, t, n) for a, b in zip(left.xy, right.xy)),
        _mix(left.ground, right.ground, t, n), _mix(left.embed, right.embed, t, n),
        _mix(left.top, right.top, t, n), tuple(_mix(a, b, t, n) for a, b in zip(left.beds, right.beds)),
    )


def _inside(xy: Point, span: _Span) -> bool:
    return all(_cross(a, b, xy) * span.orientation >= 0
               for a, b in zip(span.polygon, (*span.polygon[1:], span.polygon[0])))


def _inset(xy: Point, span: _Span) -> Point:
    if _inside(xy, span):
        return xy
    x, y = xy
    candidates = ((x + dx, y + dy) for dx, dy in ((-1, 0), (0, -1), (0, 1), (1, 0),
                                                (-1, -1), (-1, 1), (1, -1), (1, 1)))
    return next((point for point in candidates if _inside(point, span)), xy)


def _fade(distance: int, radius: int) -> int:
    return max(0, 1000 - abs(distance) * 1000 // max(1, radius))


def _ledge_at(runs: tuple[_Ledge, ...], along: int, lateral: int) -> tuple[int, int]:
    if not runs:
        return 0, 0
    near = bisect_left(runs, along, key=attrgetter("centre"))
    active = runs[max(0, near - 1):near + 1]
    best, offset = max(
        ((_fade(along - run.centre, run.radius),
          run.offset + (lateral * run.tilt * (along - run.centre)) // (2000 * max(1, run.radius)))
         for run in active), default=(0, 0),
    )
    return min(1000, best * 2), offset if best else 0


def _joint_at(span: _Span, along: int, lateral: int, options: RockSurfaceOptions) -> int:
    reach = options.joint_width_mm * 3
    lo = bisect_left(span.joints, along - reach, key=attrgetter("centre"))
    hi = bisect_left(span.joints, along + reach, lo, key=attrgetter("centre"))
    return max((
        _fade(along - joint.centre - joint.tilt * lateral // 2000
              - joint.bow * lateral * lateral // 4_000_000, options.joint_width_mm // 2)
        * min(1000, _fade(lateral - joint.cross_centre, joint.cross_radius) * 2)
        * joint.strength // 1_000_000
        for joint in span.joints[lo:hi]
    ), default=0)


def _relief_at(span: _Span, along: int, lateral: int, options: RockSurfaceOptions) -> int:
    if not options.relief_depth_mm:
        return 0
    across = lateral * span.width // 4000
    x, dx = divmod(along + across // 2, 1150)
    y, dy = divmod(across - along // 3, 780)
    a, b, c, d = (_numbers(options.seed, span.id, "relief", i, j)[0]
                  for i, j in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)))
    amplitude = _mix(_mix(a, b, dx, 1150), _mix(c, d, dx, 1150), dy, 780)
    return options.relief_depth_mm * amplitude // 255


def _through_beds(span: _Span, along: int, options: RockSurfaceOptions) -> tuple[tuple[int, int], ...]:
    if not options.bedding_continuity_permille or not options.ledge_depth_mm or options.mode == "jointed":
        return ()
    beds = []
    for layer in range(len(span.ledges)):
        # Both incident spans read the same value from a named station. Only
        # the interpolation between stations varies from span to span.
        left, right = (_numbers(options.seed, (name, name), "bedding", layer, 0) for name in span.id)
        strength = _mix(left[0], right[0], along, span.length)
        offset = _mix(left[1], right[1], along, span.length)
        beds.append((options.bedding_continuity_permille * (680 + strength * 320 // 255) // 1000,
                     (offset - 128) * options.ledge_depth_mm // 510))
    return tuple(beds)


def _bedding_cut(signal: int, depth: int, activation: int, offset: int) -> int:
    lip = signal - offset
    return max(0, min(lip, depth * 2 - lip)) * activation // 1000


def _seam_support(span: _Span, along: int, anchors: tuple[_Column, ...], beds: tuple[tuple[int, int], ...],
                  options: RockSurfaceOptions) -> tuple[int, int]:
    """Project a lip onto the shoulder when its seam cannot resolve it."""
    depth = options.ledge_depth_mm
    blend = max(1, min(650, options.ledge_length_mm // 3))
    left = _fade(along, blend) * (span.length - along) // span.length
    right = _fade(span.length - along, blend) * along // span.length
    support = []
    for index in (1, 3):
        projected = 0
        for weight, columns in zip((left, right), span.columns):
            if not weight:
                continue
            for neighbour in (index - 1, index + 1):
                a, b = columns[index].xy, columns[neighbour].xy
                primitive = _length(a, b) // gcd(b[0] - a[0], b[1] - a[1])
                if primitive < max(100, depth // 2):
                    continue
                row_a, row_b = anchors[index], anchors[neighbour]
                for z_a, z_b, (strength, offset) in zip(row_a.beds, row_b.beds, beds):
                    a_signal, b_signal = row_a.top - z_a, row_b.top - z_b
                    peak = depth + offset
                    if min(a_signal, b_signal) < peak < max(a_signal, b_signal):
                        proximity = 650 - 400 * abs(a_signal - peak) // abs(a_signal - b_signal)
                        projected = max(projected, depth * strength * weight * proximity // 1_000_000_000)
        support.append(projected)
    return support[0], support[1]


def _sample(column: _Column, toe: bool, along: int, lateral: int, span: _Span,
            options: RockSurfaceOptions, ledge: tuple[tuple[int, int], ...],
            through: tuple[tuple[int, int], ...], support: tuple[int, int]) -> _Sample:
    depth = options.ledge_depth_mm
    edge = min(1000, min(along, span.length - along) * 1000 // max(1, options.sample_step_mm))
    fracture = _joint_at(span, along, lateral, options) * edge // 1000
    bedding = ledge_cut = 0
    for bed, (activation, offset) in zip(column.beds, ledge):
        signal = column.top - bed
        near = _fade(signal, max(95, depth // 2))
        bedding = max(bedding, near * (450 + activation * 550 // 1000) // 1000)
        ledge_cut = max(ledge_cut, _bedding_cut(signal, depth, activation, offset))
    if options.mode == "jointed":
        ledge_cut = 0
    ledge_cut = ledge_cut * edge // 1000
    if through and lateral and not toe:
        continuation = max(
            _bedding_cut(column.top - bed, depth, strength, offset)
            for bed, (strength, offset) in zip(column.beds, through)
        )
        projected = max(support[0] * _fade(lateral + 1000, 600),
                        support[1] * _fade(lateral - 1000, 600)) // 1000
        ledge_cut = max(ledge_cut, continuation, projected)
    relief = _relief_at(span, along, lateral, options) * edge // 1000
    cut = ledge_cut + relief + options.joint_depth_mm * fracture // 1000
    # Leave most of the very thin toe material attached to the ground at its
    # source thickness. Larger cuts are free to define the upper faces.
    cut = min(cut, max(0, column.top - column.ground) * 4 // 5)
    crevice = min(1000, fracture + ledge_cut * 650 // max(1, depth))
    return _Sample(column, toe, cut, bedding, fracture, crevice)


def _along_samples(span: _Span, options: RockSurfaceOptions) -> tuple[int, ...]:
    count = max(2, (span.length + options.sample_step_mm - 1) // options.sample_step_mm)
    candidates = {span.length * i // count for i in range(1, count)}
    preferred = set()
    for joint in span.joints:
        half = options.joint_width_mm // 2
        preferred.update((joint.centre, joint.centre - half, joint.centre + half))
    if options.mode != "jointed":
        for runs in span.ledges:
            for ledge in runs:
                preferred.update((ledge.centre, ledge.centre - ledge.radius, ledge.centre + ledge.radius))
    stride = max(1, min(145, options.sample_step_mm // 3))
    picked = {0, span.length}
    occupied = {0: [0], span.length // stride: [span.length]}
    for along in (*sorted(preferred), *sorted(candidates - preferred)):
        cell = along // stride
        if 0 < along < span.length and all(
            abs(along - other) >= stride
            for neighbour in (cell - 1, cell, cell + 1) for other in occupied.get(neighbour, ())
        ):
            picked.add(along)
            occupied.setdefault(cell, []).append(along)
    return tuple(sorted(picked))


def _bed_positions(a: _Column, b: _Column, ledge: tuple[tuple[int, int], ...], depth: int) -> set[int]:
    positions = set()
    for ba, bb, (active, offset) in zip(a.beds, b.beds, ledge):
        if not active:
            continue
        start, end = a.top - ba, b.top - bb
        for signal in (0, offset + depth // 2, offset + depth * 3 // 2):
            if min(start, end) < signal < max(start, end):
                positions.add(round_ratio((signal - start) * _PARAM, end - start))
    return positions


def _cross_bands(anchors: tuple[_Column, ...], options: RockSurfaceOptions) -> tuple[_CrossBand | None, ...]:
    if options.cross_profile is None:
        return (None,) * 4
    lengths = [_length(a.xy, b.xy) for a, b in zip(anchors, anchors[1:])]
    crest = anchors[2].top
    knots = tuple((run * (_PARAM // 1000), rise) for run, rise in options.cross_profile)
    face_run = round_ratio(lengths[0] * _PARAM, lengths[0] + lengths[1])
    back_run = round_ratio(lengths[3] * _PARAM, lengths[2] + lengths[3])
    positions = (0, face_run, _PARAM, back_run, 0)
    return tuple(_CrossBand(positions[i], positions[i + 1], crest, knots)
                 if ("face" if i < 2 else "back") in options.cross_profile_sides else None
                 for i in range(4))


def _profile_column(a: _Column, b: _Column, loc: int, band: _CrossBand | None,
                    xy: Point | None = None) -> _Column:
    col = _columns_at(a, b, loc, _PARAM, xy)
    return col if band is None else band.at(col, loc)


def _profile_bed_positions(a: _Column, b: _Column, band: _CrossBand | None,
                           ledge: tuple[tuple[int, int], ...], depth: int) -> set[int]:
    if band is None or not ledge:
        return _bed_positions(a, b, ledge, depth)
    parts = [(loc, _profile_column(a, b, loc, band)) for loc in (0, *band.breaks(), _PARAM)]
    return {_mix(start, end, loc, _PARAM)
            for (start, x), (end, y) in zip(parts, parts[1:])
            for loc in _bed_positions(x, y, ledge, depth)}


def _across_samples(a: _Column, b: _Column, at_seam: bool, ledge: tuple[tuple[int, int], ...],
                    through: tuple[tuple[int, int], ...], band: _CrossBand | None,
                    options: RockSurfaceOptions) -> tuple[tuple[int, Point | None], ...]:
    length = _length(a.xy, b.xy)
    step = options.seam_step_mm if at_seam and options.seam_step_mm is not None else options.sample_step_mm
    count = max(1, (length + step - 1) // step)
    depth = options.ledge_depth_mm
    candidates = _profile_bed_positions(a, b, band, through, depth)
    breaks = set(band.breaks()) if band is not None else set()
    if at_seam:
        dx, dy = (v - u for u, v in zip(a.xy, b.xy))
        steps = gcd(dx, dy)
        count = min(count, steps)
        ordinary = {steps * i // count for i in range(count + 1)}
        spacing = min(100, max(1, step // 3)) * steps
        measures = sorted({round_ratio(loc * steps, _PARAM) for loc in breaks})
        members = ordinary
        if measures:
            members = {0, steps}
            for member in measures:
                if all(abs(member - other) * length >= spacing for other in members):
                    members.add(member)
            for member in sorted(ordinary):
                if all(abs(member - other) * length >= spacing for other in members):
                    members.add(member)
        for candidate in sorted(candidates):
            member = round_ratio(candidate * steps, _PARAM)
            if all(abs(member - other) * length >= spacing for other in members):
                members.add(member)
        return tuple((_PARAM * member // steps,
                      (a.xy[0] + dx * member // steps, a.xy[1] + dy * member // steps))
                     for member in sorted(members))
    base = {_PARAM * i // count for i in range(1, count)}
    if depth and options.mode != "jointed":
        candidates.update(_profile_bed_positions(a, b, band, ledge, depth))
    min_edge = max(65, min(130, options.sample_step_mm // 3))
    stride = min(_PARAM // 4, max(1, min_edge * _PARAM // max(1, length)))
    picked = {0: 0, _PARAM // stride: _PARAM}
    for loc in (*sorted(breaks), *sorted(candidates - breaks), *sorted(base - candidates - breaks)):
        cell = loc // stride
        if all(abs(loc - picked[n]) >= stride for n in (cell - 1, cell, cell + 1) if n in picked):
            picked[cell] = loc
    return tuple((loc, None) for loc in sorted(picked.values()))


def _row(span: _Span, along: int, options: RockSurfaceOptions) -> _Profile:
    anchors = tuple(_columns_at(a, b, along, span.length) for a, b in zip(*span.columns))
    at_seam = along in (0, span.length)
    through = _through_beds(span, along, options)
    profile = _cross_bands(anchors, options)
    support = (0, 0)
    if through:
        shaped_anchors = tuple(profile[i].at(c, 0) if profile[i] is not None else c
                               for i, c in enumerate(anchors[:-1])) + anchors[-1:]
        support = _seam_support(span, along, shaped_anchors, through, options)
    bands = []
    for index, (a, b) in enumerate(zip(anchors, anchors[1:])):
        # Lateral is continuous across the original toe-to-crest guide rails.
        lateral = (index - 2) * _SCALE
        middle = tuple(_ledge_at(runs, along, lateral + 500) for runs in span.ledges)
        samples = []
        band = profile[index]
        for loc, xy in _across_samples(a, b, at_seam, middle, through, band, options):
            point = _profile_column(a, b, loc, band, xy)
            if xy is not None:
                point = replace(point, xy=xy)
            elif not at_seam:
                point = replace(point, xy=_inset(point.xy, span))
            relative = lateral + _SCALE * loc // _PARAM
            ledge = tuple(_ledge_at(runs, along, relative) for runs in span.ledges)
            samples.append((loc, _sample(point, abs(relative) == 2000, along, relative, span, options, ledge, through, support)))
        bands.append(tuple(samples))
    return tuple(bands)


def _zip_rows(a: tuple[tuple[int, _Sample], ...], b: tuple[tuple[int, _Sample], ...]
              ) -> tuple[tuple[_Sample, _Sample, _Sample], ...]:
    i = j = 0
    triangles = []
    while i < len(a) - 1 or j < len(b) - 1:
        left, right = a[i][1], b[j][1]
        if j == len(b) - 1 or (i < len(a) - 1 and a[i + 1][0] <= b[j + 1][0]):
            i += 1
            triangles.append((left, right, a[i][1]))
        else:
            j += 1
            triangles.append((left, right, b[j][1]))
    return tuple(triangles)


@dataclass(slots=True)
class _Layout:
    span: _Span
    triangles: list[tuple[_Sample, _Sample, _Sample]]
    sides: list[tuple[_Sample, _Sample]]


def _layout(span: _Span, options: RockSurfaceOptions, start: bool, end: bool) -> _Layout | RockDiagnostic:
    along = _along_samples(span, options)
    rows = tuple(_row(span, x, options) for x in along)
    triangles = []
    sides = []
    for a, b in zip(rows, rows[1:]):
        sides.extend(((a[0][0][1], b[0][0][1]), (b[-1][-1][1], a[-1][-1][1])))
        for x, y in zip(a, b):
            triangles.extend(_zip_rows(x, y))
    if start:
        sides.extend((q[1], p[1]) for band in rows[0] for p, q in zip(band, band[1:]))
    if end:
        sides.extend((p[1], q[1]) for band in rows[-1] for p, q in zip(band, band[1:]))
    for a, b, c in triangles:
        points = a.column.xy, b.column.xy, c.column.xy
        if _cross(*points) * span.orientation <= 0 or not all(_inside(xy, span) for xy in points):
            return _span_error(span, "surface_topology",
                               "Rounded surface samples fold or leave the strip. Widen or separate the stations, "
                               "or increase sample_step_mm.", a.column.xy)
    if span.orientation < 0:
        triangles = [(a, c, b) for a, b, c in triangles]
        sides = [(b, a) for a, b in sides]
    return _Layout(span, triangles, sides)


def _terrain(
    layouts: dict[int, _Layout],
    probes: dict[int, tuple[ContactProbe, ...]],
    heights: HeightBatch | None,
) -> tuple[dict[Point, int | None], RockDiagnostic | None]:
    if heights is None:
        return {}, None
    sample_points = (p.column.xy for layout in layouts.values() for face in layout.triangles for p in face)
    contact_points = (p.xy_mm for zone in probes.values() for p in zone)
    ground = _read_heights(heights, chain(sample_points, contact_points))
    for index, layout in layouts.items():
        expected = [(column.xy, column.ground) for side in layout.span.columns for column in side]
        expected.extend((probe.xy_mm, probe.ground_mm) for probe in probes.get(index, ()))
        for xy, height in expected:
            if ground[xy] is None:
                return ground, _span_error(layout.span, "missing_ground", "Supply terrain at this contact probe.", xy)
            if ground[xy] != height:
                return ground, _span_error(layout.span, "ground_changed", "Rebuild the rock plan using this terrain.", xy)
        for face in layout.triangles:
            for p in face:
                if ground[p.column.xy] is None:
                    return ground, _span_error(
                        layout.span, "missing_ground", "Supply terrain at this surface sample.", p.column.xy,
                    )
    return ground, None


def _over_ground(sample: _Sample, heights: dict[Point, int | None]) -> _Sample:
    ground = heights.get(sample.column.xy)
    return sample if ground is None else replace(sample, column=replace(sample.column, ground=ground))


def _audit(layout: _Layout, probes: tuple[ContactProbe, ...], options: RockSurfaceOptions
           ) -> RockDiagnostic | None:
    for probe in probes:
        point, ground = probe.xy_mm, probe.ground_mm
        if ground is None:
            return _span_error(layout.span, "missing_ground", "Supply terrain at this contact probe.", point)
        for face in layout.triangles:
            a, b, c = (p.column.xy for p in face)
            weights = (_cross(b, c, point), _cross(c, a, point), _cross(a, b, point))
            if min(weights) < 0:
                continue
            area = sum(weights)
            embed = round_ratio(sum(p.column.embed * weight for p, weight in zip(face, weights)), area)
            gap = sum((p.bottom - ground) * weight for p, weight in zip(face, weights))
            gap = round_ratio(gap, area)
            if gap > options.gap_tolerance_mm:
                return _span_error(layout.span, "surface_gap", f"Shell underside is {gap} mm above ground. "
                                   "Add stations, decrease sample_step_mm or revise terrain tolerances.", point)
            if -gap > embed + options.burial_tolerance_mm:
                return _span_error(layout.span, "surface_burial", f"Shell underside is {-gap} mm below ground. "
                                   "Add stations, decrease sample_step_mm or revise terrain tolerances.", point)
            break
        else:
            # The rounded exterior can sit slightly inside a non-lattice plan
            # edge. Only accept this on the actual exterior, within two mm.
            if not any(_point_near(point, a.column.xy, b.column.xy, 2) for a, b in layout.sides):
                return _span_error(layout.span, "surface_topology", "The fitted shell misses a contact probe.", point)
    return None


def _face(indices: tuple[int, int, int], values: tuple[tuple[_Sample, int], ...],
          section_id: SectionId, kind: str) -> RockSurfaceFace:
    count = len(values)
    layer = sum(sum(z - p.column.beds[i] for p, z in values) > 0 for i in range(len(values[0][0].column.beds)))
    above = sum(z - p.column.ground for p, z in values) // count
    bedding = sum(p.bedding for p, _ in values) // count if kind == "top" else 0
    fracture = sum(p.fracture for p, _ in values) // count if kind == "top" else 0
    crevice = sum(p.crevice for p, _ in values) // count if kind == "top" else 0
    exposure = max(0, min(1000, 1000 * above // _EXPOSURE_RANGE_MM))
    contact = max(0, min(1000, 1000 - 1000 * above // _CONTACT_RANGE_MM))
    return RockSurfaceFace(indices, section_id, kind, layer, bedding, fracture, exposure, contact, crevice)


def _mesh(layouts: Iterable[_Layout], options: RockSurfaceOptions, diagnostics: tuple[RockDiagnostic, ...]) -> RockSurface:
    vertices = []
    positions = {}
    vertex_strata = []
    faces = []
    sections = []

    def add(values: tuple[tuple[_Sample, int], ...], section_id: SectionId, kind: str) -> None:
        indices = []
        for point, z in values:
            position = (*point.column.xy, z)
            if position not in positions:
                positions[position] = len(vertices)
                vertices.append(position)
                blend = options.bedding_blend_mm
                vertex_strata.append(sum(
                    max(0, min(1000, (z - bed + blend // 2) * 1000 // blend))
                    for bed in point.column.beds
                ))
            indices.append(positions[position])
        faces.append(_face(tuple(indices), values, section_id, kind))

    for layout in layouts:
        start = len(faces)
        for a, b, c in layout.triangles:
            add(((a, a.top), (b, b.top), (c, c.top)), layout.span.id, "top")
            add(((a, a.bottom), (c, c.bottom), (b, b.bottom)), layout.span.id, "bottom")
        for a, b in layout.sides:
            add(((b, b.top), (a, a.top), (a, a.bottom)), layout.span.id, "side")
            add(((b, b.top), (a, a.bottom), (b, b.bottom)), layout.span.id, "side")
        sections.append(RockSurfaceSection(layout.span.id, layout.span.origin, tuple(range(start, len(faces)))))
    return RockSurface(tuple(vertices), tuple(faces), tuple(sections), diagnostics, tuple(vertex_strata))


def build_rock_surface(plan: RockPlan, *, options: RockSurfaceOptions = RockSurfaceOptions(),
                       heights: HeightBatch | None = None,
                       section_ids: Iterable[SectionId] | None = None) -> RockSurface:
    """Build a closed, terrain-fitted exterior with local relief and face measurements."""
    _check_options(options)
    if heights is not None and not callable(heights):
        raise ValueError("Rock surface heights must be a callable ground batch.")
    if not isinstance(plan, RockPlan):
        raise ValueError("Rock surface needs a RockPlan value.")
    if not plan.passed or (plan.contact is not None and not plan.contact.passed):
        return RockSurface((), (), (), plan.diagnostics)
    if len(plan.sections) < 2:
        raise ValueError("Rock surface needs at least two named plan sections.")
    names = tuple(section.name for section in plan.sections)
    if any(not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names):
        raise ValueError("Rock surface station names must be nonempty and unique.")
    if not plan.sections[0].columns or len(plan.sections[0].columns[0].layer_bounds_mm) < 2:
        raise ValueError("Rock surface needs a rock plan with at least one layer.")
    available_ids = tuple(zip(names, names[1:]))
    available = set(available_ids)
    chosen = available
    if section_ids is not None:
        chosen = set()
        for section_id in section_ids:
            if (not isinstance(section_id, tuple) or len(section_id) != 2
                    or not all(isinstance(name, str) for name in section_id)):
                raise ValueError("Select rock spans by (left station name, right station name) pairs.")
            if section_id not in available:
                raise ValueError(f"Unknown rock surface section {section_id}.")
            if section_id in chosen:
                raise ValueError(f"Rock surface section {section_id} was selected twice.")
            chosen.add(section_id)
        if not chosen:
            raise ValueError("Select at least one rock surface section.")
    layer_count = len(plan.sections[0].columns[0].layer_bounds_mm)
    dip_permille = _integer(plan.dip_permille, "rock plan dip_permille")
    span_indices = [i for i, section_id in enumerate(available_ids) if section_id in chosen]
    station_indices = sorted({j for i in span_indices for j in (i, i + 1)})
    columns = {i: _read_section(plan.sections[i], layer_count, dip_permille) for i in station_indices}
    layouts = {}

    def reject(diagnostic: RockDiagnostic) -> RockSurface:
        return RockSurface((), (), (), (*plan.diagnostics, diagnostic))

    for i in span_indices:
        a, b = columns[i], columns[i + 1]
        id_ = available_ids[i]
        polygon = (a[0].xy, b[0].xy, b[-1].xy, a[-1].xy)
        area = _cross(*polygon[:3])
        length = _length(a[2].xy, b[2].xy)
        origin = (*a[2].xy, a[2].top)
        orientation = 1 if area > 0 else -1
        width = max(sum(_length(p.xy, q.xy) for p, q in zip(side, side[1:])) for side in (a, b))
        span = _Span(id_, origin, (a, b), polygon, orientation, length, width, (), ())
        if not length or any(_cross(polygon[j - 2], polygon[j - 1], p) * orientation <= 0
                             for j, p in enumerate(polygon)):
            return reject(_span_error(span, "surface_topology", "The surface needs a convex fitted strip. "
                                      "Move the crest stations or adjust their cross directions."))
        row_cost = max(2, length // options.sample_step_mm)
        row_cost += 3 * (max(1, length // options.joint_spacing_mm)
                         + (layer_count - 2) * max(1, length // options.ledge_length_mm))
        bed_cost = 3 * (layer_count - 2)
        across_cost = width // options.sample_step_mm + 4 + bed_cost
        seam_cost = 2 * (width // (options.seam_step_mm or options.sample_step_mm) + 4)
        if options.bedding_continuity_permille and options.mode != "jointed":
            across_cost += bed_cost
            seam_cost += 2 * bed_cost
        if options.cross_profile is not None:
            authored_cost = 2 * (len(options.cross_profile) - 2)
            across_cost += authored_cost
            seam_cost += 2 * authored_cost
        if row_cost * across_cost + seam_cost > _MAX_SPAN_SAMPLES:
            return reject(_span_error(span, "surface_resolution", "Surface span needs too many samples. "
                                      "Increase the sample spacing or add design stations."))
        ledges, joints = _features(id_, length, layer_count - 2, options)
        span = replace(span, ledges=ledges, joints=joints)
        layout = _layout(span, options, i == 0, i == len(available_ids) - 1)
        if isinstance(layout, RockDiagnostic):
            return reject(layout)
        layouts[i] = layout
    probes = {}
    if plan.contact is not None:
        probes = {i: plan.contact.bearing[i].samples for i in layouts if i < len(plan.contact.bearing)}
    ground, failure = _terrain(layouts, probes, heights)
    if failure is not None:
        return reject(failure)
    if ground:
        fitted = {p: _over_ground(p, ground) for layout in layouts.values() for face in layout.triangles for p in face}
        for i, layout in layouts.items():
            layout.triangles = [tuple(fitted[p] for p in face) for face in layout.triangles]
            layout.sides = [(fitted[a], fitted[b]) for a, b in layout.sides]
            failure = _audit(layout, probes.get(i, ()), options)
            if failure is not None:
                return reject(failure)
    return _mesh(layouts.values(), options, plan.diagnostics)
