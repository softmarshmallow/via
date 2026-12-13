"""Seeded surface growth on a connected set of oriented rectangles."""

from dataclasses import dataclass
from itertools import combinations, pairwise
from math import sqrt

from . import (
    Attachment,
    Axis,
    Box,
    Face,
    Vec3,
    _cross,
    _dimension,
    _distance2,
    _dot,
    _draw,
    _first_contact,
    _hit,
    _length,
    _lerp,
    _point,
    _sub,
)

_EPS = 1e-9
_UP = (0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Climber:
    axes: tuple[Axis, ...]
    contacts: dict[str, tuple[Attachment | None, ...]]


def _advance(p, d, distance):
    return tuple(x + distance * y for x, y in zip(p, d))


def _unit(d):
    size = _length(d)
    if size <= _EPS:
        raise ValueError("Climbing direction must be nonzero")
    return tuple(x / size for x in d)


def _project(d, n):
    return _advance(d, n, -_dot(d, n))


@dataclass(frozen=True)
class _Edge:
    face: Face
    start: Vec3
    along: Vec3
    out: Vec3
    span: float


def _edges(face):
    for i, (across, along) in enumerate(((face.u, face.v), (face.v, face.u))):
        for side in (0, 1):
            start = _advance(face.origin, across, side * face.size[i])
            out = tuple(x * (2 * side - 1) for x in across)
            yield _Edge(face, start, along, out, face.size[1 - i])


def _overlap(a, b):
    """Separating axes for coplanar rectangles with the same exposed side."""
    if _length(_sub(a.normal, b.normal)) > _EPS:
        return False
    if abs(_dot(_sub(a.origin, b.origin), a.normal)) > _EPS:
        return False
    for source, other in ((a, b), (b, a)):
        for axis, limit in zip((source.u, source.v), source.size):
            start = _dot(_sub(other.origin, source.origin), axis)
            du = _dot(other.u, axis) * other.size[0]
            dv = _dot(other.v, axis) * other.size[1]
            if start + max(0, du) + max(0, dv) <= _EPS:
                return False
            if start + min(0, du) + min(0, dv) >= limit - _EPS:
                return False
    return True


def _seams(boundaries):
    """Index actual common intervals, including T subdivisions of a long edge."""
    links = {edge: [] for edges in boundaries.values() for edge in edges}
    for a, b in combinations(links, 2):
        if a.face == b.face or _length(_cross(a.along, b.along)) > _EPS:
            continue
        delta = _sub(b.start, a.start)
        if _length(_cross(delta, a.along)) > _EPS:
            continue
        start = _dot(delta, a.along)
        end = start + b.span * _dot(a.along, b.along)
        low, high = max(0.0, min(start, end)), min(a.span, max(start, end))
        if high - low <= _EPS:
            continue
        # Adjacent oriented patches traverse their common boundary oppositely.
        if _dot(_cross(a.face.normal, a.out), _cross(b.face.normal, b.out)) > 0:
            continue
        if _dot(a.face.normal, b.face.normal) <= -1 + _EPS:
            continue
        for source, target in ((a, b), (b, a)):
            limits = sorted(
                _dot(_sub(_advance(a.start, a.along, t), source.start), source.along)
                for t in (low, high)
            )
            for lo, hi, other in links[source]:
                if min(hi, limits[1]) - max(lo, limits[0]) > _EPS:
                    raise ValueError(
                        f"Ambiguous seam on {source.face.id}: {other.face.id}, {target.face.id}"
                    )
            links[source].append((*limits, target))
    return links


def _local(face, point):
    delta = _sub(point, face.origin)
    return tuple(_dot(delta, d) for d in (face.u, face.v, face.normal))


def _touches(a, b, box, ra, rb):
    """Test the full sweep of a linearly tapering span against a closed box."""
    if ra == rb:
        return _hit(a, b, box, ra) is not None
    delta = _sub(b, a)
    dr = rb - ra
    cuts = {0.0, 1.0}
    for start, change, lo, hi in zip(a, delta, box.low, box.high):
        if change:
            for boundary in (lo, hi):
                t = (boundary - start) / change
                if 0 < t < 1:
                    cuts.add(t)

    def touches(t):
        return _distance2(_lerp(a, b, t), box) <= (ra + dr * t) ** 2 * (1 + 2e-14)

    # Between box planes, squared distance minus squared radius is quadratic.
    # Check each endpoint and any interior minimum, even for thin blockers.
    ordered = sorted(cuts)
    if any(map(touches, ordered)):
        return True
    for left, right in pairwise(ordered):
        mid = (left + right) / 2
        slope, curvature = -dr * (ra + dr * mid), -dr * dr
        for x, dx, lo, hi in zip(a, delta, box.low, box.high):
            value = x + dx * mid
            if value < lo or value > hi:
                slope += dx * (value - (lo if value < lo else hi))
                curvature += dx * dx
        if curvature > 0:
            t = mid - slope / curvature
            if left < t < right and touches(t):
                return True
    return False


def _trace(face, point, heading, budget, radius, boundaries, links, taper):
    """Unfold a step across seams, charging the actual bend to its length."""
    samples = []

    def record(host, anchor, center):
        samples.append((center, Attachment(host.id, anchor, host.normal), radius))

    # The radius change consumes part of the centreline length. Through a
    # convex miter hold the radius fixed for both legs of the bend.
    speed_scale = sqrt(1 - taper * taper)
    for _ in range(32):
        exits = []
        for edge in boundaries[face.id]:
            speed = _dot(heading, edge.out)
            if speed > _EPS:
                distance = _dot(_sub(edge.start, point), edge.out) / speed
                exits.append((max(0.0, distance), edge))
        distance, edge = min(exits, key=lambda pair: pair[0])
        travel = min(distance / speed_scale, budget)
        point = _advance(point, heading, travel * speed_scale)
        radius -= travel * taper
        center = _advance(point, face.normal, radius)
        if travel > _EPS:
            record(face, point, center)
        budget -= travel
        if budget <= _EPS:
            return samples, face, heading, False

        t = _dot(_sub(point, edge.start), edge.along)
        targets = [
            other for low, high, other in links[edge] if low - _EPS <= t <= high + _EPS
        ]
        if len(targets) != 1:
            break
        other = targets[0]
        host = other.face
        if _dot(face.normal, other.out) < -_EPS:
            break  # Re-entrant fold. Do not force the stem into the inside corner.
        if _length(_sub(face.normal, host.normal)) > _EPS:
            # Intersect the two offset planes. Both legs remain a full radius
            # outside their respective half spaces, unlike a chord of the bend.
            reach = (
                radius
                * _dot(edge.out, host.normal)
                / (1 + _dot(face.normal, host.normal))
            )
            if 2 * reach > budget:
                # Continue at the edge next step if this step was nearly spent.
                return samples, face, heading, not samples
            record(face, point, _advance(center, edge.out, reach))
            record(host, point, _advance(point, host.normal, radius))
            budget -= 2 * reach
        heading = _advance(
            _project(heading, edge.out), other.out, -_dot(heading, edge.out)
        )
        face = host
        if budget <= _EPS:
            return samples, face, heading, False
    return samples, face, heading, True


def cling(
    id,
    faces,
    root,
    *,
    seed=1,
    length=3.0,
    radius=0.018,
    free_tip=0.15,
    blockers=(),
    guide=None,
    required_face=None,
    profile="standard",
):
    """Grow a leader and up to five laterals, with short side shoots for ivy.

    Length bounds the supported leader. Each optional terminal extension
    is separately limited by free_tip.
    """
    if profile not in ("standard", "ivy"):
        raise ValueError(f"{id} unknown climbing profile {profile!r}")
    ivy = profile == "ivy"
    length = _dimension(length, f"{id} length")
    radius = _dimension(radius, f"{id} radius")
    free_tip = _dimension(free_tip, f"{id} free tip")
    if radius <= _EPS or length == 0:
        raise ValueError(f"{id} needs positive length and radius")
    if guide is not None:
        guide = _unit(_point(guide, 3, f"{id} guide"))
    hosts = {}
    for face in sorted(faces, key=lambda f: f.id):
        if not face.id or face.id in hosts:
            raise ValueError(f"{id} duplicate or empty face name {face.id!r}")
        hosts[face.id] = face
    for a, b in combinations(hosts.values(), 2):
        if _overlap(a, b):
            raise ValueError(f"{id} overlapping faces {a.id} and {b.id}")
    boundaries = {name: tuple(_edges(f)) for name, f in hosts.items()}
    links = _seams(boundaries)
    panels = [(f, Box(f.id, (0, 0, 0), (*f.size, 0))) for f in hosts.values()]
    blockers = tuple(blockers)

    if ivy:
        blockers = tuple(sorted(blockers, key=lambda box: box.id))

    def obstruction(a, b, ra, rb):
        if ivy:
            for box in blockers:
                if _touches(a, b, box, ra, rb):
                    return box.id
        else:
            hit = _first_contact((a, b), blockers, radius)
            if hit:
                return hit.obstacle_id
        # In panel space a finite rectangle is a zero-depth box. Permit
        # tangency here, including on the receiving face itself.
        for f, panel in panels:
            if _touches(
                _local(f, a), _local(f, b), panel, max(0, ra - _EPS), max(0, rb - _EPS)
            ):
                return f.id
        return None

    name, uv = root
    if name not in hosts:
        raise ValueError(f"{id} unknown root face {name!r}")
    base = hosts[name]
    try:
        anchor = base.point(uv)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{id} invalid root on {name}: {exc}") from exc
    origin = _advance(anchor, base.normal, radius)
    blocked = obstruction(origin, origin, radius, radius)
    if blocked is not None:
        raise ValueError(f"{id} root on {name} obstructed by {blocked}")

    axes, contacts = [], {}
    stopped_by = set()

    def grow(key, parent, face, point, heading, remaining, basal, order):
        points = [_advance(point, face.normal, basal)]
        radii = [basal]
        attached = [Attachment(face.id, point, face.normal)]
        buds = {}
        if order == 0:
            buds = {step: i for i, step in enumerate((2, 5, 8, 11, 14))}
        elif ivy and order == 1:
            step = 0
            for i in range(4):
                step += 1 + int(3 * _draw(seed, f"{key}/{i}/spacing"))
                buds[step] = i
        joints = []
        # A smaller branch shares the fork then narrows on its first step.
        mature = (
            basal if not order else basal * (0.43 + 0.16 * _draw(seed, f"{key}/girth"))
        )
        terminal = mature * 0.23
        for step in range(256):
            if remaining <= _EPS:
                break
            up = _project(_UP, face.normal)
            drift = 0.45 * (_draw(seed, f"{key}/{step}") - 0.5)
            preferred = _advance(heading, up, 0.055)
            if guide is not None:
                preferred = _advance(preferred, _project(guide, face.normal), 0.45)
            lateral = _cross(heading, face.normal)
            budget = min(remaining, 0.085 if order == 2 else 0.14)
            taper = 0.0
            if ivy:
                at_fork = order and step == 0 and remaining > budget
                target = mature if at_fork else terminal
                run = budget if at_fork else remaining
                taper = min(0.5, (radii[-1] - target) / run)
            for turn in (drift, 0.8, -0.8):
                direction = _unit(_advance(preferred, lateral, turn))
                samples, next_face, next_heading, stop = _trace(
                    face, point, direction, budget, radii[-1], boundaries, links, taper
                )
                previous, prior = points[-1], radii[-1]
                for center, contact, r in samples:
                    obstacle = obstruction(previous, center, prior, r)
                    if obstacle is not None:
                        stopped_by.add(obstacle)
                        break
                    previous, prior = center, r
                else:
                    break
            else:
                break
            for center, contact, r in samples:
                points.append(center)
                attached.append(contact)
                radii.append(r)
            if stop or not samples:
                break
            point, face, heading = attached[-1].point, next_face, next_heading
            remaining -= budget
            if step in buds:
                joints.append((buds[step], face, point, heading, radii[-1]))

        if len(points) < 2:
            return
        if free_tip:
            tangent = _unit(_sub(points[-1], points[-2]))
            normal = attached[-1].normal
            tip_base = radii[-1]
            lifts = (0.24, 0.55, 0.91) if ivy else (0.45,)
            curl = (_draw(seed, f"{key}/curl") - 0.5) if ivy else 0
            extension = free_tip
            if ivy:
                extension *= 0.55 + 0.45 * _draw(seed, f"{key}/tip")
            for i, lift in enumerate(lifts, 1):
                direction = _advance(tangent, normal, lift)
                if ivy:
                    direction = _advance(
                        direction, _cross(tangent, normal), i * curl * 0.6
                    )
                tip = _advance(points[-1], _unit(direction), extension / len(lifts))
                r = tip_base * ((1 - 0.8 * i / len(lifts)) if ivy else 0.2)
                if (
                    obstruction(points[-1], tip, radii[-1], r if ivy else radius)
                    is not None
                ):
                    break
                points.append(tip)
                attached.append(None)
                radii.append(r)
        axes.append(Axis(key, parent, tuple(points), tuple(radii)))
        contacts[key] = tuple(attached)

        for i, host, anchor, heading, girth in joints:
            child = f"{key}/{i}"
            side = -sign if i % 2 == 0 else sign
            angle = 1.65
            span = length * (0.35 + 0.25 * _draw(seed, child))
            if order == 1:
                if _draw(seed, f"{key}/side") < 0.5:
                    side = -side
                angle = 0.8 + 1.8 * _draw(seed, f"{child}/angle")
                span = min(length * 0.24, 0.24 + 0.49 * _draw(seed, child))
            direction = _unit(
                _advance(heading, _cross(heading, host.normal), side * angle)
            )
            grow(child, key, host, anchor, direction, span, girth, order + 1)

    up = _project(_UP, base.normal)
    if _length(up) <= _EPS:
        up = base.v
    up = _unit(up)
    sign = 1 if _draw(seed, "side") < 0.5 else -1
    slope = sign * (0.55 + 0.55 * _draw(seed, "slope"))
    start = _unit(_advance(up, _cross(up, base.normal), slope))
    if guide is not None and _length(_project(guide, base.normal)) > _EPS:
        start = _unit(_advance(start, _unit(_project(guide, base.normal)), 3.0))
    grow(id, None, base, anchor, start, length, radius, 0)

    if required_face is not None and not any(
        c and c.host_id == required_face for path in contacts.values() for c in path
    ):
        reached = next((c.point for c in reversed(contacts.get(id, ())) if c), anchor)
        reason = ", ".join(sorted(stopped_by)) or "no eligible path"
        raise ValueError(
            f"{id} from {name} did not reach required face {required_face}: {reason}. "
            f"Last leader contact at local XYZ {reached} m"
        )
    return Climber(tuple(axes), contacts)
