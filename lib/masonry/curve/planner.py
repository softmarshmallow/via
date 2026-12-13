"""Plan cuttable courses and their shared sweep sections (spec/masonry.md)."""

import re
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_HALF_EVEN, Context, Decimal, localcontext
from itertools import accumulate, pairwise

# The explicit decimal context and one output lattice keep joins reproducible.
_TICKS = 1000  # one tick is a micrometre
_CONTEXT = Context(prec=40, rounding=ROUND_HALF_EVEN)
_PI = Decimal("3.141592653589793238462643383279502884197")
_MAX_INPUT_MM = 1_000_000_000
_MAX_LENGTH = 1_000_000 * _TICKS
_MAX_SECTIONS = 16_384
_MAX_ARC_CHORDS = 4096
_NEAR_SECTION_TICKS = 10
_MAX_PIECES = 4096
_MAX_COURSES = 1024
_MAX_OFFSETS = 64
_ID = re.compile(r"[a-z][a-z0-9_]*")


@dataclass(frozen=True)
class ArcPath:
    center_mm: tuple[float, float]
    radius_mm: float
    start_deg: float = 0
    sweep_deg: float = 360
    chord_count: int | None = None


@dataclass(frozen=True)
class PolylinePath:
    points_mm: tuple[tuple[float, float], ...]
    closed: bool = False

    @property
    def vertex_stations_mm(self) -> tuple[float, ...]:
        """Measured stations of the vertices, including the implied closing vertex."""
        with localcontext(_CONTEXT):
            return tuple(s / _TICKS for s in _Polyline(self, (0,)).knots)


@dataclass(frozen=True)
class CuttableStock:
    pitch_mm: float
    min_cut_mm: float


@dataclass(frozen=True)
class Reservation:
    id: str
    from_mm: float
    to_mm: float


@dataclass(frozen=True)
class Section:
    station_mm: float
    points_mm: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class CoursePiece:
    span_id: str
    from_mm: float
    to_mm: float
    sections: tuple[Section, ...]
    cut: bool


@dataclass(frozen=True)
class CoursePlan:
    length_mm: float
    courses: tuple[tuple[CoursePiece, ...], ...]


def _number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"{label} needs a finite number")
    number = Decimal(str(value))
    if not number.is_finite() or abs(number) > _MAX_INPUT_MM:
        raise ValueError(f"{label} must be finite and within ±{_MAX_INPUT_MM}")
    return number


def _ticks(value):
    return round(value * _TICKS)


def _input_ticks(value, label):
    return _ticks(_number(value, label))


def _point(point, label):
    try:
        x, y = point
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{label} needs two planar coordinates in mm") from exc
    return _input_ticks(x, f"{label} x"), _input_ticks(y, f"{label} y")


def _ceil(numerator, denominator):
    return -(-numerator // denominator)


def _cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _intersect(a, b, c, d):
    # The caller has checked both bounding boxes.
    return _cross(a, b, c) * _cross(a, b, d) <= 0 and _cross(c, d, a) * _cross(c, d, b) <= 0


def _check_crossings(paths, message):
    """Sweep rail bounds, then test exact lattice segment intersections."""
    edges = []
    for path, points, closed in paths:
        end = len(points) if closed else len(points) - 1
        for i in range(end):
            a, b = points[i], points[(i + 1) % len(points)]
            x0, x1 = sorted((a[0], b[0]))
            y0, y1 = sorted((a[1], b[1]))
            edges.append((x0, x1, y0, y1, path, i, end if closed else 0, a, b))
    active = []
    for edge in sorted(edges):
        x0, _, y0, y1, path, i, loop, a, b = edge
        active = [previous for previous in active if previous[1] >= x0]
        for _, _, low, high, other, j, _, c, d in active:
            adjacent = abs(i - j) == 1 or (loop and abs(i - j) == loop - 1)
            if y0 > high or y1 < low or (path == other and adjacent):
                continue
            if _intersect(a, b, c, d):
                raise ValueError(f"{message}: {path} edge {i + 1} crosses {other} edge {j + 1}")
        active.append(edge)


def _sin_cos(degrees):
    """Evaluate in one quadrant in the planner's fixed decimal context."""
    quadrant, angle = divmod(degrees % 360 + 360, 90)
    a = angle * _PI / 180
    square = -(a * a)
    sin_term = sine = a
    cos_term = cosine = Decimal(1)
    for n in range(1, 24):
        sin_term *= square / (2 * n * (2 * n + 1))
        cos_term *= square / (2 * n * (2 * n - 1))
        sine += sin_term
        cosine += cos_term
    return ((sine, cosine), (cosine, -sine), (-sine, -cosine), (-cosine, sine))[int(quadrant) % 4]


class _Arc:
    def __init__(self, path, offsets):
        self.center = _point(path.center_mm, "arc centre")
        self.radius = _input_ticks(path.radius_mm, "arc radius_mm")
        self.start = _number(path.start_deg, "arc start_deg")
        self.sweep = _number(path.sweep_deg, "arc sweep_deg")
        if not 0 < abs(self.sweep) <= 360:
            raise ValueError("arc sweep_deg must be nonzero and at most 360° in either direction")
        self.sign = 1 if self.sweep > 0 else -1
        if self.radius <= 0 or any(self.radius - self.sign * offset <= 0 for offset in offsets):
            raise ValueError("arc radius_mm must be positive and exceed the innermost section offset")
        self.closed = abs(self.sweep) == 360
        self.length = round(self.radius * abs(self.sweep) * _PI / 180)
        self.knots = ()
        self.directions = ()
        self.min_subdivisions = int((abs(self.sweep) / 10).to_integral_value(rounding=ROUND_CEILING))
        count = path.chord_count
        if count is not None:
            if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= _MAX_ARC_CHORDS:
                raise ValueError(f"arc chord_count must be an integer from 1 to {_MAX_ARC_CHORDS}")
            if abs(self.sweep) > 90 * count:
                raise ValueError("arc chord_count must leave at most 90° per chord; increase the count")
            if count > self.length:
                raise ValueError("arc chord_count collapses knots on the station lattice; reduce the count")
            self.knots = tuple(round(Decimal(i * self.length) / count) for i in range(count + 1))
            self.directions = tuple(_sin_cos(self.start + self.sweep * i / count) for i in range(count + 1))
            self.chord_subdivisions = int((abs(self.sweep) / (10 * count))
                                          .to_integral_value(rounding=ROUND_CEILING))

    def points(self, station, offsets):
        if self.knots:
            i = min(bisect_right(self.knots, station) - 1, len(self.knots) - 2)
            a, b = self.knots[i:i + 2]
            t = Decimal(station - a) / (b - a)
            (first_sin, first_cos), (last_sin, last_cos) = self.directions[i:i + 2]
            sine = first_sin + (last_sin - first_sin) * t
            cosine = first_cos + (last_cos - first_cos) * t
        else:
            angle = self.start + self.sweep * station / self.length
            sine, cosine = _sin_cos(angle)
        return tuple(
            (round(self.center[0] + cosine * (self.radius - self.sign * offset)),
             round(self.center[1] + sine * (self.radius - self.sign * offset)))
            for offset in offsets
        )


def _normal(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = Decimal(dx * dx + dy * dy).sqrt()
    return length, (-dy / length, dx / length)


class _Polyline:
    min_subdivisions = 1

    def __init__(self, path, offsets):
        if not isinstance(path.closed, bool):
            raise ValueError("polyline closed must be true or false")
        self.closed = path.closed
        points = tuple(_point(p, f"polyline vertex {i + 1}") for i, p in enumerate(path.points_mm))
        if self.closed and len(points) > 1 and points[0] == points[-1]:
            points = points[:-1]
        if len(points) < (3 if self.closed else 2) or len(points) > _MAX_SECTIONS:
            raise ValueError("polyline needs two open or three closed vertices; simplify a long path")
        self.points_at_knots = points + (points[0],) if self.closed else points
        for i, (a, b) in enumerate(pairwise(self.points_at_knots)):
            if a == b:
                raise ValueError(f"polyline segment {i + 1} has zero length; remove a repeated vertex")
        lengths, normals = zip(*(_normal(a, b) for a, b in pairwise(self.points_at_knots)))
        miters = []
        for i in range(len(points)):
            before = normals[(i - 1) % len(normals)] if self.closed or i else normals[0]
            after = normals[i] if self.closed or i < len(normals) else normals[-1]
            divisor = 1 + before[0] * after[0] + before[1] * after[1]
            if divisor <= Decimal("0.000001"):
                raise ValueError(f"polyline reverses at vertex {i + 1}; open the turn or use an arc")
            miters.append(tuple((a + b) / divisor for a, b in zip(before, after)))
        self.miters = tuple(miters + [miters[0]] if self.closed else miters)
        self.knots = tuple(map(round, accumulate(lengths, initial=Decimal(0))))
        self.length = self.knots[-1]
        _check_crossings((("reference path", points, self.closed),), "move the crossing vertices")
        for i, (a, b) in enumerate(pairwise(self.points_at_knots)):
            dx, dy = b[0] - a[0], b[1] - a[1]
            for offset in (offsets[0], offsets[-1]):
                ax, ay = (round(c + offset * m) for c, m in zip(a, self.miters[i]))
                bx, by = (round(c + offset * m) for c, m in zip(b, self.miters[i + 1]))
                if (bx - ax) * dx + (by - ay) * dy <= 0:
                    raise ValueError(f"section offset folds on polyline segment {i + 1}; narrow the "
                                     "section or give the bend more room")

    def points(self, station, offsets):
        index = min(bisect_right(self.knots, station) - 1, len(self.knots) - 2)
        start, end = self.knots[index:index + 2]
        t = Decimal(station - start) / (end - start)
        a, b = self.points_at_knots[index:index + 2]
        m, n = self.miters[index:index + 2]
        center = tuple(x + (y - x) * t for x, y in zip(a, b))
        miter = tuple(x + (y - x) * t for x, y in zip(m, n))
        return tuple(tuple(round(c + m * offset) for c, m in zip(center, miter)) for offset in offsets)


def _reservations(reservations, length, closed):
    names = set()
    parsed = []
    for r in reservations:
        if not isinstance(r, Reservation):
            raise ValueError("reservations need Reservation(id, from_mm, to_mm) records")
        if (not isinstance(r.id, str) or not _ID.fullmatch(r.id) or "__" in r.id
                or r.id in {"start", "end"} or r.id in names):
            raise ValueError(f"reservation id {r.id!r} must be a unique lowercase id")
        names.add(r.id)
        start = _input_ticks(r.from_mm, f"{r.id}.from_mm")
        end = _input_ticks(r.to_mm, f"{r.id}.to_mm")
        if not 0 <= start < length or not 0 <= end <= length or start == end or (end < start and not closed):
            raise ValueError(f"reserved interval {r.id!r} needs distinct bounds on the path "
                             f"(0–{length / _TICKS:g} mm) in travel order")
        parsed.append((start, end + length if end < start else end, r.id))
    return sorted(parsed)


def _spans(reservations, length, closed):
    if not reservations and closed:
        return [(0, length, "ring")]
    if closed:
        first_start, first_end, first_id = reservations[0]
        ordered = reservations + [(first_start + length, first_end + length, first_id)]
    else:
        ordered = [(0, 0, "start")] + reservations + [(length, length, "end")]
    spans = []
    for (_, start, before), (end, _, after) in pairwise(ordered):
        if start > end:
            raise ValueError(f"reservations {before!r} and {after!r} overlap; move their bounds")
        if start < end:
            shift = length if start >= length else 0
            spans.append((start - shift, end - shift, f"{before}__{after}"))
    return sorted(spans)


def _even_lengths(length, pitch, minimum, label):
    count = _ceil(length, pitch)
    if count > _MAX_PIECES:
        raise ValueError(f"{label} needs more than {_MAX_PIECES} pieces; use longer stock or split it")
    if count * minimum > length:
        raise ValueError(f"{label} is {length / _TICKS:g} mm and cannot close with "
                         f"{minimum / _TICKS:g}–{pitch / _TICKS:g} mm stock; change a span bound "
                         "or use a smaller minimum cut")
    sizes = []
    remaining = length
    for after in reversed(range(count)):
        size = min(pitch, remaining - after * minimum)
        sizes.append(size)
        remaining -= size
    return sizes


def _lead(low, high, ideal, forbidden):
    """Pick the most separated available cut, preferring the half-stock lead on a tie."""
    if low > high:
        return None
    if not forbidden:
        pick = max(low, min(high, ideal))
        return pick, high - low + 1
    edges = sorted(forbidden)
    choices = {low, high, max(low, min(high, ideal))}
    for a, b in pairwise(edges):
        choices.add(max(low, min(high, (a + b) // 2)))
        choices.add(max(low, min(high, (a + b + 1) // 2)))

    def score(pick):
        position = bisect_left(edges, pick)
        before = pick - edges[position - 1] if position else None
        after = edges[position] - pick if position < len(edges) else None
        gap = min(d for d in (before, after) if d is not None)
        return -gap, abs(pick - ideal), pick

    best = min(choices, key=score)
    separation = -score(best)[0]
    return (best, separation) if separation else None


def _stagger_with_extra_cuts(length, pitch, minimum, joints):
    if pitch == minimum:
        return None
    forbidden = set(joints)
    bands = [(length, length)]
    # A band represents the stations that can reach the end in this many pieces.
    # At minimum >= 2 even joints are separate ticks. At minimum == 1 the even
    # schedule has whole pieces before its last piece, so those joints are also
    # separate. Stepping backward by an interval of lengths closes the holes.
    for _ in range(min(_MAX_PIECES, length // minimum)):
        low = max(0, bands[-1][0] - pitch)
        high = bands[-1][1] - minimum
        while low in forbidden:
            low += 1
        while high in forbidden:
            high -= 1
        if low > high:
            return None
        bands.append((low, high))
        if low == 0:
            break
    if bands[-1][0] != 0:
        return None

    sizes = []
    cursor = 0
    for remaining, (low, high) in zip(reversed(range(1, len(bands))), reversed(bands[:-1])):
        low = max(low, cursor + minimum)
        high = min(high, cursor + pitch)
        left = max(0, bisect_left(joints, low) - 1)
        right = bisect_right(joints, high) + 1
        preferred = cursor + (length - cursor) // remaining
        choice = _lead(low, high, preferred, joints[left:right])
        if choice is None:
            return None
        next_joint, _ = choice
        sizes.append(next_joint - cursor)
        cursor = next_joint
    return sizes


def _open_odd(length, pitch, minimum, even, label, *, reference_joints=None):
    if len(even) == 1:
        return even
    joints = tuple(accumulate(even[:-1])) if reference_joints is None else reference_joints
    best = None
    min_full = max(0, _ceil(length - 2 * pitch, pitch))
    max_full = min(_MAX_PIECES - 2, (length - 2 * minimum) // pitch)
    for full in range(min_full, max_full + 1):
        ends = length - full * pitch
        low, high = max(minimum, ends - pitch), min(pitch, ends - minimum)
        forbidden = set()
        for joint in joints:
            # One extra repetition outside either bound also measures joint separation.
            first = max(0, (joint - high) // pitch)
            last = min(full, _ceil(joint - low, pitch))
            forbidden.update(joint - i * pitch for i in range(first, last + 1))
        choice = _lead(low, high, pitch // 2, forbidden)
        if choice is not None:
            lead, separation = choice
            score = (-separation, abs(lead - pitch // 2), full, lead)
            if best is None or score < best[0]:
                best = score, [lead] + [pitch] * full + [ends - lead]
    if best is not None:
        return best[1]
    extra_cuts = _stagger_with_extra_cuts(length, pitch, minimum, joints)
    if extra_cuts is not None:
        return extra_cuts
    raise ValueError(f"{label} cannot stagger joints with {minimum / _TICKS:g}–"
                     f"{pitch / _TICKS:g} mm stock; allow shorter cuts or change the span length")


def _closed_shift(length, even, label, *, avoid_joints=()):
    joints = tuple(accumulate(even[:-1], initial=0))
    doubled = tuple(sorted(set(joints) | set(avoid_joints)))
    doubled += tuple(joint + length for joint in doubled)
    first_piece = even[0]
    forbidden = {0, first_piece}
    for joint in joints:
        i = bisect_right(doubled, joint)
        j = bisect_left(doubled, joint + first_piece)
        forbidden.update(neighbor - joint for neighbor in doubled[i:j])
    choice = _lead(1, first_piece - 1, first_piece // 2, forbidden)
    if choice is None:
        raise ValueError(f"{label} cannot stagger closing joints; use longer stock or change the path length")
    return choice[0]


def _arrange(spans, pitch, minimum, length, continuous, has_odd):
    courses = ([], [])
    for start, end, label in spans:
        span_length = end - start
        even = _even_lengths(span_length, pitch, minimum, label)
        for parity, course in enumerate(courses[:2 if has_odd else 1]):
            sizes = even
            cursor = start
            if parity:
                if continuous:
                    cursor += _closed_shift(span_length, even, label)
                else:
                    sizes = _open_odd(span_length, pitch, minimum, even, label)
            for size in sizes:
                origin = cursor % length
                course.append((origin, origin + size, label))
                cursor += size
    return tuple(sorted(course) for course in courses)


def _section_pair_valid(a, b):
    return all(
        _cross(a[j], b[j], a[j + 1]) > 0 and _cross(b[j], b[j + 1], a[j + 1]) > 0
        for j in range(len(a) - 1)
    )


def _check_sections(grid, rows, frame):
    for i, (a, b) in enumerate(pairwise(rows)):
        if not _section_pair_valid(a, b):
            raise ValueError(f"section folds or collapses near station {grid[i] / _TICKS:g} mm; "
                             "narrow the section, open the bend, or move a nearby breakpoint")
    # Concentric arc rails cannot cross. On a polyline check the two boundaries
    # of the full unsplit strip, including the reserved spans.
    if not frame.closed and isinstance(frame, _Arc) and any(a == b for a, b in zip(rows[0], rows[-1])):
        raise ValueError("arc ends meet on the section lattice; use a full sweep or keep a wider gap")
    if isinstance(frame, _Polyline):
        right = tuple(row[0] for row in rows)
        left = tuple(row[-1] for row in rows)
        if frame.closed:
            rails = (("right offset", right[:-1], True), ("left offset", left[:-1], True))
        else:
            rails = (("offset boundary", right + left[::-1], True),)
        _check_crossings(rails, "offset strip crosses itself; narrow it or move the path")


def _subdivision_stations(frame, step):
    if isinstance(frame, _Arc) and frame.knots:
        intervals = tuple((a, b, max(frame.chord_subdivisions, _ceil(b - a, step)))
                          for a, b in pairwise(frame.knots))
    else:
        intervals = ((0, frame.length, max(frame.min_subdivisions, _ceil(frame.length, step))),)
    if sum(count for _, _, count in intervals) >= _MAX_SECTIONS:
        raise ValueError(f"path needs more than {_MAX_SECTIONS} sections; use a larger max_section_step_mm")
    return {a + i * (b - a) // count for a, b, count in intervals for i in range(1, count)}


def _build_sections(frame, offsets, step, reservations, bonds, *, extra_stations=(), exact_stations=()):
    length = frame.length
    required = {0, length, *frame.knots, *exact_stations}
    required.update(s % length for start, end, _ in reservations for s in (start, end))
    required.update(s % length for course in bonds for a, b, _ in course for s in (a, b))
    extra = set(extra_stations)
    stations = required | extra | _subdivision_stations(frame, step)
    if len(stations) > _MAX_SECTIONS:
        raise ValueError(f"path needs more than {_MAX_SECTIONS} shared sections; split the path")
    check_offsets = tuple(sorted(set(offsets) | {0}))
    grid = []
    checked = []
    for s in sorted(stations):
        row = frame.points(s % length if frame.closed else s, check_offsets)
        # An auxiliary subdivision can fall a few lattice ticks from a vertex.
        # Drop a redundant section if rounding collapses a rail in that gap.
        while grid and s - grid[-1] <= _NEAR_SECTION_TICKS and not _section_pair_valid(checked[-1], row):
            before = grid[-1]
            if s not in required and (before in required or before in extra or s not in extra):
                break
            if before in required:
                break
            grid.pop()
            checked.pop()
        if (grid and s - grid[-1] <= _NEAR_SECTION_TICKS and not _section_pair_valid(checked[-1], row)
                and s not in required):
            continue
        grid.append(s)
        checked.append(row)
    _check_sections(grid, checked, frame)
    indices = tuple(check_offsets.index(offset) for offset in offsets)
    sections = {
        s: Section(s / _TICKS, tuple((row[i][0] / _TICKS, row[i][1] / _TICKS) for i in indices))
        for s, row in zip(grid, checked)
    }
    return grid, sections


def _pieces(bond, grid, sections, length, pitch):
    for start, end, label in bond:
        inside = grid[bisect_left(grid, start):bisect_right(grid, min(end, length))]
        rows = [sections[s] for s in inside]
        if end > length:
            rows.extend(Section((s + length) / _TICKS, sections[s].points_mm)
                        for s in grid[1:bisect_right(grid, end - length)])
        yield CoursePiece(label, start / _TICKS, end / _TICKS, tuple(rows), end - start != pitch)


def _stock_ticks(stock):
    if not isinstance(stock, CuttableStock):
        raise ValueError("curved courses require explicit CuttableStock(pitch_mm, min_cut_mm)")
    pitch = _input_ticks(stock.pitch_mm, "pitch_mm")
    minimum = _input_ticks(stock.min_cut_mm, "min_cut_mm")
    if not 0 < minimum <= pitch:
        raise ValueError("stock requires 0 < min_cut_mm <= pitch_mm")
    return pitch, minimum


def _step_ticks(max_section_step_mm):
    step = _input_ticks(max_section_step_mm, "max_section_step_mm")
    if step <= 0:
        raise ValueError("max_section_step_mm must be positive")
    return step


def _offset_ticks(section_offsets_mm):
    offsets = tuple(_input_ticks(o, "section offset") for o in section_offsets_mm)
    if not 2 <= len(offsets) <= _MAX_OFFSETS or any(a >= b for a, b in pairwise(offsets)):
        raise ValueError(f"section offsets need 2 to {_MAX_OFFSETS} strictly increasing measurements")
    if max(abs(o) for o in offsets) > _MAX_LENGTH:
        raise ValueError(f"section offsets must be within ±{_MAX_LENGTH / _TICKS:g} mm; check the units")
    return offsets


def _path_frame(path, offsets):
    if isinstance(path, ArcPath):
        frame = _Arc(path, offsets)
    elif isinstance(path, PolylinePath):
        frame = _Polyline(path, offsets)
    else:
        raise ValueError("path needs an ArcPath or PolylinePath")
    if not _TICKS <= frame.length <= _MAX_LENGTH:
        raise ValueError(f"reference path length must be between 1 and {_MAX_LENGTH / _TICKS:g} mm")
    return frame


def plan_courses(
    path: ArcPath | PolylinePath,
    *,
    section_offsets_mm,
    stock: CuttableStock,
    course_count: int,
    reservations=(),
    max_section_step_mm: float = 250,
) -> CoursePlan:
    """Return immutable bottom-to-top course schedules and shared planar sweep sections."""
    if isinstance(course_count, bool) or not isinstance(course_count, int) or not 1 <= course_count <= _MAX_COURSES:
        raise ValueError(f"course_count must be an integer from 1 to {_MAX_COURSES}; split very tall courses")
    # The decimal context is local and independent of clients' settings.
    with localcontext(_CONTEXT):
        pitch, minimum = _stock_ticks(stock)
        step = _step_ticks(max_section_step_mm)
        offsets = _offset_ticks(section_offsets_mm)
        frame = _path_frame(path, offsets)
        reserved = _reservations(reservations, frame.length, frame.closed)
        spans = _spans(reserved, frame.length, frame.closed)
        bonds = _arrange(spans, pitch, minimum, frame.length, frame.closed and not reserved, course_count > 1)
        grid, sections = _build_sections(frame, offsets, step, reserved, bonds)
        even, odd = (tuple(_pieces(bond, grid, sections, frame.length, pitch)) for bond in bonds)
        courses = tuple((even, odd)[i % 2] for i in range(course_count))
        return CoursePlan(frame.length / _TICKS, courses)
