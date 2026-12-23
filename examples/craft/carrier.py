"""A short length of carrier grip. Only its top centre is required across copies."""

import argparse
from pathlib import Path
from struct import pack

from binary import glb


def grip(parent_mm, seat_mm, trim, missing):
    # Octagonal bar with open ends seated in the omitted bow. Y up, in metres.
    ring = [(0, 6), (4, 4), (6, 0), (4, -4), (0, -6), (-4, -4), (-6, 0), (-4, 4)]
    vertices = [(x, y, z) for x in (-44, 44) for y, z in ring]
    indices = []
    for i in range(8):
        j = (i + 1) % 8
        indices.extend([i, j + 8, j, i, i + 8, j + 8])
    points = pack("<48f", *(v / 1000 for p in vertices for v in p))
    triangles = bytes(indices)
    nodes = [
        {"translation": [0, parent_mm / 1000, 0], "children": [1]},
        {"translation": [0, seat_mm / 1000, 0], "mesh": 0},
    ]
    for name, keep, offset in [("grip", not missing, 0.006), ("trim", trim, -0.006)]:
        if keep:
            nodes[0]["children"].append(len(nodes))
            nodes.append({"name": "mount_" + name, "translation": [0, seat_mm / 1000 + offset, 0]})
    return glb(
        {
            "nodes": nodes,
            "scenes": [{"nodes": [0]}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
            "bufferViews": [
                {"buffer": 0, "byteLength": len(points)},
                {"buffer": 0, "byteOffset": len(points), "byteLength": len(triangles)},
            ],
            "accessors": [
                {
                    "bufferView": 0,
                    "componentType": 5126,
                    "count": len(vertices),
                    "type": "VEC3",
                    "min": [-0.044, -0.006, -0.006],
                    "max": [0.044, 0.006, 0.006],
                },
                {"bufferView": 1, "componentType": 5121, "count": len(indices), "type": "SCALAR"},
            ],
        },
        points + triangles,
    )


def write(folder, lift=0, missing=False):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pack.toml").write_text(
        '[asset.carrier]\nfile="close.glb"\ndetail=["play.glb","far.glb"]\npivot="origin"\n',
        encoding="utf-8", newline="\n",
    )
    (folder / "close.glb").write_bytes(grip(0, 200, True, False))
    (folder / "play.glb").write_bytes(grip(100 + lift, 100, False, missing))
    (folder / "far.glb").write_bytes(grip(200, 0, False, False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--lift", type=int, default=0, help="play parent shift in mm")
    parser.add_argument("--missing", action="store_true")
    args = parser.parse_args()
    write(args.folder, args.lift, args.missing)
