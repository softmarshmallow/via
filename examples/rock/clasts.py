"""Detached stone prototypes and repeatable talus placement for the rock example."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from hashlib import blake2b
from math import atan2, degrees, isqrt

from land.contact import HeightBatch, Point
from land.rock import RockPlan, round_ratio

Vec3 = tuple[int, int, int]
BOULDER = "boulder"
FRAGMENT = "fragment"
ROLES = (BOULDER, FRAGMENT)
ROLE_HEIGHT_LIMIT_MM = {BOULDER: 860, FRAGMENT: 710}

# Counterclockwise rim. Its slight squareness makes cleavage faces broad.
_RIM = ((500, 0), (425, 405), (0, 500), (-425, 405),
        (-500, 0), (-425, -405), (0, -500), (425, -405))
_OUTLINES = (
    (0, 1, 3, 4, 6),
    (0, 1, 2, 3, 4, 5, 6, 7),
    (0, 2, 3, 4, 5, 7),
    (0, 1, 2, 4, 5, 6, 7),
)


@dataclass(frozen=True, slots=True)
class StoneFace:
    indices: tuple[int, int, int]
    layer: int
    bedding: int
    fracture: int
    ground_contact: int


@dataclass(frozen=True, slots=True)
class Stone:
    vertices_mm: tuple[Vec3, ...]
    faces: tuple[StoneFace, ...]


@dataclass(frozen=True, slots=True)
class Placement:
    id: str
    role: str
    section: tuple[str, str]
    xyz_mm: Vec3
    face_md: int
    orientation: str
    size_mm: int
    variant: int
    probe_ground_mm: tuple[int, ...]


def draw(seed: int, *identity: str | int) -> int:
    """Stateless named draw. Extra draws leave every existing stream intact."""
    key = "\0".join(str(part) for part in (seed, *identity)).encode()
    return int.from_bytes(blake2b(key, digest_size=8).digest(), "little")


def _signed(seed: int, amplitude: int, *identity: str | int) -> int:
    return draw(seed, *identity) % (2 * amplitude + 1) - amplitude


def stone(
    role: str,
    seed: int,
    *,
    dip_permille: int,
    breaks_permille: tuple[int, ...],
) -> Stone:
    """Faceted solid in local axes, resting at z=0, approximately one metre wide."""
    if role not in ROLES:
        raise ValueError(f"Unknown stone role {role!r}. Use boulder or fragment.")
    if not 0 < len(breaks_permille) <= 5 or tuple(sorted(set(breaks_permille))) != breaks_permille:
        raise ValueError("Use one to five increasing bedding breaks.")
    if not 100 <= breaks_permille[0] <= breaks_permille[-1] <= 900:
        raise ValueError("Stone bedding breaks must stay within 100–900 permille.")

    family = draw(seed, "shape") % len(_OUTLINES)
    heights = (445, 600, 300, 520) if role == BOULDER else (280, 400, 205, 335)
    height = heights[family] + _signed(seed, 90, "height")
    depth = (730 if role == BOULDER else 610) + _signed(seed, 140, "depth")
    rim = []
    for i in _OUTLINES[family]:
        x, y = _RIM[i]
        rim.append((x + _signed(seed, 105, "rim_x", i), y + _signed(seed, 125, "rim_y", i)))
    lean_x, lean_y = _signed(seed, 175, "lean_x"), _signed(seed, 150, "lean_y")
    tilt = dip_permille + _signed(seed, 105, "bedding_dip")
    pitch = (-245, 80, 115, 256)[family] + _signed(seed, 75, "pitch")
    roll = _signed(seed, 230, "roll")
    # The broadened lower shoulder creates a taper at contact. Recess and wider
    # lip at each interface expose a little bedding even on the more upright faces.
    shoulders = [(0, 590, 0), (min(85, breaks_permille[0] - 15), 930, 0)]
    for layer, level in enumerate(breaks_permille):
        separation = min(level - shoulders[-1][0] - 9, 891 - level, 19)
        shifted = level + _signed(seed, max(0, separation), "bedding_level", layer)
        lip = 932 - layer * 20 + _signed(seed, 24, "ledge", layer)
        shoulders.extend(((shifted - 8, lip, layer),
                          (shifted + 8, lip - 26, layer + 1)))
    crown = (630, 510, 745, 380)[family] + _signed(seed, 95, "crown")
    shoulders.extend(((max(907, breaks_permille[-1] + 12), 780, len(breaks_permille)),
                      (1000, crown, len(breaks_permille))))
    points = []
    for ring, (level, radius, layer) in enumerate(shoulders):
        for i, (rim_x, rim_y) in enumerate(rim):
            setback = (level * _signed(seed, 260, "rim_taper", i)) // 1000
            setback += _signed(seed, 29, "bedding_split", layer, i) * min(level, 200) // 200
            x = round_ratio(rim_x * (radius + setback) + lean_x * level, 1000)
            y = round_ratio(rim_y * (radius + setback) * depth + lean_y * level * 1000, 1_000_000)
            base_z = round_ratio(height * level, 1000)
            if ring:
                base_z += round_ratio(tilt * y * min(level, 200), 200_000)
                base_z += round_ratio(_signed(seed, 67, "plate", i) * min(level, 330), 330)
                base_z = max(points[(ring - 1) * len(rim) + i][2] + 1, base_z)
            points.append((x, y, base_z))

    n = len(rim)
    top = (len(shoulders) - 1) * n
    points.extend(((0, 0, 0), (lean_x, lean_y, height + (10, 25, 2, 39)[family])))
    faces = []
    for layer_index, (_, _, layer) in enumerate(shoulders[1:]):
        for i in range(n):
            a, b = layer_index * n + i, layer_index * n + (i + 1) % n
            c, d = b + n, a + n
            bedding = 1000 if layer > shoulders[layer_index][2] else 150
            fracture = 240 + draw(seed, "split_face", i) % 660
            contact = 900 if layer_index == 0 else 0
            faces.extend((StoneFace((a, b, c), layer, bedding, fracture, contact),
                          StoneFace((a, c, d), layer, bedding, fracture, contact)))
    for i in range(n):
        next_i = (i + 1) % n
        faces.append(StoneFace((len(points) - 2, next_i, i), 0, 0, 0, 1000))
        faces.append(StoneFace((len(points) - 1, top + i, top + next_i),
                               len(breaks_permille), 180, 460, 0))
    # The detached piece settles at a skew independent of the scarp's dip. Approximate
    # pitch and roll on the integer lattice, then preserve the ground-centred pivot.
    tipped = tuple(
        (x - round_ratio(z * pitch, 1000), y - round_ratio(z * roll, 1000),
         z + round_ratio(x * pitch + y * roll, 1000))
        for x, y, z in points
    )
    lo_x, lo_y, lo_z = (min(axis) for axis in zip(*tipped))
    hi_x, hi_y, hi_z = (max(axis) for axis in zip(*tipped))
    scale_x = min(1170, max(735, hi_x - lo_x))
    scale_y = min(995, max(335, hi_y - lo_y))
    scale_z = min(ROLE_HEIGHT_LIMIT_MM[role] - 10, max(185, hi_z - lo_z))
    vertices = tuple(
        (round_ratio((x * 2 - lo_x - hi_x) * scale_x, 2 * (hi_x - lo_x)),
         round_ratio((y * 2 - lo_y - hi_y) * scale_y, 2 * (hi_y - lo_y)),
         round_ratio((z - lo_z) * scale_z, hi_z - lo_z))
        for x, y, z in tipped
    )
    return Stone(vertices, tuple(faces))


@dataclass(frozen=True, slots=True)
class _Span:
    names: tuple[str, str]
    toe_a: Point
    toe_b: Point
    length_mm: int

    @property
    def delta(self) -> Point:
        return self.toe_b[0] - self.toe_a[0], self.toe_b[1] - self.toe_a[1]

    @property
    def face_md(self) -> int:
        dx, dy = self.delta
        return round(degrees(atan2(-dy, dx)) * 1000)


def _spans(plan: RockPlan) -> tuple[_Span, ...]:
    spans = []
    for left, right in zip(plan.sections, plan.sections[1:]):
        a, b = left.columns[0].xy_mm, right.columns[0].xy_mm
        length = isqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
        if length:
            spans.append(_Span((left.name, right.name), a, b, length))
    return tuple(spans)


def _sites(spans: tuple[_Span, ...], role: str, seed: int) -> Iterator[tuple[_Span, Point, int]]:
    length = sum(span.length_mm for span in spans)
    sample = 0
    while True:
        along = draw(seed, role, sample, "distance") % length
        for chosen in spans:
            if along < chosen.length_mm:
                break
            along -= chosen.length_mm
        dx, dy = chosen.delta
        broad = max(2600, min(18000, length // 4))
        narrow = max(850, broad * 2 // 5)
        throw = draw(seed, role, sample, "throw") % 1000
        distance = 650 + round_ratio(
            throw * throw * (narrow if role == BOULDER else broad), 1_000_000
        )
        if role == FRAGMENT:
            # Coarser stones stop nearer the foot; chips populate the lower apron.
            distance += 390 + draw(seed, role, sample, "rollout") % 1500
        xy = (
            chosen.toe_a[0] + round_ratio(dx * along + dy * distance, chosen.length_mm),
            chosen.toe_a[1] + round_ratio(dy * along - dx * distance, chosen.length_mm),
        )
        yield chosen, xy, sample
        sample += 1


def _size_mm(seed: int, role: str, sample: int, ordinal: int) -> int:
    draw_size = draw(seed, role, sample, "size") % 1000
    if role == BOULDER:
        normal = 1060 + draw_size * draw_size * 2300 // 1_000_000
        return max(360, normal * 36 // max(36, ordinal))
    normal = 115 + draw_size * draw_size * 630 // 1_000_000
    return max(45, normal * 320 // max(320, ordinal))


def _candidates(
    spans: tuple[_Span, ...], count: int, role: str, seed: int, orientation: str,
) -> Iterable[tuple[str, _Span, Point, int, int, int]]:
    # Within each role a grid enforces separation. Small chips may nestle against or
    # underneath boulders, so adding a budget to one role never disturbs the other.
    cell_mm = 2000 if role == BOULDER else 500
    kept: dict[Point, list[tuple[Point, int]]] = {}
    ordinal = 0
    for span, xy, sample in _sites(spans, role, seed):
        if ordinal == count:
            break
        if sample > max(1500, count * 160):
            raise ValueError(f"Only {ordinal}/{count} {role} sites fit; widen the apron or reduce the budget.")
        size = _size_mm(seed, role, sample, ordinal)
        radius = max(12, size * 38 // 100)
        cx, cy = cell = (xy[0] // cell_mm, xy[1] // cell_mm)
        if any(
            (xy[0] - previous[0]) ** 2 + (xy[1] - previous[1]) ** 2 < (radius + other_radius) ** 2
            for i in range(cx - 2, cx + 3)
            for j in range(cy - 2, cy + 3)
            for previous, other_radius in kept.get((i, j), ())
        ):
            continue
        kept.setdefault(cell, []).append((xy, radius))
        if role == BOULDER:
            basis = span.face_md if orientation == "local" else 0
            face = basis + _signed(seed, 28000, role, sample, "bearing")
        else:
            face = draw(seed, role, sample, "bearing") % 360_000
        variant = draw(seed, role, sample, "variant") % 12
        yield f"{role}_{ordinal:05}", span, xy, size, face % 360_000, variant
        ordinal += 1


def place_talus(
    plan: RockPlan,
    heights: HeightBatch,
    *,
    seed: int,
    boulders: int,
    fragments: int,
    orientation: str = "local",
) -> tuple[Placement, ...]:
    """Ground a repeatable prefix of both roles alongside the face toes."""
    if orientation not in ("local", "global"):
        raise ValueError("Orientation must be local or global.")
    if min(boulders, fragments) < 0:
        raise ValueError("Talus budgets must be nonnegative.")
    spans = _spans(plan)
    if not spans:
        raise ValueError("Talus placement needs a passed rock plan with a face span.")
    sites = [
        (role, candidate)
        for count, role in zip((boulders, fragments), ROLES)
        for candidate in _candidates(spans, count, role, seed, orientation)
    ]
    offset_sites = []
    for _, (_, _, (x, y), size, _, _) in sites:
        radius = size // 4
        offset_sites.append(((x, y), (x - radius, y), (x + radius, y),
                             (x, y - radius), (x, y + radius)))
    probes = tuple(sorted({xy for offsets in offset_sites for xy in offsets}))
    samples = tuple(heights(probes)) if probes else ()
    if len(samples) != len(probes):
        raise ValueError("Talus height batch returned the wrong sample count.")
    by_xy = dict(zip(probes, samples))
    rows = []
    for (role, (name, span, xy, size, face, variant)), points in zip(sites, offset_sites):
        levels = tuple(by_xy[probe] for probe in points)
        if any(z is None or type(z) is not int for z in levels):
            raise ValueError(f"Missing integer ground sample for {name} at {xy}.")
        z = min(levels) - max(5, size * 8 // 100)
        rows.append(Placement(name, role, span.names, (*xy, z), face,
                              orientation if role == BOULDER else "free", size, variant, levels))
    return tuple(rows)
