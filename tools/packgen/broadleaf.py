"""Regenerate the opt-in broadleaf pack and its accepted placement facts.

    python3 tools/packgen/broadleaf.py [--via path/to/via]
    python3 tools/packgen/broadleaf.py --check [--via path/to/via]

The committed files are the reference. Geometry uses platform math, so the
byte check is intended for reproduction on the same system.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LIB = Path(__file__).resolve().parents[2] / "lib"
PACKS = LIB / "packs"
ASSET = Path("broadleaf/tree_oak.glb")
MANIFEST = Path("broadleaf.toml")
FACTS = Path("broadleaf.facts.toml")


def build(folder: Path, via: str) -> None:
    sys.path.insert(0, str(LIB))
    from vegetation.appearance import broadleaf_model
    from vegetation.growth.broadleaf import broadleaf

    seed = 17
    axes = broadleaf(seed=seed, height=7.0)
    # The footprint is the basal trunk, measured to Via's millimetre grid.
    r = f"{axes[0].radii[0]:.3f}"
    (folder / ASSET).parent.mkdir()
    broadleaf_model(axes, seed=seed, look="natural").write(folder / ASSET)
    (folder / MANIFEST).write_text(
        f"""# Open-grown broadleaf, seed 17, 7 m woody height, natural appearance.
# Regenerate with tools/packgen/broadleaf.py.
root = "broadleaf"

[taxon."plant/tree"]

[asset.tree_oak]
file = "tree_oak.glb"
taxon = "plant/tree"
front = "-z"
up = "+y"
pivot = "origin"
solidity = "solid"
# Occupy the trunk in placement rules. A crown hull would block the ground.
collision = "none"
footprint = [[-{r}, -{r}], [{r}, -{r}], [{r}, {r}], [-{r}, {r}]]

[material.meadow]
colour = [0.19, 0.24, 0.12]
""",
        encoding="utf-8",
        newline="\n",
    )
    for action in ("accept", "check"):
        subprocess.run([via, "pack", action, str(folder / MANIFEST)], check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--via", default="via", help="Via executable (default: via on PATH)"
    )
    parser.add_argument(
        "--check", action="store_true", help="Compare with the committed files"
    )
    args = parser.parse_args()
    via = shutil.which(args.via)
    if via is None:
        parser.error(f"Via executable not found: {args.via}")
    with tempfile.TemporaryDirectory(prefix="via-broadleaf-pack-") as tmp:
        folder = Path(tmp)
        build(folder, via)
        if args.check:
            stale = [
                path
                for path in (ASSET, MANIFEST, FACTS)
                if not (PACKS / path).is_file()
                or (PACKS / path).read_bytes() != (folder / path).read_bytes()
            ]
            for path in stale:
                print(f"Rebuild needed: {PACKS / path}", file=sys.stderr)
            return int(bool(stale))
        for path in (ASSET, MANIFEST, FACTS):
            (PACKS / path).parent.mkdir(exist_ok=True)
            shutil.copyfile(folder / path, PACKS / path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
