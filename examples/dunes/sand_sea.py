"""Build a guided crest with lower seeded ridges and a barchanoid floor."""

import itertools
import json
import os
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from lib.land.dune_ridge import DuneRidge, grade_limited
from lib.land.dunes import DuneField

STEP = 1.5
GRID = {"east_m": 0, "north_m": 0, "step_m": STEP, "cols": 1537, "rows": 1537}
# The swell peaks ahead of some turns and lags others.
SPINE = DuneRidge(
    path=(
        (0, 1260),
        (315, 1377),
        (585, 1269),
        (975, 1458),
        (1380, 1290),
        (1845, 1515),
        (2310, 1365),
    ),
    elevations=(
        (0, 62),
        (246, 88),
        (510, 57),
        (750, 87),
        (907.5, 79),
        (1170, 103),
        (1440, 76),
        (1785, 96),
        (2130, 63),
        (2340, 74),
    ),
    left_run=4.2,
    right_run=2.15,
)
# Seed, east, north, excursion, wavelength, mean height, swell.
TRAINS = (
    (11, 165, 120, 73, 930, 51, 19),
    (48, 2145, 90, 66, 855, 43, 17),
)


def secondary_ridges():
    # The near ridge falls away from a saddle overlooking the main dune.
    near = DuneRidge.meander(
        seed=29,
        east_m=883.5,
        north_m=243,
        amplitude_m=66,
        wavelength_m=660,
        right_run=2.05,
    )
    yield replace(
        near,
        elevations=(
            (-243, 23),
            (-30, 34),
            (0, 33),
            (145, 17),
            (462, 42),
            (798, 25),
            (1260, 52),
            (1650, 16),
            (2061, 37),
        ),
    )
    # A shorter lee spur, offset from the main turns.
    yield DuneRidge(
        path=((225, 1665), (615, 1536), (930, 1644), (1440, 1587), (1920, 1665)),
        elevations=(
            (225, 0),
            (525, 39),
            (720, 19),
            (915, 42),
            (1200, 5),
            (1410, 41),
            (1905, 0),
        ),
        right_run=2.25,
    )
    # Finite ridges expose shorter crescent dunes between the long trains.
    for seed, x, y, bend, length, start, peak, end in (
        (18, 555, 1170, 81, 950, -870, 67, 510),
        (34, 1830, 1425, 98, 1320, -610, 75, 960),
    ):
        segment = DuneRidge.meander(
            seed=seed,
            east_m=x,
            north_m=y,
            amplitude_m=bend,
            wavelength_m=length,
            right_run=2.05,
        )
        yield replace(segment, elevations=((start, 0), (0, peak), (end, 0)))
    for seed, x, y, bend, length, height, swell in TRAINS:
        yield DuneRidge.meander(
            seed=seed,
            east_m=x,
            north_m=y,
            amplitude_m=bend,
            wavelength_m=length,
            height_m=height,
            relief_m=swell,
            right_run=2.05,
        )


def compose(broad, fine):
    floor = 0.67 * broad + 0.48 * fine
    surface = np.asarray(SPINE.grid(**GRID, background=floor))
    for ridge in secondary_ridges():
        np.maximum(surface, ridge.grid(**GRID), out=surface)
    return np.asarray(grade_limited(surface, STEP, passes=120), dtype="<f4")


def terrain():
    broad = DuneField(seed=32, supply=0.82, spacing_m=310, brink_offset_ratio=0.4)
    fine = DuneField(
        seed=38, supply=0.78, spacing_m=154, wind_to_deg=135, brink_offset_ratio=0.3
    )
    return compose(np.asarray(broad.grid(**GRID)), np.asarray(fine.grid(**GRID)))


def run(*args):
    subprocess.run([os.environ.get("VIA", "via"), *args], check=True)


def check_crest(world, height):
    # Include all bends and inflections in addition to the 3 m survey.
    turns = [north for north, _ in SPINE.path]
    landmarks = set(turns[1:-1]) | {(a + b) / 2 for a, b in itertools.pairwise(turns)}
    stations = sorted(set(range(12, 2293, 3)) | landmarks)
    points = []
    targets = []
    for north in stations:
        east, target = SPINE.crest(north)
        targets.append(target)
        # Central difference of the public guide in plan. Rotate the
        # north-going tangent clockwise to point down the lee face.
        slope = (SPINE.crest(north + 0.01)[0] - SPINE.crest(north - 0.01)[0]) / 0.02
        dx = 12 / np.hypot(1, slope)
        points.extend(
            [
                (east - dx, north + dx * slope),
                (east, north),
                (east + dx, north - dx * slope),
            ]
        )
    x, y = np.rint(np.asarray(points).T * 1000).astype(int)
    query, report = world.parent / "points.json", world.parent / "surfaces.json"
    query.write_text(json.dumps({"x": x.tolist(), "y": y.tolist()}))
    run("query", world, "surfaces_at", "--in", query, "--out", report)
    result = json.loads(report.read_text())
    if result["point"] != list(range(len(points))) or result["surface"] != [
        "height"
    ] * len(points):
        raise ValueError("Expected one surface at every crest probe")
    # Compare the queried source with the built, bilinearly sampled surface.
    i, u = np.divmod(x, round(STEP * 1000))
    j, v = np.divmod(y, round(STEP * 1000))
    u, v = u / (STEP * 1000), v / (STEP * 1000)
    expected = (
        (1 - u) * (1 - v) * height[j, i]
        + u * (1 - v) * height[j, i + 1]
        + (1 - u) * v * height[j + 1, i]
        + u * v * height[j + 1, i + 1]
    )
    np.testing.assert_allclose(result["z"], expected, atol=2e-5, rtol=0)
    west, peak, east = np.reshape(result["z"], (-1, 3)).T
    error = np.abs(peak - targets)
    if not (np.all(peak > west) and np.all(peak > east) and error.max() < 0.4):
        raise ValueError("The guided crest was lost after composing the sand")
    return {
        "stations": len(stations),
        "normal_offset_m": 12,
        "min_west_drop_m": float((peak - west).min()),
        "min_east_drop_m": float((peak - east).min()),
        "max_height_error_m": float(error.max()),
        "landmarks": [
            {
                "north_m": north,
                "east_m": SPINE.crest(north)[0],
                "target_m": targets[k],
                "west_m": west[k],
                "peak_m": peak[k],
                "east_flank_m": east[k],
            }
            for k, north in enumerate(stations)
            if north in landmarks
        ],
    }


def build(root, raster):
    world = root / "source" / "world.toml"
    world.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "sand_sea.toml", world)
    np.save(world.parent / "height.npy", raster)
    out = root / "native"
    run("build", world, "--out", out, "--store", root / "store")
    run("check", out)
    height = np.load(out / "fields" / "height.npy")
    np.testing.assert_array_equal(height, raster)
    probes = check_crest(world, height)
    # Each component reaches its maximum magnitude on an edge. All pairs
    # of horizontal and vertical edges meet at a bilinear patch corner.
    z = height.astype(np.float64)
    dx, dy = np.abs(np.diff(z, axis=1)), np.abs(np.diff(z, axis=0))
    grade = (
        np.hypot(np.maximum(dx[:-1], dx[1:]), np.maximum(dy[:, :-1], dy[:, 1:])) / STEP
    )
    steepest = float(np.degrees(np.arctan(grade.max())))
    if not steepest <= 35:
        raise ValueError(f"Maximum bilinear grade {steepest} exceeds 35 degrees")
    result = {
        "crest": probes,
        "max_bilinear_deg": steepest,
        "peak_m": float(height.max()),
    }
    (root / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    build(Path(sys.argv[1]), terrain())
