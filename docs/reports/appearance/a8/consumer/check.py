"""Compare numeric tables and Blender shader readbacks with independent geometry."""
import json
import sys
from pathlib import Path

import numpy as np

feed, out = map(Path, sys.argv[1:])
grid, probes = [np.loadtxt(feed / name, delimiter=',', skiprows=1)
                for name in ('grid.csv', 'probes.csv')]
points = np.array(json.loads((out / 'queries.json').read_text()))
limits = np.array([.0015, .0015, .0015, .00001, .001, .000006, .0015, .0015, .0015])
assert len(grid) == 96000 and len(probes) == 56
result = {}


def distance(x, y):
    # Independently measure the minimum to the four finite edge segments.
    dx = np.maximum(0, abs(x) - 50)
    dy = np.maximum(0, abs(y) - 30)
    nearest = np.minimum(np.hypot(abs(x) - 50, dy), np.hypot(dx, abs(y) - 30))
    return np.where((abs(x) < 50) & (abs(y) < 30), -nearest, nearest)


def fraction(x):
    # Project the cover back onto the receiving face before testing a point.
    return 1 - sum(weight * ((lo <= x) & (x <= hi))
                   for lo, hi, weight in [(-20, 24, .25), (4, 48, .5), (28, 72, .25)])


def finish(stock, y, z, v, d, cutoff):
    r = np.hypot(y + 11 + .28*stock, z + 8 - .09*stock)
    dark = np.cos(np.pi*r/6)**6
    return np.stack([stock, y, z, v, d, .73 - .49*v*(d > cutoff),
                     .66-.42*dark, .31-.243*dark, .107-.086*dark], axis=-1)


def maxima(values):
    return np.abs(values).reshape(-1, 9).max(axis=0)


for p, cutoff in [(1, 3.71), (2, 3.36)]:
    w, h = 160*p, 120*p
    j, i = np.indices((h, w))
    x, y = (i+.5)/p-80, (j+.5)/p-60
    v, d = fraction(x), distance(x, y)
    a, b = np.full_like(x, 24.5), np.full_like(x, 27.5)
    reference = np.stack([np.full_like(x, p), i, j, x, y, a, b, x, y, v, d], axis=-1)
    csv = grid[grid[:, 0] == p].reshape(h, w, -1)
    known = probes[probes[:, 0] == p]
    rows, cols = known[:, 2].astype(int), known[:, 1].astype(int)
    assert len(known) == 28
    csv_error = max(abs(csv-reference).max(), abs(known-reference[rows, cols]).max())
    assert csv_error < 1e-11
    samples = np.split(np.load(out / f'{p}x.npy').astype(float), 2, axis=1)
    measured = np.split(np.load(out / f'{p}x-queries.npy').astype(float), 2)
    errors, direct = [], []
    for k, stock in enumerate([a, b]):
        expected = finish(stock, x, y, v, d, cutoff)
        errors.append(samples[k] - expected)
        direct.append(finish(*[csv[:, :, index] for index in [5+k, 7, 8, 9, 10]], cutoff) - expected)
    worst = maxima(np.array(errors))
    assert (worst < limits).all(), worst
    assert (maxima(np.array(direct)) < 1e-11).all()
    assert np.allclose(samples[0][:, :, 3:6], samples[1][:, :, 3:6], atol=1e-6)
    assert np.allclose(samples[1][:, :, 0]-samples[0][:, :, 0], 3, atol=.001)
    # A square touches the protected set when its nearest point is <= 3 mm away.
    nearest = distance(np.maximum(0, abs(x)-.5/p), np.maximum(0, abs(y)-.5/p))
    needed = nearest <= 3
    naive = samples[0][:, :, 4] > 3
    coated = samples[0][:, :, 5] < .72999
    assert not (needed & coated).any()
    assert (naive & (nearest < 3)).any()
    questions = []
    for n, (qx, qy) in enumerate(points):
        # Ties may resolve either way. Require a nearest cell and log the choice.
        for side, values in enumerate(measured):
            observation = values[n]
            ci, cj = np.floor((observation[1:3] + [80, 60])*p).astype(int)
            assert max(abs(x[cj, ci]-qx), abs(y[cj, ci]-qy)) <= .5/p+1e-8
            assert np.allclose(observation, samples[side][cj, ci], atol=1e-6, rtol=0)
        questions.append(dict(xy_mm=[qx, qy], exact_open=float(fraction(qx)),
                              exact_d_mm=float(distance(qx, qy)), read_open=observation[3],
                              read_d_mm=observation[4], roughness=observation[5]))
    assert questions[6]['exact_d_mm'] < 3 < questions[6]['read_d_mm'] < cutoff
    result[f'{p}x'] = dict(
        source_cells=h*w, shader_cells=2*h*w, paired_probes=len(known),
        csv_max_error=float(csv_error), numeric_finish_max_error=maxima(np.array(direct)).tolist(),
        shader_max_error=worst.tolist(),
        probe_shader_max_error=maxima(np.array(errors)[:, rows, cols]).tolist(),
        measured_gap_mm=float(samples[1][0, 0, 0]-samples[0][0, 0, 0]),
        cutoff_mm=cutoff, naive_cells_intruding=int((naive & (nearest < 3)).sum()),
        guarded_cells_intruding=int((coated & (nearest < 3)).sum()),
        extra_satin_mm2_vs_naive=float((naive & ~coated).sum()/p**2),
        extra_satin_mm2_vs_ideal=float((~coated).sum()/p**2 - (6000+320*3+np.pi*3**2)),
        same_physical_points=questions)
    print(p, worst, result[f'{p}x']['naive_cells_intruding'],
          result[f'{p}x']['extra_satin_mm2_vs_ideal'])
(out / 'measurements.json').write_text(json.dumps(result, indent=2) + '\n')
