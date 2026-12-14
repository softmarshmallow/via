"""Measure positive-area draw patches on final triangles. See spec/static-review.md §4."""

from dataclasses import KW_ONLY, dataclass
from decimal import Context, Decimal, localcontext
from fractions import Fraction
from math import gcd

from .geometry import _cross, _dot, _intersection, _lerp, _point, _sub

Ref = tuple[str, str]
Point = tuple[int, int, int]


def _distance(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f"{name}: supply nonnegative integer micrometres")


@dataclass(frozen=True, slots=True)
class Face:
    """One front-wound triangle. Include the instance in source and mesh surface in face."""

    source: str
    face: str
    vertices_um: tuple[Point, Point, Point]
    _: KW_ONLY
    material: str | None = None
    batch: str | None = None
    uncertainty_um: int = 0

    @property
    def ref(self) -> Ref:
        return self.source, self.face

    def __post_init__(self):
        for label in (*self.ref, self.material, self.batch):
            if label is not None and (not isinstance(label, str) or not label.strip()):
                raise ValueError(f"{self.ref}: supply nonempty string labels")
        if None in self.ref:
            raise ValueError(f"{self.ref}: supply source and face IDs")
        _distance(self.uncertainty_um, self.ref)
        try:
            points = tuple(tuple(p) for p in self.vertices_um)
        except TypeError as exc:
            raise ValueError(f"{self.ref}: supply three XYZ points in micrometres") from exc
        if len(points) != 3 or any(len(p) != 3 or any(type(c) is not int for c in p) for p in points):
            raise ValueError(f"{self.ref}: supply three integer XYZ points in micrometres")
        a, b, c = points
        if not any(_cross(_sub(b, a), _sub(c, a))):
            raise ValueError(f"{self.ref}: zero area, check input resolution and winding")
        object.__setattr__(self, "vertices_um", points)


@dataclass(frozen=True, slots=True)
class Overlap:
    first: Ref
    second: Ref
    reason: str
    opposed: bool
    patch_um: tuple[tuple[Fraction, Fraction, Fraction], ...]
    area_mm2: Decimal
    separation_um: Decimal
    uncertainty_um: int


@dataclass(slots=True)
class Stats:
    faces: int = 0
    candidates: int = 0
    findings: int = 0


class _Entry:
    __slots__ = "face", "normal", "bounds"

    def __init__(self, face):
        self.face = face
        a, b, c = face.vertices_um
        n = _cross(_sub(b, a), _sub(c, a))
        divisor = gcd(*n)
        self.normal = tuple(v // divisor for v in n)
        e = face.uncertainty_um
        self.bounds = tuple((min(x) - e, max(x) + e) for x in zip(a, b, c))


def _apart(a, b, limit):
    return any(x > v + limit or u > y + limit for (x, y), (u, v) in zip(a, b))


class _Node:
    """Median split along the widest centre range. Each entry belongs to one leaf."""

    __slots__ = "bounds", "left", "right", "items"

    def __init__(self, entries):
        axes = list(zip(*(entry.bounds for entry in entries)))
        self.bounds = tuple((min(p[0] for p in axis), max(p[1] for p in axis)) for axis in axes)
        if len(entries) <= 8:
            self.items = entries
            return
        self.items = None
        k = max(range(3), key=lambda i: max(map(sum, axes[i])) - min(map(sum, axes[i])))
        entries.sort(key=lambda x: sum(x.bounds[k]))
        mid = len(entries) // 2
        self.left = _Node(entries[:mid])
        self.right = _Node(entries[mid:])

    def query(self, entry, limit):
        if _apart(entry.bounds, self.bounds, limit):
            return
        if self.items is None:
            yield from self.left.query(entry, limit)
            yield from self.right.query(entry, limit)
        else:
            for other in self.items:
                if entry.face.ref < other.face.ref and not _apart(entry.bounds, other.bounds, limit):
                    yield other


def _patch(a, b, n, offset, norm2):
    # Clip B by the three planes perpendicular to A through its edges.
    # These tests commute with projection. Strict rejection also drops shared edges.
    poly = b
    for start, end in zip(a, a[1:] + a[:1]):
        inward = _cross(n, _sub(end, start))
        distances = [_dot(inward, _sub(p, start)) for p in poly]
        if max(distances) <= 0:
            return None
        if min(distances) >= 0:
            continue
        out = []
        p, dp = poly[-1], distances[-1]
        for q, dq in zip(poly, distances):
            if (dp < 0 < dq) or (dq < 0 < dp):
                out.append(_lerp(p, q, Fraction(dp, dp - dq)))
            if dq >= 0:
                out.append(q)
            p, dp = q, dq
        poly = out
    # Triangulate around a local origin. The area vector is parallel to N.
    edges = [_sub(p, poly[0]) for p in poly[1:]]
    twice = abs(sum(_dot(n, _cross(p, q)) for p, q in zip(edges, edges[1:])))
    if not twice:
        return None
    delta = tuple(Fraction(offset * x, norm2) for x in n)
    points = [_sub(p, delta) for p in poly]
    i = points.index(min(points))
    return tuple(points[i:] + points[:i]), Fraction(twice)


def _pair(first, second, limit):
    n = first.normal
    opposed = n != second.normal
    if opposed and n != tuple(-c for c in second.normal):
        return None
    a, b = first.face, second.face
    offset = _dot(n, _sub(b.vertices_um[0], a.vertices_um[0]))
    norm2 = _dot(n, n)
    error = a.uncertainty_um + b.uncertainty_um
    if offset**2 > (limit + error)**2 * norm2:
        return None
    # Axes perpendicular to N do not move under projection. Touching bounds
    # on such an axis leave at most a line, common in assembled grids.
    for k, (x, y), (u, v) in zip(n, first.bounds, second.bounds):
        if k == 0 and (y <= u + error or v <= x + error):
            return None
    if offset == error == 0:
        reason = "coplanar"
    elif (limit >= error and error**2 * norm2 < offset**2 <= (limit - error)**2 * norm2):
        reason = "near_parallel"
    else:
        reason = "unresolved"
    result = _patch(a.vertices_um, b.vertices_um, n, offset, norm2)
    if result is None:
        return None
    points, twice = result
    with localcontext(Context(prec=40)):
        magnitude = Decimal(norm2).sqrt()
        area = Decimal(twice.numerator) / (twice.denominator * 2_000_000) / magnitude
        separation = Decimal(abs(offset)) / magnitude
    return Overlap(a.ref, b.ref, reason, opposed, points, area, separation, error)


def overlaps(faces, *, near_um=0, stats=None):
    """Yield parallel face pairs, including within one batch. Stats counts consumed work."""
    _distance(near_um, "near_um")
    entries = sorted((_Entry(face) for face in faces), key=lambda e: e.face.ref)
    for a, b in zip(entries, entries[1:]):
        if a.face.ref == b.face.ref:
            raise ValueError(f"{a.face.ref}: use a unique instance and face reference")
    if stats is None:
        stats = Stats()
    stats.faces, stats.candidates, stats.findings = len(entries), 0, 0
    if not entries:
        return
    root = _Node(entries.copy())
    for a in entries:
        for b in root.query(a, near_um):
            stats.candidates += 1
            hit = _pair(a, b, near_um)
            if hit is not None:
                stats.findings += 1
                yield hit


def visual_faces(part, *, uncertainty_um):
    """Lift visual triangles from review.geometry.Part. Acknowledge any prior rounding."""
    _distance(uncertainty_um, part.id)
    for index, triangle in enumerate(part.triangles):
        for point in triangle:
            _point(point, part.id)
        vertices = tuple(tuple(c * 1000 for c in p) for p in triangle)
        yield Face(part.id, str(index), vertices, uncertainty_um=uncertainty_um)


@dataclass(frozen=True, slots=True)
class Draw:
    """Culling and optional complete set of coexistent render states for one face."""

    cull: str = "unknown"
    states: frozenset[str] | None = None

    def __post_init__(self):
        if self.cull not in ("back", "front", "none", "unknown"):
            raise ValueError("cull: choose back, front, none or unknown")
        if self.states is not None:
            if isinstance(self.states, str):
                raise ValueError("states: supply a collection of names")
            states = frozenset(self.states)
            if not states or any(not isinstance(s, str) or not s.strip() for s in states):
                raise ValueError("states: supply one or more nonempty names")
            object.__setattr__(self, "states", states)


def compatibility(hit, draws):
    """Check only supplied draw facts. No filtering of the geometric evidence."""
    a = draws.get(hit.first, Draw())
    b = draws.get(hit.second, Draw())
    if a.states and b.states and a.states.isdisjoint(b.states):
        return "exclusive_states"
    if "unknown" in (a.cull, b.cull):
        return "unknown"
    if hit.reason == "coplanar" and "none" not in (a.cull, b.cull):
        if (a.cull == b.cull) == hit.opposed:
            return "exclusive_sides"
    return "possible"


@dataclass(frozen=True, slots=True)
class Exposure:
    sample_um: tuple[Fraction, Fraction, Fraction]
    blocker: Ref | None


def exposure(hit, eye_um, opaque):
    """Test one open ray to the first plane. The caller chooses two-sided blockers."""
    if len(eye_um) != 3 or any(type(c) is not int for c in eye_um):
        raise ValueError("eye_um: supply integer XYZ in micrometres")
    sample = tuple(Fraction(sum(axis), len(axis)) for axis in zip(*hit.patch_um))
    direction = _sub(sample, eye_um)
    if not any(direction):
        raise ValueError("eye_um: choose a viewpoint away from the sample")
    nearest = None
    for face in opaque:
        if face.ref in (hit.first, hit.second):
            continue
        t = _intersection(eye_um, direction, face.vertices_um)
        if t is not None and (nearest is None or (t, face.ref) < nearest):
            nearest = t, face.ref
    return Exposure(sample, nearest[1] if nearest else None)
