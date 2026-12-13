"""Prepare the stock textures and open a native vegetation scene."""

import filecmp
import os
from pathlib import Path
import shutil
import subprocess
import sys

PROJECT = Path(__file__).resolve().parent
MATERIALS = PROJECT.parents[2] / "lib" / "packs" / "vegetation" / "materials"


def main():
    godot = (
        os.environ.get("GODOT_BIN") or shutil.which("godot") or shutil.which("godot4")
    )
    if not godot:
        raise SystemExit(
            "Set GODOT_BIN to the Godot 4 executable or add godot to PATH."
        )
    for name in (
        "meadow-blade.png",
        "moss001-mat-color.png",
        "moss001-mat-neutral.png",
        "moss001-mat-normal-gl.png",
    ):
        source = MATERIALS / name
        dest = PROJECT / "generated" / name
        if not dest.is_file() or not filecmp.cmp(source, dest, shallow=False):
            shutil.copyfile(source, dest)
    subprocess.run(
        [godot, "--headless", "--path", str(PROJECT), "--import"], check=True
    )
    os.execvp(godot, [godot, "--path", str(PROJECT), *sys.argv[1:]])


if __name__ == "__main__":
    main()
