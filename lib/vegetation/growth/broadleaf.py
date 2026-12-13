"""Reference architecture for an open-grown deciduous broadleaf."""

from __future__ import annotations

import math

from . import Axis, Vec3, _dimension, _draw

_REFERENCE_HEIGHT = 8.0

# The geometry is drawn in metres at eight metres tall. The scaffold plans
# describe five major forks with different reaches, rises and starting levels.
# Columns are trunk station, azimuth in degrees, reach, rise and basal radius.
_SCAFFOLDS = (
    (4, 13.0, 3.67, 2.96, 0.191),
    (5, 155.0, 3.12, 2.63, 0.159),
    (6, 252.0, 3.46, 2.45, 0.138),
    (7, 83.0, 2.64, 2.36, 0.108),
    (8, 197.0, 2.04, 2.25, 0.081),
)


def _offset(
    point: Vec3, angle: float, advance: float, sway: float, rise: float
) -> Vec3:
    x, y, z = point
    east, north = math.cos(angle), math.sin(angle)
    return (
        x + advance * east - sway * north,
        y + advance * north + sway * east,
        z + rise,
    )


def _heading(a: Vec3, b: Vec3) -> float:
    return math.atan2(b[1] - a[1], b[0] - a[0])


def _offset_axis(
    id: str,
    parent: Axis,
    station: int,
    angle: float,
    profile: tuple[Vec3, ...],
    taper: tuple[float, ...],
    radius: float,
) -> Axis:
    anchor = parent.points[station]
    return Axis(
        id,
        parent.id,
        (anchor, *(_offset(anchor, angle, *offset) for offset in profile)),
        tuple(radius * fraction for fraction in taper),
    )


def broadleaf(seed: int | str = 17, height: float = 7.0) -> tuple[Axis, ...]:
    """Return a neutral, open-grown woody form in Z-up metres.

    Height is the elevation of the highest woody point above the planting
    plane. All axes and radii scale with height. Terminal shoots have a
    `/twig-` ID component so consumers can identify foliage-bearing wood.
    """
    height = _dimension(height, "broadleaf height")
    if height == 0.0:
        raise ValueError("broadleaf height must be positive")

    def variation(key: str, amount: float) -> float:
        return amount * (2 * _draw(seed, f"broadleaf/{key}") - 1)

    turn = math.tau * _draw(seed, "broadleaf/orientation")
    trunk_profile = (
        (0.0, 0.0, 0.0),
        (0.015, 0.006, 0.17),
        (0.037, 0.024, 0.48),
        (0.006, 0.066, 1.18),
        (-0.105, 0.10, 2.07),
        (-0.184, 0.137, 2.57),
        (-0.202, 0.238, 3.07),
        (-0.113, 0.368, 3.63),
        (0.10, 0.476, 4.25),
        (0.52, 0.646, 5.02),
        (0.69, 0.954, 5.79),
        (0.55, 1.24, 6.57),
        (0.25, 1.25, 7.36),
        (0.23, 1.13, _REFERENCE_HEIGHT),
    )
    trunk = Axis(
        "trunk",
        None,
        tuple(
            _offset(
                (0.0, 0.0, 0.0),
                turn,
                x + variation(f"trunk/{i}/x", 0.011 * z),
                y + variation(f"trunk/{i}/y", 0.011 * z),
                z,
            )
            for i, (x, y, z) in enumerate(trunk_profile)
        ),
        (
            0.426,
            0.338,
            0.278,
            0.258,
            0.236,
            0.201,
            0.175,
            0.148,
            0.118,
            0.084,
            0.055,
            0.032,
            0.016,
            0.003,
        ),
    )
    axes = [trunk]
    # A few prominent buttress roots leave the trunk at different heights
    # and taper into the planting plane.
    for index, (station, direction, reach, radius) in enumerate(
        (
            (1, 36.0, 0.81, 0.144),
            (2, 136.0, 1.02, 0.136),
            (1, 223.0, 0.67, 0.11),
            (1, 308.0, 0.71, 0.122),
        ),
        1,
    ):
        id = f"root-{index}"
        angle = turn + math.radians(direction) + variation(f"{id}/azimuth", 0.13)
        reach *= 1 + variation(f"{id}/reach", 0.08)
        drop = trunk.points[station][2]
        bend = variation(f"{id}/bend", 0.12)
        axes.append(
            _offset_axis(
                id,
                trunk,
                station,
                angle,
                (
                    (reach * 0.25, bend * 0.12, -drop * 0.21),
                    (reach * 0.55, bend * 0.40, -drop * 0.69),
                    (reach * 0.81, bend * 0.72, -drop * 0.90),
                    (reach, bend, -drop),
                ),
                (1.0, 0.91, 0.65, 0.34, 0.07),
                radius,
            )
        )

    def add_twigs(parent: Axis) -> None:
        # Paired terminal shoots split from different stations. The last one
        # continues into the space beyond the last fork.
        phase = -1 if variation(f"{parent.id}/phase", 1.0) < 0.0 else 1
        for index, (station, sweep) in enumerate(
            (
                (1, 0.83 * phase),
                (2, -1.13 * phase),
                (3, 0.65 * phase),
                (4, -0.27 * phase),
            ),
            1,
        ):
            id = f"{parent.id}/twig-{index}"
            anchor = parent.points[station]
            direction = _heading(parent.points[station - 1], anchor)
            direction += sweep + variation(f"{id}/azimuth", 0.21)
            reach = (0.38 + variation(f"{id}/reach", 0.15)) * (
                1.24 if index == 4 else 1
            )
            rise = min(
                0.39 + variation(f"{id}/rise", 0.26), _REFERENCE_HEIGHT - anchor[2]
            )
            sway = variation(f"{id}/sway", 0.14)
            axes.append(
                _offset_axis(
                    id,
                    parent,
                    station,
                    direction,
                    (
                        (reach * 0.28, 0.0, rise * 0.23),
                        (reach * 0.69, sway * 0.34, rise * 0.57),
                        (reach, sway, rise),
                    ),
                    (1.0, 0.65, 0.39, 0.12),
                    parent.radii[station] * 0.53,
                )
            )

    def add_branch(
        parent: Axis, index: int, station: int, sweep: float, reach: float, rise: float
    ) -> None:
        id = f"{parent.id}/branch-{index}"
        angle = _heading(parent.points[station - 1], parent.points[station])
        angle += sweep + variation(f"{id}/azimuth", 0.22)
        reach *= 1.0 + variation(f"{id}/reach", 0.17)
        rise *= 1.0 + variation(f"{id}/rise", 0.24)
        rise = min(rise, _REFERENCE_HEIGHT - 0.18 - parent.points[station][2])
        crook = variation(f"{id}/crook", 0.30) * reach
        branch = _offset_axis(
            id,
            parent,
            station,
            angle,
            (
                (reach * 0.27, crook * 0.18, rise * 0.25),
                (reach * 0.51, -crook * 0.23, rise * 0.47),
                (reach * 0.77, crook * 0.29, rise * 0.72),
                (reach, crook, rise),
            ),
            (1.0, 0.77, 0.55, 0.34, 0.16),
            parent.radii[station] * (0.67 + variation(f"{id}/radius", 0.08)),
        )
        axes.append(branch)
        add_twigs(branch)

    for number, (station, heading, reach, rise, radius) in enumerate(_SCAFFOLDS, 1):
        id = f"scaffold-{number}"
        angle = turn + math.radians(heading) + variation(f"{id}/azimuth", 0.12)
        reach *= 1 + variation(f"{id}/reach", 0.09)
        rise *= 1 + variation(f"{id}/rise", 0.10)
        crook = (0.22 + variation(f"{id}/crook", 0.14)) * (-1 if number % 2 else 1)
        scaffold = _offset_axis(
            id,
            trunk,
            station,
            angle,
            (
                (reach * 0.13, reach * crook * 0.18, rise * 0.27),
                (reach * 0.29, reach * crook * 0.34, rise * 0.49),
                (reach * 0.51, -reach * crook * 0.07, rise * 0.56),
                (reach * 0.69, -reach * crook * 0.35, rise * 0.67),
                (reach * 0.86, -reach * crook * 0.06, rise * 0.81),
                (reach, reach * crook * 0.28, rise),
            ),
            (1.0, 0.87, 0.69, 0.54, 0.37, 0.23, 0.09),
            radius,
        )
        axes.append(scaffold)

        # The inner fork rises into the crown, while outer forks extend into
        # differently sized lobes. Their handedness alternates by scaffold.
        side = 1 if number % 2 else -1
        for branch, (attachment, sweep, span, lift) in enumerate(
            (
                (2, -1.25, 0.31, 1.47),
                (3, 0.99, 0.40, 1.03),
                (4, -0.87, 0.40, 0.90),
                (5, 0.46, 0.30, 0.77),
            ),
            1,
        ):
            # The inner forks fill the shoulders above the low outer crown.
            if (number, branch) in ((1, 2), (2, 1), (3, 2)):
                lift += 0.71
            add_branch(scaffold, branch, attachment, sweep * side, reach * span, lift)

    # The bent leader fans out high above the broad scaffold forks.
    for index, (station, sweep, reach, rise) in enumerate(
        (
            (9, -1.58, 1.32, 1.12),
            (10, 1.17, 1.4, 1.33),
            (11, -0.56, 0.95, 0.82),
            (12, 0.98, 0.61, 0.44),
        ),
        1,
    ):
        add_branch(trunk, index, station, sweep, reach, rise)

    if height == _REFERENCE_HEIGHT:
        return tuple(axes)
    scale = height / _REFERENCE_HEIGHT
    return tuple(
        Axis(
            axis.id,
            axis.parent,
            tuple(
                tuple(coordinate * scale for coordinate in point)
                for point in axis.points
            ),
            tuple(radius * scale for radius in axis.radii),
        )
        for axis in axes
    )
