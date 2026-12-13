"""Compile the same catchment at low water and in flood."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / name) for name in ("lib", "examples/masonry/garden", "examples/rock")]
import clasts

sys.path.insert(0, str(ROOT / "examples/showreel/short"))
from worlds import build_pair
import garden
import forest


def boulder(mesh, seed):
    block = clasts.stone("boulder", seed, dip_permille=95, breaks_permille=(340, 680))
    for face in block.faces:
        shade = 0.72 + 0.085 * face.layer
        mesh.face(
            (0.30 * shade, 0.25 * shade, 0.23 * shade),
            [
                (x / 1000, y / 1000, z / 1000 - 0.18)
                for x, y, z in (block.vertices_mm[i] for i in face.indices)
            ],
        )


def prepare(out):
    kit = """[defaults]
front = "-z"
up = "+y"
pivot = "origin"
solidity = "none"

[material.turquoise]
colour = [0.025, 0.27, 0.29]
[material.meadow]
colour = [0.22, 0.33, 0.075]
[material.heath]
colour = [0.33, 0.243, 0.094]
[material.shingle]
colour = [0.41, 0.31, 0.215]
[material.slate]
colour = [0.20, 0.17, 0.163]
[material.snow]
colour = [0.95, 0.96, 1.0]
"""
    rock = {"shard": 10, "slab": 16, "block": 74}
    for name in ("spruce", "fir", "aspen", "larch", "scrub", *rock):
        mesh = garden.Mesh()
        if name in rock:
            boulder(mesh, rock[name])
        else:
            forest.make(name, mesh)
        mesh.write(out / f"{name}.glb", double_sided=True)
        kit += f'\n[asset.{name}]\nfile = "{name}.glb"\ncollision = "none"\n'
    (out / "pack.toml").write_text(kit, encoding="utf-8")
    lagoon = out / "lib/lagoon"
    lagoon.mkdir(parents=True)
    (lagoon / "kinds.toml").write_text(
        '[kind.sea]\nrequires = ["waterline"]\n\n[kind.sea.surface.top]\n'
        'base = "= waterline"\nmaterial = "turquoise"\n',
        encoding="utf-8",
    )
    template = Path(__file__).with_name("valley.toml")
    (out / "world.toml").write_bytes(template.read_bytes())


if __name__ == "__main__":
    build_pair(__doc__, prepare, "flood")
