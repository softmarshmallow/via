"""Generate the standing stone used by the native cavern profile comparison."""

import sys
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    sys.path.insert(0, str(ROOT))
    from tools.caverns.author import pack_writer, write_model
    from lib.land.caverns.plan import Mesh

    output = Path(sys.argv[1])
    outline = [
        (-0.76, -0.28),
        (-0.48, -0.59),
        (0.52, -0.55),
        (0.79, -0.25),
        (0.72, 0.32),
        (0.45, 0.49),
        (-0.53, 0.53),
        (-0.81, 0.22),
    ]
    sections = [
        (0.0, 1.02, 0.0),
        (0.42, 1.12, -0.03),
        (2.92, 0.95, 0.11),
        (4.25, 0.79, 0.02),
        (4.64, 0.58, -0.22),
    ]
    rings = [
        [
            (scale * x + lean, scale * y, height + (0.32 * x if height == 4.64 else 0))
            for x, y in outline
        ]
        for height, scale, lean in sections
    ]
    stone = Mesh()
    for near, far in pairwise(rings):
        stone.strip(near + near[:1], far + far[:1], reverse=True)
    stone.face(*rings[0], reverse=True)
    stone.face(*rings[-1])
    writer = pack_writer(ROOT / "tools/packgen/packgen.py")
    write_model(output / "standing_stone.glb", {"stone": stone.export()}, {}, writer)
    (output / "profile-pack.toml").write_text(
        """[asset.standing_stone]
file = "standing_stone.glb"
front = "+z"
up = "+y"
pivot = "origin"
solidity = "solid"
collision = "mesh"
sink = 0
""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
