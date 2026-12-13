"""Deterministic plant axes, capsule routes and face-local attachment geometry.

This library takes build data in Z-up metres and returns plain geometry. Its named
draws and basic arithmetic follow the vegetation clumps step (R26). It has no
dependency on a renderer, an asset library or persistent state.
"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass
import hashlib
import math


Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]


@dataclass(frozen=True)
class Axis:
    id: str
    parent: str | None
    points: tuple[Vec3, ...]
    radii: tuple[float, ...]


def _draw(seed: int | str, key: str) -> float:
    digest = hashlib.blake2b(f"{seed}:{key}".encode(), digest_size=8).digest()
    return (int.from_bytes(digest, "big") >> 11) / (1 << 53)


def _point(value, size: int, key: str):
    point = tuple(float(component) for component in value)
    if len(point) != size or not all(math.isfinite(component) for component in point):
        raise ValueError(f"{key} needs {size} finite coordinates")
    return point


def _dimension(value: float, key: str) -> float:
    value = float(value)
    if not math.isfinite(value) or value < 0.0:
        raise ValueError(f"{key} needs a finite nonnegative length")
    return value


def _lerp(a: Vec3, b: Vec3, t: float) -> Vec3:
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def tree(
    seed: int | str = 17,
    lean: Vec2 = (0.0, 0.0),
    height: float = 5.0,
    *,
    guides=None,
    sky: SkyExposure | None = None,
) -> tuple[Axis, ...]:
    """Grow tapered woody axes in local Z-up metres.

    Optional sky exposure steers and scales successive shoot increments. Solids
    limit the resulting woody axes, including their radii. Explicit guides edit
    the grown geometry and must also clear the supplied solids.
    """
    height = _dimension(height, "tree height")
    lean = _point(lean, 2, "tree lean")
    if height <= 1.0:
        raise ValueError(
            "tree height must exceed 1 m for the basal sweep and upright leader"
        )

    def swept(point: Vec3) -> Vec3:
        x, y, z = point
        t = min(1.0, max(0.0, z / (height - 0.5)))
        weight = t * (2.0 - t)
        return (x + lean[0] * weight, y + lean[1] * weight, z)

    width = height / 5.0
    stations = (0.16, 0.29, 0.44, 0.58, 0.72, 0.86)
    trunk = tuple(
        (
            (_draw(seed, f"trunk/{i}/x") - 0.5) * 0.28 * width * (1.0 - t),
            (_draw(seed, f"trunk/{i}/y") - 0.5) * 0.28 * width * (1.0 - t),
            0.5 + (height - 1.0) * t,
        )
        for i, t in enumerate(stations)
    )
    trunk = (
        (0.0, 0.0, 0.0),
        (0.0, 0.0, 0.5),
        *trunk,
        (0.0, 0.0, height - 0.5),
        (0.0, 0.0, height),
    )
    axes = [
        Axis(
            "trunk",
            None,
            tuple(map(swept, trunk)),
            tuple(
                r * width
                for r in (
                    0.24,
                    0.195,
                    0.165,
                    0.142,
                    0.115,
                    0.087,
                    0.057,
                    0.039,
                    0.024,
                    0.005,
                )
            ),
        )
    ]

    # The directions alternate around the crown so successive limbs do not
    # crowd one side. Each limb's named draws alter its reach and rise.
    directions = (
        (1.0, 0.0),
        (-0.7, 0.7),
        (0.0, -1.0),
        (0.7, 0.7),
        (-1.0, 0.0),
        (0.7, -0.7),
        (0.0, 1.0),
    )
    rotation = int(_draw(seed, "crown/direction") * len(directions))
    for index, (x, y, z) in enumerate(trunk[2:-1]):
        key = f"limb-{index + 1}"
        dx, dy = directions[(index + rotation) % len(directions)]
        reach = (1.75 - 0.14 * index + 0.42 * _draw(seed, f"{key}/reach")) * width
        rise = (0.40 + 0.48 * _draw(seed, f"{key}/rise")) * width
        limb = (
            (x, y, z),
            (x + 0.45 * dx * reach, y + 0.45 * dy * reach, z + 0.25 * rise),
            (x + 0.80 * dx * reach, y + 0.80 * dy * reach, z + 0.59 * rise),
            (x + dx * reach, y + dy * reach, z + rise),
        )
        radius = (0.075 - 0.007 * index) * width
        axes.append(
            Axis(
                key,
                "trunk",
                tuple(map(swept, limb)),
                (radius, radius * 0.66, radius * 0.34, radius * 0.06),
            )
        )
        for fork, turn in enumerate((1.0, -1.0), 1):
            sx, sy, sz = limb[fork]
            fx, fy = 0.46 * dx - turn * 0.65 * dy, 0.46 * dy + turn * 0.65 * dx
            tips = (
                (sx, sy, sz),
                (sx + fx * reach * 0.37, sy + fy * reach * 0.37, sz + 0.31 * rise),
                (sx + fx * reach * 0.65, sy + fy * reach * 0.65, sz + 0.76 * rise),
            )
            axes.append(
                Axis(
                    f"{key}/twig-{fork}",
                    key,
                    tuple(map(swept, tips)),
                    (radius * 0.4, radius * 0.21, radius * 0.04),
                )
            )
    obstacles = sky.obstacles if sky is not None else ()
    if sky is not None and obstacles:
        axes = _grow_in_sky(axes, sky)
    if not guides:
        return tuple(axes)
    edited = _edit_axes(axes, guides)
    if obstacles:
        for axis in edited:
            for a, b, radius in zip(axis.points, axis.points[1:], axis.radii):
                route(axis.id, ((a, b),), radius, 0.0, obstacles, required=True)
    return edited


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return tuple(x - y for x, y in zip(a, b))


def _dot(a: Vec3, b: Vec3) -> float:
    return sum(x * y for x, y in zip(a, b))


def _length(v: Vec3) -> float:
    return _dot(v, v) ** 0.5


def _cross(a: Vec3, b: Vec3) -> Vec3:
    ax, ay, az = a
    bx, by, bz = b
    return (ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)


def _distances(points: tuple[Vec3, ...]) -> tuple[float, ...]:
    distances = [0.0]
    for a, b in zip(points, points[1:]):
        distances.append(distances[-1] + _length(_sub(b, a)))
    return tuple(distances)


def _station(distances: tuple[float, ...], fraction: float) -> tuple[int, float]:
    target = distances[-1] * fraction
    index = max(1, bisect_left(distances, target))
    start, end = distances[index - 1 : index + 1]
    return index, (target - start) / (end - start)


def _edit_axes(axes: list[Axis], guides) -> tuple[Axis, ...]:
    original = {axis.id: axis for axis in axes}
    unknown = sorted(set(guides) - original.keys())
    if unknown:
        raise ValueError(f"Unknown tree guide axes: {', '.join(unknown)}")

    resolved = {}
    for axis in axes:
        anchor = axis.points[0]
        if axis.parent is not None and resolved[axis.parent] != original[axis.parent]:
            parent = original[axis.parent]
            current = resolved[axis.parent]
            junction = parent.points.index(anchor)
            if axis.parent in guides:
                old = _distances(parent.points)
                index, t = _station(_distances(current.points), old[junction] / old[-1])
                anchor = _lerp(current.points[index - 1], current.points[index], t)
            else:
                anchor = current.points[junction]

        if axis.id in guides:
            points = tuple(
                _point(p, 3, f"{axis.id} guide point") for p in guides[axis.id]
            )
            if not points or _length(_sub(points[0], anchor)) > 1e-8:
                owner = axis.parent if axis.parent is not None else "root"
                raise ValueError(
                    f"{axis.id} guide has a stale anchor on {owner}; expected {anchor} m"
                )
            points = (anchor, *points[1:])
            distances = _distances(points)
            if len(points) < 2 or any(b <= a for a, b in zip(distances, distances[1:])):
                raise ValueError(
                    f"{axis.id} guide needs at least two consecutive distinct points"
                )
            old = _distances(axis.points)
            radii = [axis.radii[0]]
            for distance in distances[1:-1]:
                index, t = _station(old, distance / distances[-1])
                a, b = axis.radii[index - 1 : index + 1]
                radii.append(a + (b - a) * t)
            resolved[axis.id] = Axis(
                axis.id, axis.parent, points, (*radii, axis.radii[-1])
            )
        elif anchor != axis.points[0]:
            delta = _sub(anchor, axis.points[0])
            points = (
                anchor,
                *(tuple(x + d for x, d in zip(p, delta)) for p in axis.points[1:]),
            )
            resolved[axis.id] = Axis(axis.id, axis.parent, points, axis.radii)
        else:
            resolved[axis.id] = axis

    return tuple(resolved.values())


@dataclass(frozen=True)
class Box:
    id: str
    low: Vec3
    high: Vec3

    def __post_init__(self):
        low = _point(self.low, 3, f"{self.id} box low")
        high = _point(self.high, 3, f"{self.id} box high")
        if any(a > b for a, b in zip(low, high)):
            raise ValueError(f"{self.id} box low must precede high")
        object.__setattr__(self, "low", low)
        object.__setattr__(self, "high", high)


# Equal solid-angle bands are uniform in Z. Each ring has antipodal and
# quarter-turn pairs, with staggered azimuths to reduce sampling aliasing.
_SKY_DIRECTIONS = tuple(
    (radial * math.cos(angle), radial * math.sin(angle), z)
    for band in range(8)
    for z in ((band + 0.5) / 8,)
    for radial in (math.sqrt(1.0 - z * z),)
    for azimuth in range(32)
    for angle in (math.tau * (azimuth + 0.5 * (band % 2)) / 32,)
)


@dataclass(frozen=True)
class SkyExposure:
    """Opaque bounds for diffuse upper-hemisphere exposure in tree-local metres.

    The planting surface can support the tree at its origin and should stay
    outside these bounds. A response of 0 disables light-dependent growth
    without changing stem clearance, and a response of 1 uses full strength.
    """

    obstacles: tuple[Box, ...] = ()
    response: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "obstacles", tuple(self.obstacles))
        response = _dimension(self.response, "sky response")
        if response > 1.0:
            raise ValueError("sky response must be between 0 and 1")
        object.__setattr__(self, "response", response)

    def _sample(self, point: Vec3) -> tuple[float, Vec2]:
        visible = tuple(
            direction
            for direction in _SKY_DIRECTIONS
            if not any(
                _line_entry(point, direction, box, limit=math.inf) is not None
                for box in self.obstacles
            )
        )
        exposure = len(visible) / len(_SKY_DIRECTIONS)
        # A small denominator floor tempers the steering from a tiny fissure.
        scale = max(len(visible), len(_SKY_DIRECTIONS) * 0.04)
        bias = tuple(math.fsum(ray[i] for ray in visible) / scale for i in range(2))
        return exposure, bias


def _grow_in_sky(axes: list[Axis], sky: SkyExposure) -> list[Axis]:
    templates = {axis.id: axis for axis in axes}
    grown = {}
    reached = {}
    for axis in axes:
        anchor = axis.points[0]
        if axis.parent is None:
            # An already intersecting root cannot be made clear by steering.
            route(
                axis.id,
                ((anchor, anchor),),
                axis.radii[0],
                0.0,
                sky.obstacles,
                required=True,
            )
        else:
            parent = grown.get(axis.parent)
            if parent is None:
                continue
            junction = templates[axis.parent].points.index(anchor)
            if junction >= reached[axis.parent]:
                continue
            anchor = parent.points[junction]

        points = [anchor]
        radii = [axis.radii[0]]
        reached[axis.id] = 1
        for a, b, radius in zip(axis.points, axis.points[1:], axis.radii[1:]):
            tip = points[-1]
            step = _sub(b, a)
            target = b if tip == a else tuple(pos + d for pos, d in zip(tip, step))
            if sky.response:
                length = _length(step)
                direction = tuple(d / length for d in step)
                exposure, (bx, by) = sky._sample(tip)
                alignment = direction[0] * bx + direction[1] * by
                if axis.parent is None:
                    # Preserve leader dominance and the anchored basal sweep.
                    turn = 0.32 * min(max(tip[2], 0.0), 1.0)
                    extension = 0.95 + 0.05 * exposure
                else:
                    turn = 0.79
                    extension = 0.64 + 0.36 * exposure + 0.23 * alignment
                turn *= sky.response
                extension = 1.0 + sky.response * (extension - 1.0)
                steered = (
                    direction[0] + turn * bx,
                    direction[1] + turn * by,
                    direction[2],
                )
                stride = length * extension / _length(steered)
                target = tuple(pos + stride * d for pos, d in zip(tip, steered))
            result = route(axis.id, ((tip, target),), radii[-1], 0.0, sky.obstacles)
            if len(result.points) > 1:
                endpoint = result.points[-1]
                points.append(endpoint)
                if result.complete:
                    radii.append(radius)
                else:
                    fraction = _length(_sub(endpoint, tip)) / _length(_sub(target, tip))
                    radii.append(radii[-1] + fraction * (radius - radii[-1]))
            if not result.complete:
                break
            reached[axis.id] += 1

        if len(points) > 1:
            grown[axis.id] = Axis(axis.id, axis.parent, tuple(points), tuple(radii))
        elif axis.parent is None:
            raise ValueError("Tree trunk has no clear growth step")
    return list(grown.values())


@dataclass(frozen=True)
class Contact:
    obstacle_id: str
    segment: int
    fraction: float
    point: Vec3


@dataclass(frozen=True)
class Route:
    points: tuple[Vec3, ...]
    blocked_by: str | None
    complete: bool
    contact: Contact | None


class RouteBlocked(ValueError):
    """A required branch has no complete route through the supplied bounds."""

    def __init__(self, branch_id: str, result: Route):
        self.branch_id = branch_id
        self.result = result
        super().__init__(
            f"Required branch {branch_id!r} was blocked by {result.blocked_by!r} "
            f"at {result.contact.point} m (segment {result.contact.segment})"
        )


def _distance2(p: Vec3, box: Box) -> float:
    return sum(
        max(low - x, x - high, 0.0) ** 2 for x, low, high in zip(p, box.low, box.high)
    )


def _line_entry(a: Vec3, delta: Vec3, box: Box, *, limit: float = 1.0) -> float | None:
    entry, exit = 0.0, limit
    for start, change, low, high in zip(a, delta, box.low, box.high):
        if change == 0.0:
            if not low <= start <= high:
                return None
            continue
        near, far = sorted(((low - start) / change, (high - start) / change))
        entry = max(entry, near)
        exit = min(exit, far)
        if entry > exit:
            return None
    return entry


def _hit(a: Vec3, b: Vec3, box: Box, reach: float) -> float | None:
    """First contact on a segment with the Euclidean offset of a closed box.

    Box-plane crossings split the distance-to-box function into quadratic
    pieces. Each piece has one minimum and a monotone path to it from the left.
    """
    delta = tuple(y - x for x, y in zip(a, b))
    if reach == 0.0:
        # Interval overlap detects contact with zero-width faces even when
        # interpolating the segment at the entry does not land exactly on it.
        return _line_entry(a, delta, box)
    # Account for roundoff on closed tangencies, proportionally to the radius.
    limit = reach * reach * (1.0 + 2e-14)
    cuts = {0.0, 1.0}
    for start, change, low, high in zip(a, delta, box.low, box.high):
        if change:
            cuts.update(
                t
                for t in ((low - start) / change, (high - start) / change)
                if 0.0 < t < 1.0
            )
    ordered = sorted(cuts)
    for left, right in zip(ordered, ordered[1:]):
        if _distance2(_lerp(a, b, left), box) <= limit:
            return left
        middle = (left + right) * 0.5
        slope, curvature = 0.0, 0.0
        for start, change, low, high in zip(a, delta, box.low, box.high):
            value = start + change * middle
            if value < low or value > high:
                boundary = low if value < low else high
                slope += change * (value - boundary)
                curvature += change * change
        nearest = (
            max(left, min(right, middle - slope / curvature)) if curvature else middle
        )
        if _distance2(_lerp(a, b, nearest), box) > limit:
            continue
        # The left endpoint is clear. Retain the first constrained side.
        for _ in range(52):
            middle = (left + nearest) * 0.5
            if _distance2(_lerp(a, b, middle), box) <= limit:
                nearest = middle
            else:
                left = middle
        return nearest
    if _distance2(b, box) <= limit:
        return 1.0
    return None


def _first_contact(
    path: tuple[Vec3, ...], boxes: tuple[Box, ...], reach: float
) -> Contact | None:
    for segment, (a, b) in enumerate(zip(path, path[1:])):
        hits = []
        for box in boxes:
            # This interval check is a broad phase only. The exact test uses
            # rounded corners and detects obstacles between authored samples.
            if any(
                max(x, y) + reach < low or min(x, y) - reach > high
                for x, y, low, high in zip(a, b, box.low, box.high)
            ):
                continue
            fraction = _hit(a, b, box, reach)
            if fraction is not None:
                hits.append((fraction, box.id))
        if hits:
            fraction, obstacle_id = min(hits)
            return Contact(obstacle_id, segment, fraction, _lerp(a, b, fraction))
    return None


def route(
    branch_id: str,
    paths,
    radius: float,
    clearance: float,
    obstacles,
    required: bool = False,
) -> Route:
    """Choose the first clear path, or clip the first one before contact."""
    reach = _dimension(radius, "route radius") + _dimension(
        clearance, "route clearance"
    )
    reach = _dimension(reach, "route total reach")
    boxes = tuple(obstacles)
    first_blocked = None
    for candidate in paths:
        points = tuple(_point(p, 3, f"{branch_id} route point") for p in candidate)
        if len(points) < 2:
            raise ValueError(
                f"{branch_id} needs at least two route points per candidate"
            )
        contact = _first_contact(points, boxes, reach)
        if contact is None:
            return Route(points, None, True, None)
        if first_blocked is None:
            first_blocked = points, contact
    if first_blocked is None:
        raise ValueError(f"{branch_id} needs at least one route candidate")

    points, contact = first_blocked
    segment, fraction = contact.segment, contact.fraction
    safe = points[:segment]
    if fraction > 0.0:
        a, b = points[segment : segment + 2]
        safe += (a,)
        # Back away up to one micrometre in the largest component, but leave
        # the segment's clear start usable when contact was very close.
        span = max(abs(y - x) for x, y in zip(a, b))
        if span:
            end = _lerp(a, b, max(0.0, fraction - 1e-6 / span))
            if end != a:
                safe += (end,)
    result = Route(safe, contact.obstacle_id, False, contact)
    if required:
        raise RouteBlocked(branch_id, result)
    return result


@dataclass(frozen=True)
class Face:
    id: str
    origin: Vec3
    u: Vec3
    v: Vec3
    size: Vec2

    def __post_init__(self):
        for field, size in (("origin", 3), ("u", 3), ("v", 3), ("size", 2)):
            object.__setattr__(
                self,
                field,
                _point(getattr(self, field), size, f"{self.id} face {field}"),
            )
        if min(self.size) <= 0.0:
            raise ValueError(f"{self.id} face dimensions must be positive")
        for a, b, target in (
            (self.u, self.u, 1.0),
            (self.v, self.v, 1.0),
            (self.u, self.v, 0.0),
        ):
            if abs(sum(x * y for x, y in zip(a, b)) - target) > 1e-9:
                raise ValueError(
                    f"{self.id} face axes must be perpendicular unit vectors"
                )

    @property
    def normal(self) -> Vec3:
        ux, uy, uz = self.u
        vx, vy, vz = self.v
        return (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)

    def point(self, uv: Vec2) -> Vec3:
        s, t = _point(uv, 2, f"{self.id} face position")
        if not (0.0 <= s <= self.size[0] and 0.0 <= t <= self.size[1]):
            raise ValueError(
                f"{self.id} face position {(s, t)} falls outside its bounds"
            )
        return tuple(o + s * u + t * v for o, u, v in zip(self.origin, self.u, self.v))


@dataclass(frozen=True)
class Attachment:
    host_id: str
    point: Vec3
    normal: Vec3


@dataclass(frozen=True)
class Triangle:
    """One explicitly selected receiving face, wound toward the exposed side."""

    id: str
    a: Vec3
    b: Vec3
    c: Vec3

    def __post_init__(self):
        for key in ("a", "b", "c"):
            object.__setattr__(
                self, key, _point(getattr(self, key), 3, f"{self.id} triangle {key}")
            )
        if _length(_cross(_sub(self.b, self.a), _sub(self.c, self.a))) == 0.0:
            raise ValueError(f"{self.id} triangle needs three noncollinear vertices")


def raycast(
    origin: Vec3, direction: Vec3, triangles, max_distance: float
) -> Attachment | None:
    """Return the nearest front-side hit among caller-supplied receiving triangles."""
    origin = _point(origin, 3, "ray origin")
    direction = _point(direction, 3, "ray direction")
    max_distance = _dimension(max_distance, "ray max distance")
    length = _length(direction)
    if length == 0.0:
        raise ValueError("ray direction must be nonzero")
    direction = tuple(x / length for x in direction)
    hits = []
    for triangle in triangles:
        ab, ac = _sub(triangle.b, triangle.a), _sub(triangle.c, triangle.a)
        normal = _cross(ab, ac)
        area = _length(normal)
        normal = tuple(x / area for x in normal)
        cosine = _dot(normal, direction)
        if cosine >= -1e-12:
            continue
        distance = _dot(normal, _sub(triangle.a, origin)) / cosine
        if not 0.0 <= distance <= max_distance:
            continue
        point = tuple(x + distance * d for x, d in zip(origin, direction))
        edges = (
            (ab, _sub(point, triangle.a)),
            (_sub(triangle.c, triangle.b), _sub(point, triangle.b)),
            (_sub(triangle.a, triangle.c), _sub(point, triangle.c)),
        )
        if any(
            _dot(normal, _cross(edge, to_point)) < -1e-12 * area
            for edge, to_point in edges
        ):
            continue
        hits.append((distance, triangle.id, Attachment(triangle.id, point, normal)))
    return min(hits, key=lambda hit: hit[:2])[2] if hits else None


def vine(id: str, face: Face, support, free_tip: float = 0.35, radius: float = 0.025):
    """Return the supported centreline, a curling free tip, and host contacts."""
    free_tip = _dimension(free_tip, "vine free tip")
    radius = _dimension(radius, "vine radius")
    normal = face.normal
    points = tuple(face.point(uv) for uv in support)
    if len(points) < 2 or any(a == b for a, b in zip(points, points[1:])):
        raise ValueError(
            f"{id} needs two or more consecutive distinct support positions on {face.id}"
        )

    attachments = tuple(Attachment(face.id, p, normal) for p in points)
    # Offset the supported centreline by its radius, leaving contact points on
    # the surface. The free tip extends its last tangent, bends away from the
    # host, and droops along world Z.
    axis_points = tuple(
        tuple(x + radius * n for x, n in zip(p, normal)) for p in points
    )
    radii = (radius,) * len(axis_points)
    if free_tip:
        start = axis_points[-1]
        delta = tuple(y - x for x, y in zip(points[-2], points[-1]))
        length = sum(d * d for d in delta) ** 0.5
        tangent = tuple(d / length for d in delta)
        # Project gravity onto the host plane. Droop cannot drive the tip
        # back through a sloped or underside host.
        gravity = tuple(normal[2] * n - (i == 2) for i, n in enumerate(normal))
        for t in (1 / 3, 2 / 3, 1.0):
            axis_points += (
                tuple(
                    pos + free_tip * t * (0.8 * d + t * (0.48 * n + 0.42 * t * g))
                    for pos, d, n, g in zip(start, tangent, normal, gravity)
                ),
            )
            radii += (radius * (1.0 - 0.9 * t),)
    return Axis(id, None, axis_points, radii), attachments


@dataclass(frozen=True)
class Rect:
    low: Vec2
    high: Vec2

    def __post_init__(self):
        low = _point(self.low, 2, "exclusion low")
        high = _point(self.high, 2, "exclusion high")
        if any(a > b for a, b in zip(low, high)):
            raise ValueError("exclusion low must precede high")
        object.__setattr__(self, "low", low)
        object.__setattr__(self, "high", high)

    def contains(self, s: float, t: float) -> bool:
        return self.low[0] <= s <= self.high[0] and self.low[1] <= t <= self.high[1]


def coverage(
    face: Face, exclusions=(), spacing: float = 0.2, seed: int | str = 17
) -> tuple[Attachment, ...]:
    """Return jittered surface contacts outside the closed face-local exclusions."""
    spacing = _dimension(spacing, "coverage spacing")
    if spacing == 0.0:
        raise ValueError("coverage spacing must be positive")
    width, height = face.size
    normal = face.normal
    exclusions = tuple(exclusions)
    points = []
    for j in range(math.ceil(height / spacing)):
        y = j * spacing
        for i in range(math.ceil(width / spacing)):
            x = i * spacing
            key = f"{face.id}/{i}/{j}"
            s = x + min(spacing, width - x) * (0.12 + 0.76 * _draw(seed, f"{key}/s"))
            t = y + min(spacing, height - y) * (0.12 + 0.76 * _draw(seed, f"{key}/t"))
            if not any(rect.contains(s, t) for rect in exclusions):
                points.append(Attachment(face.id, face.point((s, t)), normal))
    return tuple(points)
