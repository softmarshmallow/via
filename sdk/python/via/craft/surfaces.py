"""Inspect one exported Craft drawing for possible competing draw surfaces."""

from pathlib import Path

from . import changes
from .fit import geometry


def _grid(owner, triangles):
    """Convert placed millimetres to integer micrometres once, retaining orientation."""
    import numpy as np

    points = triangles * 1000
    rounded = np.rint(points)
    if not np.isfinite(rounded).all() or np.abs(rounded).max() >= 2**52:
        raise ValueError(f"{owner} exceeds the grid. Inspect in a nearer common frame.")
    grid = rounded.astype(np.int64)
    # Bound both products and their difference in each int64 cross product.
    if np.abs(grid[:, 1:] - grid[:, :1]).max() >= 2**31:
        raise ValueError(f"{owner} edge too long for the µm check. Subdivide the drawing.")

    def normals(faces):
        a, b, c = faces.transpose(1, 0, 2)
        return np.cross(b - a, c - a)

    lost = (normals(grid) * normals(points)).sum(axis=1) <= 0
    if lost.any():
        raise ValueError(
            f"{owner} triangle {lost.argmax()} lost area or orientation. Check the original resolution."
        )
    return grid


def report(review, folder, level="close", limit=5):
    """Count every pair. Retain one witness per selected owner pair in each direction."""
    import numpy as np

    if type(limit) is not int or limit < 0:
        raise ValueError("Give a nonnegative limit on owner pairs.")
    folder = Path(folder)
    receipt = changes.load(folder, level)
    model = (folder / f"{level}.glb").read_bytes()
    result = {
        "level": level,
        "sha256": receipt["sha256"],
        "max_step_um": 0,
        "scope": "Placed GLB on a rounded µm grid. Rounding may change parallelism. No clearance verdict.",
    }

    def faces():
        for name, triangles in geometry(model, receipt):
            grid = _grid(name, triangles)
            largest = np.float32(np.abs(triangles).max() / 1000)
            result["max_step_um"] = max(result["max_step_um"], float(np.spacing(largest)) * 1_000_000)
            for i, triangle in enumerate(grid):
                yield review.Face(name, str(i), triangle.tolist(), uncertainty_um=1)

    groups = {"same": {}, "opposed": {}}
    totals = {"same": 0, "opposed": 0}
    stats = review.Stats()
    for hit in review.overlaps(faces(), stats=stats):
        direction = "opposed" if hit.opposed else "same"
        totals[direction] += 1
        kept = groups[direction]
        owners = (hit.first[0], hit.second[0])
        if owners not in kept:
            if len(kept) >= limit:
                continue
            kept[owners] = {
                "owners": owners,
                "pairs": 0,
                "witness": {
                    "first": hit.first,
                    "second": hit.second,
                    "point_um": [str(c) for c in hit.patch_um[0]],
                    "area_mm2": str(hit.area_mm2),
                    "separation_um": str(hit.separation_um),
                    "reason": hit.reason,
                    "uncertainty_um": hit.uncertainty_um,
                },
            }
        kept[owners]["pairs"] += 1

    if not stats.faces:
        raise ValueError("Restore the required geometry.")
    for direction, count in totals.items():
        examples = list(groups[direction].values())
        result[direction] = {
            "pairs": count,
            "omitted_pairs": count - sum(group["pairs"] for group in examples),
            "groups": examples,
        }
    result.update(faces=stats.faces, candidates=stats.candidates)
    return result


def surface_report(folder, level="close", limit=5):
    """Review one verified static copy using the installed Via overlap library."""
    import via

    return report(via.library("review.surfaces"), folder, level, limit)
