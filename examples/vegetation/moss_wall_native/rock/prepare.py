"""Bake a detached Via stone for the native moss review. Requires NumPy."""

import argparse
from pathlib import Path

import numpy as np

from clasts import draw, stone
from engines.gltf.export import Gltf


def refine(points, faces):
    """Split shared edges once and weather the new shoulders without opening seams."""
    a, b, c = faces.T
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
    edges, inverse = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True)
    ab, bc, ca = (inverse + len(points)).reshape(3, -1)
    points = np.vstack((points, points[edges].mean(axis=1)))
    faces = np.array([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]).reshape(4, 3, -1)
    faces = faces.transpose(0, 2, 1).reshape(-1, 3)
    centers = points[faces].mean(axis=1)
    sums = np.zeros_like(points)
    for corner in faces.T:
        np.add.at(sums, corner, centers)
    average = sums / np.bincount(faces.ravel())[:, None]
    return points + 0.47 * (average - points), faces


def noise(points, pitch, seed, name):
    """Smooth seeded noise in stone space, shared across all faces."""
    grid = points / pitch
    cells = np.floor(grid).astype(int)
    t = grid - cells
    u, v, w = (t * t * (3 - 2 * t)).T
    rng = np.random.default_rng(draw(seed, name))
    field = rng.uniform(-1, 1, size=np.ptp(cells, axis=0) + 2)
    x, y, z = (cells - cells.min(axis=0)).T

    def plane(k):
        return ((1 - v) * ((1 - u) * field[x, y, k] + u * field[x + 1, y, k])
                + v * ((1 - u) * field[x, y + 1, k] + u * field[x + 1, y + 1, k]))

    return (1 - w) * plane(z) + w * plane(z + 1)


def normals(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    result = np.zeros_like(points)
    for corner in faces.T:
        np.add.at(result, corner, cross)
    return result / np.linalg.norm(result, axis=1)[:, None]


def bake(seed, path):
    source = stone("boulder", 1, dip_permille=120, breaks_permille=(350, 730))
    points = np.array(source.vertices_mm)[:, [0, 2, 1]] * [0.00125, 0.0012, -0.00125]
    points[:, 1] -= 0.096
    faces = np.array([face.indices for face in source.faces])
    for _ in range(4):
        points, faces = refine(points, faces)

    # Weather the whole solid before sampling its growing conditions.
    for axis in range(3):
        points[:, axis] += sum(
            amplitude * noise(points, pitch, 1, f"erosion/{axis}/{pitch}")
            for pitch, amplitude in ((0.17, 0.028), (0.065, 0.011), (0.028, 0.0035))
        )
    normal = normals(points, faces)
    x, y, z = points.T

    # Moist crown, a cascading tongue on the front and a smaller flanking colony.
    def lobe(cx, cy, cz, rx, ry, rz):
        return 1 - ((x - cx) / rx)**2 - ((y - cy) / ry)**2 - ((z - cz) / rz)**2

    habitat = np.maximum.reduce((
        lobe(-0.29, 0.71, 0.08, 0.51, 0.29, 0.51),
        lobe(-0.18, 0.54, 0.45, 0.25, 0.37, 0.22),
        lobe(0.16, 0.60, 0.30, 0.24, 0.18, 0.28),
        lobe(0.39, 0.36, 0.30, 0.18, 0.13, 0.19),
    ))
    # A dry rib cuts back into the mat from the exposed lower face.
    rib = lobe(-0.325, 0.56 + 0.56 * (x + 0.20), 0.45, 0.250, 0.059, 0.18) + 0.7 * normal[:, 2] - 0.38
    habitat = np.minimum(habitat, 0.02 - 0.60 * rib + 0.52 * noise(points, 0.064, seed, "rib"))
    habitat = np.minimum(habitat, -0.54 * lobe(-0.36, 0.39, 0.44, 0.104, 0.185, 0.22))
    damp = noise(points, 0.108, seed, "moisture")
    branching = noise(points, 0.049, seed, "branches")
    tips = noise(points, 0.023, seed, "tips")
    score = habitat + 0.20 * normal[:, 1] + 0.64 * damp + 0.44 * branching + 0.32 * tips
    coverage = np.clip(0.5 + score * 0.88, 0, 1)
    density = np.clip(0.42 + 0.17 * coverage + 0.19 * damp + 0.31 * branching + 0.23 * tips, 0, 1)
    if not np.isfinite(normal).all() or not np.isfinite(coverage + density).all():
        raise ValueError("Invalid stone normal or field")

    # TEXCOORD_0 transports the two scalar fields. The shader projects the
    # paired scan independently in stone space, at its physical tile scale.
    output = Gltf()
    fields = np.column_stack((coverage, density)).astype("<f4")
    attributes = {
        "POSITION": output.vec3(points.ravel(), with_bounds=True),
        "NORMAL": output.vec3(normal.ravel()),
        "TEXCOORD_0": output.accessor(output.view(fields.tobytes(), 34962), 5126, len(points), "VEC2"),
    }
    primitive = {
        "attributes": attributes,
        "indices": output.indices(faces.ravel(), len(points)),
        "material": output.material("Fieldstone", (0.18, 0.16, 0.14)),
    }
    output.node("Boulder", mesh=output.mesh("Boulder", [primitive]))
    output.write(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=41)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("receiver.glb"))
    args = parser.parse_args()
    bake(args.seed, args.out)
