"""Check the changes advertised in the gallery using only the compiled records."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np


def require(condition, detail):
    if not condition:
        raise SystemExit(detail)


def positions(build):
    directory = build / "instances"
    names = (directory / "names.txt").read_text(encoding="utf-8").splitlines()
    xyz = [np.load(directory / f"{k}.npy") for k in "xyz"]
    return dict(zip(names, zip(*xyz, strict=True), strict=True))


def highwater(folder):
    counts = []
    for name, target in (("base", 0), ("flood", 6)):
        build = folder / name
        height, water = (np.load(build / f"fields/{field}.npy") for field in ("height", "water"))
        if not counts:
            base = height
        np.testing.assert_array_equal(height, base)
        np.testing.assert_array_equal(water, np.maximum(height, target))
        counts.append((int((water > height).sum()), len(positions(build))))
    require(counts[1][0] > counts[0][0] and counts[1][1] < counts[0][1], "Check the flood extent and cover")
    print("Highwater (wet posts, instances)", counts)


def sunspire(folder):
    before, after = (positions(folder / name) for name in ("base", "wide"))
    for count, points in ((4, before), (6, after)):
        bays = sorted(int(x) for key, (x, y, z) in points.items() if key.startswith("bays#"))
        require(
            bays == list(range(-5000 - 10000 * count, -10000, 10000)), "Check the bridge span and spacing"
        )
    port = {key for key in before if key.startswith("harbour.")}
    require(len(port) == 25, "Check the harbour kit")
    for key in port:
        x, y, _ = before[key]
        require(after[key][:2] == (x - 20000, y), f"{key} did not follow the quay")
    church = next(key for key in before if key.startswith("church_"))
    require(before[church] == after[church], "The east island moved")
    print("Sunspire: 4 to 6 bays, 25 port items moved west")


def city(folder):
    build = folder / "city"
    features = json.loads((build / "features.json").read_text(encoding="utf-8"))["features"]
    regions = sum(r["kind"] == "city_block" for r in features)
    require(regions == 180, "Expected 180 planar regions including the expressway")
    instances = positions(build)
    counts = Counter(name.rsplit(".", 1)[-1].rsplit("_", 1)[0] for name in instances)
    require(counts["junction"] == 198 and counts["road"] + counts["stop"] == 367, "Unexpected street grid")
    require(counts["beacon"] == 1 and counts["bridge"] == 1, "Check the landmark and bridge")
    require(counts["rescue"] == 12 and counts["parasols"] == 65, "Check the beach kit")
    for key, (_, _, z) in instances.items():
        if key.startswith("segment_") or key.startswith("junction_"):
            require(z == 0, f"Unexpected street elevation at {key}")
        elif key.startswith(("rescue_", "parasols_")):
            require(z > -4, f"Unexpected submerged placement at {key}")
        elif key.startswith(("bridge_", "ink_", "coupe_", "sedan_", "van_", "silver_", "taxi_")):
            require(z == 18, f"Unexpected deck elevation at {key}")
    print("Breakwater", len(instances), "instances,", regions, "regions")
    return instances


def downtown(east, west):
    def landmark(items):
        return next(tuple(xyz) for key, xyz in items.items() if key.startswith("beacon_"))

    require(landmark(east) == (264000, 462000, 0), "Expected default downtown at column 2")
    require(landmark(west) == (-396000, 462000, 0), "Expected west downtown at column -3")
    for key, xyz in east.items():
        if key.startswith(("segment_", "junction_")):
            require(west.get(key) == xyz, f"Street moved with downtown at {key}")
    print("Breakwater: downtown moved 660 metres, streets stayed in place")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("valley", type=Path)
    parser.add_argument("port", type=Path)
    parser.add_argument("city", type=Path)
    parser.add_argument("--west", type=Path, help="Alternate city built with --downtown -3")
    args = parser.parse_args()
    highwater(args.valley)
    sunspire(args.port)
    primary = city(args.city)
    if args.west:
        downtown(primary, city(args.west))


if __name__ == "__main__":
    main()
