"""Derive and audit authored breaches in straight masonry courses."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import pairwise, product
from json import dumps

from .curve import SupportGraph, SupportPolicy, SupportRegion, SupportResult
from .curve.meeting import Triangle
from .interference import Prism, find_interferences

Span = tuple[int, int]
Bounds = tuple[int, int, int, int, int, int]
_DEFAULT_POLICY = SupportPolicy()


@dataclass(frozen=True, slots=True)
class CourseStone:
    id: str
    course: str
    bounds_mm: Bounds
    fixed: bool = False


@dataclass(frozen=True, slots=True)
class CourseOpening:
    id: str
    course: str
    span_mm: Span


@dataclass(frozen=True, slots=True)
class Breach:
    id: str
    course: str
    span_mm: Span
    facing_depth_mm: int | None = None
    jitter_mm: int = 0


@dataclass(frozen=True, slots=True)
class RubblePlacement:
    id: str
    loss_id: str
    bounds_mm: Bounds
    ground_id: str


@dataclass(frozen=True, slots=True)
class Survivor:
    id: str
    source_id: str
    boxes_mm: tuple[Bounds, ...]
    fixed: bool


@dataclass(frozen=True, slots=True)
class LossSpan:
    id: str
    source_id: str
    course: str
    breach_id: str
    bounds_mm: Bounds
    kind: str


@dataclass(frozen=True, slots=True)
class DamagePlan:
    intact: tuple[CourseStone, ...]
    openings: tuple[CourseOpening, ...]
    breaches: tuple[Breach, ...]
    survivors: tuple[Survivor, ...]
    losses: tuple[LossSpan, ...]
    rubble: tuple[RubblePlacement, ...]
    policy: SupportPolicy


@dataclass(frozen=True, slots=True)
class DamagePart:
    """One final member with outward triangles, convex prisms and required beds."""

    id: str
    triangles: tuple[Triangle, ...]
    prisms: tuple[Prism, ...]
    regions: tuple[SupportRegion, ...]


def _name(name: str, location: str) -> None:
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"{location}: supply a nonempty name")


def _span(values: Span, location: str) -> None:
    if (
        len(values) != 2
        or any(type(value) is not int for value in values)
        or values[0] >= values[1]
    ):
        raise ValueError(
            f"{location}: interval needs increasing integer millimetre bounds"
        )


def _bounds(box: Bounds, location: str) -> None:
    if len(box) != 6 or any(type(value) is not int for value in box):
        raise ValueError(f"{location}: use six integer millimetre bounds")
    if any(low >= high for low, high in zip(box[:3], box[3:], strict=True)):
        raise ValueError(f"{location}: every lower bound must be below its upper bound")


def _unique(items, location):
    result = {}
    for item in items:
        _name(item.id, location)
        if item.id in result:
            raise ValueError(f"{location} {item.id}: duplicate id; rename one member")
        result[item.id] = item
    return result


def _volume(box: Bounds) -> int:
    x0, y0, z0, x1, y1, z1 = box
    return (x1 - x0) * (y1 - y0) * (z1 - z0)


def _edges(breach: Breach, seed: int) -> Breach:
    _name(breach.course, f"breach {breach.id} course")
    _span(breach.span_mm, f"breach {breach.id}")
    depth = breach.facing_depth_mm
    if depth is not None and (type(depth) is not int or depth <= 0):
        raise ValueError(
            f"breach {breach.id}: facing depth needs positive integer millimetres"
        )
    jitter = breach.jitter_mm
    a, b = breach.span_mm
    if type(jitter) is not int or jitter < 0 or 2 * jitter >= b - a:
        raise ValueError(
            f"breach {breach.id}: decrease jitter until both edges stay ordered"
        )
    if not jitter:
        return breach
    offsets = []
    for edge in ("left", "right"):
        key = dumps(
            (seed, breach.id, breach.course, edge),
            separators=(",", ":"),
            ensure_ascii=True,
        )
        bits = int.from_bytes(sha256(key.encode("ascii")).digest(), "big")
        offsets.append(bits % (2 * jitter + 1) - jitter)
    return replace(breach, span_mm=(a + offsets[0], b + offsets[1]))


def _cut(
    stone: CourseStone, breach: Breach | None, minimum: int
) -> tuple[tuple[Survivor, ...], LossSpan | None]:
    box = stone.bounds_mm
    x0, y0, z0, x1, y1, z1 = box
    if breach is None or breach.span_mm[1] <= x0 or breach.span_mm[0] >= x1:
        return (Survivor(stone.id, stone.id, (box,), stone.fixed),), None
    a, b = max(x0, breach.span_mm[0]), min(x1, breach.span_mm[1])
    location = f"breach {breach.id}, stone {stone.id} [{a}, {b}] mm"
    if stone.fixed:
        raise ValueError(f"{location}: move the breach away from this fixed bearing")
    left = (x0, y0, z0, a, y1, z1) if x0 < a else None
    right = (b, y0, z0, x1, y1, z1) if b < x1 else None
    depth = breach.facing_depth_mm
    if depth is None:
        survivors = []
        for side, remnant in (("left", left), ("right", right)):
            if remnant is None:
                continue
            width = remnant[3] - remnant[0]
            if width < minimum:
                raise ValueError(
                    f"{location}: {width} mm {side} remnant needs {minimum} mm; move the edge"
                )
            survivors.append(
                Survivor(f"{stone.id}__{side}", stone.id, (remnant,), False)
            )
        loss_depth = y1
        kind = "mass"
    else:
        loss_depth = y0 + depth
        if loss_depth >= y1:
            raise ValueError(
                f"{location}: reduce the facing cut to retain positive stone depth"
            )
        core = (a, loss_depth, z0, b, y1, z1)
        boxes = tuple(piece for piece in (left, core, right) if piece is not None)
        survivors = [Survivor(stone.id, stone.id, boxes, False)]
        kind = "facing"
    loss_id = f"{stone.id}__{breach.id}"
    return tuple(survivors), LossSpan(
        loss_id, stone.id, stone.course, breach.id, (a, y0, z0, b, loss_depth, z1), kind
    )


def _openings(stones, openings):
    by_course = {}
    for opening in openings:
        _name(opening.course, f"opening {opening.id} course")
        _span(opening.span_mm, f"opening {opening.id}")
        by_course.setdefault(opening.course, []).append(opening)
    for course in by_course.values():
        for a, b in pairwise(sorted(course, key=lambda item: item.span_mm)):
            if a.span_mm[1] > b.span_mm[0]:
                raise ValueError(
                    f"opening {a.id} overlaps opening {b.id}; adjust the reservations"
                )
    for stone in stones:
        x0, _, _, x1, _, _ = stone.bounds_mm
        for opening in by_course.get(stone.course, ()):
            a, b = opening.span_mm
            if max(a, x0) < min(b, x1):
                raise ValueError(
                    f"{opening.id}: stone {stone.id} crosses an authored opening; refit the stock"
                )


def _debris(placements, losses, roots):
    budgets = {}
    for rubble in placements:
        _bounds(rubble.bounds_mm, f"rubble {rubble.id}")
        loss = losses.get(rubble.loss_id)
        if loss is None or loss.kind != "mass":
            raise ValueError(
                f"rubble {rubble.id}: name a mass loss from the breached stock"
            )
        if rubble.ground_id not in roots:
            raise ValueError(
                f"rubble {rubble.id}: {rubble.ground_id} must name a fixed rest support"
            )
        volume = budgets.get(loss.id, 0) + _volume(rubble.bounds_mm)
        if volume > _volume(loss.bounds_mm):
            raise ValueError(
                f"rubble sourced from {loss.id} exceeds its lost volume; reduce the fragments"
            )
        budgets[loss.id] = volume


def solid_part(id: str, boxes_mm: Iterable[Bounds]) -> DamagePart:
    """Create a closed part from nonoverlapping boxes sharing one bed and top."""
    boxes = tuple(boxes_mm)
    if not boxes:
        raise ValueError(f"{id}: supply at least one stock box")
    for box in boxes:
        _bounds(box, id)
    z0, z1 = boxes[0][2], boxes[0][5]
    if any((box[2], box[5]) != (z0, z1) for box in boxes):
        raise ValueError(f"{id}: the stock boxes must share their bed and top heights")
    xs = sorted({x for a, _, _, b, _, _ in boxes for x in (a, b)})
    ys = sorted({y for _, a, _, _, b, _ in boxes for y in (a, b)})
    triangles = []
    edges = {}
    for (a, b), (c, d) in product(pairwise(xs), pairwise(ys)):
        filled = sum(x0 <= a < x1 and y0 <= c < y1 for x0, y0, _, x1, y1, _ in boxes)
        if not filled:
            continue
        if filled > 1:
            raise ValueError(f"{id}: stock boxes overlap at ({a}, {c}) mm")
        corners = ((a, c), (b, c), (b, d), (a, d))
        lo = tuple((*point, z0) for point in corners)
        hi = tuple((*point, z1) for point in corners)
        triangles.extend(
            (
                (lo[0], lo[2], lo[1]),
                (lo[0], lo[3], lo[2]),
                (hi[0], hi[1], hi[2]),
                (hi[0], hi[2], hi[3]),
            )
        )
        for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):
            key = (corners[j], corners[i])
            if key in edges:
                del edges[key]
            else:
                edges[(corners[i], corners[j])] = (
                    (lo[i], lo[j], hi[j]),
                    (lo[i], hi[j], hi[i]),
                )
    for face in edges.values():
        triangles.extend(face)
    prisms = tuple(
        Prism(
            id if len(boxes) == 1 else f"{id}:{i}",
            ((a, c), (b, c), (b, d), (a, d)),
            (z0, z1),
        )
        for i, (a, c, _, b, d, _) in enumerate(boxes)
    )
    regions = tuple(
        SupportRegion(f"bed_{i}", (a, c, b, d))
        for i, (a, c, _, b, d, _) in enumerate(boxes)
    )
    return DamagePart(id, tuple(triangles), prisms, regions)


def _audit(parts, roots, debris, policy, phase):
    for part in parts.values():
        if not part.prisms:
            raise ValueError(
                f"{phase} {part.id}: supply interference prisms for this member"
            )
    hits = find_interferences(prism for part in parts.values() for prism in part.prisms)
    if hits:
        first = hits[0]
        raise ValueError(
            f"{phase}: {first.first} and {first.second} interference is "
            f"{first.penetration_mm:g} mm; adjust the parts or their seats"
        )
    graph = SupportGraph()
    for name, part in sorted(parts.items()):
        if name in roots:
            graph.anchor(name, part.triangles)
        else:
            candidates = (debris[name],) if name in debris else None
            graph.add(
                name,
                part.triangles,
                regions=part.regions,
                policy=policy,
                candidates=candidates,
            )
    results = graph.evaluate()
    for regions in results.values():
        for region in regions:
            if not region.passed:
                raise ValueError(
                    f"{phase} {region.name}: support failed. {region.message}"
                )
    return results


def check_damage(
    plan: DamagePlan, parts: Iterable[DamagePart]
) -> dict[str, tuple[SupportResult, ...]]:
    """Audit the closed parts emitted by an authoring tool before export."""
    actual = _unique(parts, "final part")
    debris = {part.id: part.ground_id for part in plan.rubble}
    expected = {part.id for part in plan.survivors} | debris.keys()
    if missing := sorted(expected - actual.keys()):
        raise ValueError(f"final {', '.join(missing)}: missing planned part")
    if extra := sorted(actual.keys() - expected):
        raise ValueError(
            f"final {', '.join(extra)}: provide only the planned member ids"
        )
    roots = {part.id for part in plan.survivors if part.fixed}
    return _audit(actual, roots, debris, plan.policy, "final")


def plan_damage(
    intact: Iterable[CourseStone],
    breaches: Iterable[Breach],
    *,
    openings: Iterable[CourseOpening] = (),
    rubble: Iterable[RubblePlacement] = (),
    seed: int = 0,
    min_remnant_mm: int = 1,
    policy: SupportPolicy = _DEFAULT_POLICY,
) -> DamagePlan:
    """Validate intact fabric, apply the named cuts and check rooted survivors."""
    if type(seed) is not int:
        raise ValueError("damage: use an integer seed")
    if type(min_remnant_mm) is not int or min_remnant_mm <= 0:
        raise ValueError(
            "damage: minimum remnant width must be a positive integer millimetre value"
        )
    if policy.require_anchor is not True:
        raise ValueError("damage: keep require_anchor enabled for every non-root part")
    stones = tuple(
        value for _, value in sorted(_unique(intact, "intact stone").items())
    )
    if not stones:
        raise ValueError("damage: supply the intact stock before applying a breach")
    for stone in stones:
        _bounds(stone.bounds_mm, f"intact {stone.id}")
        _name(stone.course, f"intact {stone.id} course")
        if type(stone.fixed) is not bool:
            raise ValueError(f"intact {stone.id}: fixed needs a true or false value")
    roots = {stone.id for stone in stones if stone.fixed}
    reservations = tuple(
        value for _, value in sorted(_unique(openings, "opening").items())
    )
    _openings(stones, reservations)
    effective = tuple(
        _edges(value, seed) for _, value in sorted(_unique(breaches, "breach").items())
    )
    known_courses = {stone.course for stone in stones} | {
        opening.course for opening in reservations
    }
    by_course = {}
    for breach in effective:
        if breach.course in by_course:
            raise ValueError(
                f"breach {breach.id}: two breaches name the same course {breach.course}"
            )
        if breach.course not in known_courses:
            raise ValueError(
                f"breach {breach.id}: course {breach.course} has no stock or opening; "
                "check its name"
            )
        by_course[breach.course] = breach
    _audit(
        {stone.id: solid_part(stone.id, (stone.bounds_mm,)) for stone in stones},
        roots,
        {},
        policy,
        "intact",
    )

    survivors = []
    losses = []
    for stone in stones:
        remaining, loss = _cut(stone, by_course.get(stone.course), min_remnant_mm)
        survivors.extend(remaining)
        if loss is not None:
            losses.append(loss)
    fragments = tuple(value for _, value in sorted(_unique(rubble, "rubble").items()))
    _debris(fragments, _unique(losses, "loss"), roots)
    remaining = _unique((*survivors, *fragments), "damaged part")
    debris = {item.id: item.ground_id for item in fragments}
    geometry = {
        name: solid_part(name, (part.bounds_mm,) if name in debris else part.boxes_mm)
        for name, part in remaining.items()
    }
    _audit(geometry, roots, debris, policy, "damaged")
    return DamagePlan(
        stones,
        reservations,
        effective,
        tuple(sorted(survivors, key=lambda part: part.id)),
        tuple(losses),
        fragments,
        policy,
    )
