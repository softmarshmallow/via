"""Build the giant tree and open its native review scene."""

import filecmp
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

PROJECT = Path(__file__).resolve().parent


def main():
    godot = (
        os.environ.get("GODOT_BIN") or shutil.which("godot") or shutil.which("godot4")
    )
    if not godot:
        raise SystemExit(
            "Set GODOT_BIN to the Godot 4 executable or add godot to PATH."
        )

    from model import build

    output = PROJECT / "generated" / "ancient.glb"
    output.parent.mkdir(exist_ok=True)
    # A byte-identical bake keeps Godot's import cache warm.
    with TemporaryDirectory(prefix=".bake-", dir=output.parent) as scratch:
        baked = Path(scratch) / output.name
        build(baked)
        if not output.is_file() or not filecmp.cmp(baked, output, shallow=False):
            baked.replace(output)
    subprocess.run(
        [godot, "--headless", "--path", str(PROJECT), "--import"], check=True
    )
    os.execvp(godot, [godot, "--path", str(PROJECT), *sys.argv[1:]])


if __name__ == "__main__":
    main()
