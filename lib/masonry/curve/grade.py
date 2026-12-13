"""Offline terrain sections and level masonry courses on a measured grade."""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from decimal import Decimal, localcontext
from itertools import accumulate, groupby, pairwise
from statistics import median

from .planner import (
    _CONTEXT,
    _MAX_COURSES,
    _NEAR_SECTION_TICKS,
    _TICKS,
    ArcPath,
    CoursePiece,
    CuttableStock,
    PolylinePath,
    Section,
    _build_sections,
    _ceil,
    _closed_shift,
    _even_lengths,
    _input_ticks,
    _number,
    _offset_ticks,
    _open_odd,
    _path_frame,
    _pieces,
    _reservations,
    _section_pair_valid,
    _spans,
    _step_ticks,
    _stock_ticks,
)


@dataclass(frozen=True)
class TerrainSample:
    section: Section
    raw_mm: tuple[float, ...]
    macro_mm: tuple[float, ...]

    @property
    def low_mm(self) -> float:
        return min(self.raw_mm)

    @property
    def high_mm(self) -> float:
        return max(self.raw_mm)

    @property
    def macro_low_mm(self) -> float:
        return min(self.macro_mm)

    @property
    def macro_high_mm(self) -> float:
        return max(self.macro_mm)


@dataclass(frozen=True)
class TerrainProfile:
    path: ArcPath | PolylinePath
    offsets_mm: tuple[float, ...]
    length_mm: float
    samples: tuple[TerrainSample, ...]


@dataclass(frozen=True)
class GradeDiagnostic:
    code: str
    station_mm: float
    message: str


@dataclass(frozen=True)
class GradePiece:
    piece: CoursePiece
    bottom_mm: tuple[float, ...]
    top_mm: tuple[float, ...]
    foundation: bool = False


@dataclass(frozen=True)
class GradePlan:
    length_mm: float
    courses: tuple[tuple[GradePiece, ...], ...]
    coping: tuple[GradePiece, ...]
    diagnostics: tuple[GradeDiagnostic, ...]


def _width_ticks(section_offsets_mm):
    return tuple(sorted(set(_offset_ticks(section_offsets_mm)) | {0}))


def _clamp(value, low, high):
    return max(low, min(high, value))


def _filtered(rows, relief, closed):
    filtered = []
    count = len(rows)
    for i, current in enumerate(rows):
        if not closed and i in (0, count - 1):
            filtered.append(current)
            continue
        before, after = rows[i - 1], rows[(i + 1) % count]
        filtered.append(
            tuple(
                value + _clamp(median((a, value, b)) - value, -relief, relief)
                for a, value, b in zip(before, current, after)
            )
        )
    return filtered


def sample_terrain(
    path: ArcPath | PolylinePath,
    *,
    section_offsets_mm,
    sample_heights_mm,
    max_section_step_mm: float = 250,
    micro_relief_mm: float = 0,
    max_grade: float | None = None,
) -> TerrainProfile:
    """Sample the full measured cross section through one offline batch query."""
    with localcontext(_CONTEXT):
        offsets = _width_ticks(section_offsets_mm)
        frame = _path_frame(path, offsets)
        step = _step_ticks(max_section_step_mm)
        relief = _input_ticks(micro_relief_mm, "micro_relief_mm")
        grade = _number(max_grade, "max_grade") if max_grade is not None else None
        if relief < 0 or (grade is not None and grade <= 0):
            raise ValueError(
                "micro_relief_mm must be nonnegative and max_grade must be positive"
            )
        grid, sections = _build_sections(frame, offsets, step, (), ())
        active = grid[:-1] if frame.closed else grid
        points = tuple(
            point for station in active for point in sections[station].points_mm
        )
        try:
            heights = tuple(sample_heights_mm(points))
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"terrain batch query for {len(points)} points failed: {exc}"
            ) from exc
        if len(heights) != len(points):
            raise ValueError(
                f"terrain batch returned {len(heights)} heights for {len(points)} points"
            )
        width = len(offsets)
        raw = [
            tuple(
                _input_ticks(
                    value,
                    f"terrain at station {station / _TICKS:g} mm, offset {offset / _TICKS:g} mm",
                )
                for offset, value in zip(offsets, heights[i * width : (i + 1) * width])
            )
            for i, station in enumerate(active)
        ]
        macro = _filtered(raw, relief, frame.closed)
        if frame.closed:
            raw.append(raw[0])
            macro.append(macro[0])
        if grade is not None:
            for (a, b), (first, second) in zip(pairwise(grid), pairwise(macro)):
                for offset, lo, hi, p, q in zip(
                    offsets, first, second, sections[a].points_mm, sections[b].points_mm
                ):
                    dx = _input_ticks(q[0], "section x") - _input_ticks(
                        p[0], "section x"
                    )
                    dy = _input_ticks(q[1], "section y") - _input_ticks(
                        p[1], "section y"
                    )
                    if (hi - lo) ** 2 > grade**2 * (dx * dx + dy * dy):
                        raise ValueError(
                            f"abrupt terrain grade at station {a / _TICKS:g}–{b / _TICKS:g} mm, "
                            f"offset {offset / _TICKS:g} mm; split the path or verify max_grade"
                        )
        samples = tuple(
            TerrainSample(
                sections[s], tuple(h / _TICKS for h in r), tuple(h / _TICKS for h in m)
            )
            for s, r, m in zip(grid, raw, macro)
        )
        return TerrainProfile(
            path, tuple(s / _TICKS for s in offsets), frame.length / _TICKS, samples
        )


def _interpolate(grid, values, station):
    i = bisect_left(grid, station)
    if grid[i] == station:
        return values[i]
    a, b = grid[i - 1], grid[i]
    lo, hi = values[i - 1], values[i]
    return lo + round(Decimal((hi - lo) * (station - a)) / (b - a))


class _Grades:
    def __init__(
        self, profile, path, frame, offsets, controls, wall, crest_min, crest_max
    ):
        if (
            not isinstance(profile, TerrainProfile)
            or profile.path != path
            or profile.length_mm != frame.length / _TICKS
            or profile.offsets_mm != tuple(o / _TICKS for o in offsets)
        ):
            raise ValueError(
                "sample terrain on the same path and section offsets before planning grade"
            )
        self.length = frame.length
        self.closed = frame.closed
        self.grid = tuple(
            _input_ticks(s.section.station_mm, "profile station")
            for s in profile.samples
        )
        if (
            not self.grid
            or self.grid[0] != 0
            or self.grid[-1] != self.length
            or any(a >= b for a, b in pairwise(self.grid))
        ):
            raise ValueError(
                "terrain profile stations must increase from zero to the path length"
            )
        self.low = tuple(
            _input_ticks(s.low_mm, "terrain minimum") for s in profile.samples
        )
        self.high = tuple(
            _input_ticks(s.high_mm, "terrain maximum") for s in profile.samples
        )
        self.natural = tuple(
            _input_ticks(s.macro_high_mm, "macro terrain maximum")
            for s in profile.samples
        )
        self.control_grid = tuple(
            _input_ticks(s, "crest floor station") for s, _ in controls
        )
        self.control_values = tuple(
            _input_ticks(h, "crest floor height") for _, h in controls
        )
        if self.control_grid and (
            self.control_grid[0] < 0
            or self.control_grid[-1] > self.length
            or any(a >= b for a, b in pairwise(self.control_grid))
        ):
            raise ValueError(
                "crest floor stations must strictly increase within the path"
            )
        if (
            self.closed
            and (0 in self.control_grid or self.length in self.control_grid)
            and (
                self.control_grid[0] != 0
                or self.control_grid[-1] != self.length
                or self.control_values[0] != self.control_values[-1]
            )
        ):
            raise ValueError(
                "crest floors at a closed seam require equal start and end values"
            )
        self.wall = wall
        self.crest_min = crest_min
        self.crest_max = crest_max
        self.breaks = tuple(sorted(set(self.grid + self.control_grid)))
        self.targets = tuple(self._target_at_break(s) for s in self.breaks)

    def _canonical(self, station):
        return station % self.length if self.closed else station

    def _target_at_break(self, station):
        station = self._canonical(station)
        target = _interpolate(self.grid, self.natural, station) + self.wall
        if self.crest_min is not None:
            target = max(self.crest_min, target)
        if (
            self.control_grid
            and self.control_grid[0] <= station <= self.control_grid[-1]
        ):
            target = max(
                target, _interpolate(self.control_grid, self.control_values, station)
            )
        return target

    def target(self, station):
        station = self._canonical(station)
        target = _interpolate(self.breaks, self.targets, station)
        if self.crest_max is not None and target > self.crest_max:
            raise ValueError(
                f"required crest exceeds crest_max_mm at station {station / _TICKS:g} mm; "
                "raise the limit or lower the required wall height"
            )
        return target

    def sample_between(self, start, end, grid):
        positions = [start]
        for shift in (0, self.length):
            first = bisect_right(grid, start - shift)
            last = bisect_left(grid, end - shift)
            positions.extend(s + shift for s in grid[first:last] if not shift or s > 0)
        positions.append(end)
        return positions

    def footing(self, start, end):
        stations = self.sample_between(start, end, self.grid)
        low = min(
            _interpolate(self.grid, self.low, self._canonical(s)) for s in stations
        )
        high = max(
            _interpolate(self.grid, self.high, self._canonical(s)) for s in stations
        )
        return low, high


@dataclass(frozen=True)
class _Bay:
    start: int
    end: int
    label: str
    footing: int
    crest: int


def _make_bays(
    spans,
    pitch,
    minimum,
    grades,
    mode,
    datum,
    course_height,
    embedment,
    min_cap,
    max_burial,
):
    measured = []
    for start, end, label in spans:
        cursor = start
        for size in _even_lengths(end - start, pitch, minimum, label):
            finish = cursor + size
            stations = grades.sample_between(cursor, finish, grades.breaks)
            targets = [grades.target(s) for s in stations]
            low, high = grades.footing(cursor, finish)
            crest = min(targets) if mode == "raked" else max(targets)
            measured.append((cursor, finish, label, low, high, crest))
            cursor = finish
    if not measured:
        return [], []
    common_crest = max(row[-1] for row in measured)
    common_low = min(row[3] for row in measured)
    bays = []
    diagnostics = []
    for start, end, label, low, high, crest in measured:
        if mode == "embedded":
            low, crest = common_low, common_crest
        crest_index = (
            (crest - min_cap - datum) // course_height
            if mode == "raked"
            else _ceil(crest - min_cap - datum, course_height)
        )
        footing_index = (low - embedment - datum) // course_height
        footing_index = min(footing_index, crest_index - 1)
        footing_level = datum + footing_index * course_height
        if max_burial is not None and high - footing_level > max_burial:
            diagnostics.append(
                GradeDiagnostic(
                    "excess_burial",
                    (start % grades.length) / _TICKS,
                    f"{label} requires {(high - footing_level) / _TICKS:g} mm of burial across the section; "
                    "reduce embedment, use lower courses, or change the wall line",
                )
            )
        bays.append(_Bay(start, end, label, footing_index, crest_index))
    return bays, diagnostics


def _runs(bays, select, length, continuous):
    runs = []
    for selected, batch in groupby(bays, select):
        group = tuple(batch)
        if selected:
            runs.append((group[0].start, group[-1].end, group[0].label))
    if continuous and len(runs) > 1 and runs[0][0] == 0 and runs[-1][1] == length:
        runs = runs[1:-1] + [(runs[-1][0], runs[0][1] + length, runs[-1][2])]
    return runs


class _BondGrid:
    def __init__(self, frame, offsets, bays, controls):
        self.frame = frame
        self.offsets = offsets
        self.fixed = {0, frame.length, *frame.knots, *controls}
        self.fixed.update((bays[0].start, bays[-1].end))
        for a, b in pairwise(bays):
            if (a.label, a.footing, a.crest) != (b.label, b.footing, b.crest):
                self.fixed.update((a.end, b.start))
        self.occupied = {self.canonical(s) for s in self.fixed}

    def canonical(self, station):
        return station % self.frame.length if self.frame.closed else station

    def conflicts(self, joints):
        occupied = self.occupied | {self.canonical(joint) for joint in joints}
        conflicts = set()
        for station in joints:
            for nearby in range(
                station - _NEAR_SECTION_TICKS, station + _NEAR_SECTION_TICKS + 1
            ):
                if (
                    nearby == station
                    or not self.frame.closed
                    and not 0 <= nearby <= self.frame.length
                    or self.canonical(nearby) not in occupied
                ):
                    continue
                a, b = sorted((station, nearby))
                first = self.frame.points(self.canonical(a), self.offsets)
                second = self.frame.points(self.canonical(b), self.offsets)
                if not _section_pair_valid(first, second):
                    conflicts.add(station)
                    break
        return conflicts


def _bond(runs, pitch, minimum, length, continuous, odd, lower_joints, level_mm, grid):
    result = []
    for start, end, label in runs:
        description = (
            f"{label} at level {level_mm:g} mm and station {start / _TICKS:g} mm"
        )
        span = end - start
        even = _even_lengths(span, pitch, minimum, description)
        ref = [
            s - start
            for s in lower_joints[
                bisect_right(lower_joints, start) : bisect_left(lower_joints, end)
            ]
        ]
        circular = continuous and span == length
        origin = start
        sizes = even
        if circular and odd:
            origin += _closed_shift(length, even, description)
        elif not circular and (ref or odd):
            sizes = _open_odd(
                span, pitch, minimum, even, description, reference_joints=ref or None
            )
        blocked = set()
        for _ in range(64):
            joints = tuple(accumulate(sizes[:-1], initial=origin))
            if not circular:
                joints = joints[1:]
            conflicts = grid.conflicts(joints)
            if not conflicts:
                grid.occupied.update(grid.canonical(s) for s in joints)
                break
            blocked.update(
                (s - start) % length if circular else s - start for s in conflicts
            )
            # Preserve the original bond whenever its joints already make distinct sections.
            repair = f"{description}, with a collapsed joint near {min(conflicts) / _TICKS:g} mm"
            if circular:
                origin = start + _closed_shift(
                    length,
                    even,
                    repair,
                    avoid_joints=blocked | set(ref),
                )
            else:
                reference = tuple(accumulate(even[:-1])) if odd and not ref else ref
                sizes = _open_odd(
                    span,
                    pitch,
                    minimum,
                    even,
                    repair,
                    reference_joints=sorted(blocked | set(reference)),
                )
        else:
            raise ValueError(f"{repair}; change the stock or move an exact section")
        for size in sizes:
            station = origin % length
            result.append((station, station + size, label))
            origin += size
    return tuple(sorted(result))


def _interior_joints(bond, length, closed):
    starts = {start for start, _, _ in bond}
    ends = {end % length if closed else end for _, end, _ in bond}
    return starts & ends


def _foundation_starts(bays, index, length):
    starts = sorted(
        (s, e)
        for bay in bays
        if bay.footing == index
        for s, e in (
            (bay.start, bay.end),
            (bay.start - length, bay.end - length),
            (bay.start + length, bay.end + length),
        )
        if 0 < e and s < 2 * length
    )
    return [s for s, _ in starts], [e for _, e in starts]


def _is_foundation(piece, starts, ends):
    i = bisect_right(ends, _input_ticks(piece.from_mm, "piece start"))
    return i < len(starts) and starts[i] < _input_ticks(piece.to_mm, "piece end")


def plan_grade_courses(
    path: ArcPath | PolylinePath,
    *,
    profile: TerrainProfile,
    section_offsets_mm,
    stock: CuttableStock,
    course_height_mm: float,
    wall_height_mm: float,
    mode: str = "stepped",
    reservations=(),
    max_section_step_mm: float = 250,
    embedment_mm: float = 0,
    coping_height_mm: float | None = None,
    min_coping_height_mm: float | None = None,
    max_coping_height_mm: float | None = None,
    max_burial_mm: float | None = None,
    crest_floor_mm=(),
    crest_min_mm: float | None = None,
    crest_max_mm: float | None = None,
    datum_mm: float = 0,
) -> GradePlan:
    """Plan level staggered masonry and embedded, stepped, or raked crests."""
    with localcontext(_CONTEXT):
        return _plan_grade(
            path,
            profile,
            section_offsets_mm,
            stock,
            course_height_mm,
            wall_height_mm,
            mode,
            reservations,
            max_section_step_mm,
            embedment_mm,
            coping_height_mm,
            min_coping_height_mm,
            max_coping_height_mm,
            max_burial_mm,
            tuple(crest_floor_mm),
            crest_min_mm,
            crest_max_mm,
            datum_mm,
        )


def _plan_grade(
    path,
    profile,
    section_offsets_mm,
    stock,
    course_height_mm,
    wall_height_mm,
    mode,
    reservations,
    max_section_step_mm,
    embedment_mm,
    coping_height_mm,
    min_coping_height_mm,
    max_coping_height_mm,
    max_burial_mm,
    controls,
    crest_min_mm,
    crest_max_mm,
    datum_mm,
):
    if mode not in {"embedded", "stepped", "raked"}:
        raise ValueError("grade mode must be embedded, stepped, or raked")
    course = _input_ticks(course_height_mm, "course_height_mm")
    wall = _input_ticks(wall_height_mm, "wall_height_mm")
    datum = _input_ticks(datum_mm, "datum_mm")
    embedment = _input_ticks(embedment_mm, "embedment_mm")
    cap = (
        course // 2
        if coping_height_mm is None
        else _input_ticks(coping_height_mm, "coping_height_mm")
    )
    min_cap = (
        cap
        if min_coping_height_mm is None
        else _input_ticks(min_coping_height_mm, "min_coping_height_mm")
    )
    if mode != "raked":
        min_cap = cap
    max_cap = (
        None
        if max_coping_height_mm is None
        else _input_ticks(max_coping_height_mm, "max_coping_height_mm")
    )
    max_burial = (
        None if max_burial_mm is None else _input_ticks(max_burial_mm, "max_burial_mm")
    )
    crest_min = (
        None if crest_min_mm is None else _input_ticks(crest_min_mm, "crest_min_mm")
    )
    crest_max = (
        None if crest_max_mm is None else _input_ticks(crest_max_mm, "crest_max_mm")
    )
    if min(course, wall, cap, min_cap) <= 0 or embedment < 0:
        raise ValueError(
            "course, wall and coping heights must be positive and embedment nonnegative"
        )
    if (max_cap is not None and max_cap < min_cap) or (
        max_burial is not None and max_burial < 0
    ):
        raise ValueError(
            "maximum coping thickness must meet the minimum and burial cannot be negative"
        )
    if crest_min is not None and crest_max is not None and crest_min > crest_max:
        raise ValueError("crest_min_mm must be at or below crest_max_mm")
    pitch, minimum = _stock_ticks(stock)
    step = _step_ticks(max_section_step_mm)
    offsets = _offset_ticks(section_offsets_mm)
    frame = _path_frame(path, offsets)
    length = frame.length
    sample_offsets = tuple(sorted(set(offsets) | {0}))
    grades = _Grades(
        profile, path, frame, sample_offsets, controls, wall, crest_min, crest_max
    )
    reserved = _reservations(reservations, length, frame.closed)
    spans = _spans(reserved, length, frame.closed)
    continuous = frame.closed and not reserved
    bays, diagnostics = _make_bays(
        spans,
        pitch,
        minimum,
        grades,
        mode,
        datum,
        course,
        embedment,
        min_cap,
        max_burial,
    )
    if not bays:
        return GradePlan(length / _TICKS, (), (), ())
    lowest = min(bay.footing for bay in bays)
    highest = max(bay.crest for bay in bays)
    if highest - lowest > _MAX_COURSES:
        raise ValueError(
            f"terrain needs more than {_MAX_COURSES} level courses; check height units or split the path"
        )
    bond_grid = _BondGrid(frame, sample_offsets, bays, grades.control_grid)
    body_bonds = []
    prior = set()
    for index in range(lowest, highest):
        runs = [
            run
            for _, span in groupby(bays, lambda bay: bay.label)
            for run in _runs(
                tuple(span),
                lambda bay, level=index: bay.footing <= level < bay.crest,
                length,
                continuous,
            )
        ]
        joints = (
            sorted(prior | {s + length for s in prior})
            if frame.closed
            else sorted(prior)
        )
        bond = _bond(
            runs,
            pitch,
            minimum,
            length,
            continuous,
            index % 2,
            joints,
            (datum + index * course) / _TICKS,
            bond_grid,
        )
        current = _interior_joints(bond, length, frame.closed)
        for station in sorted(current & prior):
            diagnostics.append(
                GradeDiagnostic(
                    "aligned_joint",
                    station / _TICKS,
                    f"level {(datum + index * course) / _TICKS:g} mm has an aligned joint; "
                    "adjust stock or move a neighbouring boundary",
                )
            )
        prior = current
        body_bonds.append(bond)
    cap_runs = []
    for (_, index), group in groupby(bays, lambda bay: (bay.label, bay.crest)):
        grouped = tuple(group)
        cap_runs.append((grouped[0].start, grouped[-1].end, grouped[0].label, index))
    if continuous and len(cap_runs) > 1 and cap_runs[0][-1] == cap_runs[-1][-1]:
        start, _, label, index = cap_runs[-1]
        cap_runs = cap_runs[1:-1] + [(start, cap_runs[0][1] + length, label, index)]
    cap_bonds = []
    for start, end, label, index in cap_runs:
        below = _interior_joints(body_bonds[index - 1 - lowest], length, frame.closed)
        joints = (
            sorted(below | {s + length for s in below})
            if frame.closed
            else sorted(below)
        )
        level_mm = (datum + index * course) / _TICKS
        bond = _bond(
            [(start, end, label)],
            pitch,
            minimum,
            length,
            continuous,
            index % 2,
            joints,
            level_mm,
            bond_grid,
        )
        for station in sorted(_interior_joints(bond, length, frame.closed) & below):
            diagnostics.append(
                GradeDiagnostic(
                    "aligned_coping_joint",
                    station / _TICKS,
                    f"coping at level {level_mm:g} mm has an aligned joint; adjust stock or move a neighbouring boundary",
                )
            )
        cap_bonds.extend((piece, index) for piece in bond)
    grid, sections = _build_sections(
        frame,
        offsets,
        step,
        reserved,
        (*body_bonds, tuple(bond for bond, _ in cap_bonds)),
        extra_stations=grades.breaks,
        exact_stations=grades.control_grid,
    )
    body = []
    for index, bond in enumerate(body_bonds, lowest):
        level = datum + index * course
        starts, ends = _foundation_starts(bays, index, length)
        body.append(
            tuple(
                GradePiece(
                    p,
                    (level / _TICKS,) * len(p.sections),
                    ((level + course) / _TICKS,) * len(p.sections),
                    _is_foundation(p, starts, ends),
                )
                for p in _pieces(bond, grid, sections, length, pitch)
            )
        )
    coping = []
    for bond, index in sorted(cap_bonds):
        (p,) = _pieces((bond,), grid, sections, length, pitch)
        base = datum + index * course
        tops = []
        for section in p.sections:
            s = _input_ticks(section.station_mm, "coping station")
            top = grades.target(s) if mode == "raked" else base + cap
            if crest_max is not None and top > crest_max:
                raise ValueError(
                    f"level crest exceeds crest_max_mm at station {section.station_mm:g} mm; "
                    "change the datum, course height or crest limit"
                )
            if max_cap is not None and top - base > max_cap:
                raise ValueError(
                    f"coping is {(top - base) / _TICKS:g} mm thick at station "
                    f"{section.station_mm:g} mm in {p.span_id}; use thicker stock, "
                    "shorter bays, or stepped coping"
                )
            tops.append(top / _TICKS)
        coping.append(GradePiece(p, (base / _TICKS,) * len(tops), tuple(tops)))
    return GradePlan(
        length / _TICKS,
        tuple(body),
        tuple(coping),
        tuple(sorted(diagnostics, key=lambda d: (d.station_mm, d.code, d.message))),
    )
