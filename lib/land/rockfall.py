"""Optional build-time scars and debris attached to named failure sources.

All coordinates and dimensions are integer millimetres in Via's XY ground plane
with Z up. The host resolves source names and supplies a terrain height batch.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from hashlib import blake2b
from math import atan2, degrees, hypot, isfinite

from .contact import HeightBatch, Point, _integer, _nonnegative, _read_heights
from .rock import round_ratio

Position = tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class RockfallSite:
    """Wall scar centre, ground toe and horizontal outward vector.

    Supply dimensions that suit the resolved bed. The shared block scale controls
    generated debris and the runout sampler's tolerance for short rises.
    """

    wall: Position
    toe: Position
    outward: tuple[float, float]
    width_mm: int = 2400
    height_mm: int = 1800
    depth_mm: int = 450
    block_mm: int = 650


@dataclass(frozen=True, slots=True)
class RockfallHero:
    """An explicit block pose measured from the toe in the source frame.

    Positive lateral distance is left of outward. Yaw is relative to outward.
    Pitch and roll are local rotations for the host's debris asset.
    """

    id: str
    distance_mm: int
    lateral_mm: int = 0
    size_mm: int | None = None
    yaw_deg: float = 0
    pitch_deg: float = 0
    roll_deg: float = 0


@dataclass(frozen=True, slots=True)
class RockfallRecipe:
    source: str
    seed: int = 0
    count: int = 12
    runout_mm: int = 6000
    heroes: tuple[RockfallHero, ...] = ()


@dataclass(frozen=True, slots=True)
class RockfallDebris:
    """A block pose with Z at the support pivot and yaw from global +X.

    The world-space support gradient is rise per unit X and Y. A host can use
    it to seat a base mesh while retaining the authored block attitude.
    """

    id: str
    x_mm: int
    y_mm: int
    z_mm: int
    size_mm: int
    yaw_deg: float
    pitch_deg: float
    roll_deg: float
    hero: bool
    support_gradient: tuple[float, float] = (0.0, 0.0)


@dataclass(frozen=True, slots=True)
class Rockfall:
    source: str
    site: RockfallSite
    debris: tuple[RockfallDebris, ...]

    def scar_depth_mm(self, x: int, y: int, z: int) -> int:
        """Return a tapering inward displacement for an existing wall vertex."""
        wall_x, wall_y, wall_z = self.site.wall
        outward_x, outward_y = self.site.outward
        dx, dy = x - wall_x, y - wall_y
        lateral = -dx * outward_y + dy * outward_x
        normal = dx * outward_x + dy * outward_y
        across = 2 * lateral / self.site.width_mm
        up = 2 * (z - wall_z) / self.site.height_mm
        normal_range = max(2 * self.site.depth_mm, self.site.height_mm // 2)
        # Clip the shoulders and skew the headwall. The steep upper edge and
        # longer lower facet make the shape read as a release plane.
        edge = max(
            abs(across),
            up + across * 0.20,
            -up - across * 0.12,
            across + up * 0.62,
            -across + up * 0.34,
        )
        face_weight = max(0.0, 1 - edge)
        wall_weight = max(0.0, 1 - abs(normal) / normal_range)
        return round(self.site.depth_mm * face_weight * wall_weight)

    def deform(self, x: int, y: int, z: int) -> Position:
        """Move a wall vertex inward without changing its elevation."""
        depth = self.scar_depth_mm(x, y, z)
        outward_x, outward_y = self.site.outward
        return x - round(depth * outward_x), y - round(depth * outward_y), z


def _resolved_site(
    source: str, resolve_source: Callable[[str], RockfallSite | None]
) -> RockfallSite:
    site = resolve_source(source)
    if site is None:
        raise ValueError(f"Rockfall source {source!r} could not be resolved.")
    for label, position in (("wall", site.wall), ("toe", site.toe)):
        if not isinstance(position, tuple) or len(position) != 3:
            raise ValueError(f"Rockfall {source!r} {label}: supply an (x, y, z) tuple.")
        for coordinate in position:
            _integer(coordinate, f"Rockfall {source!r} {label}")
    for dimension in (site.width_mm, site.height_mm, site.depth_mm, site.block_mm):
        if _integer(dimension, f"Rockfall {source!r} site dimension") <= 0:
            raise ValueError(f"Rockfall {source!r} site dimensions must be positive.")
    if (
        not isinstance(site.outward, tuple)
        or len(site.outward) != 2
        or any(type(value) not in (int, float) for value in site.outward)
    ):
        raise ValueError(f"Rockfall {source!r} outward vector must be an (x, y) tuple.")
    outward_x, outward_y = site.outward
    length = hypot(outward_x, outward_y)
    if not isfinite(length) or length == 0:
        raise ValueError(
            f"Rockfall {source!r} requires a finite nonzero outward vector."
        )
    if site.wall[2] <= site.toe[2]:
        raise ValueError(f"Rockfall {source!r} wall must be above its toe.")
    return replace(site, outward=(outward_x / length, outward_y / length))


def _point_at(site: RockfallSite, distance: int, lateral: float) -> Point:
    toe_x, toe_y, _ = site.toe
    outward_x, outward_y = site.outward
    return (
        toe_x + round(distance * outward_x - lateral * outward_y),
        toe_y + round(distance * outward_y + lateral * outward_x),
    )


def _generated_hero(
    recipe: RockfallRecipe, site: RockfallSite, ordinal: int
) -> RockfallHero:
    # An ID owns its random stream so increasing the budget preserves existing poses.
    id_ = f"debris-{ordinal}"
    key = blake2b(digest_size=8, person=b"via-rockfall")
    key.update(str(recipe.seed).encode())
    key.update(b"\0")
    key.update(recipe.source.encode())
    key.update(b"\0")
    key.update(id_.encode())
    digest = key.digest()
    distance, lateral, size, yaw = (
        int.from_bytes(digest[i : i + 2], "little") for i in range(0, 8, 2)
    )
    ceiling = 65535
    runout = round_ratio(
        recipe.runout_mm * (12 * ceiling**2 + 88 * distance**2), 100 * ceiling**2
    )
    fan_width = min(site.width_mm, site.block_mm * 3) + round_ratio(runout * 55, 100)
    block_size = round_ratio(
        site.block_mm * (40 * ceiling + 80 * size) * (100 * ceiling - 40 * distance),
        (100 * ceiling) ** 2,
    )
    return RockfallHero(
        id_,
        runout,
        round_ratio((2 * lateral - ceiling) * fan_width, 2 * ceiling),
        max(1, block_size),
        yaw * 360 / ceiling,
    )


def _footprint(point: Point, size: int) -> tuple[Point, ...]:
    x, y = point
    radius = size // 2
    diagonal = round(radius * 2**-0.5)
    return (
        point,
        (x - radius, y),
        (x + radius, y),
        (x, y - radius),
        (x, y + radius),
        (x - diagonal, y - diagonal),
        (x - diagonal, y + diagonal),
        (x + diagonal, y - diagonal),
        (x + diagonal, y + diagonal),
    )


def _support_gradient(
    probes: tuple[Point, ...], grades: tuple[int, ...], size: int
) -> tuple[float, float] | None:
    # Fit a plane through the centre probe. Symmetric probe offsets make the
    # two least-squares coefficients independent and give them one denominator.
    centre_x, centre_y = probes[0]
    centre_z = grades[0]
    offsets = tuple(
        (x - centre_x, y - centre_y, z - centre_z) for (x, y), z in zip(probes, grades)
    )
    denominator = sum(dx * dx for dx, _, _ in offsets)
    if denominator == 0:
        return 0.0, 0.0
    rise_x = sum(dx * dz for dx, _, dz in offsets)
    rise_y = sum(dy * dz for _, dy, dz in offsets)
    # A ledge leaves residuals on one or both sides, while a continuous
    # sloping terrace can support a block across its whole sampled base.
    tolerance = max(1, size // 12) * denominator
    if any(
        abs(dz * denominator - dx * rise_x - dy * rise_y) > tolerance
        for dx, dy, dz in offsets
    ):
        return None
    # Treat a smooth grade steeper than 45 degrees as transit terrain for
    # static debris. The runout can still reach a lower catch shelf.
    if rise_x**2 + rise_y**2 > denominator**2:
        return None
    return rise_x / denominator, rise_y / denominator


def _place(
    pose: RockfallHero,
    hero: bool,
    site: RockfallSite,
    source: str,
    ground_height: HeightBatch,
    occupied: list[RockfallDebris],
) -> RockfallDebris | None:
    size = site.block_mm if pose.size_mm is None else pose.size_mm
    if hero:
        points = (_point_at(site, pose.distance_mm, pose.lateral_mm),)
    else:
        step = min(500, max(250, site.block_mm // 2))
        distances = (*range(0, pose.distance_mm, step), pose.distance_mm)
        points = tuple(
            _point_at(
                site, distance, pose.lateral_mm * distance / max(1, pose.distance_mm)
            )
            for distance in distances
        )

    footprints = tuple(_footprint(point, size) for point in points)
    ground = _read_heights(
        ground_height, (probe for probes in footprints for probe in probes)
    )

    def height(point: Point) -> int:
        value = ground[point]
        if value is None:
            raise ValueError(
                f"Rockfall {source!r}: missing ground at {point} for {pose.id!r}."
            )
        return value

    landing: tuple[Point, int, tuple[float, float]] | None = None
    lowest_reached = height(points[0])
    for point, probes in zip(points, footprints):
        centre = height(point)
        if not hero and centre - lowest_reached > max(1, site.block_mm // 4):
            break
        lowest_reached = min(lowest_reached, centre)
        grades = tuple(height(probe) for probe in probes)
        gradient = _support_gradient(probes, grades, size)
        if gradient is None:
            continue
        if not hero and any(
            16 * ((point[0] - block.x_mm) ** 2 + (point[1] - block.y_mm) ** 2)
            < (size + block.size_mm) ** 2
            for block in occupied
        ):
            continue
        landing = point, centre, gradient

    if landing is None:
        if hero:
            raise ValueError(
                f"Rockfall {source!r}: hero {pose.id!r} has no supported landing."
            )
        return None

    (x, y), z, gradient = landing
    outward_x, outward_y = site.outward
    return RockfallDebris(
        pose.id,
        x,
        y,
        z,
        size,
        (degrees(atan2(outward_y, outward_x)) + pose.yaw_deg) % 360,
        pose.pitch_deg,
        pose.roll_deg,
        hero,
        gradient,
    )


def build_rockfall(
    recipe: RockfallRecipe,
    resolve_source: Callable[[str], RockfallSite | None],
    ground_height: HeightBatch,
) -> Rockfall:
    """Resolve and bake a scar with terrain-seated block poses.

    Runout follows a sampled fan from the toe, stops on abrupt climbs and can
    settle on lower terraces. A landing needs a continuous fitted grade of at
    most 45 degrees. Hero blocks use their authored offsets and need the same
    footing. Generated blocks use the last available landing along their run
    and are omitted when none fits. The host owns block meshes and wall
    tessellation and applies deformation to its selected wall surface.
    """
    if (
        not isinstance(recipe.source, str)
        or not recipe.source.strip()
        or "\0" in recipe.source
    ):
        raise ValueError(
            "A rockfall requires a nonempty source name without NUL characters."
        )
    if type(recipe.seed) is not int:
        raise ValueError("A rockfall seed must be an integer.")
    if type(recipe.count) is not int or recipe.count < 0:
        raise ValueError("A rockfall count must be a nonnegative integer.")
    _nonnegative(recipe.runout_mm, "Rockfall runout")
    site = _resolved_site(recipe.source, resolve_source)
    debris: list[RockfallDebris] = []
    ids: set[str] = set()
    for hero in recipe.heroes:
        if (
            not isinstance(hero.id, str)
            or not hero.id.strip()
            or hero.id in ids
            or hero.id.startswith("debris-")
        ):
            raise ValueError(
                f"Rockfall {recipe.source!r}: invalid or duplicate hero ID {hero.id!r}."
            )
        ids.add(hero.id)
        _nonnegative(hero.distance_mm, f"Rockfall hero {hero.id!r} distance")
        _integer(hero.lateral_mm, f"Rockfall hero {hero.id!r} lateral offset")
        if (
            hero.size_mm is not None
            and _integer(hero.size_mm, "Rockfall hero size") <= 0
        ):
            raise ValueError(f"Rockfall hero {hero.id!r} size must be positive.")
        if not all(
            isfinite(angle) for angle in (hero.yaw_deg, hero.pitch_deg, hero.roll_deg)
        ):
            raise ValueError(f"Rockfall hero {hero.id!r} attitude must be finite.")
        block = _place(hero, True, site, recipe.source, ground_height, debris)
        if block is not None:
            debris.append(block)
    for ordinal in range(recipe.count):
        pose = _generated_hero(recipe, site, ordinal)
        block = _place(pose, False, site, recipe.source, ground_height, debris)
        if block is not None:
            debris.append(block)
    return Rockfall(recipe.source, site, tuple(debris))
