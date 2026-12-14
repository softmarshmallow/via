"""Trace draw conflicts on three hatches. Run with an installed development wheel."""

import json
from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction


@dataclass(frozen=True)
class Skin:
    member: str
    surface: str
    panels: tuple
    visible: bool = True


def hatches(m, *, divide=False, fit=False):
    """All three leaves reference the same stock before the middle one is edited."""
    front = m.Panel("leaf", "lime", (0, 0, 240000, 120000))
    lip = m.Panel("leaf", "lime", (0, -18000, 240000, 0))
    plate = m.Panel("plate", "brass", (120000, 30000, 220000, 90000))
    for_leaf = (front,)
    if divide:
        for_leaf = (
            replace(front, bounds_um=(0, 0, 90000, 120000)),
            replace(front, bounds_um=(90000, 0, 240000, 120000)),
        )
    if fit:
        # Only the middle leaf has a permanently owned inset, wholly in its last panel.
        cut = m.partition(for_leaf[-1], [plate])
        for_leaf = for_leaf[:-1] + tuple(p for p in cut if p.owner == "leaf")
    return [
        (
            name,
            x,
            (
                Skin("leaf", "front", for_leaf if name == "middle" else (front,)),
                Skin("leaf", "lip", (lip,)),
                Skin("plate", "front", (plate,), name == "middle"),
            ),
        )
        for name, x in (("west", -400000), ("middle", 0), ("east", 400000))
    ]


@dataclass(frozen=True)
class Triangle:
    """Move the whole record, including when changing batch or order."""

    face: object
    member: str
    surface: str

    @property
    def origin(self):
        return self.face.source, self.member, self.surface


def emit(s, instances, *, merged=True, include_hidden=False):
    """Attach origins at triangulation. Only the draw order and batch may change later."""
    seen, authors = set(), set()
    rows = []
    for instance, x, skins in instances:
        if not isinstance(instance, str) or not instance.strip() or instance in seen:
            raise ValueError(f"ambiguous instance {instance!r}")
        seen.add(instance)
        serial = 0
        for skin in skins:
            owner = (instance, skin.member, skin.surface)
            if not all(isinstance(k, str) and k.strip() for k in owner) or owner in authors:
                raise ValueError(f"ambiguous surface {owner!r}")
            authors.add(owner)
            for panel in skin.panels:
                if panel.owner != skin.member:
                    raise ValueError(f"wrong panel for {owner!r}")
                for triangle in panel.triangles_um():
                    ref = instance, str(serial)
                    serial += 1
                    if not (skin.visible or include_hidden):
                        continue
                    vertices = tuple((u + x, v, w) for u, v, w in triangle)
                    face = s.Face(
                        *ref,
                        vertices,
                        material=panel.material,
                        batch="opaque" if merged else panel.material,
                    )
                    rows.append(Triangle(face, skin.member, skin.surface))
    return tuple(sorted(rows, key=lambda row: (row.face.batch, row.face.ref), reverse=merged))


def trace(s, rows):
    """Resolve each result inside one review. Never accept a parallel table."""
    by_ref = {}
    for row in rows:
        if not isinstance(row, Triangle):
            raise TypeError("supply each triangle with its origin")
        if row.face.ref in by_ref:
            raise ValueError(f"ambiguous origin for {row.face.ref}")
        by_ref[row.face.ref] = row
    return [
        {
            "refs": (hit.first, hit.second),
            "owners": (by_ref[hit.first].origin, by_ref[hit.second].origin),
            "area_mm2": str(hit.area_mm2),
            "reason": hit.reason,
        }
        for hit in s.overlaps(row.face for row in by_ref.values())
    ]


@dataclass(frozen=True)
class Pose:
    """One exact horizontal rotation followed by translation in integer µm."""

    c: int = 1
    s: int = 0
    denominator: int = 1
    shift: tuple[int, int, int] = (0, 0, 0)

    def __post_init__(self):
        if (
            not isinstance(self.shift, tuple)
            or len(self.shift) != 3
            or any(type(x) is not int for x in (self.c, self.s, self.denominator, *self.shift))
            or self.denominator <= 0
            or self.c**2 + self.s**2 != self.denominator**2
        ):
            raise ValueError("supply an exact rigid placement")

    def point(self, xyz):
        x, y, z = xyz
        dx, dy, dz = self.shift
        return (
            Fraction(self.c * x - self.s * y, self.denominator) + dx,
            Fraction(self.s * x + self.c * y, self.denominator) + dy,
            z + dz,
        )

    def place(self, face):
        points = []
        lost = False
        for point in face.vertices_um:
            u, v, z = self.point(point)
            lost |= u.denominator != 1 or v.denominator != 1
            points.append((round(u), round(v), z))
        # Rounding XY moves each point by at most sqrt(2)/2 µm. A 1 µm
        # displacement allowance cannot compensate for a rotated normal.
        return replace(face, vertices_um=tuple(points), uncertainty_um=int(lost))


def slopes(s, *, edge=False, fold=False, gap=False):
    outside = ((0, 0, 0), (320000, 0, 240000), (0, 180000, 0))
    inside = ((40000, 20000, 30000), (240000, 20000, 180000), (40000, 76000, 30000))
    if edge:
        inside = (outside[0], outside[1], (320000, -45000, 240000))
    if fold:
        inside = (*inside[:2], (40000, 76000, 30001))
    if gap:
        inside = tuple((x - 150, y, z + 200) for x, y, z in inside)
    return (s.Face("hood", "slope/0", outside), s.Face("inlay", "front/0", inside))


def measure(s, originals, poses, *, near_um=0):
    """One pair with known pre-placement coordinates. Never unplace world data."""
    if len(originals) != 2 or len(poses) != 2 or not all(isinstance(p, Pose) for p in poses):
        raise ValueError("retain both placements or report unknown placement")
    if any(face.uncertainty_um for face in originals):
        raise ValueError("unknown original precision, recapture before rounding")
    common = poses[0] == poses[1]
    model = list(s.overlaps(originals, near_um=near_um)) if common else None
    placed = [p.place(f) for p, f in zip(poses, originals, strict=True)]
    rounded = sorted(f.ref for f in placed if f.uncertainty_um)
    limits = []
    if not common:
        limits.append("different placements, no common model check")
    if rounded:
        limits.append("rounding may change slope or coverage, no clearance inference")
    witness = [tuple(poses[0].point(p) for p in hit.patch_um) for hit in model or ()]
    return {
        "model": model,
        "world": list(s.overlaps(placed, near_um=near_um)),
        "witness_um": witness,
        "placed": placed,
        "rounded": rounded,
        "limit": ". ".join(limits),
    }


BOTH = frozenset(("left", "right"))


def section(m, *, left=140000, right=80000, connected=True, active=BOTH, repair=True):
    """One fixed state of two front returns, u=north and v=up. Dimensions in µm."""
    if not (0 < right < 96000 and 116000 < left < 230000 and active <= BOTH):
        raise ValueError("keep the opening inside both returns and name the active pieces")

    # The opening is absent from the source. Never use a cover to represent a hole.
    def strips(owner, low, high):
        return tuple(
            m.Panel(owner, "clay", rect)
            for rect in (
                (low, 0, high, 20000),
                (low, 20000, 96000, 80000),
                (116000, 20000, high, 80000),
                (low, 80000, high, 100000),
            )
        )

    a, b = strips("left", 0, left), strips("right", right, 230000)
    if not (repair and connected and active == BOTH):
        return tuple(p for p in a + b if p.owner in active)
    # These are the two declared participants, with one shared skin at the seam.
    # Both partitions retain the identical named insert. Emit it just once.
    joint = strips("joint", right, left)
    return (
        tuple(
            p
            for base in (a, b)
            for panel, cover in zip(base, joint, strict=True)
            for p in m.partition(panel, [cover])
            if p.owner != cover.owner
        )
        + joint
    )


def joint_faces(s, panels, *, stations=None, label="end"):
    faces = []
    for panel in panels:
        x = 742000 if stations is None else stations[panel.owner]
        for i, triangle in enumerate(panel.triangles_um()):
            points = tuple((x, u, v) for u, v, _ in triangle)
            faces.append(
                s.Face(
                    panel.owner,
                    f"{label}/{panel.bounds_um}/{i}",
                    points,
                    material=panel.material,
                    batch="front",
                )
            )
    return faces


def assembly(s, m, *, connected, active=BOTH, end=742000, start=742000):
    """Meet the two pieces by explicit station. The remote ends are never candidates for trimming."""
    if connected and end != start:
        raise ValueError("the named station must agree at both ends")
    outer = section(m, connected=False, active=active)
    meeting = section(m, connected=connected, active=active)
    return joint_faces(
        s, outer, stations={"left": 0, "right": 1300000}, label="outer"
    ) + joint_faces(s, meeting, stations={"left": end, "right": start, "joint": end})


def report(s, m):
    """Small JSON receipt. Triangle refs and patch coordinates are scoped to their run."""

    def run_hatch(divide=False, fit=False):
        return trace(s, emit(s, hatches(m, divide=divide, fit=fit)))

    def describe(h):
        return {
            "refs": [h.first, h.second],
            "reason": h.reason,
            "area_mm2": str(h.area_mm2),
            "separation_um": str(h.separation_um),
            "patch_um": h.patch_um,
            "uncertainty_um": h.uncertainty_um,
        }

    def run_pair(a, b, **options):
        evidence = measure(s, slopes(s, **options), (a, b), near_um=9000)
        for frame in ("model", "world"):
            if evidence[frame] is not None:
                evidence[frame] = [describe(h) for h in evidence[frame]]
        evidence["placed"] = [
            {"ref": f.ref, "vertices_um": f.vertices_um, "uncertainty_um": f.uncertainty_um}
            for f in evidence["placed"]
        ]
        return evidence

    def meeting(**options):
        faces = assembly(s, m, **options)
        hits = list(s.overlaps(faces))
        # Here the two tessellations are internally disjoint, so each patch counts once.
        return {
            "triangles": len(faces),
            "pairs": len(hits),
            "area_mm2": format(sum((h.area_mm2 for h in hits), Decimal(0)).normalize(), "f"),
        }

    identity = Pose()
    turn = Pose(12, 5, 13)
    return {
        "hatches": {
            "original": run_hatch(),
            "divided": run_hatch(True),
            "fitted": run_hatch(True, True),
            "undo_fit": run_hatch(True),
            "restored": run_hatch(),
        },
        "slopes": {
            "identity": run_pair(identity, identity),
            "oblique": run_pair(turn, turn),
            "gap": run_pair(turn, turn, gap=True),
            "fold": run_pair(turn, turn, fold=True),
            "edge": run_pair(turn, turn, edge=True),
            "relative": run_pair(identity, Pose(shift=(-150, 0, 200))),
        },
        "joint": {
            "raw": meeting(connected=False),
            "joined": meeting(connected=True),
            "broken": meeting(connected=False, start=753000),
            "coarse": meeting(connected=True, active={"left"}),
        },
    }


if __name__ == "__main__":
    import via

    print(
        json.dumps(
            report(via.library("review.surfaces"), via.library("masonry.boundary")),
            default=str,
            sort_keys=True,
            indent=2,
        )
    )
