"""Check the unchanged Blender studio's rendered wires with no producer inputs."""

import json
from pathlib import Path
import sys

import numpy as np


FIELDS = ("stock_x_mm", "stock_y_mm", "stock_z_mm", "open_fraction", "signed_mm",
          "roughness", "linear_r", "linear_g", "linear_b")
LIMITS = np.array([.0015, .0015, .0015, .000008, .001, .000006, .0015, .0015, .0015])


def geometry(x, y):
    # Three closed shadow intervals on the receiver, from the cover at 500 mm.
    opened = 1 - sum(w * ((lo <= x) & (x <= hi))
                     for lo, hi, w in [(28, 72, .25), (4, 48, .5), (-20, 24, .25)])
    # Project onto the closest horizontal and vertical segments of the panel.
    horizontal = np.hypot(x - np.clip(x, -50, 50), abs(y) - 30)
    vertical = np.hypot(abs(x) - 50, y - np.clip(y, -30, 30))
    distance = np.minimum(horizontal, vertical)
    return opened, np.where((abs(x) < 50) & (abs(y) < 30), -distance, distance)


def studio(x, y, cut, threshold):
    opened, distance = geometry(x, y)
    roughness = .73 - .49 * opened * (distance > threshold)
    radius = np.hypot(x + 11 + .28 * cut, y + 8 - .09 * cut)
    rings = np.cos(np.pi * radius / 6) ** 6
    return np.stack([np.full_like(x, cut), x, y, opened, distance, roughness,
                     .66 - .42 * rings, .31 - .243 * rings, .107 - .086 * rings], axis=-1)


def probes(out, density, cells, threshold):
    points = np.array(json.loads((out / "queries.json").read_text()))
    samples = np.load(out / f"{density}x-queries.npy").astype(float)
    assert points.shape == (12, 2) and samples.shape == (24, 9)
    samples = samples.reshape(2, len(points), 9)
    # Infer the selected cells from the actual Y and Z material coordinates.
    # At an exact tie a tool can pick the lower cell. Record each such case.
    ij = np.floor((samples[..., 1:3] + [80, 60]) * density).astype(int)
    centres = (ij + .5) / density - [80, 60]
    assert np.all(abs(centres - points) <= .5 / density + 1e-10)
    np.testing.assert_allclose(samples, cells[np.arange(2)[:, None], ij[..., 1], ij[..., 0]],
                               atol=1e-6, rtol=0)
    higher = np.floor((points + [80, 60]) * density)
    ties = [dict(face="AB"[k], xy_mm=points[i].tolist(), chosen_mm=centres[k, i].tolist())
            for k, i in np.argwhere(np.any(ij != higher, axis=2))]
    observed = {}
    for name, xy in [("corner", (52.11, 32.11)), ("cover_edge", (24, 42.125)),
                     ("margin", (53, 0)), ("beyond", (53.85, .18))]:
        i = points.tolist().index(list(xy))
        opened, distance = geometry(*xy)
        values = samples[:, i, 3:6]
        np.testing.assert_allclose(values[0], values[1], atol=1e-6, rtol=0)
        v, d, roughness = values[0]
        observed[name] = dict(xy_mm=xy, direct_mm=float(distance), direct_open=float(opened),
                              read_mm=d, read_open=v, roughness=roughness)
        if name in ("corner", "margin"):
            assert distance <= 3 < d <= threshold and abs(roughness - .73) <= .000006
        elif name == "cover_edge":
            assert opened == .25 and abs(v - .5) <= .000008
        else:
            assert (roughness < .72999) == (density == 2)
    return observed, ties


def audit(out, density, threshold):
    w, h = 160 * density, 120 * density
    raw = np.load(out / f"{density}x.npy").astype(float)
    assert raw.shape == (h, 2*w, 9)
    cells = np.stack(np.split(raw, 2, axis=1))
    j, i = np.indices((h, w))
    x, y = (i + .5) / density - 80, (j + .5) / density - 60
    expected = np.stack([studio(x, y, cut, threshold) for cut in (24.5, 27.5)])
    worst = abs(cells - expected).max(axis=(0, 1, 2))
    assert np.all(worst <= LIMITS), dict(zip(FIELDS, worst))
    gap = cells[1, ..., 0] - cells[0, ..., 0]
    np.testing.assert_allclose(gap, 3, atol=.001, rtol=0)

    # Check the full footprint of each cell against the 3 mm rounded rectangle.
    half = .5 / density
    nearest = np.hypot(np.maximum(abs(x) - half - 50, 0), np.maximum(abs(y) - half - 30, 0))
    bare = cells[..., 4] > 3
    guarded = cells[..., 5] < .72999  # Actual roughness. Every path set has some open sky.
    np.testing.assert_array_equal(guarded, cells[..., 4] > threshold)
    np.testing.assert_array_equal(guarded[0], guarded[1])
    assert not (guarded & (nearest <= 3)).any()
    intrusions = np.count_nonzero(bare & (nearest < 3), axis=(1, 2))
    assert np.all(intrusions == {1: 4, 2: 20}[density])
    extra = np.count_nonzero(~guarded[0]) / density**2 - (100*60 + 320*3 + np.pi*3**2)
    observations, ties = probes(out, density, cells, threshold)
    return dict(samples_per_face=w*h, faces=2, max_error=dict(zip(FIELDS, worst)),
                gap_mm=[gap.min(), gap.max()], threshold_mm=threshold,
                bare_intrusions_per_face=int(intrusions[0]),
                guarded_intrusions_per_face=int(np.count_nonzero(guarded[0] & (nearest < 3))),
                extra_satin_mm2_per_face=extra, probes=observations, lower_cell_ties=ties)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    results = {f"{p}x": audit(folder, p, threshold) for p, threshold in [(1, 3.71), (2, 3.36)]}
    (folder / "measurements.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
