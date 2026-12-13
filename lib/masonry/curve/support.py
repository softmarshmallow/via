"""Directional support measurements on authored closed solids."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from .meeting import (
    Number,
    Triangle,
    _dimension,
    _LatticeTriangle,
    _mm,
    _occupied_intervals,
    _project_triangle,
    _ProjectedTriangle,
    _round_ratio,
    _ticks,
    _triangle_ticks,
)
from .planner import _TICKS

_DIRECTIONS = {
    f"{sign}{axis}": (index, direction)
    for index, axis in enumerate("xyz")
    for sign, direction in (("-", -1), ("+", 1))
}
_MAX_PROBES = 250_000
_Bounds = tuple[int, int, int, int, int, int]
_ProbeIntervals = tuple[tuple[int, int], ...]


@dataclass(frozen=True, slots=True)
class SupportRegion:
    """A named rectangular measurement in the world plane normal to direction."""

    name: str
    bounds_mm: tuple[Number, Number, Number, Number]
    direction: str = "-z"


@dataclass(frozen=True, slots=True)
class SupportPolicy:
    """Full flush bearing by default, with an optional edge-overhang limit."""

    min_coverage: float = 1.0
    max_overhang_mm: Number | None = None
    gap_tolerance_mm: Number = 0
    max_overlap_mm: Number = 0
    sample_mm: Number = 25
    require_anchor: bool = True


_DEFAULT_POLICY = SupportPolicy()


@dataclass(frozen=True, slots=True)
class SupportResult:
    """The sampled verdict for one requested region on one member."""

    name: str
    region: str
    coverage_ratio: float
    max_overhang_mm: Number
    max_gap_mm: Number | None
    supporters: tuple[str, ...]
    anchor_reachable: bool
    passed: bool
    message: str


@dataclass(frozen=True, slots=True)
class _Policy:
    coverage: tuple[int, int]
    overhang: int | None
    gap: int
    overlap: int
    pitch: int
    require_anchor: bool


@dataclass(frozen=True, slots=True)
class _Region:
    name: str
    axis: int
    direction: int
    bounds: tuple[int, int, int, int]
    cols: int
    rows: int


@dataclass(frozen=True, slots=True)
class _Member:
    triangles: tuple[_LatticeTriangle, ...]
    bounds: _Bounds
    regions: tuple[_Region, ...]
    policy: _Policy | None
    allowed: frozenset[str] | None


@dataclass(frozen=True, slots=True)
class _Projection:
    name: str
    axis: int
    bounds: tuple[int, int, int, int]
    triangles: tuple[_ProjectedTriangle, ...]

    def intervals(self, x: int, y: int) -> _ProbeIntervals:
        x0, y0, x1, y1 = self.bounds
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return ()
        location = f"{self.name} support probe ({_mm(x)}, {_mm(y)}) mm"
        return _occupied_intervals(self.triangles, x, y, location, "xyz"[self.axis])


@dataclass(frozen=True, slots=True)
class _Measurement:
    region: _Region
    contacts: tuple[tuple[str, ...], ...]
    gaps: tuple[int, int] | None
    complete: bool

    def measure(
        self, eligible: set[str] | None
    ) -> tuple[int, tuple[int, int], tuple[str, ...]]:
        covered = []
        supporters = set()
        for contacts in self.contacts:
            accepted = (
                contacts
                if eligible is None
                else tuple(name for name in contacts if name in eligible)
            )
            covered.append(bool(accepted))
            supporters.update(accepted)
        count = sum(covered)
        return count, _overhang(self.region, covered, count), tuple(sorted(supporters))


class SupportGraph:
    """Measure directional bearing and propagate explicit roots through valid beds."""

    def __init__(self) -> None:
        self._members: dict[str, _Member] = {}

    def anchor(self, name: str, mesh: Iterable[Triangle]) -> None:
        """Declare an existing fixed neighbour as a root."""
        self._check_name(name)
        triangles, bounds = _mesh(name, mesh)
        self._members[name] = _Member(triangles, bounds, (), None, None)

    def add(
        self,
        name: str,
        mesh: Iterable[Triangle],
        *,
        regions: Iterable[SupportRegion],
        policy: SupportPolicy = _DEFAULT_POLICY,
        candidates: Iterable[str] | None = None,
    ) -> None:
        """Declare one moving member and the regions it must independently satisfy."""
        self._check_name(name)
        prepared_policy = _policy(name, policy)
        prepared_regions = _regions(name, regions, prepared_policy.pitch)
        allowed = _candidate_names(name, candidates)
        triangles, bounds = _mesh(name, mesh)
        self._members[name] = _Member(
            triangles, bounds, prepared_regions, prepared_policy, allowed
        )

    def _check_name(self, name: str) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("support member: supply a nonempty name")
        if name in self._members:
            raise ValueError(f"{name}: support member names must be unique")

    def evaluate(self) -> dict[str, tuple[SupportResult, ...]]:
        """Return sampled support by member name and ordered region."""
        names = sorted(self._members)
        moving = [name for name in names if self._members[name].policy is not None]
        for name in moving:
            allowed = self._members[name].allowed
            if allowed is not None:
                unknown = sorted(allowed.difference(self._members))
                if unknown:
                    raise ValueError(
                        f"{name}: unknown support candidates {', '.join(unknown)}. "
                        "Declare the members or update the allowlist."
                    )
        projections: dict[tuple[str, int], _Projection] = {}
        measured = {
            name: tuple(
                _measure_region(name, self._members, region, projections)
                for region in self._members[name].regions
            )
            for name in moving
        }

        # A region's visible faces stay fixed while root connectivity grows.
        # Recheck a pending member only when it gains a potentially useful face.
        reached = set(names).difference(moving)
        dependents: dict[str, list[str]] = {}
        for name in moving:
            visible = {
                supporter
                for measurement in measured[name]
                for supporters in measurement.contacts
                for supporter in supporters
            }
            for supporter in sorted(visible):
                dependents.setdefault(supporter, []).append(name)

        pending = deque(moving)
        queued = set(moving)
        while pending:
            name = pending.popleft()
            queued.remove(name)
            policy = self._members[name].policy
            assert policy is not None
            if not policy.require_anchor:
                continue
            if all(
                _result(name, measure, policy, reached).passed
                for measure in measured[name]
            ):
                reached.add(name)
                for dependent in dependents.get(name, ()):
                    if dependent not in reached and dependent not in queued:
                        pending.append(dependent)
                        queued.add(dependent)

        results = {}
        for name in moving:
            policy = self._members[name].policy
            assert policy is not None
            results[name] = tuple(
                _result(name, measure, policy, reached) for measure in measured[name]
            )
        return results


def _policy(name: str, policy: SupportPolicy) -> _Policy:
    if not isinstance(policy, SupportPolicy):
        raise TypeError(f"{name}: supply a SupportPolicy")
    coverage = policy.min_coverage
    if (
        isinstance(coverage, bool)
        or not isinstance(coverage, (int, float))
        or not 0 <= coverage <= 1
    ):
        raise ValueError(f"{name}: min_coverage must be a finite ratio from 0 to 1")
    if not isinstance(policy.require_anchor, bool):
        raise TypeError(f"{name}: require_anchor must be a bool")
    pitch = _dimension(policy.sample_mm, f"{name} sample_mm")
    if Decimal(str(policy.sample_mm)) < Decimal("0.001"):
        raise ValueError(f"{name}: sample_mm must be at least 0.001 mm")
    return _Policy(
        Decimal(str(coverage)).as_integer_ratio(),
        (
            None
            if policy.max_overhang_mm is None
            else _dimension(policy.max_overhang_mm, f"{name} max_overhang_mm")
        ),
        _dimension(policy.gap_tolerance_mm, f"{name} gap_tolerance_mm"),
        _dimension(policy.max_overlap_mm, f"{name} max_overlap_mm"),
        pitch,
        policy.require_anchor,
    )


def _regions(
    name: str, regions: Iterable[SupportRegion], pitch: int
) -> tuple[_Region, ...]:
    try:
        raw = tuple(regions)
    except TypeError as error:
        raise ValueError(f"{name}: supply an iterable of support regions") from error
    if not raw:
        raise ValueError(f"{name}: declare at least one support region")
    prepared = []
    seen: set[str] = set()
    for region in raw:
        if (
            not isinstance(region, SupportRegion)
            or not isinstance(region.name, str)
            or not region.name.strip()
        ):
            raise ValueError(f"{name}: supply a named SupportRegion")
        location = f"{name} region {region.name}"
        if region.name in seen:
            raise ValueError(f"{location}: region names must be unique per member")
        seen.add(region.name)
        if not isinstance(region.direction, str) or region.direction not in _DIRECTIONS:
            raise ValueError(f"{location}: direction must be one of +/-x, +/-y or +/-z")
        try:
            u0, v0, u1, v1 = region.bounds_mm
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"{location}: supply four rectangle coordinates in mm"
            ) from error
        u0, v0, u1, v1 = (_ticks(n, location) for n in (u0, v0, u1, v1))
        if u0 >= u1 or v0 >= v1:
            raise ValueError(
                f"{location}: bounds need positive projected width and height"
            )
        cols = (u1 - u0 + pitch - 1) // pitch
        rows = (v1 - v0 + pitch - 1) // pitch
        if cols * rows > _MAX_PROBES:
            raise ValueError(
                f"{location}: grid has {cols * rows} probes. Raise sample_mm "
                f"or split the region to stay within {_MAX_PROBES} probes."
            )
        axis, direction = _DIRECTIONS[region.direction]
        prepared.append(
            _Region(region.name, axis, direction, (u0, v0, u1, v1), cols, rows)
        )
    return tuple(prepared)


def _candidate_names(
    name: str, candidates: Iterable[str] | None
) -> frozenset[str] | None:
    if candidates is None:
        return None
    try:
        if isinstance(candidates, str):
            raise TypeError("a single string is not a list of names")
        options = tuple(candidates)
    except TypeError as error:
        raise ValueError(
            f"{name}: supply an iterable of support candidate names"
        ) from error
    if any(
        not isinstance(candidate, str) or not candidate.strip() for candidate in options
    ):
        raise ValueError(f"{name}: supply nonempty support candidate names")
    return frozenset(candidate for candidate in options if candidate != name)


def _mesh(
    name: str, mesh: Iterable[Triangle]
) -> tuple[tuple[_LatticeTriangle, ...], _Bounds]:
    try:
        triangles = tuple(
            _triangle_ticks(triangle, index, f"{name} support mesh")
            for index, triangle in enumerate(mesh)
        )
    except TypeError as error:
        raise ValueError(
            f"{name}: supply an iterable of support mesh triangles"
        ) from error
    if not triangles:
        raise ValueError(f"{name}: support mesh needs at least one closed solid")
    x, y, z = zip(*(point for triangle in triangles for point in triangle))
    return triangles, (min(x), min(y), min(z), max(x), max(y), max(z))


def _projected_bounds(member: _Member, axis: int) -> tuple[int, int, int, int]:
    u, v = (axis + 1) % 3, (axis + 2) % 3
    bounds = member.bounds
    return bounds[u], bounds[v], bounds[u + 3], bounds[v + 3]


def _projection(
    name: str, member: _Member, axis: int, cache: dict[tuple[str, int], _Projection]
) -> _Projection:
    key = name, axis
    if key not in cache:
        cache[key] = _Projection(
            name,
            axis,
            _projected_bounds(member, axis),
            tuple(
                projection
                for triangle in member.triangles
                if (projection := _project_triangle(triangle, axis)) is not None
            ),
        )
    return cache[key]


def _cell_centres(start: int, end: int, count: int) -> tuple[int, ...]:
    # Round the actual world coordinate to keep half-even ties on the lattice.
    denominator = 2 * count
    return tuple(
        _round_ratio(start * denominator + (2 * index + 1) * (end - start), denominator)
        for index in range(count)
    )


def _intersects(
    left: tuple[int, int, int, int], right: tuple[int, int, int, int]
) -> bool:
    return (
        left[0] <= right[2]
        and right[0] <= left[2]
        and left[1] <= right[3]
        and right[1] <= left[3]
    )


def _opposing_gap(spans: _ProbeIntervals, face: int, direction: int) -> int | None:
    if direction > 0:
        for low, high in spans:
            if high > face:
                return low - face
    else:
        for low, high in reversed(spans):
            if low < face:
                return face - high
    return None


def _measure_region(
    name: str,
    members: dict[str, _Member],
    region: _Region,
    cache: dict[tuple[str, int], _Projection],
) -> _Measurement:
    member = members[name]
    policy = member.policy
    assert policy is not None
    axis = region.axis
    subject = _projection(name, member, axis, cache)
    others = [
        _projection(other_name, other_member, axis, cache)
        for other_name, other_member in sorted(members.items())
        if other_name != name
        and _intersects(_projected_bounds(other_member, axis), region.bounds)
        and (
            other_member.bounds[axis + 3] > member.bounds[axis]
            if region.direction > 0
            else other_member.bounds[axis] < member.bounds[axis + 3]
        )
    ]
    u0, v0, u1, v1 = region.bounds
    us = _cell_centres(u0, u1, region.cols)
    vs = _cell_centres(v0, v1, region.rows)
    contacts = []
    measured_gaps = []
    for v in vs:
        for u in us:
            spans = subject.intervals(u, v)
            if not spans:
                contacts.append(())
                continue
            face = spans[-1][1] if region.direction > 0 else spans[0][0]
            nearest = None
            visible = []
            for other in others:
                gap = _opposing_gap(other.intervals(u, v), face, region.direction)
                if gap is None or (nearest is not None and gap > nearest):
                    continue
                if nearest is None or gap < nearest:
                    nearest = gap
                    visible.clear()
                if member.allowed is None or other.name in member.allowed:
                    visible.append(other.name)
            if nearest is not None:
                measured_gaps.append(nearest)
            if nearest is not None and -policy.overlap <= nearest <= policy.gap:
                contacts.append(tuple(visible))
            else:
                contacts.append(())
    gaps = (min(measured_gaps), max(measured_gaps)) if measured_gaps else None
    return _Measurement(
        region, tuple(contacts), gaps, len(measured_gaps) == len(contacts)
    )


def _edge_reached(
    depths: list[int | None], along: int, across: int, radius: int
) -> bool:
    max_depth = radius // across
    reach = radius // along
    needed = 0
    for index, depth in enumerate(depths):
        if depth is None or depth > max_depth:
            continue
        # This occupied strip reaches an interval of the edge in Chebyshev
        # distance. Detect any hole before extending the covered prefix.
        if index - reach > needed:
            return False
        needed = index + reach + 1
        if needed >= len(depths):
            return True
    return False


def _overhang(region: _Region, covered: list[bool], count: int) -> tuple[int, int]:
    u0, v0, u1, v1 = region.bounds
    width, height = u1 - u0, v1 - v0
    cols, rows = region.cols, region.rows
    if not count:
        return max(width, height), 1
    if (
        all(covered[:cols])
        and all(covered[-cols:])
        and all(covered[::cols])
        and all(covered[cols - 1 :: cols])
    ):
        return 0, 1

    west: list[int | None] = [None] * rows
    east: list[int | None] = [None] * rows
    south: list[int | None] = [None] * cols
    north: list[int | None] = [None] * cols
    for index, occupied in enumerate(covered):
        if not occupied:
            continue
        row, col = divmod(index, cols)
        if west[row] is None:
            west[row] = col
        if south[col] is None:
            south[col] = row
        east[row] = cols - col - 1
        north[col] = rows - row - 1

    # Use a common denominator for both exact cell pitches. A radius passes
    # when the intervals it reaches cover all four edges.
    divisor = cols * rows
    step_u, step_v = width * rows, height * cols
    upper = max((cols - 1) * step_u, (rows - 1) * step_v)
    lower = 0
    while lower < upper:
        radius = (lower + upper) // 2
        if (
            _edge_reached(west, step_v, step_u, radius)
            and _edge_reached(east, step_v, step_u, radius)
            and _edge_reached(south, step_u, step_v, radius)
            and _edge_reached(north, step_u, step_v, radius)
        ):
            upper = radius
        else:
            lower = radius + 1
    return lower, divisor


def _result(
    name: str, measured: _Measurement, policy: _Policy, reached: set[str]
) -> SupportResult:
    eligible = reached if policy.require_anchor else None
    count, (overhang, divisor), supporters = measured.measure(eligible)
    total = len(measured.contacts)
    coverage = count / total
    distance = overhang / (divisor * _TICKS)
    reachable = any(supporter in reached for supporter in supporters)
    numerator, denominator = policy.coverage
    problems = []
    if count * denominator < total * numerator:
        problems.append(
            f"Coverage {coverage:.1%} is below {numerator / denominator:.1%}. "
            "Extend or align the opposing surfaces."
        )
    if policy.overhang is not None and overhang > policy.overhang * divisor:
        problems.append(
            f"Edge overhang {distance:g} mm exceeds {_mm(policy.overhang)} mm. "
            "Widen or move the bearing surface."
        )
    if policy.require_anchor and not reachable:
        problems.append("No grounded contact. Connect the seat to a declared root.")
    elif not count:
        problems.append("No bearing contact. Align the opposing surfaces.")
    if problems and measured.gaps is not None:
        min_gap, max_gap = measured.gaps
        if max_gap > policy.gap:
            problems.append(
                f"Measured gap {_mm(max_gap)} mm exceeds {_mm(policy.gap)} mm. "
                "Bring the faces closer."
            )
        if min_gap < -policy.overlap:
            problems.append(
                f"Measured penetration {_mm(-min_gap)} mm exceeds {_mm(policy.overlap)} mm. "
                "Move the faces apart."
            )
    label = f"{name} region {measured.region.name}"
    return SupportResult(
        name,
        measured.region.name,
        coverage,
        distance,
        _mm(measured.gaps[1])
        if measured.complete and measured.gaps is not None
        else None,
        supporters,
        reachable,
        not problems,
        f"{label} failed. " + " ".join(problems) if problems else f"{label} passed.",
    )
