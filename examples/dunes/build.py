"""Build and measure four Via worlds from one survey and three controlled edits."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from lib.land.dunes import DuneField

LOW = {"seed": 23, "supply": 0.18, "wind_to_deg": 90, "brink_offset_ratio": 1.8}
RECIPES = {
    "low": LOW,
    "sharp": dict(LOW, brink_offset_ratio=0.0),
    "high": dict(LOW, supply=0.65),
    "turned": dict(LOW, wind_to_deg=0),
}
N = 513
STEP = 0.5


def components(mask):
    """Four-neighbour islands. Crosswind runs along rows of the input mask."""
    remaining = set(np.flatnonzero(mask).tolist())
    sizes, spans = [], []
    while remaining:
        stack = [remaining.pop()]
        south, north, size = N, -1, 0
        while stack:
            i = stack.pop()
            y, x = divmod(i, N)
            south, north = min(south, y), max(north, y)
            size += 1
            for j in (i - N, i + N, i - 1 if x else i, i + 1 if x < N - 1 else i):
                if j in remaining:
                    remaining.remove(j)
                    stack.append(j)
        sizes.append(size)
        spans.append((north - south) * STEP)
    return {
        "islands": len(sizes),
        "longest_crosswind_span_m": max(spans),
        "largest_island_share": max(sizes) / sum(sizes),
    }


def validate_paint(out, sand):
    chunks = json.loads((out / "manifest.json").read_text())["chunks"]
    for chunk in chunks:
        layer = chunk["weights"]["ground"]
        weights = np.load(out / layer["file"])
        np.testing.assert_array_equal(weights.sum(axis=0), 255)
        x0, y0, x1, y1 = chunk["posts"]
        t = np.clip(sand[y0 : y1 + 1, x0 : x1 + 1] / 0.06, 0, 1)
        expected = 255 * t * t * (3 - 2 * t)
        materials = layer["materials"]
        actual = (
            weights[materials.index("sand")]
            if "sand" in materials
            else np.zeros_like(t)
        )
        np.testing.assert_allclose(actual, expected, atol=1, rtol=0)
    return len(chunks)


def validate_query(run, world, height, sand):
    peak = np.unravel_index(sand.argmax(), sand.shape)
    points = [(0, 0), (512, 512), (18, 79), (79, 18), peak]
    points.extend((y, x) for y in range(16, N, 32) for x in range(16, N, 32))
    rows, cols = np.array(points).T
    query, report = world.parent / "points.json", world.parent / "surfaces.json"
    query.write_text(
        json.dumps({"x": (cols * 500).tolist(), "y": (rows * 500).tolist()})
    )
    run("query", world, "surfaces_at", "--in", query, "--out", report)
    result = json.loads(report.read_text())
    if result["point"] != list(range(len(points))) or result["surface"] != [
        "height"
    ] * len(points):
        raise ValueError("Expected one terrain surface at every probe")
    np.testing.assert_allclose(result["z"], height[rows, cols], atol=1e-6, rtol=0)
    return len(points)


def validate_midpoints(run, world, height):
    # The CLI evaluates the world in memory. Compare that independent query to
    # bilinear heights and derivatives calculated from the delivered terrain.
    rows, cols = np.mgrid[16 : N - 1 : 32, 16 : N - 1 : 32].reshape(2, -1)
    query, report = world.parent / "midpoints.json", world.parent / "samples.json"
    query.write_text(
        json.dumps(
            {
                "surface": "height",
                "x": (cols * 500 + 250).tolist(),
                "y": (rows * 500 + 250).tolist(),
            }
        )
    )
    run("query", world, "sample", "--in", query, "--out", report)
    result = json.loads(report.read_text())
    np.testing.assert_array_equal(result["inside"], np.ones(rows.size, dtype=bool))
    sw, se, nw, ne = (
        height[rows + dy, cols + dx].astype(np.float64)
        for dy in (0, 1)
        for dx in (0, 1)
    )
    expected = {
        "z": (sw + se + nw + ne) / 4,
        "gx": ((se - sw) + (ne - nw)) / (2 * STEP),
        "gy": ((nw - sw) + (ne - se)) / (2 * STEP),
    }
    for key, values in expected.items():
        np.testing.assert_allclose(result[key], values, atol=1e-6, rtol=0)
    return rows.size


def surface_grades(height):
    """Compiled relief, including the survey. Gradients are elevation over run."""
    z = height.astype(np.float64)
    gy, gx = np.gradient(z, STEP)
    posts = np.degrees(np.arctan(np.hypot(gx, gy)))
    dx, dy = np.diff(z, axis=1) / STEP, np.diff(z, axis=0) / STEP
    # SW-SE-NE and SW-NE-NW, as in the review mesh.
    triangles = np.degrees(
        np.arctan(
            np.stack((np.hypot(dx[:-1], dy[:, 1:]), np.hypot(dx[1:], dy[:, :-1])))
        )
    )
    # A bilinear patch's steepest gradient is at one of the four corners.
    corners = np.degrees(
        np.arctan(
            np.hypot(
                np.maximum(abs(dx[:-1]), abs(dx[1:])),
                np.maximum(abs(dy[:, :-1]), abs(dy[:, 1:])),
            )
        )
    )
    return {
        "post_max_deg": float(posts.max()),
        "posts_over_35": int((posts > 35).sum()),
        "triangle_max_deg": float(triangles.max()),
        "triangles_over_35": int((triangles > 35).sum()),
        "bilinear_max_deg": float(corners.max()),
        "bilinear_cells_over_35": int((corners > 35).sum()),
    }


def cover(values):
    """Zero is exact. The transition to the sand pigment ends at 6 cm."""
    return {
        "samples": values.size,
        "bare": int((values == 0).sum()),
        "thin_0_to_6cm": int(((values > 0) & (values < 0.06)).sum()),
        "at_least_6cm": int((values >= 0.06).sum()),
    }


def foreground(sand):
    # Locked camera in plan. Count posts in the first 20 m of forward depth,
    # using the horizontal half-angle for a 36 mm sensor and a 45 mm lens.
    eye = np.array([80, 190])
    aim = np.array([19, 111])
    ux, uy = (aim - eye) / np.linalg.norm(aim - eye)
    y, x = np.indices(sand.shape) * STEP
    x, y = x - eye[0], y - eye[1]
    depth = ux * x + uy * y
    lateral = abs(uy * x - ux * y)
    wedge = (depth > 0) & (depth <= 20) & (lateral <= depth * 18 / 45)
    # Sample the centreline at every half metre by native bilinear interpolation.
    offsets = np.arange(STEP, 20 + STEP, STEP)
    x, y = (eye[:, None] + np.outer([ux, uy], offsets)) / STEP
    i, j = x.astype(int), y.astype(int)
    u, v = x - i, y - j
    line = (1 - v) * ((1 - u) * sand[j, i] + u * sand[j, i + 1]) + v * (
        (1 - u) * sand[j + 1, i] + u * sand[j + 1, i + 1]
    )
    return {
        "foot_m": float(sand[380, 160]),
        "at_58_5_162_5_m": float(sand[325, 117]),
        "wedge_20m": cover(sand[wedge]),
        "centreline_20m": cover(line),
        "centreline_peak_m": float(line.max()),
        "centreline_mean_m": float(line.mean()),
    }


def transect(height, sand, wind):
    """Sample the delivered surface downwind through the same rounded site centre."""
    offsets = np.arange(-24, 37)
    east = 116 + offsets * (wind == 90)
    north = 139 + offsets * (wind == 0)
    posts = ((north / STEP).astype(int), (east / STEP).astype(int))
    z = height[posts].astype(np.float64)
    # At each metre, measure rise over the four metres centred on that post.
    angles = np.degrees(np.arctan((z[4:] - z[:-4]) / 4))
    crest = int(z.argmax())
    if not 2 <= crest < len(z) - 2:
        raise ValueError("Transect does not bracket the crest")
    steep = np.flatnonzero((offsets[2:-2] > offsets[crest]) & (angles < -20))
    if not steep.size:
        raise ValueError("Transect did not reach a steep lee face")
    first = int(steep[0]) + 2
    return {
        "origin_east_m": 116,
        "origin_north_m": 139,
        "wind_to_deg": wind,
        "downwind_m": offsets.tolist(),
        "height_m": z.tolist(),
        "centred_4m_grade_deg": [None, None, *angles.tolist(), None, None],
        "crest_offset_m": int(offsets[crest]),
        "crest_height_m": float(z[crest]),
        "crest_sand_m": float(sand[posts][crest]),
        "first_below_minus_20_deg_offset_m": int(offsets[first]),
        "crest_to_steep_m": first - crest,
    }


def build(root, name, recipe):
    out = root / name
    world = root / "source" / name / "world.toml"
    world.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "plain.toml", world)
    field = DuneField(**recipe)
    raster = np.asarray(
        field.grid(east_m=0, north_m=0, step_m=STEP, cols=N, rows=N), dtype="<f4"
    )
    if raster.shape != (N, N) or not np.isfinite(raster).all() or raster.min() < 0:
        raise ValueError("Expected a full grid of finite, nonnegative sand depths")
    np.save(world.parent / "sand.npy", raster)

    def run(*args):
        subprocess.run([os.environ.get("VIA", "via"), *args], check=True)

    run("build", world, "--out", out)
    run("check", out)
    gravel, sand, height = (
        np.load(out / "fields" / f"{k}.npy") for k in ("gravel", "sand", "height")
    )
    np.testing.assert_array_equal(sand, raster)
    np.testing.assert_array_equal(height, gravel + sand)
    probes = validate_query(run, world, height, sand)
    # Rotate only the analysis frame so increasing column always means downwind.
    aligned = sand if recipe["wind_to_deg"] == 90 else sand.T
    slope = np.diff(aligned, axis=1) / STEP
    # The lee profile alone does not bound steepness on a curved flank.
    gy, gx = np.gradient(sand.astype(np.float64), STEP)
    angles = np.degrees(np.arctan(np.hypot(gx, gy)))
    return dict(
        recipe=recipe,
        transect=transect(height, sand, recipe["wind_to_deg"]),
        compiled_grades=surface_grades(height),
        cover_posts=cover(sand),
        foreground=foreground(sand),
        sand_slope_max_deg=float(angles.max()),
        sand_slope_p999_deg=float(np.quantile(angles, 0.999)),
        posts_over_35_deg=float((angles > 35).mean()),
        gravel_sha256=hashlib.sha256(gravel.tobytes()).hexdigest(),
        native_query_points=probes,
        native_midpoint_samples=validate_midpoints(run, world, height),
        painted_chunks=validate_paint(out, sand),
        peak_m=float(sand.max()),
        mean_thickness_m=float(sand.mean(dtype=np.float64)),
        coverage_above_5cm=float((sand > 0.05).mean()),
        coverage_above_50cm=float((sand > 0.5).mean()),
        downwind_rise_p999=float(np.quantile(slope, 0.999)),
        downwind_drop_p999=float(-np.quantile(slope, 0.001)),
        **components(aligned > 0.5),
    )


def check_fixture(name, metrics):
    # Bounds on these four delivered fixtures, including bed variation.
    grades = metrics["compiled_grades"]
    if any(
        grades[k]
        for k in ("posts_over_35", "triangles_over_35", "bilinear_cells_over_35")
    ):
        raise ValueError(f"{name}: compiled terrain exceeds 35 degrees")
    # Retain substantial exposed gravel and partial paint in the locked view.
    # Check the wider site too, so a small patch at the camera cannot pass.
    for label, counts in (
        ("site", metrics["cover_posts"]),
        ("foreground", metrics["foreground"]["wedge_20m"]),
    ):
        for kind in ("bare", "thin_0_to_6cm"):
            if not 0.05 <= counts[kind] / counts["samples"] <= 0.90:
                raise ValueError(f"{name}: expected 5–90% {kind} posts in {label}")


def main(root):
    results = {}
    for name, recipe in RECIPES.items():
        results[name] = build(root, name, recipe)
        print(name, results[name], flush=True)
    if len({m["gravel_sha256"] for m in results.values()}) != 1:
        raise ValueError("Gravel changed between worlds")
    for name, metrics in results.items():
        check_fixture(name, metrics)
    low, high, turned = (results[k] for k in ("low", "high", "turned"))
    # Fixture regression for two profiles of one dune, independent of field data.
    wide, sharp = (results[k]["transect"] for k in ("low", "sharp"))
    if abs(wide["crest_sand_m"] - sharp["crest_sand_m"]) > 0.25:
        raise ValueError("Shoulder edit changed the sampled peak thickness")
    if wide["crest_to_steep_m"] < sharp["crest_to_steep_m"] + 4:
        raise ValueError("Expected a distinctly longer shoulder at low supply")
    if high["coverage_above_50cm"] <= 1.6 * low["coverage_above_50cm"]:
        raise ValueError("High supply failed to expand cover")
    if (
        high["longest_crosswind_span_m"] < 190
        or max(m["longest_crosswind_span_m"] for m in (low, turned)) > 90
    ):
        raise ValueError(
            "Expected short isolated dunes and a connected transverse ridge"
        )
    if any(
        m["downwind_drop_p999"] < 2 * m["downwind_rise_p999"] for m in results.values()
    ):
        raise ValueError("Expected the steeper face downwind")
    (root / "measurements.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
