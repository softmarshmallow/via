"""Validate a rigid insert against a fixed set of named host contacts."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .meeting import Number, Triangle, _mm, _ticks, solid_intervals
from .support import (
    SupportGraph,
    SupportPolicy,
    SupportRegion,
    SupportResult,
    _mesh,
    _opposing_gap,
    _policy,
)


@dataclass(frozen=True, slots=True)
class InsertSeat:
    """A required connector and contact region in the host coordinate frame."""

    name: str
    connector: str
    region: SupportRegion


def check_insert(
    name: str,
    triangles: Iterable[Triangle],
    *,
    mounts: Mapping[str, Mapping[str, object]],
    seats: Iterable[InsertSeat],
    hosts: Mapping[str, Iterable[Triangle]],
    envelope_mm: tuple[Number, Number, Number, Number, Number, Number],
    policy: SupportPolicy,
) -> dict[str, SupportResult]:
    """Check final positioned solids in mm and return each required seat's support.

    Mounts are already resolved to host-frame Via facts. Any failed requirement
    raises ValueError. The declared host at each seat is treated as fixed.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError("insert: supply a nonempty part name")
    try:
        seats = tuple(seats)
    except TypeError as error:
        raise ValueError(
            f"{name}: supply an iterable of required InsertSeat declarations"
        ) from error
    _check_seats(name, seats)
    if not isinstance(mounts, Mapping):
        raise ValueError(f"{name}: supply mount entries keyed by interface name")
    connector_mounts = {
        key: mount
        for key, mount in mounts.items()
        if not isinstance(mount, Mapping) or "connector" in mount
    }
    _check_keys(name, seats, connector_mounts, "connector mount")
    _check_keys(name, seats, hosts, "host mesh")
    limits = _policy(name, policy)
    try:
        mesh = tuple(triangles)
    except TypeError as error:
        raise ValueError(
            f"{name}: supply the insert's closed mesh triangles"
        ) from error
    _, bounds = _mesh(name, mesh)
    _check_envelope(name, bounds, envelope_mm)

    results: dict[str, SupportResult] = {}
    points: dict[tuple[str, int, int, int], str] = {}
    for seat in seats:
        label = f"{name} interface {seat.name}"
        try:
            host = tuple(hosts[seat.name])
        except TypeError as error:
            raise ValueError(
                f"{label}: supply the host's closed mesh triangles"
            ) from error
        graph = SupportGraph()
        try:
            graph.anchor(f"{label} host", host)
            graph.add(name, mesh, regions=(seat.region,), policy=policy)
            x, y, rise = _check_mount(
                label,
                seat,
                connector_mounts[seat.name],
                mesh,
                host,
                limits.gap,
                limits.overlap,
            )
            (result,) = graph.evaluate()[name]
        except ValueError as error:
            raise ValueError(f"{label}: {error}") from error
        if not result.passed:
            raise ValueError(f"{label}: {result.message}")
        point = seat.connector, x, y, rise
        if point in points:
            raise ValueError(
                f"{label}: connector {seat.connector!r} at ({x}, {y}, {rise}) mm "
                f"duplicates interface {points[point]}. "
                "Move one contact or assign a distinct connector."
            )
        points[point] = seat.name
        results[seat.name] = result
    return results


def _check_seats(name: str, seats: tuple[InsertSeat, ...]) -> None:
    names: set[str] = set()
    for seat in seats:
        if (
            not isinstance(seat, InsertSeat)
            or not isinstance(seat.name, str)
            or not seat.name.strip()
        ):
            raise ValueError(f"{name}: supply named InsertSeat declarations")
        label = f"{name} interface {seat.name}"
        if seat.name in names:
            raise ValueError(f"{label}: interface names must be unique")
        if not isinstance(seat.connector, str) or not seat.connector.strip():
            raise ValueError(f"{label}: supply a nonempty connector")
        if not isinstance(seat.region, SupportRegion) or seat.region.direction not in (
            "-z",
            "+z",
        ):
            raise ValueError(
                f"{label}: use a SupportRegion with vertical direction -z or +z"
            )
        names.add(seat.name)
    if not any(seat.region.direction == "-z" for seat in seats):
        raise ValueError(
            f"{name}: declare at least one downward (-z) bearing interface"
        )


def _check_keys(
    name: str,
    seats: tuple[InsertSeat, ...],
    values: Mapping[str, object],
    kind: str,
) -> None:
    if not isinstance(values, Mapping):
        raise ValueError(f"{name}: supply {kind} entries keyed by interface name")
    expected = {seat.name for seat in seats}
    for seat in seats:
        if seat.name not in values:
            raise ValueError(
                f"{name} interface {seat.name}: missing {kind}; supply the declared entry"
            )
    extra = sorted(repr(key) for key in values if key not in expected)
    if extra:
        raise ValueError(
            f"{name} interface {', '.join(extra)}: unexpected {kind}; remove the extra entry"
        )


def _check_envelope(
    name: str,
    bounds: tuple[int, int, int, int, int, int],
    envelope_mm: tuple[Number, Number, Number, Number, Number, Number],
) -> None:
    label = f"{name} envelope"
    try:
        x0, y0, z0, x1, y1, z1 = envelope_mm
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"{label}: supply six host-frame coordinates (xmin, ymin, zmin, xmax, ymax, zmax)"
        ) from error
    lower = tuple(_ticks(value, label) for value in (x0, y0, z0))
    upper = tuple(_ticks(value, label) for value in (x1, y1, z1))
    for axis, low, high, start, end in zip("xyz", lower, upper, bounds[:3], bounds[3:]):
        if low >= high:
            raise ValueError(f"{label}: {axis} needs a minimum below its maximum")
        if start < low or end > high:
            raise ValueError(
                f"{label}: insert {axis} bounds [{_mm(start)}, {_mm(end)}] mm exceed "
                f"[{_mm(low)}, {_mm(high)}] mm. Move or resize the insert."
            )


def _check_mount(
    label: str,
    seat: InsertSeat,
    mount: Mapping[str, object],
    mesh: tuple[Triangle, ...],
    host: tuple[Triangle, ...],
    gap: int,
    overlap: int,
) -> tuple[int, int, int]:
    if not isinstance(mount, Mapping):
        raise ValueError("supply a resolved mount with at, rise and connector")
    if mount.get("connector") != seat.connector:
        raise ValueError(
            f"expected connector {seat.connector!r}, got {mount.get('connector')!r}. "
            "Choose a compatible insert or correct its mount."
        )
    try:
        x, y = mount["at"]
        rise = mount.get("rise", 0)
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(
            "supply a resolved mount with at=[x, y] and rise in integer mm"
        ) from error
    if any(type(value) is not int for value in (x, y, rise)):
        raise ValueError(
            "supply a resolved mount with at=[x, y] and rise in integer mm"
        )
    u, v, height = (_ticks(value, label) for value in (x, y, rise))
    u0, v0, u1, v1 = (_ticks(value, label) for value in seat.region.bounds_mm)
    if not (u0 <= u <= u1 and v0 <= v <= v1):
        raise ValueError(
            f"mount ({x}, {y}) mm is outside the contact region. Move it into the region."
        )

    insert_spans = solid_intervals(mesh, at=(x, y))
    if not insert_spans:
        raise ValueError(
            f"insert has no surface at mount ({x}, {y}) mm. Move the mount onto solid material."
        )
    direction = 1 if seat.region.direction == "+z" else -1
    insert_face = _ticks(
        insert_spans[-1][1] if direction > 0 else insert_spans[0][0], label
    )
    host_spans = tuple(
        (_ticks(low, label), _ticks(high, label))
        for low, high in solid_intervals(host, at=(x, y))
    )
    seam = _opposing_gap(host_spans, insert_face, direction)
    if seam is None:
        raise ValueError(
            f"host has no opposing surface at mount ({x}, {y}) mm. "
            "Move the mount onto the host contact."
        )
    if not -overlap <= seam <= gap:
        raise ValueError(
            f"mount ({x}, {y}) mm has a signed surface separation of {_mm(seam)} mm, "
            f"outside [{_mm(-overlap)}, {_mm(gap)}] mm. Align the insert and host faces."
        )
    insert_to_mount = direction * (height - insert_face)
    for side, distance in (
        ("insert", insert_to_mount),
        ("host", seam - insert_to_mount),
    ):
        if not -overlap <= distance <= gap:
            raise ValueError(
                f"mount rise {rise} mm is outside tolerance of the {side} surface "
                f"at ({x}, {y}) mm. Align the mount rise with the contact."
            )
    return x, y, rise
