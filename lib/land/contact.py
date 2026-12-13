"""Sample the vertical contact of actual solid or protected intervals with ground."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction

Point = tuple[int, int]
Interval = tuple[int, int]
HeightBatch = Callable[[tuple[Point, ...]], Sequence[int | None]]


@dataclass(frozen=True, slots=True)
class ContactSample:
    """A horizontal probe and the physical or protected intervals at that point."""

    xy_mm: Point
    intervals_mm: tuple[Interval, ...]


@dataclass(frozen=True, slots=True)
class BearingZone:
    name: str
    samples: tuple[ContactSample, ...]
    max_gap_mm: int = 0
    max_burial_mm: int = 0
    min_coverage: float = 1.0


@dataclass(frozen=True, slots=True)
class ClearanceZone:
    name: str
    samples: tuple[ContactSample, ...]
    min_clearance_mm: int = 0


@dataclass(frozen=True, slots=True)
class ContactProbe:
    xy_mm: Point
    ground_mm: int | None
    intervals_mm: tuple[Interval, ...]
    gap_mm: int | None
    burial_mm: int | None
    cover_mm: int | None
    accepted: bool
    failure: str | None


@dataclass(frozen=True, slots=True)
class ContactFailure:
    code: str
    xy_mm: Point
    message: str


@dataclass(frozen=True, slots=True)
class ContactZoneResult:
    name: str
    samples: tuple[ContactProbe, ...]
    coverage: float
    worst: ContactProbe
    failures: tuple[ContactFailure, ...]

    @property
    def passed(self) -> bool:
        return not self.failures


@dataclass(frozen=True, slots=True)
class ContactReport:
    bearing: tuple[ContactZoneResult, ...]
    clearance: tuple[ContactZoneResult, ...]

    @property
    def passed(self) -> bool:
        return all(zone.passed for zone in (*self.bearing, *self.clearance))


def _integer(value: object, label: str) -> int:
    if type(value) is not int:
        raise ValueError(f"{label}: expected integer millimetres.")
    return value


def _nonnegative(value: int, label: str) -> None:
    if _integer(value, label) < 0:
        raise ValueError(f"{label}: use a nonnegative distance.")


def _point(xy: Point, label: str) -> None:
    if not isinstance(xy, tuple) or len(xy) != 2:
        raise ValueError(f"{label}: supply an (x, y) tuple in millimetres.")
    for coordinate in xy:
        _integer(coordinate, label)


def _read_heights(heights: HeightBatch, points: Iterable[Point]) -> dict[Point, int | None]:
    ordered = tuple(sorted(set(points)))
    if not ordered:
        return {}
    batch = tuple(heights(ordered))
    if len(batch) != len(ordered):
        raise ValueError(
            f"Ground batch needs {len(ordered)} heights in request order. "
            f"Received {len(batch)}. Use None where ground is unavailable."
        )
    for xy, height in zip(ordered, batch):
        if height is not None:
            _integer(height, f"Ground height at {xy}")
    return dict(zip(ordered, batch))


def _check_zone(zone: BearingZone | ClearanceZone) -> Fraction | None:
    if not isinstance(zone.name, str) or not zone.name.strip():
        raise ValueError("Ground contact requires nonempty zone names.")
    if not zone.samples:
        raise ValueError(f"{zone.name}: supply at least one contact sample.")
    seen: set[Point] = set()
    for sample in zone.samples:
        if not isinstance(sample, ContactSample):
            raise ValueError(f"{zone.name}: use ContactSample values.")
        xy = sample.xy_mm
        _point(xy, zone.name)
        if xy in seen:
            raise ValueError(f"{zone.name}: duplicate sample at {xy}.")
        seen.add(xy)
        previous_top = None
        for bottom, top in sample.intervals_mm:
            _integer(bottom, f"{zone.name} underside at {xy}")
            _integer(top, f"{zone.name} top at {xy}")
            if bottom >= top or (previous_top is not None and bottom < previous_top):
                raise ValueError(
                    f"{zone.name} at {xy}: use ordered, non-overlapping intervals "
                    "with underside below top."
                )
            previous_top = top
    if isinstance(zone, ClearanceZone):
        _nonnegative(zone.min_clearance_mm, f"{zone.name} min_clearance_mm")
        return None
    _nonnegative(zone.max_gap_mm, f"{zone.name} max_gap_mm")
    _nonnegative(zone.max_burial_mm, f"{zone.name} max_burial_mm")
    ratio = zone.min_coverage
    if type(ratio) not in (int, float) or not 0 <= ratio <= 1:
        raise ValueError(f"{zone.name}: min_coverage must be a finite ratio from 0 to 1.")
    return Fraction(str(ratio))


def _probe(
    zone: BearingZone | ClearanceZone, sample: ContactSample, ground: int | None
) -> ContactProbe:
    intervals = sample.intervals_mm
    if ground is None or not intervals:
        failure = "missing_ground" if ground is None else "missing_interval"
        return ContactProbe(sample.xy_mm, ground, intervals, None, None, None, False, failure)
    bottom, top = intervals[0]
    gap = bottom - ground
    burial = max(0, -gap)
    cover = ground - top
    failure = None
    if isinstance(zone, ClearanceZone):
        if gap < zone.min_clearance_mm:
            failure = "clearance"
    elif cover > 0:
        failure = "full_burial"
    elif burial > zone.max_burial_mm:
        failure = "excessive_burial"
    elif gap > zone.max_gap_mm:
        failure = "gap"
    return ContactProbe(sample.xy_mm, ground, intervals, gap, burial, cover, failure is None, failure)


def _severity(zone: BearingZone | ClearanceZone, probe: ContactProbe) -> tuple[int, int]:
    if probe.gap_mm is None:
        return 2, 0
    if isinstance(zone, ClearanceZone):
        return 0, zone.min_clearance_mm - probe.gap_mm
    if probe.failure == "full_burial":
        assert probe.cover_mm is not None
        return 1, probe.cover_mm
    return 0, max(probe.gap_mm - zone.max_gap_mm, -probe.gap_mm - zone.max_burial_mm)


def _failure(
    zone: BearingZone | ClearanceZone, code: str, probe: ContactProbe
) -> ContactFailure:
    messages = {
        "missing_ground": "Ground is unavailable. Supply a height source covering this probe.",
        "missing_interval": "The expected interval is absent. Check the sampled shape and zone.",
        "full_burial": (
            f"Ground is {probe.cover_mm} mm above the contact interval's top. "
            "Raise the solid or revise its ground."
        ),
    }
    if code == "clearance":
        assert isinstance(zone, ClearanceZone)
        message = (
            f"Clearance is {probe.gap_mm} mm, below {zone.min_clearance_mm} mm. "
            "Raise the protected interval or revise its ground."
        )
    elif code == "excessive_burial":
        assert isinstance(zone, BearingZone)
        message = (
            f"Burial is {probe.burial_mm} mm, above {zone.max_burial_mm} mm. "
            "Raise the solid or revise its ground."
        )
    else:
        message = messages[code]
    return ContactFailure(code, probe.xy_mm, message)


def _evaluate(
    zone: BearingZone | ClearanceZone, heights: dict[Point, int | None], minimum: Fraction | None
) -> ContactZoneResult:
    samples = tuple(_probe(zone, sample, heights[sample.xy_mm]) for sample in zone.samples)
    # Reverse neither caller order nor output. The ranking alone breaks ties by ascending location.
    ranked = sorted(samples, key=lambda probe: probe.xy_mm)
    ranked.sort(key=lambda probe: _severity(zone, probe), reverse=True)
    worst = ranked[0]
    by_code = {}
    for probe in ranked:
        if probe.failure not in (None, "gap"):
            by_code.setdefault(probe.failure, probe)
        if not probe.intervals_mm:
            by_code.setdefault("missing_interval", probe)
    failures = [_failure(zone, code, probe) for code, probe in by_code.items()]
    accepted = sum(probe.accepted for probe in samples)
    coverage = Fraction(accepted, len(samples))
    if minimum is not None and (coverage < minimum or not accepted):
        message = (
            f"Accepted {accepted} of {len(samples)} bearing probes. "
            f"Require at least one and coverage of {float(minimum):.1%}. "
            "Align the underside and ground or revise the declared bearing zone."
        )
        failures.append(ContactFailure("coverage", worst.xy_mm, message))
    return ContactZoneResult(zone.name, samples, float(coverage), worst, tuple(failures))


def audit_contact(
    heights: HeightBatch,
    *,
    bearing: Iterable[BearingZone] = (),
    clearance: Iterable[ClearanceZone] = (),
) -> ContactReport:
    """Measure independent bearing and clearance zones against one batched ground read."""
    supported = tuple(bearing)
    protected = tuple(clearance)
    if any(not isinstance(zone, BearingZone) for zone in supported):
        raise ValueError("Use BearingZone values for bearing.")
    if any(not isinstance(zone, ClearanceZone) for zone in protected):
        raise ValueError("Use ClearanceZone values for clearance.")
    zones = (*supported, *protected)
    minimums = [_check_zone(zone) for zone in zones]
    names = [zone.name for zone in zones]
    if len(set(names)) != len(names):
        raise ValueError("Ground contact zone names must be unique.")
    ground = _read_heights(heights, (sample.xy_mm for zone in zones for sample in zone.samples))
    results = tuple(_evaluate(zone, ground, minimum) for zone, minimum in zip(zones, minimums))
    return ContactReport(results[:len(supported)], results[len(supported):])
