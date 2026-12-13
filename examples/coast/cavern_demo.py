"""Export the actual coast terrain cut and cave geometry, in Via metres, for review."""

import argparse
import json
import os
from math import ceil, cos, floor, radians, sin
from pathlib import Path

from cavern_routes import read_survey, world_point
from measure import Grid, glb, glb_meshes, npy


def terrain(build, manifest, survey):
    grid = Grid(build, manifest["frame"])
    corners = [world_point(survey, x, y) for x in (-17, 17) for y in (-5, 46)]
    i0 = max(0, floor((min(v[0] for v in corners) - grid.x0) / grid.r))
    i1 = min(grid.nx - 1, ceil((max(v[0] for v in corners) - grid.x0) / grid.r))
    j0 = max(0, floor((min(v[1] for v in corners) - grid.y0) / grid.r))
    j1 = min(grid.ny - 1, ceil((max(v[1] for v in corners) - grid.y0) / grid.r))
    vertices = [
        (grid.x0 + i * grid.r, grid.y0 + j * grid.r, grid.post("height", i, j))
        for j in range(j0, j1 + 1)
        for i in range(i0, i1 + 1)
    ]
    stride = i1 - i0 + 1
    triangles = []
    for j in range(j0, j1):
        for i in range(i0, i1):
            if not grid.is_cut(i, j):
                a = (j - j0) * stride + i - i0
                triangles.extend(
                    ((a, a + 1, a + stride + 1), (a, a + stride + 1, a + stride))
                )
    return vertices, triangles


def exchange(build, low_roof=False):
    manifest = json.loads((build / "manifest.json").read_text())
    survey = read_survey(build)
    paints = {}
    meshes = {"Coastal Terrain": terrain(build, manifest, survey)}
    for row in manifest["meshes"]:
        if row["collides"] and row["feature"] != "harbour_bridge":
            meshes[row["name"]] = glb(build / row["file"])
    # Use the packed source and the placed transform the stock reader sees.
    # Instance abscissae are millimetres; z and mesh vertices are metres.
    # Via locations are relative to the build path supplied to its CLI. Normalize
    # lexically before opening them, like Godot, even when /tmp is a symlink.
    location = manifest["locations"]["pack_root"]
    pack_root = (
        Path(os.path.abspath(build / location))
        if location is not None
        else Path(__file__).resolve().parents[2]
    )
    bindings = {"cavern_shell": "cavern_shell", "cavern_ramp_stone": "cavern_ramp"}
    table = manifest["instances"]
    names = (build / table["names"]).read_text().splitlines()
    columns = {
        key: npy(build / table[key])[1] for key in ("x", "y", "z", "face", "scale")
    }
    for index, name in enumerate(names):
        if name not in bindings:
            continue
        asset = manifest["assets"][bindings[name]]
        path = pack_root / asset["files"][0]["path"]
        east = columns["x"][index] / 1000
        north = columns["y"][index] / 1000
        z = columns["z"][index]
        scale = columns["scale"][index]
        angle = radians(columns["face"][index] / 1000)
        c, s = cos(angle) * scale, sin(angle) * scale
        for part, vertices, faces, rgba, colors in glb_meshes(path):
            paints[part] = {"albedo": rgba, "colors": colors}
            meshes[part] = (
                [
                    (east + c * x + s * y, north - s * x + c * y, z + scale * h)
                    for x, y, h in vertices
                ],
                faces,
            )
    if low_roof:
        points = [
            world_point(survey, x, y, 1.30)
            for x, y in [(-3, 3), (3, 3), (3, 5), (-3, 5)]
        ]
        meshes["Headroom negative control"] = (points, [(0, 1, 2), (0, 2, 3)])
    return {
        "frame": "east_north_up",
        "survey": survey,
        "meshes": {
            name: {
                "vertices": [[round(n, 6) for n in p] for p in vertices],
                "triangles": faces,
                **paints.get(name, {}),
            }
            for name, (vertices, faces) in meshes.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--low-roof",
        action="store_true",
        help="insert a 1.30 m headroom obstruction for QA",
    )
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(exchange(args.build, args.low_roof), separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
