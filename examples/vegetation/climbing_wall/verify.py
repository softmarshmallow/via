"""Check delivered climbing-wall axes, wood, petioles and leaves in Z-up metres."""

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from dataclasses import asdict
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2] / "lib"), str(HERE.parent)]

from climbing_wall.bake import RECIPE, ROOT, VARIANTS, support
from verify_geometry import _cross, _dot, _intersects_box, _sub, _triangles

TOL = 0.001
EPS = 1e-7


def require(condition, message):
    if not condition:
        raise ValueError(message)


def margin(a, b, ra, rb, box):
    """Minimize distance to a solid minus linearly interpolated stem radius.

    This function of position along a straight segment is convex, including
    when a segment crosses a face, edge or corner between the sampled joints.
    """

    def at(t):
        p = (x + t * (y - x) for x, y in zip(a, b))
        gaps = tuple(max(lo - x, x - hi) for x, lo, hi in zip(p, box.low, box.high))
        # Inside a box the signed distance is negative. Clamping it to zero
        # would let a tip thinner than the tolerance pass through the solid.
        distance = max(gaps)
        if distance > 0:
            distance = math.hypot(*(max(g, 0) for g in gaps))
        return distance - (ra + t * (rb - ra))

    lo, hi = 0.0, 1.0
    for _ in range(50):
        d = (hi - lo) / 3
        if at(lo + d) < at(hi - d):
            hi -= d
        else:
            lo += d
    return min(at(0), at(1), at((lo + hi) / 2))


def on_face(p, face):
    d = _sub(p, face.origin)
    return abs(_dot(d, _cross(face.u, face.v))) < EPS and all(
        -EPS <= _dot(d, axis) <= size + EPS
        for axis, size in zip((face.u, face.v), face.size)
    )


def contact_error(point, contact, following, faces, radius):
    face = faces[contact["host_id"]]
    p = contact["point"]
    normal = _cross(face.u, face.v)
    require(on_face(p, face), f"Contact outside {face.id}")
    require(math.dist(normal, contact["normal"]) < EPS, f"Wrong normal on {face.id}")
    if following and following["host_id"] != face.id:
        other = faces[following["host_id"]]
        # A planar handoff must start on the receiving rectangle too. At a
        # right-angle miter the axis is offset from both planes by one radius.
        n = _cross(other.u, other.v)
        if _dot(n, normal) == 0:
            require(math.dist(p, following["point"]) < EPS, "Skipped corner")
            normal = tuple(x + y for x, y in zip(normal, n))
    return math.dist(point, tuple(x + radius * y for x, y in zip(p, normal)))


def check_wood(triangles, axis):
    points, radii = axis["points"], axis["radii"]
    # The fixture emits a decagonal ring per sample and two end caps. Match
    # delivered vertices back to rings so a missing or displaced limb fails.
    vertices = {p for triangle in triangles for p in triangle}
    require(len(triangles) == 20 * (len(points) - 1) + 16, "Incomplete wood")
    require(len(vertices) == 10 * len(points), "Incomplete wood rings")
    rings = {}
    for p in vertices:
        error, i = min(
            (abs(math.dist(p, q) - r), i) for i, (q, r) in enumerate(zip(points, radii))
        )
        require(error < TOL, f"Wood does not follow {axis['id']}")
        rings[p] = i
    require(
        Counter(rings.values()) == {i: 10 for i in range(len(points))},
        "Unmatched wood rings",
    )
    spans = Counter()
    for triangle in triangles:
        indices = [rings[p] for p in triangle]
        require(max(indices) - min(indices) <= 1, "Wood bridges nonadjacent joints")
        if min(indices) != max(indices):
            spans[min(indices)] += 1
    require(
        spans == {i: 20 for i in range(len(points) - 1)},
        f"Missing wood span on {axis['id']}",
    )


def attached(axis, axes, contacts, branched):
    """A recorded parent must supply the actual, supported fork joint."""
    parent = axis["parent"]
    if parent not in axes or (parent != "ivy" and not branched):
        return False
    if parent != "ivy" and axes[parent]["parent"] != "ivy":
        return False
    return any(
        p == axis["points"][0]
        and r == axis["radii"][0]
        and c == contacts[axis["id"]][0]
        for p, r, c in zip(
            axes[parent]["points"], axes[parent]["radii"], contacts[parent]
        )
    )


def check_clearance(groups, boxes, counts, kind):
    # Use all primitives, including single-sided petioles in foliage.glb.
    for triangles in groups.values():
        for triangle in triangles:
            bounds = tuple((min(axis), max(axis)) for axis in zip(*triangle))
            for key, low, high in boxes:
                if any(b < lo or a > hi for (a, b), lo, hi in zip(bounds, low, high)):
                    continue
                if _intersects_box(triangle, low, high):
                    counts[f"{kind}_{key}"] += 1


def check_masonry(folder, solids):
    # The fitted boxes conservatively cover the actual beveled wall. Checking
    # all three corners in one convex box also covers each triangle interior.
    groups, _, _ = _triangles(folder / "wall.glb")
    covered = set()
    for triangles in groups.values():
        for triangle in triangles:
            for box in solids:
                if all(
                    all(
                        lo - EPS <= x <= hi + EPS
                        for x, lo, hi in zip(p, box.low, box.high)
                    )
                    for p in triangle
                ):
                    covered.add(box.id)
                    break
            else:
                raise ValueError(f"{folder.name} masonry exceeds its collision solids")
    require(covered == {b.id for b in solids}, "Missing masonry")
    return sum(map(len, groups.values()))


def verify_variant(folder):
    variant = folder.name
    data = json.loads((folder / "geometry.json").read_text())
    # Pre-comparison bakes use the original constant-radius contract.
    stage = data.get("stage", "baseline")
    require(stage in ("baseline", "foliage", "branched", "final"), "Unknown stage")
    branched = stage in ("branched", "final")
    faces, solids, blockers = support(variant)
    expected = {
        "recipe": RECIPE,
        "root": ROOT,
        "faces": list(map(asdict, faces)),
        "solids": list(map(asdict, solids)),
        "blockers": list(map(asdict, blockers)),
    }
    require(
        {k: data[k] for k in expected} == json.loads(json.dumps(expected)),
        f"{variant} changed authored inputs",
    )
    wall_count = check_masonry(folder, solids)
    faces = {f.id: f for f in faces}
    axes = {a["id"]: a for a in data["axes"]}
    contacts = data["contacts"]
    wood = folder / "wood.glb"
    groups, _, _ = _triangles(wood)
    wood_count = sum(map(len, groups.values()))
    foliage = folder / "foliage.glb"
    leaves, _, blades = _triangles(foliage)
    foliage_count = sum(map(len, leaves.values()))
    require(
        0 < len(blades) < foliage_count and set(leaves) <= set(axes),
        "Expected both leaves and petioles on identified branches",
    )
    # Each five-sided stalk has ten side triangles and a three-triangle cap.
    leaf_count = data["metrics"]["leaves"]
    require(foliage_count - len(blades) == 13 * leaf_count, "Incomplete petioles")
    if "stage" in data:
        by_axis = data["metrics"]["leaves_by_axis"]
        require(
            set(by_axis) == set(axes)
            and sum(by_axis.values()) == leaf_count
            and {key for key, number in by_axis.items() if number} == set(leaves),
            "Leaf inventory disagrees with emitted branches",
        )
    require(
        len(axes) == len(data["axes"]) and set(axes) == set(contacts) == set(groups),
        f"{variant} axis IDs disagree",
    )
    require(
        axes["ivy"]["parent"] is None
        and axes["ivy"]["radii"][0] == RECIPE["radius"]
        and contacts["ivy"][0]["host_id"] == ROOT[0]
        and math.dist(contacts["ivy"][0]["point"], faces[ROOT[0]].point(ROOT[1])) < EPS,
        "Invalid planted root",
    )
    children = Counter(a["parent"] for a in axes.values() if a["parent"] is not None)
    require(
        children["ivy"] <= 5
        and all(n <= 4 for parent, n in children.items() if parent != "ivy"),
        "Too many shoots",
    )
    secondary = sum(n for parent, n in children.items() if parent != "ivy")
    if branched:
        supported = [r for r, c in zip(axes["ivy"]["radii"], contacts["ivy"]) if c]
        require(supported[-1] < supported[0], "Leader does not taper on its support")
        if variant in ("flat", "corner"):
            require(secondary, "Missing secondary shoots")
    counts = {
        "disconnected": 0,
        "plate_contacts": 0,
        "unexpected_switches": 0,
        "wood_penetrations": 0,
        "wood_forbidden_triangles": 0,
        "foliage_penetrations": 0,
        "foliage_forbidden_triangles": 0,
        "penetrating_segments": 0,
        "forbidden_segments": 0,
    }
    boxes = [
        (key, tuple(x + TOL for x in box.low), tuple(x - TOL for x in box.high))
        for key, items in (
            ("penetrations", solids),
            ("forbidden_triangles", blockers),
        )
        for box in items
    ]
    max_error = max_tip = max_penetration = 0.0
    switches = segments = 0
    for key, axis in axes.items():
        path = contacts[key]
        points, radii = axis["points"], axis["radii"]
        require(
            len(points) == len(path) == len(radii) >= 2 and path[0], f"Invalid {key}"
        )
        if key != "ivy" and not attached(axis, axes, contacts, branched):
            counts["disconnected"] += 1
        tip = length = 0.0
        for i, (p, r, c) in enumerate(zip(points, radii, path)):
            require(
                all(map(math.isfinite, p)) and 0 < r <= RECIPE["radius"], "Invalid stem"
            )
            if i:
                a, ra = points[i - 1], radii[i - 1]
                require(r <= ra + EPS, f"{key} radius increases")
                span = math.dist(a, p)
                require(span > 0, "Zero length stem")
                segments += 1
                for box in solids + blockers:
                    gap = margin(a, p, ra, r, box)
                    max_penetration = max(max_penetration, -gap)
                    if gap < -TOL:
                        counts[
                            "penetrating_segments"
                            if box in solids
                            else "forbidden_segments"
                        ] += 1
                if c is None:
                    tip += span
                    continue
                length += span
                require(not tip, "Reattached after a free span")
                if c["host_id"] != path[i - 1]["host_id"]:
                    switches += 1
                    before = faces[path[i - 1]["host_id"]]
                    after = faces[c["host_id"]]
                    if not on_face(path[i - 1]["point"], after):
                        counts["unexpected_switches"] += 1
                    if _dot(before.normal, after.normal) == 0:
                        # Require both legs of the miter. A lone outer joint
                        # connected directly to a distant sample can float.
                        bend = radii[i - 2 : i + 1]
                        require(
                            i >= 2
                            and path[i - 2]["host_id"] == before.id
                            and math.dist(path[i - 2]["point"], c["point"]) < EPS
                            and max(bend) - min(bend) < EPS,
                            f"{key} incomplete convex miter",
                        )
            if not branched:
                require(r == RECIPE["radius"], "Changed supported radius")
            counts["plate_contacts"] += c["host_id"] == "plate"
            following = path[i + 1] if i + 1 < len(path) else None
            max_error = max(max_error, contact_error(p, c, following, faces, r))
        max_tip = max(max_tip, tip)
        require(length <= RECIPE["length"] + EPS, f"{key} over length")
        check_wood(groups[key], axis)
    check_clearance(groups, boxes, counts, "wood")
    check_clearance(leaves, boxes, counts, "foliage")
    require(
        max_error <= TOL and max_tip <= RECIPE["free_tip"] + EPS,
        f"{variant} contact error {max_error}, free length {max_tip}",
    )
    require(not any(counts.values()), f"{variant} violations {counts}")
    for path, count in (
        (wood, wood_count),
        (foliage, foliage_count),
        (folder / "wall.glb", wall_count),
    ):
        metrics = data["metrics"]["models"][path.stem]
        require(count == metrics["triangles"], f"{path.stem} triangle count mismatch")
        require(
            hashlib.sha256(path.read_bytes()).hexdigest() == metrics["sha256"],
            f"{path.stem} digest mismatch",
        )
    leader = [name for name, _ in groupby(c["host_id"] for c in contacts["ivy"] if c)]
    expected_path = {
        "flat": ["front", "return"],
        "corner": ["front", "return"],
        "window": ["front", "left", "lintel"],
        "removed": ["front"],
        "moved": ["front"],
    }
    require(leader == expected_path[variant], f"{variant} unexpected leader {leader}")
    diagnostic = data["required_route_failure"]
    if variant in ("removed", "moved"):
        target = "plate" if variant == "removed" else "right"
        require(
            diagnostic
            and "ivy" in diagnostic
            and f"required face {target}" in diagnostic
            and (variant != "moved" or "opening" in diagnostic),
            "Missing route diagnostic",
        )
    return dict(
        counts,
        stage=stage,
        primary_shoots=children["ivy"],
        secondary_shoots=secondary,
        leader=leader,
        switches=switches,
        segments=segments,
        wood_triangles=wood_count,
        foliage_triangles=foliage_count,
        blade_triangles=len(blades),
        petiole_triangles=foliage_count - len(blades),
        max_contact_error_m=max_error,
        max_penetration_m=max_penetration,
        max_free_tip_m=max_tip,
        required_route_failure=diagnostic,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bake", type=Path)
    args = parser.parse_args()
    results = {variant: verify_variant(args.bake / variant) for variant in VARIANTS}
    print(
        json.dumps({"tolerance_m": TOL, "variants": results}, indent=2, allow_nan=False)
    )


if __name__ == "__main__":
    main()
