"""Check final assembled faces in world millimetres. See spec/static-review.md."""

from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from math import ceil

Point = tuple[int, int, int]
Triangle = tuple[Point, Point, Point]


@dataclass(frozen=True)
class Part:
    id: str
    triangles: tuple[Triangle, ...]
    colliders: tuple[Triangle, ...] = ()
    category: str = "solid"


@dataclass(frozen=True)
class Support:
    id: str
    triangles: tuple[Triangle, ...]


@dataclass(frozen=True)
class Envelope:
    half_width_mm: int
    height_mm: int
    head_mm: int
    tolerance_mm: int


@dataclass(frozen=True)
class Finding:
    part: str | None
    source: str
    reason: str
    at_mm: Point
    distance_mm: int
    deficit_mm: int


def _point(p, label):
    if len(p) != 3 or any(type(n) is not int for n in p):
        raise ValueError(f"{label}: supply three integer world millimetres")


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k - z*j, z*i - x*k, x*j - y*i


def _validate(items):
    seen = set()
    for item in items:
        if not isinstance(item.id, str) or not item.id.strip() or item.id in seen:
            raise ValueError(f"Expected a unique nonempty ID, got {item.id!r}")
        seen.add(item.id)
        if isinstance(item, Part) and (not isinstance(item.category, str) or not item.category):
            raise ValueError(f"{item.id}: supply a category")
        for face in (*item.triangles, *getattr(item, "colliders", ())):
            if len(face) != 3:
                raise ValueError(f"{item.id}: supply triangles")
            for p in face:
                _point(p, item.id)
            a, b, c = face
            if not any(_cross(_sub(b, a), _sub(c, a))):
                raise ValueError(f"{item.id}: remove zero-area triangle")


def _faces(parts):
    for part in parts:
        for source, faces in (("visual", part.triangles), ("collider", part.colliders)):
            for face in faces:
                yield part, source, face


def _lerp(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def _clip(poly, limits):
    """Sutherland-Hodgman. Keep closed boundaries, including line and point contacts."""
    for axis, low, high in limits:
        for sign, bound in ((1, low), (-1, high)):
            if not poly:
                return []
            a, out = poly[-1], []
            for b in poly:
                da = sign * (a[axis] - bound)
                db = sign * (b[axis] - bound)
                if (da < 0) != (db < 0):
                    out.append(_lerp(a, b, Fraction(da, da - db)))
                if db >= 0:
                    out.append(b)
                a = b
            poly = out
    return poly


class _Segment:
    """Exact rational fractions along a segment. Keep cross products unnormalised."""

    def __init__(self, a, b):
        self.a, self.b = a, b
        self.dx, self.dy, self.dz = _sub(b, a)
        self.square = self.dx**2 + self.dy**2
        if not self.square:
            raise ValueError(f"route at {a}: give the segment a nonzero horizontal run")
        with localcontext() as ctx:
            ctx.prec = 40
            self.length = Fraction(Decimal(self.square).sqrt())

    def project(self, face):
        for p in face:
            x, y, z = _sub(p, self.a)
            t = Fraction(x * self.dx + y * self.dy, self.square)
            yield t, self.dx * y - self.dy * x, z - t * self.dz

    def at(self, t):
        return tuple(round(v) for v in _lerp(self.a, self.b, t))

    def intervals(self, supports, tolerance):
        intervals = []
        for support in supports:
            for face in support.triangles:
                poly = _clip(list(self.project(face)), ((0, 0, 1), (1, 0, 0), (2, -tolerance, tolerance)))
                if poly:
                    intervals.append((min(poly)[0], max(poly)[0]))
        return sorted(intervals)

    def hits(self, parts, body):
        side = body.half_width_mm * self.length
        limits = ((0, 0, 1), (1, -side, side), (2, 0, body.height_mm))
        for part, source, face in _faces(parts):
            poly = _clip(list(self.project(face)), limits)
            if not poly:
                continue
            _, lateral, height = zip(*poly)
            near = max(min(lateral), -max(lateral), 0)
            low = min(height)
            if near >= side or low >= body.height_mm or max(height) <= 0:
                continue
            if near:
                reason, deficit = "width", body.half_width_mm - near / self.length
            else:
                reason = "headroom" if low >= body.head_mm else "body"
                deficit = body.height_mm - low
            yield min(poly)[0], bool(near), part.id, source, reason, deficit


def _first_gap(segments, supports, tolerance):
    """Merge closed support intervals along the route. A turn alone is not contact."""
    distance = end = 0
    last, t = segments[0], 0
    for segment in segments:
        for start, stop in segment.intervals(supports, tolerance):
            begin = distance + start * segment.length
            if begin > end:
                return end, begin - end, last.at(t)
            finish = distance + stop * segment.length
            if finish > end:
                end, last, t = finish, segment, stop
        distance += segment.length
    if end < distance:
        return end, distance - end, last.at(t)
    return None


def clearance(route, envelope, parts, supports):
    """Return the first obstruction or centre-line support gap, or None."""
    route, parts, supports = tuple(route), tuple(parts), tuple(supports)
    if len(route) < 2:
        raise ValueError("route needs at least two points")
    for p in route:
        _point(p, "route")
    if (any(type(v) is not int for v in vars(envelope).values())
            or not 0 < envelope.head_mm < envelope.height_mm
            or envelope.half_width_mm <= 0 or envelope.tolerance_mm < 0):
        raise ValueError("Use positive envelope mm, head below height and nonnegative tolerance")
    _validate(parts)
    _validate(supports)
    segments = [_Segment(a, b) for a, b in zip(route, route[1:])]
    distance = 0
    findings = []
    gap = _first_gap(segments, supports, envelope.tolerance_mm)
    if gap:
        start, span, at = gap
        findings.append((start, 2, "", "support", "support", span, at))
    for segment in segments:
        for t, side, name, source, reason, deficit in segment.hits(parts, envelope):
            findings.append((distance + segment.length * t, int(side), name, source, reason,
                             deficit, segment.at(t)))
        distance += segment.length
    if not findings:
        return None
    along, _, name, source, reason, deficit, at = min(
        findings, key=lambda f: (*f[:4], -f[5], f[4], f[6]))
    return Finding(name or None, source, reason, at, round(along), ceil(deficit))


@dataclass(frozen=True)
class Reservation:
    id: str
    support: str
    start_mm: Point
    end_mm: Point
    half_width_mm: int
    bottom_mm: int
    top_mm: int
    exclude: tuple[str, ...]


@dataclass(frozen=True)
class Conflict:
    reservation: str
    part: str | None
    reason: str


def _inside(poly, limits):
    """A convex clipped polygon meets the interior unless entirely on one boundary."""
    poly = _clip(poly, limits)
    return bool(poly) and all(max(p[i] for p in poly) > low and min(p[i] for p in poly) < high
                              for i, low, high in limits)


def conflicts(reservation, parts, supports, entry):
    """Check the named support, horizontal approach vector and excluded part categories."""
    r = reservation
    _point(r.start_mm, r.id)
    _point(r.end_mm, r.id)
    if (not all(isinstance(s, str) and s.strip() for s in (r.id, r.support, *r.exclude))
            or isinstance(r.exclude, str) or not r.exclude
            or any(type(v) is not int for v in (r.half_width_mm, r.bottom_mm, r.top_mm))
            or r.half_width_mm <= 0 or r.top_mm <= r.bottom_mm):
        raise ValueError(f"{r.id}: check support, categories, positive width and vertical limits")
    if len(entry) != 2 or any(type(v) is not int for v in entry) or not any(entry):
        raise ValueError(f"{r.id}: supply a nonzero integer XY entry vector")
    parts, supports = tuple(parts), tuple(supports)
    _validate(parts)
    _validate(supports)
    line = _Segment(r.start_mm, r.end_mm)
    result = []
    if entry[0] * line.dx + entry[1] * line.dy <= 0:
        result.append(Conflict(r.id, None, "entry"))
    if _first_gap([line], [s for s in supports if s.id == r.support], 0):
        result.append(Conflict(r.id, None, "support"))
    side = r.half_width_mm * line.length
    limits = ((0, 0, 1), (1, -side, side), (2, r.bottom_mm, r.top_mm))
    blocked = {part.id for part, _, face in _faces(parts)
               if part.category in r.exclude and _inside(list(line.project(face)), limits)}
    result.extend(Conflict(r.id, name, "overlap") for name in sorted(blocked))
    return tuple(result)


@dataclass(frozen=True)
class Visibility:
    visible: Fraction
    occluders: tuple[str | None, ...]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _intersection(eye, direction, face):
    a, b, c = face
    ab, ac = _sub(b, a), _sub(c, a)
    normal = _cross(direction, ac)
    det = _dot(ab, normal)
    if not det:
        return None
    origin = _sub(eye, a)
    u = Fraction(_dot(origin, normal), det)
    if not 0 <= u <= 1:
        return None
    q = _cross(origin, ab)
    v = Fraction(_dot(direction, q), det)
    if v < 0 or u + v > 1:
        return None
    t = Fraction(_dot(ac, q), det)
    return t if 0 < t < 1 else None


def sightlines(eye, samples, parts, *, ignored=("transparent", "foliage")):
    """Trace an open segment to each target sample through double-sided visual faces."""
    samples, parts = tuple(samples), tuple(parts)
    _point(eye, "eye")
    _validate(parts)
    if not samples:
        raise ValueError("Supply at least one target sample")
    ignored = frozenset(ignored)
    hits = []
    for sample in samples:
        _point(sample, "target sample")
        direction = _sub(sample, eye)
        if not any(direction):
            raise ValueError("A target sample coincides with the eye")
        first = min(((t, part.id) for part in parts if part.category not in ignored
                     for face in part.triangles
                     if (t := _intersection(eye, direction, face)) is not None), default=None)
        hits.append(first[1] if first else None)
    return Visibility(Fraction(hits.count(None), len(samples)), tuple(hits))
