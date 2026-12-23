"""Read back this writer's static triangles and sample Cinder's seat, lip and openings."""

import json
import struct
from hashlib import sha256

import numpy as np
from mathutils.bvhtree import BVHTree
from mill import BRIDGE


def geometry(model, receipt):
    # This is a paired, in-memory export. Never interpret a previous build's ranges.
    if receipt["sha256"] != sha256(model).hexdigest():
        raise ValueError("Stale part ranges. Re-export the model.")
    size = struct.unpack_from("<I", model, 12)[0]
    doc = json.loads(model[20 : 20 + size])

    def read(index):
        entry = doc["accessors"][index]
        view = doc["bufferViews"][entry["bufferView"]]
        dtype = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[entry["componentType"]]
        start = 28 + size + view["byteOffset"]
        return np.frombuffer(model[start : start + view["byteLength"]], dtype).reshape(-1, 3)

    meshes = []
    for mesh in doc["meshes"]:
        (primitive,) = mesh["primitives"]
        meshes.append((read(primitive["attributes"]["POSITION"]) * 1000, read(primitive["indices"])))
    for name, span in receipt["triangles"].items():
        vertices, indices = meshes[span["mesh"]]
        first = span["first"]
        yield name, vertices[indices[first : first + span["count"]]]


def tree(triangles):
    points = triangles.reshape(-1, 3)
    faces = np.arange(len(points)).reshape(-1, 3)
    return BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)


def inspect(model, receipt, socket):
    parts = dict(geometry(model, receipt))
    arm = tree(parts["arm"])
    lip = tree(parts["lip"])
    ferrule = tree(parts["grip.socket"])
    whole = tree(np.concatenate(list(parts.values())))

    def height(surface, x, z, y, direction, feature):
        point = surface.ray_cast((x, y, z), (0, direction, 0))[0]
        if point is None:
            raise ValueError(f"{feature} missing at ({x}, {z}) mm. Restore the bearing surface.")
        return point.y

    # Probe away from the spindle. Both sides must actually meet the socket plane.
    x, y, z = socket
    for dx, dz in [(4.5, 0), (-4.5, 0), (0, 4.5), (0, -4.5)]:
        top = height(arm, x + dx, z + dz, y + 10, -1, "arm")
        bottom = height(ferrule, x + dx, z + dz, y - 10, 1, "grip.socket")
        if max(abs(top - y), abs(bottom - y), abs(top - bottom)) > 0.01:
            raise ValueError(f"grip.socket gap {bottom - top:.3f} mm. Seat both faces at {y} mm.")
    gaps = []
    for x in range(60, 66):
        low = height(arm, x, 0, 160, 1, "bridge")
        high = height(lip, x, 0, 240, -1, "lip")
        gaps.append(low - high)
    if min(gaps) < 8.99:
        raise ValueError(f"arm clearance {min(gaps):.2f} mm. Raise the bridge to clear the lip by 9 mm.")
    for x in (46, 70):
        if whole.ray_cast((x, BRIDGE + 8, -90), (0, 0, 1))[0] is not None:
            raise ValueError(f"Blocked crank window at {x} mm. Restore the punched opening.")
    if abs(height(whole, 0, 18, 240, -1, "feed") - 116) > 0.01:
        raise ValueError("Restore the open feed down to the insert at 116 mm.")
    return round(min(gaps), 3)
