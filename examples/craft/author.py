"""Run inside Blender. All output goes beneath the supplied folder."""

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from export import encode
from fit import inspect
from mill import LEVELS, mill
from shapes import pipe


def draw(folder, reach, grip):
    # Check the complete set before replacing any previous good output.
    copies = {}
    for level in LEVELS:
        parts, mounts = mill(level, reach, grip)
        model, receipt = encode(parts, mounts, level.name)
        clearance = inspect(model, receipt, mounts["socket"])
        print(level.name, len(parts), "parts, lip clearance", clearance, "mm", receipt["sha256"])
        copies[level.name] = (model, receipt)
    folder.mkdir(parents=True, exist_ok=True)
    for name, (model, receipt) in copies.items():
        (folder / (name + ".glb")).write_bytes(model)
        (folder / (name + ".json")).write_text(json.dumps(receipt, indent=2) + "\n")
    (folder / "pack.toml").write_text(
        '[asset.mill]\nfile = "close.glb"\ndetail = ["play.glb", "far.glb"]\npivot = "origin"\n'
    )
    shutil.copyfile(HERE / "counter.toml", folder / "counter.toml")


def break_fit():
    # Both deliberately broken assemblies keep the same socket marker.
    for fault in ("arm clearance", "grip.socket"):
        parts, mounts = mill(LEVELS[0])
        for i, part in enumerate(parts):
            if fault == "arm clearance" and part.name == "arm":
                x = part.points[:, 0]
                part.points[(x > 30) & (x < 84), 1] -= 18
            if fault == "grip.socket" and part.name == fault:
                parts[i] = pipe(fault, "honey", mounts["socket"], -6, 0, 10, 3, axis="down")
        model, receipt = encode(parts, mounts, "close")
        try:
            inspect(model, receipt, mounts["socket"])
        except ValueError as error:
            if fault not in str(error):
                raise
            print("Expected rejection", error)
        else:
            raise AssertionError(f"Accepted broken {fault}")


def main(args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--reach", type=int, default=110)
    parser.add_argument("--grip", choices=("pear", "barrel"), default="pear")
    parser.add_argument("--verify", action="store_true")
    opt = parser.parse_args(args)
    if opt.verify:
        for name, reach, grip in [
            ("base", 110, "pear"),
            ("long", 132, "pear"),
            ("barrel", 132, "barrel"),
            ("undo", 110, "pear"),
        ]:
            draw(opt.folder / name, reach, grip)
        break_fit()
    else:
        draw(opt.folder, opt.reach, opt.grip)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :])
