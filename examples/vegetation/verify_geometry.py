"""Independently check delivered garden triangles in the fixture's Z-up frame."""

import hashlib
import json
import math
import struct
from collections import defaultdict
from pathlib import Path

from art import BENT, GRADE_RADIUS, terrain_grade
from vegetation.growth import Triangle, raycast

# A sightline through the upper reveal. The intentionally routed stem and its
# leaf fans use the lower reveal. These coordinates are the fixture's review gate.
REVEAL_LOW = (-0.36, 1.48, 3.22)
REVEAL_HIGH = (0.36, 2.60, 3.78)
GEOMETRY_TOLERANCE = 0.001


def _triangles(path):
    raw = Path(path).read_bytes()
    magic, version, length, json_size, json_tag = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, length, json_tag) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError(f"Invalid garden GLB header: {path}")
    end = 20 + json_size
    doc = json.loads(raw[20:end])
    size, tag = struct.unpack_from("<I4s", raw, end)
    payload = memoryview(raw)[end + 8 :]
    if tag != b"BIN\0" or size != len(payload):
        raise ValueError(f"Invalid garden GLB buffer: {path}")

    groups = defaultdict(list)
    hashes = defaultdict(hashlib.sha256)
    foliage = []
    for node_id in doc["scenes"][doc["scene"]]["nodes"]:
        node = doc["nodes"][node_id]
        if set(node) - {"mesh", "name", "extras"}:
            raise ValueError(
                f"Unexpected garden node transform or hierarchy: {node_id}"
            )
        mesh = doc["meshes"][node["mesh"]]
        for primitive in mesh["primitives"]:
            extras = primitive.get("extras", {})
            feature = extras.get("feature", mesh.get("name"))
            if not feature:
                raise ValueError("Garden GLB primitive is missing its semantic feature")
            if primitive.get("mode", 4) != 4 or "indices" in primitive:
                raise ValueError(
                    f"Garden feature {feature!r} needs an unindexed triangle list"
                )

            for name, accessor_id in sorted(primitive["attributes"].items()):
                accessor = doc["accessors"][accessor_id]
                view = doc["bufferViews"][accessor["bufferView"]]
                if view["buffer"] != 0 or "byteStride" in view or "sparse" in accessor:
                    raise ValueError(
                        f"Unexpected accessor layout in garden feature {feature!r}"
                    )
                start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
                data = payload[
                    start : start + view["byteLength"] - accessor.get("byteOffset", 0)
                ]
                hashes[feature].update(name.encode())
                hashes[feature].update(data)
                if name == "POSITION":
                    if (accessor["type"], accessor["componentType"]) != ("VEC3", 5126):
                        raise ValueError(
                            f"Unexpected position type in garden feature {feature!r}"
                        )
                    if len(data) != 12 * accessor["count"] or accessor["count"] % 3:
                        raise ValueError(
                            f"Invalid position count in garden feature {feature!r}"
                        )
                    vertices = [
                        (x, -z, y) for x, y, z in struct.iter_unpack("<fff", data)
                    ]
                    if any(
                        not math.isfinite(value)
                        for point in vertices
                        for value in point
                    ):
                        raise ValueError(
                            f"Nonfinite position in garden feature {feature!r}"
                        )
            triangles = list(zip(vertices[::3], vertices[1::3], vertices[2::3]))
            groups[feature].extend(triangles)
            if doc["materials"][primitive["material"]].get("doubleSided", False):
                foliage.extend(triangles)
    return groups, hashes, foliage


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _along(a, direction, distance):
    return tuple(x + dx * distance for x, dx in zip(a, direction))


def _edges(triangle):
    a, b, c = triangle
    return ((a, b), (b, c), (c, a))


def _bounds(triangles):
    points = [point for triangle in triangles for point in triangle]
    return tuple(map(min, zip(*points))), tuple(map(max, zip(*points)))


def _box_distance2(a, b):
    return sum(max(0.0, a0 - b1, b0 - a1) ** 2 for a0, a1, b0, b1 in zip(*a, *b))


def _inside(point, edges, normal):
    return all(
        _dot(_cross(_sub(b, a), _sub(point, a)), normal) >= 0.0 for a, b in edges
    )


def _point_edge2(point, a, b):
    edge = _sub(b, a)
    offset = _sub(point, a)
    length2 = _dot(edge, edge)
    t = min(1.0, max(0.0, _dot(edge, offset) / length2)) if length2 else 0.0
    delta = _along(offset, edge, -t)
    return _dot(delta, delta)


def _vertex_distance2(points, edges, normal):
    a = edges[0][0]
    normal2 = _dot(normal, normal)
    best = math.inf
    for point in points:
        factor = _dot(_sub(point, a), normal) / normal2 if normal2 else 0.0
        if normal2 and _inside(_along(point, normal, -factor), edges, normal):
            best = min(best, factor * factor * normal2)
        else:
            best = min(best, *(_point_edge2(point, u, v) for u, v in edges))
    return best


def _edges_cross_face(edges, receiving_edges, normal):
    a = receiving_edges[0][0]
    for start, stop in edges:
        d0, d1 = (_dot(_sub(p, a), normal) for p in (start, stop))
        if d0 != d1 and d0 * d1 <= 0.0:
            contact = _along(start, _sub(stop, start), d0 / (d0 - d1))
            if _inside(contact, receiving_edges, normal):
                return True
    return False


def _edge_cross_distance2(a, b, c, d):
    u, v, gap = _sub(b, a), _sub(d, c), _sub(a, c)
    uv = _cross(u, v)
    denominator = _dot(uv, uv)
    if denominator:
        s = _dot(_cross(v, gap), uv) / denominator
        t = _dot(_cross(u, gap), uv) / denominator
        if 0.0 <= s <= 1.0 and 0.0 <= t <= 1.0:
            delta = _sub(_along(a, u, s), _along(c, v, t))
            return _dot(delta, delta)
    # Endpoint cases are already covered by point-to-face tests.
    return math.inf


def _triangle_distance2(a, b):
    ae, be = _edges(a), _edges(b)
    an, bn = (_cross(_sub(y, x), _sub(z, x)) for x, y, z in (a, b))
    if _edges_cross_face(ae, be, bn) or _edges_cross_face(be, ae, an):
        return 0.0
    return min(
        _vertex_distance2(a, be, bn),
        _vertex_distance2(b, ae, an),
        *(_edge_cross_distance2(p, q, r, s) for p, q in ae for r, s in be),
    )


def _distance(left, right):
    right = [(triangle, _bounds((triangle,))) for triangle in right]
    best = math.inf
    for a in left:
        bounds = _bounds((a,))
        for b, other in right:
            if _box_distance2(bounds, other) < best:
                best = min(best, _triangle_distance2(a, b))
    return math.sqrt(best)


def _intersects_box(triangle, low, high):
    """Clip the triangle against the six box half-spaces."""
    if _box_distance2(_bounds((triangle,)), (low, high)) > 0.0:
        return False
    polygon = list(triangle)
    for i, (lo, hi) in enumerate(zip(low, high)):
        for edge, direction in ((lo, 1), (hi, -1)):
            clipped = []
            for a, b in zip(polygon, polygon[1:] + polygon[:1]):
                av, bv = (a[i] - edge) * direction, (b[i] - edge) * direction
                if av >= 0.0:
                    clipped.append(a)
                if (av < 0.0) != (bv < 0.0):
                    clipped.append(_along(a, _sub(b, a), av / (av - bv)))
            polygon = clipped
            if not polygon:
                return False
    return True


def _pane_blocks_reveal(triangles):
    # Test both the lower branch corridor and the upper sightline. A pane
    # fragment that happens to hit an AABB is not enough to close the reveal.
    probes = ((0.0, 1.41), (-0.30, 3.32), (0.30, 3.32), (-0.30, 3.70), (0.30, 3.70))
    for x, z in probes:
        ray = (((x, 1.48, z), (x, 2.60, z)),)
        for triangle in triangles:
            a, b, c = triangle
            if _edges_cross_face(ray, _edges(triangle), _cross(_sub(b, a), _sub(c, a))):
                break
        else:
            return False
    return True


def _section_x(triangles, y, z):
    """Intersect emitted faces with a line along X through the given Y and Z."""
    for a, b, c in triangles:
        normal = _cross(_sub(b, a), _sub(c, a))
        if abs(normal[0]) < 1e-12:
            continue
        x = a[0] - ((y - a[1]) * normal[1] + (z - a[2]) * normal[2]) / normal[0]
        if _inside((x, y, z), _edges((a, b, c)), normal):
            yield x


def _rock_throat(groups, variant):
    """Measure the two facing planes at several stations along the stem."""
    gap = 0.08 if variant == "rock-moved" else 0.30
    expected = (-2.64, -2.64 + gap)
    measured = []
    for y in (-2.57, -2.34, -2.19):
        for z in (0.46, 0.54):
            west = max(_section_x(groups["rock-west"], y, z), default=math.inf)
            east = min(_section_x(groups["rock-east"], y, z), default=-math.inf)
            if any(
                abs(got - target) > GEOMETRY_TOLERANCE
                for got, target in zip((west, east), expected)
            ):
                raise ValueError(
                    f"{variant}: missing planar rock throat at Y={y} Z={z}: {west}, {east}"
                )
            measured.append(east - west)
    return min(measured)


def _ground_gap(parts, ground):
    low, high = _bounds(parts)
    bounds = (tuple(x - 0.010 for x in low), tuple(x + 0.010 for x in high))
    nearby = [t for t in ground if _box_distance2(bounds, _bounds((t,))) == 0.0]
    return _distance(parts, nearby)


def _slope_checks(groups, variant):
    trunk = groups["slope-tree.trunk"]
    roots = groups["slope-tree.roots"]
    points = {point for triangle in trunk for point in triangle}
    top = max(p[2] for p in points)

    def ring_center(z):
        ring = sorted(p for p in points if abs(p[2] - z) < 0.025)
        if len(ring) < 5:
            raise ValueError(f"{variant}: slope trunk ring missing near {z:.3f} m")
        return tuple(sum(coords) / len(ring) for coords in zip(*ring))

    leader = ring_center(top)
    dx, dy, dz = _sub(leader, ring_center(top - 0.5))
    angle = math.degrees(math.atan2(math.hypot(dx, dy), dz))
    if angle > 5.0:
        raise ValueError(f"{variant}: rendered upper leader tilted {angle:.2f}°")

    x, y = BENT
    ground = groups["garden"]
    receivers = [
        Triangle(str(i), *triangle)
        for i, triangle in enumerate(ground)
        if min(p[0] for p in triangle) <= x + GRADE_RADIUS
        and max(p[0] for p in triangle) >= x - GRADE_RADIUS
        and min(p[1] for p in triangle) <= y + GRADE_RADIUS
        and max(p[1] for p in triangle) >= y - GRADE_RADIUS
    ]

    def rendered_height(u, v):
        hit = raycast((u, v, 3), (0, 0, -1), receivers, 6)
        if hit is None:
            raise ValueError(f"{variant}: missing ground at the slope profile probe")
        return hit.point[2]

    grade, aspect = terrain_grade(BENT, rendered_height)
    sweep = (leader[0] - x, leader[1] - y)
    if grade > 15 and _dot(sweep, aspect) < 0.15:
        raise ValueError(f"{variant}: the slope specimen must sweep downhill")
    if grade < 5 and math.hypot(*sweep) > 0.10:
        raise ValueError(f"{variant}: the flat specimen must rise above its root")

    # Use the uphill roots on the bank and the west roots on the flat reference.
    down = aspect if grade > 1e-4 else (1.0, 0.0)
    uphill = [t for t in roots if all(_dot((p[0] - x, p[1] - y), down) < 0 for p in t)]
    if not uphill:
        raise ValueError(f"{variant}: missing uphill slope root geometry")
    contact = _ground_gap(uphill, ground)
    if contact > 0.010:
        raise ValueError(
            f"{variant}: rendered uphill root does not meet the ground within 10 mm"
        )
    return {
        "slope_tree_upper_leader_angle_deg": round(angle, 6),
        "slope_tree_uphill_root_ground_gap_m": round(contact, 6),
        "slope_tree_rendered_grade_deg": round(grade, 4),
        "slope_tree_rendered_downhill_bearing_deg": (
            round(math.degrees(math.atan2(*aspect)) % 360, 4) if grade > 1e-4 else None
        ),
        "slope_tree_rendered_horizontal_sweep_m": round(math.hypot(*sweep), 4),
    }


def verify(path, variant):
    """Return fixed-fixture clearance and change evidence from delivered vertices."""
    groups, hashes, foliage = _triangles(path)
    required = (
        "rock-west",
        "rock-east",
        "rock-shoot",
        "rock-shoot.bed",
        "rock-shoot.roots",
        "rock-shoot.foliage",
        "window-limb",
        "window-limb.roots",
        "window-limb.foliage",
        "masonry",
        "wall-moss",
        "slope-tree.crown",
        "flat-control.crown",
        "slope-tree.trunk",
        "slope-tree.roots",
        "garden",
    )
    for feature in required:
        if not groups.get(feature):
            raise ValueError(f"{variant}: missing rendered feature {feature!r}")

    west, east = (_bounds(groups[key]) for key in ("rock-west", "rock-east"))
    shoot = groups["rock-shoot"]
    shoot_y = _bounds(shoot)[1][1]
    shoot_foliage = groups["rock-shoot.foliage"]
    clearance = {
        key: _distance(shoot + shoot_foliage, groups[key])
        for key in ("rock-west", "rock-east")
    }
    if min(clearance.values()) + GEOMETRY_TOLERANCE < 0.010:
        raise ValueError(
            f"{variant}: rendered shoot falls within the rock clearance: {clearance}"
        )
    gap = _rock_throat(groups, variant)
    fissure_contact = _distance(
        shoot + groups["rock-shoot.roots"], groups["rock-shoot.bed"]
    )
    if fissure_contact > 0.010:
        raise ValueError(f"{variant}: rock shoot misses its rendered root fissure")
    root_ground_gap = {}
    for name in ("rock-shoot", "window-limb"):
        contact = _ground_gap(groups[f"{name}.roots"], groups["garden"])
        if contact > 0.010:
            raise ValueError(
                f"{variant}: {name} roots miss the rendered ground by {contact:.3f} m"
            )
        root_ground_gap[name] = round(contact, 6)

    diameter = None
    if not any(
        _intersects_box(t, (-3.06, -4.04, 0.07), (-2.05, -3.0, 0.80))
        for t in shoot_foliage
    ):
        raise ValueError(f"{variant}: missing rock shoot foliage before the gap")

    # Check that the moved-rock preview ends on the entrance side, and that
    # the open specimen has actual stem faces inside and beyond the gap.
    if variant == "rock-moved":
        if (
            gap >= 0.120
            or not east[0][1] - 0.24 < shoot_y < east[0][1]
            or _bounds(shoot_foliage)[1][1] >= east[0][1]
        ):
            raise ValueError(
                f"{variant}: rendered rock gap or shortened shoot is out of position"
            )
    else:
        gap_low = (west[1][0], max(west[0][1], east[0][1]), 0.40)
        gap_high = (east[0][0], min(west[1][1], east[1][1]), 0.75)
        if (
            gap < 0.16
            or shoot_y <= gap_high[1]
            or not any(
                _intersects_box(triangle, gap_low, gap_high) for triangle in shoot
            )
            or not any(
                _intersects_box(t, (-2.7, -1.83, 0.72), (-1.55, -0.71, 1.71))
                for t in shoot_foliage
            )
        ):
            raise ValueError(
                f"{variant}: rendered shoot does not pass through the rock gap"
            )
        section = list(_section_x(shoot, -2.479, 0.5101))
        diameter = max(section, default=0) - min(section, default=0)
        if abs(diameter - 0.120) > 0.002:
            raise ValueError(
                f"{variant}: rendered shoot width in the rock throat is {diameter:.3f} m"
            )

    infill = groups.get("window-infill", [])
    foliage_hits = sum(
        _intersects_box(triangle, REVEAL_LOW, REVEAL_HIGH) for triangle in foliage
    )
    if foliage_hits:
        raise ValueError(
            f"{variant}: {foliage_hits} leaf triangles intrude in the protected upper reveal"
        )
    solids = sum(
        _intersects_box(triangle, REVEAL_LOW, REVEAL_HIGH)
        for feature, triangles in groups.items()
        if feature != "window-infill"
        for triangle in triangles
    )
    if solids:
        raise ValueError(
            f"{variant}: {solids} triangles intrude in the protected upper reveal"
        )
    moss_hits = sum(
        _intersects_box(triangle, (-1.40, 1.46, 1.12), (1.40, 2.61, 3.78))
        for triangle in groups["wall-moss"]
    )
    if moss_hits:
        raise ValueError(
            f"{variant}: {moss_hits} wall moss triangles intrude in the exclusion"
        )

    stem = groups["window-limb"]
    stem_y = _bounds(stem)[1][1]
    stem_foliage = groups["window-limb.foliage"]
    if not any(
        _intersects_box(t, (-0.15, -0.95, 0.12), (1.17, 0.9, 2.19))
        for t in stem_foliage
    ):
        raise ValueError(f"{variant}: missing window limb foliage before the reveal")
    # Probe the actual pane at the original passage and at the protected upper
    # reveal. A solid offset elsewhere will not satisfy both probes.
    lower = ((-0.16, 1.88, 1.30), (0.18, 2.14, 1.52))
    pane_hits = sum(_intersects_box(t, REVEAL_LOW, REVEAL_HIGH) for t in infill)
    pane_clearance = None
    if variant == "window-closed":
        if not pane_hits or not _pane_blocks_reveal(infill):
            raise ValueError(
                f"{variant}: rendered pane fails to close the passage and upper reveal"
            )
        pane_clearance = _distance(stem + stem_foliage, infill)
        if (
            pane_clearance + GEOMETRY_TOLERANCE < 0.035
            or not 1.48 < stem_y < _bounds(infill)[0][1]
            or _bounds(stem_foliage)[1][1] >= _bounds(infill)[0][1]
        ):
            raise ValueError(
                f"{variant}: rendered window stem failed to stop short of the pane"
            )
    elif (
        infill
        or stem_y < 2.60
        or not any(_intersects_box(t, *lower) for t in stem)
        or not any(
            _intersects_box(t, (-0.19, 2.64, 2.48), (1.03, 3.35, 3.23))
            for t in stem_foliage
        )
    ):
        raise ValueError(
            f"{variant}: rendered window stem does not clear the open reveal"
        )

    return {
        **_slope_checks(groups, variant),
        "hero_root_ground_gap_m": root_ground_gap,
        "rock_shoot_fissure_contact_m": round(fissure_contact, 6),
        "rock_rendered_gap_m": round(gap, 6),
        "rock_shoot_rendered_throat_width_m": round(diameter, 6)
        if diameter is not None
        else None,
        "rock_shoot_rendered_clearance_m": {
            key: round(value, 6) for key, value in clearance.items()
        },
        "rock_shoot_furthest_y_m": round(shoot_y, 6),
        "protected_upper_reveal": [REVEAL_LOW, REVEAL_HIGH],
        "protected_upper_reveal_triangle_count": solids,
        "protected_upper_reveal_leaf_triangle_count": foliage_hits,
        "window_infill_upper_reveal_triangle_count": pane_hits,
        "window_stem_infill_clearance_m": round(pane_clearance, 6)
        if pane_clearance is not None
        else None,
        "wall_moss_exclusion_triangle_count": moss_hits,
        "geometry_digests": {
            key: value.hexdigest() for key, value in sorted(hashes.items())
        },
    }
