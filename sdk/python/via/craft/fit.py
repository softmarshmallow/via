"""Read back the Craft writer’s static triangles and sample fitted faces in mm."""

from collections import namedtuple
from math import isfinite

import numpy as np
from .changes import verify
from .shapes import Frame, _mathutils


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
    _mathutils("Triangle queries")
    from mathutils.bvhtree import BVHTree

    points = triangles.reshape(-1, 3)
    faces = np.arange(len(points)).reshape(-1, 3)
    return BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)


Crossing = namedtuple("Crossing", "pose moving fixed")


def crossings(faces, level, *, pairs, poses):
    """Yield intersecting named pairs at each absolute rigid pose, in travel order."""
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
    Vector = _mathutils("Joint probes").Vector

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
