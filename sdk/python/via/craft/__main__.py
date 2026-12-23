"""Run a trusted drawing in Blender with the calling interpreter's Craft package."""

import argparse
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path, help="Python source to execute in Blender")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="arguments for the drawing")
    args = parser.parse_args()
    if not args.drawing.is_file():
        parser.error(f"Missing drawing {args.drawing}. Supply a Python file.")
    sdk = Path(__file__).resolve().with_name("__init__.py")
    # Keep Blender's own NumPy ahead of the host's binary dependencies.
    site = str(sdk.parents[2])
    setup = (
        f"import sys; sys.path.append({site!r}); import via.craft; from pathlib import Path\n"
        f"if Path(via.craft.__file__).resolve() != Path({str(sdk)!r}):\n"
        "    raise ImportError('Blender loaded a different Craft package. Check its Python path.')"
    )
    blender = os.environ.get("BLENDER", "blender")
    command = [
        blender, "-b", "--factory-startup", "--python-exit-code", "1",
        "--python-expr", setup, "-P", str(args.drawing.resolve()), "--", *args.args,
    ]
    try:
        return subprocess.run(command, env=dict(os.environ, VIA_CRAFT_PATH=site)).returncode
    except OSError as error:
        parser.error(f"Cannot start {blender}. Set BLENDER to the Blender executable. {error}")


if __name__ == "__main__":
    raise SystemExit(main())
