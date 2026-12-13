"""Place a kit end to end in fixed intervals and fit alternating courses (spec/masonry.md)."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from heapq import heappop, heappush
from math import atan2, cos, degrees, gcd, hypot, isfinite, radians, sin
import re

from viasdk import RpcError


# Numerical epsilon for operations on projected corner coordinates. It is not a clearance.
EPSILON_MM = 1e-7
TOUCH_MM = 3  # The lattice's allowance between bodies (rules.md 8.1).
MAX_LINE_MM = 1_000_000
MAX_STATES = 150_000
MAX_PIECES = 4096
MAX_KEY = 48
ID = re.compile(r"[a-z][a-z0-9_]*\Z")


@dataclass(frozen=True)
class Piece:
    name: str
    pitch: int
    bounds: tuple


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    before: str
    after: str

    @property
    def name(self):
        return f"{self.before}__{self.after}"


@dataclass(frozen=True)
class Frame:
    start: tuple
    end: tuple

    def __post_init__(self):
        dx, dy = (b - a for a, b in zip(self.start, self.end))
        length = hypot(dx, dy)
        if not 0 < round(length) <= MAX_LINE_MM:
            raise ValueError(f"a path must be between 1 and {MAX_LINE_MM} mm long")
        object.__setattr__(self, "length", round(length))
        object.__setattr__(self, "distance", length)
        object.__setattr__(self, "unit", (dx / length, dy / length))
        object.__setattr__(self, "face", (round(-degrees(atan2(dy, dx)) * 1000) % 360000) / 1000)

    def at(self, station_twice):
        return tuple(round(a + u * station_twice / 2) for a, u in zip(self.start, self.unit))

    def protected_end(self, span):
        return min(span.end, self.distance)

    def project_box(self, at, bounds, face):
        """Stations of both extremes of a measured box with this exported transform."""
        ux, uy = self.unit
        station = (at[0] - self.start[0]) * ux + (at[1] - self.start[1]) * uy
        angle = radians(-face)
        tx, ty = cos(angle), sin(angle)
        along, across = tx * ux + ty * uy, tx * uy - ty * ux
        x0, x1 = sorted((bounds[0] * along, bounds[3] * along))
        y0, y1 = sorted((bounds[1] * across, bounds[4] * across))
        return station + x0 + y0, station + x1 + y1


@dataclass(frozen=True)
class Fit:
    placements: tuple
    residual: int


class FitError(ValueError):
    def __init__(self, message, data):
        super().__init__(message)
        self.data = data


def reachable_lengths(pieces, length):
    """A bounded bit set of attainable pitch sums, in units of their greatest divisor."""
    pitches = sorted({p.pitch for p in pieces})
    unit = gcd(*pitches)
    limit = (length + pitches[0]) // unit
    mask = (1 << (limit + 1)) - 1
    sums = 1
    for pitch in pitches:
        shift = pitch // unit
        while shift <= limit:
            sums = (sums | sums << shift) & mask
            shift *= 2
    return sums, unit


def _placed(frame, span, cursor, piece):
    mid = 2 * (span.start + cursor) + piece.pitch
    at = frame.at(mid)
    return at, frame.project_box(at, piece.bounds, frame.face)


def _sequence(frame, span, pieces, target, even_joints=()):
    """Minimise joint penalty and then piece count, storing only the next choice."""
    states = {target: {None: (0, 0, None)}}
    stations = [-target]
    visited = 0
    rejection = None
    too_many = False

    def reject(kind, piece, cursor, excess):
        nonlocal rejection
        amount = round(excess, 6)
        key = (amount, kind, piece.name, cursor)
        if rejection is None or key < rejection[0]:
            rejection = (key, {"kind": kind, "asset": piece.name,
                               "station_mm": span.start + cursor, "excess_mm": amount})

    while stations:
        stop = -heappop(stations)
        after = states[stop]
        if stop == 0:
            current = min(after, key=lambda index: (*after[index][:2], index))
            remaining = target
            order = []
            while current is not None:
                order.append(current)
                following = states[target - remaining][current][2]
                remaining -= pieces[current].pitch
                current = following
            return tuple(order), None
        for index, piece in enumerate(pieces):
            cursor = stop - piece.pitch
            if cursor < 0:
                continue
            _, (left, right) = _placed(frame, span, cursor, piece)
            outside = max(span.start - left, right - frame.protected_end(span))
            if outside > EPSILON_MM:
                reject("bound", piece, cursor, outside)
                continue
            best = None
            for following, (joints, count, _) in after.items():
                if count >= MAX_PIECES:
                    too_many = True
                    continue
                if following is not None:
                    next_piece = pieces[following]
                    _, (next_left, _) = _placed(frame, span, stop, next_piece)
                    nominal_overlap = (piece.bounds[3] - next_piece.bounds[0]
                                       - (piece.pitch + next_piece.pitch) / 2)
                    overlap = max(nominal_overlap, right - next_left - TOUCH_MM)
                    if overlap > EPSILON_MM:
                        reject("joint", next_piece, stop, overlap)
                        continue
                score = (joints + (stop in even_joints), count + 1,
                         -1 if following is None else following)
                if best is None or score < best:
                    best = score
            if best is None:
                continue
            if cursor not in states:
                states[cursor] = {}
                heappush(stations, -cursor)
            states[cursor][index] = (*best[:2], None if best[2] == -1 else best[2])
            visited += 1
            if visited > MAX_STATES:
                raise FitError("the span exceeds the fitting search limit",
                               {"length_mm": span.end - span.start, "states": MAX_STATES})
    if too_many:
        raise FitError(f"the span needs more than {MAX_PIECES} pieces",
                       {"length_mm": span.end - span.start, "limit": MAX_PIECES})
    return None, rejection[1] if rejection else None


def fit_span(frame, span, pieces, course=None):
    pieces = sorted(pieces, key=lambda piece: piece.name)
    length = span.end - span.start
    if not pieces:
        raise FitError("the kit has no eligible pieces", {"length_mm": length})
    if length - 5 > MAX_PIECES * max(piece.pitch for piece in pieces):
        raise FitError(f"the span needs more than {MAX_PIECES} pieces",
                       {"length_mm": length, "limit": MAX_PIECES})
    sums, unit = reachable_lengths(pieces, length)
    closest_rejection = None
    # A positive residual leaves a space. Prefer it to an equally small overrun.
    for residual in (0, 1, -1, 2, 3, 4, 5):
        target = length - residual
        if target <= 0 or target % unit or not (sums >> (target // unit)) & 1:
            continue
        order, rejected = _sequence(frame, span, pieces, target)
        if order is None:
            if closest_rejection is None:
                closest_rejection = rejected
            continue
        if course is not None and course % 2:
            joints = set()
            station = 0
            for i in order[:-1]:
                station += pieces[i].pitch
                joints.add(station)
            order, _ = _sequence(frame, span, pieces, target, joints)
        placements = []
        station = 0
        for i in order:
            piece = pieces[i]
            at, _ = _placed(frame, span, station, piece)
            placements.append((piece, at))
            station += piece.pitch
        return Fit(tuple(placements), residual)
    lower = ((sums & ((1 << (length // unit + 1)) - 1)).bit_length() - 1) * unit
    lower = lower or None
    upper_start = (length + unit - 1) // unit
    higher = sums >> upper_start
    upper = (upper_start + (higher & -higher).bit_length() - 1) * unit if higher else None
    near = [value for value in (lower, upper) if value is not None]
    nominal = min(near, key=lambda value: (abs(length - value), value))
    data = {"length_mm": length, "nearest_mm": [lower, upper], "residual_mm": length - nominal}
    if closest_rejection is not None:
        data["physical_rejection"] = closest_rejection
        reason = f", including measured {closest_rejection['kind']} excess of {closest_rejection['excess_mm']} mm"
    else:
        reason = ""
    raise FitError(f"{length} mm does not close (nearest pitch sums {near} mm{reason})", data)


@dataclass(frozen=True)
class Line:
    name: str
    path: str
    kit: str
    support: str | None
    course: int | None
    reservations: tuple

    def spans(self, length):
        spans = []
        cursor, before = 0, "start"
        for start, end, name in self.reservations:
            if start < cursor or end > length:
                raise ValueError(f"reservation {name!r} overlaps another reservation or leaves its {length} mm line")
            if cursor < start:
                spans.append(Span(cursor, start, before, name))
            cursor, before = end, name
        if cursor < length:
            spans.append(Span(cursor, length, before, "end"))
        return spans


def _id(value, label):
    if (not isinstance(value, str) or len(value) > MAX_KEY or not ID.fullmatch(value)
            or "__" in value or value in ("start", "end")):
        raise ValueError(f"{label} must be a lowercase Via id without '__', 'start', or 'end'")
    return value


def _lines(params):
    rows = params.get("lines")
    if not isinstance(rows, list) or not rows:
        raise ValueError("lines must be a nonempty list")
    ids = set()
    result = []
    for row in rows:
        if not isinstance(row, dict) or row.keys() - {"id", "path", "kit", "support", "course", "reservations"}:
            raise ValueError("each line takes id, path, kit, and optional support, course, reservations")
        name = _id(row.get("id"), "line id")
        if name in ids:
            raise ValueError(f"line {name!r} is repeated")
        ids.add(name)
        if not all(isinstance(row.get(key), str) and row[key] for key in ("path", "kit")):
            raise ValueError(f"line {name!r} requires a named path and a kit taxon")
        support, course = row.get("support"), row.get("course")
        if support is not None and (not isinstance(support, str) or "." not in support):
            raise ValueError(f"line {name!r} must name its support as feature.surface")
        if course is not None and (type(course) is not int or course < 0 or support is None):
            raise ValueError(f"line {name!r} needs a nonnegative course index and a named support")
        reservations = row.get("reservations", [])
        if not isinstance(reservations, list):
            raise ValueError(f"line {name!r} reservations must be a list")
        openings, reserved = [], set()
        for entry in reservations:
            if not isinstance(entry, dict) or entry.keys() != {"id", "from_mm", "to_mm"}:
                raise ValueError(f"line {name!r} reservations require id, from_mm and to_mm")
            key = _id(entry["id"], f"line {name!r} reservation id")
            left, right = entry["from_mm"], entry["to_mm"]
            if key in reserved or type(left) is not int or type(right) is not int or not 0 <= left < right:
                raise ValueError(f"line {name!r} reservation {key!r} needs a unique id and increasing integer bounds")
            reserved.add(key)
            openings.append((left, right, key))
        result.append(Line(name, row["path"], row["kit"], support, course, tuple(sorted(openings))))
    return sorted(result, key=lambda line: line.name)


def _path_frames(step, lines):
    features = step.features(select=sorted({line.path for line in lines}))
    frames = {}
    for i, name in enumerate(features.names):
        xy = features.points(i)
        if int(features["geometry"][i]) != 1 or len(xy) != 2:
            continue
        frames[name] = Frame(*(tuple(map(int, point)) for point in xy))
    return frames


def _kit(step, taxon):
    pieces = []
    for asset in step.kit(taxon, columns=("bounds", "params", "sink")):
        name, bounds = asset["id"], asset["bounds"]
        if (not bounds or bounds[2] != 0 or asset["sink"] != 0
                or any(bounds[i] >= bounds[i + 3] for i in range(3))):
            raise ValueError(f"asset {name!r} needs measured 3D bounds, a bottom pivot and zero sink")
        raw = asset["params"].get("pitch")
        try:
            mm = Decimal(str(raw)) * 1000 if raw is not None else bounds[3] - bounds[0]
            pitch = int(mm)
        except (InvalidOperation, ValueError, OverflowError):
            raise ValueError(f"asset {name!r} params.pitch must be a positive metre length in whole mm") from None
        if not 0 < pitch <= MAX_LINE_MM or pitch != mm:
            raise ValueError(f"asset {name!r} params.pitch must be a positive metre length in whole mm")
        pieces.append(Piece(name, pitch, tuple(bounds)))
    if not pieces:
        raise ValueError(f"kit taxon {taxon!r} has no assets")
    return pieces


def _support(step, line, points):
    if line.support is None or not points:
        return None
    xs, ys = zip(*points)
    got = step.sample(line.support, xs, ys)
    if not all(got["inside"]):
        raise ValueError(f"support {line.support!r} does not cover every planned pivot")
    levels = [float(z) for z in got["z"]]
    if not all(isfinite(z) for z in levels):
        raise ValueError(f"support {line.support!r} has a non-finite height")
    if line.course is not None:
        max_grade = max(abs(float(g)) for key in ("gx", "gy") for g in got[key])
        if max_grade > 1e-9 or max(levels) - min(levels) > 1e-9:
            raise ValueError(f"support {line.support!r} is not level along course {line.course}")
    return levels


def _plan(step):
    params = step.params
    source = params.get("lines_feature")
    if source is not None:
        if not isinstance(source, str) or not source or "lines" in params:
            raise ValueError("set either lines or a named lines_feature")
        found = step.features(select=[source], columns=["lines"])
        if tuple(found.names) != (source,):
            raise ValueError(f"lines_feature {source!r} is not visible")
        params = found.attrs(0, ["lines"])
    lines = _lines(params)
    frames = _path_frames(step, lines)
    kits = {taxon: _kit(step, taxon) for taxon in sorted({line.kit for line in lines})}
    placements = []
    for line in lines:
        try:
            frame = frames.get(line.path)
            if frame is None:
                raise ValueError(f"path {line.path!r} must be a visible two-vertex path")
            fitted = []
            for span in line.spans(frame.length):
                try:
                    fit = fit_span(frame, span, kits[line.kit], line.course)
                except FitError as error:
                    raise FitError(f"{line.name}/{span.name}: {error}",
                                   dict(error.data, line=line.name, span=span.name)) from error
                for index, (piece, at) in enumerate(fit.placements):
                    key = f"{line.name}__{span.name}__{index}"
                    if len(key) > MAX_KEY:
                        raise ValueError(f"instance key {key!r} exceeds {MAX_KEY} bytes; shorten a line or reservation id")
                    fitted.append((key, piece, at, span))
            levels = _support(step, line, [at for _, _, at, _ in fitted])
            placements.extend((key, piece, at, span, frame, line, levels[i] if levels else None)
                              for i, (key, piece, at, span) in enumerate(fitted))
        except FitError:
            raise
        except ValueError as error:
            raise ValueError(f"line {line.name!r}: {error}") from error
    return placements


def _plan_or_report(step):
    try:
        return _plan(step)
    except FitError as error:
        step.error("unfillable", f"step.{step.id}", str(error),
                   "Move a named boundary or add a kit piece with a safe pitch and bounds.",
                   data=error.data, explain="Fixed spans need whole pitches with measured boxes clear of their named boundaries.")
    except (ValueError, RpcError) as error:
        if isinstance(error, RpcError) and (error.data or {}).get("code"):
            raise
        step.error("params", f"step.{step.id}", str(error),
                   "Check the line, kit facts, named reservations and level support.",
                   explain="A line names a two-point path, a kit taxon and its fixed reservations.")
    return None


def generate(step):
    placements = _plan_or_report(step)
    if placements is None:
        return
    for key, piece, at, _, frame, line, _ in placements:
        options = {"surface": line.support} if line.support is not None else {}
        step.out.instance(key, piece.name, at=at, face=frame.face, **options)


def lint(step):
    """Hold the finished instance transforms to the planned span and its measured faces."""
    producer = step.params.get("producer")
    if not isinstance(producer, str) or not producer:
        step.error("params", f"step.{step.id}", "Expected the generating step's id.",
                   "Set producer to the id of the step that fits these same lines.",
                   explain="The finished instance table supplies the measured transforms and heights.")
        return
    placements = _plan_or_report(step)
    if placements is None:
        return
    # Direct step output is identified by its produced name in the finished table.
    rows = step.instances(columns=("name", "asset", "x", "y", "z", "face", "scale"))
    prefix = f"{producer}#"
    actual = {str(name): (str(asset), (int(x), int(y)), float(z), int(face) / 1000, float(scale))
              for name, asset, x, y, z, face, scale in
              zip(*(rows.get(c, ()) for c in ("name", "asset", "x", "y", "z", "face", "scale")))
              if name.startswith(prefix)}
    for key, piece, at, span, frame, _, level in placements:
        name = f"{producer}#{key}"
        row = actual.pop(name, None)
        if row is not None:
            asset, seen, z, face, scale = row
            lo, hi = frame.project_box(seen, piece.bounds, face)
            if (asset == piece.name and at == seen and face == frame.face and scale == 1.0
                    and (level is None or abs(z - level) <= 1e-9)
                    and lo >= span.start - EPSILON_MM and hi <= frame.protected_end(span) + EPSILON_MM):
                continue
        step.error("placed", f"step.{step.id}", f"{name!r} is missing or differs from its fitted span.",
                   "Check later pins, clears, support edits and the final fit inputs.",
                   data={"instance": name, "span": span.name}, explain="The finished instance table supplies the measured transforms and heights.")
    if actual:
        step.error("placed", f"step.{step.id}", f"Unexpected fitted instances from {producer!r}.",
                   "Use the same lines in the generate and lint steps.",
                   data={"instances": sorted(actual)}, explain="The finished instance table supplies the measured transforms and heights.")
