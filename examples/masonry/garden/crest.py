"""Fit and audit the exposed stock along the standing cloister's broken crest."""

from dataclasses import dataclass, field, replace
from itertools import pairwise
from math import ceil, hypot

from masonry.curve import SupportGraph, SupportPolicy, SupportRegion

BED_POLICY = SupportPolicy(
    min_coverage=0.76,
    max_overhang_mm=26,
    gap_tolerance_mm=21,
    max_overlap_mm=12,
    sample_mm=7.5,
    require_anchor=True,
)
FINE_BED_POLICY = replace(BED_POLICY, sample_mm=BED_POLICY.sample_mm / 2)


@dataclass(frozen=True)
class BearingReport:
    policy: SupportPolicy
    roots: tuple[str, ...]
    blocks: tuple[dict, ...]
    omitted: tuple[dict, ...]


@dataclass
class Member:
    name: str
    start: int
    stop: int
    mesh: tuple
    region: SupportRegion | None = None
    candidates: tuple[str, ...] = ()
    adjusted: str = "kept"
    policy: SupportPolicy = BED_POLICY
    bounds: tuple = field(init=False)

    def __post_init__(self):
        self.bounds = tuple((min(values), max(values)) for values in zip(*(p for t in self.mesh for p in t)))


def cut_face(poly, distance):
    """Clip a convex stock face to the positive side of an authored cut."""
    points = []
    for a, b in pairwise(poly + poly[:1]):
        da, db = distance(*a), distance(*b)
        if da >= 0:
            points.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            points.append(tuple(x + (y - x) * t for x, y in zip(a, b)))
    return points


def trim(poly, edge, keep_right):
    side = 1 if keep_right else -1
    return cut_face(poly, lambda x, z: side * (x - edge))


def chip_corner(poly, side, depth):
    """Cut away a short shoulder at an exposed end of the block."""
    low, high = min(s for s, _ in poly), max(s for s, _ in poly)
    crown = max(z for _, z in poly)
    x = high if side > 0 else low
    length = (high - low) * 0.32
    return cut_face(poly, lambda s, z: crown - depth - z + side * (x - s) * depth / length)


def stock_trials(poly, can_refit, slot, minimum_width):
    """Offer the full block, shorter blocks, then blocks fitted down onto a ledge."""
    yield "kept", poly
    a = min(s for s, _ in poly)
    b = max(s for s, _ in poly)
    width = b - a
    for fraction in (0.08, 0.16, 0.24, 0.32, 0.40, 0.48):
        distance = width * fraction
        for side, edge in ((1, a + distance), (-1, b - distance)):
            trimmed = trim(poly, edge, side > 0)
            room = slot[1] - b if side > 0 else a - slot[0]
            if can_refit and room > 0.004:
                # Slide away from the newly shortened edge within the original stock slot.
                shift = side * min(room, distance * 0.25, 0.018)
                yield "trimmed and reseated", [(s + shift, z) for s, z in trimmed]
            yield "trimmed", trimmed
        yield "trimmed", trim(trim(poly, a + distance / 2, True), b - distance / 2, False)
    if can_refit:
        # A seat near the end of a slot can require a cut between the coarse
        # fractions. Try the shortest useful member against either slot end.
        fitted_width = minimum_width + 0.001
        if fitted_width < width:
            for end, edge, keep_right in ((slot[0], a + fitted_width, False), (slot[1], b - fitted_width, True)):
                shift = end - (b if keep_right else a)
                fitted = trim(poly, edge, keep_right)
                yield "trimmed and reseated" if shift else "trimmed", [(s + shift, z) for s, z in fitted]
        base = min(z for _, z in poly)
        for distance in (0.023, 0.049, 0.075):
            # Extend a bed to a low ledge while keeping the exposed top at its authored height.
            yield "rebedded", [(s, z - distance if z == base else z) for s, z in poly]
            yield "rebedded and trimmed", [
                (s, z - distance if z == base else z) for s, z in trim(poly, a + width * 0.22, True)
            ]
            yield "rebedded and trimmed", [
                (s, z - distance if z == base else z) for s, z in trim(poly, b - width * 0.22, False)
            ]


def borderline_bed(result, region):
    """Check whether a single row or column of probes could change a passing verdict."""
    x0, y0, x1, y1 = region.bounds_mm
    step = BED_POLICY.sample_mm
    cols, rows = ceil((x1 - x0) / step), ceil((y1 - y0) / step)
    return (
        result.max_overhang_mm + step >= BED_POLICY.max_overhang_mm
        or result.coverage_ratio - max(1 / cols, 1 / rows) <= BED_POLICY.min_coverage
    )


class WallBearing:
    def __init__(self, plane, output, openings):
        self.output = output
        self.openings = openings
        self.members = {}
        self.omitted = []
        origin = plane(0, 0, 0)
        x, y, _ = plane(1, 0, 0)
        dx, dy = x - origin[0], y - origin[1]
        length = hypot(dx, dy)
        self.origin = origin[0] * 1000, origin[1] * 1000
        self.direction = dx / length, dy / length

    def wall_mesh(self, triangles):
        # A rigid rotation into station/depth keeps the bed rectangular for the angled wall.
        ox, oy = self.origin
        dx, dy = self.direction
        return tuple(
            tuple(((x - ox) * dx + (y - oy) * dy, (y - oy) * dx - (x - ox) * dy, z) for x, y, z in tri)
            for tri in triangles
        )

    def root(self, name, start, stop):
        mesh = self.wall_mesh(self.output.triangles_mm(start, stop))
        if mesh:
            self.members[name] = Member(name, start, stop, mesh)

    def trial(self, name, prepared, poly, adjusted):
        mesh = self.wall_mesh(prepared.triangles_mm())
        if not mesh:
            return None, None
        # Measure the bed inside the worn edge and across the stone's central depth.
        low, high = min(s for s, _ in poly) * 1000, max(s for s, _ in poly) * 1000
        y = sorted(p[1] for tri in mesh for p in tri)
        mid = (y[0] + y[-1]) / 2
        half = min(126, (y[-1] - y[0]) * 0.30)
        inset = min(9, (high - low) * 0.10)
        region = SupportRegion("bed", (low + inset, mid - half, high - inset, mid + half))
        member = Member(name, 0, 0, mesh, region, adjusted=adjusted)
        neighbours = self.neighbours(member)
        member.candidates = tuple(below.name for below in neighbours)
        result, member.policy = self.measure(member, neighbours)
        return member, result

    def neighbours(self, member):
        x0, y0, x1, y1 = member.region.bounds_mm
        _, _, (z0, z1) = member.bounds
        return [
            below
            for below in self.members.values()
            if below is not member
            and below.bounds[0][0] <= x1
            and below.bounds[0][1] >= x0
            and below.bounds[1][0] <= y1
            and below.bounds[1][1] >= y0
            and below.bounds[2][0] < z1
            and below.bounds[2][1] >= z0 - BED_POLICY.gap_tolerance_mm
        ]

    def measure(self, member, neighbours, *, extra=None):
        result = self.probe(member, neighbours, member.policy, extra=extra)
        if member.policy == BED_POLICY and result.passed and borderline_bed(result, member.region):
            return self.probe(member, neighbours, FINE_BED_POLICY, extra=extra), FINE_BED_POLICY
        return result, member.policy

    def probe(self, member, neighbours, policy, *, extra):
        graph = SupportGraph()
        for below in neighbours:
            # A trial may lean on the accepted prefix. The final graph reconstructs its ancestry.
            graph.anchor(below.name, below.mesh)
        if extra is not None:
            graph.anchor(extra.name, extra.mesh)
        graph.add(
            member.name,
            member.mesh,
            regions=(member.region,),
            policy=policy,
            candidates=member.candidates,
        )
        return graph.evaluate()[member.name][0]

    def blocked_by(self, proposed):
        """Keep new cuts from blocking the bearing of members already placed."""
        (x0, x1), (y0, y1), (z0, z1) = proposed.bounds
        for placed in self.members.values():
            if placed.region is None:
                continue
            a, b, c, d = placed.region.bounds_mm
            if x1 < a or x0 > c or y1 < b or y0 > d:
                continue
            low, high = placed.bounds[2]
            if z1 < low - BED_POLICY.gap_tolerance_mm or z0 >= high:
                continue
            previous, _ = self.measure(placed, self.neighbours(placed), extra=proposed)
            if not previous.passed:
                return f"trial obstructs {placed.name}: {previous.message}"
        return None

    def accept(self, member, prepared):
        member.start = len(self.output.indices)
        self.output.append(prepared)
        member.stop = len(self.output.indices)
        self.members[member.name] = member

    def verify(self):
        graph = SupportGraph()
        for name, block in self.members.items():
            mesh = self.wall_mesh(self.output.triangles_mm(block.start, block.stop))
            if block.region is None:
                graph.anchor(name, mesh)
            else:
                graph.add(name, mesh, regions=(block.region,), policy=block.policy, candidates=block.candidates)
        measured = graph.evaluate()
        blocks = []
        for name, (bed,) in measured.items():
            if not bed.passed:
                raise ValueError(f"{name}: final crest bearing failed. {bed.message}")
            block = self.members[name]
            blocks.append(
                {
                    "name": name,
                    "adjustment": block.adjusted,
                    "station_range_mm": block.bounds[0],
                    "bed_bounds_mm": block.region.bounds_mm,
                    "elevation_range_mm": block.bounds[2],
                    "coverage_ratio": bed.coverage_ratio,
                    "max_overhang_mm": bed.max_overhang_mm,
                    "max_gap_mm": bed.max_gap_mm,
                    "sample_mm": block.policy.sample_mm,
                    "supporters": bed.supporters,
                    "anchor_reachable": bed.anchor_reachable,
                    "passed": bed.passed,
                }
            )
        roots = tuple(sorted(name for name, block in self.members.items() if block.region is None))
        return BearingReport(BED_POLICY, roots, tuple(blocks), tuple(self.omitted))
