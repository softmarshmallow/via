"""Measure delivered sections of these uncut example worlds (spec/surfaces.md 2.8)."""

import csv
import json
from pathlib import Path
import sys

import numpy as np


if not __debug__:
    raise RuntimeError("Run these checks with Python assertions enabled.")


def read(folder):
    def document(name):
        return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))

    frame = document("manifest")["frame"]
    assert frame["extent"][:2] == [0, 0] and frame["chunk"] == 64
    assert not np.any(np.load(folder / "fields/height.cut.npy"))
    features = {f["name"]: f for f in document("features")["features"]}
    return features, np.load(folder / "fields/height.npy").astype(float), frame["resolution"]


def sample(h, r, points):
    x, y = np.round(points, 3).T / r
    assert x.min() >= 0 and y.min() >= 0 and x.max() < h.shape[1] - 1 and y.max() < h.shape[0] - 1
    i, j = x.astype(int), y.astype(int)
    u, v = x - i, y - j
    return ((1 - np.maximum(u, v)) * h[j, i] + np.maximum(u - v, 0) * h[j, i + 1]
            + np.maximum(v - u, 0) * h[j + 1, i] + np.minimum(u, v) * h[j + 1, i + 1])


def route(feature, stations, fraction):
    # A negative fraction measures back from the last vertex.
    points = np.array(feature["points"])[:, :2]
    if fraction < 0:
        points = points[::-1]
    length = np.r_[0, np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]
    s = stations + max(0, fraction) * length[-1]
    assert s.min() >= 0 and s.max() <= length[-1]

    def at(t):
        return np.column_stack([np.interp(t, length, axis) for axis in points.T])

    normal = (at(s + 0.5) - at(s - 0.5))[:, ::-1] * [-1, 1]
    return at(s), normal / np.linalg.norm(normal, axis=1)[:, None]


def compare(root, world, bounds, start="before", end="after"):
    base, edit = (root / stage / world for stage in (start, end))
    old, a, r = read(base)
    features, b, step = read(edit)
    assert step == r and a.shape == b.shape
    y, x = np.indices(a.shape) * r
    left, bottom, right, top = bounds
    inside = (x > left) & (x < right) & (y > bottom) & (y < top)
    changed = a != b
    assert changed.any() and not changed[~inside].any(), world
    manifests = [json.loads((d / "manifest.json").read_text(encoding="utf-8")) for d in (base, edit)]
    chunks = [c["at"] for c, other in zip(*(m["chunks"] for m in manifests), strict=True)
              if c["digest"] != other["digest"]]
    for path in (base / "instances").glob("*"):
        assert path.read_bytes() == (edit / "instances" / path.name).read_bytes(), path
    for name in ("clear", "clearing", "moisture#wet"):
        path = Path("fields") / f"{name}.npy"
        if (base / path).exists():
            assert (base / path).read_bytes() == (edit / path).read_bytes(), name
    if (base / "fields/water.npy").exists():
        # The dry water field follows the ground. Compare actual water depth.
        depth = [np.maximum(0, np.load(d / "fields/water.npy") - h) for d, h in ((base, a), (edit, b))]
        assert np.array_equal(*depth)
    print(world, end, "changed posts", changed.sum(), "outside", changed[~inside].sum(),
          "on chunk lines", (changed & ((x % 64 == 0) | (y % 64 == 0))).sum(),
          "peak m", round(abs(a - b).max(), 4), "chunk digests", len(chunks))
    if world == "grading":
        assert chunks == [[0, 0], [1, 0]]
        assert changed[:, int(64 / r)].sum() == 35
        assert np.array_equal(a[y >= 54], b[y >= 54])  # service shoulders and steep scarp
        for h, grade in ((a, 0.025), (b, 0.01)):
            seam = h[(y == 40) & (abs(x - 64) <= 1)]
            assert np.allclose(np.diff(seam) / r, grade, atol=0.00001)
            shoulder = (x == 80) & (abs(y - 40) <= 3)
            assert np.allclose(h[shoulder], 10.8 - 0.02 * abs(y[shoulder] - 40), atol=0.001)
        assert abs(b[int(40 / r), int(64 / r)] - 10.64) < 0.001
        assert abs(b[int(40 / r), int(40 / r)] - 10.48) < 0.001
        assert np.min(np.diff(b[(y == 40) & (x >= 40) & (x <= 96)])) >= 0
    elif world == "example":
        assert np.all(b >= a)
    elif world == "townland":
        meets = json.loads((edit / "meets.json").read_text(encoding="utf-8"))["meets"]
        ends = {m["a"] for m in meets if m["b"] == "market" and m["gap"] == 0}
        assert ends == {"east_road.start", "high_street.end", "quay_road.start"}
    return old, features, a, b, r


def review(root, towns):
    with (root / "sections.csv").open("w", newline="", encoding="utf-8") as output:
        rows = csv.writer(output)
        rows.writerow(["world", "route", "station_m", "offset_m", "x_m", "y_m", "before_m", "after_m"])

        def section(world, pair, name, fraction, limit):
            old, features, a, b, r = pair
            if world == "grading":
                stations = np.arange(32, 97)
                line = np.column_stack([stations, np.full_like(stations, 40)])
                normal, half, outer = np.array([0, 1]), 2, 3
            else:
                stations = np.arange(-25 if fraction > 0 else 0, 31)
                line, normal = route(features[name], stations, fraction)
                previous, _ = route(old[name], stations, fraction)
                assert np.array_equal(line, previous), name
                attrs = features[name]["attrs"]
                half = attrs["width"] / 2
                outer = half + attrs.get("footway", 0)
            for offset in sorted({-outer, -half, 0, half, outer}):
                pts = line + offset * normal
                before, after = (sample(field, r, pts) for field in (a, b))
                for s, (x, y), u, v in zip(stations, pts, before, after):
                    rows.writerow([world, name, s, offset, round(x, 3), round(y, 3), round(u, 6), round(v, 6)])
                if offset == 0:
                    peaks = [abs(np.diff(z)).max() for z in (before, after)]
                    print(name, "peak rise or fall per metre", *(round(g, 4) for g in peaks))
                    assert peaks[1] <= limit, name
                    if world == "example" and name == "lane_west":
                        deck = features["footbridge"]["attrs"]["deck_z"]
                        assert before[7] < deck - 0.4 and max(abs(after[:13] - deck)) < 0.03
                    if world == "grading":
                        assert abs(np.diff(after, n=2)).max() < 0.02
            return line[stations == 0]

        section("grading", compare(root, "grading", (26, 26, 80, 54)), "court_to_road", 0, 0.04)
        if not towns:
            return
        ford, _, _ = read(root / "before/ford")
        assert ford["ford"]["kind"] == "ford" and ford["lane_west"]["points"][-1] == ford["ford"]["at"]
        village = compare(root, "example", (133, 109, 153, 119))
        section("example", village, "lane_west", -1, 0.101)
        section("example", village, "lane_east", 0, 0.101)
        bank, moved, _, h, r = compare(root, "example", (124, 110, 143, 120), "bank", "moved")
        line, _ = route(moved["lane_west"], np.arange(31), -1)
        assert np.linalg.norm(line[0] - village[1]["lane_west"]["points"][-1][:2]) > 9
        assert np.array_equal(line, route(bank["lane_west"], np.arange(31), -1)[0])
        delivered = sample(h, r, line)
        assert abs(delivered[0] - moved["footbridge"]["attrs"]["deck_z"]) < 0.001
        assert max(abs(np.diff(delivered))) <= 0.101
        quay = compare(root, "quay", (96, 88, 118, 112))
        # Surveyed fractions of the two delivered polylines. Reject a stale crossing.
        p = section("quay", quay, "high_street", 0.70023294, 0.21)
        q = section("quay", quay, "streets#s0", 0.39640474, 0.06)
        assert np.linalg.norm(p - q) < 0.001
        market = compare(root, "townland", (266, 223, 295, 268))
        for name in ("east_road", "high_street", "quay_road"):
            section("townland", market, name, -1 if name == "high_street" else 0, 0.17)
        old, features, a, b, r = market
        neighbor = "old_streets#s1"
        assert old[neighbor] == features[neighbor], neighbor
        street = features[neighbor]
        segments = np.diff(np.array(street["points"])[:, :2], axis=0)
        length = np.linalg.norm(segments, axis=1).cumsum()[-1]
        stations = np.linspace(0, length, int(np.ceil(length * 2)) + 1)
        line, normal = route(street, stations, 0)
        half = street["attrs"]["width"] / 2
        edge = half + street["attrs"]["footway"]
        for offset in (-edge, -half, 0, half, edge):
            points = line + offset * normal
            assert np.array_equal(sample(a, r, points), sample(b, r, points)), (neighbor, offset)


if __name__ == "__main__":
    review(Path(sys.argv[1]), "--towns" in sys.argv)
