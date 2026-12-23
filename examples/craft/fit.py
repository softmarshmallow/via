"""Read back the Craft writer’s static triangles and sample fitted faces in mm."""

from collections import namedtuple
from math import isfinite

import numpy as np
from changes import verify


def check_area(name, triangles, frame):
    a, b, c = triangles.transpose(1, 0, 2)
    collapsed = ~np.any(np.cross(b - a, c - a), axis=1)
    if collapsed.any():
        where = int(np.argmax(collapsed))
        raise ValueError(
            f"{name} triangle {where} has no area in {frame}. Preserve finer detail or refit it."
        )


def integer_mm(name, triangles):
    """Optional conversion for an integer-mm query. Never discard a collapsed face."""
    points = np.rint(triangles)
    # Keep both products and their difference in signed 64-bit range.
    if not np.isfinite(points).all() or np.abs(points).max() >= 2**30:
        raise ValueError(f"{name} outside the local mm grid. Check the frame and units.")
    points = points.astype(np.int64)
    check_area(name, points, "integer mm")
    return points


def geometry(model, receipt):
    doc, start_of_buffer = verify(model, receipt)

    def read(index):
        entry = doc["accessors"][index]
        view = doc["bufferViews"][entry["bufferView"]]
        dtype = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[entry["componentType"]]
        start = start_of_buffer + view["byteOffset"]
        return np.frombuffer(model[start : start + view["byteLength"]], dtype).reshape(-1, 3)

    meshes = []
    for mesh in doc["meshes"]:
        (primitive,) = mesh["primitives"]
        meshes.append(
            (read(primitive["attributes"]["POSITION"]).astype(float) * 1000, read(primitive["indices"]))
        )
    for name, span in receipt["triangles"].items():
        vertices, indices = meshes[span["mesh"]]
        first = span["first"]
        yield name, vertices[indices[first : first + span["count"]]]


def tree(triangles):
    from mathutils.bvhtree import BVHTree

    points = triangles.reshape(-1, 3)
    faces = np.arange(len(points)).reshape(-1, 3)
    return BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)


Crossing = namedtuple("Crossing", "pose moving fixed")


def crossings(faces, level, *, pairs, poses):
    """Yield intersecting named pairs at each absolute rigid pose, in travel order."""
    from shapes import Frame

    where = f"{level} access unknown."
    if not isinstance(poses, (list, tuple)) or not poses:
        raise ValueError(f"{where} Give an ordered list of poses.")
    for i, pose in enumerate(poses):
        if not isinstance(pose, Frame):
            raise TypeError(f"{where} Supply a rigid frame at pose {i}.")

    # Require the complete selection even when the caller only asks for the first hit.
    targets = {}
    fixed = set()
    for moving, partner in sorted(set(pairs)):
        targets.setdefault(moving, []).append(partner)
        fixed.add(partner)
    if not targets:
        raise ValueError(f"{where} Name the moving and fixed pairs.")
    for name in sorted(fixed | targets.keys()):
        if name in targets and name in fixed:
            raise ValueError(f"{where} Choose one role for {name}.")
        triangles = faces.get(name)
        if triangles is None or not len(triangles) or not np.isfinite(triangles).all():
            raise ValueError(f"{where} Restore the triangles of {name}.")

    obstacles = {name: tree(faces[name]) for name in sorted(fixed)}
    for i, pose in enumerate(poses):
        for moving, partners in targets.items():
            triangles = faces[moving]
            if pose.rotation is not None:
                triangles = triangles @ np.asarray(pose.rotation).T
            placed = tree(triangles + pose.at)
            for partner in partners:
                if placed.overlap(obstacles[partner]):
                    yield Crossing(i, moving, partner)


_Sample = namedtuple("_Sample", "first second gap")


def probe(first, second, start, end):
    """Sample facing surfaces along a segment from the first part towards the second.

    Cast back from each opposite end. A positive gap means separation in mm,
    negative means insertion. A missed face leaves the distance unknown.
    """
    from mathutils import Vector

    axis = Vector(end) - Vector(start)
    length = axis.length
    if not length:
        raise ValueError("Give the probe two distinct endpoints.")
    axis.normalize()
    a = first.ray_cast(end, -axis, length)[0]
    b = second.ray_cast(start, axis, length)[0]
    if a is None or b is None:
        return None
    return _Sample(a, b, (b - a).dot(axis))


class Joints:
    """Check the chosen samples of one delivered copy, reusing each member's tree."""

    def __init__(self, faces, level):
        self.faces = faces
        self.level = level
        self.trees = {}

    def require_gap(self, first, second, start, end, *, target, tolerance, remedy, label=None):
        """Return the signed distance in mm if it is in the inclusive target interval."""
        where = f"{self.level} {first} to {second} along {start} to {end} mm"
        if not isfinite(target) or not isfinite(tolerance) or tolerance < 0:
            raise ValueError(f"{where}. Give a finite target and finite nonnegative tolerance in mm.")
        if not np.isfinite((start, end)).all() or np.array_equal(start, end):
            raise ValueError(f"{where}. Give two distinct finite endpoints in mm.")
        expected = f"Expected {target:g} ± {tolerance:g} mm. {where}. {remedy}"
        for name in (first, second):
            if name not in self.faces:
                raise ValueError(f"Gap unknown. Restore missing {name}. {expected}")
            if name not in self.trees:
                self.trees[name] = tree(self.faces[name])
        sample = probe(self.trees[first], self.trees[second], start, end)
        if sample is None or not isfinite(sample.gap):
            raise ValueError(f"Gap unknown. Check both surfaces on the segment. {expected}")
        gap = sample.gap
        if not target - tolerance <= gap <= target + tolerance:
            subject = label or f"{second} gap"
            raise ValueError(f"{subject} {gap:.2f} mm (error {gap - target:+g} mm). {expected}")
        return gap


def inspect(model, receipt, socket):
    from mill import BRIDGE

    parts = dict(geometry(model, receipt))
    arm = tree(parts["arm"])
    lip = tree(parts["lip"])
    ferrule = tree(parts["grip.socket"])
    whole = tree(np.concatenate(list(parts.values())))

    # Probe away from the spindle. Both sides must actually meet the socket plane.
    x, y, z = socket
    for dx, dz in [(4.5, 0), (-4.5, 0), (0, 4.5), (0, -4.5)]:
        seat = probe(arm, ferrule, (x + dx, y - 10, z + dz), (x + dx, y + 10, z + dz))
        if seat is None:
            raise ValueError(f"Restore arm and grip.socket bearing at ({x + dx}, {z + dz}) mm.")
        if max(abs(seat.first.y - y), abs(seat.second.y - y), abs(seat.gap)) > 0.01:
            raise ValueError(f"grip.socket gap {seat.gap:.3f} mm. Seat both faces at {y} mm.")
    gaps = []
    for x in range(60, 66):
        clearance = probe(lip, arm, (x, 160, 0), (x, 240, 0))
        if clearance is None:
            raise ValueError(
                f"Unknown arm clearance at x={x} mm. Restore the lip and bridge or adjust the 160–240 mm probe."
            )
        gaps.append(clearance.gap)
    if min(gaps) < 8.99:
        raise ValueError(f"arm clearance {min(gaps):.2f} mm. Raise the bridge to clear the lip by 9 mm.")
    for x in (46, 70):
        if whole.ray_cast((x, BRIDGE + 8, -90), (0, 0, 1))[0] is not None:
            raise ValueError(f"Blocked crank window at {x} mm. Restore the punched opening.")
    feed = whole.ray_cast((0, 240, 18), (0, -1, 0))[0]
    if feed is None or abs(feed.y - 116) > 0.01:
        raise ValueError("Restore the open feed down to the insert at 116 mm.")
    return round(min(gaps), 3)
